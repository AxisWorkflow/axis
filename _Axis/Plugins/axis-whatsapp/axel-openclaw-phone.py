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

    def request(self, action, payload=None):
        try:
            info = self.path.lstat()
            need(stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid()
                 and not info.st_mode & 0o077, "qualified-openclaw-host-unavailable")
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as stream:
                stream.settimeout(5)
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
        return self.request("send-one", request)


def current_profile(inspect, account, peer):
    """inspect() is supervisor code reading the current dedicated gateway enrollment."""
    profile = inspect()
    need(type(profile) is dict and profile.get("build") == "2026.10.2" and
         profile.get("channel") == "whatsapp" and profile.get("account") == account and
         profile.get("peer") == peer and profile.get("claim_owner") == "axel-phone" and
         profile.get("dedicated") is True and profile.get("private") is True and
         profile.get("native_ingress_verified") is True and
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


def enrollment(host, alias, pin):
    scope = host.authorize_monitor(alias)
    need(base.matches(base.HEX, pin) and scope.pin == pin and scope.connector.driver == DRIVER
         and scope.connector.source_pin == pin and scope.connector.alias == alias, "phone-enrollment-changed")
    return scope.connector.store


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


def main(argv=None, *, host_factory=None):
    parser = argparse.ArgumentParser(description="Consume one bound WhatsApp claim on private stdin.")
    for key in ("host-dir", "route", "pin"):
        parser.add_argument("--" + key, required=True)
    parser.add_argument("--publish-native", action="store_true")
    args = parser.parse_args(argv)
    try:
        limit = 900000 if args.publish_native else 8192
        raw = sys.stdin.buffer.read(limit + 1)
        need(0 < len(raw) <= limit, "phone-claim-size")
        request = json.loads(raw.decode("utf-8"), object_pairs_hook=base.io.unique_object)
        factory = host_factory or sibling("axel-host").Host
        host = factory(Path(args.host_dir))
        if args.publish_native:
            publish_native(host, args.route, args.pin, request)
            return 0
        result = claim(host, args.route, args.pin, request)
        if result.get("capture_receipt"):
            return 0
        return 3 if result.get("status") == "waiting-for-project" else 75
    except Exception:
        return 75


if __name__ == "__main__":
    sys.exit(main())
