#!/usr/bin/env python3
"""Owning Main manages per-operation grants for its project and an exact enrolled route."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import secrets

spec = importlib.util.spec_from_file_location("axel_setup", Path(__file__).with_name("axel-setup.py"))
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)
core = setup.core
RESOURCE = "_Axis/SURFACES.md"
PREFIX = "axel-operation/v1"
HEX = re.compile(r"[0-9a-f]{64}\Z")


def read(store, project, route, binding, surface):
    text = store.io.read(RESOURCE, optional=True)
    if text is None:
        return None, {}
    grants = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts or parts[0] != PREFIX:
            continue
        core.need(len(parts) == 7 and parts[1] == project and setup.ALIAS.fullmatch(parts[2])
                  and HEX.fullmatch(parts[3]) and setup.ALIAS.fullmatch(parts[4])
                  and parts[5] in setup.OPERATIONS and HEX.fullmatch(parts[6]), "malformed-axel-operation")
        if parts[2:5] == [route, binding, surface]:
            op = parts[5]
            core.need(op not in grants, "duplicate-axel-operation")
            grants[op] = parts[6]
    return text, grants


def change(store, action, channel, route, binding, surface, operation):
    with store.locked():
        store.require_main()
        project = store.project_id()
        core.need(setup.ALIAS.fullmatch(route) and HEX.fullmatch(binding) and setup.ALIAS.fullmatch(surface)
                  and operation in setup.OPERATIONS, "invalid-axel-operation")
        text, grants = read(store, project, route, binding, surface)
        core.need(text is not None, "enroll-project-surface-first")
        if action == "grant":
            declared = core._START.Admission(store.root).surfaces().get(surface)
            core.need(declared and declared[0]["name"] in ("Assistant", "Axel"), "enroll-project-surface-first")
            rows, _ = setup.read_preferences(store.io.read(setup.PREFERENCES, optional=True), project)
            core.need(any(row["channel"] == channel and row["route"] == route and row["operation"] == operation for row in rows),
                      "project-operation-request-required")
            if operation not in grants:
                grant = " ".join((PREFIX, project, route, binding, surface, operation, secrets.token_hex(32)))
                store._replace(RESOURCE, text.rstrip("\n") + "\n\n" + grant + "\n", core.digest(text))
        else:
            core.need(action == "revoke", "invalid-grant-action")
            if operation in grants:
                expected = [PREFIX, project, route, binding, surface, operation, grants[operation]]
                updated = "".join(line for line in text.splitlines(keepends=True) if line.split() != expected)
                store._replace(RESOURCE, updated, core.digest(text))
        return {"operations": sorted(read(store, project, route, binding, surface)[1])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--session", required=True)
    parser.add_argument("action", choices=["grant", "revoke"])
    parser.add_argument("channel", choices=setup.CHANNELS)
    parser.add_argument("route")
    parser.add_argument("binding")
    parser.add_argument("surface")
    parser.add_argument("operation", choices=setup.OPERATIONS)
    args = parser.parse_args()
    store = core.Store(args.root, args.session)
    try:
        print(json.dumps(change(store, args.action, args.channel, args.route, args.binding, args.surface, args.operation)))
        return 0
    except (core.CoordinationError, ValueError, OSError) as exc:
        print(json.dumps({"status": "held", "reason": getattr(exc, "code", "grant-unavailable")}))
        return 2
    finally:
        store.io.close()


if __name__ == "__main__":
    raise SystemExit(main())
