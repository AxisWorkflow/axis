#!/usr/bin/env python3
"""Axel's file-based owner routines. The timer only requests one Schedule evaluation.

Run from an installed resource directory. All code dependencies are named siblings.
The private, host-local mailbox is optional. No process, service or account is started here.
"""
import argparse
import datetime as dt
from contextlib import closing
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import stat
import sys
import uuid

sys.dont_write_bytecode = True


def sibling(filename):
    path = Path(__file__).with_name(filename)
    name = "axis_routines_" + path.stem.replace("-", "_")
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        sys.modules[name] = module
    return sys.modules[name]


S = sibling("scheduling.py")
C = S.load_core()
STATUS = sibling("status.py")
need = S.need
SCHEMA = "axis.axel-routine/v1"
ATTEMPT = "axel-report"
WORKFLOW = "_Axis/Resources/axel-routines.md"
VALIDATOR = "Verify the scoped retained report, occurrence, private destination and dispatched byte digest."
ALIAS = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
DIGEST = re.compile(r"[0-9a-f]{64}")
HHMM = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")


def token(value, pattern, code):
    need(isinstance(value, str) and pattern.fullmatch(value), code)
    return value


def check_profile(profile):
    S.exact(profile, {"schema", "name", "content", "timezone", "route", "pin", "quiet", "projects", "wake"},
            {"audience", "audience_version"})
    need(profile["schema"] == SCHEMA, "not-an-axel-routine")
    C.workspace_token(profile["name"])
    token(profile["route"], ALIAS, "invalid-private-route")
    token(profile["pin"], DIGEST, "missing-private-route-pin")
    S.zone(profile["timezone"])
    need(profile["wake"] in {"checkpoint-only", "request-main"}, "invalid-wake-policy")
    audience = profile.get("audience", "private")
    need(audience in {"private", "owner-only-group"}, "unsupported-routine-audience")
    if audience == "owner-only-group":
        need("audience_version" in profile, "audience-version-required")
    if "audience_version" in profile:
        ver = profile["audience_version"]
        need(isinstance(ver, str) and 0 < len(ver) <= 128 and ver == ver.strip()
             and all(ord(c) >= 32 for c in ver) and "*" not in ver, "invalid-audience-version")
    views = profile["content"]
    need(isinstance(views, list) and 0 < len(views) <= 4 and all(
        v in ("brief", "needs", "reminders", "portfolio") for v in views
    ) and len(set(views)) == len(views), "invalid-content")
    quiet = profile["quiet"]
    if quiet is not None:
        S.exact(quiet, {"start", "end"})
        for t in quiet.values():
            token(t, HHMM, "invalid-quiet-time")
        need(quiet["start"] != quiet["end"], "empty-quiet-window")
    projects = profile["projects"]
    need(isinstance(projects, list) and len(projects) <= 32 and
         all(isinstance(p, str) and str(uuid.UUID(p)) == p for p in projects)
         and len(set(projects)) == len(projects), "invalid-project-list")
    need(bool(projects) == ("portfolio" in views), "portfolio-projects-required")
    return profile


def schedule_definition(recipe, project, router=None):
    S.exact(recipe, {"name", "subject", "trigger", "timezone", "authority", "content", "route"},
            {"quiet", "projects", "policies", "pin", "wake", "audience", "audience_version"})
    trigger = S.validate_trigger(recipe["trigger"])
    need(trigger["type"] in {"calendar", "once", "interval", "event"}, "unsupported-routine-trigger")
    need(trigger.get("timezone", recipe["timezone"]) == recipe["timezone"], "routine-timezone-mismatch")
    S.exact(recipe["authority"], {"ref", "expires"}, {"digest"})
    audience = recipe.get("audience", "private")
    pin = recipe.get("pin")
    if router is not None:
        qualified = router.route_pin(project, recipe["route"], audience=audience)
        need(pin is None or pin == qualified, "private-route-changed")
        pin = qualified
        if "audience_version" in recipe:
            checker = getattr(router, "route_audience_version", None)
            need(callable(checker), "audience-version-verification-unavailable")
            need(checker(project, recipe["route"]) == recipe["audience_version"], "audience-version-changed")
    raw_profile = {"schema": SCHEMA, "name": recipe["name"], "content": recipe["content"],
                   "timezone": recipe["timezone"], "quiet": recipe.get("quiet"),
                   "projects": recipe.get("projects", []), "route": recipe["route"], "pin": pin,
                   "wake": recipe.get("wake", "checkpoint-only")}
    if "audience" in recipe:
        raw_profile["audience"] = recipe["audience"]
    if "audience_version" in recipe:
        raw_profile["audience_version"] = recipe["audience_version"]
    profile = check_profile(raw_profile)
    return {"subject": recipe["subject"], "target": {"kind": "workflow", "ref": WORKFLOW},
            "description": S.canonical(profile), "trigger": trigger, "action": {"operation": "prepare"},
            "authority": recipe["authority"], "scope": ["Axel-Routines/" + profile["name"]],
            "validator": VALIDATOR, "policies": recipe.get("policies", {}),
            "limits": {"concurrency": 1, "launches": 2, "rounds": 1, "reserve_launches": 1}}


def profile_for(definition):
    need(definition.get("validator") == VALIDATOR and definition.get("action") == {"operation": "prepare"},
         "not-an-axel-routine")
    profile = check_profile(json.loads(definition["description"], object_pairs_hook=C._unique_pairs))
    need(definition["target"] == {"kind": "workflow", "ref": WORKFLOW} and
         definition["scope"] == ["Axel-Routines/" + profile["name"]] and
         definition["trigger"]["type"] in {"calendar", "once", "interval", "event"} and
         definition["trigger"].get("timezone", profile["timezone"]) == profile["timezone"], "routine-scope")
    return profile


def placement_generation(core):
    """Read portable host-move placement generation state from accepted Main control Messages."""
    records = []
    for msg in core.records("Messages"):
        data = msg.get("data", {})
        if (msg.get("kind") == "control" and msg["issuer"]["role"] == "main"
                and data.get("type") in {"axel-placement-generation", "axel-placement-fence"}):
            C.validate_acceptance(msg)
            records.append(msg)
    if not records:
        return {"generation": "initial", "status": "initial", "record": None, "cutoff": None, "predecessor": None}
    latest = max(records, key=lambda m: m["id"])
    data = latest["data"]
    gen = data.get("generation")
    need(isinstance(gen, str) and (gen == "initial" or re.fullmatch(r"[0-9a-f]{32}", gen)), "corrupt-placement-generation")
    status = "fenced" if data["type"] == "axel-placement-fence" else "active"
    return {"generation": gen, "status": status, "record": latest["id"], "cutoff": data.get("cutoff"),
            "predecessor": data.get("predecessor"), "reason": data.get("reason")}


def check_local_placement(core, *, expected_generation=None):
    """Fail closed if this directory is an unactivated copy, deactivated/fenced for move, or stale generation.

    Safe to call from a read-only timer (session=None) as well as a live Main.
    """
    try:
        value = core._read_placement()
    except (C.CoordinationError, C._START.Fault, OSError) as exc:
        code = getattr(exc, "code", type(exc).__name__)
        if code == "placement-replaced":
            raise S.ScheduleError("placement-inactive-or-copied", code) from exc
        raise S.ScheduleError("placement-inactive", code) from exc
    need(value["schema"] == "axis.coordination-placement/v2", "coordination-protocol-upgrade-required")
    need(value["active"] is True, "placement-deactivated-fenced")
    need(value["project"] == core.project_id() and value["root"] == str(core.root)
         and value["physical"] == core._physical_placement()
         and value["host_hint"] == core._host_hint(), "placement-inactive-or-copied")
    gen = placement_generation(core)
    need(gen["status"] != "fenced", "placement-fenced-for-move")
    if expected_generation is not None:
        need(gen["generation"] == expected_generation, "stale-placement-generation")
    return {"placement": value, "generation": gen["generation"], "status": gen["status"]}


def is_quiet(profile, now):
    quiet = profile["quiet"]
    if not quiet:
        return False
    local = now.astimezone(S.zone(profile["timezone"])).strftime("%H:%M")
    start, end = quiet["start"], quiet["end"]
    return start <= local < end if start < end else local >= start or local < end


def private_reader(core):
    core.guard()
    role = STATUS.session_role(core.root, core.session)
    need(role in STATUS.GIVES_BRIEF, "private-project-session-required")
    if role == "Auxiliary":
        need(not os.environ.get("AXIS_SURFACE", "").strip(), "private-project-session-required")
    else:
        try:
            sibling("axel-threads.py").private_reader(core)
        except ValueError:
            raise S.ScheduleError("private-project-session-required") from None
    return role


