"""axis-whatsapp: the WhatsApp connector of one dedicated account through the OpenClaw gateway. Carries messages only."""
from __future__ import annotations
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint

import re

# `core` is set by the loader (axel-connectors.py) before this file runs: the shared base and the owner rules.
require, matches, PHONE, WA_ID = core.require, core.matches, core.PHONE, core.WA_ID
PrivateRoute = core.PrivateRoute


class WhatsApp(PrivateRoute):
    transport = "whatsapp"
    driver = "openclaw-whatsapp/v1"

    def receive(self, wire):
        r = self.delivery(wire)
        fields = {"schema", "delivery", "channel", "account", "conversation", "sender", "audience", "from_me",
                  "participants", "audience_complete", "attachment_count", "id", "body", "observed"}
        require(fields <= r.keys() <= fields | {"quoted"}
                and r.get("schema") == "axis.axel-gateway-delivery/v1" and r.get("channel") == "whatsapp"
                and r.get("account") == self.account and matches(PHONE, r.get("sender"))
                and r.get("conversation") == r["sender"] != self.account
                and r.get("audience") == "private" and r.get("from_me") is False
                and r.get("participants") == [r["sender"]] and r.get("audience_complete") is True
                and type(r.get("attachment_count")) is int and 0 <= r["attachment_count"] <= 1000
                and matches(WA_ID,r.get("id")), "gateway-private-event-unverified")
        if self.owner is None or r["sender"] != self.owner:
            event = self.outside_event(r["id"], r["sender"], r.get("body"), r.get("observed"))
            event["facts"]["attachment_count"] = event["attachment_count"] = r["attachment_count"]
            return event  # a quote from an outside sender never points into the owner's conversation
        event = self.event(r["id"],r.get("body"),r.get("observed"))
        event["attachment_count"] = r["attachment_count"]
        if "quoted" in r:
            require(matches(WA_ID,r["quoted"]), "invalid-gateway-quote")
            event["quoted"] = r["quoted"]
        return event

    def send(self, intent, packet):
        body = self.destination(intent,packet)
        args = ["message","send","--channel","whatsapp","--account",self.account,
                "--target",self.peer,"--message="+body,"--json"]
        native = packet.get("native_reply")
        if native is not None:
            require(type(native) is dict and set(native) == {"quoted"} and matches(WA_ID,native["quoted"]),
                    "invalid-native-gateway-reply")
            args.append("--reply-to="+native["quoted"])
        # Host returns a qualified, correlated provider acceptance from its supervised Gateway.
        # Queued CLI work and a successful child exit alone supply no observation.
        r = self.services.gateway(self.settings,tuple(args),self.before_effect)
        if r is None:
            return None
        require(type(r) is dict and r.get("channel") == "whatsapp" and r.get("account") == self.account
                and r.get("target") == self.peer and r.get("accepted") is True and matches(WA_ID,r.get("message_id")),
                "gateway-acceptance-unverified")
        return self.receipt(intent,packet,r["message_id"],"provider-accepted")


TRANSPORT, DRIVER = WhatsApp.transport, WhatsApp.driver


def settings_keys(settings):
    return {"delivery_dir"}


def open(settings, *, services, before_effect, before_request=None):
    require(matches(re.compile(r"[a-z0-9][a-z0-9_-]{0,63}"), settings["account"]) and matches(PHONE, settings["peer"]),
            "gateway-settings")
    return WhatsApp(settings, core.io.Services() if services is None else services, before_effect)
