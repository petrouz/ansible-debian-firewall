#!/bin/sh
set -eu
umask 077

BASE_DIR=/var/lib/firewall-rollback
ARCHIVE="$BASE_DIR/config.tar.gz"
MANIFEST="$BASE_DIR/existing.txt"
RULESET="$BASE_DIR/ruleset.nft"
SERVICES_FILE="$BASE_DIR/services.state"

MANAGED_PATHS="
etc/nftables.conf
etc/nftables.d
etc/systemd/network
etc/sysctl.d/99-network.conf
etc/ssh/sshd_config.d/00-base-hardening.conf
etc/ansible-debian-firewall-nftables.managed
etc/keepalived
usr/local/sbin/keepalived-master
usr/local/sbin/keepalived-backup
etc/frr
etc/ipsec.conf
etc/ipsec.secrets
etc/wireguard
etc/conntrackd
etc/snmp/snmpd.conf
etc/apt/apt.conf.d/52unattended-upgrades
etc/rsyslog.d/10-base.conf
etc/chrony/sources.d
etc/default/locale
etc/timezone
etc/localtime
"

MANAGED_SERVICES="
systemd-networkd
nftables
ssh
rsyslog
chrony
snmpd
keepalived
frr
strongswan-starter
conntrackd
"

stop_scheduled_rollback() {
    systemctl stop firewall-rollback.timer >/dev/null 2>&1 || true
    systemctl stop firewall-rollback.service >/dev/null 2>&1 || true
    systemctl reset-failed firewall-rollback.timer firewall-rollback.service >/dev/null 2>&1 || true
}

record_service() {
    unit="$1"
    active=$(systemctl is-active "$unit" 2>/dev/null || true)
    enabled=$(systemctl is-enabled "$unit" 2>/dev/null || true)
    printf '%s %s %s\n' "$unit" "${active:-unknown}" "${enabled:-unknown}" >> "$SERVICES_FILE"
}

