"""axis-gmail: one dedicated Gmail or Workspace mailbox through a signed-in browser session. Carries mail only."""
from __future__ import annotations
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint

import base64
import binascii
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
from email.utils import getaddresses
import importlib.util
from pathlib import Path
import re
import time

# `core` is set by the loader (axel-connectors.py) before this file runs: mail facts, the owner check and the base.
require, ProviderError, matches, digest, io = core.require, core.ProviderError, core.matches, core.digest, core.io
MSG_ID, HEX, mailbox, address, identifiers = core.MSG_ID, core.HEX, core.mailbox, core.address, core.identifiers
mail_content, reply_subject = core.mail_content, core.reply_subject
PrivateRoute = core.PrivateRoute


GMAIL_ID = re.compile(r"[0-9a-f]{10,32}\Z")
SEARCHABLE_ID = re.compile(r"<[A-Za-z0-9._%+=$-]{1,200}@[A-Za-z0-9.-]{1,253}>\Z")
_web = []


def gmail_web():
    """The browser module, loaded only for a Gmail route and sharing this ProviderError."""
    if not _web:
        spec = importlib.util.spec_from_file_location("axis_axel_gmail_web", Path(__file__).with_name("axel-gmail-web.py"))
        module = importlib.util.module_from_spec(spec)
        module.io = io
        spec.loader.exec_module(module)
        _web.append(module)
    return _web[0]


def same_words(a, b):
    """Google hard-wraps the stored plain part. Compare words with any whitespace run as one separator."""
    return a.split() == b.split()


