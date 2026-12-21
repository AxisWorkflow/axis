"""Read-only setup check for one private Gmail route on a quiescent operator snapshot.

Called on request by the serving private Main only. No transport, browser, install,
grant, activation, service start or recovery. A local match never means online.
"""
from copy import deepcopy
import hashlib
import json
import os
import re
import sys
import time
sys.dont_write_bytecode = True


def check_private_main(connect, job, key_file):
    core = connect.api.threads.core
    store = core.Store(job.root, job.args.session, proof=key_file)
    try:
        connect.api.threads.private_reader(store)
        connect.api.need(store.placement_status()["status"] == "active", "renew-placement")
    finally:
        store.io.close()


def inspect_local(connect, job, key_file, original=None):
    api = connect.api
    result = {"status": "held", "online": "unverified", "coverage": "unknown",
              "service": "unverified", "delivery": "unverified", "changes": []}
    def hold(message):
        return dict(result, next=message)

    def participant(session, main):
        if not isinstance(session, str) or not api.routing.MESSAGE.fullmatch(session):
            return None
        store = api.threads.core.Store(job.root, session, proof=key_file if main else None)
        try:
            api.threads.private_reader(store)
            marker = job.root / "_Axis/Agents" / (session + ".md")
            if marker.is_symlink() or not 0 <= time.time() - marker.stat().st_mtime < 3600:
                return None
            lines = store.io.marker_body().splitlines()
            host = [v[6:].strip() for v in lines if v.startswith("host: ")]
            if len(host) != 1 or not host[0] or "openclaw" in host[0].casefold():
                return None
            if main:
                if lines[0] != "Main: session" or store.placement_status()["status"] != "active":
                    return None
                if original is not None or getattr(job.args, "action", "").startswith("repair-"):
                    result["placement"] = store.placement_status()["placement"]["activation"]
                return store.project_id()
            if lines[0].startswith("Assistant: "):
                surface, = [v[9:].strip() for v in lines if v.startswith("surface: ")]
                return surface
        finally:
            store.io.close()

    reason = "Check the current private Main and its placement."
    try:
        if not key_file:
            return hold(reason)
        job.main_lease()
        pid = participant(job.args.session, True)
        if not pid:
            return hold(reason)
        result["main"] = "current"
        reason = "Renew the existing private Assistant at its desk and check admission."
        surface = participant(job.args.assistant, False)
        if not surface:
            return hold(reason)
        result["assistant"] = "current"
        reason = "Check the existing operator location. Do not create another service."
        if job.root == job.service or job.root in job.service.parents or job.service in job.root.parents:
            return hold(reason)
        host = api.Host(job.service)
        reason = "Check the registered project, mailbox and private audience."
        reg = host.registry()
        keys = api.LocalBindings(reg["bindings"])
        alias = job.route
        if (set(reg["projects"]) != {pid} or set(reg["routes"]) != {alias}
                or set(keys.routes) != {alias} or len(keys.accounts) != 1
                or reg["bindings"]["home"] != pid):
            return hold(reason)
        regrow = (json.loads(original["registry.json"]) if original else reg)["projects"][pid]
        route = keys.routes[alias]
        setup = reg["routes"][alias]
        if (regrow["root"] != str(job.root) or regrow["surface"] != surface
                or route["project"] != pid or route["authors"] != [pid]
                or route["audience"] != "private" or route["transport"] != "email"
                or route["senders"] != [route["conversation"]]
                or setup["driver"] != connect.DRIVER or setup.get("plugin") is not None
                or setup["mode"] != "reviewed" or setup.get("project_grants") != 1):
            return hold(reason)
        host.gmail_binding(reg, alias)
        if host.project_owner(reg, route)[0] != "present":
            return hold(reason)
        result.update(destination="this project, private desk", routes=1, mailboxes=1)
        reason = "Verify the approved plugin, matching operator programs and local delivery files."
        actual, checked, mode, settings, target = host.describe(alias)
        if (actual != reg or checked != keys.qualified(route) or checked["effective_audience"] != "owner-only"
                or mode != "reviewed" or not target):
            return hold(reason)
        reason = "Check the stored sign-in reference and pinned file before opening Gmail."
        if settings["session_ref"] != str(job.service/"gmail-session.json"):
            return hold(reason)
        web = connect.connectors.connector_module(connect.HERE).gmail_web()
        web.session(settings)
        result["session_file"] = "matches settings"
        result["operator"] = "local route checked"
        reason = "Reconcile the stored setup record with the registration."
        saved = "connect." + alias + ".json"
        state = {}
        if os.path.lexists(job.service/saved):
            state = json.loads(original[saved]) if original else api.read_private(job.service, saved)
            expected = dict(root=str(job.root), project=pid, surface=surface, main=regrow["main"],
                            assistant=regrow["axel"], account=route["account"], peer=route["conversation"])
            if (state["schema"] != connect.SCHEMA or state["route"] != alias
                    or state["done"].get("project") != expected
                    or state["options"].get("assistant") != regrow["axel"]):
                return hold(reason)
        if "replying" in state and "sent" not in state:
            return hold("Reconcile the uncertain reply against Sent. Do not send again.")
        if any(k in state for k in ("approved_service","service_applied","monitor_pin")):
            return hold("Check the existing service and any pending work before continuing.")
        if os.path.lexists(job.service/"gmail-monitor.sqlite"):
            return hold("Check the existing monitor position and delivery history privately.")
        result["position"] = "no saved monitor file"
        changes = [name for name, field, expected in (("Main","main",job.args.session),
                   ("Assistant","axel",job.args.assistant)) if regrow[field] != expected]
        if changes:
            if any(k in state for k in ("prepared","sent","answered")):
                return hold("Reconcile the existing verification exchange before replacing a session.")
            result["changes"] = changes
            if getattr(job.args, "action", "").startswith("repair-"):
                result.update(binding=target, repairable=True)
            return hold("Preview only the listed session changes after checking old sessions and pending work.")
        reason = "Check the existing grants and route review privately."
        grants = host.operation_grants(reg, route, pid)
        missing = [op for op in connect.OPERATIONS if op not in grants]
        result["missing_permissions"] = missing
        if missing:
            return hold("Confirm sign-in separately, then ask the owner for the missing permissions.")
        if "sent" in state and "answered" not in state:
            return hold("Verify the existing reply and the owner answer in the same thread.")
        if "prepared" in state and "answered" not in state:
            if job.now() >= state["prepared"]["expires_epoch"]:
                return hold("The challenge expired. Check for any prior reply before requesting a replacement.")
            return hold("Check the existing challenge and expiry before continuing.")
        if host.status(alias).get("status") != "qualified":
            return hold("Verify the owner round trip and review. Do not start the service.")
        return dict(result, status="locally qualified", next="Check the service preview and reconcile delivery history.")
    except Exception:
        # No library exception, session, path, peer, mailbox or token in the report.
        return hold(reason)




