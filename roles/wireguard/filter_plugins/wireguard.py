import base64
import binascii
import ipaddress
import re

__metaclass__ = type

DNS_HOSTNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")


def wireguard_valid_address(value):
    text = str(value)
    if "/" not in text:
        return False
    try:
        ipaddress.ip_interface(text)
        return True
    except (TypeError, ValueError):
        return False


def wireguard_all_valid_addresses(values):
    if isinstance(values, str) or not isinstance(values, (list, tuple)) or not values:
        return False
    return all(wireguard_valid_address(value) for value in values)


def _valid_network(value):
    try:
        ipaddress.ip_network(str(value), strict=False)
        return True
    except (TypeError, ValueError):
        return False


def wireguard_valid_allowed_ips(value):
    if isinstance(value, str):
        return bool(value.strip()) and _valid_network(value)
    if not isinstance(value, (list, tuple)) or not value:
        return False
    return all(_valid_network(item) for item in value)


def wireguard_valid_key(value):
    if not isinstance(value, str):
        return False
    text = value.strip()
    if len(text) != 44 or not text.endswith("="):
        return False
    try:
        decoded = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError):
        return False
    return len(decoded) == 32


def wireguard_valid_single_line(value):
    text = str(value)
    return bool(text.strip()) and "\n" not in text and "\r" not in text


def _valid_port(value):
    if not isinstance(value, str) or not value.isdigit():
        return False
    port = int(value)
    return 1 <= port <= 65535


def _valid_hostname(value):
    return (
        bool(DNS_HOSTNAME_RE.match(value))
        and ".." not in value
        and not value.startswith("-")
        and not value.endswith("-")
    )


def wireguard_valid_endpoint(value):
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text or any(char in text for char in "\r\n \t"):
        return False
    if text.startswith("["):
        match = re.match(r"^\[([0-9A-Fa-f:.]+)\]:([0-9]+)$", text)
        if not match:
            return False
        try:
            ipaddress.IPv6Address(match.group(1))
        except ValueError:
            return False
        return _valid_port(match.group(2))
    if ":" not in text:
        return False
    host, port = text.rsplit(":", 1)
    if not host or not _valid_port(port):
        return False
    try:
        ipaddress.IPv4Address(host)
        return True
    except ValueError:
        return _valid_hostname(host)


def wireguard_valid_dns_entry(value):
    if not isinstance(value, str) or not value.strip():
        return False
    text = value.strip()
    try:
        ipaddress.ip_address(text)
        return True
    except ValueError:
        return bool(DNS_HOSTNAME_RE.match(text)) and ".." not in text


def wireguard_valid_dns(value):
    if isinstance(value, str):
        return wireguard_valid_dns_entry(value)
    if not isinstance(value, (list, tuple)) or not value:
        return False
    return all(wireguard_valid_dns_entry(item) for item in value)


class FilterModule(object):
    def filters(self):
        return {
            "wireguard_valid_address": wireguard_valid_address,
            "wireguard_all_valid_addresses": wireguard_all_valid_addresses,
            "wireguard_valid_allowed_ips": wireguard_valid_allowed_ips,
            "wireguard_valid_key": wireguard_valid_key,
            "wireguard_valid_single_line": wireguard_valid_single_line,
            "wireguard_valid_endpoint": wireguard_valid_endpoint,
            "wireguard_valid_dns": wireguard_valid_dns,
        }