def check_status_sources(core, *, tasks=False, logs=False):
    """Constrain status.py's legacy text readers to ordinary local project records."""
    project_files = sibling("supervision-tree.py").BRIEFS if tasks else ()
    for project_file in project_files:
        directory = str(Path(project_file).parent)
        if os.path.lexists(core.root / directory):
            core.path(directory, kind="directory")
            relative = directory + "/TASKS.md"
            if os.path.lexists(core.root / relative):
                core.path(relative)
    folders = ["_Axis/Followups", "_Axis/Reminders", "_Memos"]
    if logs:
        folders.append("_Axis/Logs")
    for directory in folders:
        folder = core.root / directory
        if folder.is_symlink() or not folder.exists():
            continue  # The status reader reports an unsafe folder without opening its records.
        core.path(directory, kind="directory")
        pattern = STATUS.MEMO_NAME if directory == "_Memos" else STATUS.ID_FILE
        for path in folder.iterdir():
            if pattern.match(path.name) and not path.is_symlink():
                core.path(directory + "/" + path.name)


def local_view(core, view, now, timezone):
    role = private_reader(core)
    check_status_sources(core, tasks=view == "brief", logs=view == "brief")
    tz = S.zone(timezone)
    if view == "brief":
        data = STATUS.brief_data(core.root, now, tz, False, [])
        return STATUS.render_brief(data, now, tz, "chat")
    problems = []
    items, upcoming, today = STATUS.needs_items(core.root, now, tz, False, problems)
    if view == "needs":
        lines = []
        if role == "Auxiliary":
            return STATUS.render_needs(items, problems, now, tz, today, "chat")
        try:
            entry = sibling("axel-threads.py").inspect(core, offset=0, limit=100)
            lines.extend(thread_lines(entry, only_owner=True))
        except (OSError, ImportError) as error:
            lines.append(f"Thread records unavailable ({type(error).__name__}).")
        if items or not lines:
            lines.insert(0, STATUS.render_needs(items, problems, now, tz, today, "chat"))
        elif problems:
            lines.append("Coverage incomplete. " + ", ".join(problems))
        return "\n".join(lines)
    need(view == "reminders", "unsupported-view")
    reminders = [x.get("reminder") if x["kind"] == "followup" else x for x in items]
    reminders = [x for x in reminders if x and x["kind"] == "reminder"] + upcoming
    lines = [f"{x['at'].astimezone(tz):%Y-%m-%d %H:%M %Z}  {x['subject']} ({x['path']})" for x in reminders[:20]]
    if len(reminders) > len(lines):
        lines.append(f"{len(reminders) - len(lines)} more reminders.")
    if not lines:
        lines.append("No due or upcoming reminders found in the checked records.")
    if problems:
        lines.append("Coverage incomplete. " + ", ".join(problems))
    return "\n".join(lines)


def cited_claim(claim):
    return STATUS.plain(claim["body"], 200) + " (" + claim["source"] + ")"


def thread_lines(entry, only_owner=False):
    lines = []
    for row in entry["rows"]:
        if only_owner and row["next_actor"] not in {"owner", "owner clarification"}:
            continue
        lines.append(f"{row['subject']} — {row['state']} (observed {row['last_observed']}, branch {row['branch']}).")
        for question in row.get("unanswered", [])[:3]:
            lines.append("  Question: " + cited_claim(question))
        if not only_owner:
            if row["next_actor"]:
                lines.append("  Next actor: " + row["next_actor"])
            claim = row.get("last_confirmed_result") or row.get("last_result")
            if claim:
                label = "Validated result" if row.get("last_confirmed_result") else "Reported result"
                lines.append("  " + label + ": " + cited_claim(claim))
            if row.get("notification"):
                lines.append("  Owner notification: " + row["notification"]["state"])
    if entry["coverage"] != "complete":
        lines.append("Thread coverage: " + entry["coverage"] + ".")
    if entry["total"] is not None and entry["total"] > len(entry["rows"]):
        lines.append(f"{entry['total'] - len(entry['rows'])} additional branches outside this view.")
    return lines


def portfolio_view(reader, projects, bindings, now, timezone):
    module = sibling("axel-threads.py")
    module.private_reader(reader)
    lines = []
    tz = S.zone(timezone)
    for project in projects:
        root = bindings.get(project)
        if root is None:
            lines.append(project + " — unavailable, no authorized local binding.")
            continue
        try:
            entry = module.portfolio([root], offset=0, limit=10, reader=reader)["projects"][0]
            need(entry.get("project") == project and entry["coverage"] in {"complete", "partial"},
                 "portfolio-project-unavailable")
            target = module.portfolio_scope(reader, root)
            other = C.Store(target)
            need(other.project_id() == project, "portfolio-project-mismatch")
            lines.append(f"{project} — {entry['coverage']} thread history, observed {entry['observed_at']}.")
            check_status_sources(other, tasks=True)
            issues = []
            items, _, _ = STATUS.needs_items(other.root, now, tz, False, issues)
            for item in items[:10]:
                lines.append(f"  Needs you: {item['subject']} ({item['path']}).")
            if len(items) > 10:
                lines.append(f"  {len(items) - 10} additional items need you.")
            tasks = [t for t in STATUS.task_rows(other.root, issues) if t["status"] in {"Active", "Blocked"}]
            for task in tasks[:5]:
                lines.append(f"  {task['status']} commitment: {task['name']} ({STATUS.project_name(other.root, 'TASKS.md')}).")
            if len(tasks) > 5:
                lines.append(f"  {len(tasks) - 5} additional active or blocked commitments.")
            lines.extend(thread_lines(entry))
            if not (items or tasks or entry["rows"]):
                lines.append("  No decisions, commitments or branches found in the checked records.")
            if issues:
                lines.append("  Coverage incomplete. " + ", ".join(issues))
        except (OSError, ValueError, KeyError, IndexError, S.ScheduleError, C.CoordinationError, C._START.Fault) as error:
            lines.append(f"{project} — unavailable ({getattr(error, 'code', type(error).__name__)}).")
    return "\n".join(lines)


def compose(core, profile, bindings):
    now = core.now()
    parts = []
    for view in profile["content"]:
        body = (portfolio_view(core, profile["projects"], bindings, now, profile["timezone"]) if view == "portfolio"
                else local_view(core, view, now, profile["timezone"]))
        parts.append(body)
    words = "\n\n".join(parts)
    # Keep the visible body in the existing bounded Message transport. Make omissions explicit.
    if len(words.encode()) > 12000:
        words = words.encode()[:11900].decode("utf-8", "ignore") + "\n[Additional records omitted from this brief.]"
    return S.stamp(now), words


class PinnedScheduler(S.Scheduler):
    """Check the intended revision again inside Scheduler.due's admission lock."""

    def __init__(self, core, revision, *, event_verifier=None):
        super().__init__(core=core, event_verifier=event_verifier)
        self.revision = revision

    def _record(self, schedule_id):
        record = super()._record(schedule_id)
        need(record["revision"] == self.revision, "routine-revision-changed")
        profile_for(record["definition"])
        return record


