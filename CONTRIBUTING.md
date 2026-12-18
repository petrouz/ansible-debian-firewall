# Contributing

## Requirements

- ansible-lint
- yamllint

## Before submitting

```bash
ansible-lint
yamllint -d relaxed .
ansible-playbook -i inventories/example/hosts.yml site.yml --syntax-check
```

## Role structure

Each role must:
- Have a `defaults/main.yml` with all variables documented
- Have a `meta/main.yml` with author, description and license
- Be idempotent
- Pass ansible-lint with no violations
- Support both standalone and HA modes when applicable
- Document every variable in `defaults/main.yml` and in `meta/argument_specs.yml`

## Shared variables

Variables read by more than one role are listed in `docs/variables-partagees.md`. Do not add a role dependency in `meta/main.yml` only to share a variable, document it instead.

## Website

`website/` holds a single static `index.html` deployed by `.github/workflows/pages.yml` on every push to `main`. Keep it to one page: presentation, quickstart and configuration, with links to the repository for the details. It has no build source, so it must be updated by hand when the roles change. The variable table is generated: run `python3 tools/generate-site-data.py` after changing a role, and commit `website/data/roles.json`. CI fails when the file is out of date.
