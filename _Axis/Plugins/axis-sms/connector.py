"""axis-sms: the Twilio SMS connector of one dedicated number. Carries messages; the core decides what they mean."""
from __future__ import annotations
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import re
from urllib.parse import urlencode

# `core` is set by the loader (axel-connectors.py) before this file runs: the shared base and the owner rules.
require, ProviderError, matches, words = core.require, core.ProviderError, core.matches, core.words
PHONE, MESSAGE_SID, ANCHOR = core.PHONE, core.MESSAGE_SID, core.ANCHOR
PrivateRoute = core.PrivateRoute


class SMS(PrivateRoute):
    transport = "sms"
    driver = "twilio-sms/v1"
    wire_key = "sid"

    def path(self, mid=None):
        if mid is not None:
            require(matches(MESSAGE_SID,mid), "invalid-message-sid")
        return "/2010-04-01/Accounts/" + self.settings["account_sid"] + "/Messages" + (
            "/"+mid if mid else "") + ".json"

    def resource(self, r, incoming, mid=None, to=None):
        # An incoming message may come from any number; only the Project Owner's carries instructions.
        sender, recipient = (r.get("from") if type(r) is dict and matches(PHONE, r.get("from"))
                             and r.get("from") != self.account else self.peer,
                             self.account) if incoming else (self.account, to or self.peer)
        require(type(r) is dict and r.get("account_sid") == self.settings["account_sid"]
                and matches(MESSAGE_SID,r.get("sid")) and (mid is None or r["sid"] == mid)
                and r.get("from") == sender and r.get("to") == recipient and str(r.get("num_media")) == "0"
                and r.get("direction") == ("inbound" if incoming else "outbound-api"),
                "twilio-message-scope")
        return words(r.get("body"))

    def receive(self, wire):
        require(type(wire) is dict and set(wire) == {"sid"} and matches(MESSAGE_SID,wire["sid"]),
                "twilio-message-locator-required")
        r = self.services.twilio(self.settings,"GET",self.path(wire["sid"]))
        body = self.resource(r,True,wire["sid"])
        require(r.get("status") == "received", "twilio-inbound-unconfirmed")
        try:
            when = parsedate_to_datetime(r["date_created"]).isoformat()
        except (ValueError, TypeError, KeyError, OverflowError):
            raise ProviderError("invalid-provider-time") from None
        if self.owner is None or r["from"] != self.owner:
            return self.outside_event(r["sid"], r["from"], body, when)
        event = self.event(r["sid"],body,when)
        header = body.splitlines()[0]
        if header.startswith("AXEL-Q "):
            matched = re.fullmatch(r"AXEL-Q ([0-9a-f]{16})", header)
            require(matched is not None, "invalid-question-code")
            event["question_code"] = matched[1]
        elif body.startswith("AXEL-REPLY "):
            header = body.splitlines()[0]
            match = re.fullmatch(r"AXEL-REPLY ("+ANCHOR+") ("+ANCHOR+")", header)
            require(match is not None, "invalid-explicit-reply")
            event["thread"], event["branch"] = match.groups()
        return event

    def inbound_since(self, day, *, pages=10):
        """The messages to the dedicated number sent on or after the UTC date `day` (YYYY-MM-DD), oldest first,
        and whether the listing is complete. Each is {sid, received, sender, reason}: sender is `project-owner` or
        `other`, reason None for a message `receive` reads, else the reason it would refuse it. No words are kept."""
        require(isinstance(day, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", day), "twilio-held-window")
        base = self.path()
        path = base + "?" + urlencode({"To": self.account, "DateSent>": day, "PageSize": 100})
        found, complete = {}, False
        for _ in range(pages):
            page = self.services.twilio(self.settings, "GET", path)
            require(type(page) is dict and type(page.get("messages")) is list, "twilio-list-format")
            for r in page["messages"]:
                require(type(r) is dict and matches(MESSAGE_SID, r.get("sid"))
                        and r.get("account_sid") == self.settings["account_sid"], "twilio-list-format")
                if r.get("direction") != "inbound" or r.get("to") != self.account:
                    continue
                try:
                    received = parsedate_to_datetime(r["date_created"]).astimezone(timezone.utc).isoformat()
                except (ValueError, TypeError, KeyError, OverflowError):
                    received, reason = None, "invalid-provider-time"
                else:
                    reason = None
                if not matches(PHONE, r.get("from")) or r.get("from") == self.account or str(r.get("num_media")) != "0":
                    reason = "twilio-message-scope"
                elif r.get("status") != "received":
                    reason = reason or "twilio-inbound-unconfirmed"
                sender = "project-owner" if self.owner is not None and r.get("from") == self.owner else "other"
                found[r["sid"]] = dict(sid=r["sid"], received=received, sender=sender, reason=reason)
            following = page.get("next_page_uri")
            if not following:
                complete = True
                break
            require(isinstance(following, str) and following.startswith(base + "?") and len(following) <= 2048
                    and following.isascii() and not any(c in following for c in "\r\n #"), "twilio-list-format")
            path = following
        return sorted(found.values(), key=lambda m: (m["received"] or "", m["sid"])), complete

    def outcome(self, intent, packet, r, mid=None):
        require(self.resource(r,False,mid,self.recipient(packet)) == packet["body"], "twilio-content-mismatch")
        state = r.get("status")
        if state in {"failed","canceled","undelivered"}:
            raise ProviderError("twilio-reports-"+state)
        require(state in {"accepted","queued","sending","sent","delivered"}, "twilio-status-unconfirmed")
        return self.receipt(intent,packet,r["sid"],"delivered" if state == "delivered" else "provider-accepted")

    def send(self, intent, packet):
        body = self.destination(intent,packet)
        require(packet.get("native_reply") is None, "unsupported-native-sms-reply")
        r = self.services.twilio(self.settings,"POST",self.path(),
                                 {"From":self.account,"To":self.recipient(packet),"Body":body},self.before_effect)
        return self.outcome(intent,packet,r)

    def lookup(self, intent, packet, *, provider_id=None):
        self.destination(intent,packet)
        if provider_id is None:
            return None
        r = self.services.twilio(self.settings,"GET",self.path(provider_id))
        return self.outcome(intent,packet,r,provider_id)


TRANSPORT, DRIVER = SMS.transport, SMS.driver
# Twilio's own final failure states: the bridge records them once and never retries.
TERMINAL_FAILURES = frozenset({"twilio-reports-failed", "twilio-reports-canceled", "twilio-reports-undelivered"})


def settings_keys(settings):
    keys = {"account_sid", "credential_ref", "credential_sha256", "single_recipient_sms_only"}
    if "webhook_url" in settings:
        # Bind a dedicated HTTPS path. Proxy headers never select the signed URL.
        require(isinstance(settings["webhook_url"], str) and
                re.fullmatch(r"https://[A-Za-z0-9.-]+/[A-Za-z0-9/_-]+", settings["webhook_url"]), "twilio-webhook-url")
        keys.add("webhook_url")
    return keys


def open(settings, *, services, before_effect, before_request=None):
    require(matches(PHONE, settings["account"]) and matches(PHONE, settings["peer"])
            and matches(re.compile(r"AC[0-9a-fA-F]{32}"), settings["account_sid"])
            and settings["single_recipient_sms_only"] is True, "twilio-settings")
    return SMS(settings, core.io.Services() if services is None else services, before_effect)