class Routines:
    def __init__(self, root, session=None, *, clock=None):
        self.core = C.Store(root, session, clock=clock)
        self.scheduler = S.Scheduler(core=self.core)

    def setup(self, recipe, *, preview=False, router=None):
        self.core.require_main()
        definition = schedule_definition(recipe, self.core.project_id(), router)
        result = (self.scheduler.preview if preview else self.scheduler.create)(definition)
        return dict(result, profile=profile_for(definition), unattended="checkpoint-only")

    def checkpoint(self, schedule, *, worker=None, projects=None, revision=None, event=None,
                   event_verifier=None, expected_generation=None):
        """Only the calling Main evaluates. Revisit unfinished admissions even after the due cursor moved."""
        self.core.require_placement()
        check_local_placement(self.core, expected_generation=expected_generation)
        private_reader(self.core)
        shown = self.scheduler.show(schedule)
        profile_for(shown["definition"])
        due = PinnedScheduler(self.core, revision or shown["revision"],
                              event_verifier=event_verifier).due(schedule, event=event)
        result = {"evaluation": due, "main_session": self.core.session, "jobs": [], "pending_notifications": []}
        if due["status"] != "evaluated":
            return result
        for job, state in self.scheduler._jobs(schedule):
            if revision and job["definition_revision"] != revision:
                continue
            if state["state"] == "succeeded":
                notice = self.inspect(job["id"])
                if notice["delivery"] not in {"delivered", "acknowledged", "abandoned"}:
                    result["pending_notifications"].append({"job": job["id"], "delivery": notice["delivery"]})
                continue
            if state["state"] not in {"admitted", "running"}:
                continue
            profile = self.job_profile(job)
            self.core.validate_authority(job["authority"])
            if self.core.now() >= C.timestamp(job["limits"]["deadline"]):
                result["jobs"].append({"job": job["id"], "state": "execution-deadline"})
                continue
            if state["attempts"]:
                result["jobs"].append({"job": job["id"], "state": state["state"], "attempts": list(state["attempts"])})
                continue
            name = self.report_path(job)
            raw = self.retain_report(job, profile, projects or {})
            self.read_report(job, profile)
            stage = "waiting-for-report-worker"
            if worker:
                # A separate, explicitly bound report worker only gets the retained packet.
                marker = self.core._worker_session(worker)
                need(marker.lease[0].splitlines()[0].startswith(C._START.SPAWNED_PREFIXES), "separate-report-worker-required")
                data = {"attempt": ATTEMPT, "session": worker, "operation": "report", "purpose": "report",
                        "slot": "axel-report", "scope": [name], "report_sha256": C.digest(raw)}
                self.core.event("Jobs", job["id"], "dispatch", data, expected=state["head"], epoch=state["epoch"])
                stage = "dispatch-recorded"
            result["jobs"].append({"job": job["id"], "state": stage, "report": name})
        return result

    def report_source(self, job):
        self.core.require_history()
        matches = [m for m in self.core.records("Messages") if m.get("job") == job["id"] and
                   m.get("kind") == "control" and m["issuer"]["role"] == "main" and
                   m.get("data", {}).get("type") == "axel-retained-brief"]
        need(len(matches) <= 1, "conflicting-retained-reports")
        if matches:
            self.scheduler._accepted(matches[0])
            return matches[0]
        return None

    def retain_report(self, job, profile, projects):
        """Keep one accepted source Message and reproduce its scoped file after an interrupted write."""
        source = self.report_source(job)
        draft = None if source else compose(self.core, profile, projects)
        with self.core.locked():
            self.core.require_placement()
            self.core.validate_authority(job["authority"])
            state = self.core.project("Jobs", job["id"])
            need(not state["held"] and state["state"] == "admitted", "job-no-longer-admitted")
            source = self.report_source(job)
            if source is None:
                need(draft is not None, "retained-source-missing")
                observed_at, words = draft
                meta = {"schema": "axis.axel-brief/v1", "job": job["id"], "project": job["project"],
                        "schedule": job["schedule"], "revision": job["definition_revision"], "occurrence": job["occurrence"]["key"],
                        "route": profile["route"], "pin": profile["pin"], "observed_at": observed_at}
                if "audience" in profile:
                    meta["audience"] = profile["audience"]
                if "audience_version" in profile:
                    meta["audience_version"] = profile["audience_version"]
                source = self.core._record("Messages", {"subject": "Axel retained routine brief", "kind": "control",
                    "recipient": "main", "body": words, "job": job["id"], "team": None, "epoch": state["epoch"],
                    "correlation": job["operation_key"], "data": {"type": "axel-retained-brief", "report": meta}})["record"]
            packet = dict(source["data"]["report"], source=source["id"], body=source["body"])
            raw = (S.canonical(packet) + "\n").encode()
            name = self.report_path(job)
            self.core._mkdirs(job["scope"][0])
            current = self.core._file_bytes(name, missing=True)
            if current is None:
                self.core._write_bytes(name, raw, None)
            else:
                need(current == raw, "retained-report-changed")
            return raw

    def job_profile(self, job):
        self.scheduler._accepted(job)
        pinned = self.core.read("Messages", job["definition_revision"])
        self.scheduler._accepted(pinned)
        data = pinned["data"]
        need(pinned["kind"] == "control" and data["type"] == "schedule-revision" and
             data["schedule"] == job["schedule"] and data["definition_digest"] == S.digest(data["definition"])
             and data["definition"]["scope"] == job["scope"] and job["actions"] == ["report"] and
             job["occurrence"]["key"] == S.occurrence_key(job["project"], job["schedule"],
                                                         job["definition_revision"], job["occurrence"]), "job-revision-mismatch")
        return profile_for(data["definition"])

    def report_path(self, job):
        return job["scope"][0] + "/" + C.identity(job["id"]) + ".json"

    def read_report(self, job, profile):
        name = self.report_path(job)
        raw = self.core._file_bytes(name)
        report = json.loads(raw, object_pairs_hook=C._unique_pairs)
        expected = {"schema": "axis.axel-brief/v1", "job": job["id"], "project": job["project"],
                    "schedule": job["schedule"], "revision": job["definition_revision"], "occurrence": job["occurrence"]["key"],
                    "route": profile["route"], "pin": profile["pin"]}
        if "audience" in profile:
            expected["audience"] = profile["audience"]
        if "audience_version" in profile:
            expected["audience_version"] = profile["audience_version"]
        S.exact(report, set(expected) | {"body", "observed_at", "source"})
        C.identity(report["source"])
        need(all(report[key] == value for key, value in expected.items()) and
             isinstance(report["body"], str) and 0 < len(report["body"].encode()) <= 12000, "report-binding")
        C.timestamp(report["observed_at"])
        return report, {"path": name, "size": len(raw), "sha256": C.digest(raw)}

    def report(self, job_id):
        """Called by the dispatched worker in its own session. No project status sources are opened."""
        self.core.guard()
        need(not self.core.io.lease[2] and self.core.io.lease[0].startswith(C._START.SPAWNED_PREFIXES), "report-worker-required")
        job = self.core.read("Jobs", job_id)
        state = self.core.project("Jobs", job_id)
        attempt = state["attempts"].get(ATTEMPT, {})
        need(attempt.get("session") == self.core.session and attempt.get("operation") == "report" and
             attempt.get("scope") == [self.report_path(job)] and not state["held"] and
             state["state"] == "running" and attempt["status"] in {"dispatch-intent", "received"}, "report-attempt-required")
        self.core.validate_authority(job["authority"])
        need(self.core.now() < C.timestamp(job["limits"]["deadline"]), "execution-deadline")
        _, attachment = self.read_report(job, self.job_profile(job))
        need(attachment["sha256"] == attempt["report_sha256"], "report-changed")
        prior = self.result_messages(job, attempt, attachment)
        if prior:
            return {"job": job_id, "result": prior[0]["id"], "status": "already-reported"}
        result = self.core.message("result", "main", "Checked the retained report against the dispatched digest.",
            job=job_id, correlation=job["operation_key"], epoch=state["epoch"],
            data={"attempt": ATTEMPT, "report_sha256": attachment["sha256"]}, attachments=[attachment])
        return {"job": job_id, "result": result["id"], "status": "reported"}

    def result_messages(self, job, attempt, attachment):
        self.core.require_history()
        return sorted((m for m in self.core.records("Messages") if
                       m.get("kind") == "result" and m.get("job") == job["id"] and
                       m["issuer"] == {"role": "worker", "session": attempt["session"]} and
                       m.get("epoch") == attempt["epoch"] and m.get("data", {}).get("attempt") == ATTEMPT and
                       m["data"].get("report_sha256") == attachment["sha256"] and
                       m.get("attachments") == [attachment]), key=lambda m: m["id"])

    def finish(self, job_id):
        self.core.require_placement()
        private_reader(self.core)
        job = self.core.read("Jobs", job_id)
        packet, attachment = self.read_report(job, self.job_profile(job))
        self.core.validate_authority(job["authority"])
        for _ in range(4):
            state = self.core.project("Jobs", job_id)
            need(not state["held"] and state["state"] in {"running", "succeeded"}, "job-not-running")
            attempt = state["attempts"][ATTEMPT]
            need(attempt["report_sha256"] == attachment["sha256"] and
                 attempt["scope"] == [attachment["path"]], "report-changed")
            if state["state"] == "succeeded":
                return {"job": job_id, "state": "succeeded", "result": attempt["result"], "report": attachment}
            matches = self.result_messages(job, attempt, attachment)
            need(matches, "awaiting-worker-result")
            result_id = attempt.get("result", matches[0]["id"])
            need(any(m["id"] == result_id for m in matches), "result-changed")
            if attempt["status"] in {"dispatch-intent", "received"}:
                action, data = "result", {"attempt": ATTEMPT, "message": result_id}
            elif attempt["status"] == "result":
                action, data = "validate", {"attempt": ATTEMPT, "message": result_id, "accepted": True,
                    "evidence": "Verified retained report scope, job, revision, private route pin and file SHA-256 " + attachment["sha256"]}
            else:
                need(attempt["status"] == "validated", "report-not-validated")
                action, data = "succeed", {"summary": "Validated report for occurrence " + packet["occurrence"],
                    "usage": "One recorded report dispatch.", "dissent": "None recorded."}
            self.core.event("Jobs", job_id, action, data, expected=state["head"], epoch=state["epoch"])
        raise S.ScheduleError("completion-unresolved")

    def delivery_record(self, job, stage, data, body):
        """Compare and publish under the existing Main lock, including archived evidence."""
        with self.core.locked():
            self.core.require_placement()
            self.core.require_history()
            self.core.validate_authority(job["authority"])
            rows = self.observations(job)
            target_op = data.get("operation")
            for msg in rows:
                if msg["data"]["stage"] == stage and msg["data"].get("operation") == target_op:
                    return msg["id"], False
            payload = {"kind": "receipt", "subject": "Axel routine delivery " + stage,
                       "body": body, "recipient": "main", "job": job["id"], "team": None, "epoch": 0,
                       "correlation": job["operation_key"], "data": dict(data, schema="axis.axel-delivery/v1", stage=stage)}
            return self.core._record("Messages", payload)["id"], True

    def observations(self, job):
        rows = []
        for m in self.core.records("Messages"):
            if (m.get("job") == job["id"] and m.get("kind") == "receipt" and
                m["issuer"]["role"] == "main" and m.get("data", {}).get("schema") == "axis.axel-delivery/v1"):
                self.scheduler._accepted(m)
                rows.append(m)
        return sorted(rows, key=lambda m: m["id"])

    def _summarize_delivery(self, job, state):
        evidence = [{"message": m["id"], **m["data"]} for m in self.observations(job)]
        sources = {m.get("evidence", "offline-fixture") for m in evidence}
        need(len(sources) <= 1, "delivery-provenance-conflict")
        ops_order = []
        by_op = {}
        for item in evidence:
            op = item.get("operation")
            if op not in by_op:
                ops_order.append(op)
                by_op[op] = []
            by_op[op].append(item)
        disposed_ops = [op for op in ops_order if any(m["stage"] == "disposed-not-sent" for m in by_op[op])]
        active_op = ops_order[-1] if ops_order else None
        active_stages = [m["stage"] for m in by_op[active_op]] if active_op is not None else []
        delivery = next(
            (s for s in ("abandoned", "acknowledged", "delivered", "disposed-not-sent", "provider-accepted", "uncertain")
             if s in active_stages),
            "uncertain" if "attempt" in active_stages else "prepared" if "prepared" in active_stages else "not-attempted"
        )
        return {"job": job["id"], "occurrence": job["occurrence"], "work": state["state"], "delivery": delivery,
                "delivery_evidence": next(iter(sources), "unobserved"),
                "active_operation": active_op, "disposed_attempts": len(disposed_ops),
                "evidence": evidence}

    def inspect(self, job_id):
        self.core.require_main()
        private_reader(self.core)
        job = self.core.read("Jobs", job_id)
        self.job_profile(job)
        self.core.require_history()
        state = self.core.project("Jobs", job_id)
        return self._summarize_delivery(job, state)

    def dispose_delivery(self, job_id, *, disposition, evidence_ref, note=""):
        """Explicit operator disposition for an uncertain or accepted delivery before any replay."""
        self.core.require_placement()
        check_local_placement(self.core)
        private_reader(self.core)
        need(disposition in {"confirmed-delivered", "confirmed-acknowledged", "confirmed-not-sent", "abandoned"},
             "invalid-delivery-disposition")
        need(isinstance(evidence_ref, str) and 0 < len(evidence_ref.encode()) <= 256
             and evidence_ref == evidence_ref.strip() and all(ord(c) >= 32 for c in evidence_ref)
             and "*" not in evidence_ref, "disposition-evidence-required")
        need(isinstance(note, str) and len(note.encode()) <= 512 and all(ord(c) >= 32 or c in "\n\t" for c in note),
             "invalid-disposition-note")
        job = self.core.read("Jobs", job_id)
        state = self.core.project("Jobs", job_id)
        need(not state["held"] and state["state"] == "succeeded", "completed-job-required")
        self.job_profile(job)
        self.core.validate_authority(job["authority"])
        facts = self.inspect(job_id)
        if disposition in {"confirmed-not-sent", "abandoned"}:
            need(facts["delivery"] == "uncertain", "uncertain-delivery-required")
        else:
            need(facts["delivery"] in {"uncertain", "provider-accepted", "delivered"}, "delivery-not-reconcilable")
        active_op = facts["active_operation"]
        need(active_op is not None, "missing-delivery-operation")
        prior = next((m for m in reversed(facts["evidence"]) if m.get("operation") == active_op), None)
        need(prior is not None, "missing-delivery-operation")
        stage = {"confirmed-delivered": "delivered", "confirmed-acknowledged": "acknowledged",
                 "confirmed-not-sent": "disposed-not-sent", "abandoned": "abandoned"}[disposition]
        base = {k: prior[k] for k in ("backend", "evidence", "operation", "route", "pin", "audience",
                                      "report_sha256", "report", "source", "observed_at", "revision", "occurrence",
                                      "send_reference", "audience_version") if k in prior}
        base.update(disposition=disposition, disposition_evidence=evidence_ref)
        if note:
            base["note"] = note
        self.delivery_record(job, stage, base,
                             f"Operator recorded {disposition} for {active_op} ({evidence_ref}).")
        return self.inspect(job_id)

    def notify(self, job_id, router=None, *, host=None, replay_after_disposition=False, expected_generation=None):
        self.core.require_placement()
        check_local_placement(self.core, expected_generation=expected_generation)
        private_reader(self.core)
        job = self.core.read("Jobs", job_id)
        state = self.core.project("Jobs", job_id)
        need(not state["held"] and state["state"] == "succeeded", "completed-job-required")
        profile = self.job_profile(job)
        packet, attachment = self.read_report(job, profile)
        attempt = state["attempts"][ATTEMPT]
        result = self.core.read("Messages", attempt["result"])
        need(attempt["status"] == "validated" and attempt["report_sha256"] == attachment["sha256"] and
             result["attachments"] == [attachment], "accepted-report-changed")
        audience = profile.get("audience", "private")
        audience_version = profile.get("audience_version")
        if host is None:
            need(router is not None and callable(getattr(router, "_fixture_project", None)), "offline-route-fixture-required")
            router._fixture_project(self.core.root)
            evidence = "offline-fixture"
        else:
            need(router is None, "ambiguous-routing-backend")

            def active_revision():
                current = self.scheduler.show(job["schedule"])
                need(current["status"] == "active" and current["revision"] == job["definition_revision"],
                     "scheduled-notification-revision-changed")

            def before_send():
                self.core.require_placement()
                check_local_placement(self.core, expected_generation=expected_generation)
                active_revision()
                self.core.validate_authority(job["authority"])
                need(not is_quiet(profile, self.core.now()), "quiet-period")
                if audience_version is not None:
                    checker = getattr(router, "route_audience_version", None)
                    need(callable(checker) and checker(job["project"], profile["route"]) == audience_version,
                         "audience-version-changed")

            active_revision()
            router = host.routine_router(self.core.root, self.core.session, profile["route"], before_send=before_send)
            router.validate_project(self.core.root)
            evidence = router.evidence
            expected = "offline-fixture" if host.trial_factory is not None else "host-connector"
            need(evidence == expected, "unqualified-host-evidence")
        project = job["project"]

        def check_audience_version():
            if audience_version is not None:
                checker = getattr(router, "route_audience_version", None)
                need(callable(checker), "audience-version-verification-unavailable")
                need(checker(project, profile["route"]) == audience_version, "audience-version-changed")

        facts = self.inspect(job_id)
        backend = "host" if host is not None else "fixture"
        need(all(m.get("backend", "fixture") == backend and m.get("evidence", "offline-fixture") == evidence
                 for m in facts["evidence"]), "delivery-provenance-changed")
        need(router.route_pin(project, profile["route"], audience=audience) == profile["pin"], "private-route-changed")
        check_audience_version()
        if facts["delivery"] in {"acknowledged", "abandoned"}:
            return facts
        if facts["delivery"] == "disposed-not-sent":
            if not replay_after_disposition:
                return dict(facts, hold="disposition-replay-not-requested")
            attempt_index = facts["disposed_attempts"] + 1
            operation = f"routine-{packet['occurrence']}-r{attempt_index}"
            send_reference = f"{job_id}#r{attempt_index}"
            active_evidence = []
        elif facts["active_operation"] is not None:
            operation = facts["active_operation"]
            active_evidence = [m for m in facts["evidence"] if m.get("operation") == operation]
            send_reference = next((m["send_reference"] for m in active_evidence if "send_reference" in m), job_id)
        else:
            operation = "routine-" + packet["occurrence"]
            send_reference = job_id
            active_evidence = []

        def check_receipt(receipt):
            need(isinstance(receipt, dict), "receipt-binding")
            is_owner_group = (receipt.get("audience") == "group" and receipt.get("effective_audience") == "owner-only"
                              and receipt.get("container") == "group")
            received_audience = "owner-only-group" if is_owner_group else receipt.get("audience")
            need(isinstance(receipt, dict) and receipt.get("project") == project
                 and receipt.get("operation") == operation and receipt.get("route") == profile["route"]
                 and received_audience == audience and receipt.get("reference") == send_reference
                 and receipt.get("evidence") == evidence, "receipt-binding")
            if audience_version is not None:
                need(str(receipt.get("audience_version", "")) == audience_version, "audience-version-changed")
            if host is not None:
                need(receipt.get("pin") == profile["pin"], "receipt-route-pin")
                need(receipt.get("body_sha256") == C.digest(packet["body"].encode()), "receipt-body-changed")
            return receipt

        self.core.validate_authority(job["authority"])
        claimed = any(m["stage"] == "attempt" for m in active_evidence)
        if not claimed and is_quiet(profile, self.core.now()):
            return dict(facts, hold="quiet-period", timezone=profile["timezone"])
        base = {"backend": backend, "evidence": evidence, "operation": operation, "route": profile["route"],
                "pin": profile["pin"], "audience": audience,
                "report_sha256": attachment["sha256"], "report": attachment["path"],
                "source": packet["source"], "observed_at": packet["observed_at"],
                "revision": packet["revision"], "occurrence": packet["occurrence"]}
        if send_reference != job_id:
            base["send_reference"] = send_reference
        if audience_version is not None:
            base["audience_version"] = audience_version
        if not claimed:
            prepared = router.prepare(project, operation, route=profile["route"], pin=profile["pin"], audience=audience,
                                      reference=send_reference, body=packet["body"])
            check_receipt(prepared)
            self.delivery_record(job, "prepared", dict(base, receipt_sha256=S.digest(prepared)),
                                 "Private brief prepared on the pinned logical route.")
            # Commit the uncertain boundary before crossing it, once even with simultaneous callers.
            _, first = self.delivery_record(job, "attempt", base, "Delivery intent committed. Reconcile any missing outcome.")
        else:
            first = False
        self.core.require_placement()
        check_local_placement(self.core, expected_generation=expected_generation)
        self.core.validate_authority(job["authority"])
        check_audience_version()
        if first:
            receipt = router.deliver(project, operation)
        else:
            receipt = check_receipt(router.reconcile(project, operation))
            if receipt.get("state") == "prepared":
                # The same retained preparation plus a negative independent fixture lookup proves no crossing.
                # A replaced/missing ledger or an uncertain transport state cannot authorize another attempt.
                original = next(m for m in self.observations(job)
                                if m["data"]["stage"] == "prepared" and m["data"].get("operation") == operation)
                need(original["data"].get("receipt_sha256") == S.digest(receipt), "original-preparation-unverified")
                if is_quiet(profile, self.core.now()):
                    return dict(facts, hold="quiet-period", timezone=profile["timezone"])
                self.core.require_placement()
                check_local_placement(self.core, expected_generation=expected_generation)
                self.core.validate_authority(job["authority"])
                check_audience_version()
                receipt = router.deliver(project, operation)
        check_receipt(receipt)
        stage = receipt.get("state")
        need(stage in {"prepared", "uncertain", "provider-accepted", "delivered", "acknowledged"}, "unknown-delivery-state")
        if stage == "prepared":
            stage = "uncertain"
        self.delivery_record(job, stage, dict(base, evidence=receipt["evidence"], receipt_sha256=S.digest(receipt)),
                             evidence + " reported " + stage + " for the pinned send.")
        return self.inspect(job_id)

    def _portable_inventory(self, schedule_ids=None):
        all_schedules = self.scheduler.list()
        if schedule_ids is not None:
            selected = set(schedule_ids)
            all_schedules = [s for s in all_schedules if s["id"] in selected]
        schedules_out, open_jobs, pending_notices, uncertain_deliveries = [], [], [], []
        for shown in all_schedules:
            sid = shown["id"]
            try:
                profile = profile_for(shown["definition"])
            except S.ScheduleError:
                continue
            schedules_out.append({"schedule": sid, "revision": shown["revision"], "status": shown["status"],
                                  "route": profile["route"], "audience": profile.get("audience", "private"),
                                  "wake": profile["wake"], "trigger": shown["definition"]["trigger"]["type"],
                                  "expires": shown["definition"]["authority"]["expires"]})
            for job, state in self.scheduler._jobs(sid):
                if state["state"] not in S.TERMINAL:
                    open_jobs.append({"job": job["id"], "schedule": sid, "state": state["state"],
                                      "occurrence": job["occurrence"]["key"]})
                elif state["state"] == "succeeded":
                    summary = self._summarize_delivery(job, state)
                    if summary["delivery"] == "uncertain":
                        uncertain_deliveries.append({"job": job["id"], "schedule": sid,
                                                     "operation": summary["active_operation"],
                                                     "route": profile["route"], "pin": profile["pin"],
                                                     "occurrence": job["occurrence"]["key"]})
                    elif summary["delivery"] in {"not-attempted", "prepared", "disposed-not-sent"}:
                        pending_notices.append({"job": job["id"], "schedule": sid, "delivery": summary["delivery"],
                                                "route": profile["route"]})
        return schedules_out, open_jobs, pending_notices, uncertain_deliveries

    def prepare_move(self, *, schedules=None, reason="host-move", pause_active=True):
        """Drain, pause, fence the current placement generation and emit a credential-free transfer manifest."""
        self.core.require_placement()
        private_reader(self.core)
        gen = placement_generation(self.core)
        need(gen["status"] != "fenced", "placement-already-fenced")
        need(isinstance(reason, str) and 0 < len(reason) <= 128 and all(ord(c) >= 32 for c in reason),
             "invalid-move-reason")
        schedules_out, open_jobs, pending_notices, uncertain_deliveries = self._portable_inventory(schedules)
        paused = []
        if pause_active:
            for item in schedules_out:
                if item["status"] == "active":
                    self.scheduler.pause(item["schedule"])
                    item["status"] = "paused"
                    paused.append(item["schedule"])
        cutoff = S.stamp(self.core.now())
        fence_msg = self.core.message(
            "control", "main",
            f"Fenced placement generation {gen['generation']} for host move ({reason}).",
            correlation="placement-move:" + gen["generation"],
            data={"type": "axel-placement-fence", "generation": gen["generation"],
                  "predecessor": gen["predecessor"], "cutoff": cutoff, "reason": reason,
                  "paused_schedules": paused, "open_jobs": [j["job"] for j in open_jobs],
                  "uncertain_deliveries": [u["job"] for u in uncertain_deliveries]}
        )
        self.core.deactivate()
        return {"schema": "axis.axel-transfer-manifest/v1", "project": self.core.project_id(),
                "fenced_generation": gen["generation"], "fence_record": fence_msg["id"],
                "cutoff": cutoff, "reason": reason, "placement_status": "inactive",
                "paused_schedules": paused, "schedules": schedules_out, "open_jobs": open_jobs,
                "pending_notifications": pending_notices, "uncertain_deliveries": uncertain_deliveries}

    def adopt_move(self, manifest=None, *, expected_fenced_generation=None):
        """Adopt a fenced project at destination with a new placement generation; keep uncertain sends held."""
        self.core.require_placement()
        private_reader(self.core)
        project = self.core.project_id()
        if manifest is not None:
            S.exact(manifest, {"schema", "project", "fenced_generation", "cutoff"},
                    {"fence_record", "reason", "placement_status", "paused_schedules",
                     "schedules", "open_jobs", "pending_notifications", "uncertain_deliveries"})
            need(manifest["schema"] == "axis.axel-transfer-manifest/v1" and manifest["project"] == project,
                 "transfer-manifest-mismatch")
        gen = placement_generation(self.core)
        fenced_gen = expected_fenced_generation or (manifest["fenced_generation"] if manifest else gen["generation"])
        need(gen["status"] == "fenced" and gen["generation"] == fenced_gen, "untracked-or-unfenced-move")
        _, open_jobs, pending_notices, uncertain_deliveries = self._portable_inventory()
        new_generation = secrets.token_hex(16)
        while new_generation == fenced_gen:
            new_generation = secrets.token_hex(16)
        adopted_at = S.stamp(self.core.now())
        msg = self.core.message(
            "control", "main",
            f"Adopted moved project under new placement generation {new_generation}.",
            correlation="placement-move:" + new_generation,
            data={"type": "axel-placement-generation", "generation": new_generation,
                  "predecessor": fenced_gen, "cutoff": gen["cutoff"], "adopted_at": adopted_at,
                  "held_uncertain_deliveries": [u["job"] for u in uncertain_deliveries]}
        )
        return {"status": "adopted", "project": project, "placement_generation": new_generation,
                "previous_generation": fenced_gen, "record": msg["id"], "cutoff": gen["cutoff"],
                "adopted_at": adopted_at, "open_jobs": open_jobs,
                "pending_notifications": pending_notices, "held_uncertain_deliveries": uncertain_deliveries,
                "reconciliation_required": bool(uncertain_deliveries)}

    def operator_status(self, schedule, *, mailbox=None):
        """Read-only operator visibility: what is due next, what last ran, did it reach me, and what is held."""
        if self.core.session is not None:
            private_reader(self.core)
        shown = self.scheduler.show(schedule)
        definition, runtime = shown["definition"], shown["runtime"]
        profile = profile_for(definition)
        now = self.core.now()
        tz = S.zone(profile["timezone"])
        gen = placement_generation(self.core)
        try:
            check_local_placement(self.core)
            local_placement = "active"
            placement_reason = None
        except S.ScheduleError as exc:
            local_placement = "inactive"
            placement_reason = exc.code
        jobs = self.scheduler._jobs(schedule)
        completion = None
        if definition["trigger"].get("mode") == "completion-relative" and jobs:
            active = [(j, st) for j, st in jobs if st["state"] not in S.TERMINAL]
            terminal = [(j, st) for j, st in jobs if st["state"] in S.TERMINAL]
            if terminal and not active:
                completion = max(terminal, key=lambda pair: S.instant(pair[1]["completed_at"]))[1]
        next_utc = S.next_occurrence(definition["trigger"], now, completion=completion)
        next_local = S.instant(next_utc).astimezone(tz).isoformat() if next_utc else None
        last_job = None
        held_jobs, pending_notices, uncertain_deliveries = [], [], []
        for job, state in sorted(jobs, key=lambda pair: pair[0]["id"]):
            summary = self._summarize_delivery(job, state) if state["state"] == "succeeded" else None
            entry = {"job": job["id"], "state": state["state"], "planned": job["occurrence"].get("planned"),
                     "observed": job["occurrence"].get("observed"),
                     "delivery": summary["delivery"] if summary else "not-applicable",
                     "delivery_evidence": summary["delivery_evidence"] if summary else "unobserved"}
            last_job = entry
            if state["state"] in {"paused", "failed"} or state.get("held"):
                held_jobs.append(entry)
            if summary:
                if summary["delivery"] == "uncertain":
                    uncertain_deliveries.append(entry)
                elif summary["delivery"] in {"not-attempted", "prepared", "disposed-not-sent"}:
                    pending_notices.append(entry)
        hold_reason = runtime.get("hold") or placement_reason
        if completion is not None and completion["state"] != "succeeded":
            hold_reason = hold_reason or "completion-not-successful"
        expired = now >= C.timestamp(definition["authority"]["expires"])
        if expired:
            hold_reason = hold_reason or "authority-expired"
        quiet_active = is_quiet(profile, now)
        carrier = "checkpoint-only"
        if mailbox is not None:
            try:
                path = mailbox_path(mailbox, self.core.root)
                with closing(open_mailbox(path)) as conn:
                    checked_binding(conn, self, schedule)
                carrier = "mailbox-bound"
            except (OSError, sqlite3.Error, S.ScheduleError):
                carrier = "mailbox-unqualified"
        if local_placement != "active":
            next_action = "activate-placement-or-adopt-move"
        elif expired:
            next_action = "renew-schedule-authority"
        elif uncertain_deliveries:
            next_action = "reconcile-or-dispose-uncertain-delivery"
        elif hold_reason:
            next_action = "reconcile-hold:" + hold_reason
        elif pending_notices and quiet_active:
            next_action = "wait-for-quiet-hours-end"
        elif pending_notices:
            next_action = "notify-retained-job"
        elif shown["status"] != "active":
            next_action = "resume-schedule" if shown["status"] == "paused" else "activate-schedule"
        else:
            next_action = "wait-for-next-occurrence" if next_utc else "wait-for-verified-event"
        return {"schedule": schedule, "status": shown["status"], "revision": shown["revision"],
                "route": profile["route"], "audience": profile.get("audience", "private"),
                "wake_mode": profile["wake"], "carrier": carrier,
                "placement_generation": gen["generation"], "placement_status": local_placement,
                "authority_expires": definition["authority"]["expires"], "expired": expired,
                "timezone": profile["timezone"], "next_utc": next_utc, "next_local": next_local,
                "quiet_active": quiet_active, "hold": hold_reason, "last_observed": runtime.get("last_observed"),
                "last_job": last_job, "held_jobs": held_jobs,
                "pending_notifications": pending_notices, "uncertain_deliveries": uncertain_deliveries,
                "next_action": next_action}


