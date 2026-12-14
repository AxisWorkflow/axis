"""Reply program of the axis-whatsapp route. It serves the route's private socket `phone-ROUTE.sock` in the
service directory for the Axis host:

- `inspect` measures the Axis-only OpenClaw profile (build, the extension and its settings, the profile's
  fail-closed settings) and returns the facts the host binds into the route approval;
- `send-one` sends one reply to the Project Owner's number with `openclaw message send`, once, and returns the
  message ID OpenClaw reports, or null when acceptance is not shown.

It reads `whatsapp-service.ROUTE.json` in the service directory, written by `axel-whatsapp-setup.py`.

  axel-whatsapp-reply.py --host-dir SERVICE --route ROUTE serve     (runs until stopped)
  axel-whatsapp-reply.py --host-dir SERVICE --route ROUTE inspect   (prints the measured profile once)
"""
import argparse
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import socket
import stat
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SCHEMA = "axis.axel-whatsapp-service/v1"
SERVICE_KEYS = {"schema", "route", "account", "peer", "openclaw", "profile", "home", "config", "package"}
PHONE = re.compile(r"\+[1-9][0-9]{6,14}\Z")
ACCOUNT = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")
PROFILE = re.compile(r"[a-z0-9][a-z0-9-]{0,31}\Z")
ROUTE = re.compile(r"[A-Za-z0-9._-]{1,64}\Z")
WA_ID = re.compile(r"[A-Za-z0-9_-]{1,180}\Z")
EXTENSION = "axis-whatsapp"
HOLD_AGENT = "axis-hold"
HOLD_MODEL = HOLD_AGENT + "/none"  # a local address where nothing listens: an agent with it cannot answer
# No automatic reply from the hold agent's sessions, nor to a WhatsApp one-to-one chat. OpenClaw reads the chat type
# from the session key, so one-to-one sessions are kept per account, channel and sender (`dmScope`).
DENY_RULES = [{"action": "deny", "match": {"rawKeyPrefix": "agent:" + HOLD_AGENT + ":"}},
              {"action": "deny", "match": {"channel": "whatsapp", "chatType": "direct"}}]
DM_SCOPE = "per-account-channel-peer"


def hold_binding(account):
    """Every message of the account goes to the hold agent unless a binding names its group."""
    return {"agentId": HOLD_AGENT, "match": {"channel": "whatsapp", "accountId": account}}


def competes(binding, account):
    """A binding that could take a one-to-one chat of the account away from the hold agent: any other WhatsApp
    binding for this account (or every account) that does not name a group. OpenClaw adds one for its default
    agent when it first writes a WhatsApp account."""
    match = (binding.get("match") or {}) if isinstance(binding, dict) else {}
    return (isinstance(binding, dict) and binding != hold_binding(account) and match.get("channel") == "whatsapp"
            and match.get("accountId") in (None, "*", account) and (match.get("peer") or {}).get("kind") != "group")
INGRESS = "openclaw-before-dispatch/v1"
MAX_TEXT_BYTES = 4000  # OpenClaw's WhatsApp text chunk limit is 4000 characters; a longer reply would be split
SEND_LIMIT = 60  # seconds for one CLI send
# OpenClaw's `message send` first turns each literal backslash-n into a line break, splits lines at CR LF, CR or LF,
# and reads a line starting with MEDIA: (any case, after any white space or a byte-order mark) as a file or URL to attach.
DIRECTIVE = re.compile(r"(?i)(?:\A|[\r\n])[\s\ufeff]*MEDIA:")
# It also reads an inline `[[reply_to:ID]]` (or `[[reply_to_current]]`) as a message to quote and `[[audio_as_voice]]` as a
# voice note, and cuts the tag from the text (REV F8): the delivered text would differ from the recorded body.
INLINE_TAG = re.compile(r"(?i)\[\[\s*(?:reply_to|audio_as_voice)")
REQUEST_FIELDS = {"channel", "account", "target", "audience", "pin", "intent", "packet_digest", "body", "quote"}


