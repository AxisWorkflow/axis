"""Fixed, private WhatsApp intake and return binding of the axis-whatsapp Plugin."""
import argparse
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import socket
import stat
import sys
import tempfile


CORE = Path(__file__).resolve().parents[2] / "Resources"  # this Plugin sits in _Axis/Plugins/{name}/


def sibling(name):
    """A core program from Resources, or this Plugin's own file when it is here."""
    path = Path(__file__).with_name(name + ".py")
    spec = importlib.util.spec_from_file_location(name, path if path.is_file() else CORE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base = sibling("axel-connectors")
whatsapp = base.connector_module(Path(__file__).parent)
need = base.require
DRIVER = whatsapp.WhatsApp.driver
CLAIM_FIELDS = {"account", "peer", "id", "update_id", "update_kind", "quote"}
NATIVE_FIELDS = CLAIM_FIELDS | {"channel", "conversation", "sender", "admitted", "from_me", "audience", "participants",
                               "audience_complete", "operation", "attachment_count", "body", "observed"}


class Supervisor:
    """Private per-route service socket. Only the operator-owned, reviewed gateway may serve it."""

    def __init__(self, directory, alias):
        self.path = directory / ("phone-" + alias + ".sock")

    def request(self, action, payload=None, timeout=5):
        try:
            info = self.path.lstat()
            need(stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid()
                 and not info.st_mode & 0o077, "qualified-openclaw-host-unavailable")
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as stream:
                stream.settimeout(timeout)
                stream.connect(str(self.path))
                current = self.path.lstat()
                need((current.st_dev, current.st_ino) == (info.st_dev, info.st_ino), "phone-installation-changed")
                request = {"action": action}
                if payload is not None:
                    request["request"] = payload
                stream.sendall(json.dumps(request).encode("utf-8") + b"\n")
                with stream.makefile("rb") as source:
                    line = source.readline(65537)
                need(0 < len(line) <= 65536 and line.endswith(b"\n"), "phone-supervisor-response")
                return json.loads(line, object_pairs_hook=base.io.unique_object)
        except (OSError, TimeoutError):
            raise base.ProviderError("qualified-openclaw-host-unavailable") from None

    def inspect(self):
        return self.request("inspect")

    def send_one(self, request):
        # One CLI send through the gateway takes longer than an inspection; the reply program bounds it itself.
        return self.request("send-one", request, timeout=SEND_TIMEOUT)


SEND_TIMEOUT = 90  # seconds the host waits for the reply program's one send; it gives up on the CLI after 60
QUALIFIED_BUILDS = ("2026.10.2",)  # OpenClaw builds this route was qualified on; another build holds the route
HOOK_INGRESS = "openclaw-before-dispatch/v1"  # the axis-whatsapp extension: OpenClaw's account of each message


def current_profile(inspect, account, peer):
    """inspect() is supervisor code reading the current dedicated gateway enrollment. Two ingress forms: the
    native claim (`axel-phone`, needs WhatsApp's raw record) and the hook route (`axis-whatsapp`, OpenClaw's account
    of each message in an Axis-only profile whose fallback cannot answer)."""
    profile = inspect()
    need(type(profile) is dict and profile.get("build") in QUALIFIED_BUILDS and
         profile.get("channel") == "whatsapp" and profile.get("account") == account and
         profile.get("peer") == peer and profile.get("dedicated") is True and profile.get("private") is True and
         ((profile.get("claim_owner") == "axel-phone" and profile.get("native_ingress_verified") is True) or
          (profile.get("claim_owner") == "axis-whatsapp" and profile.get("ingress") == HOOK_INGRESS
           and profile.get("fail_closed") is True)) and
         base.matches(base.HEX, profile.get("installation_sha256")), "qualified-phone-profile-required")
    return profile


def claim_sender(claim, settings):
    """The one-to-one sender of a claim: the enrolled number when the claim names none."""
    sender = claim.get("sender", settings["peer"])
    need(base.matches(base.PHONE, sender) and sender != settings["account"], "phone-claim-scope")
    return sender


def check_claim(claim, settings):
    need(type(claim) is dict and set(claim) in (CLAIM_FIELDS, CLAIM_FIELDS | {"sender"})
         and claim["account"] == settings["account"]
         and claim["peer"] == settings["peer"] and base.matches(base.WA_ID, claim["id"])
         and (claim["quote"] is None or base.matches(base.WA_ID, claim["quote"])), "phone-claim-scope")
    claim_sender(claim, settings)
    for key in ("update_id", "update_kind"):
        value = claim[key]
        need(isinstance(value, str) and 0 < len(value) <= 256 and value.isprintable(), "phone-update-identity")


def delivery(native, settings):
    need(type(native) is dict and set(native) == NATIVE_FIELDS, "native-phone-fields")
    check_claim({key: native[key] for key in CLAIM_FIELDS | {"sender"}}, settings)
    peer = native["sender"]  # one-to-one: the conversation is the sender's own
    need(native["channel"] == "whatsapp" and native["admitted"] is True and native["conversation"] == peer
         and native["from_me"] is False
         and native["audience"] == "private" and native["audience_complete"] is True
         and native["participants"] == [peer] and native["operation"] == "new-text"
         and type(native["attachment_count"]) is int and native["attachment_count"] == 0, "native-phone-scope")
    locator = base.digest(["whatsapp", settings["account"], peer, native["id"]])
    record = dict(schema="axis.axel-gateway-delivery/v1", delivery=locator, channel="whatsapp",
                  account=settings["account"], conversation=peer, sender=peer, audience="private",
                  participants=[peer], audience_complete=True, attachment_count=0, from_me=False,
                  id=native["id"], body=base.words(native["body"]), observed=base.observed(native["observed"]))
    if native["quote"] is not None:
        record["quoted"] = native["quote"]
    return record


class PhoneStore:
    def __init__(self, settings, pin, private_directory):
        need(base.matches(base.HEX, pin), "phone-qualification-pin")
        self.settings = dict(settings)
        self.pin = pin
        self.directory = private_directory(Path(settings["delivery_dir"]))
        self.private_directory = private_directory

    def read(self, locator):
        need(base.matches(base.HEX, locator), "phone-locator")
        self.private_directory(self.directory)
        saved = base.io.private_json(self.directory / (locator + ".json"))
        need(set(saved) == {"pin", "native"} and saved["pin"] == self.pin, "phone-enrollment-changed")
        record = delivery(saved["native"], self.settings)
        need(record["delivery"] == locator, "phone-identity-conflict")
        return saved, record

    def publish(self, native):
        record = delivery(native, self.settings)
        locator = record["delivery"]
        saved = {"pin": self.pin, "native": native}
        self.private_directory(self.directory)
        lock = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX)
            target = self.directory / (locator + ".json")
            if os.path.lexists(target):
                prior, _ = self.read(locator)
                need(prior == saved, "phone-identity-conflict")
            else:
                with tempfile.NamedTemporaryFile(dir=self.directory, prefix=".phone-", delete=False) as out:
                    temporary = Path(out.name)
                    try:
                        out.write(json.dumps(saved, ensure_ascii=False, allow_nan=False).encode("utf-8"))
                        out.flush()
                        os.fsync(out.fileno())
                        os.replace(temporary, target)
                    finally:
                        temporary.unlink(missing_ok=True)
            os.fsync(lock)
        finally:
            os.close(lock)
        return locator


