# Changelog

All notable changes to this project are documented here.

## Unreleased

- Split the base and network roles into focused task files for readability
- snmpd: /etc/snmp/snmpd.conf owned by root:Debian-snmp in 0640 so the daemon can read it, ownership configurable
- unattended-upgrades: switched to Origins-Pattern and made Remove-Unused-Dependencies and Automatic-Reboot configurable, both false by default
- Documented every role variable in defaults and added comments to the defaults files
- Documented the variables shared between roles in docs/variables-partagees.md
- Cleaned ansible.cfg: single interpreter setting, unified vault_password_file, retry files disabled
- Documented that website/ is static and must be updated by hand

- Added default keepalived health checks (default route and monitored services) and automatic tracking of the HA and VIP interfaces
- Reloaded FRR with `frr-reload.py` instead of restarting all adjacencies, with a restart fallback
- Replaced the systemd-networkd restart with `networkctl reload` and per-interface reconfigure, and verified interfaces are really up with their address
- Detected NetworkManager and ifupdown conflicts and warned when DNS servers are not applied by systemd-resolved
- Removed obsolete systemd-networkd definitions, WireGuard keys and tunnels, and strongSwan files
- Stopped and disabled keepalived, FRR, conntrackd and strongSwan when their role is disabled
- Validated the conntrackd multicast address, group and interface, and loaded `nf_conntrack_netlink`
- Used `cache_valid_time` on apt calls and `community.general.locale_gen` for the locale
- Added `AllowGroups` and `AllowUsers` support to the SSH hardening and checked the `sshd_config.d` include
- Asserted that snmpd has rules when enabled
- Fixed systemd-networkd static route drop-ins, WireGuard private key permissions, strongSwan enable gating and HA service handlers
- Restricted nftables SSH access to explicit input rules instead of a global default accept
- Added structured nftables services, hosts, groups and rules
- Reworked nftables rule declarations: chain and action are inferred, `from`/`to` replace the interface keys, `rules` blocks share common matches, networks are named and DNAT expands services per port
- Added support for Debian 13 and Debian 14
- Added Molecule validation for the nftables role
- Added GitHub Actions validation with yamllint, ansible-lint and syntax checks
- Added separated role-specific variable files
- Improved DNAT, WireGuard management access and HA firewall rules
- Fixed the Debian release assertion that rejected Debian 14
- Fixed nftables rule ordering so user rules can override the default SSH and ICMP policy
- Fixed `nftables_enabled: false` so the service is stopped and disabled
- Added nftables rule validation and optional rate-limited drop logging
- Added `prefix`, `addresses`, `dhcp`, `mtu` and per-interface DNS support to the network role
- Added VLAN interface addressing and fixed multi-route generation
- Made `network_dns_servers` explicit in group variables
- Fixed keepalived `nopreempt`, added VRRP health tracking and a vaulted VRRP password
- Added conntrackd variable defaults, validation and `nf_conntrack` module loading
- Added conntrackd resynchronization to the keepalived master notify script
- Added FRR version detection, integrated config and staticd support
- Made the WireGuard HA primary selection deterministic and added peer options
- Added strongSwan optional connection parameters and PSK-only secrets generation
- Added `.ansible-lint`, fixed yamllint violations and updated the documentation

## 0.1.0

- Initial Ansible firewall automation for Debian
- Added nftables, WireGuard, Keepalived, FRRouting, StrongSwan and conntrackd roles
