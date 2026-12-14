"""Set-up helper of the axis-whatsapp route: prepares an OpenClaw profile used by Axis alone for one dedicated
WhatsApp account, and checks it. It never touches the default OpenClaw profile or its gateway.

  axel-whatsapp-setup.py configure --profile NAME --account ID --peer +E164 --route ROUTE --host-dir SERVICE
                                   [--port N] [--openclaw PATH] [--python PATH] [--dry-run]
  axel-whatsapp-setup.py check --host-dir SERVICE --route ROUTE
  axel-whatsapp-setup.py set-pin --host-dir SERVICE --route ROUTE --pin HEX

`configure` writes these OpenClaw settings with `openclaw --profile NAME config patch` (checked by OpenClaw first):
- the account admits a one-to-one message from anyone, so the axis-whatsapp extension sees it; never the
  account's own messages (`selfChatMode: false`); groups keep the policy they have (closed when none is set);
- the axis-whatsapp extension, enrolled for the account, the Project Owner's number, the route and the service
  directory; it takes each one-to-one message before any agent;
- the fail-closed settings, so that no agent answers a one-to-one message if the extension is stopped: automatic
  replies to WhatsApp one-to-one chats are denied, chat commands are off on WhatsApp, and the default agent is
  `axis-hold`, whose only model is a local address where nothing listens and which may use no tool;
- no acknowledgement reaction; the gateway on loopback at the given port.
It then writes `whatsapp-service.ROUTE.json` (mode 0600) in the service directory for the reply program.
`check` prints the reply program's measurement of the profile and the health of OpenClaw's own databases for the profile,
and exits 0 only when every setting is in place and every database reads as sound. Run it after linking the account and
after each start of the profile's gateway.
`set-pin` writes the route's qualified pin into the extension's settings once the route is approved; it refuses while an
OpenClaw database of the profile is unsound, because OpenClaw then answers any sender with its own error text before the
extension sees the message.
"""
import argparse
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
import contextlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("axel_whatsapp_reply", HERE / "axel-whatsapp-reply.py")
reply = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reply)
need, Refused = reply.need, reply.Refused
PERSONAL_PORT = 18789  # the default OpenClaw gateway port: never used for the Axis profile
PLACEHOLDER_PIN = "0" * 64  # until the route is approved: every message is kept, none is taken in
HEX = re.compile(r"[0-9a-f]{64}\Z")
LOCKED = re.compile(r"database is locked|database table is locked|busy", re.I)  # SQLite's answers for a held lock


def run_openclaw(service, *args, stdin=None, runner=subprocess.run):
    argv, env = reply.openclaw_command(service, *args)
    done = runner(argv, env=env, input=stdin, capture_output=True, timeout=180, shell=False)
    return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")


def config_path(service, runner=subprocess.run):
    code, out, err = run_openclaw(service, "config", "file", "--json", runner=runner)
    need(code == 0, "openclaw-unavailable")
    path = Path(json.loads(out)["path"])
    # A named profile lives in its own folder `.openclaw-NAME`; the default profile's `.openclaw` is never used.
    need(path.is_absolute() and path.parent.name == ".openclaw-" + service["profile"], "not-a-separate-profile")
    return path


def read_config(path):
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as stream:
        value = json.load(stream)
    need(isinstance(value, dict), "openclaw-config-unreadable")
    return value


def patch(config, service, host_dir, port, python):
    """The settings this helper owns, as an OpenClaw config patch over the profile's current config."""
    whatsapp = (config.get("channels") or {}).get("whatsapp") or {}
    accounts = whatsapp.get("accounts") or {}
    need(set(accounts) <= {service["account"]}, "profile-has-another-whatsapp-account")
    current = accounts.get(service["account"]) or {}
    hold_binding = reply.hold_binding(service["account"])
    bindings = [hold_binding] + [b for b in (config.get("bindings") or []) if not reply.competes(b, service["account"])
                                 and b != hold_binding]
    rules = ((config.get("session") or {}).get("sendPolicy") or {}).get("rules") or []
    plugins = config.get("plugins") or {}
    paths = [str(HERE / "openclaw-axis-whatsapp")] + [p for p in ((plugins.get("load") or {}).get("paths") or [])
                                                     if p != str(HERE / "openclaw-axis-whatsapp")]
    extension = ((plugins.get("entries") or {}).get(reply.EXTENSION) or {}).get("config") or {}
    value = {
        "gateway": {"mode": "local", "bind": "loopback", "port": port},
        "channels": {"whatsapp": {"enabled": True, "accounts": {service["account"]: {
            "enabled": True, "dmPolicy": "open", "allowFrom": ["*"], "selfChatMode": False,
            "groupPolicy": current.get("groupPolicy", "disabled")}}}},
        "session": {"dmScope": reply.DM_SCOPE, "sendPolicy": {
            "default": "allow", "rules": reply.DENY_RULES + [r for r in rules if r not in reply.DENY_RULES]}},
        "commands": {"allowFrom": {"whatsapp": []}},
        "messages": {"ackReactionScope": "none"},
        "models": {"providers": {reply.HOLD_AGENT: {
            "baseUrl": "http://127.0.0.1:9/v1", "api": "openai-completions", "apiKey": "none",
            "models": [{"id": "none", "name": "Holds messages; never answers"}]}}},
        "agents": {"defaults": {"model": reply.HOLD_MODEL}, "entries": {reply.HOLD_AGENT: {
            "name": "Axis hold", "model": reply.HOLD_MODEL, "tools": {"deny": ["*"]}}}},
        "bindings": bindings,
        "plugins": {"load": {"paths": paths}, "entries": {reply.EXTENSION: {"enabled": True, "config": {
            "account": service["account"], "peer": service["peer"], "route": service["route"],
            "pin": extension.get("pin", PLACEHOLDER_PIN), "python": python,
            "intake": str(HERE / "axel-openclaw-phone.py"), "hostDir": str(host_dir)}}}},
    }
    if isinstance(plugins.get("allow"), list) and reply.EXTENSION not in plugins["allow"]:
        value["plugins"]["allow"] = plugins["allow"] + [reply.EXTENSION]
    return value


