#!/usr/bin/env python3
"""Gmail route check before activation: the owner's authenticated challenge, one fixed reply, the owner's one-word answer.

`prepare` shows the challenge, which carries the binding fingerprint. The owner emails it from the recorded Project
Owner address. `reply` checks that the challenge is the owner's (SPF, DKIM and DMARC aligned with that address, the
exact words, before it expires) and sends the fixed reply in its thread once. The reply names one word; the owner
answers with it, and `answer` checks that answer the same way and in the same thread. `reconcile` settles an
uncertain send without sending again."""
import argparse
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
from contextlib import closing
import importlib.util
import json
from pathlib import Path
import re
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
ASK = "To finish, answer this email with this one word only: {word}"
CHALLENGE_SECONDS = 1800  # the owner sends the challenge within 30 minutes of `prepare`
ANSWER_SECONDS = 1800  # and answers the fixed reply within 30 minutes of its sending
WORDS = ("amber", "anchor", "apple", "arrow", "aspen", "badge", "basil", "beacon", "birch", "bison", "breeze", "cabin",
         "candle", "canyon", "cedar", "cello", "clover", "comet", "copper", "coral", "crane", "delta", "ember", "fable",
         "falcon", "fern", "garnet", "glacier", "harbor", "hazel", "heron", "island", "jasmine", "juniper", "kettle",
         "lantern", "lemon", "maple", "marble", "meadow", "mango", "nectar", "oasis", "olive", "orchid", "otter",
         "pebble", "pepper", "pillar", "prairie", "quartz", "raven", "ribbon", "river", "saffron", "sparrow", "spruce",
         "thistle", "tiger", "tulip", "velvet", "violet", "walnut", "willow")
COLUMNS = {"reply": "TEXT", "word": "TEXT", "answer": "TEXT", "answer_expires": "INTEGER", "challenge_id": "TEXT"}


def fingerprint(row):
    """The first 16 characters of the route's binding fingerprint, which the project confirmed at enrollment."""
    return row["pin"][:16]


def reply_body(word):
    return BODY + "\n\n" + ASK.format(word=word)


def target(host, route):
    registry, row, mode, settings, identity = host.describe(route)
    require(mode == "reviewed" and row["audience"] == "private"
            and registry["routes"][route]["driver"] == "gmail-web/v1" and settings["driver"] == "gmail-web/v1"
            and settings["authserv_id"] == "mx.google.com", "gmail-pilot-registration")
    require(not (host.directory / ("review." + route + ".json")).exists(), "use-qualified-route")
    return row, settings, identity


def owner_mail(event, connector):
    """The event is the recorded Project Owner's own mail: private, SPF, DKIM and DMARC aligned, no attachment."""
    facts = event.get("facts") or {}
    require(event.get("audience") == "private" and facts.get("owner_verified") is True
            and facts.get("owner_check") == "verified" and str(event.get("sender", "")).casefold()
            == connector.peer.casefold(), "pilot-owner-unverified")
    require(not event.get("attachment_count"), "pilot-attachment")


def storage(host):
    file = host.directory / "gmail-pilot.sqlite"
    require(not file.is_symlink(), "pilot-storage")
    db = sqlite3.connect(file, timeout=5)
    db.execute("""CREATE TABLE IF NOT EXISTS trials (route TEXT, operation TEXT, target TEXT, challenge TEXT,
               expires INTEGER, state TEXT, parent TEXT, PRIMARY KEY(route,operation))""")
    present = {row[1] for row in db.execute("PRAGMA table_info(trials)")}
    for name, kind in COLUMNS.items():
        if name not in present:
            db.execute("ALTER TABLE trials ADD COLUMN " + name + " " + kind)
    db.commit()
    return db


def expired_unused(host, route, operation, shown, now):
    """A replacement requires a matching, expired preparation with no possible send."""
    require(isinstance(shown, dict) and shown.get("status") == "prepared", "pilot-preview-required")
    path = host.directory / "gmail-pilot.sqlite"
    require(path.is_file() and not path.is_symlink(), "pilot-storage")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5)) as db:
        trial = db.execute("""SELECT challenge,expires,state,parent,reply,challenge_id FROM trials
                              WHERE route=? AND operation=?""", (route, operation)).fetchone()
    require(trial and trial[2:] == ("prepared", None, None, None), "reconcile-reply-first")
    require(trial[0] == shown.get("email_body") and trial[1] == shown.get("expires_epoch")
            and now() >= trial[1], "challenge-active-or-changed")


