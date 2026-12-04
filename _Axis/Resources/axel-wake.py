#!/usr/bin/env python3
"""One enrolled Schedule per private host directory. The timer never owns an agent lease."""
import argparse
from contextlib import closing
import hashlib
import hmac
import importlib.util
import inspect
import json
import os
import re
from pathlib import Path
import secrets
import socket
import sqlite3
import stat
import sys
import time

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("axis_wake_routines", Path(__file__).with_name("axel-routines.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
S, C, need = R.S, R.C, R.need
DATABASE = "wake.sqlite3"
MAX_FRAME = 4096
SCHEMA = "axis.axel-wake/v1"
SIGNAL_SCHEMA = "axis.host-wake-signal/v1"
HANDOFF_SCHEMA = "axis.axel-scheduled-handoff/v1"
SUPPORTED_CARRIERS = ("openclaw-timer", "os-timer", "incoming-supervisor", "offline-fixture")
FIXED_ACTIONS = ("evaluate-one-schedule", "evaluate-event-schedule", "notify-retained-job", "handle-private-incoming")
FORBIDDEN_HOST_FIELDS = frozenset({
    "command", "cmd", "shell", "args", "argv", "path", "file", "file_path",
    "role", "agent_role", "prompt", "instructions"
})


def validate_host_signal(signal, *, expected_project=None, expected_generation=None):
    """Validate a typed host-to-project wake signal. Host payloads never pick commands, paths or roles."""
    need(isinstance(signal, dict), "invalid-host-signal")
    need(not (FORBIDDEN_HOST_FIELDS & signal.keys()), "forbidden-host-payload-field")
    S.exact(
        signal,
        {"schema", "carrier", "project", "placement_generation", "delivery_id", "action", "reference", "planned_or_observed"},
        {"schedule", "ticket", "event", "route", "job", "evidence"}
    )
    need(signal["schema"] == SIGNAL_SCHEMA, "unsupported-wake-signal-schema")
    need(signal["carrier"] in SUPPORTED_CARRIERS, "unsupported-wake-carrier")
    need(signal["action"] in FIXED_ACTIONS, "unsupported-wake-action")
    need(isinstance(signal["project"], str) and str(R.uuid.UUID(signal["project"])) == signal["project"],
         "invalid-signal-project")
    gen = signal["placement_generation"]
    need(isinstance(gen, str) and (gen == "initial" or re.fullmatch(r"[0-9a-f]{32}", gen)),
         "invalid-placement-generation")
    need(isinstance(signal["delivery_id"], str)
         and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", signal["delivery_id"]),
         "invalid-delivery-id")
    need(isinstance(signal["reference"], str) and 0 < len(signal["reference"]) <= 256
         and all(ord(c) >= 32 for c in signal["reference"]), "invalid-signal-reference")
    S.instant(signal["planned_or_observed"])
    if expected_project is not None:
        need(signal["project"] == expected_project, "signal-project-mismatch")
    if expected_generation is not None:
        need(gen == expected_generation, "stale-placement-generation")
    return signal


def _fence_row(db):
    exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fence'").fetchone()
    if not exists:
        return None
    return db.execute("SELECT fenced_at, reason, generation, summary FROM fence WHERE id=1").fetchone()


def absolute(path):
    path = Path(path)
    need(path.is_absolute() and path.resolve(strict=True) == path, "canonical-existing-path-required")
    return path


def directory(path):
    path = absolute(path)
    info = path.stat()
    need(hasattr(os, "geteuid"), "private-owner-directory-unavailable")
    for parent in path.parents:
        pi = parent.stat()
        need(pi.st_uid in {0, os.geteuid()} and
             (not pi.st_mode & 0o022 or pi.st_uid == 0 and pi.st_mode & stat.S_ISVTX),
             "untrusted-wake-directory-parent")
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
         and not info.st_mode & 0o077, "private-owner-directory-required")
    return path


def identity(path):
    return [path.stat().st_dev, path.stat().st_ino]


def credential(folder, pin):
    """Only the fixed, private wake credential in the enrolled host directory."""
    fd = os.open(folder / "wake.key", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.geteuid()
             and not info.st_mode & 0o077, "private-wake-key-required")
        key = stream.read(33)
    need(len(key) == 32 and hmac.compare_digest(hashlib.sha256(key).hexdigest(), pin), "wake-credential-changed")
    return key


def connection(folder):
    path = folder / DATABASE
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.geteuid()
         and not info.st_mode & 0o077, "unsafe-enrollment-database")
    return R.open_mailbox(path)


