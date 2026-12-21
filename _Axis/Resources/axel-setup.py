#!/usr/bin/env python3
"""Inspect or record local Axel setup intent. Provider access stays with the gateway operator."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True


def load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


core = load("coordination")
PREFERENCES = "_Instructions/ASSISTANT.md"
BEGIN = "<!-- axis:axel-setup:v1 -->"
END = "<!-- axis:axel-setup:end -->"
CHANNELS = ("email", "whatsapp", "sms")
HISTORY = ("history", "history-originals", "history-private-backup", "history-import")
OPERATIONS = ("receive", "reply", "notify", "wake") + HISTORY
ENTRIES = ("axel", "openclaw")
ALIAS = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")


def check_request(row, project):
    core.need(type(row) is dict and set(row) == {"project", "channel", "route", "operation", "origin"},
              "invalid-setup-request")
    core.need(row["project"] == project and row["channel"] in CHANNELS and row["operation"] in OPERATIONS
              and row["origin"] in ENTRIES and isinstance(row["route"], str) and ALIAS.fullmatch(row["route"]),
              "invalid-setup-request")
    if row["operation"] in HISTORY:
        core.need(row["channel"] in ("email", "whatsapp") and
                  (row["operation"] not in ("history-originals", "history-import") or row["channel"] == "email"), "invalid-history-channel")
    return row["channel"], row["route"], row["operation"]


def read_preferences(text, project):
    """Replace only our delimited block. Malformed or foreign requests require reconciliation."""
    if text is None or (BEGIN not in text and END not in text):
        return [], None
    core.need(text.count(BEGIN) == text.count(END) == 1, "ambiguous-setup-block")
    match = re.search(r"^" + re.escape(BEGIN) + r"\n```json\n(.*?)\n```\n" + re.escape(END) + r"$",
                      text, flags=re.MULTILINE | re.DOTALL)
    core.need(match is not None, "malformed-setup-block")
    def unique(pairs):
        result = dict(pairs)
        core.need(len(result) == len(pairs), "duplicate-setup-field")
        return result
    rows = json.loads(match.group(1), object_pairs_hook=unique)
    core.need(type(rows) is list and len(rows) <= 256, "invalid-setup-requests")
    keys = [check_request(row, project) for row in rows]
    core.need(len(keys) == len(set(keys)), "duplicate-setup-request")
    return rows, match.span()


def update(store, action, row):
    with store.locked():
        store.require_main()
        project = store.project_id()
        old = store.io.read(PREFERENCES, optional=True)
        rows, span = read_preferences(old, project)
        if action == "local" and old is not None:
            return
        if action in ("request", "withdraw"):
            row = dict(row, project=project)
            key = check_request(row, project)
            found = next((r for r in rows if check_request(r, project) == key), None)
            if action == "request":
                if found is not None:
                    return
                core.need(len(rows) < 256, "too-many-setup-requests")
                rows.append(row)
            elif found is None:
                return
            else:
                rows.remove(found)
        text = old if old is not None else store.io.read("_Axis/Resources/Template-Assistant.md")
        if action != "local":
            block = BEGIN + "\n```json\n" + json.dumps(rows, indent=2) + "\n```\n" + END
            if span is None:
                text += ("" if text.endswith("\n") else "\n") + "\n" + block + "\n"
            else:
                text = text[:span[0]] + block + text[span[1]:]
        store._replace(PREFERENCES, text, core.digest(old) if old is not None else None)


def status(store):
    store.require_main()
    project = store.project_id()
    text = store.io.read(PREFERENCES, optional=True)
    rows, _ = read_preferences(text, project)
    return {"project": project, "local": "configured" if text is not None else "available",
            "requests": rows, "next": "inspect each requested route on the selected gateway" if rows else
            "choose local assistance or an external route"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--session", required=True)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("status")
    commands.add_parser("local")
    for command in ("request", "withdraw"):
        sub = commands.add_parser(command)
        sub.add_argument("channel", choices=CHANNELS)
        sub.add_argument("route")
        sub.add_argument("operation", choices=OPERATIONS)
        sub.add_argument("--origin", choices=ENTRIES, default="axel")
    args = parser.parse_args()
    try:
        store = core.Store(args.root, args.session)
        try:
            if args.action != "status":
                row = {key: getattr(args, key) for key in ("channel", "route", "operation", "origin")
                       if hasattr(args, key)}
                update(store, args.action, row)
            print(json.dumps(status(store), sort_keys=True))
        finally:
            store.io.close()
        return 0
    except (ValueError, OSError, core._START.Fault, core.CoordinationError) as error:
        print(json.dumps({"status": "held", "reason": getattr(error, "code", "invalid-or-unavailable-setup")}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
