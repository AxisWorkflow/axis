#!/usr/bin/env python3
"""Record dedicated channel identities and sign-in instructions for this project."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("coordination", Path(__file__).with_name("coordination.py"))
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)

PATH = "_Instructions/ASSISTANT.md"
BEGIN = "<!-- axis:assistant-accounts:v1 -->"
END = "<!-- axis:assistant-accounts:end -->"
HEADER = ["| Channel | Dedicated account | Provider method | How to authenticate |",
          "| --- | --- | --- | --- |"]
METHODS = {
    "email": {
        "google-workspace": "Sign in to the dedicated Google mailbox in the transport profile's browser. Verify the primary mailbox of that session before enabling monitoring.",
        "provider-app-password": "Axis ships no connector for this method: it needs your own connector Plugin for that mail service. Create a scoped app password in the dedicated mailbox using the provider's instructions and supply it through the operator store to that connector.",
    },
    "whatsapp": {
        "linked-device": "Pair only the dedicated WhatsApp account to the Axis transport profile. Verify the linked number and the intended conversation.",
    },
    "sms": {
        "carrier-api": "Use the dedicated line's two-way messaging provider. Verify the assigned sender, authenticated inbound delivery and a carrier reply.",
        "twilio": "Authorize the operator's messaging account. Verify the dedicated number belongs to that account and supports two-way SMS in the intended country.",
    },
}
EMAIL = re.compile(r"[A-Za-z0-9_+%'-]+(?:\.[A-Za-z0-9_+%'-]+)*@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+\Z")
PHONE = re.compile(r"\+[1-9][0-9]{1,14}\Z")


def check(channel, account, method):
    core.need(method in METHODS.get(channel, {}), "unsupported-account-method")
    if channel == "email":
        core.need(len(account) <= 254 and EMAIL.fullmatch(account), "use-a-dedicated-email-address")
    else:
        core.need(PHONE.fullmatch(account), "use-an-international-phone-number")


def accounts(text):
    if "<!-- axis:assistant-accounts:" not in text:
        return {}, None
    core.need(text.count("<!-- axis:assistant-accounts:") == 2 and text.count(BEGIN) == text.count(END) == 1, "ambiguous-account-section")
    match = re.search(r"^" + re.escape(BEGIN) + r"\n(.*?)\n" + re.escape(END) + r"$", text, re.M | re.S)
    core.need(match is not None, "malformed-account-section")
    lines = match[1].splitlines()
    core.need(lines[:2] == HEADER, "malformed-account-table")
    rows = {}
    for line in lines[2:]:
        cells = line.split(" | ")
        core.need(len(cells) == 4 and cells[0].startswith("| ") and cells[-1].endswith(" |"), "malformed-account-row")
        channel, account, method, hint = cells[0][2:], cells[1], cells[2], cells[3][:-2]
        check(channel, account, method)
        core.need(channel not in rows and hint == METHODS[channel][method], "review-account-row")
        rows[channel] = (account, method)
    return rows, match.span()


def configure(store, args):
    store.require_main()
    project = store.project_id()
    if args.action in ("show", "match"):
        rows, _ = accounts(store.io.read(PATH, optional=True) or "")
        if args.action == "match":
            check(args.channel, args.account, args.method)
            core.need(args.channel in rows, "channel-account-unconfigured")
            expected, method = rows[args.channel]
            # Other mail providers can treat the local part as case-sensitive.
            def identity(account):
                if args.channel != "email":
                    return account
                local, domain = account.split("@")
                return (local.casefold() if method == "google-workspace" else local, domain.casefold())
            core.need(method == args.method and identity(expected) == identity(args.account), "channel-account-mismatch")
            return {"project": project, "channel": args.channel, "status": "account-matches",
                    "scope": "identifier comparison only"}
        return describe(project, rows)
    with store.locked():
        old = store.io.read(PATH, optional=True)
        text = old if old is not None else "# Assistant\n"
        rows, span = accounts(text)
        if args.action == "set":
            check(args.channel, args.account, args.method)
            rows[args.channel] = (args.account, args.method)
        elif args.action == "clear":
            rows.pop(args.channel, None)
        if rows or span:
            lines = [BEGIN, *HEADER]
            for channel in METHODS:
                if channel in rows:
                    account, method = rows[channel]
                    lines.append(f"| {channel} | {account} | {method} | {METHODS[channel][method]} |")
            block = "\n".join([*lines, END])
            if span:
                updated = text[:span[0]] + block + text[span[1]:]
            else:
                updated = text + ("\n" if text.endswith("\n") else "\n\n") + block + "\n"
            if updated != text:
                store._replace(PATH, updated, core.digest(old) if old is not None else None)
    return describe(project, rows)


def describe(project, rows):
    return {"project": project, "accounts": {key: {"account": data[0], "method": data[1],
            "authentication": METHODS[key][data[1]]} for key, data in rows.items()},
            "scope": "desired project settings only; verify host identity, grants and delivery separately"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--session", required=True)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("show")
    for action in ("set", "match"):
        command = commands.add_parser(action)
        command.add_argument("channel", choices=METHODS)
        command.add_argument("account")
        command.add_argument("method")
    commands.add_parser("clear").add_argument("channel", choices=METHODS)
    args = parser.parse_args()
    try:
        store = core.Store(args.root, args.session)
        try:
            print(json.dumps(configure(store, args)))
        finally:
            store.io.close()
        return 0
    except (ValueError, OSError, core._START.Fault, core.CoordinationError) as error:
        print(json.dumps({"status": "held", "reason": getattr(error, "code", "unavailable")}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
