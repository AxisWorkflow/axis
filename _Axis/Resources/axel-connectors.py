"""The core of every Axel connector: mail facts, the owner check, the private route base and the Plugin loader."""
from __future__ import annotations
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint

import base64
import binascii
from datetime import datetime, timezone
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import getaddresses, parsedate_to_datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time


_spec = importlib.util.spec_from_file_location("axis_axel_provider_io", Path(__file__).with_name("axel-provider-io.py"))
io = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(io)
require = io.require
ProviderError = io.ProviderError
PHONE = re.compile(r"\+[1-9][0-9]{6,14}\Z")
DNS_NAME = re.compile(r"(?=.{1,253}\Z)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\Z")
MSG_ID = re.compile(r"<[A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]+@[A-Za-z0-9.-]+>")
MESSAGE_SID = re.compile(r"SM[0-9a-fA-F]{32}\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")
WA_ID = re.compile(r"[A-Za-z0-9_-]{1,180}\Z")
ANCHOR = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}/\d{4}(?:\.\d{2}){5}\.\d{3}Z"


def matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def mailbox(value):
    if not isinstance(value, str) or value.count("@") != 1 or len(value) > 254:
        return False
    local, domain = value.split("@")
    return (0 < len(local) <= 64 and re.fullmatch(r"[A-Za-z0-9_+'-]+(?:\.[A-Za-z0-9_+'-]+)*", local)
            and matches(DNS_NAME, domain))


def words(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value
            and len(value.encode()) <= 131072, "unsupported-message-body")
    return value


def observed(value):
    try:
        stamp = datetime.fromisoformat(value.replace("Z","+00:00"))
        require(stamp.utcoffset() is not None and stamp <= datetime.now(timezone.utc), "invalid-provider-time")
        return stamp.astimezone(timezone.utc).isoformat(timespec="milliseconds")
    except (TypeError, AttributeError, ValueError, OverflowError):
        raise ProviderError("invalid-provider-time") from None


def digest(value):
    data = json.dumps(value, ensure_ascii=False, separators=(",",":"), sort_keys=True, allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def address(msg, field, expected):
    values = msg.get_all(field, [])
    require(len(values) == 1 and not values[0].defects and len(values[0].addresses) == 1
            and values[0].addresses[0].addr_spec == expected
            and all(group.display_name is None for group in values[0].groups), "mail-address-scope")


def identifiers(msg, name, multiple=False):
    values = msg.get_all(name, [])
    if not values:
        return []
    require(len(values) == 1 and not values[0].defects, "mail-reference-ambiguous")
    parts = str(values[0]).split()
    require(0 < len(parts) <= (32 if multiple else 1) and all(matches(MSG_ID, part) and len(part) <= 256
            for part in parts), "mail-reference-ambiguous")
    return parts


def mail_content(msg):
    # Select one unambiguous body and count attachments without retaining them.
    count = 0
    body = []
    def visit(part, depth):
        nonlocal count
        require(depth <= 12 and not part.defects, "mail-mime-unsupported")
        if part.get_content_disposition() == "attachment" or part.get_filename() is not None:
            count += 1
            return
        kind = part.get_content_type()
        if kind in ("multipart/mixed","multipart/alternative"):
            children = list(part.iter_parts())
            require(0 < len(children) <= 128, "mail-mime-unsupported")
            for child in children:
                if kind == "multipart/alternative" and child.get_content_type() == "text/html":
                    continue
                visit(child, depth+1)
        elif kind == "text/plain":
            require(part.get("Content-Transfer-Encoding","7bit").lower() in
                    {"base64","quoted-printable","7bit","8bit","binary"}, "mail-mime-unsupported")
            raw = part.get_payload(decode=True)
            require(isinstance(raw,bytes) and not part.defects, "mail-mime-unsupported")
            body.append(raw.decode(part.get_content_charset() or "us-ascii", errors="strict"))
        else:
            raise ProviderError("mail-mime-unsupported")
    visit(msg, 0)
    require(len(body) == 1 and count <= 1000, "mail-body-ambiguous")
    return words(body[0]), count


def without_comments(value):
    """Drop RFC comments, including nested or escaped parentheses. A quoted value (RFC 8601 allows one,
    and the provider writes one) becomes an empty quoted token, so nothing inside it can be read as a
    verdict or a separator."""
    result = []
    depth = 0
    escape = quoted = False
    for c in value:
        if depth:
            if escape:
                escape = False
            elif c == "\\":
                escape = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
        elif quoted:
            if escape:
                escape = False
            elif c == "\\":
                escape = True
            elif c == '"':
                quoted = False
                result.append('""')
            else:
                require(c.isprintable() or c in "\t", "mail-authentication-format")
        elif c == "(":
            depth = 1
            result.append(" ")
        elif c == '"':
            quoted = True
        else:
            require(c not in ")\\" and (c.isprintable() or c in "\r\n\t"), "mail-authentication-format")
            result.append(c)
    require(depth == 0 and not quoted, "mail-authentication-format")
    return "".join(result)


def signing_domain(props):
    """The one domain a DKIM pass signed for: its header.d when it names one, else the domain of its header.i.
    A header.i outside a named header.d, or a repeated value, gives None."""
    signed, identities = props.get("header.d", []), props.get("header.i", [])
    if len(signed) > 1 or len(identities) > 1:
        return None
    # d= is a domain, never a mailbox. Only i= can supply an address.
    identity = None
    if identities:
        if identities[0].count("@") != 1:
            return None
        identity = identities[0].split("@")[1]
    for value in signed + ([identity] if identity is not None else []):
        if len(value) > 253 or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                                       for label in value.split(".")):
            return None
    if not signed:
        return identity
    if identity and not (identity == signed[0] or identity.endswith("." + signed[0])):
        return None
    return signed[0]


