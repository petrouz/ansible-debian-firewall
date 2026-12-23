# Changelog

All notable changes to this project are documented here.

## Unreleased

- Molecule scenarios for keepalived, conntrackd and frr, plus a two node WireGuard HA scenario
- keepalived health checks deployed as root owned scripts, required by keepalived script security
- FRR version derived without a regular expression, handler reloads without a block
- base: refresh service facts after package installs, stop and remove snmpd when disabled, remove the SSH drop-in when hardening is disabled, guard service management in check mode
- network: support address, CIDR, multiple addresses and DHCP on interfaces, VLANs and bonds; render bond `.network` files; validate interface/VLAN/bond names, addresses, netmasks, prefixes, routes, DNS and sysctl inputs; reject conflicting network managers; verify interfaces and addresses after configuration and refresh network facts
- network: disable IPv6 by default through sysctls and expose `network_ipv6_enabled`; clean managed network files and sysctls when disabled
- nftables: reject unsupported table types, validate tables, chains, hooks, names, variables, default rules, services, ports, references and raw rules; reject service/port/protocol conflicts and NAT keywords outside NAT rules; render safe interface quoting; mark managed configuration and flush the ruleset when disabled
- nftables: refresh service facts after package install, locate and validate the nft binary, validate the rendered ruleset, guard the configured service unit and support check mode
- wireguard: validate interface/peer definitions, addresses, allowed IPs, keys, endpoints, DNS, table and fwmark; manage provided and generated keys with `no_log`, fail explicitly when shared keys are missing on the primary, deploy public keys, remove obsolete files and refresh service facts; stop all managed tunnels when disabled
- strongswan, frr, conntrackd, keepalived: validate inputs, refresh service facts after package installs, guard service tasks in check mode and keep secrets out of logs
- site: run with `serial: 1` and `any_errors_fatal`; validate cross-node HA configuration and WireGuard key generation order; validate IPv6/nftables compatibility
- anti-lockout rollback: install `/usr/local/sbin/firewall-rollback`, snapshot managed files, nftables ruleset and service states, schedule automatic rollback with a transient systemd timer, and provide `confirm.yml` plus `firewall_rollback_*` variables
- example inventory: replace undecryptable inline vault blobs with runnable placeholders, generate WireGuard keys on the primary and keep host key checking enabled
- documentation: rewrite README and shared-variable documentation for installation, Vault, IPv4/IPv6, HA ordering, check mode and rollback confirmation

## 0.2.0

### Roles

- base: documented variables, commented defaults, split into validate, packages, system, ssh, chrony, snmpd, rsyslog and disable task files
- base: snmpd.conf owned by root:Debian-snmp in 0640, ownership configurable, group checked before deployment
- base: unattended-upgrades uses Origins-Pattern, Remove-Unused-Dependencies and Automatic-Reboot are configurable and false by default
- base: AllowGroups and AllowUsers support, sshd_config.d include checked, locale handled by community.general.locale_gen
- network: split into validate, configure, verify and disable task files
- network: networkctl reload and per-interface reconfigure instead of a restart, interfaces and addresses verified
- network: NetworkManager and ifupdown conflicts detected, warning when systemd-resolved is not running
- network: obsolete .network and .netdev definitions removed
- nftables: structured services, hosts, groups and rules, SSH restricted to explicit input rules, optional drop logging
- wireguard: private keys in 0600, obsolete keys, configurations and tunnels removed
- strongswan: configuration gated on strongswan_enabled, obsolete files removed
- frr: reload with frr-reload.py, version validated, configuration removed when disabled
- conntrackd: multicast address, group and interface validated, nf_conntrack_netlink loaded
- keepalived: default health checks and automatic tracking of the HA and VIP interfaces

### Common

- every role stops and disables its service and removes its files when disabled, through a disable.yml task file
- service facts gathered once in site.yml, apt cache updated once in site.yml
- handlers restart a service only when it exists and is running
- meta/argument_specs.yml for every role
- docs/variables-partagees.md documents the variables shared between roles
- ansible.cfg cleaned: single interpreter setting, unified vault_password_file, retry files disabled

### Validation

- Molecule scenarios for base, network, nftables, strongswan and wireguard
- GitHub Actions with yamllint, ansible-lint and syntax checks

## 0.1.0

- Initial Ansible firewall automation for Debian
- Added nftables, WireGuard, Keepalived, FRRouting, StrongSwan and conntrackd roles