class PhoneConnector(whatsapp.WhatsApp):
    def delivery(self, wire):
        need(type(wire) is dict and set(wire) == {"delivery"}, "phone-locator")
        return self.store.read(wire["delivery"])[1]

    def send(self, intent, packet):
        body = self.destination(intent, packet)
        # A second layer behind the host: the return path never follows an outside recipient (CHKWA FX3).
        need("outside" not in packet, "outside-whatsapp-reply-unavailable")
        need(packet.get("pin") == self.source_pin and packet.get("route") == self.alias, "phone-return-enrollment")
        quote = None
        native = packet.get("native_reply")
        if native is not None:
            need(type(native) is dict and set(native) == {"quoted"} and base.matches(base.WA_ID, native["quoted"]),
                 "invalid-native-gateway-reply")
            quote = native["quoted"]
        profile = current_profile(self.inspect, self.account, self.peer)
        need(profile["installation_sha256"] == self.installation and profile.get("return_verified") is True
             and callable(self.send_one), "phone-return-unqualified")
        limit = profile.get("max_single_text_bytes")
        need(type(limit) is int and len(body.encode("utf-8")) <= limit, "phone-single-message-unqualified")
        if quote:
            need(profile.get("quote_verified") is True, "phone-quote-unqualified")
        request = dict(channel="whatsapp", account=self.account, target=self.peer, audience="private",
                       pin=self.source_pin, intent=intent, packet_digest=base.digest(packet), body=body, quote=quote)
        self.before_effect()
        # The callable is bound to this account and conversation. It issues at most one effect.
        result = self.send_one(dict(request))
        receipt_fields = {"message_id", "state", "from_me", "participants", "audience_complete", "part_count"}
        if type(result) is not dict or set(result) != set(request) | receipt_fields:
            return None
        if any(result[k] != v for k, v in request.items()):
            return None
        if (result["state"] != "provider-accepted" or not base.matches(base.WA_ID, result["message_id"])
                or result["from_me"] is not True or result["audience_complete"] is not True
                or result["participants"] != [self.peer] or type(result["part_count"]) is not int
                or result["part_count"] != 1):
            return None
        return self.receipt(intent, packet, result["message_id"], "provider-accepted")