def provider_authentication(msg, authserv, peer):
    """Accept SPF, DKIM and DMARC passes aligned with the owner's domain from the mailbox provider's own verdict.

    The provider prepends its Authentication-Results. Only the topmost field may carry the pinned
    authserv-id; a sender-supplied field claiming the same verifier holds the message.
    """
    domain = peer.rsplit("@", 1)[1].lower()
    fields = []
    for raw in msg.get_all("Authentication-Results", []):
        text = str(raw)
        require(len(text) <= 8192, "mail-authentication-format")
        parts = without_comments(text).split(";")
        fields.append((parts[0].strip().lower(), parts[1:]))
    require(fields and fields[0][0] == authserv.lower()
            and [name for name, _ in fields].count(authserv.lower()) == 1, "mail-authentication-unverified")
    outcomes = {"spf": [], "dkim": [], "dmarc": []}
    for part in fields[0][1]:
        tokens = part.split()
        if not tokens:
            continue
        method, _, result = tokens[0].lower().partition("=")
        if method not in outcomes:
            continue
        props = {}
        for item in tokens[1:]:
            key, eq, val = item.partition("=")
            require(eq and key and val, "mail-authentication-format")
            props.setdefault(key.lower(), []).append(val.lower())
        outcomes[method].append((result.lower(), props))

    def one(props, name):
        values = props.get(name, [])
        return values[0].rsplit("@", 1)[-1] if len(values) == 1 else None

    spf, dmarc = outcomes["spf"], outcomes["dmarc"]
    require(len(spf) == 1 and spf[0][0] == "pass" and spf[0][1].get("smtp.mailfrom") == [peer.casefold()],
            "owner-spf-not-for-owner-address")
    # No second passing signature can rescue a conflicting or malformed signing claim.
    signers = [signing_domain(props) for result, props in outcomes["dkim"] if result == "pass"]
    require(signers and all(signer == domain for signer in signers), "owner-dkim-not-aligned")
    require(len(dmarc) == 1 and dmarc[0][0] == "pass" and one(dmarc[0][1], "header.from") == domain,
            "owner-dmarc-failed")


