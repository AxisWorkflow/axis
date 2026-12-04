"""Shared, network-free Axel adapter contract. The host supplies verified envelope metadata.

Keep the enrollment identity separate from a current membership and project-grant pin. Compare the
pin at project import, private history access, privileged execution and actual provider acceptance.
Only a qualified host may attest a complete audience, safe history visibility and immutable delivery.
Rotate the version after a membership change, a gap or a move. An unqualified service holds the group.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Protocol


class RouteError(ValueError):
    """A route or observation did not meet its contract."""


def require(condition, reason):
    if not condition:
        raise RouteError(reason)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def event_key(event):
    """An event's identity. An outside text message also names its sender, so two senders are two events;
    every other identity is unchanged."""
    parts = [event[k] for k in ("transport", "account", "conversation", "id")]
    if event.get("audience") == "open" and event.get("transport") in ("sms", "whatsapp"):
        parts.append(event["sender"])
    return digest(parts)


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def token(value):
    return (isinstance(value, str) and 0 < len(value) <= 256
            and value == value.strip() and all(ord(c) >= 32 for c in value) and "*" not in value)


def words(value, limit=16 * 1024):
    require(isinstance(value, str) and value.strip() and "\x00" not in value and len(value.encode()) <= limit, "message-body")


def observation_time(value):
    require(token(value), "event-time")
    try:
        instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise RouteError("event-time") from None
    require(instant.utcoffset() is not None, "event-time")
    return instant.astimezone(timezone.utc)


def group_audience(route, proof):
    """Intersect the enrolled project grant with a fresh, provider-owned observation."""
    require(isinstance(proof, dict) and proof.keys() == {
        "binding", "epoch", "observation", "readers", "complete", "valid_until",
        "history_safe", "bound_dispatch"}, "group-proof-required")
    require(proof["binding"] == route["pin"] and type(proof["epoch"]) is int
            and proof["epoch"] > 0 and token(proof["observation"]), "group-proof-binding")
    require(proof["complete"] is True and observation_time(proof["valid_until"]) > datetime.now(timezone.utc),
            "group-proof-incomplete-or-expired")
    readers = proof["readers"]
    require(isinstance(readers, list) and 0 < len(readers) <= 256 and all(token(r) for r in readers)
            and len(set(readers)) == len(readers), "group-reader-set")
    policy = route["group_policy"]
    require(policy["axel_peer"] in readers, "group-axel-absent")
    if set(readers) != {policy["owner_peer"], policy["axel_peer"]}:
        disclosure = "shared-reader-set"
    elif proof["history_safe"] is not True:
        disclosure = "group-history-unqualified"
    elif proof["bound_dispatch"] is not True:
        disclosure = "group-dispatch-unqualified"
    else:
        disclosure = "available"
    private = disclosure == "available"
    surface = policy["owner_surface"] if private else policy["shared_surface"]
    require(surface is not None, disclosure)
    audience = "owner-only" if private else "shared"
    # Immutable version includes the complete recipient set. Observation refreshes require
    # a fresh epoch in the fixture. Epochs must never recur after a continuity gap.
    pin = digest([route["pin"], proof["epoch"], proof["observation"], sorted(readers), audience])
    return dict(route, container="group", effective_audience=audience, surface=surface, private_disclosure=disclosure,
                audience_version=proof["epoch"], audience_proof=proof["observation"],
                reader_digest=digest(sorted(readers)), pin=pin)


def group_binding(route, proof, project_grant):
    current = group_audience(route, proof)
    grant = project_grant(route, current)
    require(isinstance(grant, str) and re.fullmatch(r"[0-9a-f]{64}", grant), "group-project-grant")
    return dict(current, pin=digest([current["pin"], grant]))


def owner_event(event):
    """Whether an event carries the Project Owner's words: never an open message, and email only when verified."""
    if event.get("audience") == "open":
        return False
    return event.get("transport") != "email" or (isinstance(event.get("facts"), dict) and event["facts"].get("owner_verified") is True)


def filing_command(body):
    """Reserve an exact top-level owner command. Everything after Source is quoted data."""
    first = body.partition("\n")[0]
    if first.split()[:2] != ["AXEL", "FILE-ONLY"]:
        return None
    match = re.fullmatch(r"AXEL FILE-ONLY ([0-9a-f-]{36})(?: ([A-Za-z0-9][A-Za-z0-9._-]{0,63}))?"
                         r"\r?\nSource: ([^\r\n]+)\r?\n\r?\n(.+)", body, re.DOTALL)
    require(match is not None, "filing-command")
    project, request, source, forwarded = match.groups()
    require(token(source), "filing-provenance")
    words(forwarded)
    return dict(project=project, request=request, source=source, forwarded=forwarded)


FACT_VALUES = (str, bool, int)
FACT_KEYS = frozenset({
    "sender", "sender_count", "sender_header", "verification", "sender_verified", "to", "cc", "mailbox_in_to",
    "bcc_suspected", "delivered_elsewhere", "reply_to", "list", "automatic", "resent", "body_source",
    "attachment_count", "message_id", "owner_claim", "owner_verified", "owner_check", "references", "omissions",
    "readable"})
