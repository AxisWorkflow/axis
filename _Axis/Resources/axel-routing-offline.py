"""Synthetic transport observations for Axel. No network, credentials, or host discovery."""

import json
import sqlite3
import runpy
from contextlib import closing
from pathlib import Path


class OfflineAdapter:
    """The host supplies authenticated envelope fields. This adapter supplies only fixture evidence."""

    driver = "synthetic-provider/v1"
    evidence = "offline-fixture"

    def __init__(self, directory, contract):
        self.contract = contract
        self.path = Path(directory) / "fixture-provider.sqlite3"
        self.projects = Path(directory).resolve() / "projects"
        self._group_scope = None
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS receipts
                (intent TEXT PRIMARY KEY, packet TEXT NOT NULL, state TEXT NOT NULL, observed TEXT NOT NULL)""")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS roster (
                    peer TEXT PRIMARY KEY, epoch INTEGER NOT NULL, proof TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS authors (
                    event_key TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, pin TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS revoked (
                    project TEXT NOT NULL, kind TEXT NOT NULL, identity TEXT NOT NULL,
                    PRIMARY KEY(project,kind,identity));
            """)

    def peer(self, route):
        return self.contract.canonical([route[k] for k in ("transport", "account", "conversation")])

    def fixture_roster(self, route, proof):
        # A partial roster or continuity gap must invalidate the old one even when
        # the replacement cannot authorize work. Never roll back to an earlier epoch.
        epoch = proof.get("epoch")
        self.contract.require(type(epoch) is int and 0 < epoch < 2**63, "group-proof-epoch")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            peer = self.peer(route)
            old = db.execute("SELECT epoch,proof FROM roster WHERE peer=?", (peer,)).fetchone()
            value = self.contract.canonical(proof)
            self.contract.require(not old or epoch >= old[0], "group-epoch-reused")
            conflict = old and old[0] == epoch and old[1] != value
            if conflict:
                value = self.contract.canonical({"epoch": epoch, "conflicting_observations": True})
            db.execute("INSERT OR REPLACE INTO roster VALUES (?,?,?)", (peer, epoch, value))
        self.contract.require(not conflict, "group-epoch-conflict")

    def _proof(self, db, route):
        row = db.execute("SELECT proof FROM roster WHERE peer=?", (self.peer(route),)).fetchone()
        return json.loads(row[0]) if row else None

    def group_observation(self, route):
        with closing(sqlite3.connect(self.path)) as db:
            return self._proof(db, route)

    def project_grant(self, route, current):
        root = self.projects / route["project"]
        marker = root / ".axel-offline-fixture"
        table = root / "_Axis" / "SURFACES.md"
        self.contract.require(marker.resolve() == marker and marker.is_file()
                              and table.resolve() == table and table.is_file(), "group-project-grant")
        with table.open("rb") as stream:
            raw = stream.read(65537)
        self.contract.require(len(raw) <= 65536, "group-project-grant")
        if self._group_scope is None:
            self._group_scope = runpy.run_path(str(Path(__file__).with_name("axel-routing-surface.py")))["group_scope"]
        return self._group_scope(raw.decode("utf-8"), route, current, self.contract)

    def fixture_author(self, route, event, epoch):
        # The independent provider fixture attests the exact observed envelope.
        key = self.contract.digest([self.peer(route), event["id"]])
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            proof = self._proof(db, route)
            bound = self.contract.group_binding(route, proof, self.project_grant)
            self.contract.require(type(epoch) is int and epoch == bound["audience_version"], "event-audience-epoch")
            self.contract.require(event["sender"] in proof["readers"], "author-outside-roster")
            value = (key, self.contract.digest(event), bound["pin"])
            db.execute("INSERT OR IGNORE INTO authors VALUES (?,?,?)", value)
            self.contract.require(db.execute("SELECT * FROM authors WHERE event_key=?", (key,)).fetchone()
                                  == value, "author-observation-conflict")

    def authenticate_group_event(self, route, event):
        key = self.contract.digest([self.peer(route), event["id"]])
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT fingerprint,pin FROM authors WHERE event_key=?", (key,)).fetchone()
            self.contract.require(row == (self.contract.digest(event), route["pin"]), "group-author-unverified")

    def fixture_revoke(self, project, kind, identity):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR IGNORE INTO revoked VALUES (?,?,?)", (project, kind, identity))

    def _check_revocation(self, db, project, route, principal):
        revoked = db.execute("""SELECT 1 FROM revoked WHERE project=? AND (
            (kind='route' AND identity=?) OR (kind='channel' AND identity=?) OR (kind='principal' AND identity=?))""",
            (project, route["route"], route["transport"], principal)).fetchone()
        self.contract.require(not revoked, "route-or-principal-revoked")

    def check_revocation(self, project, route, principal):
        with closing(sqlite3.connect(self.path)) as db:
            self._check_revocation(db, project, route, principal)

    def send_bound(self, intent, packet, route, owner):
        """Synthetic provider performs membership comparison and acceptance under one lock."""
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._check_revocation(db, packet["project"], route, owner)
            if "group_policy" in route:
                current = self.contract.group_binding(route, self._proof(db, route), self.project_grant)
                self.contract.require(packet["pin"] == current["pin"], "binding-changed")
            self._accept(db, intent, packet)

    def send(self, intent, packet):
        """Accept once into the synthetic provider's independent durable store."""
        with closing(sqlite3.connect(self.path)) as db, db:
            self.contract.require("audience_version" not in packet, "audience-bound-send-required")
            self._accept(db, intent, packet)

    def _accept(self, db, intent, packet):
        serialized = self.contract.canonical(packet)
        db.execute("INSERT OR IGNORE INTO receipts VALUES (?,?,?,?)",
                   (intent, serialized, "provider-accepted", self.contract.timestamp()))
        stored, = db.execute("SELECT packet FROM receipts WHERE intent=?", (intent,)).fetchone()
        self.contract.require(stored == serialized, "fixture-send-conflict")

    def lookup(self, intent):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT state,observed,packet FROM receipts WHERE intent=?", (intent,)).fetchone()
        if row:
            return {"intent": intent, "packet_digest": self.contract.digest(json.loads(row[2])),
                    "state": row[0], "observed": row[1], "provider_id": "fixture-" + intent}

    def observe(self, intent, state):
        self.contract.require(state in {"delivered", "acknowledged"}, "receipt-state")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT state FROM receipts WHERE intent=?", (intent,)).fetchone()
            self.contract.require(row is not None, "no-provider-observation")
            if row[0] != state and row[0] != "acknowledged":
                db.execute("UPDATE receipts SET state=?,observed=? WHERE intent=?", (state, self.contract.timestamp(), intent))