def require(value, reason):
    if not value:
        raise ValueError(reason)

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def prepare(reg, state, facts, proof, expected=None):
    require(proof.get("quiescent") is True and proof.get("effects_resolved") is True, "reconcile-first")
    require(proof.get("admitted") is True and proof.get("activation") and proof.get("identity")
            and proof.get("private") is True and proof.get("previous_retired") is True, "admission-required")
    pid, route = facts["project"], proof["route"]
    require(reg["schema"]=="axis.axel-host/v1" and set(reg["projects"])=={pid}
            and set(reg["routes"])=={route}, "operator-review")
    setup=reg["routes"][route]
    require(setup["mode"]=="reviewed" and setup["service"]=="local-operator"
            and setup["driver"]=="gmail-web/v1" and type(setup.get("project_grants")) is int
            and setup["project_grants"]==1,"route-held")
    b=reg["bindings"]
    require(b["mode"]=="local-operator" and b["home"]==pid and len(b["routes"])==1
            and b["accounts"]==[dict(transport="email",account=facts["account"],dedicated=True)],"mailbox-mismatch")
    row=b["routes"][0]
    require(row["route"]==route and row["project"]==pid and row["authors"]==[pid]
            and row["audience"]=="private" and row["transport"]=="email"
            and row["conversation"]==facts["peer"] and row["senders"]==[facts["peer"]]
            and row["qualified"] is True and row["account"]==facts["account"],"binding-mismatch")
    old=reg["projects"][pid]
    desired=dict(root=facts["root"], main=facts["main"], axel=facts["assistant"], surface=facts["surface"])
    require(set(old)==set(desired) and desired["root"]==old["root"] and desired["surface"]==old["surface"]
            and desired["main"]!=desired["axel"] and old["main"]!=old["axel"]
            and desired["axel"]!=old["main"] and desired["main"]!=old["axel"],"project-mismatch")
    after, progress=deepcopy(reg),deepcopy(state)
    after["projects"][pid]=desired
    if progress is not None:
        require(progress["schema"]=="axis.axel-gmail-connect/v1" and progress["route"]==route,"state-mismatch")
        recorded=progress["done"]["project"]
        require(set(recorded)==set(facts) and {**recorded,"main":facts["main"],"assistant":facts["assistant"]}==facts
                and recorded["main"]==old["main"] and recorded["assistant"]==old["axel"]
                and progress["options"]["assistant"]==old["axel"],"conflicting-progress")
        require(not any(k in progress for k in ("prepared","sent","replying","answered","approved_service",
                                                "service_applied","monitor_pin"))
                and not set(progress["done"]).intersection(("challenge","answer","review","openclaw","monitor")),
                "reconcile-first")
        progress["done"]["project"]=dict(facts)
        progress["options"]["assistant"]=desired["axel"]
    ticket=digest(["receiver-session-preview/v1",reg,state,facts,proof])
    require(expected is None or ticket==expected,"stale-preview")
    return ticket,after,progress