def mailbox_path(path, root, *, create=False):
    """One explicit local, private database outside the project, never a discovered host path."""
    path = Path(path).absolute()
    need(path.parent.resolve() == path.parent and path.parent.is_dir() and not path.is_symlink()
         and path != root and root not in path.parents, "private-local-mailbox-required")
    if create:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        os.close(fd)
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
         (os.name == "nt" or (info.st_mode & 0o077) == 0), "unsafe-mailbox")
    return path


def open_mailbox(path):
    conn = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)
    conn.execute("PRAGMA trusted_schema=OFF")
    return conn


def binding(routines, schedule):
    return mailbox_binding(routines, routines.scheduler.show(schedule))


def mailbox_binding(routines, source):
    root = routines.core.root
    profile = profile_for(source["definition"])
    need(profile["wake"] == "request-main", "wake-mandate-required")
    need(source["status"] == "active", "schedule-not-active")
    routines.core.validate_authority(source["definition"]["authority"])
    placement = check_local_placement(routines.core)
    return {"schema": "axis.axel-mailbox/v1", "root": str(root), "device": root.stat().st_dev,
            "inode": root.stat().st_ino, "project": routines.core.project_id(), "schedule": source["id"],
            "revision": source["revision"], "expires": source["definition"]["authority"]["expires"],
            "placement_generation": placement["generation"]}


