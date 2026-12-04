"""Supervised incoming-message wake. A hint carries opaque keys and grants no startup authority."""
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import importlib.util
import inspect
import json
import os
from pathlib import Path
import re
import socket
import stat
import sys

SIGNAL_SCHEMA = "axis.host-wake-signal/v1"
HANDOFF_SCHEMA = "axis.axel-incoming-handoff/v1"
MANDATE_SCHEMAS = {"axis.axel-incoming-wake/v1", "axis.axel-incoming-wake/v2"}
REVIEW_SCHEMA = "axis.axel-incoming-wake-review/v1"
ALLOWED_PURPOSES = {"handle-private-incoming", "evaluate-event-schedule"}
PLACEMENT_ERRORS = frozenset({
    "incoming-wake-fenced", "placement-inactive", "placement-deactivated-fenced",
    "placement-inactive-or-copied", "placement-fenced-for-move", "stale-placement-generation",
})
FALLBACK_ERRORS = frozenset({
    "missing-wake-mandate", "incoming-wake-expired", "incoming-wake-review-unavailable",
    "host-wake-callbacks-unavailable",
})


def _routines_module():
    name = "axis_incoming_wake_routines"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name("axel-routines.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        sys.modules[name] = module
    return sys.modules[name]


def _moment(value):
    if isinstance(value, datetime):
        point = value
    else:
        if not isinstance(value, str) or len(value) > 40:
            raise ValueError("incoming-wake-time")
        if re.fullmatch(r"\d{4}(?:\.\d{2}){5}\.\d{3}Z", value):
            point = datetime.strptime(value, "%Y.%m.%d.%H.%M.%S.%fZ").replace(tzinfo=timezone.utc)
        else:
            point = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if point.utcoffset() is None:
        raise ValueError("incoming-wake-time")
    return point.astimezone(timezone.utc)


def _ensure_tables(db):
    db.execute("""CREATE TABLE IF NOT EXISTS incoming_wakes (
        ticket TEXT PRIMARY KEY, pin TEXT NOT NULL, action TEXT NOT NULL, state TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS incoming_wake_fences (
        route TEXT NOT NULL, pin TEXT NOT NULL, project TEXT NOT NULL,
        generation TEXT NOT NULL, fenced_at TEXT NOT NULL, reason TEXT NOT NULL,
        PRIMARY KEY(route, pin, project))""")
    db.execute("""CREATE TABLE IF NOT EXISTS incoming_cursor_gaps (
        id INTEGER PRIMARY KEY AUTOINCREMENT, route TEXT NOT NULL, pin TEXT NOT NULL,
        project TEXT NOT NULL, generation TEXT NOT NULL, gap_start TEXT NOT NULL,
        gap_end TEXT NOT NULL, reason TEXT NOT NULL, recovery_action TEXT NOT NULL,
        recorded_at TEXT NOT NULL)""")


def is_fenced(router, route, pin, project):
    with router.transaction() as db:
        _ensure_tables(db)
        row = db.execute(
            "SELECT generation, fenced_at, reason FROM incoming_wake_fences WHERE route=? AND pin=? AND project=?",
            (route, pin, project)
        ).fetchone()
        return dict(row) if row is not None else None


def fence_route(host, route, *, reason="host-move", generation=None, now=None):
    """Permanently fence incoming wake on this host route so old supervisors/late callbacks cannot act."""
    if not isinstance(reason, str) or not (0 < len(reason) <= 128) or any(ord(c) < 32 for c in reason):
        raise ValueError("invalid-fence-reason")
    scope = host.ingress_scope(route)
    router = scope.router()
    project = scope.route["project"]
    reg = scope.connector_scope()["projects"][project]
    root = host.root(reg, trial=host.trial_factory is not None)
    R = _routines_module()
    if generation is None:
        store = host.ingress_project(root)
        try:
            generation = R.placement_generation(store)["generation"]
        finally:
            store.io.close()
    ts = _moment(now or datetime.now(timezone.utc))
    fenced_at = ts.strftime("%Y.%m.%d.%H.%M.%S.") + f"{ts.microsecond // 1000:03d}Z"
    with router.transaction() as db:
        _ensure_tables(db)
        db.execute(
            "INSERT OR IGNORE INTO incoming_wake_fences VALUES (?,?,?,?,?,?)",
            (route, scope.pin, project, generation, fenced_at, reason)
        )
        fence = dict(db.execute(
            "SELECT generation, fenced_at, reason FROM incoming_wake_fences WHERE route=? AND pin=? AND project=?",
            (route, scope.pin, project)
        ).fetchone())
        waiting = [r["ticket"] for r in db.execute(
            "SELECT ticket FROM waiting_ingress WHERE route=? AND pin=? AND receipt IS NULL ORDER BY rowid",
            (route, scope.pin)
        ).fetchall()]
        unsettled = [r["ticket"] for r in db.execute(
            "SELECT ticket FROM incoming_signals WHERE route=? AND pin=? AND settled=0 ORDER BY rowid",
            (route, scope.pin)
        ).fetchall()]
    return {"status": "fenced", "route": route, "project": project, "pin": scope.pin,
            "generation": fence["generation"], "fenced_at": fence["fenced_at"], "reason": fence["reason"],
            "waiting_ingress": waiting, "unsettled_signals": unsettled}


def record_cursor_gap(host, route, *, gap_start, gap_end, reason, recovery_action, now=None):
    """Record an uncovered provider watch-cursor interval without logging any message bodies or secrets."""
    start = _moment(gap_start)
    end = _moment(gap_end)
    if end < start:
        raise ValueError("invalid-cursor-gap-interval")
    for field, val in (("reason", reason), ("recovery_action", recovery_action)):
        if not isinstance(val, str) or not (0 < len(val.encode()) <= 256) or any(ord(c) < 32 for c in val):
            raise ValueError("invalid-cursor-gap-" + field)
    scope = host.ingress_scope(route)
    router = scope.router()
    project = scope.route["project"]
    reg = scope.connector_scope()["projects"][project]
    root = host.root(reg, trial=host.trial_factory is not None)
    R = _routines_module()
    store = host.ingress_project(root)
    try:
        generation = R.placement_generation(store)["generation"]
    finally:
        store.io.close()
    ts = _moment(now or datetime.now(timezone.utc))
    recorded_at = ts.strftime("%Y.%m.%d.%H.%M.%S.") + f"{ts.microsecond // 1000:03d}Z"
    start_iso = start.isoformat(timespec="milliseconds").replace("+00:00", "Z")
    end_iso = end.isoformat(timespec="milliseconds").replace("+00:00", "Z")
    with router.transaction() as db:
        _ensure_tables(db)
        cur = db.execute(
            """INSERT INTO incoming_cursor_gaps
               (route, pin, project, generation, gap_start, gap_end, reason, recovery_action, recorded_at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (route, scope.pin, project, generation, start_iso, end_iso, reason, recovery_action, recorded_at)
        )
        gap_id = cur.lastrowid
    return {"id": gap_id, "route": route, "project": project, "pin": scope.pin, "generation": generation,
            "gap_start": start_iso, "gap_end": end_iso, "reason": reason,
            "recovery_action": recovery_action, "recorded_at": recorded_at}


def cursor_gaps(host, route):
    scope = host.ingress_scope(route)
    router = scope.router()
    with router.transaction() as db:
        _ensure_tables(db)
        rows = db.execute(
            """SELECT id, route, pin, project, generation, gap_start, gap_end, reason, recovery_action, recorded_at
               FROM incoming_cursor_gaps WHERE route=? AND pin=? ORDER BY id""",
            (route, scope.pin)
        ).fetchall()
    return [dict(r) for r in rows]


def _check_live_review(host, route, mandate, project, route_pin, now):
    if host.trial_factory is not None:
        return "offline-fixture"
    try:
        path = host.directory / ("incoming-wake-review." + route + ".json")
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as stream:
            info = os.fstat(stream.fileno())
            if not (stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                    and info.st_uid == os.getuid() and not info.st_mode & 0o077):
                raise ValueError("incoming-wake-review-unavailable")
            raw = stream.read(8193)
        if len(raw) > 8192:
            raise ValueError("incoming-wake-review-unavailable")
        review = json.loads(raw.decode("utf-8"))
        if (not isinstance(review, dict)
                or set(review) != {"schema", "project", "route_pin", "adapter_sha256",
                                   "source", "reviewed", "expires", "checks"}
                or review["schema"] != REVIEW_SCHEMA or review["project"] != project
                or review["route_pin"] != route_pin
                or review["adapter_sha256"] != mandate["adapter_sha256"]
                or review["source"] != "operator-observed-host"):
            raise ValueError("incoming-wake-review-unavailable")
        if not (_moment(review["reviewed"]) <= now < _moment(review["expires"]) <= _moment(mandate["expires"])):
            raise ValueError("incoming-wake-review-unavailable")
        checks = review["checks"]
        if (not isinstance(checks, dict)
                or set(checks) != {"normal-entry-if-absent", "same-main-reuse", "no-duplicate-start"}
                or not all(isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v) for v in checks.values())):
            raise ValueError("incoming-wake-review-unavailable")
        return "local-host"
    except (OSError, ValueError, TypeError, KeyError):
        raise ValueError("incoming-wake-review-unavailable") from None


def hint(directory, route, ticket):
    """Best-effort private notification. A dropped datagram leaves the ingress in the host ledger."""
    path = directory / "incoming.sock"
    try:
        info = path.lstat()
        if not (stat.S_ISSOCK(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077):
            return "unavailable"
        with closing(socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)) as channel:
            channel.setblocking(False)
            channel.sendto(json.dumps({"route": route, "ticket": ticket}).encode(), str(path))
        return "signaled"
    except (OSError, AttributeError):
        return "unavailable"


def adapter_digest(path, callbacks):
    if not all(inspect.isfunction(fn) and Path(inspect.getfile(fn)).resolve() == path for fn in callbacks):
        raise ValueError("incoming-host-unreviewed")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("incoming-host-unreviewed")
        value = hashlib.sha256()
        for block in iter(lambda: stream.read(65536), b""):
            value.update(block)
        return value.hexdigest()


def request(host, route, ticket, *, request_normal_entry, request_existing, expected_generation=None, now=None):
    """Called by a fixed supervisor after a hint or catch-up. Callbacks implement atomic startup or exact-session reuse."""
    scope = host.ingress_scope(route)
    router = scope.router()
    if not isinstance(ticket, str) or not re.fullmatch("[a-f0-9]{64}", ticket):
        raise ValueError("invalid-ingress-ticket")
    with router.transaction() as db:
        _ensure_tables(db)
        row = db.execute("""SELECT inbound.decision, inbound.receipt FROM inbound JOIN incoming_signals
            ON incoming_signals.ticket=inbound.event_key AND incoming_signals.pin=inbound.pin
            WHERE incoming_signals.ticket=? AND incoming_signals.route=? AND incoming_signals.pin=?""",
            (ticket, route, scope.pin)).fetchone()
    if row is None:
        raise ValueError("unknown-ingress-ticket")
    decision = json.loads(row["decision"])
    project = decision["project"]
    if is_fenced(router, route, scope.pin, project) is not None:
        raise ValueError("incoming-wake-fenced")
    registration = scope.connector_scope()["projects"][project]
    root = host.root(registration, trial=host.trial_factory is not None)
    callback_file = host.directory / "incoming-host.py"
    R = _routines_module()
    state_box = {"evidence": "offline-fixture" if host.trial_factory is not None else "local-host",
                 "generation": None, "purpose": "handle-private-incoming", "schedule": None}

    def validate():
        scope.allow(project, "wake")
        scope.connector_scope()
        if is_fenced(router, route, scope.pin, project) is not None:
            raise ValueError("incoming-wake-fenced")
        try:
            mandate = host.incoming_wake_mandate(route)
        except FileNotFoundError:
            raise FileNotFoundError("missing-wake-mandate") from None
        v1_keys = {"schema", "project", "route_pin", "purpose", "issued", "expires",
                   "max_age_seconds", "adapter_sha256", "authority_ref", "authority_sha256"}
        v2_optional = {"placement_generation", "schedule", "audience_class", "carrier"}
        if not isinstance(mandate, dict) or mandate.get("schema") not in MANDATE_SCHEMAS:
            raise ValueError("incoming-wake-mandate")
        allowed_keys = v1_keys if mandate["schema"] == "axis.axel-incoming-wake/v1" else v1_keys | v2_optional
        if not (v1_keys <= mandate.keys() <= allowed_keys):
            raise ValueError("incoming-wake-mandate")
        if (mandate["project"] != project or mandate["route_pin"] != scope.pin
                or mandate["purpose"] not in ALLOWED_PURPOSES
                or type(mandate["max_age_seconds"]) is not int or not mandate["max_age_seconds"] > 0
                or not isinstance(mandate["authority_ref"], str)
                or not re.fullmatch(r"_Axis/Logs/\d{4}(?:\.\d{2}){5}\.\d{3}Z\.md", mandate["authority_ref"])):
            raise ValueError("incoming-wake-mandate")
        if mandate["purpose"] == "evaluate-event-schedule":
            sched = mandate.get("schedule")
            if not isinstance(sched, str) or not re.fullmatch(r"\d{4}(?:\.\d{2}){5}\.\d{3}Z", sched):
                raise ValueError("incoming-wake-mandate")
        if "audience_class" in mandate and mandate["audience_class"] not in {"private", "owner-only-group"}:
            raise ValueError("incoming-wake-mandate")
        current_now = _moment(now) if now is not None else datetime.now(timezone.utc)
        observed = _moment(decision["observed"])
        if not (_moment(mandate["issued"]) <= observed <= current_now < _moment(mandate["expires"])
                and (current_now - observed).total_seconds() <= mandate["max_age_seconds"]):
            raise ValueError("incoming-wake-expired")
        evidence = _check_live_review(host, route, mandate, project, scope.pin, current_now)
        if adapter_digest(callback_file, (request_normal_entry, request_existing)) != mandate["adapter_sha256"]:
            raise ValueError("incoming-host-unreviewed")
        if scope.connector_scope()["projects"].get(project) != registration:
            raise ValueError("incoming-project-changed")
        store = host.ingress_project(root)
        try:
            if store.project_id() != project:
                raise ValueError("incoming-project-changed")
            pinned_gen = expected_generation or mandate.get("placement_generation")
            try:
                placement = R.check_local_placement(store, expected_generation=pinned_gen)
            except R.S.ScheduleError as exc:
                raise ValueError(exc.code) from exc
            if mandate.get("placement_generation") and expected_generation and mandate["placement_generation"] != expected_generation:
                raise ValueError("stale-placement-generation")
            state_box["evidence"] = evidence
            state_box["generation"] = placement["generation"]
            state_box["purpose"] = mandate["purpose"]
            state_box["legacy"] = mandate["schema"] == "axis.axel-incoming-wake/v1"
            state_box["schedule"] = mandate.get("schedule")
            store.io.merge_access()
            if os.path.lexists(root / "_Axis/Flags/merge-pending"):
                raise ValueError("merge-held")
            if os.path.lexists(root / "_Axis/Flags/rebase-pending"):
                raise ValueError("history-cutover-held")
            allowed = host.ingress_surface(root, registration["surface"])
            if not allowed or allowed[0]["name"] not in ("Assistant", "Axel") or allowed[0]["serves"] != "User" or allowed[1] is not None:
                raise ValueError("private-surface-required")
            if os.path.lexists(root / "_Axis/Agents" / (registration["axel"] + ".kill")):
                raise ValueError("registered-session-revoked")
            if row["receipt"] and not store.path("_Axis/Submissions/" + row["receipt"], missing=True).exists():
                return "handled"
            authority = store.io.read(mandate["authority_ref"])
            if hashlib.sha256(authority.encode()).hexdigest() != mandate["authority_sha256"]:
                raise ValueError("incoming-wake-authority")
            if os.path.lexists(root / store.io.claim_name):
                raise ValueError("normal-startup-in-progress")
            mains = store.io.foreign_mains()
            if len(mains) > 1 or (mains and mains[0]["session"] != registration["main"]):
                raise ValueError("contested-or-unregistered-main")
            if mains:
                marker = store.path("_Axis/Agents/" + registration["main"] + ".md").stat()
                return (registration["main"], marker.st_dev, marker.st_ino)
            if os.path.lexists(root / "_Axis/Agents" / (registration["main"] + ".kill")):
                raise ValueError("registered-session-revoked")
            return None
        finally:
            store.io.close()

    current = validate()
    delivery_id = hashlib.sha256(
        json.dumps([route, scope.pin, ticket, state_box["generation"]], separators=(",", ":")).encode()
    ).hexdigest()
    def receipt(action, state):
        value = {"action": action, "state": state}
        if not state_box["legacy"]:
            value.update(placement_generation=state_box["generation"], evidence=state_box["evidence"],
                         delivery_id=delivery_id)
        return value

    if current == "handled":
        with router.transaction() as db:
            db.execute("UPDATE incoming_signals SET settled=1 WHERE ticket=? AND pin=?", (ticket, scope.pin))
        return receipt("none", "already-handled")
    action = "reuse-main" if current else "normal-main-entry"
    handoff = {"schema": HANDOFF_SCHEMA,
               "carrier": "offline-fixture" if host.trial_factory is not None else "incoming-supervisor",
               "route": route, "ticket": ticket, "project": project, "root": str(root),
               "operation": state_box["purpose"], "placement_generation": state_box["generation"],
               "delivery_id": delivery_id, "observed_at": decision["observed"], "evidence": state_box["evidence"]}
    if state_box["legacy"]:
        handoff = {key: handoff[key] for key in ("route", "ticket", "project", "root", "operation")}
    if state_box["schedule"] is not None:
        handoff["schedule"] = state_box["schedule"]
    with router.transaction() as db:
        _ensure_tables(db)
        old = db.execute("SELECT pin, action, state FROM incoming_wakes WHERE ticket=?", (ticket,)).fetchone()
        if old:
            if old["pin"] != scope.pin:
                raise ValueError("incoming-wake-route-changed")
            state = old["state"] if old["state"] != "claimed" else "outcome-unknown"
            return receipt(old["action"], state)
        db.execute("INSERT INTO incoming_wakes VALUES (?,?,?,?)", (ticket, scope.pin, action, "claimed"))
        db.execute("UPDATE incoming_signals SET settled=1 WHERE ticket=? AND pin=?", (ticket, scope.pin))
    try:
        if validate() != current:
            raise ValueError("incoming-main-changed")
        accepted = request_existing(handoff, current[0], list(current[1:])) if current else request_normal_entry(handoff)
        state = "host-accepted" if accepted is True else "refused" if accepted is False else "outcome-unknown"
    except Exception:
        state = "outcome-unknown"
    with router.transaction() as db:
        db.execute("UPDATE incoming_wakes SET state=? WHERE ticket=? AND pin=?", (state, ticket, scope.pin))
    return receipt(action, state)


def dispatch(host, route, ticket, *, request_normal_entry=None, request_existing=None,
             expected_generation=None, now=None):
    """Wake supervisor with explicit closed-project fallback and stale-placement rejection.

    Never discards pending waiting_ingress or incoming_signals when falling back to checkpoint-only.
    """
    evidence = "offline-fixture" if host.trial_factory is not None else "local-host"
    if request_normal_entry is None or request_existing is None:
        scope = host.ingress_scope(route)
        router = scope.router()
        with router.transaction() as db:
            _ensure_tables(db)
            row = db.execute(
                """SELECT inbound.decision FROM inbound JOIN incoming_signals
                   ON incoming_signals.ticket=inbound.event_key AND incoming_signals.pin=inbound.pin
                   WHERE incoming_signals.ticket=? AND incoming_signals.route=? AND incoming_signals.pin=?""",
                (ticket, route, scope.pin)
            ).fetchone()
        if row is None:
            raise ValueError("unknown-ingress-ticket")
        project = json.loads(row["decision"])["project"]
        if is_fenced(router, route, scope.pin, project) is not None:
            return {"action": "none", "state": "rejected-stale-placement", "reason": "incoming-wake-fenced",
                    "ticket": ticket, "evidence": evidence}
        reg = scope.connector_scope()["projects"][project]
        root = host.root(reg, trial=host.trial_factory is not None)
        R = _routines_module()
        store = host.ingress_project(root)
        try:
            R.check_local_placement(store, expected_generation=expected_generation)
        except R.S.ScheduleError as exc:
            return {"action": "none", "state": "rejected-stale-placement", "reason": exc.code,
                    "ticket": ticket, "evidence": evidence}
        finally:
            store.io.close()
        return {"action": "none", "state": "checkpoint-only", "reason": "host-wake-callbacks-unavailable",
                "ticket": ticket, "fallback": "waiting-for-checkpoint", "evidence": evidence}
    try:
        return request(host, route, ticket, request_normal_entry=request_normal_entry,
                       request_existing=request_existing, expected_generation=expected_generation, now=now)
    except (ValueError, FileNotFoundError) as exc:
        code = str(exc)
        if code in PLACEMENT_ERRORS:
            return {"action": "none", "state": "rejected-stale-placement", "reason": code,
                    "ticket": ticket, "evidence": evidence}
        if code in FALLBACK_ERRORS:
            return {"action": "none", "state": "checkpoint-only", "reason": code,
                    "ticket": ticket, "fallback": "waiting-for-checkpoint", "evidence": evidence}
        raise


def admit_event_schedule(routines, schedule, *, ticket, decision, route, pin,
                         expected_generation=None, worker=None, projects=None):
    """Tie a verified incoming message event into an event-triggered project Schedule with full dedup."""
    R = _routines_module()
    if not isinstance(ticket, str) or not re.fullmatch(r"[0-9a-f]{64}", ticket):
        raise ValueError("invalid-ingress-ticket")
    if not isinstance(decision, dict) or decision.get("event_key") != ticket:
        raise ValueError("incoming-event-mismatch")
    if decision.get("project") != routines.core.project_id():
        raise ValueError("incoming-project-changed")
    if not isinstance(route, str) or not R.ALIAS.fullmatch(route):
        raise ValueError("invalid-private-route")
    if not isinstance(pin, str) or not R.DIGEST.fullmatch(pin):
        raise ValueError("missing-private-route-pin")
    observed_iso = R.S.iso(R.S.instant(decision["observed"]))
    verified = {"source": "axel-ingress:" + route, "name": "incoming-message", "id": ticket, "at": observed_iso}

    def verifier(ev, trigger):
        if ev != verified or trigger.get("source") != verified["source"] or trigger.get("name") != verified["name"]:
            raise R.S.ScheduleError("event-rule-mismatch")
        return dict(verified)

    return routines.checkpoint(schedule, worker=worker, projects=projects, event=verified,
                               event_verifier=verifier, expected_generation=expected_generation)


def describe_interface(host=None, route=None):
    """Describe the incoming-message wake interface, fallback behavior and current route readiness."""
    info = {
        "schema": SIGNAL_SCHEMA,
        "callback_schema": HANDOFF_SCHEMA,
        "mandate_schemas": sorted(MANDATE_SCHEMAS),
        "review_schema": REVIEW_SCHEMA,
        "allowed_purposes": sorted(ALLOWED_PURPOSES),
        "fallback_without_mandate_or_carrier": "checkpoint-only",
        "required_callbacks": {
            "request_normal_entry": "Atomically request normal Axis Main entry only if absent; return bool.",
            "request_existing": "Signal exact registered Main matching (session, marker_identity); return bool.",
        },
        "required_live_proof": {
            "file": "incoming-wake-review.<route>.json",
            "schema": REVIEW_SCHEMA,
            "checks": ["normal-entry-if-absent", "same-main-reuse", "no-duplicate-start"],
        },
    }
    if host is None or route is None:
        info["readiness"] = "checkpoint-only"
        return info
    scope = host.ingress_scope(route)
    project = scope.route["project"]
    evidence = "offline-fixture" if host.trial_factory is not None else "local-host"
    info.update(route=route, project=project, pin=scope.pin, evidence=evidence)
    fenced = is_fenced(scope.router(), route, scope.pin, project)
    if fenced is not None:
        info.update(readiness="fenced", fenced_at=fenced["fenced_at"], fence_reason=fenced["reason"],
                    placement_generation=fenced["generation"])
        return info
    try:
        mandate = host.incoming_wake_mandate(route)
    except FileNotFoundError:
        info.update(readiness="checkpoint-only", reason="missing-wake-mandate")
        return info
    now = datetime.now(timezone.utc)
    if host.trial_factory is not None:
        info.update(readiness="offline-fixture", host_proof="synthetic-offline-fixture",
                    purpose=mandate.get("purpose"))
        return info
    try:
        _check_live_review(host, route, mandate, project, scope.pin, now)
        info.update(readiness="qualified-local-host", host_proof="operator-observed-host",
                    purpose=mandate.get("purpose"))
    except ValueError as exc:
        info.update(readiness="pending-no-qualified-service", missing_proof=str(exc), fallback="checkpoint-only")
    return info