def private_headers(msg, sender, recipient):
    """One visible sender and recipient, with no copy, list or automatic-reply signal.

    A Reply-To never keeps mail from being read. A reply goes to the enrolled correspondent only.
    """
    require(not any(header.lower() in {"cc", "bcc", "sender", "list-id", "list-post", "list-unsubscribe"}
                    or header.lower().startswith("resent-") for header in msg.keys()), "mail-audience-ambiguous")
    automatic = msg.get_all("Auto-Submitted", [])
    precedence = msg.get_all("Precedence", [])
    require(all(str(v).strip().lower() == "no" for v in automatic)
            and not any(str(v).strip().lower() in {"bulk", "list", "junk", "auto_reply"} for v in precedence),
            "mail-automatic-message")
    address(msg, "From", sender)
    address(msg, "To", recipient)


UNREADABLE = "[Unreadable message: {reason}. The original stays in the mailbox.]"


def single_address(msg, field):
    """The one address of a header, or None when it is absent, repeated, a group or malformed."""
    values = msg.get_all(field, [])
    if len(values) != 1 or values[0].defects or len(values[0].addresses) != 1:
        return None
    addr = values[0].addresses[0].addr_spec
    return addr.casefold() if mailbox(addr) else None


def address_count(msg, field):
    try:
        return sum(len(v.addresses) for v in msg.get_all(field, []))
    except (AttributeError, TypeError):
        return 0


def aligned(domain, other):
    """Relaxed alignment: the same domain, or one a subdomain of the other."""
    return bool(domain and other) and (domain == other or domain.endswith("." + other) or other.endswith("." + domain))


def sender_verdicts(msg, authserv, sender):
    """The provider's topmost verdicts for the message's own sender, as facts: SPF pass for its envelope
    domain, a DKIM pass aligned with its From domain, DMARC pass for its From domain. Never raises."""
    verdict = {"spf": False, "dkim": False, "dmarc": False}
    if sender is None:
        return verdict
    domain = sender.rsplit("@", 1)[1]
    try:
        fields = []
        for raw in msg.get_all("Authentication-Results", []):
            text = str(raw)
            require(len(text) <= 8192, "mail-authentication-format")
            parts = without_comments(text).split(";")
            fields.append((parts[0].strip().lower(), parts[1:]))
        if not fields or fields[0][0] != authserv.lower() or [n for n, _ in fields].count(authserv.lower()) != 1:
            return verdict
        for part in fields[0][1]:
            tokens = part.split()
            if not tokens:
                continue
            method, _, result = tokens[0].lower().partition("=")
            props = {}
            for item in tokens[1:]:
                key, eq, val = item.partition("=")
                if eq:
                    props.setdefault(key.lower(), []).append(val.lower())
            ends = lambda name: [v.rsplit("@", 1)[-1] for v in props.get(name, [])]
            if method == "spf" and result == "pass" and len(ends("smtp.mailfrom")) == 1 and "." in ends("smtp.mailfrom")[0]:
                verdict["spf"] = True  # a pass that names the domain it passed for
                verdict["spf_aligned"] = aligned(ends("smtp.mailfrom")[0], domain)
            elif method == "dkim" and result == "pass" and aligned(signing_domain(props), domain):
                verdict["dkim"] = True
            elif method == "dmarc" and result == "pass" and ends("header.from") == [domain]:
                verdict["dmarc"] = True
    except ProviderError:
        return {"spf": False, "dkim": False, "dmarc": False}
    return verdict


def owner_check(msg, authserv, owner):
    """Project Owner authority, strictly: single From equal to the owner, the provider's SPF pass for that
    exact address, a DKIM pass for its domain, DMARC pass, and no Sender or Resent header naming anyone else.
    Returns "verified" or the named reason the claim fails."""
    if owner is None:
        return "no-project-owner"
    if single_address(msg, "From") != owner.casefold():
        return "not-owner-address"
    if msg.get_all("Sender", []) and single_address(msg, "Sender") != owner.casefold():
        return "sender-header"
    if any(h.lower().startswith("resent-") for h in msg.keys()):
        return "resent"
    try:
        provider_authentication(msg, authserv, owner)
    except ProviderError as exc:
        return {"mail-authentication-format": "authentication-format",
                "mail-authentication-unverified": "no-provider-verdict"}.get(str(exc), str(exc))
    return "verified"


