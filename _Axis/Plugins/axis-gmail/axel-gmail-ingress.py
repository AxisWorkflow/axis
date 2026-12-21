#!/usr/bin/env python3
"""Retrieve one Gmail message, or re-fetch recent inbox mail, for a registered Gmail route (axis-gmail)."""

import argparse
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
import base64
import errno
import hashlib
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from email import policy
from email.parser import BytesHeaderParser
import importlib.util
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import tempfile
import time
from urllib.parse import parse_qsl, urlsplit


CORE = Path(__file__).resolve().parents[2] / "Resources"  # this Plugin sits in _Axis/Plugins/{name}/


def core_file(filename):
    spec = importlib.util.spec_from_file_location(filename, CORE / (filename + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sibling = core_file
host_api = core_file("axel-host")
connectors = core_file("axel-connectors")
need = connectors.require
gmail = connectors.connector_module(Path(__file__).parent)
GMAIL_ID = gmail.GMAIL_ID


GMAIL = "gmail-web/v1"


def gmail_pin(host, route_name):
    _, route, settings, pin = host.qualification(route_name)
    need(route["transport"] == "email" and settings.get("driver") == GMAIL, "gmail-route-unqualified")
    return pin




# Only message-specific, definitive decisions may consume a queued observation.
# Host policy, credential, storage and unrecognized failures always leave it pending.
GMAIL_REFUSALS = frozenset({
    "gmail-echo-ignored", "gmail-message-quarantined", "gmail-outside-inbox", "mail-address-scope",
    "mail-audience-ambiguous", "mail-authentication-format", "mail-authentication-unverified",
    "mail-automatic-message", "mail-body-ambiguous", "mail-identity-unverified",
    "mail-mime-unsupported", "mail-reference-ambiguous", "unsupported-message-body",
})
GMAIL_ITEM_ATTEMPTS = 3
GMAIL_ITEM_ERRORS = frozenset({
    "gmail-message-unavailable", "gmail-message-format", "gmail-message-scope", "invalid-provider-time",
    "gmail-body-too-long", "gmail-body-unreadable",
})
GMAIL_RETRY_REASONS = frozenset({
    "session-review-changed", "private-session-unavailable", "invalid-private-session",
    "gmail-web-unavailable", "gmail-web-signed-out", "gmail-web-second-account", "gmail-web-page-unexpected",
    "gmail-web-structure-changed", "gmail-web-timeout", "gmail-web-tab-unavailable", "gmail-web-editor-mismatch",
    "gmail-request-scope",
    "gmail-primary-mailbox-mismatch", "gmail-route-unqualified", "gmail-route-changed",
    "gmail-history-route-changed", "gmail-history-storage", "gmail-monitor-start-required",
    "gmail-history-gap-reconcile-required", "gmail-history-format", "gmail-history-order",
    "gmail-history-no-progress", "gmail-search-format", "gmail-reconcile-window",
    "gmail-repair-window-changed", "gmail-monitor-action", "gmail-message-locator-required",
    "gmail-history-retry", "gmail-renew-pin-mismatch", "gmail-history-conversation-unavailable",
    "gmail-web-editor-open", "gmail-web-discard-unconfirmed",
    "gmail-history-confirmation-required", "gmail-message-too-large", "gmail-storage-full",
})


def gmail_reason(exc):
    if isinstance(exc, OSError) and exc.errno in {errno.ENOSPC, getattr(errno, "EDQUOT", errno.ENOSPC)}:
        return "gmail-storage-full"
    if isinstance(exc, sqlite3.Error) and (getattr(exc, "sqlite_errorcode", None) == getattr(sqlite3, "SQLITE_FULL", 13)
                                           or str(exc) == "database or disk is full"):
        return "gmail-storage-full"
    code = str(exc)
    return code if code in GMAIL_RETRY_REASONS or code in GMAIL_ITEM_ERRORS else "ingress-or-project-unavailable"


def gmail_scope(host, route, pin):
    need(gmail_pin(host, route) == pin, "gmail-route-changed")
    scope = host.authorize_monitor(route)
    need(scope.pin == pin and scope.connector.driver == GMAIL, "gmail-route-unqualified")
    return scope.connector


@contextmanager
def gmail_db(host):
    # Older monitor versions relied on the private parent for an existing cursor file.
    directory = Path(host.directory)
    info = directory.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
         and info.st_mode & 0o077 == 0, "gmail-history-storage")
    path = directory / "gmail-monitor.sqlite"
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        need(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1,
             "gmail-history-storage")
        if info.st_mode & 0o077:
            os.fchmod(fd, 0o600)
        with closing(sqlite3.connect(path, timeout=2)) as db:
            gmail_schema(db)
            yield db
    finally:
        os.close(fd)


def gmail_schema(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS cursors (route TEXT PRIMARY KEY, pin TEXT NOT NULL, cursor TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS gmail_routes (route TEXT PRIMARY KEY, pin TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS gmail_items (
            route TEXT NOT NULL, message TEXT NOT NULL, disposition TEXT NOT NULL DEFAULT 'pending',
            reason TEXT, UNIQUE(route, message));
        CREATE TABLE IF NOT EXISTS gmail_reads (
            route TEXT NOT NULL, pin TEXT NOT NULL, message TEXT NOT NULL, PRIMARY KEY(route,pin,message));
        CREATE TABLE IF NOT EXISTS gmail_item_retries (
            route TEXT NOT NULL, message TEXT NOT NULL, attempts INTEGER NOT NULL,
            due INTEGER NOT NULL, last_hold INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(route,message));
        CREATE TABLE IF NOT EXISTS gmail_retired (
            route TEXT NOT NULL, pin TEXT NOT NULL, new_pin TEXT NOT NULL, old_cursor TEXT,
            new_baseline TEXT NOT NULL, retired_at INTEGER NOT NULL, coverage TEXT NOT NULL,
            PRIMARY KEY(route,pin));
        CREATE INDEX IF NOT EXISTS gmail_work ON gmail_items(route, disposition);
    """)


@contextmanager
def gmail_transaction(db, host, route, pin):
    with db:
        db.execute("BEGIN IMMEDIATE")
        connector = gmail_scope(host, route, pin)
        db.execute("INSERT OR IGNORE INTO gmail_routes VALUES(?,?)", (route, pin))
        bindings = db.execute("SELECT pin FROM gmail_routes WHERE route=? UNION SELECT pin FROM cursors WHERE route=?",
                              (route, route)).fetchall()
        need(bindings == [(pin,)], "gmail-history-route-changed")
        yield connector
        need(gmail_pin(host, route) == pin, "gmail-route-changed")


def gmail_enqueue(db, route, ids):
    for message in ids:
        need(connectors.matches(GMAIL_ID, message), "gmail-message-locator-required")
        db.execute("INSERT INTO gmail_items(route, message) VALUES(?,?) ON CONFLICT(route,message) DO NOTHING",
                   (route, message))


def gmail_provider_error(exc):
    # The host and ingress load the same provider IO file under separate module instances.
    cls = type(exc)
    return isinstance(exc, connectors.ProviderError) or (
        cls.__name__ == connectors.ProviderError.__name__ and cls.__module__ == connectors.ProviderError.__module__
        and isinstance(exc, ValueError))


def gmail_item_failure(db, route, message, attempts, reason):
    attempts += 1
    parked = reason in {"gmail-message-too-large", "gmail-body-too-long", "gmail-body-unreadable"} or (
        attempts >= GMAIL_ITEM_ATTEMPTS)
    due = 0 if parked else int(time.time()) + 30 * 2 ** (attempts - 1)
    db.execute("""INSERT INTO gmail_item_retries(route,message,attempts,due) VALUES(?,?,?,?) ON CONFLICT(route,message)
                  DO UPDATE SET attempts=excluded.attempts,due=excluded.due""", (route, message, attempts, due))
    return "needs-review" if parked else "deferred"


def gmail_deliver(db, host, route, pin, message, *, operator_retry=False):
    """Commit one disposition. The host owns idempotency across an ingest/commit interruption."""
    with gmail_transaction(db, host, route, pin):
        state, reason = db.execute("SELECT disposition,reason FROM gmail_items WHERE route=? AND message=?",
                                   (route, message)).fetchone()
        retry_info = db.execute("SELECT attempts,due FROM gmail_item_retries WHERE route=? AND message=?",
                                (route, message)).fetchone()
        attempts, due = retry_info or (0, 0)
        scheduled = state == "deferred" and due <= time.time()
        requested = operator_retry and (state in {"deferred", "needs-review", "omitted"} or
                                        state == "refused" and reason == "gmail-outside-inbox")
        # "awaiting-origin" rows from an earlier release are retried: the origin proof is no longer required.
        if state in {"pending", "awaiting-origin"} or scheduled or requested:
            state = "pending"
            try:
                result = host.ingest(route, wire={"message": message}, expected_pin=pin)
            except Exception as exc:
                code = str(exc)
                if gmail_provider_error(exc) and code == "gmail-message-disappeared":
                    state, reason = "omitted", code
                elif gmail_provider_error(exc) and (code in GMAIL_ITEM_ERRORS or code == "gmail-message-too-large"):
                    reason = code
                    state = gmail_item_failure(db, route, message, attempts, reason)
                elif (isinstance(exc, ValueError) and type(exc).__name__ == "RouteError"
                      and code in {"filing-command", "filing-provenance", "filing-standalone-text-required"}):
                    state, reason = "refused", code
                elif gmail_provider_error(exc) and code == "gmail-web-unavailable":
                    # A browser call failure can also come from profile or a mailbox-wide outage.
                    # Confirm a fresh authorized read before treating it as local to this item.
                    connector = gmail_scope(host, route, pin)
                    connector.primary()
                    connector = gmail_scope(host, route, pin)
                    probe = connector.api("GET", "messages", {"maxResults": 1, "fields": "resultSizeEstimate"})
                    need(isinstance(probe, dict), "gmail-web-unavailable")
                    gmail_scope(host, route, pin)
                    reason = code
                    state = gmail_item_failure(db, route, message, attempts, reason)
                elif gmail_provider_error(exc) and code in GMAIL_REFUSALS:
                    state, reason = "refused", code
                else:
                    reason = gmail_reason(exc)
            else:
                if (isinstance(result, dict) and result.get("status") == "waiting-for-project"
                        and connectors.matches(connectors.HEX, result.get("event_key"))):
                    state, reason = "waiting-for-project", None
                elif (not isinstance(result, dict) or result.get("status") not in {"captured", "clarify"}
                        or not isinstance(result.get("capture_receipt"), str) or not result["capture_receipt"]):
                    reason = "ingress-or-project-unavailable"
                else:
                    state, reason = "captured", None
                if state in {"captured", "waiting-for-project"} and result.get("gmail_read") is True:
                    db.execute("INSERT OR IGNORE INTO gmail_reads VALUES(?,?,?)", (route, pin, message))
            if state == "pending" and reason == "ingress-or-project-unavailable":
                # Preserve an uncertain host outcome. On the next authorized poll, give other
                # observations a turn before asking this host to confirm the same item again.
                db.execute("""INSERT INTO gmail_item_retries(route,message,attempts,due,last_hold)
                              VALUES(?,?,0,0,?) ON CONFLICT(route,message)
                              DO UPDATE SET last_hold=excluded.last_hold""", (route, message, time.time_ns()))
            db.execute("UPDATE gmail_items SET disposition=?,reason=? WHERE route=? AND message=?",
                       (state, reason, route, message))
    if state in {"deferred", "needs-review"}:
        return {"status": state, "reason": reason}, 75
    if state in {"captured", "waiting-for-project"}:
        return {"status": state}, 0
    return {"status": "omitted" if state == "omitted" else "held", "reason": reason}, (75 if state == "pending" else 0)


def gmail_batch(host, route_name, ids, pin, *, operator_retry=False):
    """Stage the complete batch of message IDs before delivering any part of it."""
    results = []
    try:
        ids = tuple(ids)
        with gmail_db(host) as db:
            with gmail_transaction(db, host, route_name, pin):
                renewed = db.execute("SELECT 1 FROM gmail_retired WHERE route=? LIMIT 1", (route_name,)).fetchone()
                if renewed:
                    # A caller supplies the live pin, even for an ID observed before renewal.
                    # Only the new monitor's history or explicit gap search can admit an unknown ID.
                    admitted = [message for message in ids if db.execute(
                        "SELECT 1 FROM gmail_items WHERE route=? AND message=?", (route_name, message)).fetchone()]
                else:
                    gmail_enqueue(db, route_name, ids)
                    admitted = ids
            partial = len(ids) != len(admitted)
            redeliver = partial
            for message in admitted:
                row, retry = gmail_deliver(db, host, route_name, pin, message, operator_retry=operator_retry)
                results.append(row)
                if retry and row["status"] == "held":
                    return dict(status="held", results=results), retry
                partial = partial or bool(retry)
                redeliver = redeliver or (bool(retry) and (operator_retry or row["status"] != "needs-review"))
            if partial:
                result = dict(status="partial", results=results)
                if len(ids) != len(admitted):
                    result.update(reason="gmail-history-confirmation-required", unconfirmed=len(ids) - len(admitted))
                return result, 75 if redeliver else 0
        return dict(status="processed", results=results), 0
    except Exception as exc:
        return {"status": "held", "reason": gmail_reason(exc), "results": results}, 75


def main(argv=None, *, input_bytes=None, host_factory=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-dir", required=True, type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    gmail_one = sub.add_parser("gmail-receive", help="fetch one exact Gmail message ID from the dedicated mailbox")
    gmail_one.add_argument("route")
    gmail_one.add_argument("--message-id", required=True)
    recover = sub.add_parser("gmail-reconcile", help="re-fetch the owner's recent inbox mail after a missed poll")
    recover.add_argument("route")
    recover.add_argument("--days", type=int, default=2)
    args = parser.parse_args(argv)
    try:
        host = (host_factory or host_api.Host)(args.host_dir)
        code = 0
        if args.command == "gmail-receive":
            pin = gmail_pin(host, args.route)
            need(connectors.matches(GMAIL_ID, args.message_id), "gmail-message-locator-required")
            result, code = gmail_batch(host, args.route, [args.message_id], pin, operator_retry=True)
            if not code and result["results"][0]["status"] == "held":
                code = 65
        else:
            pin = gmail_pin(host, args.route)
            scope = host.authorize_monitor(args.route)
            need(scope.pin == pin and scope.connector.driver == GMAIL, "gmail-route-unqualified")
            ids, complete = scope.connector.recent(args.days)
            result, code = gmail_batch(host, args.route, ids, pin)
            # A truncated listing or provider-side retention can leave earlier mail uncovered.
            # Gmail's short recent search has no independent end-of-mailbox evidence.
            if getattr(getattr(scope.connector, "services", None), "inbox_pages", False) is True:
                complete = False
            result["listing_complete"] = complete
            result["complete"] = bool(complete and result["status"] == "processed" and
                                      all(row["status"] == "captured" for row in result["results"]))
            result["scope"] = "recent-listing-only"
            if not result["complete"]:
                result["next"] = "Check monitor status and continue the whole inbox scan with poll."
        print(json.dumps(result,sort_keys=True))
        return code
    except connectors.ProviderError as exc:
        # Permanent intake refusals carry a stable reason without the submitted words or addresses.
        reason = gmail_reason(exc)
        print(json.dumps({"status":"held","reason":reason}))
        return 75 if reason != "gmail-message-locator-required" else 65
    except Exception as exc:
        # An unavailable review, lease, target, local delivery or storage may be repaired and retried.
        print(json.dumps({"status": "held", "reason": gmail_reason(exc)}))
        return 75


if __name__ == "__main__":
    sys.exit(main())
