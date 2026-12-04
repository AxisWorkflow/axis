#!/usr/bin/env python3
"""Retrieve one Twilio SMS, or handle one signed Twilio webhook POST, for a registered SMS route (axis-sms)."""

import argparse
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
import base64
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



def main(argv=None, *, input_bytes=None, host_factory=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-dir", required=True, type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("twilio-receive", help="look up one exact Twilio Message SID")
    one.add_argument("route")
    one.add_argument("--sid",required=True)
    callback = sub.add_parser("twilio-webhook", help="handle one signed Twilio POST through a configured CGI gateway")
    callback.add_argument("route")
    args = parser.parse_args(argv)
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
