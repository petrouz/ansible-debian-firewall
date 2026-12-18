# Variables partagees entre roles

Les roles sont independants mais quelques variables sont lues par plusieurs d'entre eux. Elles sont declarees une seule fois dans l'inventaire, au niveau du groupe des firewalls.

## Ordre d'execution

`site.yml` applique les roles dans cet ordre : base, network, nftables, wireguard, strongswan, frr, conntrackd, keepalived. Les roles ne declarent pas de dependance dans `meta/main.yml` pour ne pas imposer l'execution d'un role non souhaite.

## Variables lues par plusieurs roles

| Variable | Declaree dans | Lue par |
| --- | --- | --- |
| `keepalived_ha_interface` | keepalived | conntrackd (`conntrackd_ha_interface` par defaut) |
| `keepalived_ha_address` | keepalived | conntrackd (`conntrackd_ha_address` par defaut) |
| `keepalived_health_check_services` | keepalived | keepalived, pour surveiller les services des autres roles |
| `keepalived_master_hooks` | keepalived | scripts notify, par exemple pour resynchroniser conntrackd |
| `wireguard_ha_enabled` | wireguard | wireguard, bascule entre mode standalone et mode HA |
| `strongswan_ha_enabled` | strongswan | strongswan, laisse l'autostart a keepalived |

## Modes standalone et HA

En mode standalone, chaque role demarre et active son service. En mode HA, l'autostart est desactive et keepalived demarre les services sur le noeud MASTER via les scripts notify.

Pour wireguard, `wireguard_ha_enabled` active la generation des cles sur `wireguard_ha_primary` puis leur copie sur les autres noeuds. Pour strongswan, `strongswan_ha_enabled` desactive l'autostart du service.

## Verification

Les variables partagees doivent rester coherentes dans l'inventaire. Le role conntrackd valide que l'interface HA existe et que l'adresse multicast est correcte, et le role keepalived valide la presence des adresses et du mot de passe VRRP.