def owner_verified(msg, authserv, owner):
    return owner_check(msg, authserv, owner) == "verified"


class _Text(__import__("html.parser", fromlist=["HTMLParser"]).HTMLParser):
    """HTML read as text: tags dropped, links written as plain addresses, scripts and styles ignored."""
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self.skip += 1
        elif tag in self.BLOCK:
            self.out.append("\n")
        if tag == "a":
            href = dict(attrs).get("href") or ""
            if href.startswith(("http://", "https://", "mailto:")):
                self.out.append(" <" + href + "> ")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_text(markup):
    parser = _Text()
    parser.feed(markup)
    parser.close()
    lines = [" ".join(line.split()) for line in "".join(parser.out).splitlines()]
    return "\n".join(line for line in lines if line)


def readable_body(msg, *, strict=False):
    """Prefer plain text to alternate HTML. Strict intake holds ambiguous bodies for review."""
    plain, markup, count = [], [], 0

    def visit(part, depth):
        nonlocal count
        require(depth <= 12 and not (strict and part.defects), "mail-mime-unsupported")
        if part.get_content_disposition() == "attachment" or part.get_filename() is not None:
            count += 1
            return
        kind = part.get_content_type()
        if part.is_multipart():
            children = list(part.iter_parts())
            require(len(children) <= 128, "mail-mime-unsupported")
            bodies = 0
            for child in children:
                before = len(plain) + len(markup)
                visit(child, depth + 1)
                if len(plain) + len(markup) > before:
                    bodies += 1
            if strict:
                require(kind.startswith("multipart/"), "mail-mime-unsupported")
                require(bodies <= 1 or kind == "multipart/alternative", "mail-body-ambiguous")
        elif kind in ("text/plain", "text/html"):
            raw = part.get_payload(decode=True)
            require(isinstance(raw, bytes) and not (strict and part.defects), "mail-mime-unsupported")
            if strict:
                require(part.get("Content-Transfer-Encoding", "7bit").lower() in
                        {"base64", "quoted-printable", "7bit", "8bit", "binary"}, "mail-mime-unsupported")
            text = raw.decode(part.get_content_charset() or "us-ascii", errors="strict" if strict else "replace")
            (plain if kind == "text/plain" else markup).append(text)
        else:
            require(not strict or not kind.startswith("text/"), "mail-mime-unsupported")
            count += 1  # Inline images and other parts are counted, never read.

    visit(msg, 0)
    if strict:
        require(len(plain) <= 1 and len(markup) <= 1, "mail-body-ambiguous")
    if plain:
        return plain[0], count, "plain" if len(plain) == 1 else "first-of-several"
    if markup:
        return html_text(markup[0]), count, "html-as-text"
    return "", count, "none"