def open_phone(settings, *, alias, pin, installation, inspect, send_one, before_effect, private_directory):
    # Keep the stock connector's strict registration, dedicated account and E.164 validation.
    base.open_connector("whatsapp", settings, before_effect=before_effect)
    profile = current_profile(inspect, settings["account"], settings["peer"])
    need(profile["installation_sha256"] == installation, "phone-installation-changed")
    connector = PhoneConnector(dict(settings), base.io.Services(), before_effect)
    connector.alias, connector.source_pin = alias, pin
    connector.inspect, connector.send_one, connector.installation = inspect, send_one, installation
    connector.store = PhoneStore(settings, pin, private_directory)
    return connector


def enrolled_connector(host, alias, pin):
    scope = host.authorize_monitor(alias)
    need(base.matches(base.HEX, pin) and scope.pin == pin and scope.connector.driver == DRIVER
         and scope.connector.source_pin == pin and scope.connector.alias == alias, "phone-enrollment-changed")
    return scope.connector


def enrollment(host, alias, pin):
    return enrolled_connector(host, alias, pin).store


def publish_native(host, alias, pin, native):
    """Private original-message callback. Only trusted channel code may call this before the claim."""
    return enrollment(host, alias, pin).publish(native)


def claim(host, alias, pin, request):
    store = enrollment(host, alias, pin)
    check_claim(request, store.settings)
    locator = base.digest(["whatsapp", request["account"], claim_sender(request, store.settings), request["id"]])
    saved, _ = store.read(locator)
    need(all(saved["native"][k] == v for k, v in request.items()), "phone-claim-conflict")
    return host.ingest(alias, wire={"delivery": locator}, expected_pin=pin)


ATTESTED_FIELDS = {"account", "sender", "conversation", "id", "body", "observed", "quote", "attachment_count"}
ATTESTED_KIND = "openclaw-before-dispatch"


def attested(host, alias, facts):
    """One message as the axis-whatsapp extension took it from OpenClaw's before_dispatch hook, as the observation
    and claim the store keeps. OpenClaw's account is the proof: it admitted the message as inbound and one-to-one
    before any agent saw it. Pictures, voice notes and files are not carried."""
    transport, settings = host.route_settings(alias)
    need(transport == "whatsapp", "phone-claim-scope")
    need(type(facts) is dict and set(facts) == ATTESTED_FIELDS, "attested-phone-fields")
    count = facts["attachment_count"]
    need(facts["account"] == settings["account"] and facts["conversation"] == facts["sender"]
         and type(count) is int and count >= 0, "attested-phone-scope")
    need(count == 0, "phone-media-unsupported")
    native = dict(channel="whatsapp", account=facts["account"], peer=settings["peer"], conversation=facts["sender"],
                  sender=facts["sender"], admitted=True, from_me=False, audience="private",
                  participants=[facts["sender"]], audience_complete=True, operation="new-text", attachment_count=0,
                  id=facts["id"], update_id=facts["id"], update_kind=ATTESTED_KIND, quote=facts["quote"],
                  body=facts["body"], observed=facts["observed"])
    delivery(native, settings)  # the same checks as every kept or served message
    return native, dict({key: native[key] for key in CLAIM_FIELDS}, sender=native["sender"])


