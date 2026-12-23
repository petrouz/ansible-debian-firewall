# ansible-debian-firewall

[![Debian 13](https://img.shields.io/badge/Debian-13%20%7C%2014-D70A53?logo=debian&logoColor=white)](https://www.debian.org/releases/) [![Ansible](https://img.shields.io/badge/Ansible-2.15%2B-EE0000?logo=ansible&logoColor=white)](https://docs.ansible.com/) [![License](https://img.shields.io/badge/license-BSD--2--Clause-087f78.svg)](LICENSE) [![Website](https://img.shields.io/badge/website-GitHub%20Pages-1769aa)](https://petrouz.github.io/ansible-debian-firewall/)

## Roles

| Role | Responsibility |
| --- | --- |
| `base` | Chrony, rsyslog, SSH hardening, locale, unattended upgrades and SNMP |
| `network` | Interfaces, VLANs, bonds, routes, DNS and sysctl with systemd-networkd |
| `nftables` | Stateful IPv4 firewall policy, NAT, optional drop logging and aliases |
| `wireguard` | WireGuard interfaces, peers and HA-aware configuration |
| `strongswan` | IPsec tunnels and authentication configuration |
| `frr` | OSPF, BGP and dynamic routing services |
| `keepalived` | VRRP virtual IP and failover management for high availability with 2 nodes |
| `conntrackd` | Stateful connection synchronization between nodes |

## Requirements

- Debian 13 or Debian 14
- Ansible 2.15 or newer
- SSH access with privilege escalation
- SSH host keys present in `known_hosts` (host key verification is enabled)
- Two nodes in the `firewalls` group for high availability features

Install the required collections:

```sh
ansible-galaxy collection install -r requirements.yml
```

## Quick start

The example inventory under `inventories/example/` is runnable and uses documentation placeholders for the VRRP password and the IPsec PSK. WireGuard keys are generated on `fw1` and shared with `fw2`. Adapt `inventories/example/hosts.yml` and the variables under `inventories/example/group_vars/` and `inventories/example/host_vars/` before deploying to real hosts.

```sh
git clone git@github.com:petrouz/ansible-debian-firewall.git
cd ansible-debian-firewall
ansible-galaxy collection install -r requirements.yml
ssh-keyscan -H 10.10.10.3 10.10.10.4 >> ~/.ssh/known_hosts
ansible-playbook -i inventories/example/hosts.yml site.yml
```

Run a syntax check or a check-mode pass before applying changes:

```sh
ansible-playbook -i inventories/example/hosts.yml site.yml --syntax-check
ansible-playbook -i inventories/example/hosts.yml site.yml --check --diff
```

`site.yml` supports role tags such as `--tags base`, `--tags network`, `--tags nftables`, `--tags wireguard`, `--tags strongswan`, `--tags frr`, `--tags conntrackd` and `--tags keepalived`. The anti-lockout tasks and preflight validation are always tagged `always`.

## Secrets and Ansible Vault

Do not commit real secrets. The example inventory only contains placeholders such as `changeme` and `CHANGE_ME_IPSEC_PSK`, so the quick start needs no vault password. Vault is opt-in: `ansible.cfg` does not point to a password file. In production, create `.vault_pass` with mode `0600` (it is ignored by Git), then pass it with `--vault-password-file .vault_pass` or export `ANSIBLE_VAULT_PASSWORD_FILE=.vault_pass`, and encrypt each secret:

```sh
printf '%s\n' 'your-vault-password' > .vault_pass
chmod 600 .vault_pass
ansible-vault encrypt_string --vault-password-file .vault_pass --stdin-name 'vault_keepalived_password'
ansible-vault encrypt_string --vault-password-file .vault_pass --stdin-name 'vault_strongswan_psk_router'
ansible-vault encrypt_string --vault-password-file .vault_pass --stdin-name 'vault_wireguard_wg0_private'
```

Run the playbook with `--vault-password-file .vault_pass` once encrypted variables are in use.

Keep the encrypted variables in `group_vars/` or `host_vars/` (for example in a vaulted `vault.yml`) and reference them from the role variables:

```yaml
keepalived_password: "{{ vault_keepalived_password }}"
strongswan_psk_router: "{{ vault_strongswan_psk_router }}"
```

Private keys and configuration files containing secrets are deployed with restrictive permissions and `no_log` where applicable. The WireGuard role validates key formats, refuses ambiguous addresses and removes obsolete key and tunnel files. The example inventory leaves `private_key` unset so `fw1`, the WireGuard primary, generates the shared key and copies it to `fw2`.

## IPv4 and IPv6

IPv6 is disabled by default. The `network` role sets `network_ipv6_enabled: false`, writes IPv6 forwarding and `disable_ipv6` sysctls, and the `nftables` role only supports `inet` and `ip` tables with IPv4 rules. The site preflight rejects enabling both `network_ipv6_enabled` and `nftables_enabled`.

To use IPv6, set `network_ipv6_enabled: true` and disable `nftables_enabled`. The `ip6`, `arp`, `bridge` and `netdev` nftables table types are rejected by the role; IPv6 filtering must be provided separately. The default nftables service only supports `/etc/nftables.conf`; a custom path requires a custom `nftables_config.service`.

## High availability

High availability features require exactly two hosts in the `firewalls` group. Preflight tasks validate the inventory and cross-node variables before any host is changed:

- `keepalived` nodes need reciprocal HA addresses, the same HA interface, virtual router ID and VIPs, different priorities and an identical VRRP password.
- `wireguard_ha_enabled` requires `wireguard` and `keepalived` on both nodes and matching tunnel interface names. When private keys are generated instead of provided, `wireguard_ha_primary` must be the first host in the `firewalls` group because `site.yml` runs with `serial: 1`, ensuring keys exist on the primary before the secondary fetches them.
- `strongswan_ha_enabled` requires `strongswan` and `keepalived` on both nodes.
- `conntrackd` requires matching interface and multicast settings and distinct HA addresses.

`site.yml` applies hosts one at a time (`serial: 1`) and stops on the first failure (`any_errors_fatal: true`). Shared variables are documented in [docs/variables-partagees.md](docs/variables-partagees.md).

## Anti-lockout rollback

Before roles run, `site.yml` installs `/usr/local/sbin/firewall-rollback` and schedules a systemd timer that restores the previous configuration if the deployment breaks access (SSH, network or firewall):

```yaml
firewall_rollback_enabled: true
firewall_rollback_delay: 600
firewall_rollback_require_confirm: false
```

The helper snapshots managed configuration files, the active nftables ruleset and service states under `/var/lib/firewall-rollback`. If all roles and handlers succeed, the timer is cancelled and the snapshot is removed. If a task fails or access is lost, the timer restores the snapshot, including the previous nftables ruleset, network configuration and service states.

When `firewall_rollback_require_confirm: true`, the timer is left running after the playbook finishes so an operator can verify access, then confirm the deployment explicitly:

```sh
ansible-playbook -i inventories/example/hosts.yml confirm.yml
```

With `serial: 1`, the first host is deployed before the second one and its rollback timer keeps running while the second host is processed. Choose `firewall_rollback_delay` long enough for the whole playbook plus manual verification when `firewall_rollback_require_confirm` is enabled. Set `firewall_rollback_enabled: false` only if you have another out-of-band recovery mechanism. The helper restores the standard managed paths, standard service states and the active ruleset; custom `nftables_config.path` or `nftables_config.service` values should be backed up and restored separately.

## Role behavior

Each role validates its variables before changing the host, uses handlers to reload services only when they exist and are running, and supports check mode. When a role is disabled, its `disable.yml` tasks stop and disable its service and remove the configuration it manages. `nftables` also flushes the active ruleset when disabled. Keepalived, strongSwan and WireGuard service autostart are disabled in HA mode so keepalived notify hooks control failover.
