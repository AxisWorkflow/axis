#!/usr/bin/env python3
"""Retrieve one Twilio SMS, or handle one signed Twilio webhook POST, for a registered SMS route (axis-sms)."""

import argparse
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
import base64
import hashlib
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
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
sms = connectors.connector_module(Path(__file__).parent)


def verified_form(url, token, signature, raw):
    """Validate Twilio's URL-encoded POST format with every received parameter."""
    text = raw.decode("ascii")
    need(not re.search(r"%(?![0-9A-Fa-f]{2})", text), "invalid-webhook-encoding")
    pairs = parse_qsl(text, keep_blank_values=True, strict_parsing=True, errors="strict", max_num_fields=128)
    params = dict(pairs)
    need(len(params) == len(pairs) and all(re.fullmatch(r"[A-Za-z0-9_]+", k) for k in params),
         "ambiguous-webhook-fields")
    from twilio.request_validator import RequestValidator
    need(isinstance(signature, str) and signature.isascii()
         and RequestValidator(token).validate(url, params, signature),
         "invalid-webhook-signature")
    return params


def sms_callback(host, route_name, env, stream):
    """One CGI request on a fixed operator registration. Return only an HTTP status."""
    _, route, settings, pin = host.qualification(route_name)
    url = settings.get("webhook_url")
    if route["transport"] != "sms" or not url:
        return "503 Service Unavailable"
    if (env.get("REQUEST_METHOD") != "POST" or env.get("HTTPS", "").lower() != "on"
            or env.get("REQUEST_URI") != urlsplit(url).path or env.get("QUERY_STRING", "")
            or env.get("CONTENT_TYPE", "").partition(";")[0].lower() != "application/x-www-form-urlencoded"):
        return "400 Bad Request"
    length = env.get("CONTENT_LENGTH", "")
    if not re.fullmatch(r"[1-9][0-9]{0,4}", length) or int(length) > 65536:
        return "400 Bad Request"
    raw = stream.read(int(length))
    if len(raw) != int(length):
        return "400 Bad Request"
    token = connectors.io.password(settings)
    try:
        fields = verified_form(url, token, env.get("HTTP_X_TWILIO_SIGNATURE"), raw)
    except (ValueError, UnicodeError):
        return "403 Forbidden"
    sid = fields.get("MessageSid")
    if (not connectors.matches(sms.MESSAGE_SID, sid) or fields.get("AccountSid") != settings["account_sid"]
            or not connectors.matches(sms.PHONE, fields.get("From")) or fields.get("From") == settings["account"]
            or fields.get("To") != settings["account"]
            or fields.get("NumMedia") != "0"):
        return "403 Forbidden"
    # Independently fetch the actual SMS. Replayed callbacks share one project capture.
    host.ingest(route_name, wire={"sid": sid}, expected_pin=pin)
    return "200 OK"


def outcome(exc):
    """A stable reason without words, addresses or paths, and whether a retry can help."""
    if isinstance(exc, connectors.ProviderError):
        reason = str(exc)
        temporary = reason.startswith("private-")
        return (reason if re.fullmatch("[a-z0-9-]{1,80}", reason) else "invalid-delivery"), temporary
    return "ingress-or-project-unavailable", True



def held_outcome(exc):
    """outcome() for a provider refusal raised by any loaded copy of the connector core (the host loads its own)."""
    if type(exc).__name__ == "ProviderError" and not isinstance(exc, connectors.ProviderError):
        reason = str(exc)
        return (reason if re.fullmatch("[a-z0-9-]{1,80}", reason) else "invalid-delivery"), reason.startswith("private-")
    return outcome(exc)