def mail_facts(msg, account, authserv):
    """Who wrote, who else received, and what kind of mail this is. Facts for the reader, never a refusal."""
    sender = single_address(msg, "From")
    to = [a.addr_spec.casefold() for v in msg.get_all("To", []) for a in getattr(v, "addresses", ())]
    cc = [a.addr_spec.casefold() for v in msg.get_all("Cc", []) for a in getattr(v, "addresses", ())]
    reply_to = msg.get_all("Reply-To", [])
    targets = [a.addr_spec.casefold() for v in reply_to for a in getattr(v, "addresses", ())]
    delivered = {str(v).strip().casefold() for v in msg.get_all("Delivered-To", [])}
    automatic = (any(str(v).strip().lower() != "no" for v in msg.get_all("Auto-Submitted", []))
                 or any(str(v).strip().lower() in {"bulk", "junk", "auto_reply"} for v in msg.get_all("Precedence", []))
                 or (msg.get_content_type() == "multipart/report") or msg.get("X-Autoreply") is not None)
    listed = (any(h.lower() in {"list-id", "list-post", "list-unsubscribe"} for h in msg.keys())
              or any(str(v).strip().lower() == "list" for v in msg.get_all("Precedence", [])))
    verdict = sender_verdicts(msg, authserv, sender)
    spf_aligned = verdict.pop("spf_aligned", False)
    return dict(
        sender=sender or "unknown", sender_count=address_count(msg, "From"), sender_header="Sender" in msg,
        verification=verdict,
        # DMARC pass for the From domain, with the aligned evidence DMARC rests on (DKIM or SPF).
        sender_verified=bool(verdict["dmarc"] and (verdict["dkim"] or spf_aligned)),
        to=len(to), cc=len(cc), mailbox_in_to=account.casefold() in to,
        bcc_suspected=account.casefold() not in to + cc, delivered_elsewhere=bool(delivered - {account.casefold()}),
        reply_to="none" if not targets else "several" if len(targets) > 1 or len(reply_to) > 1
        else "sender" if targets[0] == sender else "other",
        list=listed, automatic=automatic, resent=any(h.lower().startswith("resent-") for h in msg.keys()))


def reply_subject(subject):
    clean = " ".join("".join(c for c in subject if c.isprintable()).split())[:180]
    if not clean:
        return "Axel"
    return clean if clean[:3].lower() == "re:" else "Re: " + clean



