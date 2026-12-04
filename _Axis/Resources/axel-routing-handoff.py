"""Persistent local handoff for a trusted host's offline qualification exercise.

A trusted driver may take one exact packet once and report a ProviderObservation.
The handoff does no network I/O, grants no execution rights, and never turns
taking a packet into receipt evidence. The state directory belongs to the host.
"""
import json
import sqlite3
from contextlib import closing
from pathlib import Path


class LocalHandoff:
    driver = "local-handoff/v1"
    evidence = "offline-fixture"

    def __init__(self, directory, contract):
        self.contract = contract
        self.path = Path(directory) / "axel-local-handoff.sqlite3"
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS handoffs (
                intent TEXT PRIMARY KEY, packet TEXT NOT NULL, taken INTEGER NOT NULL DEFAULT 0,
                provider_id TEXT, state TEXT, observed TEXT)""")

    def send(self, intent, packet):
        serialized = self.contract.canonical(packet)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR IGNORE INTO handoffs(intent,packet) VALUES (?,?)", (intent, serialized))
            stored, = db.execute("SELECT packet FROM handoffs WHERE intent=?", (intent,)).fetchone()
            self.contract.require(stored == serialized, "handoff-content-conflict")

    def take(self, intent, packet_digest):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT packet,taken FROM handoffs WHERE intent=?", (intent,)).fetchone()
            self.contract.require(row is not None, "handoff-not-staged")
            packet = json.loads(row[0])
            self.contract.require(self.contract.digest(packet) == packet_digest, "handoff-content-conflict")
            if row[1]:
                return {"status": "already-taken", "intent": intent}
            db.execute("UPDATE handoffs SET taken=1 WHERE intent=?", (intent,))
            return {"status": "taken", "intent": intent, "packet_digest": packet_digest, "packet": packet,
                    "evidence": self.evidence}

    def observe(self, intent, observation):
        """The trusted host supplies observed envelope facts. A transport timeout supplies no such observation."""
        fields = {"intent", "packet_digest", "transport", "account", "conversation", "audience",
                  "provider_id", "state", "observed"}
        need = self.contract.require
        need(isinstance(observation, dict) and fields <= observation.keys() <= fields | {"sender"}, "receipt-fields")
        need(observation["intent"] == intent and self.contract.token(observation["provider_id"]), "receipt-identity")
        self.contract.observation_time(observation["observed"])
        states = ("provider-accepted", "delivered", "acknowledged")
        state = observation["state"]
        need(state in states, "receipt-state")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT packet,taken,provider_id,state FROM handoffs WHERE intent=?", (intent,)).fetchone()
            need(row and row[1], "handoff-not-taken")
            packet = json.loads(row[0])
            need(self.contract.digest(packet) == observation["packet_digest"], "receipt-identity")
            destination = packet["destination"]
            need(all(destination[k] == observation[k] for k in ("transport", "account", "conversation"))
                 and packet["audience"] == observation["audience"], "receipt-route")
            need(row[2] in (None, observation["provider_id"]), "receipt-identity")
            if state == "acknowledged":
                need(packet["audience"] == "private" and observation.get("sender") == destination["owner_peer"],
                     "owner-acknowledgement")
            else:
                need("sender" not in observation, "receipt-sender")
            if row[3] is None or states.index(state) > states.index(row[3]):
                db.execute("UPDATE handoffs SET provider_id=?,state=?,observed=? WHERE intent=?",
                           (observation["provider_id"], state, observation["observed"], intent))

    def lookup(self, intent):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT packet,provider_id,state,observed FROM handoffs WHERE intent=?", (intent,)).fetchone()
        if row and row[1]:
            return {"intent": intent, "packet_digest": self.contract.digest(json.loads(row[0])),
                    "provider_id": row[1], "state": row[2], "observed": row[3]}