HELD_LIMIT = 1000  # per route. An overflow cannot acknowledge a hook inbox entry.
MORE_HELD = 5  # stored safely, another bounded pass through this stream is due
HELD_BATCH = {"peer": 4, "outside": 1}
KEPT = 4  # exit status: the route is held and the message is kept in its private hold store
# Refusals of a kept message itself; any other failure leaves it, and every later one, kept for the next attempt.
REFUSALS = ("native-", "phone-claim-", "phone-identity-", "phone-update-", "unsupported-message-body",
            "invalid-provider-time")


class HoldStore:
    """Messages that reach the gateway while their route is held, kept privately in arrival order in the service
    directory (never in a project). Each entry keeps the trusted native observation and, once it arrives, the
    gateway's claim. Nothing is read by Axis from here until the route qualifies again and `take_held` runs."""

    def __init__(self, directory, alias):
        need(isinstance(alias, str) and 0 < len(alias) <= 64 and alias.replace("-", "").replace("_", "")
             .replace(".", "").isalnum(), "route-alias")
        self.folder = Path(directory) / ("held-phone-" + alias)

    def _open(self, create):
        if create and not os.path.lexists(self.folder):
            self.folder.mkdir(mode=0o700, exist_ok=True)
            parent = os.open(self.folder.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(parent)
            finally:
                os.close(parent)
        info = os.lstat(self.folder)
        need(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
             "phone-hold-store-unsafe")
        lock = os.open(self.folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        fcntl.flock(lock, fcntl.LOCK_EX)
        return lock

    def _names(self):
        return sorted(p.name for p in self.folder.iterdir() if p.name.endswith(".json") and p.name[:12].isdigit())

    def _write(self, name, value):
        with tempfile.NamedTemporaryFile(dir=self.folder, prefix=".held-", delete=False) as out:
            temporary = Path(out.name)
            try:
                out.write(json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True).encode("utf-8"))
                out.flush()
                os.fsync(out.fileno())
                os.replace(temporary, self.folder / name)
            finally:
                temporary.unlink(missing_ok=True)

    def entries(self, lane=None, peer=None, pin=None):
        """All holds for the operator or a bounded batch of claimed messages for one gateway worker.
        The filename lets the worker skip unrelated bodies. Older stores have no such hint."""
        if not os.path.lexists(self.folder):
            return []
        lock = self._open(False)
        try:
            batch = []
            for name in self._names():
                hint = name.partition("-")[2].partition("-")[0]
                if lane and hint in HELD_BATCH and hint != lane:
                    continue
                entry = base.io.private_json(self.folder / name)
                if lane:
                    actual = "peer" if entry["native"]["sender"] == peer else "outside"
                    if actual != lane or entry["claim"] is None or entry.get("kept_pin") != pin:
                        continue
                batch.append((name, entry))
                if lane and len(batch) == HELD_BATCH[lane]:
                    break
            return batch
        finally:
            os.close(lock)

    def contains(self, locator):
        lock = self._open(False)
        try:
            return any(name.endswith("-" + locator + ".json") for name in self._names())
        finally:
            os.close(lock)

    def keep(self, settings, *, pin, native=None, request=None):
        """Keep one message, or add the gateway's claim to the message already kept. Returns its entry name."""
        if native is not None:
            record = delivery(native, settings)  # the same checks as a served route, against the route's settings
            locator = record["delivery"]
        else:
            check_claim(request, settings)
            locator = base.digest(["whatsapp", settings["account"], claim_sender(request, settings), request["id"]])
        lock = self._open(True)
        try:
            names = self._names()
            for name in names:
                if name.endswith("-" + locator + ".json"):
                    entry = base.io.private_json(self.folder / name)
                    need(entry.get("kept_pin") == pin, "phone-enrollment-changed")
                    if native is not None:
                        need(entry["native"] == native, "phone-identity-conflict")
                    elif entry["claim"] is None:
                        need(all(entry["native"][k] == v for k, v in request.items()), "phone-claim-conflict")
                        entry["claim"] = request
                        self._write(name, entry)
                        os.fsync(lock)
                    else:
                        need(entry["claim"] == request, "phone-claim-conflict")
                    return name
            need(native is not None, "phone-native-missing")
            need(len(names) < HELD_LIMIT, "phone-hold-store-full")
            sequence = int(names[-1][:12]) + 1 if names else 1
            lane = "peer" if native["sender"] == settings["peer"] else "outside"
            name = "%012d-%s-%s.json" % (sequence, lane, locator)
            self._write(name, {"kept_pin": pin, "native": native, "claim": None})
            os.fsync(lock)
            return name
        finally:
            os.close(lock)

    def settle(self, name, refusal=None):
        """Remove a taken-in entry, or move a refused one aside with its reason (kept, never deleted)."""
        lock = self._open(False)
        try:
            if refusal is None:
                (self.folder / name).unlink()
            else:
                aside = self.folder / "refused"
                if not os.path.lexists(aside):
                    os.mkdir(aside, 0o700)
                entry = base.io.private_json(self.folder / name)
                entry["refused"] = refusal
                with open(aside / name, "x", encoding="utf-8") as out:
                    os.fchmod(out.fileno(), 0o600)
                    out.write(json.dumps(entry, ensure_ascii=False, sort_keys=True))
                (self.folder / name).unlink()
        finally:
            os.close(lock)


def reason_of(exc):
    reason = str(exc)
    return reason if isinstance(exc, ValueError) and 0 < len(reason) <= 80 and reason.replace("-", "").isalnum() \
        else "intake-unavailable"


def keep_held(host, alias, pin, *, native=None, request=None):
    """The route is held: keep the message privately for intake in order once it is usable. Raises when it
    cannot be kept (no such WhatsApp route, its settings unreadable, a message that fails the checks, full)."""
    transport, settings = host.route_settings(alias)
    need(transport == "whatsapp" and base.matches(base.HEX, pin), "phone-claim-scope")
    hold = HoldStore(host.directory, alias)
    if native is None:
        locator = base.digest(["whatsapp", settings["account"], claim_sender(request, settings), request["id"]])
        if not os.path.lexists(hold.folder) or not hold.contains(locator):
            # Published while the route was served, claimed after it was held: keep the published observation.
            saved = base.io.private_json(Path(settings["delivery_dir"]) / (locator + ".json"))
            need(saved.get("pin") == pin, "phone-enrollment-changed")
            hold.keep(settings, pin=pin, native=saved["native"])
    return hold.keep(settings, pin=pin, native=native, request=request)


def take_held(host, alias, pin, lane=None):
    """Oldest first within a gateway stream, or the whole store on an explicit operator request.
    Stop at a retryable failure. Never consume an observation without a matching claim."""
    connector = enrolled_connector(host, alias, pin)
    store = connector.store
    hold = HoldStore(host.directory, alias)
    report, stopped = [], False
    for name, entry in hold.entries(lane, store.settings["peer"], pin):
        if entry.get("kept_pin") != pin:
            report.append({"entry": name[:12], "state": "kept", "reason": "phone-enrollment-changed"})
            continue
        owner = entry["native"].get("sender") == store.settings["peer"] == connector.owner
        item = {"entry": name[:12], "sender": "project-owner" if owner else "other"}
        report.append(item)
        if entry["claim"] is None:
            item["state"] = "unclaimed"
            continue
        try:
            store.publish(entry["native"])
            result = claim(host, alias, pin, entry["claim"])
        except Exception as exc:
            reason = reason_of(exc)
            if reason.startswith(REFUSALS):
                hold.settle(name, reason)
                item.update(state="refused", reason=reason)
                continue
            item.update(state="kept", reason=reason)
            stopped = True
            break
        if result.get("capture_receipt") or result.get("status") == "waiting-for-project":
            hold.settle(name)
            item["state"] = "captured" if result.get("capture_receipt") else "waiting-for-project"
        else:
            item.update(state="kept", reason="intake-unavailable")
            stopped = True
            break
    counts = ({"more": bool(hold.entries(lane, store.settings["peer"], pin))} if lane
              else {"remaining": len(hold.entries())})
    return {"route": alias, "taken": sum(i["state"] in ("captured", "waiting-for-project") for i in report),
            **counts, "stopped": stopped, "messages": report}


def queued_counts(directory, alias):
    """Count outstanding hook transfers without opening a message or invoking the gateway."""
    folder = Path(directory) / ("queued-phone-" + alias)
    if not os.path.lexists(folder):
        return {}
    info = folder.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
         "phone-queue-unsafe")
    counts = {"peer": 0, "outside": 0, "unrecognized": 0}
    with os.scandir(folder) as files:
        for entry in files:
            lane, _, number = entry.name.partition("-")
            known = (lane in HELD_BATCH and number.endswith(".json") and not number.startswith("0")
                     and 1 <= len(number[:-5]) <= 15 and number.isascii() and number[:-5].isdigit())
            counts[lane if known and entry.is_file(follow_symlinks=False) else "unrecognized"] += 1
    return counts


