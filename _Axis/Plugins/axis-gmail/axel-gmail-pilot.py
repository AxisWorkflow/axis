#!/usr/bin/env python3
"""Operator-controlled Gmail qualification before activation: one fixed reply to an owner challenge."""
import argparse
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
from contextlib import closing
import importlib.util
import json
from pathlib import Path
import secrets
import sqlite3
import sys
import time

CORE = Path(__file__).resolve().parents[2] / "Resources"  # this Plugin sits in _Axis/Plugins/{name}/
spec = importlib.util.spec_from_file_location("axel_host", CORE / "axel-host.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)
connectors = api.sibling("axel-connectors")
require = api.need
BODY = "Axel received your gateway test in this conversation."


def target(host, route):
    registry, row, mode, settings, identity = host.describe(route)
    require(mode == "reviewed" and row["audience"] == "private"
            and registry["routes"][route]["driver"] == "gmail-web/v1" and settings["driver"] == "gmail-web/v1"
            and settings["authserv_id"] == "mx.google.com", "gmail-pilot-registration")
    require(not (host.directory / ("review." + route + ".json")).exists(), "use-qualified-route")
    return row, settings, identity


def pilot(host, route, operation, action, *, message=None, services=None):
    require(isinstance(operation, str) and api.routing.ALIAS.fullmatch(operation), "pilot-operation")
    row, settings, identity = target(host, route)
    def guard():
        require(target(host, route)[2] == identity and time.time() < expires, "pilot-expired-or-changed")
    connector = connectors.open_connector("email", settings, before_effect=guard, services=services, before_request=guard)
    file = host.directory / "gmail-pilot.sqlite"
    require(not file.is_symlink(), "pilot-storage")
    with closing(sqlite3.connect(file, timeout=5)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS trials (route TEXT, operation TEXT, target TEXT, challenge TEXT,
                   expires INTEGER, state TEXT, parent TEXT, PRIMARY KEY(route,operation))""")
        db.execute("BEGIN IMMEDIATE")
        trial = db.execute("SELECT target,challenge,expires,state,parent FROM trials WHERE route=? AND operation=?",
                           (route, operation)).fetchone()
        if trial is None:
            require(action == "prepare", "pilot-preview-required")
            trial = (identity, "AXEL-TEST " + secrets.token_hex(16), int(time.time()) + 1800, "prepared", None)
            db.execute("INSERT INTO trials VALUES(?,?,?,?,?,?,?)", (route, operation, *trial))
        pinned, challenge, expires, state, parent = trial
        require(pinned == identity, "pilot-target-changed")
        if action == "prepare":
            require(state == "prepared" and time.time() < expires, "pilot-expired-or-used")
            return {"status": state, "send_from": connector.peer, "send_to": connector.account,
                    "email_body": challenge, "fixed_reply": BODY, "expires_epoch": expires}
        if action == "reply" and state == "prepared":
            guard()
            event = connector.receive({"message": message})
            require(event.get("audience") == "private" and event["body"].strip() == challenge and not event.get("attachment_count"),
                    "pilot-challenge-mismatch")
            parent = event["id"]
            connector.remember_inbound(parent, message, identity)
            db.execute("UPDATE trials SET parent=?,state='uncertain' WHERE route=? AND operation=?",
                       (parent, route, operation))
            db.commit()  # A second operator can only look up this exact effect.
            first = True
        else:
            require(state in {"uncertain", "provider-accepted"}, "pilot-no-send-to-reconcile")
            first = False
        if state == "provider-accepted":
            return {"status": state, "human_receipt": "operator-observation-required"}
        packet = {"project": row["project"], "operation": "gmail-pilot." + challenge.split()[1],
                  "audience": "private", "pin": identity, "body": BODY, "native_reply": {"in_reply_to": parent},
                  "destination": {"transport": "email", "account": connector.account, "conversation": connector.peer,
                                  "owner_peer": connector.peer}}
        intent = connectors.digest([packet["project"], packet["operation"]])
        receipt = connector.send(intent, packet) if first else connector.lookup(intent, packet)
        if receipt is None:
            return {"status": "uncertain"}
        require(receipt.get("state") == "provider-accepted", "pilot-acceptance-unverified")
        db.execute("UPDATE trials SET state='provider-accepted' WHERE route=? AND operation=?", (route, operation))
        return {"status": "provider-accepted", "human_receipt": "operator-observation-required"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-dir", required=True, type=Path)
    parser.add_argument("action", choices=["prepare", "reply", "reconcile"])
    parser.add_argument("route")
    parser.add_argument("operation")
    parser.add_argument("--message-id")
    args = parser.parse_args()
    try:
        require((args.action == "reply") == bool(args.message_id), "pilot-message-id")
        result = pilot(api.Host(args.host_dir), args.route, args.operation, args.action, message=args.message_id)
        print(json.dumps(result))
        return 0
    except (ValueError, OSError, sqlite3.Error) as exc:
        reason = str(exc)
        print(json.dumps({"status": "held", "reason": reason if api.re.fullmatch("[a-z0-9-]{1,80}", reason)
                          else "pilot-unavailable"}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