def bind_mailbox(routines, schedule, filename):
    routines.core.require_placement()
    record = binding(routines, schedule)
    path = mailbox_path(filename, routines.core.root, create=True)
    with closing(open_mailbox(path)) as conn, conn:
        conn.execute("CREATE TABLE binding (id INTEGER PRIMARY KEY CHECK (id = 1), record TEXT NOT NULL)")
        conn.execute("CREATE TABLE requests (id TEXT PRIMARY KEY, record TEXT NOT NULL, handled TEXT)")
        conn.execute("INSERT INTO binding VALUES (1, ?)", (S.canonical(record),))
    return {"status": "local-request-queue-ready", "schedule": schedule,
            "placement_generation": record["placement_generation"], "unattended": "unverified"}


def checked_binding(conn, routines, schedule):
    row = conn.execute("SELECT record FROM binding WHERE id = 1").fetchone()
    need(row is not None, "mailbox-binding-changed")
    stored = json.loads(row[0])
    current = binding(routines, schedule)
    if stored.get("placement_generation", "initial") != current["placement_generation"]:
        raise S.ScheduleError("stale-placement-generation")
    expected = dict(stored)
    expected.setdefault("placement_generation", "initial")
    need(expected == current, "mailbox-binding-changed")


def _admitted_job_for(routines, schedule, project, revision, lineage, item):
    rev_key = S.occurrence_key(project, schedule, revision, item)
    op_key = S.occurrence_key(project, schedule, lineage, item) if lineage else None
    for job, _ in routines.scheduler._jobs(schedule):
        if job.get("occurrence", {}).get("key") == rev_key or (op_key and job.get("operation_key") == op_key):
            return job
    return None


