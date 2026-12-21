#!/usr/bin/env python3
"""Connect Gmail: the whole set-up of the assistant's dedicated Gmail mailbox, run by Main on the owner's word.

Each run does the next steps it can and stops where the owner must act, saying what to tell them. Run it again
after they have. It never repeats a sign-in or a send: every finished step is recorded in the private service
directory and a resumed run starts after it. Everything it writes comes from project records (the project's
dedicated mailbox, its Project Owner file and its sessions), never from message text.

    python3 -B _Axis/Plugins/axis-gmail/axel-gmail-connect.py --root . --session MAIN_SESSION --route ROUTE next

`status` shows the recorded steps without doing anything. `approve-service PREVIEW` records the owner's yes to
the OpenClaw profile change it previewed. The first run also takes --assistant, the OpenClaw profile options and,
optionally, --service and --runtime."""
import argparse
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
import contextlib
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
CORE = HERE.parents[1] / "Resources"  # this Plugin sits in _Axis/Plugins/{name}/


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


api = load(CORE / "axel-host.py", "axel_host_connect")
need = api.need
connectors = api.connectors
SCHEMA = "axis.axel-gmail-connect/v1"
DRIVER = "gmail-web/v1"
OPERATIONS = ("receive", "reply")  # what the project grants this route before the monitor starts
INTERVAL_SECONDS = 60
OPENCLAW_ENTRY = "plugins.entries.axis-axel-gateway.config"
STALE = ("qualification-target", "qualification-expired", "qualification-evidence")  # a review that no longer fits
STEPS = ("project", "service", "registry", "sign-in", "mailbox", "settings", "binding", "grants",
         "challenge", "answer", "review", "openclaw", "monitor")
NO_SHELL = ("The assistant's mailbox needs Axis to run its gateway program, and this host does not allow it. "
            "Your desk and local assistant keep working. Open this project once in an Axis host that can run "
            "programs on this computer, and I will finish there.")


class Continued(Exception):
    """This run continued in the operator copy; `code` is that run's exit status."""

    def __init__(self, code):
        super().__init__("continued")
        self.code = code


class Wait(Exception):
    """The owner (or Main) must act before the next step: `say` is what Main tells them."""

    def __init__(self, step, say, **facts):
        super().__init__(step)
        self.step, self.say, self.facts = step, say, facts


def digest(value):
    return connectors.digest(value)


def write_private(directory, name, value, *, exclusive=False):
    """Write one 0600 JSON file atomically in a private directory; an exclusive write never replaces a file."""
    data = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    with tempfile.NamedTemporaryFile("w", dir=directory, prefix=".connect-", delete=False, encoding="utf-8") as out:
        temporary = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
            if exclusive:
                os.link(temporary, directory / name)
            else:
                os.replace(temporary, directory / name)
        finally:
            temporary.unlink(missing_ok=True)