class PrivateRoute:
    wire_key = "delivery"

    def __init__(self, settings, services, before_effect):
        self.settings = settings
        self.services = services
        self.transport_io = ("provider" if isinstance(services, io.Services)
                             or getattr(services, "transport_io", None) == "provider" else "injected")
        self.before_effect = before_effect
        self.account = settings["account"]
        self.peer = settings["peer"]
        # The verified Project Owner address or number. The host sets it from the project's Project Owner file;
        # a driver used without the host knows no owner unless one is given.
        self.owner = None

    def destination(self, intent, packet):
        expect = dict(transport=self.transport, account=self.account, conversation=self.peer, owner_peer=self.peer)
        require(matches(HEX,intent) and type(packet) is dict and packet.get("destination") == expect
                and packet.get("audience") == "private", "connector-destination-mismatch")
        require(intent == digest([packet.get("project"), packet.get("operation")]), "connector-intent-mismatch")
        return words(packet.get("body"))

    def recipient(self, packet):
        """The one recipient of a text send: the Project Owner, or the outside sender the host admitted."""
        outside = packet.get("outside")
        if outside is None:
            return self.peer
        require(type(outside) is dict and set(outside) == {"to"} and matches(PHONE, outside["to"])
                and outside["to"] not in (self.account, self.peer), "outside-reply-recipient")
        return outside["to"]

    def outside_event(self, identifier, sender, body, when):
        """A text message from anyone but the verified Project Owner: open data, in the sender's own conversation."""
        # A text sender is only what the carrier reports: never a verified sender.
        facts = dict(sender=sender, sender_verified=False, owner_claim=False, owner_verified=False,
                     owner_check="no-project-owner" if self.owner is None else "not-owner-address",
                     readable=True, attachment_count=0)
        return dict(transport=self.transport, account=self.account, conversation=self.peer, sender=sender,
                    audience="open", id=identifier, body=words(body), observed=observed(when), facts=facts)

    def event(self, identifier, body, when):
        event = dict(transport=self.transport, account=self.account, conversation=self.peer, sender=self.peer,
                     audience="private", id=identifier, body=words(body), observed=observed(when))
        if body.splitlines()[0] == "AXEL-NEW":
            event["new_topic"] = True
        if self.transport != "whatsapp":
            event["recipients"] = [self.account]
        return event

    def mail_event(self, raw, fallback_id, when, authserv):
        """Every readable message becomes an event. Only the verified Project Owner's mail is private;
        everything else is open mail, carried as data with its facts. Undecodable mail is a visible event."""
        try:
            msg = BytesParser(policy=policy.default).parsebytes(raw)
            facts = mail_facts(msg, self.account, authserv)
            gmail = getattr(self, "driver", None) == "gmail-web/v1"
            body, count, source = readable_body(msg, strict=gmail)
            if gmail:
                require(body.strip() and source in {"plain", "html-as-text"}, "mail-body-ambiguous")
            ids = [i for i in str(msg.get("Message-ID", "")).split() if matches(MSG_ID, i) and len(i) <= 256]
            check = owner_check(msg, authserv, self.owner)
            verified = check == "verified"
            try:
                parent = identifiers(msg, "In-Reply-To")
                ancestry = identifiers(msg, "References", multiple=True)
                if parent and ancestry and parent[0] != ancestry[-1]:
                    parent, ancestry, facts["references"] = [], [], "ambiguous"
            except ProviderError:
                parent, ancestry, facts["references"] = [], [], "ambiguous"
        except (ProviderError, binascii.Error, LookupError, UnicodeError, RecursionError, AttributeError, TypeError,
                ValueError):
            facts = dict(sender="unknown", readable=False)
            body, count, source, ids, verified, parent, ancestry, check = (
                UNREADABLE.format(reason="its structure could not be decoded"), 0, "none", [], False, [], [], "unreadable")
        identifier = ids[0] if len(ids) == 1 else fallback_id
        facts.update(body_source=source, attachment_count=count, message_id="native" if len(ids) == 1 else "missing")
        if not body.strip():
            body = "[No readable text.]"
        if len(body.encode()) > 131072:
            body = body.encode()[:131072].decode(errors="ignore")
            facts["omissions"] = "text shortened to 128 KiB"
        facts["owner_claim"] = facts.get("sender") == (self.owner or "").casefold() and self.owner is not None
        facts["owner_verified"] = verified
        facts["owner_check"] = check
        if verified:
            event = self.event(identifier, body, when)
        else:
            sender = facts.get("sender", "unknown")
            event = dict(transport=self.transport, account=self.account, conversation=self.peer,
                         sender=sender if sender != "unknown" else "unknown-sender", audience="open",
                         id=identifier, body=words(body), observed=observed(when))
        event["facts"] = facts
        if parent:
            event["in_reply_to"] = parent[0]
        if ancestry:
            event["references"] = ancestry
        event["attachment_count"] = count
        return event

    def receipt(self, intent, packet, provider_id, state):
        return dict(intent=intent, packet_digest=digest(packet), transport=self.transport, account=self.account,
                    conversation=self.peer, audience="private", provider_id=provider_id, state=state,
                    observed=datetime.now(timezone.utc).isoformat(timespec="milliseconds"))

    def lookup(self, intent, packet, *, provider_id=None):
        self.destination(intent,packet)
        return None

    def delivery(self, wire):
        require(type(wire) is dict and set(wire) == {"delivery"} and matches(HEX,wire["delivery"]),
                "private-delivery-locator-required")
        record = self.services.delivery(self.settings["delivery_dir"], wire["delivery"])
        require(type(record) is dict and record.get("delivery") == wire["delivery"], "private-delivery-mismatch")
        return record



# --- Connector Plugins -------------------------------------------------------------------------------------------
# A connector is a Plugin folder with PLUGIN.md and connector.py. Shipped ones (`axis-*`) are found in the Plugins
# folder beside this Resources folder; a user's own one is opened only from the folder the bridge resolved after
# checking the project's Plugin state. The core never depends on a Plugin: without one, a route is held.

PLUGINS = Path(__file__).resolve().parent.parent / "Plugins"
PLUGIN_NAME = re.compile(r"[a-z0-9][a-z0-9-]{1,38}[a-z0-9]\Z")
COMMON_SETTINGS = frozenset({"account", "peer", "dedicated"})
_modules = {}


