# Changelog

All notable changes to this project are documented here.

## Unreleased

- Molecule scenarios for keepalived, conntrackd and frr, plus a two node WireGuard HA scenario
- keepalived health checks deployed as root owned scripts, required by keepalived script security
- FRR version derived without a regular expression, handler reloads without a block
Nothing yet.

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
