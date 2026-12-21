#!/usr/bin/env python3
"""Operator-side connection of one dedicated Gmail mailbox by ordinary sign-in in the isolated browser.

Without an action the command checks the project settings and answers `ready-for-owner-sign-in`.
`--sign-in` opens Gmail in the isolated browser profile; signed out, Google shows its ordinary
sign-in page and the owner signs in there. `--verify` reads the signed-in mailbox, requires the
dedicated account, rechecks the project settings, writes the session file and prints its pin.
This command never types, reads or stores a password, cookie or token.
"""
import argparse
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile


CORE = Path(__file__).resolve().parents[2] / "Resources"  # this Plugin sits in _Axis/Plugins/{name}/


def sibling(name):
    """A core program from Resources, or this Plugin's own file when it is here."""
    path = Path(__file__).with_name(name + ".py")
    spec = importlib.util.spec_from_file_location(name, path if path.is_file() else CORE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


connectors = sibling("axel-connectors")
web = connectors.connector_module(Path(__file__).parent).gmail_web()
provider = connectors.io
SESSION = "gmail-session.json"


def require(ok):
    if not ok:
        raise ValueError("enrollment-held")


def save_exclusive(directory, description):
    data = json.dumps(description, sort_keys=True, separators=(",", ":")).encode()
    target = directory / SESSION
    with tempfile.NamedTemporaryFile(dir=directory, prefix=".enroll-", delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
            os.link(tmp, target)  # Never overwrite another session file or follow a target symlink.
        finally:
            tmp.unlink(missing_ok=True)
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    require(provider.private_bytes(target, 16384) == data)
    return hashlib.sha256(data).hexdigest()


def outside_projects(paths, roots):
    for value in paths:
        path = Path(value)
        for root in roots:
            require(path != root and root not in path.parents)


def main(argv=None, *, browser_factory=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-dir", type=Path, required=True)
    parser.add_argument("--route", help="registered private Gmail route")
    parser.add_argument("--account", help="optional expected dedicated mailbox")
    parser.add_argument("--cli", help="absolute path of the installed OpenClaw CLI")
    parser.add_argument("--openclaw-home", help="isolated OpenClaw profile home")
    parser.add_argument("--state-dir", help="isolated OpenClaw state directory")
    parser.add_argument("--config", help="isolated OpenClaw configuration file")
    parser.add_argument("--browser-profile", help="browser profile of the isolated OpenClaw profile")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--sign-in", action="store_true", help="open Google's sign-in page in the isolated browser")
    action.add_argument("--verify", action="store_true", help="verify the signed-in mailbox and write the session file")
    args = parser.parse_args(argv)
    browser = browser_factory or web.Browser
    try:
        host_api = sibling("axel-host")
        directory = host_api.private_directory(args.host_dir)
        # A project with access to its own files must never hold the operator's mailbox session.
        for parent in (directory, *directory.parents):
            require(not ((parent / "_Axis").is_dir() and
                         ((parent / "_Instructions").is_dir() or (parent / "_Axis/Flags").is_dir())))
        roots = []
        if os.path.lexists(directory / "registry.json"):
            registry = host_api.Host(directory).registry()
            for registration in registry["projects"].values():
                root = Path(registration["root"]).resolve()
                require(root != directory and root not in directory.parents and directory not in root.parents)
                roots.append(root)
        host = host_api.Host(directory)

        def current_binding():
            return host.gmail_binding(host.registry(), args.route, args.account)
        binding = current_binding()
        account = binding[0]
        target = directory / SESSION
        if os.path.lexists(target):
            pin = hashlib.sha256(provider.private_bytes(target, 16384)).hexdigest()
            state = "existing-unverified"
            if args.verify:
                description = web.session({"session_ref": str(target), "session_sha256": pin, "account": account})
                mailbox = web.Services().feed(browser(description))[0]
                require(mailbox.casefold() == account.casefold() and current_binding() == binding)
                state = "existing-verified"
            elif args.sign_in:
                state = "session-exists"
        else:
            values = (args.cli, args.openclaw_home, args.state_dir, args.config, args.browser_profile)
            if not all(values):
                print(json.dumps({"status": "gmail-connection-unavailable", "reason": "browser-session-options-required"}))
                return 2
            description = web.describe({"schema": web.SCHEMA, "cli": args.cli, "home": args.openclaw_home,
                                        "state": args.state_dir, "config": args.config,
                                        "browser_profile": args.browser_profile, "account": account}, account)
            outside_projects(values[:4], roots)
            pin, state = None, "ready-for-owner-sign-in"
            if args.sign_in:
                browser(description).open_sign_in()
                state = "sign-in-opened"
            elif args.verify:
                mailbox = web.Services().feed(browser(description))[0]
                require(mailbox.casefold() == account.casefold() and current_binding() == binding)
                pin, state = save_exclusive(directory, description), "mailbox-verified"
        print(json.dumps({"status": state, "account": account, "session_ref": str(target), "session_sha256": pin}))
        return 0
    except (OSError, KeyError, TypeError, ValueError) as exc:
        reason = "enrollment-or-mailbox-verification-failed"
        if isinstance(exc, web.ProviderError) and str(exc) in {
                "gmail-web-unavailable", "gmail-web-timeout", "gmail-web-tab-unavailable",
                "gmail-web-signed-out", "gmail-web-editor-open", "gmail-web-second-account",
                "gmail-primary-mailbox-mismatch", "gmail-web-page-unexpected", "gmail-web-structure-changed"}:
            reason = str(exc)
        print(json.dumps({"status": "held", "reason": reason}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