class _Core:
    """What a connector module sees of the core: every name of this file, read at use time."""

    def __getattr__(self, name):
        try:
            return globals()[name]
        except KeyError:
            raise AttributeError(name) from None


CORE = _Core()


def plugin_data(folder):
    """The checked data at the end of a Plugin's PLUGIN.md, or None when it is missing or malformed."""
    try:
        text = (Path(folder) / "PLUGIN.md").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    match = re.search(r"<!-- axis:plugin:begin -->\n(.*?)\n<!-- axis:plugin:end -->", text, re.S)
    if not match:
        return None
    data = {}
    for line in match[1].splitlines():
        key, sep, value = line.partition(": ")
        if not sep or key in data:
            return None
        data[key] = value.strip()
    return data


def provides(folder):
    """(transport, driver) of a well-formed connector Plugin folder, else None."""
    data = plugin_data(folder)
    if not data or data.get("kind") != "connector" or data.get("name") != Path(folder).name:
        return None
    parts = data.get("provides", "").split()
    if len(parts) != 2 or parts[0] not in ("email", "sms", "whatsapp") or not (Path(folder) / "connector.py").is_file():
        return None
    return parts[0], parts[1]


def shipped_connector(transport, driver=None):
    """(name, folder, driver) of the one shipped connector Plugin for this transport and driver."""
    found = []
    if PLUGINS.is_dir():
        for folder in sorted(PLUGINS.iterdir()):
            if folder.name.startswith("axis-") and folder.is_dir() and not folder.is_symlink():
                offer = provides(folder)
                if offer and offer[0] == transport and driver in (None, offer[1]):
                    found.append((folder.name, folder, offer[1]))
    require(len(found) == 1, "driver-unavailable")
    return found[0]