def snapshot(api, job):
    """Pin intact, dormant service files. Refuse any unexamined queue, journal or service."""
    import sqlite3
    import stat
    from contextlib import closing

    root, alias = job.service, job.route
    names = {"registry.json", "settings." + alias + ".json", "gmail-session.json",
             "connect." + alias + ".json", "gmail-pilot.sqlite", "gmail-web.lock", "connector-ledger"}
    api.need(all(p.name in names or re.fullmatch(r"(?:before-session-recovery-337|registry-before-[0-9a-f]{64})\.json",
                                               p.name) for p in root.iterdir()), "other-service-state-review")
    ledger = root / "connector-ledger"
    api.private_directory(ledger)
    api.need({p.name for p in ledger.iterdir()} == {"axel-routing.sqlite3", "axel-local-handoff.sqlite3"},
             "reconcile-delivery-history")
    result = {}
    for path in [p for p in root.iterdir() if p != ledger] + list(ledger.iterdir()):
        info = path.lstat()
        api.need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid()
                 and not info.st_mode & 0o022, "unsafe-operator-file")
        if path.parent == ledger or path.name == "gmail-pilot.sqlite":
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if path.parent == ledger:
                    api.need(tables == {"host_identity"} and db.execute(
                        "SELECT count(*) FROM host_identity").fetchone() == (1,), "reconcile-delivery-history")
                else:
                    api.need(tables == {"trials"} and not db.execute(
                        "SELECT 1 FROM trials WHERE route IS NOT ? OR state IS NOT 'prepared' OR parent IS NOT NULL "
                        "OR reply IS NOT NULL OR challenge_id IS NOT NULL OR typeof(expires)!='integer' "
                        "OR expires>=? LIMIT 1", (alias, job.now())).fetchone(), "reconcile-pilot-first")
        result[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def repair(connect, job, key_file):
    """One dormant, private receiver. Inspect again under the exclusive lock before replacing anything."""
    from contextlib import ExitStack
    import fcntl
    import tempfile

    api, root, alias = connect.api, job.service, job.route
    private = api.private_directory(root)
    api.need(private.resolve() == root and job.root != root and job.root not in root.parents
             and root not in job.root.parents, "service-directory-inside-project")
    apply = job.args.action == "repair-apply"
    if apply:
        api.need(job.args.confirmed_idle and re.fullmatch(r"[0-9a-f]{64}", job.args.value or ""),
                 "confirm-owner-and-idle")
    with ExitStack() as stack:
        for path in [root, root / "gmail-web.lock"]:
            if path != root and not os.path.lexists(path):
                continue
            api.need(path == root or path.is_file() and not path.is_symlink(), "unsafe-operator-lock")
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            stack.callback(os.close, fd)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fd = os.open(root, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
        stack.callback(os.close, fd)
        state_name = "connect." + alias + ".json"
        backup = root.parent / (root.name + ".recovery-" + job.args.value) if apply else None
        def facts(original=None):
            result = inspect_local(connect, job, key_file, original)
            api.need(result.get("changes") and result.get("repairable") is True, "review-connection-first")
            seen = snapshot(api, job)
            api.need(not original or ("registry.json" in original and (state_name in original) == (state_name in seen)),
                     "repair-inputs-changed")
            if original:
                seen.update({n:hashlib.sha256(raw).hexdigest() for n,raw in original.items()})
            reg = json.loads(original["registry.json"]) if original else api.Host(root).registry()
            meta = job.project(inspect=True)
            pid = meta["project"]
            prior = reg["projects"][pid]
            for name in ("main", "axel"):
                sid = prior[name]
                api.need(api.routing.MESSAGE.fullmatch(sid), "bad-prior-session")
                if sid not in (meta["main"], meta["assistant"]):
                    api.need(not os.path.lexists(job.root / "_Axis/Agents" / (sid + ".md")), "previous-session-present")
            state = None
            if state_name in seen:
                state = json.loads(original[state_name]) if original else api.read_private(root, state_name)
            proof = dict(route=alias, quiescent=True, effects_resolved=True, admitted=True, private=True,
                         activation=result["placement"], identity=result["binding"], previous_retired=True, files=seen)
            return prepare(reg, state, meta, proof), seen, result["changes"]
        # A resumed apply uses its private backup to identify an interrupted pair of writes.
        def read_files(names):
            for n in names:
                api.read_private(root, n)
            return {n: (root / n).read_bytes() for n in names}

        def replace(name, raw):
            with tempfile.NamedTemporaryFile(dir=backup, prefix=".repair-", delete=False) as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.replace(stream.name, root / name)
            finally:
                if os.path.lexists(stream.name):
                    os.unlink(stream.name)
            os.fsync(fd)
            api.need((root / name).read_bytes() == raw, "repair-readback")

        saved = None
        if apply and os.path.lexists(backup):
            api.private_directory(backup)
            saved = api.read_private(backup, "receipt.json")
            api.need(saved["ticket"] == job.args.value and saved["route"] == alias
                     and set(saved["original"]) in ({"registry.json"}, {"registry.json", state_name}),
                     "invalid-repair-record")
        original = {n:bytes.fromhex(v) for n,v in saved["original"].items()} if saved else None
        (ticket, reg, state), seen, names = facts(original)
        if not apply:
            return dict(status="preview", ticket=ticket, changes=names, confirmation="owner and idle service required",
                        mailbox_access=False, monitor=False, backup="private sibling directory")
        api.need(ticket == job.args.value, "stale-preview")
        values = {"registry.json":reg}
        if state is not None:
            values[state_name] = state
        before = original or read_files(values)
        after = {n:(json.dumps(v, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()
                 for n,v in values.items()}
        record = dict(ticket=ticket, route=alias, original={n:before[n].hex() for n in values})
        api.need(len(json.dumps(record,indent=2).encode()) < 130000, "repair-record-too-large")
        if saved is None:
            os.mkdir(backup, 0o700)
            connect.write_private(backup, "receipt.json", record, exclusive=True)
        api.need(api.read_private(backup, "receipt.json") == record, "inspect-repair")
        # On resumption, rederive both destinations and the ticket from the original bytes.
        api.need(facts(before)[0][0] == ticket, "stale-preview")
        current = read_files(values)
        api.need(all(current[n] in (before[n], after[n]) for n in values), "conflicting-registration")
        for n in values:
            if current[n] != after[n]:
                api.need(read_files(values) == current, "registration-changed-during-repair")
                replace(n, after[n])
                current[n] = after[n]
        api.need(read_files(values) == after and facts(before)[0][0] == ticket, "inspect-repair")
        result = inspect_local(connect, job, key_file)
        api.need(result.get("session_file") and not result.get("changes"), "review-recovered-receiver")
        return dict(status="verified", changes=names, monitor=False, mailbox_access=False)