def pilot(host, route, operation, action, *, message=None, services=None, now=time.time):
    require(isinstance(operation, str) and api.routing.ALIAS.fullmatch(operation), "pilot-operation")
    row, settings, identity = target(host, route)
    owner_status, owner = host.project_owner(host.registry(), row)
    require(owner_status == "present", "project-owner-unverified")
    deadline = [None]

    def guard():
        require(target(host, route)[2] == identity and (deadline[0] is None or now() < deadline[0]),
                "pilot-expired-or-changed")  # None: a lookup that never sends, after the window
    connector = connectors.open_connector("email", settings, before_effect=guard, services=services, before_request=guard,
                                          owner=owner)
    with closing(storage(host)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        trial = db.execute("""SELECT target,challenge,expires,state,parent,reply,word,answer,answer_expires,challenge_id
                              FROM trials WHERE route=? AND operation=?""", (route, operation)).fetchone()
        if trial is None:
            require(action == "prepare", "pilot-preview-required")
            challenge = "AXEL-TEST " + secrets.token_hex(16) + " " + fingerprint(row)
            trial = (identity, challenge, int(now()) + CHALLENGE_SECONDS, "prepared", None, None,
                     secrets.choice(WORDS), None, None, None)
            db.execute("""INSERT INTO trials(route,operation,target,challenge,expires,state,parent,reply,word,answer,
                          answer_expires,challenge_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", (route, operation, *trial))
        pinned, challenge, expires, state, parent, reply, word, answer, answer_expires, challenge_id = trial
        require(pinned == identity, "pilot-target-changed")
        deadline[0] = expires
        if action == "prepare":
            require(state == "prepared" and now() < expires, "pilot-expired-or-used")
            return {"status": state, "send_from": connector.peer, "send_to": connector.account,
                    "email_body": challenge, "fingerprint": fingerprint(row), "fixed_reply": reply_body(word),
                    "expires_epoch": expires}
        if action == "answer":
            deadline[0] = answer_expires or 0
            return answered(db, connector, route, operation, trial, message, now)
        if action == "reply" and state == "prepared":
            guard()
            event = connector.receive({"message": message})
            owner_mail(event, connector)
            words = event["body"].strip()
            if words != challenge:
                found = re.fullmatch(r"AXEL-TEST ([0-9a-f]{32}) ([0-9a-f]{16})", words)
                require(not (found and found[1] == challenge.split()[1]), "pilot-fingerprint-mismatch")
                raise connectors.ProviderError("pilot-challenge-mismatch")
            parent = event["id"]
            connector.remember_inbound(parent, message, identity)
            db.execute("UPDATE trials SET parent=?,challenge_id=?,state='uncertain' WHERE route=? AND operation=?",
                       (parent, parent, route, operation))
            db.commit()  # A second attempt can only look up this exact effect.
            first = True
        else:
            require(state in {"uncertain", "provider-accepted", "answered"}, "pilot-no-send-to-reconcile")
            first = False
        if state in ("provider-accepted", "answered"):
            return {"status": state, "answer_word": word, "answer_expires_epoch": answer_expires, "reply_message": reply}
        deadline[0] = None  # a lookup, which never sends, still settles the one send after the window
        packet = {"project": row["project"], "operation": "gmail-pilot." + challenge.split()[1],
                  "audience": "private", "pin": identity, "body": reply_body(word), "native_reply": {"in_reply_to": parent},
                  "destination": {"transport": "email", "account": connector.account, "conversation": connector.peer,
                                  "owner_peer": connector.peer}}
        intent = connectors.digest([packet["project"], packet["operation"]])
        if first:
            deadline[0] = expires
            receipt = connector.send(intent, packet)
        else:
            receipt = connector.lookup(intent, packet)
        if receipt is None:
            return {"status": "uncertain"}
        require(receipt.get("state") == "provider-accepted", "pilot-acceptance-unverified")
        answer_expires = int(now()) + ANSWER_SECONDS
        db.execute("""UPDATE trials SET state='provider-accepted',reply=?,answer_expires=?
                      WHERE route=? AND operation=?""", (receipt["provider_id"], answer_expires, route, operation))
        return {"status": "provider-accepted", "answer_word": word, "answer_expires_epoch": answer_expires,
                "reply_message": receipt["provider_id"]}


def answered(db, connector, route, operation, trial, message, now):
    """The owner's one-word answer: their authenticated mail, in reply to the fixed reply, before it expires."""
    _, _, _, state, parent, reply, word, answer, answer_expires, challenge_id = trial
    if state == "answered":
        return {"status": "answered", "owner_messages": [challenge_id, answer],
                "verdicts": {"challenge": "verified", "answer": "verified"}}
    require(state == "provider-accepted" and reply, "pilot-reply-not-accepted")
    require(now() < answer_expires, "pilot-answer-expired")
    event = connector.receive({"message": message})
    owner_mail(event, connector)
    require(event.get("in_reply_to") == reply, "pilot-answer-not-in-thread")
    first = next((line for line in event["body"].splitlines() if line.strip()), "")
    require(first.strip().strip(".!").strip().casefold() == word, "pilot-answer-mismatch")
    db.execute("UPDATE trials SET state='answered',answer=? WHERE route=? AND operation=?",
               (event["id"], route, operation))
    return {"status": "answered", "owner_messages": [challenge_id, event["id"]],
            "verdicts": {"challenge": "verified", "answer": "verified"}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-dir", required=True, type=Path)
    parser.add_argument("action", choices=["prepare", "reply", "reconcile", "answer"])
    parser.add_argument("route")
    parser.add_argument("operation")
    parser.add_argument("--message-id")
    args = parser.parse_args()
    try:
        require((args.action in ("reply", "answer")) == bool(args.message_id), "pilot-message-id")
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