def scope(routines, schedule, folder, home, home_id, revision, mandate):
    root = absolute(routines.core.root)
    home = absolute(home)
    need(not folder.is_relative_to(home) and root.is_relative_to(home), "wake-location-scope")
    parts = root.relative_to(home).parts
    tree = R.sibling("supervision-tree.py")
    need(all(not part.startswith(".") and part not in tree.OPAQUE for part in parts), "wake-child-scope")
    shown = routines.scheduler.show(schedule)
    need(shown["revision"] == revision and shown["definition"]["authority"]["ref"] == mandate,
         "reviewed-revision-and-mandate-required")
    check = R.mailbox_binding(routines, shown)
    need(C.Store(home).project_id() == home_id and (not parts or check["project"] != home_id),
         "wake-home-identity")
    for ancestor in (root, *root.parents):
        need(tree.retirement(ancestor) is None, "retired-project")
        if ancestor == home:
            break
    profile = R.profile_for(shown["definition"])
    return dict(check, home=str(home), home_id=home_id, home_identity=identity(home),
                directory=str(folder), directory_identity=identity(folder),
                authority=shown["definition"]["authority"],
                route=profile["route"], pin=profile["pin"])


def enroll(routines, schedule, folder, home, home_id, revision, mandate, build, key_pin, evidence):
    routines.core.require_placement()
    R.private_reader(routines.core)
    folder = directory(folder)
    record = scope(routines, schedule, folder, home, home_id, revision, mandate)
    need(evidence in {"offline-fixture", "local-host"}, "unknown-wake-evidence")
    R.token(build, R.DIGEST, "wake-build-pin-required")
    R.token(key_pin, R.DIGEST, "wake-credential-pin-required")
    credential(folder, key_pin)
    if evidence == "local-host":
        need(not Path(record["home"]).is_relative_to(folder), "host-state-overlaps-project")
    registration = dict(record, build=build, key_pin=key_pin, evidence=evidence)
    path = folder / DATABASE
    # An existing database cannot be re-enrolled under a changed project or host identity.
    if not os.path.lexists(path):
        try:
            R.bind_mailbox(routines, schedule, path)
        except FileExistsError:
            pass
    with closing(connection(folder)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        R.checked_binding(db, routines, schedule)
        db.execute("CREATE TABLE IF NOT EXISTS enrollment (id INTEGER PRIMARY KEY CHECK(id=1), record TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS calls (ticket TEXT PRIMARY KEY, action TEXT NOT NULL, state TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS observed_mains (ticket TEXT PRIMARY KEY, session TEXT NOT NULL, marker TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS notices (ticket TEXT PRIMARY KEY, job TEXT NOT NULL UNIQUE)")
        db.execute("CREATE TABLE IF NOT EXISTS fence (id INTEGER PRIMARY KEY CHECK(id=1), fenced_at TEXT NOT NULL, reason TEXT NOT NULL, generation TEXT NOT NULL, summary TEXT NOT NULL)")
        need(_fence_row(db) is None, "wake-enrollment-fenced")
        db.execute("INSERT OR IGNORE INTO enrollment VALUES (1,?)", (S.canonical(registration),))
        need(read_registration(db) == registration, "different-wake-enrollment")
    return {"status": "enrolled", "project": record["project"], "revision": revision, "route": record["route"],
            "placement_generation": record["placement_generation"],
            "host_wake": "unobserved", "review_target": S.digest(registration), "evidence": evidence}


def read_registration(db):
    row = db.execute("SELECT record FROM enrollment WHERE id=1").fetchone()
    need(row is not None, "missing-wake-enrollment")
    return json.loads(row[0], object_pairs_hook=C._unique_pairs)


def registered(folder, *, allow_fenced=False):
    with closing(connection(folder)) as db:
        if not allow_fenced:
            need(_fence_row(db) is None, "wake-enrollment-fenced")
        reg = read_registration(db)
    need(str(folder) == reg["directory"] and identity(folder) == reg["directory_identity"], "moved-wake-enrollment")
    return reg


def checked(folder, routines=None):
    reg = registered(folder)
    if routines is None:
        routines = R.Routines(absolute(reg["root"]))
    need(str(routines.core.root) == reg["root"], "wake-project-location")
    R.check_local_placement(routines.core, expected_generation=reg.get("placement_generation", "initial"))
    current = scope(routines, reg["schedule"], folder, reg["home"], reg["home_id"], reg["revision"], reg["authority"]["ref"])
    need(all(reg.get(k) == v for k, v in current.items()), "wake-enrollment-changed")
    return routines, reg


def fence(folder, *, reason="host-move", routines=None):
    """Permanently fence this host wake enrollment so old timers and late callbacks cannot act after a move."""
    folder = directory(folder)
    need(isinstance(reason, str) and 0 < len(reason) <= 128 and all(ord(c) >= 32 for c in reason),
         "invalid-fence-reason")
    with closing(connection(folder)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS fence (id INTEGER PRIMARY KEY CHECK(id=1), fenced_at TEXT NOT NULL, reason TEXT NOT NULL, generation TEXT NOT NULL, summary TEXT NOT NULL)")
        existing = _fence_row(db)
        reg = read_registration(db)
        need(str(folder) == reg["directory"] and identity(folder) == reg["directory_identity"], "moved-wake-enrollment")
        if existing is not None:
            return {"status": "fenced", "already_fenced": True, "project": reg["project"],
                    "schedule": reg["schedule"], "generation": existing[2], "fenced_at": existing[0],
                    "reason": existing[1], "summary": json.loads(existing[3])}
        pending_tickets = [r[0] for r in db.execute("SELECT id FROM requests WHERE handled IS NULL").fetchall()]
        uncertain_calls = [{"ticket": r[0], "action": r[1], "state": "outcome-unknown" if r[2] == "in-progress" else r[2]}
                           for r in db.execute("SELECT ticket, action, state FROM calls WHERE state IN ('in-progress','outcome-unknown')").fetchall()]
        pending_notices = [{"ticket": r[0], "job": r[1]}
                           for r in db.execute("SELECT ticket, job FROM notices").fetchall()]
        summary = {"pending_tickets": pending_tickets, "uncertain_calls": uncertain_calls,
                   "recorded_notices": pending_notices}
        now = routines.core.now() if routines is not None else C.dt.datetime.now(C.dt.timezone.utc)
        fenced_at = S.stamp(now)
        generation = reg.get("placement_generation", "initial")
        db.execute("INSERT INTO fence VALUES (1, ?, ?, ?, ?)",
                   (fenced_at, reason, generation, S.canonical(summary)))
    return {"status": "fenced", "already_fenced": False, "project": reg["project"],
            "schedule": reg["schedule"], "generation": generation, "fenced_at": fenced_at,
            "reason": reason, "summary": summary}


def describe_interface(folder=None, *, routines=None):
    """Describe the supported host wake interface and report current readiness / missing host proof."""
    info = {
        "schema": SIGNAL_SCHEMA,
        "callback_schema": HANDOFF_SCHEMA,
        "protocol": SCHEMA,
        "supported_carriers": list(SUPPORTED_CARRIERS),
        "fixed_actions": list(FIXED_ACTIONS),
        "forbidden_host_fields": sorted(FORBIDDEN_HOST_FIELDS),
        "required_callbacks": {
            "request_normal_entry": "Atomically request normal Axis Main entry only if absent; return bool.",
            "request_existing": "Signal exact live Main matching (session, marker_identity); return bool.",
        },
        "required_live_proof": {
            "file": "wake-review.json",
            "schema": "axis.axel-wake-review/v1",
            "checks": ["normal-entry-if-absent", "same-main-reuse", "no-duplicate-start"],
        },
        "fallback_without_carrier": "checkpoint-only",
    }
    if folder is None:
        info["readiness"] = "checkpoint-only"
        return info
    folder = directory(folder)
    with closing(connection(folder)) as db:
        fenced = _fence_row(db)
        reg = read_registration(db)
    info.update(project=reg["project"], schedule=reg["schedule"], revision=reg["revision"],
                placement_generation=reg.get("placement_generation", "initial"),
                evidence=reg["evidence"], review_target=S.digest(reg))
    if fenced is not None:
        info.update(readiness="fenced", fenced_at=fenced[0], fence_reason=fenced[1])
        return info
    try:
        r_inst, _ = checked(folder, routines)
    except (S.ScheduleError, C.CoordinationError, C._START.Fault, OSError) as exc:
        info.update(readiness="placement-inactive", reason=getattr(exc, "code", type(exc).__name__))
        return info
    if reg["evidence"] == "offline-fixture":
        info.update(readiness="offline-fixture", host_proof="synthetic-offline-fixture")
        return info
    try:
        qualification(folder, reg, r_inst.core.now())
        info.update(readiness="qualified-local-host", host_proof="operator-observed-host")
    except S.ScheduleError as exc:
        info.update(readiness="pending-no-qualified-service", missing_proof=exc.code,
                    fallback="checkpoint-only")
    return info


def qualification(folder, reg, now):
    if reg["evidence"] == "offline-fixture":
        return
    # A service pin supplied during enrollment is separate from the operator's live observations.
    try:
        fd = os.open(folder / "wake-review.json", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.geteuid()
                 and not info.st_mode & 0o077, "private-wake-review-required")
            raw = stream.read(8193)
        need(len(raw) <= 8192, "wake-review-size")
        review = json.loads(raw, object_pairs_hook=C._unique_pairs)
        S.exact(review, {"schema", "binding", "source", "reviewed", "expires", "checks"})
        need(review["schema"] == "axis.axel-wake-review/v1" and review["binding"] == S.digest(reg)
             and review["source"] == "operator-observed-host"
             and C.timestamp(review["reviewed"]) <= now < C.timestamp(review["expires"])
             <= C.timestamp(reg["expires"]), "wake-review-unqualified")
        S.exact(review["checks"], {"normal-entry-if-absent", "same-main-reuse", "no-duplicate-start"})
        for value in review["checks"].values():
            R.token(value, R.DIGEST, "wake-review-evidence")
    except (OSError, ValueError, TypeError, LookupError, C.CoordinationError) as exc:
        raise S.ScheduleError("wake-review-unavailable") from exc


def proof(key, domain, fields):
    encoded = S.canonical([SCHEMA, domain, fields]).encode()
    return hmac.new(key, encoded, hashlib.sha256).hexdigest()


def read_frame(stream):
    raw = stream.readline(MAX_FRAME + 1)
    if not raw:
        raise ConnectionError("wake-peer-closed")
    need(raw.endswith(b"\n") and len(raw) <= MAX_FRAME, "invalid-wake-frame")
    return json.loads(raw, object_pairs_hook=C._unique_pairs)


def write_frame(stream, value):
    raw = (S.canonical(value) + "\n").encode()
    need(len(raw) <= MAX_FRAME, "invalid-wake-frame")
    stream.write(raw)
    stream.flush()


def exchange(folder, request):
    """One local request/response on a fixed, same-owner endpoint."""
    sock = folder / "wake.sock"
    info = sock.lstat()
    need(stat.S_ISSOCK(info.st_mode) and info.st_uid == os.geteuid(), "unsafe-wake-endpoint")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(3.0)
        client.connect(str(sock))
        with client.makefile("rwb") as stream:
            write_frame(stream, request)
            return read_frame(stream)


def eligible_notice(routines, reg, job):
    need(job["project"] == reg["project"] and job["schedule"] == reg["schedule"]
         and job["definition_revision"] == reg["revision"], "notification-outside-enrollment")
    profile = routines.job_profile(job)
    routines.core.validate_authority(job["authority"])
    state = routines.core.project("Jobs", job["id"])
    if state["held"] or state["state"] != "succeeded" or R.is_quiet(profile, routines.core.now()):
        return False
    # Never auto-replay an attempted, uncertain, accepted, delivered, acknowledged or abandoned send.
    return not any(m["data"]["stage"] in {"attempt", "uncertain", "provider-accepted",
                                          "delivered", "acknowledged", "abandoned"}
                   for m in routines.observations(job))


def notice_ticket(reg, job):
    return S.digest(["notify-retained-job", reg["project"], reg["revision"], job["id"], job["occurrence"]["key"]])


def next_notice(routines, reg, folder):
    # Read only Jobs belonging to this enrolled revision. A notification never evaluates the Schedule.
    with closing(connection(folder)) as db, db:
        for job, state in routines.scheduler._jobs(reg["schedule"]):
            if job["definition_revision"] != reg["revision"] or state["state"] != "succeeded":
                continue
            ticket = notice_ticket(reg, job)
            if db.execute("SELECT 1 FROM calls WHERE ticket=?", (ticket,)).fetchone():
                continue
            if eligible_notice(routines, reg, job):
                db.execute("INSERT OR IGNORE INTO notices VALUES (?,?)", (ticket, job["id"]))
                return {"status": "notification-pending", "job": job["id"], "ticket": ticket,
                        "placement_generation": reg.get("placement_generation", "initial"),
                        "unattended": "unverified"}
    return None


def _dispatch_wake(folder, routines, reg, event, transport):
    if "ticket" not in event or event.get("handled") is not None:
        return event
    try:
        qualification(folder, reg, routines.core.now())
    except S.ScheduleError as exc:
        return dict(event, host="pending-no-qualified-service", missing_proof=exc.code,
                    evidence=reg["evidence"])
    try:
        key = credential(folder, reg["key_pin"])
    except (OSError, S.ScheduleError):
        return dict(event, host="pending-wake-credential-unavailable", evidence=reg["evidence"])
    fields = {"binding": S.digest(reg), "ticket": event["ticket"], "nonce": secrets.token_hex(16),
              "placement_generation": reg.get("placement_generation", "initial")}
    request = dict(fields, mac=proof(key, "request", fields))
    try:
        reply = transport(folder, request)
    except (FileNotFoundError, ConnectionRefusedError):
        return dict(event, host="pending-no-service", evidence=reg["evidence"])
    except (TimeoutError, ConnectionError):
        return dict(event, host="outcome-unknown", evidence=reg["evidence"])
    S.exact(reply, {"action", "state", "mac"})
    response = {"action": reply["action"], "state": reply["state"]}
    need(response["action"] in {"normal-main-entry", "reuse-main", "none"} and
         response["state"] in {"request-accepted", "refused", "outcome-unknown", "already-handled"}
         and isinstance(reply["mac"], str)
         and hmac.compare_digest(reply["mac"], proof(key, "reply", [fields, response])), "wake-receipt-binding")
    return dict(event, host=response, evidence=reg["evidence"])


def tick(folder, *, transport=exchange, routines=None, delivery_id=None):
    folder = directory(folder)
    routines, reg = checked(folder, routines)
    need(routines.core.session is None, "timer-has-no-session")
    event = R.timer(routines, reg["schedule"], folder / DATABASE, delivery_id=delivery_id)
    if event["status"] in {"handled", "not-due"}:
        event = next_notice(routines, reg, folder) or event
    return _dispatch_wake(folder, routines, reg, event, transport)


def signal_event(folder, event, *, event_verifier, delivery_id=None, transport=exchange, routines=None):
    """Present one verified typed event signal to an enrolled event-triggered Schedule."""
    folder = directory(folder)
    routines, reg = checked(folder, routines)
    need(routines.core.session is None, "timer-has-no-session")
    need(callable(event_verifier), "event-verifier-unavailable")
    queued = R.timer(routines, reg["schedule"], folder / DATABASE,
                     event=event, event_verifier=event_verifier, delivery_id=delivery_id)
    return _dispatch_wake(folder, routines, reg, queued, transport)


def service_request(folder, request, *, integration_file, evidence, request_normal_entry, request_existing,
                    routines=None):
    """Embedded by an eligible local host. Both callbacks are fixed by reviewed host code.

    request_normal_entry(receipt) must atomically request normal Main entry only if absent.
    request_existing(receipt, session, marker_identity) must address that same running Main.
    Return True for a retained request, False for an observed refusal. Never infer startup.
    """
    folder = directory(folder)
    reg = registered(folder)
    key = credential(folder, reg["key_pin"])
    integration_file = absolute(integration_file)
    info = integration_file.stat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "wake-integration-file")
    if reg["evidence"] == "local-host":
        need(not integration_file.is_relative_to(reg["home"]) and
             all(Path(inspect.getfile(callback)).resolve() == integration_file
                 for callback in (request_normal_entry, request_existing)), "unreviewed-host-callback")
    hasher = hashlib.sha256()
    with integration_file.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            hasher.update(block)
    build = hasher.hexdigest()
    need(build == reg["build"] and evidence == reg["evidence"], "wake-service-qualification")
    need(isinstance(request, dict) and not (FORBIDDEN_HOST_FIELDS & request.keys()), "forbidden-host-payload-field")
    S.exact(request, {"binding", "ticket", "nonce", "mac"}, {"placement_generation"})
    fields = {k: request[k] for k in ("binding", "ticket", "nonce")}
    if "placement_generation" in request:
        fields["placement_generation"] = request["placement_generation"]
    R.token(fields["ticket"], R.DIGEST, "invalid-ticket")
    R.token(fields["nonce"], re.compile(r"[0-9a-f]{32}"), "invalid-wake-nonce")
    need(fields["binding"] == S.digest(reg) and isinstance(request["mac"], str)
         and hmac.compare_digest(request["mac"], proof(key, "request", fields)), "wake-request-authentication")
    expected_gen = reg.get("placement_generation", "initial")
    if "placement_generation" in fields:
        need(fields["placement_generation"] == expected_gen, "stale-placement-generation")
    routines, current = checked(folder, routines)
    need(current == reg and routines.core.session is None, "wake-service-enrollment")
    qualification(folder, reg, routines.core.now())
    ticket = fields["ticket"]
    with closing(connection(folder)) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            need(_fence_row(db) is None, "wake-enrollment-fenced")
            R.checked_binding(db, routines, reg["schedule"])
            row = db.execute("SELECT record,handled FROM requests WHERE id=?", (ticket,)).fetchone()
            notice = db.execute("SELECT job FROM notices WHERE ticket=?", (ticket,)).fetchone()
            need((row is None) != (notice is None), "unknown-or-ambiguous-ticket")
            item = None
            if notice:
                job = routines.core.read("Jobs", notice[0])
                need(notice_ticket(reg, job) == ticket, "notification-ticket-binding")
                handled = not eligible_notice(routines, reg, job)
                operation = "notify-retained-job"
            else:
                item = json.loads(row[0])
                if "placement_generation" in item:
                    need(item["placement_generation"] == expected_gen, "stale-placement-generation")
                need(item["revision"] == reg["revision"] and item["project"] == reg["project"]
                     and item["schedule"] == reg["schedule"]
                     and item["action"] in {"evaluate-one-schedule", "evaluate-event-schedule"}
                     and item["expires"] == reg["expires"] and
                     ticket == S.occurrence_key(reg["project"], reg["schedule"], reg["revision"], item), "ticket-binding")
                handled = row[1] is not None
                if not handled:
                    lineage = routines.core.read("Schedules", reg["schedule"]).get("lineage")
                    existing_job = R._admitted_job_for(routines, reg["schedule"], reg["project"],
                                                       reg["revision"], lineage, item)
                    if existing_job is not None:
                        coalesced = {"status": "coalesced-already-admitted", "ticket": ticket, "job": existing_job["id"]}
                        db.execute("UPDATE requests SET handled=? WHERE id=? AND handled IS NULL",
                                   (S.canonical(coalesced), ticket))
                        handled = True
                if not handled:
                    eligibility = R.timer(routines, reg["schedule"])
                    policies = routines.scheduler.show(reg["schedule"])["definition"]["policies"]
                    age = (routines.core.now() - S.instant(item["planned"])).total_seconds()
                    need(eligibility["status"] == "checkpoint-only" and 0 <= age <= policies["max_age_seconds"]
                         and (policies["missed"] != "skip" or age <= 1), "occurrence-ineligible")
                operation = item["action"]
            prior = db.execute("SELECT action,state FROM calls WHERE ticket=?", (ticket,)).fetchone()
            perform = False
            if handled:
                action, state = "none", "already-handled"
            elif prior:
                action, state = prior
            else:
                observed = current_main(routines)
                action = "reuse-main" if observed else "normal-main-entry"
                # Durable claim before any startup/reuse callback. A crash holds this call for reconciliation.
                state = "in-progress"
                if observed:
                    db.execute("INSERT INTO observed_mains VALUES (?,?,?)", (ticket, observed[0], S.canonical(observed[1])))
                db.execute("INSERT INTO calls VALUES (?,?,?)", (ticket, action, state))
                perform = True
        if perform:
            delivery_id = (item.get("delivery_id") if item else None) or S.digest([fields["binding"], ticket, fields["nonce"]])
            planned_or_observed = (job["occurrence"].get("observed") or job["occurrence"].get("planned")
                                   if notice else item["planned"])
            handoff = {k: reg[k] for k in ("root", "project", "schedule", "revision", "expires")}
            handoff.update(schema=HANDOFF_SCHEMA,
                           carrier="offline-fixture" if reg["evidence"] == "offline-fixture" else "local-host",
                           placement_generation=expected_gen, delivery_id=delivery_id,
                           planned_or_observed=planned_or_observed,
                           ticket=ticket, operation=operation, mailbox=str(folder / DATABASE),
                           evidence=reg["evidence"])
            if notice:
                handoff["job"] = job["id"]
            elif item and "event" in item:
                handoff["event"] = item["event"]
            try:
                checked(folder, routines)
                credential(folder, reg["key_pin"])
                qualification(folder, reg, routines.core.now())
                same_placement = current_main(routines) == observed
            except (S.ScheduleError, C.CoordinationError, C._START.Fault):
                state = "refused"
            except OSError:
                state = "outcome-unknown"
            else:
                state = "refused"
                if same_placement:
                    try:
                        accepted = (request_existing(handoff, observed[0], observed[1]) if observed
                                    else request_normal_entry(handoff))
                    except Exception:
                        # The callback may already have signalled the project.
                        state = "outcome-unknown"
                    else:
                        if accepted is True:
                            state = "request-accepted"
                        elif accepted is not False:
                            state = "outcome-unknown"
            with db:
                db.execute("UPDATE calls SET state=? WHERE ticket=?", (state, ticket))
        elif state == "in-progress":
            # A simultaneous caller can observe the durable claim before its owner commits the receipt.
            # Give a fast callback time to finish. An interrupted or slow one stays uncertain.
            deadline = time.monotonic() + 1.0
            while state == "in-progress" and time.monotonic() < deadline:
                time.sleep(0.025)
                state, = db.execute("SELECT state FROM calls WHERE ticket=?", (ticket,)).fetchone()
            if state == "in-progress":
                state = "outcome-unknown"
    response = {"action": action, "state": state}
    return dict(response, mac=proof(key, "reply", [fields, response]))


def current_main(routines):
    io = routines.core.io
    need(not os.path.lexists(routines.core.root / io.claim_name), "normal-startup-in-progress")
    need(not os.path.lexists(routines.core.root / "_Axis/Flags/merge-pending"), "merge-held")
    need(not os.path.lexists(routines.core.root / "_Axis/Flags/rebase-pending"), "history-cutover-held")
    mains = routines.core.io.foreign_mains()
    need(len(mains) <= 1, "contested-main")
    if mains:
        sid = mains[0]["session"]
        marker = routines.core.path("_Axis/Agents/" + sid + ".md")
        return sid, identity(marker)
    return None


def serve_connection(client, folder, **host):
    """Handle one connection accepted on the supervisor's private wake.sock."""
    client.settimeout(3.0)
    with client.makefile("rwb") as stream:
        response = service_request(folder, read_frame(stream), **host)
        write_frame(stream, response)


def inspect_ticket(folder, ticket):
    folder = directory(folder)
    reg = registered(folder, allow_fenced=True)
    R.token(ticket, R.DIGEST, "invalid-ticket")
    with closing(connection(folder)) as db:
        fenced = _fence_row(db)
        request = db.execute("SELECT record, handled FROM requests WHERE id=?", (ticket,)).fetchone()
        notice = db.execute("SELECT job FROM notices WHERE ticket=?", (ticket,)).fetchone()
        need((request is None) != (notice is None), "unknown-or-ambiguous-ticket")
        call = db.execute("SELECT action,state FROM calls WHERE ticket=?", (ticket,)).fetchone()
        outcome = json.loads(request[1]) if request and request[1] else None
        op = "notify-retained-job" if notice else json.loads(request[0]).get("action", "evaluate-one-schedule")
    return {"ticket": ticket, "project": reg["project"], "schedule": reg["schedule"], "revision": reg["revision"],
            "placement_generation": reg.get("placement_generation", "initial"),
            "fenced": fenced is not None,
            "operation": op, "job": notice[0] if notice else None,
            "host": {"action": call[0], "state": "outcome-unknown" if call[1] == "in-progress" else call[1]} if call else None,
            "main_handling": outcome, "evidence": reg["evidence"]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory")
    sub = p.add_subparsers(dest="action", required=True)
    e = sub.add_parser("enroll")
    for arg in ("home-root", "home-id", "root", "session", "schedule", "revision", "mandate", "build", "key-pin"):
        e.add_argument("--" + arg, required=True)
    e.add_argument("--evidence", choices=("local-host", "offline-fixture"), required=True)
    t = sub.add_parser("tick")
    t.add_argument("--delivery-id")
    sub.add_parser("inspect").add_argument("ticket")
    f = sub.add_parser("fence")
    f.add_argument("--reason", default="host-move")
    sub.add_parser("describe-interface")
    args = p.parse_args(argv)
    try:
        if args.action == "describe-interface":
            result = describe_interface(args.directory)
        else:
            need(args.directory is not None, "wake-directory-required")
            if args.action == "tick":
                result = tick(args.directory, delivery_id=args.delivery_id)
            elif args.action == "inspect":
                result = inspect_ticket(args.directory, args.ticket)
            elif args.action == "fence":
                result = fence(args.directory, reason=args.reason)
            else:
                result = enroll(R.Routines(absolute(args.root), args.session), args.schedule, args.directory,
                                args.home_root, args.home_id, args.revision, args.mandate, args.build, args.key_pin,
                                args.evidence)
        print(S.canonical({"ok": True, "result": result}))
        return 0
    except (OSError, ValueError, RuntimeError, LookupError, TypeError, sqlite3.Error, S.ScheduleError,
            C.CoordinationError, C._START.Fault) as exc:
        print(S.canonical({"ok": False, "error": getattr(exc, "code", type(exc).__name__)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