class Gmail(PrivateRoute):
    """Axel's dedicated Gmail or Workspace mailbox through the owner's signed-in browser session.

    Inbound: the monitor supplies only a Gmail message ID; the driver fetches the complete original
    message itself. Outbound: a reply written on the exact parent message in its Gmail thread, or a
    new message. Google assigns the Message-ID, so the receipt carries the one read back from the
    stored sent copy. Before any send and at every reconcile the driver looks for a sent copy with
    the same sender, recipient, parent and words, and reconciles instead of sending again.
    Nothing here depends on model or session memory.
    """
    transport = "email"
    driver = "gmail-web/v1"
    wire_key = "message"
    readback_delays = (0, 2, 5)

    def __init__(self, settings, services, before_effect, before_request=None):
        super().__init__(settings, services, before_effect)
        self.before_request = before_request

    def api(self, method, path, query=None, payload=None, before_effect=None):
        require(method != "POST" or callable(before_effect), "gmail-send-guard-required")
        if self.before_request is None:
            return self.services.gmail(self.settings, method, path, query, payload, before_effect)
        self.before_request()  # Check before reading the session or touching the page.

        def before_wire():
            self.before_request()
            if before_effect is not None:
                before_effect()

        return self.services.gmail(self.settings, method, path, query, payload, before_wire)

    def primary(self):
        r = self.api("GET", "profile")
        require(type(r) is dict and isinstance(r.get("emailAddress"), str)
                and r["emailAddress"].casefold() == self.account.casefold(), "gmail-primary-mailbox-mismatch")
        return r

    @staticmethod
    def labels(r):
        labels = r.get("labelIds", [])
        require(isinstance(labels, list) and len(labels) <= 200 and all(isinstance(x, str) for x in labels),
                "gmail-message-format")
        return set(labels)

    @staticmethod
    def raw_message(r):
        raw = r.get("raw")
        require(isinstance(raw, str) and 0 < len(raw) <= 2_400_000
                and re.fullmatch(r"[A-Za-z0-9_-]+={0,2}", raw) is not None, "mail-mime-unsupported")
        stripped = raw.rstrip("=")
        data = base64.urlsafe_b64decode(stripped + "=" * (-len(stripped) % 4))
        require(0 < len(data) <= 1_800_000, "mail-mime-unsupported")
        return BytesParser(policy=policy.default).parsebytes(data)

    def fetch(self, message, *, thread=None, sent):
        query = {"format": "raw"}
        if sent is False:
            query["inbound"] = True
        r = self.api("GET", "messages/" + message, query)
        require(type(r) is dict and r.get("id") == message and matches(GMAIL_ID, r.get("threadId"))
                and (thread is None or r["threadId"] == thread), "gmail-message-scope")
        labels = self.labels(r)
        if sent is None:
            return r
        if sent:
            require("SENT" in labels and not labels & {"DRAFT", "SPAM", "TRASH"}, "gmail-receipt-unverified")
        else:
            require(not labels & {"SENT", "DRAFT"}, "gmail-echo-ignored")
            require(not labels & {"SPAM", "TRASH"}, "gmail-message-quarantined")
            require("INBOX" in labels, "gmail-outside-inbox")
        return r

    def located(self, mid):
        """Gmail message IDs carrying this exact RFC Message-ID. The caller verifies each result's header."""
        require(matches(MSG_ID, mid) and SEARCHABLE_ID.fullmatch(mid) is not None, "gmail-thread-unavailable")
        rows = self.listing(self.api("GET", "messages", {"q": "rfc822msgid:" + mid[1:-1] + " in:anywhere",
                                                         "maxResults": "5"}), 5)
        found = []
        for row in rows:  # A row names a conversation and its latest message; look inside it.
            thread, items = self.conversation(row["id"])
            for item in items:
                r = self.api("GET", "messages/" + item, {"format": "metadata", "metadataHeaders": ["Message-ID"]})
                headers = r.get("payload", {}).get("headers") if type(r) is dict and type(r.get("payload")) is dict else None
                require(isinstance(headers, list), "gmail-message-format")
                if [h.get("value", "").strip() for h in headers if type(h) is dict
                        and str(h.get("name", "")).lower() == "message-id"] == [mid]:
                    found.append({"id": item, "threadId": thread})
        return found

    def conversation(self, anchor, *, reload=False):
        """The conversation holding `anchor` and all its message IDs, oldest first."""
        t = self.api("GET", "threads/" + anchor, {"reload": "1"} if reload else None)
        require(type(t) is dict and matches(GMAIL_ID, t.get("id")) and isinstance(t.get("messages"), list)
                and len(t["messages"]) <= 200 and all(type(m) is dict and matches(GMAIL_ID, m.get("id"))
                                                     for m in t["messages"]), "gmail-search-format")
        return t["id"], [m["id"] for m in t["messages"]]

    @staticmethod
    def listing(r, limit):
        found = r.get("messages", []) if type(r) is dict else None
        require(isinstance(found, list) and len(found) <= limit
                and all(type(x) is dict and matches(GMAIL_ID, x.get("id")) and matches(GMAIL_ID, x.get("threadId"))
                        for x in found), "gmail-search-format")
        return found

    def recent(self, days):
        """Gmail IDs of every inbox message in a bounded window, oldest first, and whether the list is complete."""
        require(type(days) is int and 1 <= days <= 7, "gmail-reconcile-window")
        self.primary()
        r = self.api("GET", "messages", {"q": "in:inbox newer_than:" + str(days) + "d",
                                         "maxResults": "50", "includeSpamTrash": "false"})
        found = self.listing(r, 50)
        return self.expand(found, since=int(time.time()) - days * 86400), "nextPageToken" not in r

    def expand(self, rows, since=None, until=None):
        """Listed conversations' messages, oldest first: each row's latest message, and every other message of the
        conversation that arrived within [since, until) seconds. A search row shows only the latest message."""
        found = set()
        for row in rows:
            found.add(row["id"])
            _, items = self.conversation(row["id"])
            for item in items:
                arrived = (int(item, 16) >> 20) // 1000
                if (since is None or arrived >= since) and (until is None or arrived < until):
                    found.add(item)
        return sorted(found, key=lambda x: int(x, 16))

    def parent_locator(self, mid, pin, proposed=None):
        store = getattr(self.services, "gmail_plan", None)
        if store is None:
            return None
        require(matches(HEX, pin) and matches(MSG_ID, mid), "gmail-parent-not-admitted")
        key = digest([self.account, self.peer, pin, mid])
        return store(self.settings, "parent." + key, key, proposed)

    def remember_inbound(self, mid, locator, pin):
        observed = getattr(self, "_received_parent", None)
        require(observed and observed[0] == mid and observed[1]["id"] == locator, "gmail-parent-not-admitted")
        self.parent_locator(mid, pin, observed[1])

    def recipient(self, packet):
        """The one recipient of this send: the Project Owner, or the outside sender the host admitted."""
        outside = packet.get("outside")
        if outside is None:
            return self.peer
        require(type(outside) is dict and set(outside) == {"to"} and mailbox(outside["to"])
                and outside["to"].casefold() != self.account.casefold(), "outside-reply-recipient")
        return outside["to"]

    def parent(self, mid, locator=None, correspondent=None):
        """Thread facts for a message in this exact conversation, from the provider rather than memory."""
        found = [locator] if locator else self.located(mid)
        require(len(found) == 1, "gmail-thread-unavailable")
        r = self.api("GET", "messages/" + found[0]["id"],
                     {"format": "metadata", "metadataHeaders": ["Message-ID", "Subject", "References", "From", "To", "Cc", "Bcc"]})
        payload = r.get("payload") if type(r) is dict else None
        require(type(r) is dict and r.get("id") == found[0]["id"] and r.get("threadId") == found[0]["threadId"]
                and type(payload) is dict and isinstance(payload.get("headers"), list)
                and len(payload["headers"]) <= 64, "gmail-message-format")
        headers = {}
        for item in payload["headers"]:
            require(type(item) is dict and isinstance(item.get("name"), str) and isinstance(item.get("value"), str)
                    and len(item["value"]) <= 8192, "gmail-message-format")
            headers.setdefault(item["name"].lower(), []).append(item["value"])
        # Copies on the original are facts: the reply still goes to its one recipient and nobody else.
        require([v.strip() for v in headers.get("message-id", [])] == [mid], "gmail-thread-unavailable")

        def single(name):
            values = headers.get(name, [])
            if len(values) != 1:
                return None
            pairs = getaddresses(values)
            return pairs[0][1].casefold() if len(pairs) == 1 else None

        ends = (single("from"), single("to"))
        other = (correspondent or self.peer).casefold()
        require(ends in {(other, self.account.casefold()), (self.account.casefold(), other)},
                "gmail-thread-outside-conversation")
        subjects = headers.get("subject", [])
        require(len(subjects) <= 1, "gmail-thread-unavailable")
        ancestry = []
        refs = headers.get("references", [])
        if len(refs) == 1:
            parts = refs[0].split()
            if 0 < len(parts) <= 32 and all(matches(MSG_ID, p) and len(p) <= 256 for p in parts):
                ancestry = [p for p in parts if p != mid]
        return dict(thread=found[0]["threadId"], parent=found[0]["id"], subject=subjects[0] if subjects else "",
                    references=ancestry)

    def plan(self, intent, packet, *, retain=False):
        """Threading facts and the mailbox position, fixed before the first send attempt."""
        body = self.destination(intent, packet)
        native = packet.get("native_reply")
        if native is not None:
            require(type(native) is dict and set(native) == {"in_reply_to"}
                    and matches(MSG_ID, native["in_reply_to"]), "invalid-native-mail-reply")
        stored_plan = getattr(self.services, "gmail_plan", None)
        packet_hash = digest([self.account, self.peer, packet])
        facts = stored_plan(self.settings, intent, packet_hash) if stored_plan else None
        if facts is None:
            require(retain or stored_plan is None, "gmail-original-plan-unavailable")
            if native is None:
                facts = dict(thread=None, parent=None, subject="Axel", references=[])
            else:
                locator = self.parent_locator(native["in_reply_to"], packet.get("pin"))
                require(stored_plan is None or locator is not None, "gmail-parent-not-admitted")
                facts = self.parent(native["in_reply_to"], locator, self.recipient(packet))
                facts["subject"] = reply_subject(facts["subject"])
            # Only a sent copy newer than this position can belong to this intent. Without a plan
            # store the parent itself, or the oldest mail, is the bound.
            facts["position"] = (self.primary().get("historyId") if stored_plan else
                                 str(int(facts["parent"], 16)) if native else "1")
            if retain and stored_plan:
                facts = stored_plan(self.settings, intent, packet_hash, facts)
        require(type(facts) is dict and set(facts) == {"subject", "thread", "parent", "references", "position"}
                and isinstance(facts["subject"], str) and (native is None) == (facts["thread"] is None)
                and (native is None or matches(GMAIL_ID, facts["thread"]) and matches(GMAIL_ID, facts["parent"]))
                and isinstance(facts["position"], str) and re.fullmatch(r"[1-9][0-9]{0,19}", facts["position"]) is not None
                and isinstance(facts["references"], list) and all(matches(MSG_ID, ref) for ref in facts["references"]),
                "gmail-immutable-plan-conflict")
        refs = facts["references"] + [native["in_reply_to"]] if native else []
        return body, facts, refs

    def copy(self, r, packet, body, refs):
        """The read-back Message-ID when this stored sent copy is exactly the intended message, else None."""
        try:
            msg = self.raw_message(r)
            if any(h.lower() in {"cc", "bcc", "reply-to"} or h.lower().startswith("resent-") for h in msg.keys()):
                return None
            address(msg, "From", self.account)
            address(msg, "To", self.recipient(packet))
            ids = identifiers(msg, "Message-ID")
            native = packet.get("native_reply")
            if (len(ids) != 1 or identifiers(msg, "In-Reply-To") != ([native["in_reply_to"]] if native else [])
                    or identifiers(msg, "References", multiple=True) != refs):
                return None
            text, count = mail_content(msg)
        except (ProviderError, binascii.Error, LookupError, UnicodeError, RecursionError):
            return None
        return ids[0] if count == 0 and same_words(text, body) else None

    def copies(self, packet, body, facts, refs):
        """Stored sent copies newer than the plan's position that match sender, recipient, parent and words."""
        position = int(facts["position"])
        # Conversations with sent mail to the owner whose latest message is newer than the plan. This
        # also finds a reply whose parent has since been deleted.
        rows = self.listing(self.api("GET", "messages", {"q": "in:sent to:" + self.recipient(packet), "maxResults": 50}), 50)
        anchors = [row["id"] for row in rows if int(row["id"], 16) > position
                   and (facts["thread"] is None or row["threadId"] == facts["thread"])]
        found, seen = [], set()
        for anchor in anchors:
            thread, items = self.conversation(anchor, reload=True)
            if facts["thread"] is not None and thread != facts["thread"]:
                continue
            for item in items:
                if int(item, 16) <= position or item in seen:
                    continue
                seen.add(item)
                r = self.fetch(item, thread=thread, sent=None)
                labels = self.labels(r)
                if "SENT" in labels and not labels & {"DRAFT", "SPAM", "TRASH"}:
                    mid = self.copy(r, packet, body, refs)
                    if mid is not None:
                        found.append(dict(id=r["id"], threadId=r["threadId"], message_id=mid))
                        if getattr(self, "retain_original", False):
                            self._sent_copy = (mid, r["id"], r["raw"])
        return found

    def pressed(self, intent, packet, *, record=False):
        """Whether the send key was (about to be) pressed for this intent, recorded beside the plan."""
        store = getattr(self.services, "gmail_plan", None)
        key = digest([self.account, self.peer, packet])
        if store is None:
            held = self.__dict__.setdefault("_pressed", set())
            if record:
                held.add(intent)
            return intent in held
        facts = store(self.settings, "pressed." + intent, key, {"pressed": True} if record else None)
        return facts == {"pressed": True}

    def confirm(self, intent, packet, found):
        """Record the receipt with the Message-ID Google assigned, read back from the stored copy."""
        self.parent_locator(found["message_id"], packet.get("pin"), {"id": found["id"], "threadId": found["threadId"]})
        if getattr(self, "retain_original", False):
            mid, gid, data = self._sent_copy
            require((mid, gid) == (found["message_id"], found["id"]), "gmail-receipt-identity")
            self.observed_sent = {"id": gid, "raw": base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))}
        return self.receipt(intent, packet, found["message_id"], "provider-accepted")

    def receive(self, wire):
        require(type(wire) is dict and set(wire) == {"message"} and matches(GMAIL_ID, wire["message"]),
                "gmail-message-locator-required")
        self.primary()
        r = self.fetch(wire["message"], sent=False)  # spam, trash, drafts and own sent mail stay out
        stamp = r.get("internalDate")
        require(isinstance(stamp, str) and re.fullmatch(r"[0-9]{1,15}", stamp) is not None, "invalid-provider-time")
        raw = r.get("raw")
        require(not isinstance(raw, str) or len(raw) <= 2_400_000, "gmail-message-too-large")
        require(isinstance(raw, str) and raw and len(raw.rstrip("=")) % 4 != 1
                and re.fullmatch(r"[A-Za-z0-9_-]+={0,2}", raw) is not None, "gmail-message-format")
        stripped = raw.rstrip("=")
        data = base64.urlsafe_b64decode(stripped + "=" * (-len(stripped) % 4))
        when = datetime.fromtimestamp(int(stamp) / 1000, timezone.utc).isoformat(timespec="milliseconds")
        event = self.mail_event(data, "<gmail." + r["id"] + "@mail.gmail.invalid>", when, self.settings["authserv_id"])
        # A preview must never become an instruction, filing command or read receipt.
        facts = event["facts"]
        require(not facts.get("omissions"), "gmail-body-too-long")
        if getattr(self, "retain_original", False):
            self.observed_inbox = {"id": r["id"], "raw": data}
        self._received_parent = (event["id"], {"id": r["id"], "threadId": r["threadId"]})
        return event

    def readback(self, packet, body, facts, refs):
        found = []
        for delay in self.readback_delays:
            if delay:
                time.sleep(delay)
            found = self.copies(packet, body, facts, refs)
            if found:
                break
        return found

    def send(self, intent, packet):
        self.destination(intent, packet)
        self.primary()
        body, facts, refs = self.plan(intent, packet, retain=True)
        prior = self.copies(packet, body, facts, refs)
        if prior:
            # A matching copy is already in the mailbox. Reconcile; never send a second copy.
            require(len(prior) == 1, "gmail-duplicate-send-evidence")
            return self.confirm(intent, packet, prior[0])
        # The key may have been pressed already while its copy is not yet visible. Never press twice.
        require(not self.pressed(intent, packet), "gmail-receipt-unverified")
        to = self.recipient(packet)
        require(packet.get("outside") is None or facts["parent"] is not None, "outside-reply-needs-original")
        if facts["parent"] is not None:
            payload = {"mode": "reply", "parent": facts["parent"], "to": to, "body": body}
        else:
            payload = {"mode": "compose", "to": to, "subject": facts["subject"], "body": body}
        if to != self.peer:
            payload["outside"] = True

        def before_key():
            self.before_effect()
            self.pressed(intent, packet, record=True)  # durable before the key; a crash here leaves it unsent
        r = self.api("POST", "messages/send", None, payload, before_key)
        require(type(r) is dict and r.get("submitted") is True, "gmail-acceptance-unverified")
        if getattr(self, "history_submitted", None):
            self.history_submitted()
        found = self.readback(packet, body, facts, refs)
        # No readable copy, or more than one, leaves the send uncertain; it is never repeated automatically.
        require(len(found) == 1, "gmail-receipt-unverified")
        return self.confirm(intent, packet, found[0])

    def lookup(self, intent, packet, *, provider_id=None):
        self.destination(intent, packet)
        self.primary()
        body, facts, refs = self.plan(intent, packet)
        found = self.copies(packet, body, facts, refs)
        if len(found) != 1:
            # Absence is not evidence that nothing was sent. Keep the effect uncertain.
            return None
        require(provider_id in (None, found[0]["message_id"]), "gmail-receipt-identity")
        return self.confirm(intent, packet, found[0])


TRANSPORT, DRIVER = Gmail.transport, Gmail.driver


def settings_keys(settings):
    # Gmail declares its fixed driver.
    require(settings.get("driver") == Gmail.driver, "driver-unavailable")
    require(settings.get("authserv_id") == "mx.google.com", "gmail-settings")
    return {"driver", "session_ref", "session_sha256", "authserv_id"}


def open(settings, *, services, before_effect, before_request=None):
    require(mailbox(settings["account"]) and mailbox(settings["peer"])
            and settings["account"].casefold() != settings["peer"].casefold(), "mail-settings")
    return Gmail(settings, gmail_web().Services() if services is None else services, before_effect, before_request)