def write_private(path, value):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, prefix=".setup-", delete=False, encoding="utf-8") as out:
        os.fchmod(out.fileno(), 0o600)
        json.dump(value, out, indent=2, sort_keys=True)
        out.write("\n")
    os.replace(out.name, path)


def configure(args, runner=subprocess.run):
    host_dir = Path(args.host_dir)
    need(host_dir.is_absolute() and host_dir.is_dir() and not host_dir.stat().st_mode & 0o077, "service-directory")
    need(reply.PROFILE.fullmatch(args.profile) is not None and args.profile != "default", "profile-name")
    need(reply.ACCOUNT.fullmatch(args.account) is not None, "account-name")
    need(reply.PHONE.fullmatch(args.peer) is not None, "owner-number")
    need(1024 < args.port < 65536 and args.port != PERSONAL_PORT, "gateway-port")
    if args.openclaw is None:  # REV F11: no fixed install place; the openclaw on the PATH, named plainly when there is none
        found = shutil.which("openclaw")
        need(found is not None, "openclaw-not-found: OpenClaw is not installed or not on the PATH; give its full path with --openclaw")
        args.openclaw = os.path.abspath(found)
    need(Path(args.openclaw).is_absolute() and Path(args.python).is_absolute(), "absolute-programs")
    package = Path(os.path.realpath(args.openclaw)).parent if args.package is None else Path(args.package)
    need((package / "package.json").is_file(), "openclaw-package")
    service = {"schema": reply.SCHEMA, "route": args.route, "account": args.account, "peer": args.peer,
               "openclaw": args.openclaw, "profile": args.profile, "home": args.openclaw_home,
               "config": "", "package": str(package)}
    need(reply.ROUTE.fullmatch(args.route) is not None, "route-alias")
    path = config_path(service, runner)
    service["config"] = str(path)
    value = patch(read_config(path), service, host_dir, args.port, args.python)
    text = json.dumps(value)
    code, out, err = run_openclaw(service, "config", "patch", "--stdin", "--dry-run", stdin=text.encode(), runner=runner)
    need(code == 0, "openclaw-refused-settings: " + (err or out).strip()[-400:])
    if args.dry_run:
        return {"status": "dry-run", "config": str(path), "patch": value}
    code, out, err = run_openclaw(service, "config", "patch", "--stdin", stdin=text.encode(), runner=runner)
    need(code == 0, "openclaw-refused-settings: " + (err or out).strip()[-400:])
    # OpenClaw adds a binding for its default agent when it first writes a WhatsApp account; take it out again.
    removed = []
    for _ in range(2):
        written = read_config(path).get("bindings") or []
        removed += [b for b in written if reply.competes(b, args.account)]
        if not any(reply.competes(b, args.account) for b in written):
            break
        kept = json.dumps({"bindings": [b for b in written if not reply.competes(b, args.account)]})
        code, out, err = run_openclaw(service, "config", "patch", "--stdin", stdin=kept.encode(), runner=runner)
        need(code == 0, "openclaw-refused-settings: " + (err or out).strip()[-400:])
    write_private(reply.service_path(host_dir, args.route), service)
    measured = reply.measure(reply.load_service(host_dir, args.route), host_dir)
    prefix = [args.openclaw, "--profile", args.profile]
    return {"status": "configured", "config": str(path), "checks": measured["checks"], "removed_bindings": removed,
            "next": {"link": prefix + ["channels", "login", "--channel", "whatsapp", "--account", args.account],
                     "gateway": prefix + ["gateway", "run", "--port", str(args.port)],
                     "check (after linking, and after each gateway start)": [
                         args.python, "-I", "-B", str(Path(__file__).resolve()), "check", "--host-dir", str(host_dir),
                         "--route", args.route],
                     "reply": [args.python, "-I", "-B", str(HERE / "axel-whatsapp-reply.py"), "--host-dir",
                               str(host_dir), "--route", args.route, "serve"]}}