# A text message carries the Project Owner's authority except for these effects, which need the owner's
# confirmation by email or at the desk (owner decision, 3 December 2026).
SMS_OWNER_EXCLUDES = ("spend", "delete", "send-to-others")


def mail_facts(facts):
    """Facts about a mail's sender, audience and kind: short scalar values, bounded, no message text."""
    require(isinstance(facts, dict) and 0 < len(facts) <= 32 and len(canonical(facts)) <= 4096, "mail-facts")
    for key, value in facts.items():
        require(key in FACT_KEYS, "mail-facts")  # facts describe a mail; they never carry its text
        if key == "verification":
            require(isinstance(value, dict) and set(value) == {"spf", "dkim", "dmarc"}
                    and all(type(v) is bool for v in value.values()), "mail-facts")
        else:
            require(isinstance(value, FACT_VALUES) and (not isinstance(value, str) or len(value) <= 256), "mail-facts")
    require(type(facts.get("owner_verified")) is bool, "mail-facts")
    return facts


def normalize_event(event):
    required = {"transport", "account", "conversation", "audience", "sender", "id", "body", "observed"}
    optional = {"quoted", "in_reply_to", "references", "thread", "branch", "new_topic", "question_code", "recipients",
                "attachment_count", "facts"}
    require(isinstance(event, dict) and required <= event.keys() <= required | optional, "event-fields")
    require(all(token(event[k]) for k in required - {"body"}), "event-envelope")
    words(event["body"], limit=128 * 1024)
    count = event.get("attachment_count", 0)
    require(type(count) is int and 0 <= count <= 1000, "attachment-count")
    utc = observation_time(event["observed"])
    medium = event["transport"]
    require(medium in {"whatsapp", "sms", "email"}, "unsupported-transport")
    require(event["audience"] in {"private", "group", "open"}, "audience")
    if event["audience"] == "open":
        # A message from anyone but the verified Project Owner: read as data with its facts, never as instructions.
        require("recipients" not in event and isinstance(event.get("facts"), dict)
                and event["facts"].get("owner_verified") is False
                and not ({"question_code", "thread", "branch", "quoted", "new_topic"} & event.keys()), "open-mail-event")
    elif medium in {"email", "sms"}:
        require(event["audience"] == "private" and event.get("recipients") == [event["account"]],
                "unqualified-recipient-set")
    else:
        require("recipients" not in event, "event-fields")
    if "question_code" in event:
        require(medium == "sms" and isinstance(event["question_code"], str)
                and re.fullmatch(r"[0-9a-f]{16}", event["question_code"])
                and not ({"quoted", "in_reply_to", "thread", "branch", "references"} & event.keys())
                and not event.get("new_topic"), "ambiguous-question-code")
    optional_refs = ("quoted", "in_reply_to", "thread", "branch")
    require(all(token(event[k]) for k in optional_refs if k in event), "reply-reference")
    require(("thread" in event) == ("branch" in event), "incomplete-thread-branch")
    require("quoted" not in event or medium == "whatsapp", "unsupported-quote")
    require(not ({"in_reply_to", "references"} & event.keys()) or medium == "email", "unsupported-mail-reference")
    refs = event.get("references", [])
    require(isinstance(refs, list) and len(refs) <= 32 and all(token(x) for x in refs), "mail-references")
    require(type(event.get("new_topic", False)) is bool, "new-topic")
    require(not (event.get("new_topic") and ({"quoted", "in_reply_to", "thread"} & event.keys() or refs)),
            "conflicting-topic")
    if "facts" in event:
        mail_facts(event["facts"])
    observed = utc.strftime("%Y.%m.%d.%H.%M.%S.") + f"{utc.microsecond // 1000:03d}Z"
    return dict(event, observed=observed)


class TransportAdapter(Protocol):
    """Trusted in-process interface. JSON input cannot select code or activate a live driver.

    send durably hands off exactly one immutable packet. lookup returns None until
    an observation is available, then the intent, packet digest, provider ID, state
    and observed time. A local handoff alone supplies no provider acceptance.
    """

    driver: str
    evidence: str

    def send(self, intent: str, packet: dict) -> None: ...

    def lookup(self, intent: str) -> dict | None: ...


class GroupTransportAdapter(TransportAdapter, Protocol):
    """Trusted host interface for versioned groups.

    Observation binds the base route pin, complete reader set, monotonically
    increasing epoch, observation ID, expiry and evaluated history/dispatch
    capabilities. Include silent readers, integrations and linked accounts.
    Project grant checks the enrolled UUID/root and exact host-bound surface.
    authenticate_group_event must raise on an unverified sender, changed event
    contents or a provider event observed under a different audience epoch.
    check_revocation raises on a revoked route, channel or project/principal.
    send_bound receives the persisted packet and static binding. It rechecks
    the original pin and grant and accepts once under the provider's audience
    fence. A separate roster read and an unconditional send cannot implement it.
    """

    def group_observation(self, route: dict) -> dict | None: ...

    def project_grant(self, route: dict, current: dict) -> str: ...

    def authenticate_group_event(self, route: dict, event: dict) -> None: ...

    def check_revocation(self, project: str, route: dict, principal: str) -> None: ...

    def send_bound(self, intent: str, packet: dict, route: dict, owner: str) -> None: ...
