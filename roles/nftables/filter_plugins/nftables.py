import ipaddress
import re

from ansible.errors import AnsibleFilterError

RAW_ACTION_RE = re.compile(
    r"(^|\s)(accept|drop|reject|jump|goto|return|dnat|snat|masquerade)(\s|$)"
)

ALIASES = {
    "from": "source_interface",
    "to": "destination_interface",
    "raw": "protocol_raw",
}

FILTER_ACTIONS = ("accept", "drop", "reject")
NAT_ACTIONS = ("dnat", "masquerade")
NAT_PORTS_KEYS = ("to_port", "destination_port", "source_port")
VALID_PROTOCOLS = {
    "tcp",
    "udp",
    "sctp",
    "dccp",
    "icmp",
    "igmp",
    "esp",
    "ah",
    "gre",
    "ospf",
}
PORT_PROTOCOLS = {"tcp", "udp", "sctp", "dccp"}
VALID_CT_STATES = {"new", "established", "related", "invalid", "untracked"}

ALLOWED_RULE_KEYS = {
    "source_interface",
    "destination_interface",
    "source_network",
    "destination_network",
    "source_group",
    "destination_group",
    "destination_host",
    "service",
    "protocol",
    "protocol_raw",
    "ports",
    "action",
    "chain",
    "source_port",
    "destination_port",
    "to_port",
    "dnat_to",
    "masquerade",
    "ct_state",
    "rules",
}


def _flatten(entries, inherited=None):
    inherited = inherited or {}
    for entry in entries or []:
        if not isinstance(entry, dict):
            raise AnsibleFilterError("nftables rule entries must be mappings")
        base = {key: value for key, value in entry.items() if key != "rules"}
        merged = {**inherited, **base}
        if "rules" in entry:
            if not isinstance(entry["rules"], list):
                raise AnsibleFilterError("nftables 'rules' must be a list")
            yield from _flatten(entry["rules"], merged)
        else:
            yield merged


def _apply_aliases(rule):
    result = dict(rule)
    for alias, key in ALIASES.items():
        if alias not in result:
            continue
        if key in result:
            raise AnsibleFilterError(f"nftables rule defines both '{alias}' and '{key}'")
        result[key] = result.pop(alias)
    return result


def _string_value(rule, key):
    value = rule.get(key)
    if not isinstance(value, str) or not value.strip():
        raise AnsibleFilterError(f"nftables rule key '{key}' must be a non-empty string")
    if "\n" in value or "\r" in value:
        raise AnsibleFilterError(f"nftables rule key '{key}' must be single-line")
    return value.strip()


def _port_value(value, key):
    if isinstance(value, bool):
        raise AnsibleFilterError(f"nftables rule key '{key}' must be a port number")
    if isinstance(value, int):
        port = value
    elif isinstance(value, str) and value.isdigit():
        port = int(value)
    else:
        raise AnsibleFilterError(f"nftables rule key '{key}' must be a port number")
    if port < 1 or port > 65535:
        raise AnsibleFilterError(f"nftables rule key '{key}' must be between 1 and 65535")
    return port