def plugin_files(folder):
    """Content digests of every regular file in a Plugin folder, by relative path. A link fails closed."""
    folder = Path(folder)
    files = {}
    for path in sorted(folder.rglob("*")):
        require(not path.is_symlink(), "plugin-link-refused")
        if path.is_file() and "__pycache__" not in path.parts:
            files[path.relative_to(folder).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def own_usable(folder):
    """A connector that is not a shipped one runs only from a project's `_Axis/Plugins/{name}/` while that
    project's Plugin state shows it usable: enabled and approved for its present files."""
    folder = Path(folder)
    root = folder.parents[2] if len(folder.parents) > 2 else None
    require(root is not None and folder.parent.name == "Plugins" and folder.parent.parent.name == "_Axis"
            and PLUGIN_NAME.fullmatch(folder.name) is not None and not folder.name.startswith("axis-"),
            "plugin-registration")
    spec = importlib.util.spec_from_file_location("axis_plugin_state", Path(__file__).with_name("plugins.py"))
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    state = helper.state(root, folder.name)
    require(state["usable"], "plugin-" + str(state["reason"]) + "-" + folder.name)
    return state


def connector_module(folder):
    """Load a connector Plugin's connector.py once per core instance. It reads the core as `core`.
    A user's own connector is checked as usable on every call, before its file is run or reused."""
    folder = Path(folder)
    shipped = folder.name.startswith("axis-") and folder.resolve().parent == PLUGINS
    if not shipped:
        own_usable(folder)
    key = str(folder.resolve())
    if key not in _modules:
        offer = provides(folder)
        require(offer is not None, "plugin-malformed-" + folder.name)
        spec = importlib.util.spec_from_file_location("axis_plugin_" + folder.name.replace("-", "_"),
                                                      folder / "connector.py")
        module = importlib.util.module_from_spec(spec)
        module.core = CORE
        spec.loader.exec_module(module)
        require(getattr(module, "TRANSPORT", None) == offer[0] and getattr(module, "DRIVER", None) == offer[1],
                "plugin-malformed-" + folder.name)
        _modules[key] = module
    return _modules[key]


def admit(event, *, transport, account, peer, owner):
    """The core's own reading of a connector's event, the same for every connector.

    A message is the Project Owner's only when the connector reports it private, from the route's one peer,
    that peer is the recorded Project Owner and, for mail, its facts say the owner check passed (SPF, DKIM and DMARC).
    Any other private claim from that peer becomes open data with its facts; a private claim from another sender
    is refused by the route binding, as before.
    """
    if type(event) is not dict or event.get("audience") != "private":
        return event
    facts = event.get("facts") if isinstance(event.get("facts"), dict) else {}
    sender = event.get("sender")
    if not (isinstance(sender, str) and isinstance(peer, str) and sender.casefold() == peer.casefold()):
        return event  # a private claim from anyone but the route's peer is refused by the route binding
    same = (isinstance(sender, str) and owner is not None and isinstance(peer, str)
            and sender.casefold() == peer.casefold() == owner.casefold())
    if transport == "email":
        same = same and facts.get("owner_verified") is True and facts.get("owner_check") == "verified"
    if same and event.get("transport") == transport and event.get("account") == account:
        return event
    kept = {k: v for k, v in facts.items() if k in {"sender", "sender_count", "sender_header", "verification",
            "sender_verified", "to", "cc", "mailbox_in_to", "bcc_suspected", "delivered_elsewhere", "reply_to",
            "list", "automatic", "resent", "body_source", "attachment_count", "message_id", "references",
            "omissions", "readable"}}
    kept.update(sender=sender if isinstance(sender, str) else "unknown", owner_verified=False,
                owner_claim=bool(owner is not None and isinstance(sender, str) and sender.casefold() == owner.casefold()),
                owner_check="core-not-verified-owner")
    if transport != "email":
        kept["sender_verified"] = False
    opened = {k: event[k] for k in ("transport", "account", "conversation", "id", "body", "observed",
                                    "attachment_count") if k in event}
    if transport == "email":
        opened.update({k: event[k] for k in ("in_reply_to", "references") if k in event})
    opened.update(audience="open", sender=sender if isinstance(sender, str) and sender else "unknown-sender",
                  facts=kept)
    return opened


def open_connector(transport, settings, *, before_effect, services=None, before_request=None, owner=None,
                   plugin=None):
    """Open one private route's connector through the Plugin that provides its transport and driver.

    `plugin` is the folder of a user's own connector, already checked by the bridge; without it the shipped
    connector Plugin for this transport and the settings' driver is used. The bridge owns qualification,
    the owner rules, the reply decision and effect deduplication.
    """
    require(type(settings) is dict and callable(before_effect), "connector-registration-required")
    require(isinstance(transport, str) and transport in ("email", "sms", "whatsapp")
            and COMMON_SETTINGS <= set(settings), "connector-settings")
    if plugin is None:
        _, folder, driver = shipped_connector(transport, settings.get("driver"))
    else:
        folder = Path(plugin)
        offer = provides(folder)
        require(offer is not None and offer[0] == transport
                and settings.get("driver", offer[1]) == offer[1], "driver-unavailable")
        driver = offer[1]
    module = connector_module(folder)
    extras = set(module.settings_keys(settings))
    require(set(settings) == COMMON_SETTINGS | extras and settings["dedicated"] is True
            and settings["account"] != settings["peer"], "connector-settings")
    for key in ("delivery_dir", "credential_ref", "session_ref"):
        if key in settings:
            value = settings[key]
            require(isinstance(value, str) and Path(value).is_absolute() and ".." not in Path(value).parts,
                    "private-path-required")
    if "credential_ref" in settings:
        require(matches(HEX, settings["credential_sha256"]), "credential-review-required")
    if "session_ref" in settings:
        require(matches(HEX, settings["session_sha256"]), "session-review-required")
    connector = module.open(dict(settings), services=services, before_effect=before_effect,
                            before_request=before_request)
    require(getattr(connector, "transport", None) == transport and getattr(connector, "driver", None) == driver,
            "connector-identity")
    connector.plugin = folder.name
    connector.owner = owner
    return connector