def capture_json(function, argv, **kwargs):
    """Run another program's main() in this process and read its one JSON line."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = function(argv, **kwargs)
    text = out.getvalue().strip().splitlines()
    return code, (json.loads(text[-1]) if text else {})


class Connect:
    def __init__(self, args, argv=(), *, browser_factory=None, services=None, config_runner=None, now=time.time,
                 runtime_runner=None, monitor_start=None, monitor_renew=None):
        self.args, self.argv = args, list(argv)
        self.monitor_start, self.monitor_renew = monitor_start, monitor_renew
        self.browser_factory, self.services, self.config_runner = browser_factory, services, config_runner
        self.now = now
        self.runtime_runner = runtime_runner
        self.root = Path(args.root).resolve()
        self.service = Path(os.path.abspath(os.path.expanduser(args.service)))
        self.route = args.route
        need(isinstance(self.route, str) and api.routing.ALIAS.fullmatch(self.route), "route-alias")
        self.state = {"schema": SCHEMA, "route": self.route, "done": {}, "options": {}}
        self.plugin = lambda name: load(HERE / (name + ".py"), name.replace("-", "_") + "_connect")

    # The record of finished steps lives beside the route in the private service directory.
    def load_state(self):
        path = self.service / ("connect." + self.route + ".json")
        if path.exists():
            saved = api.read_private(self.service, path.name)
            need(saved.get("schema") == SCHEMA and saved.get("route") == self.route, "connect-record-unreadable")
            self.state = saved

    def save_state(self):
        if self.service.is_dir():
            write_private(self.service, "connect." + self.route + ".json", self.state)

    def done(self, step, **facts):
        self.state["done"][step] = facts
        self.save_state()
        return facts

    def option(self, name, value):
        """A first-run option is kept; a later run may repeat it only unchanged."""
        kept = self.state["options"].get(name)
        if value is None:
            return kept
        need(kept in (None, value), "connect-option-changed-" + name.replace("_", "-"))
        self.state["options"][name] = value
        return value

    # 1-3 and the caller: only Main of the project, on the owner's word, never the assistant.
    def who(self):
        need(api.OPERATOR_UNDER_OWNER_LOGIN, "separate-operator-account-required")
        marker = self.root / "_Axis/Agents" / (self.args.session + ".md")
        need(api.routing.MESSAGE.fullmatch(self.args.session or "") and marker.is_file(), "main-session-required")
        first = marker.read_text(encoding="utf-8").splitlines()[0]
        need(not first.startswith(("Assistant:", "Axel:")), "assistant-cannot-set-up-its-own-mail")
        need(first.startswith("Main:"), "main-session-required")

    def project(self, *, inspect=False):
        accounts = load(CORE / "assistant-accounts.py", "assistant_accounts_connect")
        owners = load(CORE / "axel-project-owner.py", "axel_project_owner_connect")
        store = accounts.core.Store(self.root)
        try:
            pid = store.project_id()
            rows, _ = accounts.accounts(store.io.read(accounts.PATH, optional=True) or "")
        finally:
            store.io.close()
        account, method = rows.get("email", ("", ""))
        need(method == "google-workspace" and connectors.mailbox(account), "assistant-mailbox-not-recorded")
        status, values = owners.read(self.root)
        need(status == "present" and values["email"], "project-owner-email-not-recorded")
        assistant = self.option("assistant", self.args.assistant)
        need(assistant and api.routing.MESSAGE.fullmatch(assistant), "assistant-session-required")
        marker = self.root / "_Axis/Agents" / (assistant + ".md")
        need(marker.is_file(), "assistant-session-required")
        lines = marker.read_text(encoding="utf-8").splitlines()
        need(lines[0].startswith(("Assistant:", "Axel:")), "assistant-session-required")
        surfaces = [line[9:].strip() for line in lines if line.startswith("surface: ")]
        need(len(surfaces) == 1 and api.routing.ALIAS.fullmatch(surfaces[0]), "assistant-surface-required")
        facts = dict(project=pid, root=str(self.root), account=account, peer=values["email"],
                     main=self.args.session, assistant=assistant, surface=surfaces[0])
        if inspect:
            return facts
        kept = self.state["done"].get("project")
        if kept is not None and kept != facts and set(kept) == set(facts) \
                and all(kept[k] == facts[k] for k in facts if k != "main"):
            # Every start has a new Session ID: the current Main takes the recorded one's place once its lease holds,
            # and the registry step runs again to re-register it in the route's project entry.
            self.main_lease()
            self.state["done"].pop("registry", None)
        else:
            need(kept is None or kept == facts, "project-records-changed")
        return self.done("project", **facts)

    def main_lease(self):
        """The current Main's lease: its Main Marker, written within the hour, no kill tombstone, and the project's
        session flag naming it."""
        sid = self.args.session
        marker = self.root / "_Axis/Agents" / (sid + ".md")
        need(marker.is_file() and not marker.is_symlink() and not marker.with_suffix(".kill").exists(),
             "main-lease-not-current")
        lines = marker.read_text(encoding="utf-8", errors="replace").splitlines()
        need(lines[:3] == ["Main: session", "", "session: " + sid] and 0 <= time.time() - marker.stat().st_mtime < 3600,
             "main-lease-not-current")
        flag = self.root / "_Axis/Flags/session-id"
        need(flag.is_file() and not flag.is_symlink()
             and (flag.read_text(encoding="utf-8", errors="replace").splitlines() or [""])[0].strip() == sid,
             "main-lease-not-current")

    # The gateway code runs from an operator copy outside every project; the project's own copy installs it.
    def runtime(self):
        """Run from the operator copy: from a project, install (or check) that copy and continue there."""
        base = Path(os.path.abspath(os.path.expanduser(self.args.runtime)))
        if base.resolve() in HERE.parents or not (self.root in HERE.parents or self.args.install_runtime):
            return
        source = HERE.parents[1]  # the _Axis folder this program came with
        files = sorted(p for folder in (source / "Resources", source / "Plugins/axis-gmail")
                       for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                       and not p.name.startswith("."))
        manifest = {str(p.relative_to(source)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
        version = digest(manifest)[:16]
        target = base / version
        need(self.root not in base.parents and base != self.root, "runtime-inside-project")
        if not target.exists():
            base.mkdir(mode=0o700, parents=True, exist_ok=True)
            staging = Path(tempfile.mkdtemp(dir=base, prefix=".install-"))
            for p in files:
                copy = staging / "_Axis" / p.relative_to(source)
                copy.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                shutil.copyfile(p, copy)
                os.chmod(copy, 0o600)
            os.rename(staging, target)
        installed = target / "_Axis"
        check = {str(p.relative_to(installed)): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in installed.rglob("*") if p.is_file()}
        need(check == manifest, "runtime-copy-changed")
        # Continue in the installed copy, so the gateway never runs code a project can change.
        program = installed / "Plugins/axis-gmail" / Path(__file__).name
        if getattr(self.args, "action", None) == "stage-runtime":
            return dict(status="staged", version=version, monitor=False, mailbox_access=False)
        argv = [sys.executable, "-I", "-B", str(program), *(a for a in self.argv if a != "--install-runtime")]
        if self.runtime_runner is not None:
            raise Continued(self.runtime_runner(argv))
        os.execv(sys.executable, argv)

    def service_directory(self):
        project = self.state["done"]["project"]
        need(self.service.is_absolute() and self.root not in self.service.parents and self.service != self.root
             and self.service not in self.root.parents, "service-directory-inside-project")
        if not self.service.exists():
            self.service.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            os.mkdir(self.service, 0o700)
        api.private_directory(self.service)
        self.save_state()
        api.Host(self.service).ledger_identities(initialize=True)
        return self.done("service", path=str(self.service), project=project["project"])

    def registry(self):
        p = self.state["done"]["project"]
        host = api.Host(self.service)
        gateway = load(CORE / "axel-gateway-map.py", "axel_gateway_map_connect")
        registration = dict(root=p["root"], main=p["main"], axel=p["assistant"], surface=p["surface"])
        if not (self.service / "registry.json").exists():
            write_private(self.service, "registry.json", {
                "schema": "axis.axel-host/v1",
                "bindings": {"mode": "local-operator", "home": p["project"], "owner": "local-owner",
                             "accounts": [{"transport": "email", "account": p["account"], "dedicated": True}],
                             "routes": []},
                "projects": {p["project"]: registration}, "routes": {}}, exclusive=True)
        registry = host.registry()
        current = registry["projects"].get(p["project"])
        if isinstance(current, dict) and current != registration and set(current) == set(registration) \
                and all(current[k] == registration[k] for k in registration if k != "main"):
            # Re-register the current Main in the route's project entry, after checking its lease; nothing else changes.
            self.main_lease()
            registry["projects"][p["project"]] = registration
            write_private(self.service, "registry.json", registry)
            registry = host.registry()
        need(registry["projects"].get(p["project"]) == registration, "registry-project-differs")
        rows = api.LocalBindings(registry["bindings"]).routes
        if self.route in rows:
            row = rows[self.route]
            need(row["transport"] == "email" and row["account"] == p["account"] and row["conversation"] == p["peer"]
                 and row["project"] == p["project"] and registry["routes"][self.route]["driver"] == DRIVER,
                 "registry-route-differs")
        else:
            need(registry["bindings"]["accounts"].count({"transport": "email", "account": p["account"],
                                                         "dedicated": True}) == 1, "registry-account-missing")
            request = {"action": "bind", "driver": DRIVER, "binding": {
                "route": self.route, "transport": "email", "account": p["account"], "conversation": p["peer"],
                "audience": "private", "project": p["project"], "authors": [p["project"]], "senders": [p["peer"]],
                "qualified": False}}
            preview = gateway.change(host, request)
            gateway.change(host, request, preview["preview"])
        return self.done("registry", mode=host.registry()["routes"][self.route]["mode"])

    def enroll(self, *extra):
        enroll = self.plugin("axel-gmail-enroll")
        options = []
        for name, flag in (("cli", "--cli"), ("openclaw_home", "--openclaw-home"), ("state_dir", "--state-dir"),
                           ("config", "--config"), ("browser_profile", "--browser-profile")):
            value = self.option(name, getattr(self.args, name))
            if value:
                options += [flag, value]
        argv = ["--host-dir", str(self.service), "--route", self.route, *options, *extra]
        return capture_json(enroll.main, argv, browser_factory=self.browser_factory)

    def sign_in(self):
        if (self.service / "gmail-session.json").exists():
            return self.done("sign-in", opened=False)
        code, result = self.enroll()
        need(code == 0 and result.get("status") == "ready-for-owner-sign-in", result.get("reason", "gmail-sign-in-unavailable"))
        code, result = self.enroll("--sign-in")
        need(code == 0 and result.get("status") == "sign-in-opened", "gmail-sign-in-unavailable")
        self.done("sign-in", opened=True)
        raise Wait("owner-sign-in", "A browser window is open on Google's sign-in page. Please sign in there to the "
                   "assistant's mailbox, " + self.state["done"]["project"]["account"] + ", and tell me when you have.")

    def mailbox(self):
        code, result = self.enroll("--verify")
        if code != 0 or result.get("status") not in ("mailbox-verified", "existing-verified"):
            reason = result.get("reason")
            if reason == "gmail-web-signed-out":
                raise Wait("owner-sign-in", "Please sign in to Axel’s dedicated mailbox in its isolated browser.")
            if reason in ("gmail-web-unavailable", "gmail-web-timeout"):
                raise Wait("browser-unavailable", "Check the isolated gateway and browser. Sign-in is unverified.")
            if reason == "gmail-web-tab-unavailable":
                raise Wait("mailbox-tab", "Open Gmail in the existing isolated browser for this mailbox.")
            if reason == "gmail-web-editor-open":
                raise Wait("open-editor", "Please check the open draft in the isolated browser. Axis left it untouched.")
            if reason in ("gmail-web-second-account", "gmail-primary-mailbox-mismatch"):
                raise Wait("mailbox-mismatch", "Check the dedicated account and browser profile before continuing.")
            raise Wait("mailbox-unverified", "Check the local registration and the Gmail page in the isolated browser.")
        session = self.service / "gmail-session.json"
        pin = result.get("session_sha256") or hashlib.sha256(connectors.io.private_bytes(session, 16384)).hexdigest()
        return self.done("mailbox", account=result["account"], session_ref=str(session), session_sha256=pin)

    def settings(self):
        p, m = self.state["done"]["project"], self.state["done"]["mailbox"]
        value = {"account": p["account"], "peer": p["peer"], "dedicated": True, "driver": DRIVER,
                 "authserv_id": "mx.google.com", "session_ref": m["session_ref"], "session_sha256": m["session_sha256"]}
        name = "settings." + self.route + ".json"
        if (self.service / name).exists():
            need(api.read_private(self.service, name) == value, "route-settings-differ")
        else:
            write_private(self.service, name, value, exclusive=True)
        return self.done("settings", sha256=digest(value))

    def binding(self):
        host = api.Host(self.service)
        gateway = load(CORE / "axel-gateway-map.py", "axel_gateway_map_connect")
        if host.registry()["routes"][self.route]["mode"] == "pending":
            request = {"action": "enroll", "old_route": self.route}
            gateway.change(host, request, gateway.change(host, request)["preview"])
        registry = host.registry()
        need(registry["routes"][self.route]["mode"] == "reviewed", "route-not-enrolled")
        pin = api.LocalBindings(registry["bindings"]).routes[self.route]["pin"]
        return self.done("binding", fingerprint=pin)

    def grants(self):
        p, pin = self.state["done"]["project"], self.state["done"]["binding"]["fingerprint"]
        host = api.Host(self.service)
        registry = host.registry()
        row = api.LocalBindings(registry["bindings"]).routes[self.route]
        missing = [op for op in OPERATIONS if op not in host.operation_grants(registry, row, p["project"])]
        if missing:
            commands = []
            for op in missing:
                commands.append("python3 -B _Axis/Resources/axel-setup.py --root . --session " + p["main"]
                                + " request email " + self.route + " " + op + " --origin axel")
                commands.append("python3 -B _Axis/Resources/axel-project-grants.py --root . --session " + p["main"]
                                + " grant email " + self.route + " " + pin + " " + p["surface"] + " " + op)
            raise Wait("project-grants", "Before the mailbox is checked, this project grants the route: receive mail "
                       "and reply in the same conversation. The route's fingerprint is " + pin[:16] + ". Shall I "
                       "record both?", main_commands=commands)
        return self.done("grants", operations=list(OPERATIONS))

    def pilot(self):
        return self.plugin("axel-gmail-pilot")

    def operation(self):
        return "connect-" + str(self.state.setdefault("attempt", 1))

    def mailbox_connector(self):
        host = api.Host(self.service)
        registry, row, _, settings, _ = host.describe(self.route)
        status, owner = host.project_owner(registry, row)
        need(status == "present", "project-owner-unverified")
        guard = lambda: None
        return connectors.open_connector("email", settings, before_effect=guard, services=self.services,
                                         before_request=guard, owner=owner)

    def find(self, match):
        """The newest inbox message of the last day that `match` accepts, as its Gmail ID, or None."""
        connector = self.mailbox_connector()
        ids, _ = connector.recent(1)
        for gid in reversed(ids):
            try:
                event = connector.receive({"message": gid})
            except connectors.ProviderError as exc:
                if str(exc) in {"gmail-web-timeout", "gmail-web-unavailable", "gmail-web-signed-out",
                                "gmail-web-page-unexpected", "gmail-primary-mailbox-mismatch"}:
                    raise
                continue
            if match(event):
                return gid
        return None

    def show_challenge(self, shown):
        remaining = int(shown["expires_epoch"] - self.now())
        need(remaining > 0, "pilot-expired-or-changed")
        raise Wait("owner-challenge", "Send one new email from " + shown["send_from"] + " to "
                   + shown["send_to"] + ". Use only the line below as the body. Omit your signature. "
                   + "Time left in seconds is " + str(remaining) + ".\n" + shown["email_body"],
                   email_body=shown["email_body"], expires_epoch=shown["expires_epoch"])

    def challenge(self):
        """The owner's authenticated challenge, then the one fixed reply in its thread; never sent twice."""
        pilot, host = self.pilot(), api.Host(self.service)
        op = self.operation()
        if not self.state.get("sent"):
            if not self.state.get("prepared"):
                self.state["prepared"] = pilot.pilot(host, self.route, op, "prepare", services=self.services, now=self.now)
                self.save_state()
                # No matching message could be in the mailbox before we show a fresh challenge.
                self.show_challenge(self.state["prepared"])
            shown = self.state["prepared"]
            trial = None
            if self.state.get("replying"):
                try:
                    trial = pilot.pilot(host, self.route, op, "reconcile", services=self.services, now=self.now)
                except ValueError as exc:  # the attempt stopped before the send was recorded: nothing went out
                    if str(exc) != "pilot-no-send-to-reconcile":
                        raise
                    self.state.pop("replying")
                    self.save_state()
            if trial is None:
                need(self.now() < shown["expires_epoch"], "pilot-expired-or-changed")
                gid = self.find(lambda e: e.get("audience") == "private" and e["body"].strip() == shown["email_body"])
                if gid is None:
                    self.show_challenge(shown)
                self.state["replying"] = True  # from here on a run only looks the reply up
                self.save_state()
                trial = pilot.pilot(host, self.route, op, "reply", message=gid, services=self.services, now=self.now)
            if trial.get("status") == "uncertain":
                raise Wait("reply-uncertain", "The test reply may or may not have gone out. I will look for it on the "
                           "next run and never send a second one.")
            need(trial.get("status") in ("provider-accepted", "answered"), "pilot-acceptance-unverified")
            self.state["sent"] = trial
            self.save_state()
        return self.done("challenge", word=self.state["sent"]["answer_word"],
                         reply_message=self.state["sent"]["reply_message"])

    def answer(self):
        """The owner's one-word answer to the fixed reply, authenticated the same way."""
        pilot, host = self.pilot(), api.Host(self.service)
        sent = self.state["done"]["challenge"]
        if not self.state.get("answered"):
            def first_line(event):
                return next((line for line in event["body"].splitlines() if line.strip()), "").strip().strip(".!").strip()
            gid = self.find(lambda e: e.get("audience") == "private" and e.get("in_reply_to") == sent["reply_message"]
                            and first_line(e).casefold() == sent["word"])
            if gid is None:
                need(self.now() < self.state["sent"]["answer_expires_epoch"], "answer-expired-start-again")
                raise Wait("owner-answer", "The assistant has replied to your test email. Please answer that reply, in "
                           "the same conversation, with the one word: " + sent["word"], word=sent["word"])
            self.state["answered"] = pilot.pilot(host, self.route, self.operation(), "answer", message=gid,
                                                 services=self.services, now=self.now)
            self.save_state()
        answered = self.state["answered"]
        need(answered.get("status") == "answered", "owner-answer-unverified")
        return self.done("answer", owner_messages=answered["owner_messages"], verdicts=answered["verdicts"])

    def review(self):
        """Evidence and the owner review, written only after the round trip, for one owner only."""
        host = api.Host(self.service)
        registry, row, _, _, target = host.describe(self.route)
        a, m, sent = self.state["done"]["answer"], self.state["done"]["mailbox"], self.state["done"]["challenge"]
        reviewed = datetime.fromtimestamp(self.now(), timezone.utc)
        until = host.approval_expires(registry, self.route, row, reviewed)  # a record; the Setting decides
        review = {"schema": api.OWNER_REVIEW_SCHEMA, "target": target, "owner_messages": a["owner_messages"],
                  "verdicts": a["verdicts"], "reviewed_at": reviewed.isoformat(),
                  "expires": until.isoformat() if until else None, "evidence_sha256": None}
        host.owner_review_allowed(registry, self.route, row, review)  # one owner, before anything is written
        challenge_id, answer_id = a["owner_messages"]
        observed = {  # each check rests on what this program observed, or on the offline result for this code
            "dedicated-account": ["dedicated-account", m["account"], m["session_sha256"]],
            "primary-mailbox": ["primary-mailbox", m["account"], m["session_sha256"]],
            "inbound-identity": ["inbound-identity", challenge_id, a["verdicts"]["challenge"]],
            "header-authenticity": ["header-authenticity", challenge_id, answer_id, "spf-dkim-dmarc-aligned"],
            "private-audience": ["private-audience", challenge_id, answer_id],
            "immutable-return": ["immutable-return", sent["reply_message"], self.state["prepared"]["fixed_reply"]],
            "receipt-correlation": ["receipt-correlation", challenge_id, sent["reply_message"]],
            "sent-copy-readback": ["sent-copy-readback", sent["reply_message"]],
            "thread-continuity": ["thread-continuity", challenge_id, sent["reply_message"], answer_id],
            "uncertain-no-repeat": ["offline-result", "uncertain-no-repeat", target],
            "model-change-continuity": ["offline-result", "model-change-continuity", target]}
        proof = {"source": "program-observed", "target": target, "operator": "main:" + self.args.session,
                 "program": api.CONNECT_PROGRAM, "checks": {k: digest(v) for k, v in observed.items()}}
        need(set(proof["checks"]) == api.required_checks(DRIVER), "connect-checks-incomplete")
        review["evidence_sha256"] = digest(proof)
        self.state["observed"] = observed
        write_private(self.service, "evidence." + self.route + ".json", proof)
        write_private(self.service, "review." + self.route + ".json", review)
        status = host.status(self.route)
        need(status.get("status") == "qualified", status.get("reason", "route-not-qualified"))
        return self.done("review", expires=status["review"]["expires"], pin=status["pin"])

    def openclaw(self):
        """One change to the assistant's OpenClaw profile, after the owner's yes to its exact preview."""
        runtime = str(CORE)
        entry = {"python": str(Path(sys.executable).resolve()), "runtime": runtime, "serviceDir": str(self.service),
                 "gmailRoutes": [self.route], "intervalSeconds": INTERVAL_SECONDS}
        profile = {name: self.option(name, getattr(self.args, name)) for name in ("cli", "openclaw_home", "state_dir", "config")}
        need(all(profile.values()), "openclaw-profile-options-required")
        preview = {"set": {OPENCLAW_ENTRY: entry}, "profile": profile, "extension": str(Path(runtime) / "axel-openclaw")}
        code = digest(preview)[:16]
        if self.state.get("service_applied") != code:
            if self.state.get("approved_service") != code:
                raise Wait("owner-approves-service", "One change to the assistant's OpenClaw profile is left: it lets "
                           "the gateway look for new mail every minute with its fixed monitor. Nothing else in the "
                           "profile changes, and removing that entry undoes it. Shall I make it?",
                           preview=preview, approve=code)
            run = self.config_runner or connectors.connector_module(HERE).gmail_web().run_cli
            env = {"PATH": str(Path(profile["cli"]).parent) + ":/usr/bin:/bin", "LANG": "en_US.UTF-8",
                   "OPENCLAW_HOME": profile["openclaw_home"], "OPENCLAW_STATE_DIR": profile["state_dir"],
                   "OPENCLAW_CONFIG_PATH": profile["config"]}
            for argv in ([profile["cli"], "config", "set", OPENCLAW_ENTRY, json.dumps(entry, sort_keys=True)],
                         [profile["cli"], "config", "validate"]):
                result, _ = run(argv, env, 60)
                need(result == 0, "openclaw-profile-change-failed")
            self.state["service_applied"] = code
            self.save_state()
        return self.done("openclaw", entry=OPENCLAW_ENTRY, approved=code)

    def monitor(self):
        """Start reading the mailbox from now on; after a new review, carry the monitor over to the new pin."""
        monitor = self.plugin("axel-gmail-monitor")
        host = api.Host(self.service)
        pin = self.state["done"]["review"]["pin"]
        start = self.monitor_start or (lambda: monitor.poll(host, self.route, initialize=True))
        renew = self.monitor_renew or (lambda old, new: monitor.renew(host, self.route, old, new))
        before = self.state.get("monitor_pin")
        result = renew(before, pin) if before not in (None, pin) else start()
        need(result.get("status") in ("started", "already-started", "renewed"), "monitor-start-held")
        self.state["monitor_pin"] = pin
        return self.done("monitor", status=result["status"])

    def stale_review(self):
        """A review covers one binding, code, settings and account. When any changed, start a new round trip."""
        if "review" not in self.state["done"]:
            return
        try:
            if api.Host(self.service).status(self.route).get("status") == "qualified":
                return
        except ValueError as exc:
            if str(exc) not in STALE:  # another hold (a Plugin off, a project away) keeps the review
                raise
        for name in ("review", "evidence"):
            path = self.service / (name + "." + self.route + ".json")
            if path.exists():
                os.replace(path, self.service / (name + "." + self.route + ".replaced-" + str(self.state.get("attempt", 1)) + ".json"))
        for step in ("challenge", "answer", "review", "openclaw", "monitor"):
            self.state["done"].pop(step, None)
        for key in ("prepared", "sent", "answered", "replying"):
            self.state.pop(key, None)
        self.state["attempt"] = self.state.get("attempt", 1) + 1
        self.save_state()

    def next(self):
        self.who()
        self.runtime()
        if self.service.is_dir():
            self.load_state()
            self.stale_review()
        steps = {"project": self.project, "service": self.service_directory, "registry": self.registry,
                 "sign-in": self.sign_in, "mailbox": self.mailbox, "settings": self.settings, "binding": self.binding,
                 "grants": self.grants, "challenge": self.challenge, "answer": self.answer, "review": self.review,
                 "openclaw": self.openclaw, "monitor": self.monitor}
        for step in STEPS:
            if step in self.state["done"] and step != "project":
                continue
            steps[step]()
        return {"status": "connected", "route": self.route, "say": "The assistant's mailbox is connected. Mail you send "
                "it from your own address is read as yours; mail from anyone else is read as information.",
                "review_expires": self.state["done"]["review"]["expires"]}