class Refused(ValueError):
    pass


def need(condition, reason):
    if not condition:
        raise Refused(reason)


def private_json(path):
    info = os.lstat(path)
    need(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077
         and info.st_size <= 131072, "service-file-not-private")
    with open(path, encoding="utf-8") as stream:
        return json.load(stream)


def service_path(host_dir, route):
    need(ROUTE.fullmatch(route) is not None, "route-alias")
    return Path(host_dir) / ("whatsapp-service." + route + ".json")


def load_service(host_dir, route):
    service = private_json(service_path(host_dir, route))
    need(type(service) is dict and set(service) == SERVICE_KEYS and service["schema"] == SCHEMA
         and service["route"] == route and ACCOUNT.fullmatch(str(service["account"]))
         and PHONE.fullmatch(str(service["peer"])) and PROFILE.fullmatch(str(service["profile"]))
         and all(isinstance(service[k], str) and Path(service[k]).is_absolute() for k in ("openclaw", "config", "package"))
         and (service["home"] is None or (isinstance(service["home"], str) and Path(service["home"]).is_absolute())),
         "service-file-malformed")
    return service


def openclaw_command(service, *args):
    """The fixed argument vector and environment for one OpenClaw CLI call on the Axis-only profile."""
    # OpenClaw's command starts with `env node`: the fixed search path holds the usual places of Node.js.
    env = {"PATH": os.pathsep.join(dict.fromkeys([str(Path(service["openclaw"]).parent), "/opt/homebrew/bin",
                                                  "/usr/local/bin", "/usr/bin", "/bin"])),
           "HOME": os.environ.get("HOME", "/")}
    if service["home"]:
        env["OPENCLAW_HOME"] = service["home"]
    return [service["openclaw"], "--profile", service["profile"], *args], env


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def folder_digests(folder):
    folder = Path(folder)
    return {p.relative_to(folder).as_posix(): sha256_file(p) for p in sorted(folder.rglob("*"))
            if p.is_file() and not p.is_symlink() and "__pycache__" not in p.parts}


def canonical(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True,
                                     allow_nan=False).encode()).hexdigest()


def account_entry(config, account):
    accounts = (((config.get("channels") or {}).get("whatsapp") or {}).get("accounts") or {})
    return accounts.get(account) if isinstance(accounts, dict) else None


def checks(config, service, host_dir):
    """The settings that make this an Axis-only profile that fails closed. Each is True or False."""
    whatsapp = (config.get("channels") or {}).get("whatsapp") or {}
    accounts = whatsapp.get("accounts") or {}
    entry = account_entry(config, service["account"]) or {}
    plugins = config.get("plugins") or {}
    extension = (plugins.get("entries") or {}).get(EXTENSION) or {}
    settings = extension.get("config") or {}
    agents = config.get("agents") or {}
    hold = (agents.get("entries") or {}).get(HOLD_AGENT) or {}
    bindings = [b for b in (config.get("bindings") or []) if isinstance(b, dict)]
    direct_elsewhere = [b for b in bindings if competes(b, service["account"])]
    rules = ((config.get("session") or {}).get("sendPolicy") or {}).get("rules") or []
    allow = plugins.get("allow")
    return {
        "one-whatsapp-account": whatsapp.get("enabled") is not False and isinstance(accounts, dict)
                                and list(accounts) == [service["account"]] and entry.get("enabled") is not False,
        "direct-messages-reach-the-hook": entry.get("dmPolicy") == "open" and "*" in (entry.get("allowFrom") or [])
                                          and entry.get("selfChatMode") is False,
        "extension-enrolled": plugins.get("enabled") is not False and extension.get("enabled") is True
                              and EXTENSION not in (plugins.get("deny") or []) and (allow is None or EXTENSION in allow)
                              and settings.get("account") == service["account"] and settings.get("peer") == service["peer"]
                              and settings.get("route") == service["route"] and settings.get("hostDir") == str(host_dir)
                              and settings.get("intake") == str(HERE / "axel-openclaw-phone.py")
                              and str(HERE / "openclaw-axis-whatsapp") in ((plugins.get("load") or {}).get("paths") or []),
        "direct-replies-denied": rules[:len(DENY_RULES)] == DENY_RULES
                                 and (config.get("session") or {}).get("dmScope") == DM_SCOPE,
        "no-chat-commands": ((config.get("commands") or {}).get("allowFrom") or {}).get("whatsapp") == [],
        "direct-chats-go-to-the-hold-agent": hold_binding(service["account"]) in bindings and not direct_elsewhere
                                             and hold.get("model") == HOLD_MODEL
                                             and ((hold.get("tools") or {}).get("deny") or []) == ["*"]
                                             and (agents.get("defaults") or {}).get("model") == HOLD_MODEL,
        "no-acknowledgement": (config.get("messages") or {}).get("ackReactionScope") in ("none", "off"),
    }