def held_messages(host, route_name, days, fetch, *, now=None):
    """The texts of the last `days` days (1 to 7) at Twilio, each with its intake state; with `fetch`, take in every
    readable one not yet captured, oldest first. Stops at the first that can be retried, so order is kept.
    Returns (result, exit code): 0 when each listed text is captured or permanently refused, 75 otherwise."""
    _, route, _, pin = host.qualification(route_name)
    need(route["transport"] == "sms" and type(days) is int and 1 <= days <= 7, "twilio-held-window")
    connector = host.ingress_scope(route_name).connector
    need(hasattr(connector, "inbound_since"), "held-listing-unsupported")
    start = ((now or datetime.now(timezone.utc)) - timedelta(days=days)).date().isoformat()
    listed, complete = connector.inbound_since(start)
    states = host.intake_state(route_name, [m["sid"] for m in listed])
    rows = [dict(m, state="unreadable" if m["reason"] else states[m["sid"]]) for m in listed]
    stopped = False
    for row in rows:
        if not fetch or row["state"] in ("captured", "unreadable"):
            continue
        if stopped:
            row["state"] = "not-fetched"
            continue
        try:
            result = host.ingest(route_name, wire={"sid": row["sid"]}, expected_pin=pin)
            row["state"] = "captured" if result.get("capture_receipt") else result.get("status", "waiting")
        except Exception as exc:
            row["reason"], temporary = held_outcome(exc)
            row["state"] = "held" if temporary else "refused"
            stopped = temporary
    for row in rows:
        if row["reason"] is None:
            del row["reason"]
    pending = sum(row["state"] not in ("captured", "unreadable", "refused") for row in rows)
    summary = dict(route=route_name, since=start, complete=complete, listed=len(rows), pending=pending,
                   messages=rows, status="held" if stopped else "listed" if not fetch else "fetched")
    return summary, 0 if complete and not pending else 75


def main(argv=None, *, input_bytes=None, host_factory=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-dir", required=True, type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("twilio-receive", help="look up one exact Twilio Message SID")
    one.add_argument("route")
    one.add_argument("--sid",required=True)
    callback = sub.add_parser("twilio-webhook", help="handle one signed Twilio POST through a configured CGI gateway")
    callback.add_argument("route")
    held = sub.add_parser("twilio-held", help="list the texts of the last 1-7 days and whether each was taken in; "
                                              "--fetch takes in the rest, oldest first")
    held.add_argument("route")
    held.add_argument("--days", type=int, default=2)
    held.add_argument("--fetch", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "twilio-held":
        try:
            host = (host_factory or host_api.Host)(args.host_dir)
            result, code = held_messages(host, args.route, args.days, args.fetch)
            print(json.dumps(result, sort_keys=True))
            return code
        except Exception as exc:
            reason, temporary = held_outcome(exc)
            print(json.dumps({"status": "held", "reason": reason}))
            return 75 if temporary else 65
    if args.command == "twilio-webhook":
        try:
            host = (host_factory or host_api.Host)(args.host_dir)
            status = sms_callback(host, args.route, os.environ,
                                  input_bytes if input_bytes is not None else sys.stdin.buffer)
        except Exception:
            status = "503 Service Unavailable"
        print("Status: " + status + "\r\nContent-Type: text/xml; charset=utf-8\r\nCache-Control: no-store\r\n\r\n", end="")
        if status == "200 OK":
            print("<Response/>", end="")
        return 0
    try:
        host = (host_factory or host_api.Host)(args.host_dir)
        _, route, _, pin = host.qualification(args.route)
        need(route["transport"] == "sms" and connectors.matches(sms.MESSAGE_SID,args.sid),
             "twilio-message-locator-required")
        result = host.ingest(args.route,wire={"sid":args.sid},expected_pin=pin)
        print(json.dumps(result,sort_keys=True))
        return 0
    except connectors.ProviderError as exc:
        # Permanent intake refusals carry a stable reason without the submitted words or addresses.
        reason, temporary = outcome(exc)
        print(json.dumps({"status":"held","reason":reason}))
        return 75 if temporary else 65
    except Exception:
        # An unavailable review, lease, target or storage may be repaired and retried.
        print('{"status":"held","reason":"ingress-or-project-unavailable"}')
        return 75


if __name__ == "__main__":
    sys.exit(main())
