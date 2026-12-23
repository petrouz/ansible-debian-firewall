# Variables partagees entre roles

Les roles ne declarent pas de dependance croisee et lisent chacun leurs propres variables. Quelques variables ont une semantique HA et doivent rester coherentes dans l'inventaire, au niveau du groupe des firewalls.

## Ordre d'execution

`site.yml` applique les roles dans cet ordre : base, network, nftables, wireguard, strongswan, frr, conntrackd, keepalived. Les roles ne declarent pas de dependance dans `meta/main.yml` pour ne pas imposer l'execution d'un role non souhaite.

Le playbook s'execute avec `serial: 1` et `any_errors_fatal: true` : un noeud est configure entierement avant le suivant et la premiere erreur arrete le deploiement. Les taches de `pre_tasks` valident la configuration inter-noeuds, installent le mecanisme anti-lockout et planifient son rollback avant l'execution des roles.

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

Les fonctions HA imposent exactement deux hotes dans le groupe `firewalls`. Les taches `tasks/validate-ha.yml` verifient avant deploiement :

- la compatibilite IPv6/nftables ;
- la taille du groupe `firewalls` et la selection du pair ;
- la reciprocite des adresses keepalived, l'interface HA, le `virtual_router_id`, les VIP avec leur prefixe et leur interface, les priorites distinctes et le mot de passe VRRP identique ;
- l'activation de keepalived et des roles concernes sur les deux noeuds pour WireGuard HA et strongSwan HA, ainsi que des noms d'interfaces WireGuard identiques ;
- l'ordre de `wireguard_ha_primary` quand les cles WireGuard sont generees ;
- l'interface, l'adresse et les parametres multicast conntrackd sur les deux noeuds.

## Ordre de generation des cles WireGuard

En HA avec cles generees, `wireguard_ha_primary` doit etre le premier hote du groupe `firewalls` dans l'ordre de l'inventaire. Comme `site.yml` utilise `serial: 1`, le primaire genere les cles avant que le secondaire ne les recupere. Le role WireGuard verifie aussi que les cles existent sur le primaire avant la copie et refuserait un deploiement dans le mauvais ordre.

## Modes standalone et HA

En mode standalone, chaque role demarre et active son service. En mode HA, l'autostart est desactive et keepalived demarre les services sur le noeud MASTER via les scripts notify.

Pour wireguard, `wireguard_ha_enabled` active la generation des cles sur `wireguard_ha_primary` puis leur copie sur les autres noeuds. Pour strongswan, `strongswan_ha_enabled` desactive l'autostart du service.

## IPv6 et nftables

`network_ipv6_enabled` vaut `false` par defaut : les sysctls desactivent IPv6 et le role nftables ne genere que des regles IPv4 avec les types de table `inet` ou `ip`. Activer `network_ipv6_enabled` en meme temps que `nftables_enabled` est refuse par la validation prealable. Pour utiliser IPv6, desactiver nftables et filtrer IPv6 separement.

## Rollback anti-lockout

Variables lues par `site.yml` :

| Variable | Defaut | Usage |
| --- | --- | --- |
| `firewall_rollback_enabled` | `true` | Installe le helper `/usr/local/sbin/firewall-rollback` et planifie le rollback avant les roles |
| `firewall_rollback_delay` | `600` | Delai en secondes avant restauration automatique si la configuration n'est pas confirmee |
| `firewall_rollback_require_confirm` | `false` | Laisse le rollback planifie apres le playbook ; confirmer avec `confirm.yml` |

Le helper sauvegarde les fichiers geres, le ruleset nftables actif et l'etat des services standards dans `/var/lib/firewall-rollback`. Un chemin ou un service nftables personnalise doit etre sauvegarde separement. En cas d'echec ou de perte d'acces, le timer restaure la configuration precedente. En mode `require_confirm`, penser que le timer du premier noeud continue de courir pendant le deploiement du second avec `serial: 1` : choisir un delai couvrant le deploiement complet et la verification manuelle.

## Secrets et Vault

Les exemples de l'inventaire contiennent des valeurs factices (`changeme`, `CHANGE_ME_IPSEC_PSK`) et aucune cle privee. En production, stocker les secrets dans des variables chiffrees avec `ansible-vault` et les referencer depuis `group_vars/` ou `host_vars/`. `ansible.cfg` ne pointe pas vers un fichier de mot de passe absent : passer `--vault-password-file .vault_pass` ou definir `ANSIBLE_VAULT_PASSWORD_FILE` avec un fichier `.vault_pass` ignore par Git et cree avec le mode `0600`. La verification des cles d'hote SSH reste active.

## Verification

Les roles valident leurs variables avant modification : les roles base, network, nftables, wireguard, strongswan, frr, conntrackd et keepalived utilisent des assertions locales, et le role network verifie ensuite les interfaces et adresses en place avant de rafraichir les facts reseau. En mode check, les taches de rollback, de verification reseau et les demarrages de services non installes sont ignores proprement.