def measure(service, host_dir):
    """The facts `inspect` returns. Reads only local files, so it answers within the host's five seconds."""
    package = json.loads((Path(service["package"]) / "package.json").read_text(encoding="utf-8"))
    with open(service["config"], encoding="utf-8") as stream:
        config = json.load(stream)
    need(isinstance(config, dict), "openclaw-config-unreadable")
    found = checks(config, service, host_dir)
    # The installation identity: OpenClaw's build, this extension and bridge, and the profile's settings. The
    # route pin is left out (it is derived from this identity); so are OpenClaw's own bookkeeping fields.
    measured = {key: value for key, value in config.items() if key not in ("meta", "wizard")}
    extension = ((measured.get("plugins") or {}).get("entries") or {}).get(EXTENSION)
    if isinstance(extension, dict) and isinstance(extension.get("config"), dict):
        measured = json.loads(json.dumps(measured))
        measured["plugins"]["entries"][EXTENSION]["config"].pop("pin", None)
    identity = {"build": package.get("version"), "package": sha256_file(Path(service["package"]) / "package.json"),
                "openclaw": os.path.realpath(service["openclaw"]), "extension": folder_digests(HERE / "openclaw-axis-whatsapp"),
                "bridge": sha256_file(HERE / "axel-openclaw-phone.py"), "reply": sha256_file(Path(__file__)),
                "config": canonical(measured)}
    fail_closed = all(found[k] for k in ("direct-replies-denied", "no-chat-commands", "direct-chats-go-to-the-hold-agent"))
    return {"build": package.get("version"), "channel": "whatsapp", "account": service["account"],
            "peer": service["peer"], "claim_owner": EXTENSION, "ingress": INGRESS,
            "dedicated": found["one-whatsapp-account"],
            "private": found["direct-messages-reach-the-hook"] and found["extension-enrolled"],
            "fail_closed": fail_closed, "native_ingress_verified": False,
            "installation_sha256": canonical(identity), "return_verified": True,
            "max_single_text_bytes": MAX_TEXT_BYTES, "quote_verified": False, "checks": found}


