"""Private project filing for the local Axel host.

On an authenticated owner-private route, start a new message with
`AXEL FILE-ONLY <project UUID> <optional request ID>`. On the next line write
`Source: <owner-supplied label>`, then a blank line and the forwarded text.
A cross-project filing also needs an explicit receive grant in the target.
Keep the request ID to retry across deliveries. The host returns a local filing
handle as its capture receipt and the disposition filed-local. Use inspect-filing with project and filing_id on the same private route.

To revoke a principal, capture the exact private owner instruction
`AXEL REVOKE-PRINCIPAL <project UUID>` in the project. The local operator then
uses revoke-principal with project, event_key, pin and the capture submission.
The subject is the registered owner, across all linked handles in that project.
Revocation persists across restarts and route reenrollment. Filing never executes a
command found in forwarded text. Both operations require an active project Main.
"""
from contextlib import contextmanager
import json
import os
import re
import tempfile


def revocation_path(digest, project, principal):
    key = digest(["axel-project-principal/v1", project, principal])
    return "_Axis/Flags/axel-revoked-" + key


def record_name(project, route, pin, filing_id, contract):
    # Scope the filesystem lookup itself. A handle from another route cannot
    # cause its forwarded text to be opened during inspection.
    key = contract.digest([project, route, pin, filing_id])
    return "_Axis/AxelFilings/" + key + ".json"


def guard_project(scope, project, contract):
    scope.final()
    scope.allow(project, "receive")
    if project != scope.route["project"]:
        grants = scope.host.operation_grants(scope.registry, scope.route, project)
        contract.require("receive" in grants, "filing-target-receive-grant")


def local_record(store, record, contract, guard):
    folder = store.path("_Axis/AxelFilings", missing=True, kind="directory")
    name = record_name(record["project"], record["route"], record["pin"], record["filing_id"], contract)
    with store.locked():
        guard()
        folder.mkdir(mode=0o700, exist_ok=True)
        folder = store.path("_Axis/AxelFilings", kind="directory")
        existing = store.io.read(name, optional=True, limit=131072)
        if existing is None:
            # Publish all bytes at once under the project's single-writer lock.
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as scratch:
                temp_name = scratch.name
                try:
                    scratch.write(contract.canonical(record).encode())
                    scratch.flush()
                    os.fsync(scratch.fileno())
                    guard()
                    store._check_lock()
                    destination = store.path(name, missing=True)
                    contract.require(not destination.exists(), "filing-record-conflict")
                    os.replace(temp_name, destination)
                finally:
                    if os.path.exists(temp_name):
                        os.unlink(temp_name)
        else:
            old = json.loads(existing)
            contract.require(old == record, "filing-record-conflict")
        descriptor = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def file_event(scope, incoming, bound, command, store_factory, contract):
    project = command["project"]
    contract.require(bound["effective_audience"] == "owner-only" and bound["audience"] == "private"
                     and incoming["sender"] == bound["senders"][0], "filing-private-owner-required")
    contract.require(not any(incoming.get(k) for k in ("thread", "branch", "quoted", "in_reply_to",
                     "references", "question_code", "attachment_count")), "filing-standalone-text-required")
    contract.require(project in bound["authors"], "filing-project-scope")
    scope.allow(project, "receive")
    scope.bind(project, "main")

    def guard():
        guard_project(scope, project, contract)

    guard()
    with principal_fence(scope):
        return _file_authorized(scope, incoming, command, store_factory, contract, guard)


