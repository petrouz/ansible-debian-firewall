from __future__ import absolute_import, division, print_function

import ipaddress
import json

__metaclass__ = type


def netmask_to_prefix(value):
    try:
        octets = [int(part) for part in str(value).split(".")]
    except (TypeError, ValueError):
        raise ValueError("invalid IPv4 netmask: %s" % value)
    if len(octets) != 4 or any(octet < 0 or octet > 255 for octet in octets):
        raise ValueError("invalid IPv4 netmask: %s" % value)
    bits = "".join(format(octet, "08b") for octet in octets)
    if "01" in bits:
        raise ValueError("non-contiguous IPv4 netmask: %s" % value)
    return bits.count("1")


def _is_ipv4_address(value):
    try:
        ipaddress.IPv4Address(str(value))
        return True
    except (TypeError, ValueError):
        return False


def _is_ip_address(value):
    try:
        ipaddress.ip_address(str(value))
        return True
    except (TypeError, ValueError):
        return False


def _is_ipv4_interface(value):
    text = str(value)
    if "/" not in text:
        return False
    try:
        ipaddress.IPv4Interface(text)
        return True
    except (TypeError, ValueError):
        return False


def _is_ipv4_network(value):
    try:
        ipaddress.IPv4Network(str(value), strict=False)
        return True
    except (TypeError, ValueError):
        return False


def _is_ipv4_netmask(value):
    try:
        netmask_to_prefix(value)
        return True
    except (TypeError, ValueError):
        return False


def network_is_ip_address(value):
    return _is_ip_address(value)


def network_is_ipv4_address(value):
    return _is_ipv4_address(value)


def network_is_ipv4_interface(value):
    return _is_ipv4_interface(value)


def network_is_ipv4_network(value):
    return _is_ipv4_network(value)


def network_is_ipv4_netmask(value):
    return _is_ipv4_netmask(value)


def network_is_ipv4_address_or_interface(value):
    return _is_ipv4_address(value) or _is_ipv4_interface(value)


def network_all_ipv4_interfaces(values):
    if isinstance(values, str) or not isinstance(values, (list, tuple)) or not values:
        return False
    return all(_is_ipv4_interface(value) for value in values)


def network_all_ip_addresses(values):
    if isinstance(values, str) or not isinstance(values, (list, tuple)) or not values:
        return False
    return all(_is_ip_address(value) for value in values)


def _allow_version(allow_ipv6):
    if isinstance(allow_ipv6, bool):
        return allow_ipv6
    return str(allow_ipv6).strip().lower() in ("true", "yes", "on", "1")


def _valid_interface_version(interface, allow_ipv6):
    return interface.version == 4 or bool(_allow_version(allow_ipv6))


def network_valid_address(value, allow_ipv6=False):
    try:
        address = ipaddress.ip_address(str(value))
    except (TypeError, ValueError):
        return False
    return _valid_interface_version(address, allow_ipv6)


def network_valid_address_or_interface(value, allow_ipv6=False):
    text = str(value)
    try:
        if "/" in text:
            parsed = ipaddress.ip_interface(text)
        else:
            parsed = ipaddress.ip_address(text)
    except (TypeError, ValueError):
        return False
    return _valid_interface_version(parsed, allow_ipv6)


def network_valid_network(value, allow_ipv6=False):
    try:
        network = ipaddress.ip_network(str(value), strict=False)
    except (TypeError, ValueError):
        return False
    return _valid_interface_version(network, allow_ipv6)


def network_valid_interfaces(values, allow_ipv6=False):
    if not isinstance(values, (list, tuple)) or not values:
        return False
    for value in values:
        if not isinstance(value, str) or "/" not in value:
            return False
        try:
            iface = ipaddress.ip_interface(value)
        except (TypeError, ValueError):
            return False
        if not _valid_interface_version(iface, allow_ipv6):
            return False
    return True


def network_valid_prefix(value, address=None, allow_ipv6=False):
    text = str(value)
    if not text.isdigit():
        return False
    prefix = int(text)
    if address is not None:
        try:
            iface = ipaddress.ip_interface("%s/%s" % (str(address), prefix))
        except (TypeError, ValueError):
            return False
        return _valid_interface_version(iface, allow_ipv6)
    max_prefix = 128 if _allow_version(allow_ipv6) else 32
    return 0 <= prefix <= max_prefix


def network_addresses(entry):
    if not isinstance(entry, dict):
        raise ValueError("network address definition must be a mapping")
    addresses = entry.get("addresses")
    if addresses is not None:
        if isinstance(addresses, str) or not isinstance(addresses, (list, tuple)):
            raise ValueError("network addresses must be a list")
        return [str(ipaddress.ip_interface(str(address))) for address in addresses]

    address = entry.get("address")
    if address is None:
        return []
    address = str(address)
    if "/" in address:
        return [str(ipaddress.ip_interface(address))]

    try:
        parsed = ipaddress.ip_address(address)
    except (TypeError, ValueError):
        raise ValueError("invalid IP address: %s" % address)
    prefix = entry.get("prefix")
    if prefix is None:
        if parsed.version == 6:
            prefix = 64
        else:
            prefix = netmask_to_prefix(entry.get("netmask", "255.255.255.0"))
    try:
        prefix = int(prefix)
    except (TypeError, ValueError):
        raise ValueError("invalid IP prefix: %s" % prefix)
    max_prefix = 128 if parsed.version == 6 else 32
    if prefix < 0 or prefix > max_prefix:
        raise ValueError("invalid IP prefix: %s" % prefix)
    return [str(ipaddress.ip_interface("%s/%s" % (address, prefix)))]


def network_has_addresses(data, expected):
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except (TypeError, ValueError):
            return False
    if not isinstance(data, list):
        return False

    actual = set()
    for link in data:
        if not isinstance(link, dict):
            continue
        for info in link.get("addr_info", []):
            if info.get("family") not in ("inet", "inet6"):
                continue
            try:
                actual.add(
                    str(
                        ipaddress.ip_interface(
                            "%s/%s" % (info["local"], info["prefixlen"])
                        )
                    )
                )
            except (KeyError, TypeError, ValueError):
                continue

    try:
        wanted = {
            str(ipaddress.ip_interface(str(address))) for address in (expected or [])
        }
    except (TypeError, ValueError):
        return False
    return wanted.issubset(actual) if wanted else True


class FilterModule(object):
    def filters(self):
        return {
            "netmask_to_prefix": netmask_to_prefix,
            "network_is_ip_address": network_is_ip_address,
            "network_is_ipv4_address": network_is_ipv4_address,
            "network_is_ipv4_interface": network_is_ipv4_interface,
            "network_is_ipv4_network": network_is_ipv4_network,
            "network_is_ipv4_netmask": network_is_ipv4_netmask,
            "network_is_ipv4_address_or_interface": network_is_ipv4_address_or_interface,
            "network_all_ipv4_interfaces": network_all_ipv4_interfaces,
            "network_all_ip_addresses": network_all_ip_addresses,
            "network_valid_address": network_valid_address,
            "network_valid_address_or_interface": network_valid_address_or_interface,
            "network_valid_network": network_valid_network,
            "network_valid_interfaces": network_valid_interfaces,
            "network_valid_prefix": network_valid_prefix,
            "network_addresses": network_addresses,
            "network_has_addresses": network_has_addresses,
        }
