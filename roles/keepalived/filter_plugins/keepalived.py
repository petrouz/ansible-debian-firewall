import ipaddress

__metaclass__ = type


def keepalived_valid_ip(value, prefix=None):
    if value is None or isinstance(value, bool):
        return False
    text = str(value)
    if not text or text != text.strip() or "/" in text:
        return False
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return False
    if prefix is None:
        return True
    prefix_text = str(prefix)
    if not prefix_text.isdigit():
        return False
    prefix_value = int(prefix_text)
    max_prefix = 32 if address.version == 4 else 128
    return 1 <= prefix_value <= max_prefix


class FilterModule(object):
    def filters(self):
        return {"keepalived_valid_ip": keepalived_valid_ip}