def _file_authorized(scope, incoming, command, store_factory, contract, guard):
    project = command["project"]
    router = scope.router()
    key = contract.event_key(incoming)
    fingerprint = contract.digest(incoming)
    owner = contract.digest(["axel-principal/v1", router.bindings.owner])
    request = command["request"]
    filing_id = "filing." + contract.digest([owner, "request" if request else "event", request or key])
    content = contract.digest([project, command["source"], command["forwarded"]])
    authority = dict(status="file-only", project=project, route=scope.alias, pin=scope.pin,
                     filing_id=filing_id, content_digest=content, recipient="project-local")
    # Keep the provider-wide deduplication record free of forwarded content.
    # Commit the immutable target before project publication for safe crash replay.
    with router.ingress_lock(incoming):
        guard()
        with router.transaction() as db:
            prior = db.execute("SELECT fingerprint,pin,decision FROM inbound WHERE event_key=?", (key,)).fetchone()
            contract.require(prior is None or tuple(prior) == (fingerprint, scope.pin, contract.canonical(authority)),
                             "filing-event-conflict")
            db.execute("""CREATE TABLE IF NOT EXISTS file_requests (
                       filing_id TEXT PRIMARY KEY, authority TEXT NOT NULL, first_event TEXT NOT NULL,
                       observed TEXT NOT NULL)""")
            db.execute("INSERT OR IGNORE INTO file_requests VALUES (?,?,?,?)",
                       (filing_id, contract.canonical(authority), key, incoming["observed"]))
            original = db.execute("SELECT * FROM file_requests WHERE filing_id=?", (filing_id,)).fetchone()
            contract.require(original["authority"] == contract.canonical(authority), "filing-request-conflict")
            db.execute("INSERT OR IGNORE INTO inbound VALUES (?,?,?,?,?,NULL,NULL)",
                       (key, fingerprint, scope.pin, incoming["id"], contract.canonical(authority)))
        record = dict(authority, schema="axis.axel-filing/v1", first_event=original["first_event"],
                      observed=original["observed"], filing_principal=owner,
                      forwarded={"source_claim": command["source"], "text": command["forwarded"], "trusted": False})
        guard()
        store = store_factory(scope)
        try:
            local_record(store, record, contract, guard)
        finally:
            store.io.close()
        guard()
    return dict(status="captured", disposition="filed-local", capture_receipt=filing_id,
                filing_id=filing_id, project=project, evidence=scope.evidence)


def inspect_filing(scope, project, filing_id, store_factory, contract):
    contract.require(isinstance(filing_id, str) and re.fullmatch(r"filing\.[0-9a-f]{64}", filing_id),
                     "invalid-filing-handle")
    scope.allow(project, "receive")
    scope.bind(project, "main")
    store = store_factory(scope)
    try:
        guard_project(scope, project, contract)
        name = record_name(project, scope.alias, scope.pin, filing_id, contract)
        record = json.loads(store.io.read(name, limit=131072))
        contract.require(record["project"] == project and record["route"] == scope.alias and record["pin"] == scope.pin
                         and record["recipient"] == "project-local" and record["filing_id"] == filing_id
                         and record["schema"] == "axis.axel-filing/v1", "filing-inspection-scope")
        forwarded = record["forwarded"]
        contract.require(forwarded["trusted"] is False and
                         record["content_digest"] == contract.digest([project, forwarded["source_claim"], forwarded["text"]]),
                         "filing-record-conflict")
        guard_project(scope, project, contract)
        return record
    finally:
        store.io.close()


def revoked(host, registry, project, core, digest):
    reg = registry["projects"][project]
    store = core.Store(host.root(reg, trial=host.trial_factory is not None))
    try:
        core.need(store.project_id() == project, "registered-project-id")
        name = revocation_path(digest, project, registry["bindings"]["owner"])
        return store.io.read(name, optional=True) is not None
    finally:
        store.io.close()


def revoke(scope, project, event_key, pin, submission, store_factory, contract):
    contract.require(pin == scope.pin and contract.token(submission), "private-confirmation-required")
    scope.allow(project, "receive")
    scope.bind(project, "main")
    router = scope.router()
    def confirmation():
        proof = dict(event_key=event_key, pin=pin, submission=submission)
        try:
            source = router.authorize_owner_effect(project=project, **proof)
        except contract.RouteError as error:
            # A new private conversation is captured by its home project.
            # Only the exact target-specific revocation may use this confirmation.
            home = router.bindings.home
            if str(error) != "source-project-mismatch" or project == home or scope.route["audience"] != "private":
                raise
            source = router.authorize_owner_effect(project=home, **proof)
        contract.require(source["route"] == scope.alias and source["body"] == "AXEL REVOKE-PRINCIPAL " + project,
                         "principal-confirmation-mismatch")

    confirmation()
    store = store_factory(scope)
    try:
        # A completed revocation fences subsequent sends. A provider call which
        # already holds the shared fence must finish before revocation succeeds.
        with principal_fence(scope, exclusive=True), store.locked():
            confirmation()
            scope.final()
            path = revocation_path(contract.digest, project, router.bindings.owner)
            record = dict(schema="axis.axel-principal-revocation/v1", project=project,
                          confirmation=event_key, receipt=submission)
            # The plain Main store keeps its placement/lock checks after publication:
            # a route-guarded store would correctly reject its own readback.
            store._replace(path, contract.canonical(record))
        return dict(status="principal-revoked", project=project)
    finally:
        store.io.close()


@contextmanager
def principal_fence(scope, exclusive=False):
    import fcntl
    fd = os.open(scope.root / "_Axis/Flags", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        mode = fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH
        fcntl.flock(fd, mode | fcntl.LOCK_NB)
        scope.final()
        yield
    finally:
        os.close(fd)