def main(argv=None, **injected):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--session", required=True, help="this project's Main session")
    parser.add_argument("--route", required=True)
    parser.add_argument("--service", default="~/.axis/axel-service")
    parser.add_argument("--runtime", default=None, help="operator folder for the installed copy (~/.axis/axel-runtime)")
    parser.add_argument("--install-runtime", action="store_true", help="install and continue from the operator copy "
                        "even when this program is not inside --root (for example a development checkout)")
    parser.add_argument("--assistant", help="the project's Assistant session on its private surface")
    parser.add_argument("--cli")
    parser.add_argument("--openclaw-home")
    parser.add_argument("--state-dir")
    parser.add_argument("--config")
    parser.add_argument("--browser-profile")
    parser.add_argument("--confirmed-idle", action="store_true", help="Owner approved the preview and the operator is idle")
    parser.add_argument("action", choices=("next", "status", "approve-service", "new-challenge",
                                           "stage-runtime", "check-connection", "repair-preview", "repair-apply"))
    parser.add_argument("value", nargs="?")
    args = parser.parse_args(argv)
    args.runtime = args.runtime or "~/.axis/axel-runtime"
    try:
        run = Connect(args, sys.argv[1:] if argv is None else argv, **injected)
        if args.action in {"stage-runtime", "check-connection", "repair-preview", "repair-apply"}:
            from types import SimpleNamespace
            run.who()
            run.main_lease()
            helper = run.plugin("axel-gmail-recover")
            context = SimpleNamespace(api=api, connectors=connectors, DRIVER=DRIVER, SCHEMA=SCHEMA, HERE=HERE,
                                      OPERATIONS=OPERATIONS, write_private=write_private)
            key = "_Axis/Secrets/session-keys/" + args.session + ".key"
            if args.action == "check-connection":
                result = helper.inspect_local(context, run, key)
                for field in ("placement", "binding", "repairable"):
                    result.pop(field, None)
            elif args.action == "stage-runtime":
                args.install_runtime = True
                helper.check_private_main(context, run, key)
                result = run.runtime()
                need(result, "stage-from-approved-project-copy")
            else:
                result = helper.repair(context, run, key)
        elif args.action == "status":
            run.who()
            run.load_state() if run.service.is_dir() else None
            result = {"status": "recorded", "route": args.route, "done": [s for s in STEPS if s in run.state["done"]]}
        elif args.action in ("approve-service", "new-challenge"):
            run.who()
            run.load_state()
            if args.action == "approve-service":
                need(isinstance(args.value, str) and re.fullmatch("[0-9a-f]{16}", args.value), "approval-code-required")
                run.state["approved_service"] = args.value
            else:
                # A new challenge after the last one expired; a sent reply is never sent again.
                need(not run.state.get("sent"), "challenge-already-answered-by-reply")
                need(not run.state.get("replying"), "reconcile-reply-first")
                run.pilot().expired_unused(api.Host(run.service), run.route, run.operation(),
                                           run.state.get("prepared"), run.now)
                run.state["attempt"] = run.state.get("attempt", 1) + 1
                run.state.pop("prepared", None)
            run.save_state()
            result = {"status": "recorded", "route": args.route}
        else:
            result = run.next()
        print(json.dumps(result, sort_keys=True))
        return 0
    except Continued as continued:
        return continued.code
    except Wait as wait:
        print(json.dumps(dict(wait.facts, status="waiting", step=wait.step, say=wait.say), sort_keys=True))
        return 3
    except Exception as exc:
        reason = str(exc)
        if not (isinstance(exc, ValueError) and re.fullmatch("[a-z0-9-]{1,80}", reason)):
            reason = "connect-unavailable"
        print(json.dumps({"status": "held", "reason": reason}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
