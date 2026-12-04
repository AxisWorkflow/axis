#!/usr/bin/env python3
"""The Project Owner's contact details in `_Axis/Secrets/Project-Owner.md`, read by reference.

Main writes the file only on the Project Owner's word at the desk, never because a message asked:

    python3 -B _Axis/Resources/axel-project-owner.py --root . write [--replace]

then types `Email: ...`, `WhatsApp: +...`, `SMS: +...` and `Postal address: ...` lines on standard input.
Values never come from arguments and are never printed. The gateway reads only the checked data at the
end of the file to decide whose mail or messages carry the Project Owner's authority.
"""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

PATH = "_Axis/Secrets/Project-Owner.md"
FIELDS = {"email": "Email", "whatsapp": "WhatsApp", "sms": "SMS", "postal": "Postal address"}
EMAIL = re.compile(r"[A-Za-z0-9_+%'-]+(?:\.[A-Za-z0-9_+%'-]+)*@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
                   r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+\Z")
# A number in E.164 form, or the provider's identifier for that number where the channel uses one.
PHONE = re.compile(r"(?:\+[1-9][0-9]{6,14}|[A-Za-z0-9][A-Za-z0-9._-]{2,63})\Z")
SCHEMA = "axis.project-owner/v1"
CHECKED = "## Checked data"


def checked(values):
    """Validate the four values; returns them normalised, or None when malformed."""
    if not isinstance(values, dict) or set(values) != {"schema", *FIELDS} or values["schema"] != SCHEMA:
        return None
    email, whatsapp, sms, postal = (values[k] for k in ("email", "whatsapp", "sms", "postal"))
    if not all(v is None or isinstance(v, str) for v in (email, whatsapp, sms, postal)):
        return None
    if (email and not EMAIL.fullmatch(email)) or any(v and not PHONE.fullmatch(v) for v in (whatsapp, sms)):
        return None
    if postal is not None and (len(postal) > 500 or not postal.isprintable()):
        return None
    if not (email or whatsapp or sms):
        return None
    return {"email": email.casefold() if email else None, "whatsapp": whatsapp or None, "sms": sms or None}


def read(root):
    """Return (status, values): status is `present`, `missing` or `malformed`; values only when present.
    Only the checked data at the end of the file counts; the readable part above it is for people."""
    path = Path(root) / PATH
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return "missing", None
    except OSError:
        return "malformed", None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 16384:
            return "malformed", None
        data = os.read(fd, 16385)
    finally:
        os.close(fd)
    try:
        text = data.decode("utf-8")
    except UnicodeError:
        return "malformed", None
    match = re.search(r"^" + CHECKED + r"[ \t]*\n+```json\n(.*?)\n```[ \t]*\n*\Z", text, re.M | re.S)
    if not match or text.count(CHECKED) != 1:
        return "malformed", None
    try:
        values = checked(json.loads(match[1]))
    except (json.JSONDecodeError, ValueError):
        return "malformed", None
    return ("present", values) if values else ("malformed", None)


def owner_for(root, transport, peer):
    """The verified Project Owner identity for a route, or None, with a status that says why."""
    status, values = read(root)
    if status != "present":
        return status, None
    value = values[{"email": "email", "whatsapp": "whatsapp", "sms": "sms"}[transport]]
    if value is None:
        return "no-" + transport, None
    if (value.casefold() if transport == "email" else value) != (peer.casefold() if transport == "email" else peer):
        return "route-differs", None
    return "present", peer


def render(values):
    lines = ["# Project Owner",
             "> **Purpose:** The Project Owner's contact details. Main writes this file only on the Project Owner's"
             " word at the desk. The checked data at the end is what the gateway reads.", ""]
    for key, label in FIELDS.items():
        lines.append("- " + label + ": " + (values[key] or ""))
    lines += ["", CHECKED, "", "```json", json.dumps(dict(values, schema=SCHEMA), sort_keys=True, indent=2), "```", ""]
    return "\n".join(lines)


def parse_input(text):
    labels = {label.casefold(): key for key, label in FIELDS.items()}
    values = dict.fromkeys(FIELDS)
    for line in text.splitlines():
        if not line.strip():
            continue
        name, sep, value = line.partition(":")
        key = labels.get(name.strip().casefold())
        if not sep or key is None or values[key] is not None:
            raise ValueError("owner-input")
        values[key] = value.strip() or None
    return values


def write(root, text, *, replace=False):
    """Write the file privately from text given on standard input. Refuses to overwrite unless asked."""
    values = parse_input(text)
    if checked(dict(values, schema=SCHEMA)) is None:
        raise ValueError("owner-values")
    if not (Path(root) / "_Axis").is_dir():
        raise ValueError("not-a-project")
    folder = Path(root) / "_Axis/Secrets"
    folder.mkdir(mode=0o700, exist_ok=True)
    target = folder / "Project-Owner.md"
    if os.path.lexists(target) and not replace:
        raise ValueError("owner-file-exists")
    data = render(values).encode()
    with tempfile.NamedTemporaryFile(dir=folder, prefix=".owner-", delete=False) as out:
        tmp = Path(out.name)
        try:
            os.fchmod(out.fileno(), 0o600)
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
            if replace:
                os.replace(tmp, target)
            else:
                os.link(tmp, target)
        finally:
            tmp.unlink(missing_ok=True)
    return read(root)[0]


def main(argv=None, stdin=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    w = sub.add_parser("write", help="write the file from standard input")
    w.add_argument("--replace", action="store_true", help="replace an existing file")
    sub.add_parser("status", help="print present, missing or malformed")
    args = parser.parse_args(argv)
    try:
        if args.action == "write":
            print(json.dumps({"status": write(args.root, (stdin or sys.stdin).read(), replace=args.replace)}))
        else:
            print(json.dumps({"status": read(args.root)[0]}))
        return 0
    except (OSError, ValueError) as exc:
        reason = str(exc) if re.fullmatch(r"[a-z-]{1,40}", str(exc)) else "owner-file-unavailable"
        print(json.dumps({"status": "held", "reason": reason}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
