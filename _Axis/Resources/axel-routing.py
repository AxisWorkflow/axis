"""Offline Axel routing and delivery ledger. Run --help for the fixture CLI.

The trusted adapter service owns the state directory and exact routing configuration.
No project session receives raw provider envelope data or cross-project database access.
A successful offline exercise does not qualify any live provider, listener or session.
"""

import argparse
import importlib.util
import hashlib
import hmac
import json
import re
import sqlite3
import sys
import uuid
from contextlib import closing, contextmanager
from pathlib import Path


def _sibling(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


contract = _sibling("axel-routing-contract")
RouteError = contract.RouteError
canonical, digest, require = contract.canonical, contract.digest, contract.require
timestamp, token, words = contract.timestamp, contract.token, contract.words

ALIAS = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
MESSAGE = re.compile(r"\d{4}(?:\.\d{2}){5}\.\d{3}Z\Z")
STATES = ("prepared", "uncertain", "provider-accepted", "delivered", "acknowledged")
EVIDENCE = "offline-fixture"
GROUP_CONTEXT = ("container", "effective_audience", "audience_version", "audience_proof", "reader_digest")


def project_id(value):
    try:
        require(isinstance(value, str) and str(uuid.UUID(value)) == value, "project-id")
    except ValueError:
        raise RouteError("project-id") from None
    return value


def anchor(value):
    require(isinstance(value, str) and value.count("/") == 1, "thread-reference")
    project, message = value.split("/")
    project_id(project)
    require(MESSAGE.fullmatch(message), "thread-reference")
    return value


def exact_list(values):
    return (isinstance(values, list) and 0 < len(values) <= 128 and all(token(v) for v in values)
            and len(set(values)) == len(values))


class Bindings:
    mode = EVIDENCE
    provider = None

    def __init__(self, config):
        require(isinstance(config, dict) and config.get("mode") == self.mode, "live-route-unqualified")
        require(config.keys() == {"mode", "home", "owner", "accounts", "routes"}, "binding-fields")
        self.home = project_id(config["home"])
        self.owner = config["owner"]
        require(token(self.owner), "owner-binding")
        require(isinstance(config["accounts"], list) and isinstance(config["routes"], list), "bindings")
        self.accounts = {}
        for account in config["accounts"]:
            require(isinstance(account, dict) and account.keys() == {"transport", "account", "dedicated"}, "account-fields")
            require(token(account["transport"]) and account["transport"] in {"whatsapp", "sms", "email"} and token(account["account"]), "account-binding")
            key = account["transport"], account["account"]
            require(key not in self.accounts and type(account["dedicated"]) is bool, "account-binding")
            self.accounts[key] = account["dedicated"]
        self.routes, self.by_peer = {}, {}
        owner_peers = {}
        for raw in config["routes"]:
            fields = {"route", "transport", "account", "conversation", "audience", "project",
                      "senders", "authors", "qualified"}
            require(isinstance(raw, dict) and raw.keys() in (fields, fields | {"group_policy"}), "route-fields")
            r = json.loads(canonical(raw))
            alias = r["route"]
            require(isinstance(alias, str) and ALIAS.fullmatch(alias) and alias not in self.routes, "route-alias")
            require(token(r["transport"]) and token(r["account"]) and token(r["conversation"]), "peer-binding")
            peer = r["transport"], r["account"], r["conversation"]
            require(peer[:2] in self.accounts and peer not in self.by_peer, "peer-binding")
            require(r["audience"] in {"private", "group"} and type(r["qualified"]) is bool, "route-binding")
            project = project_id(r["project"])
            require(exact_list(r["senders"]) and exact_list(r["authors"]), "route-principals")
            require(all(project_id(a) for a in r["authors"]) and project in r["authors"], "route-authors")
            if "group_policy" in r:
                policy = r["group_policy"]
                require(r["audience"] == "group" and isinstance(policy, dict) and policy.keys() ==
                        {"schema", "owner_peer", "axel_peer", "owner_surface", "shared_surface"}
                        and policy["schema"] == "axis.axel-group/v1", "group-policy")
                require(token(policy["owner_peer"]) and token(policy["axel_peer"])
                        and policy["owner_peer"] in r["senders"] and policy["axel_peer"] not in r["senders"],
                        "group-identities")
                require(token(policy["owner_surface"]) and ALIAS.fullmatch(policy["owner_surface"])
                        and (policy["shared_surface"] is None or (token(policy["shared_surface"])
                             and ALIAS.fullmatch(policy["shared_surface"])
                             and policy["shared_surface"] != policy["owner_surface"])), "group-surfaces")
            if r["audience"] == "group":
                require(r["transport"] == "whatsapp" and r["authors"] == [project], "group-binding")
            else:
                require(project == self.home and len(r["senders"]) == 1, "private-home-binding")
            if "group_policy" in r or r["audience"] == "private":
                owner_peer = r["group_policy"]["owner_peer"] if "group_policy" in r else r["senders"][0]
                require(owner_peers.setdefault(peer[:2], owner_peer) == owner_peer, "multiple-private-principals")
            r["senders"].sort()
            r["authors"].sort()
            r["pin"] = digest([self.owner, r, self.accounts[peer[:2]]])
            self.routes[alias] = r
            self.by_peer[peer] = r

    def qualified(self, route):
        require(route is not None, "unbound-route")
        require(self.accounts[(route["transport"], route["account"])], "account-not-dedicated")
        require(route["qualified"], "route-unqualified")
        if "group_policy" in route:
            observe = getattr(self.provider, "group_observation", None)
            grant = getattr(self.provider, "project_grant", None)
            require(callable(observe) and callable(grant) and callable(getattr(self.provider, "send_bound", None))
                    and callable(getattr(self.provider, "check_revocation", None)), "group-provider-unqualified")
            return contract.group_binding(route, observe(route), grant)
        return dict(route, container=route["audience"],
                    effective_audience="owner-only" if route["audience"] == "private" else "shared")

    def check_revocation(self, project, route):
        check = getattr(self.provider, "check_revocation", None)
        if check is not None:
            check(project, route, self.owner)

    def inbound(self, event):
        route = self.by_peer.get((event["transport"], event["account"], event["conversation"]))
        require(route is not None, "unbound-route")
        if event["audience"] == "open":
            # Anyone can write to the assistant. An open message reaches the route's home project as data.
            require(route["audience"] == "private", "sender-or-audience")
        else:
            require(route["audience"] == event["audience"] and event["sender"] in route["senders"], "sender-or-audience")
        self.check_revocation(route["project"], route)
        route = self.qualified(route)
        if "group_policy" in route:
            authenticate = getattr(self.provider, "authenticate_group_event", None)
            require(callable(authenticate), "group-author-unverified")
            authenticate(route, event)
        return route

    def outbound(self, project, alias, audience, pin=None):
        require(token(alias) and token(project), "author-or-audience")
        route = self.routes.get(alias)
        require(route is not None, "unbound-route")
        require(project in route["authors"] and (audience == route["audience"] or (
            audience == "open" and route["audience"] == "private")),
            "author-or-audience")
        self.check_revocation(project, route)
        route = self.qualified(route)
        require(pin is None or pin == route["pin"], "binding-changed")
        return route


class Router:
    binding_type = Bindings
    evidence = EVIDENCE
    evidence_label = "Offline fixture"
    expose_fixture_id = True
    notification_prefix = "fixture."

    def __init__(self, state_dir, config, *, adapter_factory=None):
        self.bindings = self.binding_type(config)
        directory = Path(state_dir)
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = directory / "axel-routing.sqlite3"
        factory = adapter_factory or _sibling("axel-routing-offline").OfflineAdapter
        self.adapter = factory(directory, contract)
        self.bindings.provider = self.adapter
        require(getattr(self.adapter, "evidence", None) == self.evidence and token(getattr(self.adapter, "driver", None)), "adapter-unqualified")
        with self.transaction() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS speaker_key (slot INTEGER PRIMARY KEY, key BLOB NOT NULL);
                INSERT OR IGNORE INTO speaker_key VALUES (1, randomblob(32));
                CREATE TABLE IF NOT EXISTS driver (slot INTEGER PRIMARY KEY, identity TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS outbound (
                    intent TEXT PRIMARY KEY, project TEXT NOT NULL, operation TEXT NOT NULL,
                    packet TEXT NOT NULL, reference TEXT NOT NULL, route TEXT NOT NULL, pin TEXT NOT NULL,
                    thread TEXT, branch TEXT, question INTEGER NOT NULL, answered INTEGER NOT NULL DEFAULT 0,
                    state TEXT NOT NULL, provider_id TEXT, UNIQUE(project, operation));
                CREATE UNIQUE INDEX IF NOT EXISTS exchange_send ON outbound(project,reference);
                CREATE INDEX IF NOT EXISTS reply_quote ON outbound(route, pin, provider_id);
                CREATE INDEX IF NOT EXISTS reply_branch ON outbound(thread, branch);
                CREATE TABLE IF NOT EXISTS observations (
                    intent TEXT NOT NULL, state TEXT NOT NULL, observed TEXT NOT NULL,
                    PRIMARY KEY(intent,state));
                CREATE TABLE IF NOT EXISTS source_logs (
                    event_key TEXT PRIMARY KEY, project TEXT NOT NULL, log TEXT NOT NULL,
                    subject TEXT NOT NULL, UNIQUE(project,log));
                CREATE TABLE IF NOT EXISTS group_sessions (
                    project TEXT NOT NULL, session TEXT NOT NULL, pin TEXT NOT NULL,
                    PRIMARY KEY(project,session));
                CREATE TABLE IF NOT EXISTS clarification_choices (
                    event_key TEXT NOT NULL, intent TEXT NOT NULL, code TEXT NOT NULL,
                    PRIMARY KEY(event_key,intent));
                CREATE INDEX IF NOT EXISTS choice_code ON clarification_choices(code);
                CREATE TABLE IF NOT EXISTS inbound (
                    event_key TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, pin TEXT NOT NULL, provider_id TEXT NOT NULL,
                    decision TEXT NOT NULL, reply_intent TEXT, receipt TEXT);
            """)
            db.execute("INSERT OR IGNORE INTO driver VALUES (1,?)", (self.adapter.driver,))
            require(db.execute("SELECT identity FROM driver WHERE slot=1").fetchone()[0] == self.adapter.driver, "driver-changed")

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            yield db

    @classmethod
    def host_handoff(cls, state_dir, config):
        return cls(state_dir, config, adapter_factory=_sibling("axel-routing-handoff").LocalHandoff)

    def take_handoff(self, project, operation):
        require(self.adapter.driver == "local-handoff/v1", "local-handoff-required")
        with self.transaction() as db:
            row = self._send_row(db, project, operation)
            return self.adapter.take(row["intent"], digest(self._delivery_packet(row)))

    def observe_handoff(self, project, operation, observation):
        require(self.adapter.driver == "local-handoff/v1", "local-handoff-required")
        with self.transaction() as db:
            row = self._send_row(db, project, operation)
            self._current_binding(row)
            self.adapter.observe(row["intent"], observation)
        return self.reconcile(project, operation)

    def route_pin(self, project, route, audience="private"):
        if audience == "owner-only-group":
            return self.owner_group(project, route)["pin"]
        return self.bindings.outbound(project, route, audience)["pin"]

    def owner_group(self, project, route):
        binding = self.bindings.outbound(project, route, "group")
        require(binding.get("effective_audience") == "owner-only" and "audience_version" in binding,
                "owner-group-unqualified")
        return binding

    def route_audience_version(self, project, route):
        return str(self.owner_group(project, route)["audience_version"])

    def fixture_roster(self, route, **proof):
        require(self.adapter.driver == "synthetic-provider/v1", "synthetic-provider-required")
        binding = self.bindings.routes.get(route)
        require(binding and "group_policy" in binding, "group-policy")
        self.adapter.fixture_roster(binding, dict(proof, binding=binding["pin"]))
        return {"evidence": EVIDENCE, "epoch": proof["epoch"]}

    def fixture_author(self, event, epoch):
        require(self.adapter.driver == "synthetic-provider/v1", "synthetic-provider-required")
        event = contract.normalize_event(event)
        route = self.bindings.by_peer.get((event["transport"], event["account"], event["conversation"]))
        require(route and "group_policy" in route and event["audience"] == "group", "group-policy")
        self.adapter.fixture_author(route, event, epoch)
        return {"evidence": EVIDENCE}

    def fixture_revoke(self, project, kind, identity):
        require(self.adapter.driver == "synthetic-provider/v1", "synthetic-provider-required")
        project_id(project)
        require(kind in ("route", "channel", "principal") and token(identity), "revocation-scope")
        if kind == "channel":
            require(identity in ("email", "sms", "whatsapp"), "revocation-channel")
        self.adapter.fixture_revoke(project, kind, identity)
        return {"evidence": EVIDENCE}

    def _admitted_source(self, project, event_key, pin):
        with self.transaction() as db:
            row = db.execute("SELECT decision,pin,receipt FROM inbound WHERE event_key=?", (event_key,)).fetchone()
            require(row is not None and row["pin"] == pin, "owner-source-binding")
            source = json.loads(row["decision"])
        require(source["status"] != "file-only" and (source.get("speaker") == "outside"
                or contract.filing_command(source["body"]) is None), "filing-has-no-effect-authority")
        require(source["project"] == project, "source-project-mismatch")
        route = self.bindings.outbound(project, source["route"], source["audience"], pin)
        self.bindings.outbound(project, source["return_route"], source["audience"], source["return_pin"])
        return route, source, row["receipt"]

    def authorize_owner_effect(self, *, project, event_key, pin, submission=None, effect=None):
        """Resolve the original words from the trusted ledger immediately before private use.

        The executor still validates the exact action, confirmation, mandate and role.
        An imported record or a caller-supplied speaker label cannot establish authority.
        """
        route, source, receipt = self._admitted_source(project, event_key, pin)
        require(submission is None or submission == receipt, "capture-receipt-mismatch")
        require(source["status"] == "routed" and source["speaker"] == "owner", "owner-source-required")
        require(route["effective_audience"] == "owner-only", "private-audience-required")
        # Spending, deleting and sending to others asked by text message wait for confirmation by email or at the desk.
        require(not (effect in contract.SMS_OWNER_EXCLUDES and route["transport"] == "sms"),
                "owner-effect-needs-confirmation")
        return source

    def import_capture(self, *, root, session, project, event_key, pin):
        """Main imports the exact project Submission while its audience grant is current."""
        route, source, receipt = self._admitted_source(project, event_key, pin)
        require(receipt and "group_policy" in route, "verified-group-capture-required")
        threads = _sibling("axel-threads")
        root = self._project_root(root, session=session)
        self._check_group_root(root, route)
        router = self

        class ImportStore(threads.core.Store):
            def guard(self):
                super().guard()
                router._admitted_source(project, event_key, pin)

        store = ImportStore(root, session)
        try:
            store.require_main()
            store.require_placement()
            require(store.project_id() == project, "capture-project")
            with self.transaction() as db:
                log = db.execute("SELECT log,subject FROM source_logs WHERE event_key=? AND project=?",
                                 (event_key, project)).fetchone()
            require(log and receipt.endswith(".md") and MESSAGE.fullmatch(receipt[:-3]), "capture-source-log")
            path = store.path("_Axis/Submissions/" + receipt, missing=True)
            if not path.exists():
                path = store.path("_Axis/Submissions/_received/" + receipt)
            envelope = threads.transport.decode(threads.transport.read_bytes(path))
            fields = capture_input(source, log["subject"], prefix=threads.CAPTURE.encode(),
                                   limit=threads.core.MAX_BODY, retain_clarification=True)
            require(envelope.get("origin_log") == log["log"] and envelope.get("destination") == project
                    and envelope.get("body") == threads.CAPTURE + threads.core.canonical(fields).decode(),
                    "capture-source-mismatch")
            store.guard()
            return threads.transport.import_message(store, receipt)
        finally:
            store.io.close()

    def prepare(self, project, operation, *, route, pin, audience, reference, body,
                thread=None, branch=None, question=False, reply_reference=None, reply_event=None,
                effective_audience=None):
        if audience == "owner-only-group":
            binding = self.owner_group(project, route)
            audience = "group"
        else:
            binding = self.bindings.outbound(project, route, audience)
        require(pin == binding["pin"], "binding-changed")
        if "group_policy" in binding or effective_audience is not None:
            require(binding["effective_audience"] == ("owner-only" if effective_audience is None else effective_audience),
                    "send-disclosure-scope")
        require(token(operation) and len(operation.encode()) <= 160 and token(reference) and type(question) is bool, "send-fields")
        require(not re.fullmatch(r"filing\.[0-9a-f]{64}", reference), "filing-has-no-return-route")
        words(body)
        require((thread is None) == (branch is None), "incomplete-thread-branch")
        if thread is not None:
            anchor(thread)
            anchor(branch)
        if reply_reference is not None:
            anchor(reply_reference)
        require(reply_event is None or (reply_reference and isinstance(reply_event, str)
                and re.fullmatch(r"[0-9a-f]{64}", reply_event)), "reply-event-reference")
        if question:
            require(thread and MESSAGE.fullmatch(reference), "question-requires-local-message")
        intent = digest([project, operation])
        packet = dict(project=project, operation=operation, route=route, pin=pin, audience=audience,
                      reference=reference, body=body, thread=thread, branch=branch, question=question)
        if "group_policy" in binding:
            packet.update({k: binding[k] for k in GROUP_CONTEXT})
        with self.transaction() as db:
            packet["reply_reference"] = reply_reference
            packet["reply_event"] = reply_event
            self._check_send_source(db, packet)
            old = db.execute("SELECT packet FROM outbound WHERE intent=?", (intent,)).fetchone()
            if old:
                stored = json.loads(old["packet"])
                stored.pop("native_reply")
                require(stored == packet, "send-content-conflict")
            else:
                packet["native_reply"] = self._native_reply(db, binding, project, reply_reference, reply_event)
                serialized = canonical(packet)
                prior_ref = db.execute("SELECT 1 FROM outbound WHERE project=? AND reference=?",
                                       (project, reference)).fetchone()
                require(prior_ref is None, "reference-already-prepared")
                db.execute("""INSERT INTO outbound
                    (intent,project,operation,packet,reference,route,pin,thread,branch,question,state)
                    VALUES (?,?,?,?,?,?,?,?,?,?, 'prepared')""",
                    (intent, project, operation, serialized, reference, route, pin, thread, branch, question))
                self._observe(db, intent, "prepared", timestamp())
        return self.inspect(project, operation)

    def _check_send_source(self, db, packet):
        event_key = packet.get("reply_event")
        if event_key is None:
            return
        row = db.execute("SELECT decision,receipt,pin FROM inbound WHERE event_key=?", (event_key,)).fetchone()
        require(row is not None, "capture-binding-unavailable")
        source = json.loads(row["decision"])
        require(source["status"] != "file-only" and contract.filing_command(source["body"]) is None,
                "filing-has-no-return-route")
        require(row["receipt"] and source["project"] == packet["project"]
                and source["return_route"] == packet["route"] and source["return_pin"] == packet["pin"],
                "reply-event-binding")
        self.bindings.outbound(source["project"], source["route"], source["audience"], row["pin"])
        if source["status"] == "clarify":
            # A single SMS clarification may preview several projects' questions.
            choices = db.execute("""SELECT project,route,pin FROM clarification_choices JOIN outbound USING(intent)
                                    WHERE event_key=?""", (event_key,))
            for choice in choices:
                self.bindings.outbound(choice["project"], choice["route"], "private", choice["pin"])

    def _native_reply(self, db, binding, project, reference, event_key):
        if reference is None or binding["transport"] == "sms":
            return None
        provider = None
        if event_key:
            event = db.execute("SELECT * FROM inbound WHERE event_key=?", (event_key,)).fetchone()
            require(event is not None and event["receipt"] is not None, "capture-binding-unavailable")
            observed = json.loads(event["decision"])
            require(observed["project"] == project and observed["status"] == "routed", "reply-event-project")
            if "group_policy" in binding or "audience_version" in observed:
                require(event["pin"] == binding["pin"], "reply-event-binding")
            if event["pin"] == binding["pin"]:
                provider = event["provider_id"]
            elif event["reply_intent"]:
                # A linked private reply came from a different transport. Only the original question
                # on the pinned return route can provide a native reference on this transport.
                source = db.execute("SELECT provider_id FROM outbound WHERE intent=? AND pin=? AND project=?",
                                    (event["reply_intent"], binding["pin"], project)).fetchone()
                provider = source[0] if source else None
        elif reference.startswith(project + "/"):
            source = db.execute("SELECT provider_id FROM outbound WHERE project=? AND reference=? AND pin=?",
                                (project, reference.split("/")[1], binding["pin"])).fetchone()
            provider = source[0] if source else None
        if provider:
            name = "in_reply_to" if binding["transport"] == "email" else "quoted"
            return {name: provider}
        return None

    @staticmethod
    def _observe(db, intent, state, observed):
        db.execute("INSERT OR IGNORE INTO observations VALUES (?,?,?)", (intent, state, observed))

    def _send_row(self, db, project, operation):
        row = db.execute("SELECT * FROM outbound WHERE project=? AND operation=?", (project, operation)).fetchone()
        require(row is not None, "unknown-send")
        return row

    def inbound_source(self, event_key):
        """The retained decision and provider message ID of one admitted event, or (None, None)."""
        with self.transaction() as db:
            row = db.execute("SELECT decision, provider_id FROM inbound WHERE event_key=?", (event_key,)).fetchone()
        return (json.loads(row["decision"]), row["provider_id"]) if row else (None, None)

    def inspect(self, project, operation):
        with self.transaction() as db:
            row = self._send_row(db, project, operation)
            self._current_binding(row)
            packet = json.loads(row["packet"])
            history = [dict(x) for x in db.execute(
                "SELECT state,observed FROM observations WHERE intent=? ORDER BY rowid", (row["intent"],))]
            result = {k: packet[k] for k in ("project", "operation", "reference", "route", "audience", "thread", "branch")}
            result.update({k: packet[k] for k in GROUP_CONTEXT if k in packet})
            result.update(state=row["state"], evidence=self.evidence, history=history)
            if self.expose_fixture_id:
                result["fixture_provider_id"] = row["provider_id"]
            return result

    def _current_binding(self, row):
        packet = json.loads(row["packet"])
        route = self.bindings.outbound(packet["project"], packet["route"], packet["audience"], packet["pin"])
        if packet.get("reply_event") is not None:
            with closing(sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                db.row_factory = sqlite3.Row
                self._check_send_source(db, packet)
        return route

    def deliver(self, project, operation):
        with self.transaction() as db:
            row = self._send_row(db, project, operation)
            self._current_binding(row)
            attempt = row["state"] == "prepared"
            if attempt:
                # Commit before crossing the transport boundary, including when the process dies.
                db.execute("UPDATE outbound SET state='uncertain' WHERE intent=?", (row["intent"],))
                self._observe(db, row["intent"], "uncertain", timestamp())
        if attempt:
            packet = self._delivery_packet(row)
            send_bound = getattr(self.adapter, "send_bound", None)
            if callable(send_bound):
                send_bound(row["intent"], packet, self.bindings.routes[row["route"]], self.bindings.owner)
            else:
                require("audience_version" not in packet, "audience-bound-send-required")
                self.adapter.send(row["intent"], packet)
        return self.reconcile(project, operation)

    def _delivery_packet(self, row):
        route = self._current_binding(row)
        destination = {k: route[k] for k in ("transport", "account", "conversation")}
        if route["audience"] == "private":
            destination["owner_peer"] = route["senders"][0]
        packet = json.loads(row["packet"])
        packet.pop("reply_event", None)
        return dict(packet, destination=destination)

    def reconcile(self, project, operation):
        with self.transaction() as db:
            row = self._send_row(db, project, operation)
            self._current_binding(row)
            observation = self.adapter.lookup(row["intent"])
            if observation:
                require(isinstance(observation, dict) and observation.get("intent") == row["intent"]
                        and observation.get("packet_digest") == digest(self._delivery_packet(row))
                        and token(observation.get("provider_id")), "receipt-identity")
                contract.observation_time(observation.get("observed"))
                state = observation["state"]
                require(state in STATES[2:] and row["state"] != "prepared", "unexpected-receipt")
                require(row["provider_id"] in (None, observation["provider_id"]), "receipt-identity")
                other = db.execute("""SELECT 1 FROM outbound WHERE pin=? AND provider_id=? AND intent!=?""",
                                   (row["pin"], observation["provider_id"], row["intent"])).fetchone()
                require(other is None, "provider-id-already-bound")
                if STATES.index(state) >= STATES.index(row["state"]):
                    db.execute("UPDATE outbound SET state=?,provider_id=? WHERE intent=?",
                               (state, observation["provider_id"], row["intent"]))
                    self._observe(db, row["intent"], state, observation["observed"])
        return self.inspect(project, operation)

    def _fixture_project(self, root, route=None, session=None):
        project = Path(root).resolve(strict=True)
        # Offline test receipts must never be imported into ordinary projects by this adapter.
        parent = self.path.parent.resolve() / "projects"
        require(not parent.is_symlink(), "disposable-project-required")
        marker = project / ".axel-offline-fixture"
        require(parent in project.parents and marker.is_file() and not marker.is_symlink(), "disposable-project-required")
        with marker.open(encoding="utf-8") as stream:
            fixture = read_json(stream)
        require(isinstance(fixture, dict) and fixture.keys() == {"schema", "sessions"}
                and fixture["schema"] == "axis.axel-offline-project/v1" and isinstance(fixture["sessions"], dict),
                "disposable-project-required")
        if route:
            sessions = fixture["sessions"]
            bound = sessions.get(route["route"])
            if "group_policy" in route:
                require(project == parent / route["project"] and isinstance(bound, dict)
                        and bound == {"pin": route["pin"], "session": session}, "group-session-binding")
                with self.transaction() as db:
                    db.execute("INSERT OR IGNORE INTO group_sessions VALUES (?,?,?)",
                               (route["project"], session, route["pin"]))
                    prior = db.execute("SELECT pin FROM group_sessions WHERE project=? AND session=?",
                                       (route["project"], session)).fetchone()
                    require(prior[0] == route["pin"], "group-session-epoch-changed")
            else:
                require(bound == session, "capture-session-binding")
            for alias, bound_session in sessions.items():
                if isinstance(bound_session, dict):
                    bound_session = bound_session.get("session")
                if alias != route["route"] and bound_session == session:
                    other = self.bindings.routes.get(alias)
                    require(other and other["audience"] == route["audience"] == "private", "shared-session-audience")
        return project

    def _project_root(self, root, route=None, session=None):
        return self._fixture_project(root, route, session)

    def _capture_store(self, threads, root, route, session):
        return threads.core.Store(self._project_root(root, route, session), session)

    def _check_group_root(self, root, binding):
        if "group_policy" in binding and self.adapter.driver == "synthetic-provider/v1":
            require(Path(root).resolve() == self.adapter.projects / binding["project"], "group-project-root")

    def _send_binding(self, project, pin, audience, root):
        # Main supplies the immutable pin before its Message history can be opened.
        for raw in self.bindings.routes.values():
            if raw["audience"] == audience and project in raw["authors"]:
                try:
                    bound = self.bindings.outbound(project, raw["route"], audience, pin)
                except (ValueError, OSError):
                    continue
                self._check_group_root(root, bound)
                return bound
        raise RouteError("authored-return-binding")

    def private_history(self, *, root, session, project, event_key, pin, **page):
        """Project Main can read a private report for this original, still-authorized request."""
        source = self.authorize_owner_effect(project=project, event_key=event_key, pin=pin)
        threads = _sibling("axel-threads")
        root = self._project_root(root, session=session)
        self._check_group_root(root, self.bindings.routes[source["route"]])
        store = threads.core.Store(root, session)
        try:
            store.require_main()
            store.require_placement()
            require(store.project_id() == project, "private-history-project")
            self.authorize_owner_effect(project=project, event_key=event_key, pin=pin)
            report = threads.inspect(store, **page)
            self.authorize_owner_effect(project=project, event_key=event_key, pin=pin)
            return report
        finally:
            store.io.close()

    def receive_project(self, event, *, root, session, log, subject, retain_clarification=False):
        """Capture through a host-selected scoped project and the existing Axel Submission entry point."""
        threads = _sibling("axel-threads")
        route = self.bindings.inbound(contract.normalize_event(event))
        store = self._capture_store(threads, root, route, session)
        try:
            store.guard()
            project = store.project_id()
            # Project and session come from host enrollment. A versioned group also
            # needs the role and logical surface selected by the current audience proof.
            marker = store.io.marker_body().splitlines()[0]
            expected = ("Group Agent: ",) if route["audience"] == "group" else ("Assistant: ", "Axel: ")
            if "group_policy" in route:
                lines = store.io.marker_body().splitlines()
                require(project == route["project"] and
                        [s for s in lines if s.startswith("surface: ")] == ["surface: " + route["surface"]]
                        and [s for s in lines if s.startswith("axel-group-pin:")] == ["axel-group-pin: " + route["pin"]],
                        "group-session-surface")
                expected = ("Assistant: ", "Axel: ") if route["effective_audience"] == "owner-only" else ("Group Agent: ",)
            require(marker.startswith(expected), "capture-session-audience")
            decision = self.receive(event)
            if "group_policy" in route:
                require(decision["return_pin"] == route["pin"], "binding-changed")
            require(decision["project"] == project, "capture-project")
            with self.transaction() as db:
                owner = db.execute("SELECT event_key FROM source_logs WHERE project=? AND log=?",
                                   (project, log)).fetchone()
                require(owner is None or owner[0] == decision["event_key"], "capture-log-conflict")
            if decision["status"] == "clarify" and not retain_clarification:
                return decision
            fields = capture_input(decision, subject, prefix=threads.CAPTURE.encode(), limit=threads.core.MAX_BODY,
                                   retain_clarification=retain_clarification)
            threads.capture_fields(fields)
            threads.core.identity(log)
            with self.transaction() as db:
                key = decision["event_key"]
                db.execute("INSERT OR IGNORE INTO source_logs VALUES (?,?,?,?)", (key, project, log, subject))
                existing = db.execute("SELECT project,log,subject FROM source_logs WHERE event_key=?", (key,)).fetchone()
                require(existing and tuple(existing) == (project, log, subject), "capture-log-conflict")

            def capture(_decision):
                def recheck():
                    bound = self.bindings.inbound(contract.normalize_event(event))
                    require(bound["pin"] == route["pin"], "binding-changed")
                    self._project_root(root, bound, session)

                options = {"recheck_group": recheck} if "group_policy" in route else {}
                proposal = threads.capture(store, log, fields, **options)
                require(proposal["status"] in {"queued", "already-delivered"}, "submission-not-queued")
                return proposal["submission"]

            return self.receive(event, capture, retain_clarification=retain_clarification)
        except threads.FAILURES as exc:
            raise RouteError(getattr(exc, "code", str(exc))) from None
        finally:
            store.io.close()

    def send_project(self, *, root, session, message, operation, pin, audience):
        """Send one local owner-facing Message, then record the fixture outcome in that project."""
        threads = _sibling("axel-threads")
        store = threads.core.Store(self._project_root(root, session=session), session)
        try:
            store.require_main()
            store.require_placement()
            project = store.project_id()
            binding = self._send_binding(project, pin, audience, root)
            store.require_history()
            local = threads.History(store).local
            item = local.get(threads.core.identity(message))
            require(item and not item.get("capture_evidence") and not item.get("destination") and item["source"] == project + "/" + message and item["event"] in {"question", "answer"},
                    "project-authored-message")
            require(item.get("return_pin") == pin and item.get("audience") == audience, "authored-return-binding")
            require(binding["route"] == item["route"], "authored-return-binding")
            if "group_policy" in binding:
                require(not item.get("attachments"), "group-attachment-delivery-unqualified")
            recipient = "owner" if binding["effective_audience"] == "owner-only" else "group"
            require(item["recipient"] == recipient and item["speaker"] in {"main", "axel"}, "outbound-speaker-or-recipient")
            predecessor = item["predecessor"]
            parent = next((exchange for exchange in local.values() if exchange["source"] == predecessor), {})
            self.prepare(project, operation, route=item["route"], audience=audience, pin=pin,
                         effective_audience=binding["effective_audience"],
                         reference=message, body=item["body"], thread=item["thread"],
                         branch=item["branch"], question=item["event"] == "question",
                         reply_reference=predecessor, reply_event=parent.get("event_digest"))
            # Write project evidence before attempting the external effect. A crash retains the
            # authored exchange and preparation; running again reconciles the exact send.
            def record(state):
                self.bindings.outbound(project, item["route"], audience, pin)
                evidence = self.evidence_label + " " + digest([project, operation]) + " / " + state
                return threads.send(store, dict(event="notify", operation=self.notification_prefix + digest([operation, state]),
                                    body=("Offline" if self.evidence == EVIDENCE else self.evidence_label) + " delivery state: " + state, predecessor=message,
                                    state=state, evidence=evidence, speaker="axel", send_key=operation))

            record("prepared")
            store.require_main()
            store.require_placement()
            self.deliver(project, operation)
            # Serialize local projection with reconciliation so concurrent calls cannot record an
            # older observation after a newer one. The idempotent notification has no transport effect.
            with self.transaction() as db:
                state = self._send_row(db, project, operation)["state"]
                notification = record(state)
            return dict(self.inspect(project, operation), notification=notification["id"])
        except threads.FAILURES as exc:
            raise RouteError(getattr(exc, "code", str(exc))) from None
        finally:
            store.io.close()

    def fixture_receipt(self, project, operation, *, state, transport, account, conversation, provider_id, sender=None):
        """Inject a synthetic receipt against its exact provider binding; no live receipt can enter here."""
        require(self.adapter.driver == "synthetic-provider/v1", "synthetic-provider-required")
        with self.transaction() as db:
            row = self._send_row(db, project, operation)
            route = self._current_binding(row)
            require((transport, account, conversation) == (route["transport"], route["account"], route["conversation"]),
                    "receipt-route")
            receipt = self.adapter.lookup(row["intent"])
            require(receipt and receipt["provider_id"] == provider_id, "receipt-message")
            if state == "acknowledged":
                require(route["effective_audience"] == "owner-only" and sender in route["senders"]
                        and ("group_policy" not in route or sender == route["group_policy"]["owner_peer"]),
                        "owner-acknowledgement")
            else:
                require(sender is None, "receipt-sender")
            self.adapter.observe(row["intent"], state)
        return self.reconcile(project, operation)


    def _visible(self, row, incoming, cross_private):
        if row["project"] not in incoming["authors"] or (incoming["container"] == "group"
                and row["route"] != incoming["route"]):
            return False
        try:
            recorded = self.bindings.qualified(self.bindings.routes.get(row["route"]))
            self.bindings.check_revocation(row["project"], recorded)
        except (ValueError, OSError):
            return False
        if recorded["pin"] != row["pin"]:
            return False
        if recorded["pin"] == incoming["pin"]:
            return True
        return (cross_private and recorded["audience"] == incoming["audience"] == "private"
                and row["project"] in incoming["authors"] and recorded["qualified"]
                and self.bindings.accounts[(recorded["transport"], recorded["account"])])

    @staticmethod
    def code_for(event_key, row):
        return digest(["axel-question/v1", event_key, row["project"], row["reference"]])[:16]

    def private_questions(self, db, route):
        return db.execute("""SELECT * FROM outbound WHERE route=? AND pin=? AND question=1 AND answered=0 AND operation NOT LIKE 'clarify.%'
            AND state IN ('provider-accepted','delivered','acknowledged') ORDER BY rowid DESC LIMIT 4""",
            (route["route"], route["pin"])).fetchall()

    def clarification_text(self, db, route, event_key):
        if route["transport"] != "sms":
            return "Which question are you answering? Please reply to the original question or start a separate topic."
        options = []
        for row in self.private_questions(db, route):
            if not self._visible(row, route, cross_private=False):
                continue
            packet = json.loads(row["packet"])
            preview = " ".join(packet["body"].split())[:64]
            code = self.code_for(event_key, row)
            db.execute("INSERT INTO clarification_choices VALUES (?,?,?)", (event_key, row["intent"], code))
            options.append("AXEL-Q " + code + "  " + preview)
        prompt = "Which question do you mean? Put its AXEL-Q code on the first line and your answer below. To start a topic, put AXEL-NEW on the first line."
        return "\n".join([prompt, *options])

    def _resolve(self, db, event, route):
        if event["audience"] == "open":
            return None, "captured"  # Open mail never answers an Axel question or joins an owner thread.
        if "question_code" in event:
            matches = db.execute("""SELECT outbound.* FROM clarification_choices JOIN outbound USING(intent)
                WHERE code=? AND route=? AND pin=? AND question=1
                AND state IN ('provider-accepted','delivered','acknowledged')""",
                (event["question_code"], route["route"], route["pin"])).fetchall()
            return (matches[0], "routed") if len(matches) == 1 else (None, "clarify")
        if event.get("new_topic"):
            return None, "routed"
        # Provider references are local to this account and conversation. Never search a sibling route.
        exact = event.get("quoted") or event.get("in_reply_to")
        ancestry = event.get("references", [])
        ref = exact or (ancestry[-1] if ancestry else None)
        quoted = None
        if ref:
            matches = db.execute("SELECT * FROM outbound WHERE route=? AND pin=? AND provider_id=?",
                                 (route["route"], route["pin"], ref)).fetchall()
            if len(matches) != 1:
                return None, "clarify"
            quoted = matches[0]
        if quoted is not None:
            if quoted["operation"].startswith("clarify."):
                return None, "clarify"
            body = json.loads(quoted["packet"])
            if not (body["thread"] and MESSAGE.fullmatch(body["reference"])):
                return None, "clarify"
            if "thread" in event and (quoted["thread"], quoted["branch"]) != (event["thread"], event["branch"]):
                return None, "clarify"
            return quoted, "routed"
        if "thread" in event:
            anchor(event["thread"])
            anchor(event["branch"])
            candidates = db.execute("""SELECT * FROM outbound WHERE thread=? AND branch=?
                AND question=1 AND state IN ('provider-accepted','delivered','acknowledged')""",
                (event["thread"], event["branch"]))
            visible = [r for r in candidates if self._visible(r, route, cross_private=True)]
            pending = [r for r in visible if not r["answered"]]
            matches = pending or visible
            if len(matches) == 1:
                return matches[0], "routed"
            return None, "clarify"
        pending = db.execute("""SELECT 1 FROM outbound WHERE route=? AND pin=? AND question=1
            AND answered=0 AND state!='prepared' LIMIT 1""", (route["route"], route["pin"])).fetchone()
        if pending:
            return None, "clarify"
        return None, "routed"

    def receive(self, event, capture=None, *, retain_clarification=False):
        """Route a trusted fixture envelope. Capture must idempotently return the same durable local receipt."""
        event = contract.normalize_event(event)
        route = self.bindings.inbound(event)
        require(event["audience"] == "open" or contract.filing_command(event["body"]) is None, "project-filing-host-required")
        key = contract.event_key(event)
        fingerprint = digest(event)
        with self.transaction() as db:
            saved = db.execute("SELECT * FROM inbound WHERE event_key=?", (key,)).fetchone()
            if saved:
                require(saved["fingerprint"] == fingerprint and saved["pin"] == route["pin"], "event-content-conflict")
                decision = json.loads(saved["decision"])
                reply_intent, receipt = saved["reply_intent"], saved["receipt"]
            else:
                target, status = self._resolve(db, event, route)
                original = json.loads(target["packet"]) if target is not None else {}
                reply_intent = target["intent"] if target is not None else None
                receipt = None
                secret = db.execute("SELECT key FROM speaker_key WHERE slot=1").fetchone()[0]
                identity = [event[k] for k in ("transport", "account", "conversation", "sender")]
                speaker_digest = hmac.new(secret, canonical(identity).encode(), hashlib.sha256).hexdigest()
                decision = dict(status=status, event_key=key, speaker_digest=speaker_digest, evidence=self.evidence, route=route["route"],
                                project=original.get("project", route["project"]), audience=route["audience"],
                                body=event["body"], speaker="outside" if event["audience"] == "open"
                                else "owner" if route["audience"] == "private"
                                or event["sender"] == route.get("group_policy", {}).get("owner_peer") else "participant",
                                recipient="axel", observed=event["observed"],
                                predecessor=original.get("reference"), thread=original.get("thread"),
                                branch=original.get("branch"), return_route=original.get("route", route["route"]),
                                return_pin=original.get("pin", route["pin"]), reply_digest=reply_intent)
                if "group_policy" in route:
                    decision.update({k: route[k] for k in GROUP_CONTEXT})
                    decision["private_disclosure"] = route["private_disclosure"]
                if event["audience"] == "open":
                    decision.update(audience="open", authority="data", facts=event["facts"])
                elif event["transport"] == "sms":
                    decision["authority"] = "owner-except:" + ",".join(contract.SMS_OWNER_EXCLUDES)
                if target is not None and "question_code" in event:
                    choice = db.execute("SELECT event_key FROM clarification_choices WHERE intent=? AND code=?",
                                        (target["intent"], event["question_code"])).fetchall()
                    require(len(choice) == 1, "ambiguous-clarification-source")
                    decision["clarification_answer"] = choice[0]["event_key"]
                if event.get("attachment_count"):
                    name = 'offline' if self.evidence == EVIDENCE else 'host'
                    decision["omission"] = f'{event["attachment_count"]} attachment(s) omitted by the {name} adapter.'
                if status == "clarify":
                    decision["question"] = self.clarification_text(db, route, key)
                db.execute("INSERT INTO inbound VALUES (?,?,?,?,?,?,NULL)",
                           (key, fingerprint, route["pin"], event["id"], canonical(decision), reply_intent))
            if decision["status"] == "clarify" and event["transport"] == "sms":
                choices = db.execute("""SELECT outbound.* FROM clarification_choices JOIN outbound USING(intent)
                                        WHERE event_key=?""", (key,))
                require(all(self._visible(choice, route, cross_private=False) for choice in choices),
                        "clarification-source-revoked")
        current = self.bindings.inbound(event)
        require(current["pin"] == route["pin"], "binding-changed")
        if decision["status"] == "clarify" and not retain_clarification:
            return dict(decision, capture_receipt=receipt) if receipt else decision
        self.bindings.outbound(decision["project"], decision["return_route"], decision["audience"], decision["return_pin"])
        if capture is not None and receipt is None:
            # The decision survives a callback crash. A durable receiver must deduplicate by the same event key.
            receipt = capture(dict(decision))
            require(token(receipt), "capture-receipt")
            with self.transaction() as db:
                existing = db.execute("SELECT receipt FROM inbound WHERE event_key=?", (key,)).fetchone()["receipt"]
                require(existing in (None, receipt), "capture-receipt-conflict")
                db.execute("UPDATE inbound SET receipt=? WHERE event_key=?", (receipt, key))
                if reply_intent:
                    db.execute("UPDATE outbound SET answered=1 WHERE intent=?", (reply_intent,))
            self._admitted_source(decision["project"], key, route["pin"])
        if receipt is not None:
            status = "clarify" if decision["status"] == "clarify" else "captured"
            return dict(decision, status=status, capture_receipt=receipt)
        return decision


def capture_input(decision, subject, *, prefix=b"Axis conversation capture v1\n", limit=16 * 1024, retain_clarification=False):
    """Translate an admitted ingress to axel-threads capture. Its source Log is bound independently by the host."""
    clarify = retain_clarification and decision["status"] == "clarify"
    require((decision["status"] in {"captured", "routed"} or clarify) and token(subject), "unresolved-capture")
    if clarify:
        require((decision["audience"] == "private" or decision.get("effective_audience") == "owner-only")
                and all(decision.get(k) is None for k in
                ("predecessor", "thread", "branch", "reply_digest")), "clarification-must-be-unassigned")
    value = {k: decision[k] for k in ("body", "speaker", "speaker_digest", "recipient", "route", "observed", "audience", "return_pin")}
    value.update({k: decision[k] for k in ("authority", "facts") if k in decision})
    value.update({k: decision[k] for k in GROUP_CONTEXT if k in decision})
    value.update(subject=subject, event_digest=decision["event_key"])
    if clarify:
        value.update(subject="Clarification needed", clarification=decision["question"])
    for name in ("predecessor", "reply_digest", "omission", "clarification_answer"):
        if decision.get(name) is not None:
            value[name] = decision[name]
    # The Submission carries an introduction and canonical JSON inside the 3.28 Message body.
    # Keep the exact observed prefix and a verifiable omission whenever the complete envelope will not fit.
    def fits():
        return len(prefix) + len(canonical(value).encode()) <= limit

    if not fits():
        original = value["body"]
        omission = f"Retained text prefix; original text {len(original.encode())} bytes, SHA-256 {hashlib.sha256(original.encode()).hexdigest()}."
        value["omission"] = (value.get("omission", "") + " " + omission).strip()
        low, high = 0, len(original)
        while low < high:
            mid = (low + high + 1) // 2
            value["body"] = original[:mid]
            if fits():
                low = mid
            else:
                high = mid - 1
        value["body"] = original[:low]
        require(value["body"].strip() and fits(), "capture-too-large")
    return value


def unique_fields(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, "duplicate-json-field")
        result[k] = v
    return result


def read_json(stream):
    data = stream.read(131073)
    require(len(data.encode()) <= 131072, "input-size")
    return json.loads(data, object_pairs_hook=unique_fields)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, help="dedicated private fixture state directory")
    parser.add_argument("--config", required=True, help="explicit synthetic offline fixture bindings JSON")
    parser.add_argument("--driver", choices=("simulator", "local-handoff"), default="simulator",
                        help="fixed offline drivers only")
    parser.add_argument("command", choices=("route-pin", "prepare", "deliver", "inspect", "reconcile",
                                            "receive", "receive-project", "send-project", "fixture-receipt", "take-handoff", "observe-handoff",
                                            "fixture-roster", "fixture-author", "fixture-revoke", "authorize-owner-effect",
                                            "import-capture", "private-history"))
    args = parser.parse_args(argv)
    try:
        with open(args.config, encoding="utf-8") as config:
            factory = Router.host_handoff if args.driver == "local-handoff" else Router
            router = factory(args.state, read_json(config))
        value = read_json(sys.stdin)
        require(isinstance(value, dict), "input-object")
        if args.command == "receive":
            result = router.receive(value)
        elif args.command == "route-pin":
            result = {"pin": router.route_pin(**value), "evidence": EVIDENCE}
        else:
            result = getattr(router, args.command.replace("-", "_"))(**value)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error) as exc:
        reason = str(exc) if isinstance(exc, RouteError) else "invalid-input-or-storage"
        print(json.dumps({"status": "held", "reason": reason}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