def _validate_rule(rule):
    unknown = set(rule) - ALLOWED_RULE_KEYS
    if unknown:
        raise AnsibleFilterError(
            "unknown nftables rule keys: %s" % ", ".join(sorted(unknown))
        )
    result = dict(rule)

    for key in (
        "source_interface",
        "destination_interface",
        "source_network",
        "destination_network",
        "source_group",
        "destination_group",
        "destination_host",
        "service",
        "chain",
        "dnat_to",
        "action",
    ):
        if key in result:
            result[key] = _string_value(result, key)

    if "protocol" in result:
        if not isinstance(result["protocol"], str):
            raise AnsibleFilterError("nftables rule key 'protocol' must be a string")
        if "\n" in result["protocol"] or "\r" in result["protocol"]:
            raise AnsibleFilterError("nftables rule key 'protocol' must be single-line")
        result["protocol"] = result["protocol"].strip().lower()

    if "protocol_raw" in result:
        raw = _string_value(result, "protocol_raw")
        if any(char in raw for char in ";#"):
            raise AnsibleFilterError(
                "nftables raw rule must be a single expression without ';' or '#'"
            )
        if RAW_ACTION_RE.search(raw):
            raise AnsibleFilterError(
                "nftables raw rule must not contain an action; set 'action' instead"
            )
        result["protocol_raw"] = raw

    if "masquerade" in result and not isinstance(result["masquerade"], bool):
        raise AnsibleFilterError("nftables rule key 'masquerade' must be a boolean")

    if "ports" in result:
        if not isinstance(result["ports"], list) or not result["ports"]:
            raise AnsibleFilterError("nftables rule key 'ports' must be a non-empty list")
        result["ports"] = [_port_value(port, "ports") for port in result["ports"]]

    for key in NAT_PORTS_KEYS:
        if key in result:
            result[key] = _port_value(result[key], key)

    if "ct_state" in result:
        if not isinstance(result["ct_state"], str) or not result["ct_state"].strip():
            raise AnsibleFilterError(
                "nftables rule key 'ct_state' must be a non-empty string"
            )
        tokens = [token.strip().lower() for token in result["ct_state"].split(",")]
        if not tokens or any(token not in VALID_CT_STATES for token in tokens):
            raise AnsibleFilterError(
                "nftables ct_state must only contain: %s"
                % ", ".join(sorted(VALID_CT_STATES))
            )
        result["ct_state"] = (
            tokens[0] if len(tokens) == 1 else "{ %s }" % ", ".join(tokens)
        )

    return result


def _resolve_protocol(rule, services):
    protocol = rule.get("protocol")
    service_name = rule.get("service")
    service = None
    if service_name is not None:
        if service_name not in services:
            raise AnsibleFilterError(
                f"nftables service '{service_name}' is not defined"
            )
        service = services[service_name]
        protocols = service.get("protocols") or {}
        if not isinstance(protocols, dict) or not protocols:
            raise AnsibleFilterError(
                f"nftables service '{service_name}' must define protocols"
            )
        if protocol is None:
            if len(protocols) != 1:
                raise AnsibleFilterError(
                    f"nftables service '{service_name}' defines several protocols, set 'protocol'"
                )
            protocol = list(protocols)[0]
        elif protocol not in protocols:
            raise AnsibleFilterError(
                f"nftables service '{service_name}' does not define protocol '{protocol}'"
            )
    if protocol is None:
        if "ports" in rule:
            raise AnsibleFilterError("nftables rule key 'ports' requires 'protocol'")
        return None, service
    if protocol not in VALID_PROTOCOLS:
        raise AnsibleFilterError(
            f"nftables protocol '{protocol}' is not supported, use a named protocol"
        )
    if ("ports" in rule or "source_port" in rule or "destination_port" in rule or "to_port" in rule) and protocol not in PORT_PROTOCOLS:
        raise AnsibleFilterError(
            f"nftables protocol '{protocol}' does not support ports, use tcp, udp, sctp or dccp"
        )
    return protocol, service


def _expand_dnat(rule, services, protocol):
    if "service" in rule or "ports" in rule:
        if "source_port" in rule:
            raise AnsibleFilterError(
                "nftables dnat rule cannot combine 'source_port' with 'service' or 'ports'"
            )
    if "to_port" in rule and "destination_port" in rule:
        raise AnsibleFilterError(
            "nftables dnat rule cannot define both 'to_port' and 'destination_port'"
        )
    ports = []
    if "ports" in rule:
        ports = list(rule["ports"])
    elif rule.get("service") is not None:
        ports = list((services[rule["service"]].get("protocols") or {}).get(protocol, []))
    if not ports:
        item = dict(rule)
        target_port = item.pop("to_port", None)
        if target_port is not None:
            item["destination_port"] = target_port
        return [item]
    expanded = []
    for port in ports:
        item = dict(rule)
        item.pop("to_port", None)
        item["source_port"] = port
        item["destination_port"] = rule.get("destination_port", rule.get("to_port", port))
        expanded.append(item)
    return expanded


