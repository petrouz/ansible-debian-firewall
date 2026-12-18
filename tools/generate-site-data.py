#!/usr/bin/env python3
"""Generate website/data/roles.json from role argument specs and defaults."""

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ROLES = ROOT / "roles"
OUTPUT = ROOT / "website" / "data" / "roles.json"


def load(path):
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text()) or {}


def main():
    data = {}
    for role in sorted(p for p in ROLES.iterdir() if p.is_dir()):
        spec = load(role / "meta" / "argument_specs.yml")
        main_spec = (spec.get("argument_specs") or {}).get("main") or {}
        defaults = load(role / "defaults" / "main.yml")
        options = []
        for name, option in sorted((main_spec.get("options") or {}).items()):
            option = option or {}
            default = defaults.get(name, option.get("default"))
            if isinstance(default, (dict, list)):
                default = json.dumps(default, ensure_ascii=False)
            options.append(
                {
                    "name": name,
                    "type": option.get("type", "str"),
                    "default": "" if default is None else str(default),
                    "description": " ".join(str(option.get("description", "")).split()),
                }
            )
        data[role.name] = {
            "description": " ".join(str(main_spec.get("short_description", "")).split()),
            "options": options,
        }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {OUTPUT.relative_to(ROOT)} with {len(data)} roles")


if __name__ == "__main__":
    main()
