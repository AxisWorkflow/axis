"""Private, optional standard-library I/O shared by the shipped connector Plugins."""
from __future__ import annotations

import base64
from contextlib import closing
import hashlib
import hmac
import http.client
import json
import os
from pathlib import Path
import sqlite3
import ssl
import stat
from urllib.parse import urlencode


class ProviderError(ValueError):
    """A short, operator-visible reason safe for a project log."""


def require(condition, code):
    if not condition:
        raise ProviderError(code)


def unique_object(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, "duplicate-provider-field")
        data[key] = value
    return data


def private_bytes(path, limit):
    """Read one bounded regular file from a host-owned private directory, without following links."""
    require(os.name == "posix" and hasattr(os, "O_NOFOLLOW"), "secure-private-store-unavailable")
    path = Path(path)
    require(path.is_absolute() and path.root == "/" and len(path.parts) >= 3
            and ".." not in path.parts, "private-path-required")
    folder_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open("/", folder_flags)
    try:
        for name in path.parts[1:-1]:
            parent = os.fstat(directory)
            require(parent.st_uid in {0, os.geteuid()} and
                    (parent.st_mode & 0o022 == 0 or
                     (parent.st_uid == 0 and parent.st_mode & stat.S_ISVTX)), "unsafe-host-directory")
            child = os.open(name, folder_flags, dir_fd=directory)
            os.close(directory)
            directory = child
        parent = os.fstat(directory)
        require(parent.st_uid == os.geteuid() and parent.st_mode & 0o077 == 0, "private-directory-required")
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as file:
            info = os.fstat(file.fileno())
            require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1
                    and info.st_mode & 0o077 == 0 and 0 < info.st_size <= limit, "private-file-required")
            data = file.read(limit+1)
            require(len(data) == info.st_size, "private-file-changed")
            return data
    finally:
        os.close(directory)


def private_json(path):
    try:
        value = json.loads(private_bytes(path, 2_000_000), object_pairs_hook=unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise ProviderError("private-delivery-unavailable") from None
    require(type(value) is dict, "invalid-private-delivery")
    return value


def password(settings):
    try:
        data = private_bytes(settings["credential_ref"], 4096)
        require(hmac.compare_digest(hashlib.sha256(data).hexdigest(), settings["credential_sha256"]),
                "credential-review-changed")
        value = data.decode("utf-8").removesuffix("\n")
    except (OSError, UnicodeError):
        raise ProviderError("private-credential-unavailable") from None
    require(value and all(c.isprintable() for c in value), "invalid-private-credential")
    return value


class Services:
    """The CLI uses these fixed operations. Tests inject replacements exclusively in code."""

    transport_io = "provider"

    def delivery(self, directory, locator):
        return private_json(Path(directory) / (locator + ".json"))

    def twilio(self, settings, method, path, fields=None, before_effect=None):
        secret = password(settings)
        basic = base64.b64encode((settings["account_sid"] + ":" + secret).encode()).decode()
        headers = {"Authorization":"Basic "+basic, "Accept":"application/json"}
        body = None
        if fields is not None:
            body = urlencode(fields).encode("ascii")
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        connection = http.client.HTTPSConnection("api.twilio.com", timeout=15, context=ssl.create_default_context())
        try:
            connection.connect()
            if method == "POST":
                password(settings)
                before_effect()
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            require(response.status == (201 if method == "POST" else 200), "twilio-response-unconfirmed")
            require(response.getheader("Content-Type","").split(";")[0].strip() == "application/json",
                    "twilio-response-format")
            payload = response.read(262145)
            require(len(payload) <= 262144, "twilio-response-size")
            return json.loads(payload, object_pairs_hook=unique_object)
        except (OSError, http.client.HTTPException, UnicodeError, json.JSONDecodeError):
            raise ProviderError("twilio-effect-unconfirmed") from None
        finally:
            connection.close()

    def gateway(self, settings, args, before_effect):
        # A reviewed host wrapper may supply a *fixed* installed CLI and attest its
        # result. The generic project process never searches PATH or starts a child.
        raise ProviderError("qualified-openclaw-host-required")

    def gmail_plan(self, settings, intent, packet_hash, proposed=None):
        """Retain original threading facts before sending. Deleted parent mail cannot erase the plan."""
        directory = Path(settings["session_ref"]).parent
        path = directory / "gmail-outbound.sqlite"
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            info = os.fstat(fd)
            require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1,
                    "private-plan-unavailable")
            if info.st_mode & 0o077:
                os.fchmod(fd, 0o600)
        finally:
            os.close(fd)
        with closing(sqlite3.connect(path, timeout=5)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS plans (
                intent TEXT PRIMARY KEY, packet TEXT NOT NULL, facts TEXT NOT NULL)""")
            if proposed is not None:
                db.execute("INSERT OR IGNORE INTO plans VALUES(?,?,?)",
                           (intent, packet_hash, json.dumps(proposed, sort_keys=True)))
            row = db.execute("SELECT packet,facts FROM plans WHERE intent=?", (intent,)).fetchone()
            if row is None:
                return None
            require(row[0] == packet_hash, "gmail-immutable-plan-conflict")
            facts = json.loads(row[1], object_pairs_hook=unique_object)
            require(proposed is None or proposed == facts, "gmail-immutable-plan-conflict")
            return facts


class GatewayCLI(Services):
    """Compose a pinned host CLI with a build-specific service receipt decoder.

    profile() returns current trusted binding facts. invoke(argv) runs the fixed
    executable/profile once and returns (exit_code, stdout_bytes). decode(stdout,
    argv) returns the correlated provider facts for this installed build, or None.
    These callables are supervisor code. JSON cannot supply any of them.
    """

    def __init__(self, *, profile, invoke, decode):
        require(all(callable(f) for f in (profile, invoke, decode)), "qualified-openclaw-host-required")
        self.profile = profile
        self.invoke = invoke
        self.decode = decode

    def gateway(self, settings, args, before_effect):
        current = self.profile()
        require(isinstance(current, dict) and current.get("channel") == "whatsapp"
                and current.get("account") == settings["account"] and current.get("peer") == settings["peer"]
                and current.get("private") is True and current.get("build_verified") is True,
                "gateway-binding-unverified")
        if any(arg.startswith("--reply-to=") for arg in args):
            require(current.get("quoted_reply_verified") is True, "gateway-quote-unavailable")
        before_effect()
        code, stdout = self.invoke(args)
        if type(code) is not int or code != 0 or not isinstance(stdout, bytes) or len(stdout) > 262144:
            return None
        return self.decode(stdout, args)