def main(argv=None, *, host_factory=None):
    parser = argparse.ArgumentParser(description="Consume one bound WhatsApp claim on private stdin.")
    for key in ("host-dir", "route", "pin"):
        parser.add_argument("--" + key, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--publish-native", action="store_true")
    mode.add_argument("--attested", action="store_true",
                      help="one message as the axis-whatsapp extension took it from OpenClaw's hook: store and claim")
    mode.add_argument("--take-held", action="store_true", help="take in the messages kept while the route was held")
    mode.add_argument("--list-held", action="store_true", help="count held messages and pending hook transfers")
    parser.add_argument("--lane", choices=tuple(HELD_BATCH), help="one bounded gateway pass with --take-held")
    args = parser.parse_args(argv)
    if args.lane and not args.take_held:
        parser.error("--lane requires --take-held")
    factory = host_factory or sibling("axel-host").Host
    if args.take_held or args.list_held:
        try:
            host = factory(Path(args.host_dir))
            if args.take_held:
                result = take_held(host, args.route, args.pin, args.lane)
            else:
                kept = HoldStore(host.directory, args.route).entries()
                result = {"route": args.route, "remaining": len(kept),
                          "claimed": sum(entry["claim"] is not None for _, entry in kept)}
                different = sum(entry.get("kept_pin") != args.pin for _, entry in kept)
                if different:
                    result["other_enrollment"] = different
                counts = queued_counts(host.directory, args.route)
                if counts:
                    result["queued"] = counts
            print(json.dumps(result, sort_keys=True))
            if (result.get("stopped") or result.get("claimed") or any(result.get("queued", {}).values())
                    or result.get("other_enrollment")
                    or any(m.get("reason") == "phone-enrollment-changed" for m in result.get("messages", []))):
                return 75
            return MORE_HELD if result.get("more") else 0
        except Exception as exc:
            print(json.dumps({"status": "held", "reason": reason_of(exc)}))
            return 75
    native = None
    try:
        limit = 900000 if args.publish_native or args.attested else 8192
        raw = sys.stdin.buffer.read(limit + 1)
        need(0 < len(raw) <= limit, "phone-claim-size")
        request = json.loads(raw.decode("utf-8"), object_pairs_hook=base.io.unique_object)
        host = factory(Path(args.host_dir))
        if args.attested:
            native, request = attested(host, args.route, request)
    except Exception:
        return 75
    try:
        store = enrollment(host, args.route, args.pin)
    except Exception:
        # The route is held (its Plugin off, not approved or changed, its review out of date, or its project
        # unavailable): keep the message privately instead of letting the gateway drop it.
        try:
            if args.attested:
                keep_held(host, args.route, args.pin, native=native)
            keep_held(host, args.route, args.pin, **({"native": request} if args.publish_native else {"request": request}))
            return 0 if args.publish_native else KEPT
        except Exception:
            return 75
    try:
        if args.publish_native:
            publish_native(host, args.route, args.pin, request)
            return 0
        if args.attested:
            publish_native(host, args.route, args.pin, native)
        if os.path.lexists(HoldStore(host.directory, args.route).folder):
            lane = ("peer" if native["sender"] == store.settings["peer"] else "outside") if args.attested else None
            drained = take_held(host, args.route, args.pin, lane)
            # A paced outside attempt may consume one older message OR the new one, never both.
            if drained["stopped"] or drained.get("more") or (lane == "outside" and drained["messages"]):
                keep_held(host, args.route, args.pin, request=request)
                return KEPT if drained["stopped"] else MORE_HELD
        result = claim(host, args.route, args.pin, request)
        if result.get("capture_receipt"):
            return 0
        return 3 if result.get("status") == "waiting-for-project" else 75
    except Exception:
        return 75


if __name__ == "__main__":
    sys.exit(main())
