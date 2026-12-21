#!/usr/bin/env python3
"""Private operator bridge for Axel. Run with an explicit service directory and installed trusted code."""

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import re
import sqlite3
import stat
import sys
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True


def sibling(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


routing = sibling("axel-routing")
threads = sibling("axel-threads")
handoff = sibling("axel-routing-handoff")
filing = sibling("axel-filing")
need, digest = routing.require, routing.digest
Error = routing.RouteError
CORE_FILES = ("axel-host", "axel-filing", "axel-incoming-wake", "axel-routing", "axel-routing-contract", "axel-routing-handoff", "axel-routing-surface", "axel-project-grants", "axel-setup",
              "axel-threads", "axel-threads-view", "coordination", "coordination-layout",
              "coordination-record", "coordination-submissions", "message-paths", "message-archive",
              "startup-state", "surfaces", "axel-routines", "scheduling", "status")
# The core files every connector runs with; a route's connector Plugin folder is added to its review target.
CONNECTOR_FILES = ("axel-connectors", "axel-provider-io", "axel-project-owner")
# The owner's answers to the mail set-up questions (13 December 2026), each one setting that is easy to change.
OPERATOR_UNDER_OWNER_LOGIN = True  # Main may run the mail set-up as operator of a gateway under the owner's own login
OWNER_REVIEW = True  # on a one-owner Gmail route the owner's authenticated challenge and one-word answer are the review
# How long a route approval (the owner's own review) lasts is the Gmail Plugin's Setting; the first value is the
# default. A changed binding, code, settings or account needs a new round trip whatever the Setting says.
EXPIRY_SETTING = "Route approval expiry"
EXPIRY_DAYS = {"no-expiration": None, "30-days": 30, "90-days": 90, "180-days": 180, "1-year": 365}
EXPIRY_SETTINGS = tuple(EXPIRY_DAYS)
OWNER_REVIEW_SCHEMA = "axis.axel-owner-review/v1"
OWNER_REVIEW_FIELDS = ("schema", "target", "evidence_sha256", "reviewed_at", "expires", "owner_messages", "verdicts")
PROGRAM_EVIDENCE_FIELDS = ("source", "target", "checks", "operator", "program")
CONNECT_PROGRAM = "axel-gmail-connect/v1"
REPLY_SETTINGS = ("owner-only", "with-approval", "by-rules")
UNVERIFIED_SETTINGS = ("never", "by-setting")
plugins = sibling("plugins")
connectors = sibling("axel-connectors")


def driver_available(transport, driver):
    """Whether a shipped connector Plugin in this installed tree provides this transport and driver."""
    try:
        connectors.shipped_connector(transport, driver)
    except connectors.ProviderError:
        return False
    return True


def plugin_choice(root, plugin, name, allowed):
    """One reply choice of a connector Plugin from the project's Plugin list; the first allowed value by default."""
    value = plugins.state(root, plugin)["settings"].get(name)
    return value if value in allowed else allowed[0]


def section(text, heading):
    match = re.search(r"^## " + re.escape(heading) + r"[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return " ".join(match[1].split()) if match else None


def channel_rules_written(root, channel):
    """True when the project's ASSISTANT.md has its own rules for this channel, not the template's default."""
    try:
        own = section((Path(root) / "_Instructions/ASSISTANT.md").read_text(encoding="utf-8"), channel)
        default = section(Path(__file__).with_name("Template-Assistant.md").read_text(encoding="utf-8"), channel)
    except (OSError, UnicodeError):
        return False
    return bool(own) and own != default
CHECKS = {"inbound-identity", "private-audience", "immutable-return", "receipt-correlation",
          "uncertain-no-repeat", "dedicated-account"}
# Gmail adds operator-observed proof of the signed-in mailbox, provider verdicts, native threading and read-back.
# WhatsApp through OpenClaw's before_dispatch hook adds the hook taking each one-to-one message before any agent,
# the Axis-only profile answering nothing with the extension stopped, OpenClaw's account of the words, and one
# accepted message per reply.
DRIVER_CHECKS = {"openclaw-whatsapp/v1": CHECKS | {"hook-claim", "fail-closed-profile", "attested-text",
                                                       "single-message-acceptance"},
                 "gmail-web/v1": CHECKS | {"primary-mailbox", "header-authenticity", "thread-continuity",
                                           "sent-copy-readback", "model-change-continuity"}}


def required_checks(driver):
    return DRIVER_CHECKS.get(driver, CHECKS)


def implementation(files):
    return {name: hashlib.sha256(Path(__file__).with_name(name + ".py").read_bytes()).hexdigest()
            for name in files}


LOADED_CORE = implementation(CORE_FILES)


def fields(value, keys, reason):
    need(isinstance(value, dict) and set(value) == set(keys), reason)


def private_directory(path):
    need(hasattr(os, "getuid") and path.is_absolute() and path.resolve(strict=True) == path, "private-directory")
    for parent in path.parents:
        info = parent.stat()
        sticky_root = info.st_uid == 0 and bool(info.st_mode & stat.S_ISVTX)
        need(info.st_uid in (0, os.getuid()) and (not info.st_mode & 0o022 or sticky_root), "unsafe-host-directory")
    info = path.stat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
         "private-directory")
    return path


def read_private(directory, name):
    private_directory(directory)
    path = directory / name
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as stream:
        info = os.fstat(stream.fileno())
        need(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
             and not info.st_mode & 0o077, "private-file")
        data = stream.read(131073)
    need(len(data) <= 131072, "private-file-size")
    return json.loads(data.decode("utf-8"), object_pairs_hook=routing.unique_fields)


class LocalBindings(routing.Bindings):
    mode = "local-operator"


class Host:
    """Constructed only by the service supervisor. No client selects a directory or supplies a project path."""

    def __init__(self, host_dir):
        self.directory = private_directory(Path(host_dir))
        self.trial_factory = None

    @classmethod
    def trial(cls, host_dir, connector_factory):
        need(callable(connector_factory), "trial-connector-required")
        host = cls(host_dir)
        host.trial_factory = connector_factory
        return host

    def ledger_identities(self, *, initialize=False):
        folder = self.directory / "connector-ledger"
        if initialize:
            folder.mkdir(mode=0o700, exist_ok=True)
        private_directory(folder)
        identities = {}
        for name in ("axel-routing.sqlite3", "axel-local-handoff.sqlite3"):
            path = folder / name
            if initialize:
                try:
                    descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                except FileExistsError:
                    pass
                else:
                    os.close(descriptor)
            info = path.lstat()
            need(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
                 and not info.st_mode & 0o077, "unsafe-ledger-file")
            access = "?mode=rw" if initialize else "?mode=ro"
            with closing(sqlite3.connect(path.as_uri() + access, uri=True)) as db, db:
                if initialize:
                    db.execute("""CREATE TABLE IF NOT EXISTS host_identity (
                        slot INTEGER PRIMARY KEY CHECK(slot=1), generation BLOB NOT NULL)""")
                    db.execute("INSERT OR IGNORE INTO host_identity VALUES (1, randomblob(32))")
                row = db.execute("SELECT hex(generation) FROM host_identity WHERE slot=1").fetchone()
            need(row and re.fullmatch("[A-F0-9]{64}", row[0]), "operator-ledger-unavailable")
            identities[name] = [info.st_dev, info.st_ino, row[0]]
        return identities

    def registry(self):
        data = read_private(self.directory, "registry.json")
        required = {"schema", "bindings", "projects", "routes"}
        if isinstance(data, dict) and "retired_aliases" in data:
            required.add("retired_aliases")
            retired = data["retired_aliases"]
            need(type(retired) is list and all(isinstance(x, str) and routing.ALIAS.fullmatch(x) for x in retired)
                 and len(set(retired)) == len(retired) and type(data.get("routes")) is dict
                 and not set(retired).intersection(data["routes"]), "retired-aliases")
        fields(data, required, "registry-fields")
        need(data["schema"] == "axis.axel-host/v1" and isinstance(data["projects"], dict)
             and isinstance(data["routes"], dict), "registry-schema")
        return data

    def root(self, registration, *, trial):
        fields(registration, ("root", "main", "axel", "surface"), "project-registration")
        root = Path(registration["root"])
        need(root.is_absolute() and root.resolve(strict=True) == root and root.is_dir(), "project-root")
        if not trial:
            need(root not in Path(__file__).resolve().parents, "operator-install-outside-project-required")
            need(root != self.directory and self.directory not in root.parents and root not in self.directory.parents,
                 "private-state-overlaps-project")
        else:
            need(self.directory / "trial-projects" in root.parents, "disposable-trial-project-required")
        for key in ("main", "axel"):
            need(isinstance(registration[key], str) and routing.MESSAGE.fullmatch(registration[key]), "registered-session")
        need(registration["main"] != registration["axel"] and routing.token(registration["surface"]), "project-registration")
        return root

    def gmail_binding(self, registry, alias, requested=None):
        """Resolve the private operator route against each participating project's preferences."""
        bindings = LocalBindings(registry["bindings"])
        route = bindings.routes.get(alias)
        need(route and route["transport"] == "email" and route["audience"] == "private", "gmail-private-route-required")
        setup = registry["routes"].get(alias)
        need(isinstance(setup, dict) and setup.get("driver") == "gmail-web/v1"
             and setup.get("service") == "local-operator" and setup.get("mode") in ("pending", "reviewed"),
             "gmail-route-unavailable")
        account = route["account"]
        need(bindings.accounts[("email", account)] and connectors.mailbox(account)
             and (requested is None or requested.casefold() == account.casefold()),
             "gmail-dedicated-account-mismatch")
        preferences = sibling("assistant-accounts")
        project_roots = {}
        for pid in route["authors"]:
            reg = registry["projects"].get(pid)
            root = self.root(reg, trial=False)
            try:
                store = preferences.core.Store(root)
                try:
                    need(store.project_id() == pid, "registered-project-id")
                    rows, _ = preferences.accounts(store.io.read(preferences.PATH, optional=True) or "")
                    primary, method = rows.get("email", ("", ""))
                    need(method == "google-workspace" and primary.casefold() == account.casefold(),
                         "gmail-project-account-changed")
                finally:
                    store.io.close()
            except (preferences.core.CoordinationError, preferences.core._START.Fault):
                raise Error("registered-project-settings-unavailable") from None
            project_roots[pid] = str(root)
        return account, route["pin"], project_roots

    def project_owner(self, registry, route):
        """(status, owner): the Project Owner of the route's home project, by reference to its Secrets file."""
        reg = registry["projects"].get(route["project"])
        root = self.root(reg, trial=self.trial_factory is not None)
        return sibling("axel-project-owner").owner_for(root, route["transport"], route["conversation"])

    def route_plugin(self, registry, alias, route, setup):
        """The connector Plugin of a route: the shipped one providing its transport and driver, or the user's own
        one its registration names with a fingerprint. Holds the route when neither is available."""
        own = setup.get("plugin")
        if own is None:
            need(driver_available(route["transport"], setup["driver"]), "driver-unavailable")
            name, folder, _ = connectors.shipped_connector(route["transport"], setup["driver"])
            return dict(name=name, folder=folder, own=False)
        need(isinstance(own, dict) and set(own) == {"name", "fingerprint"} and isinstance(own["name"], str)
             and connectors.PLUGIN_NAME.fullmatch(own["name"]) and not own["name"].startswith("axis-")
             and isinstance(own["fingerprint"], str) and re.fullmatch("[0-9a-f]{64}", own["fingerprint"]),
             "plugin-registration")
        home = self.root(registry["projects"].get(route["project"]), trial=self.trial_factory is not None)
        state = plugins.state(home, own["name"])
        need(state["usable"], "plugin-" + str(state["reason"]) + "-" + own["name"])
        need(state["fingerprint"] == own["fingerprint"], "plugin-changed-" + own["name"])
        need(state["kind"] == "connector" and state["provides"] == (route["transport"], setup["driver"]),
             "plugin-provides-" + own["name"])
        return dict(name=own["name"], folder=Path(state["folder"]), own=True, fingerprint=own["fingerprint"])

    @staticmethod
    def plugin_usable(root, plugin):
        """A project's route is served only while the project's Plugin list shows its Plugin usable."""
        state = plugins.state(root, plugin["name"])
        need(state["usable"], "plugin-" + str(state["reason"]) + "-" + plugin["name"])
        if plugin["own"]:
            need(state["fingerprint"] == plugin["fingerprint"], "plugin-changed-" + plugin["name"])

    @staticmethod
    def plugin_program(plugin, name):
        spec = importlib.util.spec_from_file_location(name, Path(plugin["folder"]) / (name + ".py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def describe(self, alias):
        """Pure qualification inputs. No provider factory, session creation or network access."""
        need(isinstance(alias, str) and routing.ALIAS.fullmatch(alias), "route-alias")
        registry = self.registry()
        bindings = LocalBindings(registry["bindings"])
        route = bindings.routes.get(alias)
        need(route is not None, "unbound-route")
        setup = registry["routes"].get(alias)
        fields(setup, ("mode", "service", "driver") + tuple(k for k in ("project_grants", "plugin", "history")
              if isinstance(setup, dict) and k in setup), "host-route-registration")
        need("project_grants" not in setup or (type(setup["project_grants"]) is int and
             setup["project_grants"] == 1), "unknown-project-grant-schema")
        need(setup["service"] == "local-operator", "host-chat-admission-unavailable")
        mode = setup["mode"]
        need(mode in ("pending", "trial", "reviewed", "unavailable"), "route-mode")
        plugin = self.route_plugin(registry, alias, route, setup)
        target = dict(schema="axis.axel-review-target/v1", binding=route["pin"], driver=setup["driver"],
                      service=setup["service"], transport=route["transport"])
        if self.uses_project_grants(registry, alias):
            target["project_grants"] = 1

        if mode in {"pending", "unavailable"}:
            return registry, route, mode, None, None
        target["plugin"] = [plugin["name"], digest(connectors.plugin_files(plugin["folder"]))]
        need(route["audience"] == "private", "group-service-unavailable")
        route = bindings.qualified(route)
        if mode == "reviewed" and route["transport"] == "whatsapp":
            need((self.directory / ("phone-" + alias + ".sock")).is_socket(), "qualified-openclaw-host-unavailable")
        projects = {}
        if mode == "reviewed":
            for registered in registry["projects"].values():
                fields(registered, ("root", "main", "axel", "surface"), "project-registration")
                location = Path(registered["root"])
                need(location.is_absolute() and location.resolve() == location and location != self.directory
                     and location not in self.directory.parents and self.directory not in location.parents
                     and location not in Path(__file__).resolve().parents,
                     "private-state-overlaps-project")
        for pid in route["authors"]:
            reg = registry["projects"].get(pid)
            root = self.root(reg, trial=mode == "trial")
            info = root.stat()
            projects[pid] = dict(root=str(root), identity=[info.st_dev, info.st_ino], surface=reg["surface"])
        need(len({v["root"] for v in projects.values()}) == len(projects), "duplicate-project-root")
        for pid in route["authors"]:
            self.plugin_usable(projects[pid]["root"], plugin)
        settings = read_private(self.directory, "settings." + alias + ".json")
        need(isinstance(settings, dict) and settings.get("account") == route["account"]
             and route["senders"] == [settings.get("peer")] and settings["peer"] == route["conversation"],
             "connector-route-mismatch")
        # Settings that name a driver must name the registered one; Gmail settings always name it.
        need(settings.get("driver", setup["driver"]) == setup["driver"]
             and (setup["driver"] != "gmail-web/v1" or settings.get("driver") == setup["driver"]), "driver-unavailable")
        if mode == "reviewed" and setup["driver"] == "gmail-web/v1":
            self.gmail_binding(registry, alias)
            target["account_reader"] = implementation(("assistant-accounts",))
        for key in ("delivery_dir", "credential_ref", "session_ref"):
            if key in settings:
                ref = Path(settings[key])
                need(ref.is_absolute() and self.directory in ref.parents and ref.resolve() == ref
                     and self.directory / "trial-projects" not in ref.parents, "private-provider-state-required")
        code = implementation(CORE_FILES)
        need(code == LOADED_CORE, "service-restart-required")
        if "history" in setup:
            # Storage is a separate, explicit private operator decision bound into the reviewed target.
            grant = setup["history"]
            fields(grant, ("schema", "project", "binding", "originals", "private_backup"), "history-grant")
            need(grant["schema"] == "axis.channel-history/v1" and grant["project"] == route["project"]
                 and grant["binding"] == route["pin"] and route["authors"] == [route["project"]]
                 and route["transport"] in ("email", "whatsapp") and not plugin["own"]
                 and type(grant["originals"]) is bool and type(grant["private_backup"]) is bool, "history-grant")
            self.storage_grants(registry, alias, route, grant)
            code.update(implementation(("channel-history", "archive")))
            target["history"] = grant
        if mode == "reviewed":
            code.update(implementation(CONNECTOR_FILES))
            # The connector Plugin's own files: its connector, programs and any OpenClaw extension it carries.
            code.update({"plugin:" + plugin["name"] + "/" + name: value
                         for name, value in connectors.plugin_files(plugin["folder"]).items()})
            if route["transport"] == "whatsapp":
                phone = self.plugin_program(plugin, "axel-openclaw-phone")
                profile = phone.current_profile(phone.Supervisor(self.directory, alias).inspect, settings["account"], settings["peer"])
                target["phone_installation"] = profile["installation_sha256"]
            info = self.directory.stat()
            target.update(service_directory=[str(self.directory), info.st_uid, info.st_dev, info.st_ino],
                          ledger=self.ledger_identities())
        target.update(projects=projects, settings=digest(settings), implementation=digest(code),
                      host=[platform.system(), platform.machine(), platform.python_implementation(), platform.python_version()],
                      mode=mode)
        return registry, route, mode, settings, digest(target)

    def qualification(self, alias):
        registry, route, mode, settings, target = self.describe(alias)
        if mode == "trial":
            need(self.trial_factory is not None, "trial-injection-required")
            pin_parts = ["offline-fixture", target]
            if self.uses_project_grants(registry, alias):
                pin_parts.append({pid: self.operation_grants(registry, route, pid) for pid in route["authors"]})
            return registry, route, settings, digest(pin_parts)
        need(mode == "reviewed" and self.trial_factory is None, "route-" + mode)
        review = read_private(self.directory, "review." + alias + ".json")
        by_owner = isinstance(review, dict) and review.get("schema") == OWNER_REVIEW_SCHEMA
        if by_owner:
            fields(review, OWNER_REVIEW_FIELDS, "qualification-fields")
            need(review["target"] == target, "qualification-target")
            self.owner_review_allowed(registry, alias, route, review)
        else:
            fields(review, ("schema", "target", "reviewer", "evidence_sha256", "reviewed_at", "expires"), "qualification-fields")
            need(review["schema"] == "axis.axel-live-review/v1" and review["target"] == target
                 and routing.token(review["reviewer"]), "qualification-target")
        now = datetime.now(timezone.utc)
        if by_owner:
            # A route approval expires only by the Plugin's Setting; its own expires field is a record, never the rule.
            reviewed = routing.contract.observation_time(review["reviewed_at"])
            try:
                recorded = None if review["expires"] is None else routing.contract.observation_time(review["expires"])
            except Error:
                recorded = reviewed - timedelta(seconds=1)
            need(recorded is None or recorded >= reviewed, "qualification-fields")
            expires = self.approval_expires(registry, alias, route, reviewed)
            need(reviewed <= now and (expires is None or now < expires), "qualification-expired")
        else:
            reviewed, expires = (routing.contract.observation_time(review[k]) for k in ("reviewed_at", "expires"))
            need(reviewed <= now < expires, "qualification-expired")
        proof = read_private(self.directory, "evidence." + alias + ".json")
        if by_owner:
            fields(proof, PROGRAM_EVIDENCE_FIELDS, "qualification-evidence")
            need(proof["source"] == "program-observed" and proof["program"] == CONNECT_PROGRAM
                 and routing.token(proof["operator"]), "qualification-evidence")
        else:
            fields(proof, ("source", "target", "checks") + (("operator",) if isinstance(proof, dict)
                   and "operator" in proof else ()), "qualification-evidence")
            need(proof["source"] == "operator-observed-provider", "qualification-evidence")
            if len(self.route_owners(registry, route) - {None}) > 1:
                # A gateway that serves several people: its operator never reviews their own enrollment.
                need(routing.token(proof.get("operator"))
                     and proof["operator"].casefold() != review["reviewer"].casefold(), "reviewer-is-operator")
        need(proof["target"] == target and digest(proof) == review["evidence_sha256"], "qualification-evidence")
        fields(proof["checks"], required_checks(registry["routes"][alias]["driver"]), "qualification-checks")
        need(all(isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v) for v in proof["checks"].values()),
             "qualification-checks")
        pin_parts = ["host-connector", target, review]
        if self.uses_project_grants(registry, alias):
            # Revocation and reenrollment receive different pins, even for the same logical alias.
            pin_parts.append({pid: self.operation_grants(registry, route, pid) for pid in route["authors"]})
        return registry, route, settings, digest(pin_parts)

    def route_owners(self, registry, route):
        """The Project Owner of each authoring project of a route on its channel; None where a project names none."""
        found = set()
        key = route["transport"]
        for pid in route["authors"]:
            root = self.root(registry["projects"].get(pid), trial=self.trial_factory is not None)
            status, values = sibling("axel-project-owner").read(root)
            found.add(values[key] if status == "present" else None)
        return found

    def approval_days(self, registry, alias, route):
        """The Route approval expiry of the route's connector Plugin in days, or None for No Expiration. Where
        several projects author the route, the shortest of their Settings applies."""
        plugin = self.route_plugin(registry, alias, route, registry["routes"][alias])["name"]
        days = set()
        for pid in route["authors"]:
            root = self.root(registry["projects"].get(pid), trial=self.trial_factory is not None)
            days.add(EXPIRY_DAYS[plugin_choice(root, plugin, EXPIRY_SETTING, EXPIRY_SETTINGS)])
        limited = days - {None}
        return min(limited) if limited else None

    def approval_expires(self, registry, alias, route, reviewed):
        """When a route approval given at the time reviewed expires under the current Setting, or None (never)."""
        days = self.approval_days(registry, alias, route)
        return None if days is None else reviewed + timedelta(days=days)

    def owner_review_allowed(self, registry, alias, route, review):
        """An owner review stands in for a second person only on a Gmail route that serves one person: every
        authoring project names the same Project Owner, who is the route's correspondent, and the review rests
        on that owner's authenticated challenge and answer."""
        need(OWNER_REVIEW and registry["routes"][alias]["driver"] == "gmail-web/v1", "owner-review-not-allowed")
        owners = self.route_owners(registry, route)
        need(len(owners) == 1 and None not in owners, "owner-review-needs-one-owner")
        need(owners == {route["conversation"].casefold()}, "owner-review-needs-one-owner")
        messages, verdicts = review["owner_messages"], review["verdicts"]
        need(type(messages) is list and len(messages) == 2 and len(set(messages)) == 2
             and all(isinstance(m, str) and connectors.matches(connectors.MSG_ID, m) and len(m) <= 256 for m in messages)
             and verdicts == {"challenge": "verified", "answer": "verified"}, "qualification-fields")

    @staticmethod
    def uses_project_grants(registry, alias):
        setup = registry["routes"][alias]
        return setup.get("project_grants") == 1 or setup["driver"] == "gmail-web/v1"

    def operation_grants(self, registry, route, pid):
        reg = registry["projects"][pid]
        root = self.root(reg, trial=self.trial_factory is not None)
        if not (root / "_Axis/SURFACES.md").exists():
            return {}
        store = threads.core.Store(root)
        try:
            need(store.project_id() == pid, "registered-project-id")
            _, grants = sibling("axel-project-grants").read(store, pid, route["route"], route["pin"], reg["surface"])
            return grants
        finally:
            store.io.close()

    def storage_grants(self, registry, alias, route, grant):
        need(self.uses_project_grants(registry, alias), "history-project-grants-required")
        required = {"history"}
        if grant["originals"]:
            need(route["transport"] == "email", "history-originals-mail-only")
            required.add("history-originals")
        if grant["private_backup"]:
            required.add("history-private-backup")
        need(required <= self.operation_grants(registry, route, route["project"]).keys(),
             "history-project-grant-missing")

    def status(self, alias):
        registry, _, mode, _, target = self.describe(alias)
        result = dict(route=alias, status=mode, target=target)
        if "history" in registry["routes"][alias]:
            grant = registry["routes"][alias]["history"]
            result["history"] = dict(configured=True, originals=grant["originals"],
                                     private_backup_permitted=grant["private_backup"])
        if mode == "reviewed":
            try:
                pin = Scope(self, alias).pin
            except FileNotFoundError:
                return dict(result, status="pending", reason="missing-review-or-evidence")
            registry = self.registry()
            if self.uses_project_grants(registry, alias):
                binding = LocalBindings(registry["bindings"]).routes[alias]
                result["operations_by_project"] = {
                    pid: sorted(self.operation_grants(registry, binding, pid)) for pid in binding["authors"]}
                result["project_readiness"] = ("operation-grants-present" if any(result["operations_by_project"].values())
                                               else "awaiting-project-grant")
            owner = Scope(self, alias).owner_status
            if owner is not None:
                # Without a usable Project Owner file no mail carries the owner's authority; say so.
                result["project_owner"] = owner
            review = read_private(self.directory, "review." + alias + ".json")
            if review["schema"] == OWNER_REVIEW_SCHEMA:
                registry = self.registry()
                binding = LocalBindings(registry["bindings"]).routes[alias]
                until = self.approval_expires(registry, alias, binding,
                                              routing.contract.observation_time(review["reviewed_at"]))
                result["review"] = dict(kind="owner", expires=until.isoformat() if until else "never")
            else:
                result["review"] = dict(kind="operator", expires=review["expires"])
            return dict(result, status="qualified", pin=pin)
        return result

    def principal_revoked(self, registry, project):
        return filing.revoked(self, registry, project, threads.core, digest)

    def revoke_principal(self, alias, *, project, event_key, pin, submission):
        scope = Scope(self, alias)
        return filing.revoke(scope, project, event_key, pin, submission,
                             lambda bound: threads.core.Store(bound.root, bound.session), routing.contract)

    def inspect_filing(self, alias, *, project, filing_id):
        return filing.inspect_filing(Scope(self, alias), project, filing_id, CaptureStore, routing.contract)

    def capture(self, alias, *, wire, log, subject):
        threads.core.identity(log)
        need(routing.token(subject), "capture-subject")
        return self._receive(alias, wire, log, subject)

    def ingest(self, alias, *, wire, expected_pin=None):
        result = self._receive(alias, wire, None, None, expected_pin=expected_pin)
        if result.get("disposition") == "filed-local":
            return result
        scope = Scope(self, alias)
        scope.allow(result["project"], "receive")
        with scope.router().transaction() as db:
            row = db.execute("SELECT pin FROM inbound WHERE event_key=?", (result["event_key"],)).fetchone()
            need(row and row["pin"] == scope.pin, "ingress-binding-changed")
            db.execute("INSERT OR IGNORE INTO incoming_signals(ticket,route,pin,project) VALUES (?,?,?,?)",
                       (result["event_key"], alias, scope.pin, result["project"]))
        if (self.directory / "incoming.sock").exists():
            sibling("axel-incoming-wake").hint(self.directory, alias, result["event_key"])
        return result

    def _receive(self, alias, wire, log, subject, *, expected_pin=None):
        # A fixed connector verifies the provider event before the host opens an audience's project.
        scope = Scope(self, alias)
        need(expected_pin is None or expected_pin == scope.pin, "ingress-binding-changed")
        scope.allow(scope.route["project"], "receive")
        key = getattr(scope.connector, "wire_key", None) or ("sid" if scope.route["transport"] == "sms" else "delivery")
        fields(wire, (key,), "opaque-delivery-locator-required")
        need(routing.token(wire[key]), "opaque-delivery-locator-required")
        # The core reads every connector's event the same way: only the verified Project Owner is private.
        event = connectors.admit(scope.connector.receive(wire), transport=scope.route["transport"],
                                 account=scope.route["account"], peer=scope.route["conversation"], owner=scope.owner)
        if scope.driver == "gmail-web/v1":
            # Never use a decoded placeholder or shortened preview as an instruction or as proof of a read.
            facts = event.get("facts", {})
            connectors.require(facts.get("readable") is not False and not facts.get("omissions")
                               and facts.get("body_source") not in {"none", "first-of-several"},
                               "gmail-body-unreadable")
            if self.trial_factory is None and (
                    not routing.contract.owner_event(event) or routing.contract.filing_command(event["body"]) is None):
                scope.connector.remember_inbound(event["id"], wire[key], scope.pin)
        need(getattr(scope.connector, "source_pin", None) in (None, scope.pin), "ingress-binding-changed")
        if scope.route["transport"] in ("whatsapp", "sms"):
            # The Project Owner is the number in the Project Owner file, verified by the provider.
            need(scope.owner_status == "present", "project-owner-unverified")
        result = self._capture_event(scope, event, log, subject)
        if scope.driver == "gmail-web/v1" and expected_pin is not None:
            return dict(result, gmail_read=facts.get("body_source") in {"plain", "html-as-text"})
        return result

    def ingress_scope(self, alias):
        return Scope(self, alias)

    def route_settings(self, alias):
        """(transport, settings) of a bound route, read without qualifying it. Only for keeping a message that
        arrives while the route is held; nothing read this way is captured until the route qualifies again."""
        need(isinstance(alias, str) and routing.ALIAS.fullmatch(alias), "route-alias")
        route = LocalBindings(self.registry()["bindings"]).routes.get(alias)
        need(route is not None, "unbound-route")
        settings = read_private(self.directory, "settings." + alias + ".json")
        need(isinstance(settings, dict) and settings.get("account") == route["account"]
             and settings.get("peer") == route["conversation"], "connector-route-mismatch")
        return route["transport"], settings

    def intake_state(self, alias, provider_ids):
        """For each provider message ID: `captured`, `waiting` (kept, not yet in its project) or `not-captured`.
        Reads only this host's ledger; a route that is held refuses like any other intake."""
        scope = Scope(self, alias)
        scope.allow(scope.route["project"], "receive")
        result = {}
        with scope.router().transaction() as db:
            for provider_id in provider_ids:
                need(routing.token(provider_id), "provider-message-id")
                rows = db.execute("SELECT receipt FROM inbound WHERE provider_id=?", (provider_id,)).fetchall()
                result[provider_id] = ("captured" if any(row["receipt"] for row in rows)
                                       else "waiting" if rows else "not-captured")
        return result

    def history_page(self, alias, *, first, last, folder, cursor):
        """One explicit operator read on the enrolled receiver. No routing, grants or sends."""
        scope = Scope(self, alias)
        need(scope.driver == "gmail-web/v1" and scope.history_grant and scope.history_grant["originals"],
             "mail-history-disabled")
        project = scope.route["project"]
        scope.allow(project, "receive")
        scope.allow(project, "history-import")
        scope.bind(project, "axel")
        with scope.history() as history:
            return history.mailbox_page(scope.connector, first, last, folder, cursor)

    def authorize_monitor(self, alias):
        scope = Scope(self, alias)
        scope.allow(scope.route["project"], "receive")
        return scope

    def ingress_project(self, root):
        return threads.core.Store(root)

    def ingress_surface(self, root, surface):
        return threads.core._START.Admission(root).surfaces().get(surface)

    def incoming_wake_mandate(self, alias):
        return read_private(self.directory, "incoming-wake." + alias + ".json")

    def pending(self, alias):
        """List only resumable tickets on this currently qualified route."""
        scope = Scope(self, alias)
        with scope.router().transaction() as db:
            rows = db.execute("SELECT ticket, project FROM waiting_ingress WHERE route=? AND pin=? AND receipt IS NULL ORDER BY rowid",
                              (alias, scope.pin))
            waiting = [dict(row) for row in rows if not self.principal_revoked(scope.registry, row["project"])]
            signals = db.execute("SELECT ticket,project FROM incoming_signals WHERE route=? AND pin=? AND settled=0 ORDER BY rowid LIMIT 100",
                                 (alias, scope.pin))
            return {"pending": waiting, "wake": [dict(row) for row in signals
                    if not self.principal_revoked(scope.registry, row["project"])]}

    def resume(self, alias, *, ticket):
        need(isinstance(ticket, str) and re.fullmatch("[0-9a-f]{64}", ticket), "invalid-ingress-ticket")
        scope = Scope(self, alias)
        with scope.router().transaction() as db:
            row = db.execute("SELECT event, receipt, project FROM waiting_ingress WHERE route=? AND pin=? AND ticket=?",
                             (alias, scope.pin, ticket)).fetchone()
            if scope.history_grant and row and row["receipt"] is None and scope.driver == "gmail-web/v1":
                saved = db.execute("SELECT locator, raw FROM waiting_history WHERE ticket=? AND pin=?",
                                   (ticket, scope.pin)).fetchone()
                need(saved is not None, "history-held-original-unavailable")
                scope.connector.observed_inbox = {"id": saved["locator"], "raw": saved["raw"]}
        need(row is not None, "unknown-ingress-ticket")
        scope.allow(row["project"], "receive")
        if row["receipt"] is not None:
            return json.loads(row["receipt"])
        event = json.loads(row["event"])
        need(routing.contract.event_key(event) == ticket, "ingress-ticket-changed")
        return self._capture_event(scope, event, None, None)

    def _capture_event(self, scope, event, log, subject):
        incoming = routing.contract.normalize_event(event)
        bound = LocalBindings(scope.registry["bindings"]).inbound(incoming)
        need(bound["route"] == scope.alias, "incoming-route-mismatch")
        scope.connector_scope()
        # A filing command acts only for the verified Project Owner; in any other mail it is ordinary text.
        command = routing.contract.filing_command(incoming["body"]) if routing.contract.owner_event(incoming) else None
        if command is not None:
            routing.project_id(command["project"])
            if scope.history_grant:
                scope.bind(bound["project"], "axel")
                with scope.history() as history:
                    original = getattr(scope.connector, "observed_inbox", None)
                    history.admit(event, original)
                    history.incoming(event, {"project": bound["project"]}, None, original)
            return filing.file_event(scope, incoming, bound, command, CaptureStore, routing.contract)
        router = scope.router()
        with router.ingress_lock(incoming):
            project = router.capture_project(incoming)
            scope.allow(project, "receive")
            original = getattr(scope.connector, "observed_inbox", None)
            if log is None and scope.closed_axel(project):
                if scope.history_grant:
                    # Refuse before acknowledging when the private spool cannot accept another item.
                    module = sibling("channel-history")
                    need(module.safe_event(event, original), "restricted-history-observation")
                    with router.transaction() as db:
                        pending = db.execute("SELECT count(*) FROM waiting_ingress WHERE receipt IS NULL").fetchone()[0]
                        size = db.execute("SELECT coalesce(sum(length(raw)),0) FROM waiting_history").fetchone()[0]
                        need(pending < 128 and size + len((original or {}).get("raw") or b"") <= 64 * 1024 * 1024,
                             "history-private-queue-full")
                result = router.receive(event)
                need(result["project"] == project, "capture-project-changed")
                if not result.get("capture_receipt"):
                    ticket = result["event_key"]
                    with router.transaction() as db:
                        db.execute("INSERT OR IGNORE INTO waiting_ingress(ticket, route, pin, project, event) VALUES(?,?,?,?,?)",
                                   (ticket, scope.alias, scope.pin, project, routing.canonical(event)))
                        if scope.history_grant and original:
                            raw = original["raw"] if scope.history_grant["originals"] else None
                            db.execute("INSERT OR IGNORE INTO waiting_history VALUES (?,?,?,?)",
                                       (ticket, scope.pin, original["id"], raw))
                            saved = db.execute("SELECT locator, raw FROM waiting_history WHERE ticket=? AND pin=?",
                                               (ticket, scope.pin)).fetchone()
                            need(saved and tuple(saved) == (original["id"], raw), "history-held-message-conflict")
                    return {"status": "waiting-for-project", "project": project, "event_key": ticket,
                            "evidence": scope.evidence}
            else:
                scope.bind(project, "axel")
                if scope.history_grant:
                    with scope.history() as history:
                        history.admit(event, original)
                result = router.receive(event)
                need(result["project"] == scope.project, "capture-project-changed")
                ambiguous = result["status"] == "clarify"
                if not result.get("capture_receipt") or log is not None:
                    log, subject = router.source_log(result, log, subject)
                    result = router.receive_project(event, root=scope.root, session=scope.session, log=log, subject=subject,
                                                    retain_clarification=ambiguous)
            if scope.history_grant and scope.project is not None:
                with router.transaction() as db:
                    origin = db.execute("SELECT log FROM source_logs WHERE event_key=? AND project=?",
                                        (result["event_key"], project)).fetchone()
                with scope.history() as history:
                    history.incoming(event, result, origin[0] if origin else log, getattr(scope.connector, "observed_inbox", None))
            public = {k: result[k] for k in ("status", "event_key", "project", "return_route", "return_pin",
                      "evidence", "capture_receipt", "question") if k in result}
            if "capture_receipt" in public:
                with router.transaction() as db:
                    db.execute("UPDATE waiting_ingress SET event=NULL, receipt=? WHERE ticket=? AND pin=?",
                               (routing.canonical(public), result["event_key"], scope.pin))
                    if scope.history_grant:
                        db.execute("UPDATE waiting_history SET raw=NULL WHERE ticket=? AND pin=?",
                                   (result["event_key"], scope.pin))
            return public

    def clarify(self, alias, *, project, predecessor):
        """The enrolled Main asks about a retained ambiguous input. It admits no substantive Job."""
        scope = Scope(self, alias)
        scope.allow(project, "reply")
        scope.bind(project, "main")
        router = scope.router()
        store = threads.core.Store(scope.root, scope.session)
        try:
            item = threads.History(store).local.get(threads.core.identity(predecessor))
            need(item and item.get("clarification") and item["route"] == alias and item.get("return_pin") == scope.pin,
                 "private-clarification-required")
            with router.transaction() as db:
                row = db.execute("SELECT decision, receipt FROM inbound WHERE event_key=? AND pin=?",
                                 (item.get("event_digest"), scope.pin)).fetchone()
                need(row and row["receipt"] == item["proposal"]["submission"], "clarification-receipt-mismatch")
                original = json.loads(row["decision"])
            need(original["status"] == "clarify" and original["project"] == project
                 and original["question"] == item["clarification"], "clarification-source-mismatch")
            operation = "clarify." + original["event_key"]
            scope.final()
            authored = threads.send(store, dict(event="question", operation="host." + operation,
                                    body=original["question"], predecessor=predecessor, speaker="axel", recipient="owner"))
        finally:
            store.io.close()
        return router.send_project(root=scope.root, session=scope.session, message=authored["id"],
                                   operation=operation, pin=scope.pin, audience="private")

    def send(self, alias, *, project, message, operation, pin, audience):
        scope = Scope(self, alias)
        scope.bind(project, "main")
        need(audience == "private" and pin == scope.pin, "binding-changed")
        return scope.router().send_project(root=scope.root, session=scope.session, message=message,
                                           operation=operation, pin=pin, audience=audience)

    def reply(self, alias, *, project, predecessor, operation, body):
        """Author one Main answer to the retained audience and dispatch that same exchange on replay."""
        scope = Scope(self, alias)
        scope.allow(project, "reply")
        scope.bind(project, "main")
        need(routing.token(operation) and len(operation.encode()) <= 160, "send-operation")
        routing.words(body)
        store = threads.core.Store(scope.root, scope.session)
        try:
            store.require_placement()
            store.require_history()
            parent = threads.History(store).local.get(threads.core.identity(predecessor))
            need(parent and parent["route"] == alias and parent.get("audience") == "private"
                 and parent.get("return_pin") == scope.pin, "predecessor-return-binding")
            scope.final()
            authored = threads.send(store, dict(event="answer", operation="host.reply." + digest([project, operation]),
                                    body=body, predecessor=predecessor, speaker="main", recipient="owner"))
        finally:
            store.io.close()
        return scope.router().send_project(root=scope.root, session=scope.session, message=authored["id"],
                                           operation=operation, pin=scope.pin, audience="private")

    def reply_outside(self, alias, *, project, event_key, message, operation, approval=None, attachments=None):
        """Answer the sender of one captured open message, and only as the connector Plugin's Replies setting allows.

        This is the one place where a reply to anyone but the verified Project Owner is decided. The same
        check runs again inside the final guard immediately before the send key.
        """
        need(attachments is None, "outside-reply-attachment-refused")
        scope = Scope(self, alias)
        scope.allow(project, "reply")
        scope.bind(project, "axel")
        need(routing.token(operation) and len(operation.encode()) <= 160, "send-operation")
        routing.words(message)
        decision, mid = scope.router().inbound_source(event_key)
        need(decision is not None and decision.get("speaker") == "outside" and decision["project"] == project
             and decision["route"] == alias, "outside-reply-source")
        recipient = decision["facts"].get("sender")
        transport = scope.route["transport"]
        # The extension sends only to the enrolled WhatsApp conversation; another WhatsApp sender cannot be answered.
        need(transport in ("email", "sms"), "outside-whatsapp-reply-unavailable")
        valid = connectors.mailbox if transport == "email" else (
            lambda value: re.fullmatch(r"\+[1-9][0-9]{6,14}", value) is not None)
        need(isinstance(recipient, str) and valid(recipient), "outside-reply-recipient")

        def gate():
            scope.outside_reply_allowed(decision, event_key, message, approval)
        gate()
        scope.outside_gate = gate
        packet = dict(project=project, operation="outside." + operation, audience="private", body=message, pin=scope.pin,
                      native_reply={"in_reply_to": mid} if transport == "email" else None, outside={"to": recipient},
                      destination=dict(transport=transport, account=scope.route["account"],
                                       conversation=scope.route["conversation"], owner_peer=scope.route["conversation"]))
        return scope.router().adapter.send_once(digest([project, packet["operation"]]), packet)

    def inspect(self, alias, *, project, operation):
        scope = Scope(self, alias)
        scope.bind(project, "main")
        return scope.router().inspect(project, operation)

    def check(self, alias):
        scope = Scope(self, alias)
        for role in ("axel", "main"):
            scope.bind(scope.route["project"], role)
            scope.lease = None
        return dict(status="ready", route=alias, pin=scope.pin, evidence=scope.evidence)

    def routine_router(self, root, session, route, *, before_send=None):
        need(before_send is None or callable(before_send), "routine-effect-guard")
        scope = Scope(self, route, before_send=before_send)
        matches = [p for p in scope.route["authors"] if scope.registry["projects"][p]["root"] == str(root)]
        need(len(matches) == 1, "unregistered-project")
        scope.allow(matches[0], "notify")
        scope.bind(matches[0], "main", session=session)
        return RoutineRoute(scope)


class Scope:
    def __init__(self, host, alias, *, before_send=None):
        self.host, self.alias = host, alias
        self.before_send = before_send
        self.registry, self.route, settings, self.pin = host.qualification(alias)
        self.evidence = "offline-fixture" if host.trial_factory is not None else "host-connector"
        self.project = self.role = self.session = self.root = self.lease = None
        self.operation = None
        self.registration = None
        factory = host.trial_factory
        self.plugin = host.route_plugin(self.registry, alias, self.route, self.registry["routes"][alias])
        own = self.plugin["folder"] if self.plugin["own"] else None
        if factory is None and self.route["transport"] == "whatsapp" and not own:
            phone = host.plugin_program(self.plugin, "axel-openclaw-phone")
            supervisor = phone.Supervisor(host.directory, alias)
            profile = phone.current_profile(supervisor.inspect, settings["account"], settings["peer"])
            self.connector = phone.open_phone(settings, alias=alias, pin=self.pin, installation=profile["installation_sha256"],
                                              inspect=supervisor.inspect, send_one=supervisor.send_one,
                                              before_effect=self.before_effect, private_directory=private_directory)
            need(host.qualification(alias)[3] == self.pin, "phone-installation-changed")
        elif factory is None and (own or settings.get("driver") == "gmail-web/v1"):
            self.connector = connectors.open_connector(
                self.route["transport"], settings, before_effect=self.before_effect, before_request=self.connector_scope,
                plugin=own)
        else:
            factory = factory or connectors.open_connector
            self.connector = factory(self.route["transport"], settings, before_effect=self.before_effect)
        self.driver = self.registry["routes"][alias]["driver"]
        need(self.connector.driver == self.driver and connectors.provides(self.plugin["folder"])
             == (self.route["transport"], self.driver), "connector-identity")
        self.outside_gate = None
        self.history_grant = self.registry["routes"][alias].get("history")
        if self.history_grant and self.driver == "gmail-web/v1":
            self.connector.retain_original = True
        self.owner_status, owner = host.project_owner(self.registry, self.route)
        self.owner = owner
        if hasattr(self.connector, "owner"):
            self.connector.owner = owner
        if host.trial_factory is None:
            need(getattr(self.connector, "transport_io", None) == "provider", "production-provider-required")
        else:
            need(getattr(self.connector, "transport_io", "injected") == "injected", "trial-transport-required")

    @contextmanager
    def history(self):
        self.final()
        need(self.history_grant and self.project == self.history_grant["project"], "history-project")
        module = sibling("channel-history")
        store = module.core.Store(self.root, self.session)
        try:
            def verify():
                # final() compares the complete reviewed target and all current operation grants.
                self.final()

            yield module.Recorder(store, "Gmail" if self.route["transport"] == "email" else "WhatsApp",
                                  self.route["account"], verify, originals=self.history_grant["originals"],
                                  private_backup=self.history_grant["private_backup"])
        finally:
            store.io.close()

    def allow(self, project, operation):
        self.operation = operation
        registry = self.connector_scope()
        need(project in self.route["authors"], "author-scope")
        need(not self.host.principal_revoked(registry, project), "project-principal-revoked")
        if self.host.uses_project_grants(registry, self.alias):
            need(project in self.route["authors"] and operation in self.host.operation_grants(registry, self.route, project),
                 "project-operation-not-granted")

    def outside_reply_allowed(self, decision, event_key, message, approval):
        """Refuse a reply to anyone but the verified Project Owner unless the connector Plugin's setting allows it.

        The choices come from the project's Plugin list; a missing or invalid value is the default."""
        reg = self.connector_scope()["projects"][decision["project"]]
        root = self.host.root(reg, trial=self.host.trial_factory is not None)
        value = plugin_choice(root, self.plugin["name"], "Replies", REPLY_SETTINGS)
        unverified = plugin_choice(root, self.plugin["name"], "Answer unverified mail", UNVERIFIED_SETTINGS)
        facts = decision["facts"]
        approved = approval is not None and approval == digest([event_key, message])
        need(value != "owner-only", "outside-reply-not-allowed")
        if self.route["transport"] == "email":  # Answer unverified mail is a mail setting; text follows Replies alone
            need(unverified == "by-setting" or (facts.get("sender_verified") is True and not facts.get("owner_claim")),
                 "outside-reply-unverified-sender")
        need(approved or not (facts.get("automatic") or facts.get("list")), "outside-reply-automatic-mail")
        if value == "with-approval":
            need(approved, "outside-reply-approval-required")
        else:  # by-rules: the assistant composes within the owner's written rules
            channel = {"email": "Email", "sms": "SMS", "whatsapp": "WhatsApp"}[self.route["transport"]]
            need(approved or channel_rules_written(root, channel), "outside-reply-rules-unwritten")

    def before_effect(self):
        if self.outside_gate is not None:
            self.outside_gate()
        self.final()
        if self.operation is not None:
            self.allow(self.project, self.operation)
        if self.before_send is not None:
            try:
                self.before_send()
            except Exception:
                raise Error("routine-effect-held") from None

    def connector_scope(self):
        registry, _, _, pin = self.host.qualification(self.alias)
        need(pin == self.pin, "qualification-changed")
        return registry

    def closed_axel(self, project):
        """A missing registered session can wait locally. A revoked or malformed placement cannot capture."""
        need(project in self.route["authors"], "author-scope")
        reg = self.connector_scope()["projects"][project]
        root = self.host.root(reg, trial=self.host.trial_factory is not None)
        agents = root / "_Axis/Agents"
        if os.path.lexists(agents / (reg["axel"] + ".md")):
            return False
        store = threads.core.Store(root)
        try:
            store.path("_Axis/Agents", kind="directory")
            need(store.project_id() == project, "registered-project-id")
            need(not os.path.lexists(agents / (reg["axel"] + ".kill")), "registered-session-revoked")
            admission = threads.core._START.Admission(root)
            allowed = admission.surfaces().get(reg["surface"])
            need(allowed and allowed[0]["serves"] == "User" and allowed[0]["name"] in ("Assistant", "Axel")
                 and allowed[1] is None, "manual-private-surface-required")
            return True
        finally:
            store.io.close()

    def bind(self, project, role, session=None):
        need(project in self.route["authors"], "author-scope")
        registry = self.connector_scope()
        self.project, self.role = project, role
        self.registration = registry["projects"][project]
        self.root = self.host.root(self.registration, trial=self.host.trial_factory is not None)
        self.session = self.registration[role]
        need(session in (None, self.session), "registered-session")
        self.final()

    def final(self):
        registry = self.connector_scope()
        need(self.project is not None and registry["projects"].get(self.project) == self.registration,
             "project-session-changed")
        need(not self.host.principal_revoked(registry, self.project), "project-principal-revoked")
        store = threads.core.Store(self.root, self.session)
        try:
            threads.private_reader(store)
            need(store.project_id() == self.project, "registered-project-id")
            lines = store.io.marker_body().splitlines()
            hosts = [line[6:] for line in lines if line.startswith("host: ")]
            need(len(hosts) == 1 and hosts[0].strip() and "openclaw" not in hosts[0].casefold(), "host-chat-admission-unavailable")
            admission = threads.core._START.Admission(self.root)
            allowed = admission.surfaces().get(self.registration["surface"])
            need(allowed and allowed[0]["name"] in ("Assistant", "Axel") and allowed[0]["serves"] == "User"
                 and allowed[1] is None, "manual-private-surface-required")
            if self.role == "main":
                store.require_main()
                placement = store.require_placement()
                activation = placement["activation"]
            else:
                need(lines[0].startswith(("Axel: ", "Assistant: "))
                     and [line for line in lines if line.startswith("surface: ")] == ["surface: " + self.registration["surface"]],
                     "capture-session-scope")
                activation = None
            identity = store.io.lease[:2], activation
            need(self.lease is None or self.lease == identity, "session-replaced")
            self.lease = identity
        finally:
            store.io.close()

    def router(self):
        return HostRouter(self)


class ReviewedBindings(LocalBindings):
    def __init__(self, config, host):
        super().__init__(config)
        self.host = host

    def check_revocation(self, project, route):
        registry = self.host.registry()
        need(registry["bindings"]["owner"] == self.owner and not self.host.principal_revoked(registry, project),
             "project-principal-revoked")

    def qualified(self, route):
        route = super().qualified(route)
        _, _, _, pin = self.host.qualification(route["route"])
        return dict(route, pin=pin)


class ConnectorAdapter:
    driver = "scoped-local-operator/v1"

    def __init__(self, directory, contract, scope):
        self.scope = scope
        self.evidence = scope.evidence
        self.handoffs = handoff.LocalHandoff(directory, contract)
        with closing(sqlite3.connect(self.handoffs.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS terminal_failures (
                intent TEXT PRIMARY KEY, packet_digest TEXT NOT NULL, reason TEXT NOT NULL, observed TEXT NOT NULL)""")

    def failure(self, intent, packet):
        with closing(sqlite3.connect(self.handoffs.path)) as db:
            row = db.execute("SELECT packet_digest,reason,observed FROM terminal_failures WHERE intent=?", (intent,)).fetchone()
        if row is not None:
            need(row[0] == digest(packet), "failure-packet-conflict")
            return {"reason": row[1], "observed": row[2]}

    def provider_error(self, intent, packet, exc):
        reason = str(exc)
        # A connector Plugin names the provider's own final failure states; they are recorded once, never retried.
        plugin = getattr(self.scope, "plugin", None)
        terminal = getattr(connectors.connector_module(plugin["folder"]), "TERMINAL_FAILURES", ()) if plugin else ()
        if reason in terminal:
            with closing(sqlite3.connect(self.handoffs.path)) as db, db:
                db.execute("INSERT OR IGNORE INTO terminal_failures VALUES (?,?,?,?)",
                           (intent, digest(packet), reason, routing.timestamp()))
            self.record(intent, packet, "failed")
            raise Error(reason) from None


    def record(self, intent, packet, state, observation=None):
        if getattr(self.scope, "history_grant", None):
            with self.scope.history() as history:
                original = getattr(self.scope.connector, "observed_sent", None) if observation else None
                history.outgoing(intent, packet, state, observation, original)
            if state == "prepared" and self.scope.driver == "gmail-web/v1":
                self.scope.connector.history_submitted = lambda: self.record(intent, packet, "submitted")

    def send(self, intent, packet):
        scope = self.scope
        scope.final()
        need(scope.role == "main" and packet["project"] == scope.project
             and packet["route"] == scope.alias and packet["pin"] == scope.pin, "outbound-scope")
        self.record(intent, packet, "prepared")
        self.handoffs.send(intent, packet)
        claim = self.handoffs.take(intent, digest(packet))
        if claim["status"] != "taken":
            return
        scope.final()
        try:
            with filing.principal_fence(scope):
                observed = scope.connector.send(intent, claim["packet"])
        except Error:
            self.record(intent, packet, "unknown")
            raise
        except Exception as exc:
            self.provider_error(intent, packet, exc)
            # Side effects may have crossed the provider boundary. Only positive evidence can advance the ledger.
            self.record(intent, packet, "unknown")
            return
        if observed is not None:
            scope.final()
            self.handoffs.observe(intent, observed)
            self.record(intent, packet, observed["state"], observed)
        else:
            self.record(intent, packet, "unknown")

    def send_once(self, intent, packet):
        """An outside reply through the same take-once record as every other effect: one operation, one send.

        A repeat of a sent operation returns its receipt; one whose send reached the final guard without evidence
        stays uncertain. A connector refusal raised before the final guard released nothing, so the claim is
        returned and the same operation may be tried again."""
        self.record(intent, packet, "prepared")
        self.handoffs.send(intent, packet)
        prior = self.handoffs.lookup(intent)
        if prior is not None:
            self.record(intent, packet, prior["state"], prior)
            return dict(prior, state=prior["state"])
        claim = self.handoffs.take(intent, digest(packet))
        if claim["status"] != "taken":
            return {"intent": intent, "state": "uncertain"}
        reached = []
        guard = self.scope.before_effect

        def at_the_key():
            reached.append(True)
            guard()
        connector = self.scope.connector
        connector.before_effect = at_the_key
        try:
            observed = connector.send(intent, claim["packet"])
        except Exception:
            if not reached:
                with closing(sqlite3.connect(self.handoffs.path)) as db, db:
                    db.execute("UPDATE handoffs SET taken=0 WHERE intent=? AND provider_id IS NULL", (intent,))
            else:
                self.record(intent, packet, "unknown")
            raise
        finally:
            connector.before_effect = guard
        if observed is None:
            self.record(intent, packet, "unknown")
            return {"intent": intent, "state": "uncertain"}
        receipt = {"intent", "packet_digest", "transport", "account", "conversation", "audience", "provider_id",
                   "state", "observed"}
        if receipt <= set(observed):  # a full provider receipt is recorded; a partial one only answers this call
            self.handoffs.observe(intent, observed)
            self.record(intent, packet, observed["state"], observed)
        else:
            self.record(intent, packet, "unknown")
        return observed

    def refresh(self, intent, packet):
        failure = self.failure(intent, packet)
        if failure is not None:
            raise Error(failure["reason"])
        with closing(sqlite3.connect(self.handoffs.path)) as db:
            row = db.execute("SELECT taken,provider_id,state FROM handoffs WHERE intent=?", (intent,)).fetchone()
        if not row or not row[0] or row[2] == "acknowledged":
            return
        self.scope.final()
        try:
            observed = self.scope.connector.lookup(intent, packet, provider_id=row[1])
        except Error:
            raise
        except Exception as exc:
            self.provider_error(intent, packet, exc)
            return
        if observed is not None:
            self.scope.final()
            self.handoffs.observe(intent, observed)
            self.record(intent, packet, observed["state"], observed)

    def lookup(self, intent):
        return self.handoffs.lookup(intent)


class CaptureSession(threads.core._START.Session):
    """Add the operator fence at the existing project writer's lease checks."""
    def __init__(self, scope):
        self.scope = scope
        super().__init__(scope.root, scope.session)

    def guard(self, *args, **kwargs):
        self.scope.final()
        super().guard(*args, **kwargs)


class CaptureStore(threads.core.Store):
    def __init__(self, scope):
        self.scope = scope
        super().__init__(scope.root, scope.session)

    def guard(self):
        self.scope.final()
        super().guard()


class HostRouter(routing.Router):
    """Internal adapter to the unchanged capture, immutable packet and delivery state machines."""
    expose_fixture_id = False

    def __init__(self, scope):
        self.scope = scope
        self.evidence = scope.evidence
        self.evidence_label = "Offline fixture" if scope.host.trial_factory else "Qualified host connector"
        self.notification_prefix = "host."
        state = scope.host.directory / ("trial-ledger" if scope.host.trial_factory else "connector-ledger")
        state.mkdir(mode=0o700, exist_ok=True)
        private_directory(state)
        # A service-owned empty or existing ledger may only contain ordinary private state.
        for entry in state.iterdir():
            try:
                info = entry.lstat()
            except FileNotFoundError:
                continue  # Another SQLite writer may already have committed and removed its journal.
            need(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1,
                 "unsafe-ledger-file")
        super().__init__(state, scope.registry["bindings"],
                         adapter_factory=lambda d, c: ConnectorAdapter(d, c, scope))

        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS waiting_ingress (
                ticket TEXT PRIMARY KEY, route TEXT NOT NULL, pin TEXT NOT NULL, project TEXT NOT NULL,
                event TEXT, receipt TEXT)""")
            if scope.history_grant:
                db.execute("""CREATE TABLE IF NOT EXISTS waiting_history (
                    ticket TEXT PRIMARY KEY, pin TEXT NOT NULL, locator TEXT NOT NULL, raw BLOB)""")
            db.execute("""CREATE TABLE IF NOT EXISTS incoming_signals (
                ticket TEXT PRIMARY KEY, route TEXT NOT NULL, pin TEXT NOT NULL, project TEXT NOT NULL,
                settled INTEGER NOT NULL DEFAULT 0)""")

    def binding_type(self, config):
        return ReviewedBindings(config, self.scope.host)

    @contextmanager
    def ingress_lock(self, event):
        """Serialize replay across the project queue write and its private ledger receipt, including other processes."""
        import fcntl
        key = routing.contract.event_key(event)
        path = self.path.parent / ("ingress-" + key[:2] + ".lock")
        fd = os.open(path, os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CREAT | os.O_RDWR, 0o600)
        try:
            info = os.fstat(fd)
            need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid()
                 and not info.st_mode & 0o077, "unsafe-ingress-lock")
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def capture_project(self, normalized_event):
        # Resolve only the owning project before validating its session. Persist words through receive_project.
        route = self.bindings.inbound(normalized_event)
        key = routing.contract.event_key(normalized_event)
        with self.transaction() as db:
            saved = db.execute("SELECT fingerprint,pin,decision FROM inbound WHERE event_key=?", (key,)).fetchone()
            if saved:
                need(saved["fingerprint"] == digest(normalized_event) and saved["pin"] == route["pin"],
                     "event-content-conflict")
                return json.loads(saved["decision"])["project"]
            target, _ = self._resolve(db, normalized_event, route)
            return target["project"] if target else route["project"]

    def source_log(self, decision, supplied_log, supplied_subject):
        """Reserve the project source before writing it; recover a completed write by exact content."""
        scope = self.scope
        scope.final()
        key = decision["event_key"]
        need(scope.role == "axel" and scope.project == decision["project"], "capture-project")
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS host_origins (
                event TEXT PRIMARY KEY, project TEXT NOT NULL, session TEXT NOT NULL,
                log TEXT NOT NULL, subject TEXT NOT NULL, managed INTEGER NOT NULL, written INTEGER NOT NULL, UNIQUE(project, log))""")
            if db.execute("SELECT 1 FROM host_origins WHERE event=?", (key,)).fetchone() is None:
                candidate = supplied_log or threads.core.stamp()
                # Independent incoming events can share a millisecond on the same project.
                while db.execute("SELECT 1 FROM host_origins WHERE project=? AND log=?", (scope.project, candidate)).fetchone():
                    need(supplied_log is None, "capture-log-conflict")
                    candidate = threads.core._START.advance(candidate)
                db.execute("INSERT INTO host_origins VALUES (?,?,?,?,?,?,0)",
                           (key, scope.project, scope.session, candidate, supplied_subject or "Private message via " + scope.alias,
                            int(supplied_log is None)))

        class Occupied(Exception):
            pass

        session = CaptureSession(scope)
        try:
            for _ in range(1000):
                with self.transaction() as db:
                    row = db.execute("SELECT * FROM host_origins WHERE event=?", (key,)).fetchone()
                    need(row["project"] == scope.project and row["session"] == scope.session, "capture-origin-session")
                    candidate, subject = row["log"], row["subject"]
                    need(supplied_log in (None, candidate) and supplied_subject in (None, subject), "capture-log-conflict")
                    if not row["managed"]:
                        return candidate, subject
                    content = ("Private message observed by Axel\n\nby: Axel\nsession: " + scope.session
                               + "\nroute: " + scope.alias + "\nevent: " + key + "\nobserved: " + decision["observed"]
                               + "\nevidence: " + scope.evidence + "\n")
                    existing = session.read("_Axis/Logs/" + candidate + ".md", optional=True)
                    if existing == content:
                        db.execute("UPDATE host_origins SET written=1 WHERE event=?", (key,))
                        return candidate, subject
                    need(not row["written"], "capture-origin-changed")

                    def exact_log(minted):
                        if minted != candidate:
                            raise Occupied(minted)
                        return content

                    scope.final()
                    try:
                        session.record("Logs", exact_log, initial=candidate, renew_lease=False)
                    except Occupied as collision:
                        next_id = str(collision)
                        while db.execute("SELECT 1 FROM host_origins WHERE project=? AND log=?", (scope.project, next_id)).fetchone():
                            next_id = threads.core._START.advance(next_id)
                        db.execute("UPDATE host_origins SET log=? WHERE event=?", (next_id, key))
                    else:
                        db.execute("UPDATE host_origins SET written=1 WHERE event=?", (key,))
                        return candidate, subject
            raise Error("capture-origin-collision-limit")
        finally:
            session.close()

    def prepare(self, project, operation, **packet):
        # A verified inbound parent binds a same-thread reply. A new conversation needs its own grant.
        if self.scope.operation is None:
            effect = "reply" if packet.get("reply_event") else "notify"
            self.scope.allow(project, effect)
        return super().prepare(project, operation, **packet)

    def _project_root(self, root, route=None, session=None):
        self.scope.final()
        need(Path(root) == self.scope.root and session == self.scope.session, "registered-project-session")
        if route is not None:
            need(self.scope.role == "axel" and route["route"] == self.scope.alias, "capture-route-scope")
        else:
            need(self.scope.role == "main", "main-session-required")
        return self.scope.root

    def _capture_store(self, threads_module, root, route, session):
        self._project_root(root, route, session)
        return CaptureStore(self.scope)

    def _current_binding(self, row):
        value = super()._current_binding(row)
        need(row["project"] == self.scope.project and value["route"] == self.scope.alias
             and row["pin"] == self.scope.pin, "send-outside-route")
        return value

    def inspect(self, project, operation):
        self.scope.final()
        with self.transaction() as db:
            row = self._send_row(db, project, operation)
            self._current_binding(row)
            packet = json.loads(row["packet"])
        result = dict(super().inspect(project, operation), pin=row["pin"],
                      body_sha256=hashlib.sha256(packet["body"].encode("utf-8")).hexdigest())
        failure = self.adapter.failure(row["intent"], self._delivery_packet(row))
        if failure is not None:
            result["provider_failure"] = failure
        return result

    def reconcile(self, project, operation):
        self.scope.final()
        with self.transaction() as db:
            row = self._send_row(db, project, operation)
            packet = self._delivery_packet(row)
        if row["state"] != "prepared":
            self.adapter.refresh(row["intent"], packet)
        return super().reconcile(project, operation)


class RoutineRoute:
    """For the trusted routine supervisor after its own Job/revision/authority checks."""
    def __init__(self, scope):
        self.scope = scope
        self.evidence = scope.evidence
        self._router = scope.router()

    def validate_project(self, root):
        self.scope.final()
        need(Path(root) == self.scope.root, "unregistered-project")
        return self.scope.root

    _fixture_project = validate_project

    def route_pin(self, project, route, audience="private"):
        self.scope.final()
        need((project, route) == (self.scope.project, self.scope.alias), "routine-scope")
        if audience == "owner-only-group":
            return self._router.route_pin(project, route, audience)
        need(audience == "private" and self.scope.route["audience"] == "private", "routine-scope")
        return self.scope.pin

    def route_audience_version(self, project, route):
        self.route_pin(project, route, "owner-only-group")
        return self._router.route_audience_version(project, route)

    def prepare(self, project, operation, **packet):
        self.route_pin(project, packet["route"], packet["audience"])
        return self._router.prepare(project, operation, **packet)

    def deliver(self, project, operation):
        self._router.inspect(project, operation)
        return self._router.deliver(project, operation)

    def reconcile(self, project, operation):
        return self._router.reconcile(project, operation)

    def inspect(self, project, operation):
        return self._router.inspect(project, operation)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-dir", required=True)
    parser.add_argument("command", choices=("init-ledger", "status", "check", "inspect", "capture", "ingest", "send", "reply", "clarify", "pending", "resume",
                                            "inspect-filing", "revoke-principal", "reply-outside", "history-page"))
    parser.add_argument("route", nargs="?")
    args = parser.parse_args(argv)
    try:
        host = Host(args.host_dir)
        need((args.route is None) == (args.command == "init-ledger"), "route-argument")
        if args.command == "init-ledger":
            host.ledger_identities(initialize=True)
            result = {"status": "ledger-initialized"}
        elif args.command in ("status", "check", "pending"):
            result = getattr(host, args.command)(args.route)
        else:
            value = routing.read_json(sys.stdin)
            expected = {"history-page": ("first", "last", "folder", "cursor"),
                        "inspect-filing": ("project", "filing_id"),
                        "revoke-principal": ("project", "event_key", "pin", "submission"), "resume": ("ticket",), "clarify": ("project", "predecessor"), "ingest": ("wire",), "reply": ("project", "predecessor", "operation", "body"),
                        "capture": ("wire", "log", "subject"), "inspect": ("project", "operation"),
                        "send": ("project", "message", "operation", "pin", "audience"),
                        # An approved outside reply names the owner's approval digest of [event_key, message].
                        "reply-outside": ("project", "event_key", "message", "operation") + (
                            ("approval",) if isinstance(value, dict) and "approval" in value else ())}[args.command]
            fields(value, expected, "command-fields")
            result = getattr(host, args.command.replace("-", "_"))(args.route, **value)
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception as exc:
        # Provider and OS exceptions can contain addresses, private paths or authentication material.
        reason = str(exc) if isinstance(exc, Error) and re.fullmatch("[a-z0-9-]{1,80}", str(exc)) else "input-storage-or-host-unavailable"
        print(json.dumps(dict(status="unavailable", reason=reason)))
        return 2


if __name__ == "__main__":
    sys.exit(main())