def database_health(service):
    """(sound, problems) for OpenClaw's own SQLite databases of the profile: its state database and each agent's
    database (OpenClaw 2026.10.2 layout, beside the profile's config). Each is opened read-only and checked with SQLite's
    quick_check; one that is missing is not counted (OpenClaw makes it at first use). A database another process holds
    locked is tried once more and then named `locked` (busy, not damaged; CHKFX X8). Reads local files only."""
    folder = Path(service["config"]).parent
    paths = [folder / "state" / "openclaw.sqlite"] + sorted((folder / "agents").glob("*/agent/openclaw-agent.sqlite"))
    problems = []
    for path in paths:
        if not os.path.lexists(path):
            continue
        name = path.relative_to(folder).as_posix()
        if path.is_symlink() or not path.is_file():
            problems.append(name + ": not a plain file")
            continue
        for attempt in (1, 2):
            try:
                with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
                    found = db.execute("PRAGMA quick_check").fetchall()
                if found != [("ok",)]:
                    problems.append(name + ": " + str(found[0][0] if found else "no answer")[:160])
                break
            except sqlite3.OperationalError as exc:
                if not LOCKED.search(str(exc)):
                    problems.append(name + ": " + str(exc)[:160]); break
                if attempt == 2:
                    problems.append(name + ": locked by another process (busy, not damaged); run check again when OpenClaw is idle")
            except sqlite3.Error as exc:
                problems.append(name + ": " + str(exc)[:160]); break
    return not problems, problems


def check(args):
    host_dir = Path(args.host_dir)
    service = reply.load_service(host_dir, args.route)
    measured = reply.measure(service, host_dir)
    sound, problems = database_health(service)
    checks = dict(measured["checks"], **{"openclaw-databases-sound": sound})
    ok = all(checks.values())
    return ({"status": "ready" if ok else "not-ready", "build": measured["build"], "checks": checks,
             "database_problems": problems, "installation_sha256": measured["installation_sha256"]}, 0 if ok else 2)


def set_pin(args, runner=subprocess.run):
    need(HEX.fullmatch(args.pin) is not None, "route-pin")
    service = reply.load_service(Path(args.host_dir), args.route)
    sound, problems = database_health(service)
    locked = bool(problems) and all(p.endswith("run check again when OpenClaw is idle") for p in problems)
    need(sound, ("openclaw-database-locked: " if locked else "openclaw-database-unsound: ") + "; ".join(problems)[:400])
    code, out, err = run_openclaw(service, "config", "set", "plugins.entries." + reply.EXTENSION + ".config.pin",
                                  args.pin, runner=runner)
    need(code == 0, "openclaw-refused-settings: " + (err or out).strip()[-400:])
    return {"status": "pin-set", "route": args.route}


def main(argv=None, runner=subprocess.run):
    parser = argparse.ArgumentParser(description="Set up and check an OpenClaw profile used by Axis alone for WhatsApp.")
    sub = parser.add_subparsers(dest="action", required=True)
    one = sub.add_parser("configure")
    for key in ("profile", "account", "peer", "route", "host-dir"):
        one.add_argument("--" + key, required=True)
    one.add_argument("--port", type=int, default=18799)
    one.add_argument("--openclaw", default=None, help="the openclaw program (default: the one on the PATH)")
    one.add_argument("--openclaw-home", default=None, help="a relocated OpenClaw home (throwaway qualification only)")
    one.add_argument("--package", default=None, help="the installed OpenClaw package folder (default: beside --openclaw)")
    one.add_argument("--python", default=sys.executable)
    one.add_argument("--dry-run", action="store_true")
    for name in ("check", "set-pin"):
        other = sub.add_parser(name)
        other.add_argument("--host-dir", required=True)
        other.add_argument("--route", required=True)
        if name == "set-pin":
            other.add_argument("--pin", required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "configure":
            result, code = configure(args, runner), 0
        elif args.action == "check":
            result, code = check(args)
        else:
            result, code = set_pin(args, runner), 0
    except (Refused, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        result, code = {"status": "refused", "reason": str(exc) if isinstance(exc, Refused) else type(exc).__name__}, 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return code


if __name__ == "__main__":
    sys.exit(main())