def nftables_expand(entries, kind="generic", services=None):
    services = services or {}
    result = []
    for raw_rule in _flatten(entries):
        rule = _validate_rule(_apply_aliases(raw_rule))

        if "protocol_raw" in rule and any(
            key in rule
            for key in (
                "protocol",
                "service",
                "ports",
                "source_port",
                "destination_port",
                "to_port",
            )
        ):
            raise AnsibleFilterError(
                "nftables raw rule cannot be combined with structured protocol or port keys"
            )

        protocol, service = _resolve_protocol(rule, services)
        if protocol:
            rule["protocol"] = protocol
        if rule.get("service") is not None and "ports" in rule:
            raise AnsibleFilterError(
                "nftables rule cannot define both 'service' and 'ports'"
            )

        if kind == "nat":
            if "action" in rule:
                raise AnsibleFilterError(
                    "nftables NAT actions are derived from 'dnat_to' or 'masquerade'"
                )
            if rule.get("masquerade") and rule.get("dnat_to"):
                raise AnsibleFilterError(
                    "nftables NAT rule cannot use both 'masquerade' and 'dnat_to'"
                )
            if rule.get("masquerade"):
                if any(key in rule for key in NAT_PORTS_KEYS):
                    raise AnsibleFilterError(
                        "nftables masquerade does not support source or destination ports"
                    )
                rule["action"] = "masquerade"
                rule.setdefault("chain", "postrouting")
            elif rule.get("dnat_to"):
                rule["action"] = "dnat"
                rule.setdefault("chain", "prerouting")
                if any(key in rule for key in NAT_PORTS_KEYS) and protocol is None:
                    raise AnsibleFilterError(
                        "nftables dnat ports require a protocol or service"
                    )
            else:
                raise AnsibleFilterError(
                    "nftables NAT rule requires 'dnat_to' or 'masquerade: true'"
                )
            if rule["action"] not in NAT_ACTIONS:
                raise AnsibleFilterError(f"unknown nftables NAT action '{rule['action']}'")
        else:
            if "masquerade" in rule or "dnat_to" in rule:
                raise AnsibleFilterError(
                    "nftables NAT keywords are only valid in nftables_nat_rules"
                )
            if any(key in rule for key in NAT_PORTS_KEYS):
                raise AnsibleFilterError(
                    "nftables source/destination ports are only valid in nftables_nat_rules"
                )
            rule.setdefault("action", "accept")
            if rule["action"] not in FILTER_ACTIONS:
                raise AnsibleFilterError(
                    "filter nftables rules only support accept, drop and reject actions"
                )
            if kind != "generic":
                rule.setdefault("chain", kind)

        if "chain" not in rule:
            raise AnsibleFilterError("generic nftables rule requires 'chain'")
        if rule["action"] == "dnat":
            if service is not None:
                ports = (service.get("protocols") or {}).get(protocol, [])
                if "ports" not in rule and not ports:
                    raise AnsibleFilterError(
                        f"nftables service '{rule['service']}' defines no ports for '{protocol}'"
                    )
            result.extend(_expand_dnat(rule, services, protocol))
        else:
            result.append(rule)
    return result


def _valid_ipv4_address(value):
    try:
        ipaddress.IPv4Address(str(value))
        return True
    except (TypeError, ValueError):
        return False


def _valid_ipv4_network(value):
    try:
        ipaddress.IPv4Network(str(value), strict=False)
        return True
    except (TypeError, ValueError):
        return False


def nftables_valid_ipv4_address(value):
    return _valid_ipv4_address(value)


def nftables_valid_ipv4_network(value):
    return _valid_ipv4_network(value)


class FilterModule(object):
    def filters(self):
        return {
            "nftables_expand": nftables_expand,
            "nftables_valid_ipv4_address": nftables_valid_ipv4_address,
            "nftables_valid_ipv4_network": nftables_valid_ipv4_network,
        }
