# Variables partagees entre roles

Les roles ne declarent pas de dependance croisee et lisent chacun leurs propres variables. Quelques variables ont une semantique HA et doivent rester coherentes dans l'inventaire, au niveau du groupe des firewalls.

## Ordre d'execution

`site.yml` applique les roles dans cet ordre : base, network, nftables, wireguard, strongswan, frr, conntrackd, keepalived. Les roles ne declarent pas de dependance dans `meta/main.yml` pour ne pas imposer l'execution d'un role non souhaite.

## Variables HA

| Variable | Role | Usage |
| --- | --- | --- |
| `wireguard_ha_enabled` | wireguard | Active la generation des cles sur `wireguard_ha_primary`, leur copie sur les autres noeuds et desactive l'autostart |
| `wireguard_ha_primary` | wireguard | Noeud charge de generer les cles |
| `strongswan_ha_enabled` | strongswan | Desactive l'autostart, keepalived demarre le service sur le MASTER |
| `keepalived_enabled` | keepalived | Active VRRP sur le noeud |
| `keepalived_ha_interface` | keepalived | Interface utilisee pour VRRP |
| `keepalived_ha_address` | keepalived | Adresse VRRP locale |
| `keepalived_peer_ha_address` | keepalived | Adresse VRRP du pair |
| `keepalived_health_check_services` | keepalived | Services surveilles par VRRP |
| `keepalived_master_hooks` | keepalived | Commandes executees au passage MASTER, par exemple pour resynchroniser conntrackd |
| `keepalived_backup_hooks` | keepalived | Commandes executees au passage BACKUP |
| `conntrackd_ha_interface` | conntrackd | Interface de synchronisation |
| `conntrackd_ha_address` | conntrackd | Adresse de synchronisation |

`conntrackd_ha_interface` et `conntrackd_ha_address` n'ont pas de valeur par defaut derivee de keepalived : ils doivent etre definis explicitement lorsque conntrackd est active.

## Modes standalone et HA

En mode standalone, chaque role demarre et active son service. En mode HA, l'autostart est desactive et keepalived demarre les services sur le noeud MASTER via les scripts notify.

Pour wireguard, `wireguard_ha_enabled` active la generation des cles sur `wireguard_ha_primary` puis leur copie sur les autres noeuds. Pour strongswan, `strongswan_ha_enabled` desactive l'autostart du service.

## Verification

Les variables HA doivent rester coherentes dans l'inventaire. Le role conntrackd valide que l'interface HA existe et que l'adresse multicast est correcte, et le role keepalived valide la presence des adresses et du mot de passe VRRP.