def _completion_state(routines, schedule, trigger):
    if trigger.get("mode") != "completion-relative":
        return None, None
    jobs = routines.scheduler._jobs(schedule)
    if not jobs:
        return None, None
    active = [(j, st) for j, st in jobs if st["state"] not in S.TERMINAL or st.get("active") or st.get("stop_unconfirmed")]
    if active:
        return None, "active-job"
    terminal = [(j, st) for j, st in jobs if st["state"] in S.TERMINAL]
    if not terminal:
        return None, None
    latest = max(terminal, key=lambda pair: S.instant(pair[1]["completed_at"]))[1]
    if latest["state"] != "succeeded":
        return latest, "completion-not-successful"
    return latest, None


def timer(routines, schedule, filename=None, *, event=None, event_verifier=None, delivery_id=None):
    """Unprivileged clock edge. Read-only access to Axis. Write only to the explicitly bound local mailbox."""
    need(routines.core.session is None, "timer-has-no-session")
    shown = routines.scheduler.show(schedule)
    definition, runtime = shown["definition"], shown["runtime"]
    profile_for(definition)
    now = routines.core.now()
    if shown["status"] != "active":
        return {"status": shown["status"], "schedule": schedule}
    routines.core.validate_authority(definition["authority"])
    if filename is None:
        try:
            check_local_placement(routines.core)
        except S.ScheduleError as exc:
            return {"status": "placement-inactive", "reason": exc.code, "schedule": schedule,
                    "unattended": "unverified"}
    else:
        check_local_placement(routines.core)
    last = S.instant(runtime["last_observed"])
    wall = (now - last).total_seconds()
    if runtime.get("hold") or wall < 0 or wall > definition["policies"]["clock_jump_seconds"]:
        return {"status": "checkpoint-required", "reason": runtime.get("hold") or "clock-uncertain"}
    completion, hold_reason = _completion_state(routines, schedule, definition["trigger"])
    if hold_reason == "completion-not-successful":
        return {"status": "held", "reason": hold_reason, "schedule": schedule, "unattended": "unverified"}
    if hold_reason == "active-job":
        return {"status": "active-job", "schedule": schedule, "unattended": "unverified"}
    after = max(S.instant(runtime["cursor"]), now - dt.timedelta(seconds=definition["policies"]["max_age_seconds"]))
    if completion is not None:
        planned = S.instant(completion["completed_at"]) + dt.timedelta(seconds=definition["trigger"]["seconds"])
        after = min(after, planned - dt.timedelta(milliseconds=1))
    verified = None
    if event is not None:
        need(definition["trigger"]["type"] == "event", "unexpected-event")
        need(callable(event_verifier), "event-verifier-unavailable")
        verified = event_verifier(dict(event), dict(definition["trigger"]))
        need(isinstance(verified, dict), "event-unverified")
        after = now - dt.timedelta(seconds=definition["policies"]["max_age_seconds"])
    candidates = list(runtime["queue"]) + S.occurrences(
        definition["trigger"], after, now, completion=completion, event=verified
    )["candidates"]
    next_due = S.next_occurrence(definition["trigger"], now, completion=completion)
    if not filename:
        return {"status": "checkpoint-only", "schedule": schedule,
                "next_due": next_due, "due": [c["planned"] for c in candidates], "unattended": "unverified"}
    if delivery_id is not None:
        need(isinstance(delivery_id, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", delivery_id),
             "invalid-delivery-id")
    path = mailbox_path(filename, routines.core.root)
    with closing(open_mailbox(path)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        checked_binding(conn, routines, schedule)
        project = routines.core.project_id()
        lineage = routines.core.read("Schedules", schedule).get("lineage")
        gen = placement_generation(routines.core)["generation"]
        pending = conn.execute("SELECT id, record FROM requests WHERE handled IS NULL ORDER BY rowid LIMIT 1").fetchone()
        if pending:
            ticket = json.loads(pending[1])
            existing = _admitted_job_for(routines, schedule, project, shown["revision"], lineage, ticket)
            # Admission persists before the Main prepares its report. Preserve the ticket across that gap.
            if existing is not None and (routines.core.root / routines.report_path(existing)).is_file():
                coalesced = {"status": "coalesced-already-admitted", "ticket": pending[0], "job": existing["id"]}
                conn.execute("UPDATE requests SET handled=? WHERE id=? AND handled IS NULL",
                             (S.canonical(coalesced), pending[0]))
                return {"status": "handled", "ticket": pending[0], "request": ticket, "handled": coalesced,
                        "coalesced_job": existing["id"], "unattended": "unverified"}
            oldest = now - dt.timedelta(seconds=definition["policies"]["max_age_seconds"])
            if S.instant(ticket["planned"]) >= oldest:
                return {"status": "existing-main-requested" if ticket["observed_main"] else "bounded-wake-requested",
                        "ticket": pending[0], "request": ticket, "handled": None, "unattended": "unverified"}
            expired = {"status": "occurrence-expired", "ticket": pending[0]}
            conn.execute("UPDATE requests SET handled=? WHERE id=? AND handled IS NULL", (S.canonical(expired), pending[0]))
        candidates = [item for item in candidates
                      if S.instant(item["planned"]) >= now - dt.timedelta(seconds=definition["policies"]["max_age_seconds"])]
        if definition["policies"]["missed"] == "skip":
            candidates = [item for item in candidates if (now - S.instant(item["planned"])).total_seconds() <= 1]
        if not candidates:
            return {"status": "not-due", "schedule": schedule, "next_due": next_due, "unattended": "unverified"}
        candidate = candidates[-1]
        existing = _admitted_job_for(routines, schedule, project, shown["revision"], lineage, candidate)
        if existing is not None:
            return {"status": "handled", "coalesced_job": existing["id"], "schedule": schedule,
                    "next_due": next_due, "unattended": "unverified"}
        key = S.occurrence_key(project, schedule, shown["revision"], candidate)
        mains = routines.core.io.foreign_mains()
        need(len(mains) <= 1, "contested-main")
        action = "evaluate-event-schedule" if verified is not None else "evaluate-one-schedule"
        ticket = {"project": project, "schedule": schedule, "revision": shown["revision"], "planned": candidate["planned"],
                  "action": action, "expires": definition["authority"]["expires"],
                  "placement_generation": gen,
                  "observed_main": mains[0]["session"] if mains else None, "recorded_at": S.stamp(now),
                  "marker_identity": None}
        if delivery_id is not None:
            ticket["delivery_id"] = delivery_id
        if verified is not None:
            ticket["event"] = candidate["event"]
            ticket["verified_event"] = verified
        if mains:
            marker = routines.core.path("_Axis/Agents/" + ticket["observed_main"] + ".md")
            ticket["marker_identity"] = list(C._START.identity(marker.stat()))
        conn.execute("INSERT OR IGNORE INTO requests VALUES (?, ?, NULL)", (key, S.canonical(ticket)))
        raw, handled = conn.execute("SELECT record, handled FROM requests WHERE id = ?", (key,)).fetchone()
        stored = json.loads(raw)
    return {"status": "handled" if handled else "existing-main-requested" if stored["observed_main"] else "bounded-wake-requested",
            "ticket": key, "request": stored, "handled": json.loads(handled) if handled else None, "unattended": "unverified"}


def handle_ticket(routines, schedule, filename, key, worker=None, projects=None, *, expected_generation=None):
    routines.core.require_placement()
    placement = check_local_placement(routines.core, expected_generation=expected_generation)
    token(key, DIGEST, "invalid-ticket")
    path = mailbox_path(filename, routines.core.root)
    with closing(open_mailbox(path)) as conn:
        checked_binding(conn, routines, schedule)
        row = conn.execute("SELECT record, handled FROM requests WHERE id = ?", (key,)).fetchone()
        need(row is not None, "unknown-ticket")
        ticket = json.loads(row[0])
        if "placement_generation" in ticket:
            need(ticket["placement_generation"] == placement["generation"], "stale-placement-generation")
        need(ticket["project"] == routines.core.project_id() and ticket["schedule"] == schedule
             and ticket["action"] in {"evaluate-one-schedule", "evaluate-event-schedule"} and
             ticket["revision"] == routines.scheduler.show(schedule)["revision"] and
             key == S.occurrence_key(ticket["project"], schedule, ticket["revision"], ticket) and
             routines.core.now() < C.timestamp(ticket["expires"]), "ticket-binding")
        if row[1]:
            return json.loads(row[1])
        policies = routines.scheduler.show(schedule)["definition"]["policies"]
        need((routines.core.now() - S.instant(ticket["planned"])).total_seconds() <= policies["max_age_seconds"],
             "occurrence-expired")
        event_payload = None
        verifier = None
        if ticket["action"] == "evaluate-event-schedule":
            pinned_event = ticket.get("verified_event")
            need(isinstance(pinned_event, dict), "event-proof-missing")
            event_payload = dict(pinned_event)

            def verifier(ev, trig):
                need(ev == pinned_event and ev.get("source") == trig.get("source")
                     and ev.get("name") == trig.get("name"), "event-proof-mismatch")
                return dict(pinned_event)

        result = routines.checkpoint(schedule, worker=worker, projects=projects, revision=ticket["revision"],
                                     event=event_payload, event_verifier=verifier,
                                     expected_generation=placement["generation"])
        if result["evaluation"]["status"] != "evaluated":
            return {"status": "evaluation-held", "ticket": key, "main": routines.core.session, "evaluation": result}
        seen = ticket["observed_main"]
        session = routines.core.session
        marker_identity = ticket.get("marker_identity")
        # A supervised host may have found a Main after the timer originally observed a closed project.
        supervised = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='observed_mains'").fetchone()
        if supervised:
            call = conn.execute("SELECT action FROM calls WHERE ticket=?", (key,)).fetchone()
            if call:
                observed = conn.execute("SELECT session,marker FROM observed_mains WHERE ticket=?", (key,)).fetchone()
                seen, marker_identity = (observed[0], json.loads(observed[1])) if observed else (None, None)
        same_main = seen == session and marker_identity == list(routines.core.io.lease[1])
        handled = {"status": "handled", "ticket": key, "main": session, "evaluation": result,
                   "handling": "reused-main" if same_main else "handled-by-main",
                   "wake": "startup-unverified" if not seen else "no-startup-request",
                   "placement_generation": placement["generation"]}
        with conn:
            conn.execute("UPDATE requests SET handled = ? WHERE id = ? AND handled IS NULL", (S.canonical(handled), key))
        return json.loads(conn.execute("SELECT handled FROM requests WHERE id = ?", (key,)).fetchone()[0])


def handle_notice(routines, schedule, filename, key, *, router=None, host=None, expected_generation=None):
    """Deliver one already-completed Job's retained report for a notify-retained-job ticket without re-evaluating."""
    routines.core.require_placement()
    placement = check_local_placement(routines.core, expected_generation=expected_generation)
    token(key, DIGEST, "invalid-ticket")
    path = mailbox_path(filename, routines.core.root)
    with closing(open_mailbox(path)) as conn:
        checked_binding(conn, routines, schedule)
        has_notices = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='notices'").fetchone()
        need(has_notices is not None, "unknown-ticket")
        row = conn.execute("SELECT job FROM notices WHERE ticket=?", (key,)).fetchone()
        need(row is not None, "unknown-ticket")
        job_id = row[0]
        job = routines.core.read("Jobs", job_id)
        shown = routines.scheduler.show(schedule)
        need(job["project"] == routines.core.project_id() and job["schedule"] == schedule
             and job["definition_revision"] == shown["revision"], "notification-outside-enrollment")
        expected_ticket = S.digest(["notify-retained-job", job["project"], shown["revision"],
                                    job["id"], job["occurrence"]["key"]])
        need(expected_ticket == key, "notification-ticket-binding")
        result = routines.notify(job_id, router, host=host, expected_generation=placement["generation"])
        return {"status": "notice-handled", "ticket": key, "job": job_id, "main": routines.core.session,
                "placement_generation": placement["generation"], "notification": result}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--session")
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("create", "preview", "notify", "handle-notice"):
        p = sub.add_parser(cmd)
        p.add_argument("--route-state")
        p.add_argument("--route-config")
        if cmd == "notify":
            p.add_argument("job")
            p.add_argument("--replay-after-disposition", action="store_true")
        elif cmd == "handle-notice":
            p.add_argument("schedule")
            p.add_argument("--mailbox", required=True)
            p.add_argument("--ticket", required=True)
        p.add_argument("--host-dir", help="Trusted operator bridge directory for the enrolled private route.")
    for cmd in ("checkpoint", "handle", "timer", "bind-mailbox", "status"):
        p = sub.add_parser(cmd)
        p.add_argument("schedule")
        if cmd not in {"checkpoint", "status"}:
            p.add_argument("--mailbox", required=cmd != "timer")
        elif cmd == "status":
            p.add_argument("--mailbox")
        if cmd in {"handle", "checkpoint"}:
            p.add_argument("--worker")
            p.add_argument("--project", nargs=2, action="append", metavar=("UUID", "PATH"), default=[])
        if cmd == "handle":
            p.add_argument("--ticket", required=True)
    for cmd in ("report", "finish", "inspect"):
        sub.add_parser(cmd).add_argument("job")
    dp = sub.add_parser("dispose-delivery")
    dp.add_argument("job")
    dp.add_argument("--disposition", required=True,
                    choices=("confirmed-delivered", "confirmed-acknowledged", "confirmed-not-sent", "abandoned"))
    dp.add_argument("--evidence-ref", required=True)
    dp.add_argument("--note", default="")
    pm = sub.add_parser("prepare-move")
    pm.add_argument("--reason", default="host-move")
    pm.add_argument("--keep-active", action="store_true")
    am = sub.add_parser("adopt-move")
    am.add_argument("--manifest", help="Path to portable transfer manifest JSON, or '-' for stdin.")
    am.add_argument("--expected-generation")
    p = sub.add_parser("needs")
    p.add_argument("--timezone", default="UTC")
    p.add_argument("--project", nargs=2, action="append", metavar=("UUID", "PATH"), default=[])
    a = parser.parse_args(argv)
    try:
        r = Routines(a.root, a.session)
        host = None
        router = None
        if getattr(a, "host_dir", None):
            need(not a.route_state and not a.route_config, "ambiguous-routing-backend")
            r.core.require_placement()
            private_reader(r.core)
            host = sibling("axel-host.py").Host(Path(a.host_dir))
        if getattr(a, "route_state", None) or getattr(a, "route_config", None):
            r.core.require_main()
            need(a.route_state and a.route_config, "route-fixture-settings-required")
            state_dir = Path(a.route_state).resolve()
            need(state_dir != r.core.root and r.core.root not in state_dir.parents, "host-local-route-state-required")
            router = sibling("axel-routing.py").Router(Path(a.route_state), S.read_input(a.route_config))
        if a.command in {"create", "preview"}:
            recipe = S.read_input("-")
            if host is not None:
                router = host.routine_router(r.core.root, r.core.session, recipe["route"])
                router.validate_project(r.core.root)
            out = r.setup(recipe, preview=a.command == "preview", router=router)
        elif a.command == "timer":
            out = timer(r, a.schedule, a.mailbox)
        elif a.command == "status":
            out = r.operator_status(a.schedule, mailbox=a.mailbox)
        elif a.command == "bind-mailbox":
            out = bind_mailbox(r, a.schedule, a.mailbox)
        elif a.command == "handle":
            out = handle_ticket(r, a.schedule, a.mailbox, a.ticket, a.worker, dict(a.project))
        elif a.command == "handle-notice":
            out = handle_notice(r, a.schedule, a.mailbox, a.ticket, router=router, host=host)
        elif a.command == "checkpoint":
            out = r.checkpoint(a.schedule, worker=a.worker, projects=dict(a.project))
        elif a.command == "notify":
            out = r.notify(a.job, router, host=host, replay_after_disposition=a.replay_after_disposition)
        elif a.command == "dispose-delivery":
            out = r.dispose_delivery(a.job, disposition=a.disposition, evidence_ref=a.evidence_ref, note=a.note)
        elif a.command == "prepare-move":
            out = r.prepare_move(reason=a.reason, pause_active=not a.keep_active)
        elif a.command == "adopt-move":
            manifest = S.read_input(a.manifest) if a.manifest else None
            out = r.adopt_move(manifest, expected_fenced_generation=a.expected_generation)
        elif a.command == "needs":
            now = r.core.now()
            if a.project:
                r.core.require_main()
                bindings = dict(a.project)
                need(len(a.project) == len(bindings) <= 32, "duplicate-or-excess-projects")
                body = portfolio_view(r.core, list(bindings), bindings, now, a.timezone)
            else:
                body = local_view(r.core, "needs", now, a.timezone)
            out = {"view": "what-needs-me", "body": body}
        else:
            out = getattr(r, a.command)(a.job)
        print(S.canonical({"ok": True, "result": out}))
        return 0
    except (OSError, ValueError, RuntimeError, LookupError, TypeError, sqlite3.Error, S.ScheduleError,
            C.CoordinationError, C._START.Fault) as error:
        print(S.canonical({"ok": False, "error": getattr(error, "code", type(error).__name__), "detail": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