def decode(stdout, request):
    """OpenClaw's JSON result of one `message send`: the message ID it reports, or None when it shows no acceptance."""
    try:
        result = json.loads(stdout.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None
    if (type(result) is not dict or result.get("ok") is False or result.get("action") != "send"
            or result.get("channel") != "whatsapp" or result.get("dryRun") is not False):
        return None
    message_id = result.get("messageId")
    if not (isinstance(message_id, str) and WA_ID.fullmatch(message_id)):
        return None
    return message_id


def send_one(service, request, run=subprocess.run):
    """Sends one reply. Returns the request with OpenClaw's acceptance, or None (refused, failed or uncertain)."""
    need(type(request) is dict and set(request) == REQUEST_FIELDS, "send-request-fields")
    need(request["channel"] == "whatsapp" and request["account"] == service["account"]
         and request["target"] == service["peer"] and request["audience"] == "private"
         and request["quote"] is None, "send-request-scope")
    body = request["body"]
    need(isinstance(body, str) and body.strip() and "\0" not in body
         and len(body.encode("utf-8")) <= MAX_TEXT_BYTES and not DIRECTIVE.search(body.replace("\\n", "\n"))
         and not INLINE_TAG.search(body), "send-request-body")
    argv, env = openclaw_command(service, "message", "send", "--channel", "whatsapp", "--account", service["account"],
                                 "--target", service["peer"], "--message=" + body, "--json")
    try:
        done = run(argv, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=SEND_LIMIT, shell=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    message_id = decode(done.stdout, request) if done.returncode == 0 else None
    if message_id is None:
        return None
    return dict(request, state="provider-accepted", message_id=message_id, from_me=True, audience_complete=True,
                participants=[service["peer"]], part_count=1)


def answer(line, service, host_dir, run=subprocess.run):
    try:
        request = json.loads(line.decode("utf-8"))
        need(type(request) is dict and request.get("action") in ("inspect", "send-one"), "unknown-action")
        if request["action"] == "inspect":
            need(set(request) == {"action"}, "unknown-action")
            return measure(service, host_dir)
        need(set(request) == {"action", "request"}, "unknown-action")
        return send_one(service, request["request"], run)
    except Refused as exc:
        return {"refused": str(exc)}
    except (OSError, ValueError, KeyError, TypeError):
        return {"refused": "reply-program-error"}


def bind(path):
    """The private socket, mode 0600. A stale socket left by a stopped program is replaced; a live one refuses."""
    need(len(os.fsencode(path)) < 104, "socket-path-too-long")  # the macOS limit for a socket path; Linux allows 107
    if os.path.lexists(path):
        need(stat.S_ISSOCK(os.lstat(path).st_mode), "socket-path-taken")
        probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            probe.connect(str(path))
            raise Refused("reply-program-already-serving")
        except (ConnectionRefusedError, FileNotFoundError):
            os.unlink(path)
        finally:
            probe.close()
    old = os.umask(0o177)
    try:
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(str(path))
    finally:
        os.umask(old)
    os.chmod(path, 0o600)
    server.listen(4)
    return server


def serve(host_dir, route, run=subprocess.run, ready=None, until=None):
    """Answers one connection at a time until SIGTERM or SIGINT (or, in tests, until `until()` after a connection)."""
    service = load_service(host_dir, route)
    path = Path(host_dir) / ("phone-" + route + ".sock")
    server = bind(path)
    stopping = []

    def stop(*_):
        stopping.append(1)
        server.close()

    previous = {sig: signal.signal(sig, stop) for sig in (signal.SIGTERM, signal.SIGINT)} if ready is None else {}
    if ready:
        ready(server)
    try:
        while not stopping:
            try:
                connection, _ = server.accept()
            except OSError:
                break
            with connection:
                connection.settimeout(5)
                try:
                    with connection.makefile("rb") as source:
                        line = source.readline(65537)
                    reply = answer(line, service, host_dir, run) if 0 < len(line) <= 65536 else {"refused": "request-size"}
                    connection.sendall(json.dumps(reply).encode("utf-8") + b"\n")
                except OSError:
                    pass
            if until is not None and until():
                break
    finally:
        server.close()
        if os.path.lexists(path):
            os.unlink(path)
        for sig, handler in previous.items():
            signal.signal(sig, handler)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Reply program of the axis-whatsapp route.")
    parser.add_argument("--host-dir", required=True)
    parser.add_argument("--route", required=True)
    parser.add_argument("action", choices=("serve", "inspect"))
    args = parser.parse_args(argv)
    host_dir = Path(args.host_dir)
    try:
        need(host_dir.is_absolute() and host_dir.is_dir() and not host_dir.stat().st_mode & 0o077, "service-directory")
        if args.action == "inspect":
            print(json.dumps(measure(load_service(host_dir, args.route), host_dir), indent=2, sort_keys=True))
            return 0
        return serve(host_dir, args.route)
    except (Refused, OSError, ValueError) as exc:
        print(json.dumps({"refused": str(exc) if isinstance(exc, Refused) else type(exc).__name__}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