snapshot() {
    mkdir -p "$BASE_DIR"
    chmod 700 "$BASE_DIR"
    rm -f "$ARCHIVE" "$MANIFEST" "$RULESET" "$SERVICES_FILE"
    : > "$MANIFEST"
    for path in $MANAGED_PATHS; do
        if [ -e "/$path" ] || [ -L "/$path" ]; then
            printf '%s\n' "$path" >> "$MANIFEST"
        fi
    done
    for script in /usr/local/sbin/keepalived-check-*; do
        [ -e "$script" ] || continue
        printf 'usr/local/sbin/%s\n' "${script##*/}" >> "$MANIFEST"
    done
    tar -czf "$ARCHIVE" -C / --ignore-failed-read -T "$MANIFEST"
    chmod 600 "$ARCHIVE" "$MANIFEST"

    nft_binary=$(command -v nft 2>/dev/null || true)
    if [ -n "$nft_binary" ]; then
        if "$nft_binary" list ruleset > "$RULESET" 2>/dev/null; then
            chmod 600 "$RULESET"
        else
            rm -f "$RULESET"
        fi
    fi

    : > "$SERVICES_FILE"
    for unit in $MANAGED_SERVICES; do
        record_service "$unit"
    done
    for conf in /etc/wireguard/*.conf; do
        [ -e "$conf" ] || continue
        record_service "wg-quick@$(basename "$conf" .conf).service"
    done
    chmod 600 "$SERVICES_FILE"
}

schedule() {
    delay="${1:-600}"
    case "$delay" in
        ''|*[!0-9]*)
            echo "firewall-rollback: invalid delay: $delay" >&2
            exit 2
            ;;
    esac
    if [ "$delay" -le 0 ]; then
        echo "firewall-rollback: delay must be positive" >&2
        exit 2
    fi
    stop_scheduled_rollback
    snapshot
    systemd-run --quiet --unit=firewall-rollback \
        --description="Rollback unconfirmed firewall configuration" \
        --on-active="${delay}s" --timer-property=AccuracySec=1s \
        /usr/local/sbin/firewall-rollback restore
    echo "scheduled"
}

restore_service_state() {
    [ -f "$SERVICES_FILE" ] || return 0
    systemctl list-units --all --plain --no-legend 'wg-quick@*.service' 2>/dev/null |
        while read -r unit _state; do
            [ -n "$unit" ] || continue
            case "$unit" in
                wg-quick@*.service)
                    if ! grep -Fq "$unit " "$SERVICES_FILE"; then
                        systemctl stop "$unit" >/dev/null 2>&1 || true
                        systemctl disable "$unit" >/dev/null 2>&1 || true
                    fi
                    ;;
            esac
        done
    while read -r unit active enabled; do
        [ -n "$unit" ] || continue
        case "$enabled" in
            enabled|enabled-runtime) systemctl enable "$unit" >/dev/null 2>&1 || true ;;
            disabled|masked|masked-runtime|not-found) systemctl disable "$unit" >/dev/null 2>&1 || true ;;
        esac
        case "$active" in
            active|activating|reloading) systemctl start "$unit" >/dev/null 2>&1 || true ;;
            inactive|failed|dead) systemctl stop "$unit" >/dev/null 2>&1 || true ;;
        esac
    done < "$SERVICES_FILE"
}

restore() {
    if [ ! -f "$ARCHIVE" ] || [ ! -f "$MANIFEST" ]; then
        exit 0
    fi
    if ! tar -tzf "$ARCHIVE" >/dev/null 2>&1; then
        echo "firewall-rollback: invalid archive, keeping current configuration" >&2
        exit 1
    fi

    for path in $MANAGED_PATHS; do
        rm -rf "/$path"
    done
    for script in /usr/local/sbin/keepalived-check-*; do
        [ -e "$script" ] || continue
        rm -f "$script"
    done
    tar -xzf "$ARCHIVE" -C /
    rm -f "$ARCHIVE" "$MANIFEST"

    systemctl daemon-reload >/dev/null 2>&1 || true
    if command -v sysctl >/dev/null 2>&1; then
        sysctl --system >/dev/null 2>&1 || true
    fi

    restore_service_state

    nft_binary=$(command -v nft 2>/dev/null || true)
    if [ -n "$nft_binary" ]; then
        "$nft_binary" flush ruleset >/dev/null 2>&1 || true
        if [ -f "$RULESET" ]; then
            "$nft_binary" -f "$RULESET" >/dev/null 2>&1 || true
        elif [ -f /etc/nftables.conf ]; then
            "$nft_binary" -f /etc/nftables.conf >/dev/null 2>&1 || true
        fi
    fi
    rm -f "$RULESET"

    if systemctl is-active --quiet systemd-networkd.service; then
        systemctl restart systemd-networkd.service >/dev/null 2>&1 || true
    fi
    if command -v networkctl >/dev/null 2>&1; then
        networkctl reload >/dev/null 2>&1 || true
    fi
    if systemctl is-active --quiet ssh.service; then
        systemctl reload ssh.service >/dev/null 2>&1 || systemctl restart ssh.service >/dev/null 2>&1 || true
    fi
    for conf in /etc/wireguard/*.conf; do
        [ -e "$conf" ] || continue
        iface=$(basename "$conf" .conf)
        systemctl try-restart "wg-quick@$iface" >/dev/null 2>&1 || true
    done

    rm -rf "$BASE_DIR"
}

confirm() {
    stop_scheduled_rollback
    rm -rf "$BASE_DIR"
}

case "${1:-}" in
    schedule)
        schedule "${2:-600}"
        ;;
    restore)
        restore
        ;;
    confirm)
        confirm
        ;;
    *)
        echo "Usage: $0 {schedule [delay_seconds]|restore|confirm}" >&2
        exit 2
        ;;
esac
