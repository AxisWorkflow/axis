#!/usr/bin/env python3
"""On-demand project history. No provider, mail, Git, startup, scheduling or dispatch calls.

A trusted operator admits a storage grant and the observed event. Records and their
evidence are passive. Only an existing private session may inspect the whole project.
An isolated audience receives only its current pin's projection, never a project path.
"""
import argparse
import base64
import hashlib
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
from pathlib import Path

sys.dont_write_bytecode = True


def sibling(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    return api


archive = sibling("archive")
threads = sibling("axel-threads")
core = threads.core
check = threads.check
STAMP = re.compile(r"[0-9]{4}(?:\.[0-9]{2}){5}\.[0-9]{3}Z")
DIGEST = re.compile("[a-f0-9]{64}")
FAMILIES = archive.FAMILIES + ("Memos", "Channels", "Submissions")
ROOT = "_Axis/Channels/"
RETAINED = "_Axis/Submissions/_received/"
CHANNEL = re.compile(r"_Axis/Channels/(WhatsApp|Gmail)/([0-9a-f]{64})")
SUPPORT = re.compile(r"(?:original\.eml|attachment-[0-9]{4}\.bin|evidence-[0-9a-f]{64}\.json)")
READ_LIMIT = 8 * 1024 * 1024
FAILURES = threads.FAILURES + (KeyError, TypeError, RecursionError, AttributeError, OverflowError)
SENSITIVE = re.compile(
    r"(?ix)\b(?:password|passcode|private[ _-]?key|client[ _-]?secret|api[ _-]?key|bearer|"
    r"otp|one[ -]?time|sign[ -]?in|log[ -]?in|verification[ -]?code|security[ -]?code|"
    r"authentication[ -]?code|reset[ -]?link|magic[ -]?link|recovery[ -]?code|"
    r"authorization|set-cookie|session[ _-]?token|access[ _-]?token)\b|"
    r"[?&](?:code|key|token|secret|auth|session|password)=|"
    r"\bcode\s*(?:is\s*)?[:=#-]?\s*[0-9]{4,10}\b|^\s*[0-9]{4,10}\s*$"
)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return sha(encode(value))


def parse(raw):
    return json.loads(raw.decode(), object_pairs_hook=core._unique_pairs)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def directory(base, rel, create=False):
    path = base
    for name in rel.split("/"):
        check(name not in ("", ".", "..") and "\\" not in name and ":" not in name, "unsafe history directory")
        path /= name
        if create:
            path.mkdir(mode=0o700, exist_ok=True)
        check(stat.S_ISDIR(path.lstat().st_mode), "unsafe history directory")
    return path


def regular(base, rel, head=False):
    parent, name = rel.rsplit("/", 1)
    check(name not in ("", ".", "..") and "\\" not in name and ":" not in name, "unsafe history file")
    path = directory(base, parent) / name
    before = path.lstat()
    check(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= READ_LIMIT,
          "unavailable or oversized history file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as f:
        inside = os.fstat(f.fileno())
        check(os.path.samestat(before, inside) and inside.st_nlink == 1, "history file changed")
        raw = f.readline(200) if head else f.read(READ_LIMIT + 1)
    after = path.lstat()
    check(os.path.samestat(before, after) and before.st_mtime_ns == after.st_mtime_ns
          and before.st_size == after.st_size and (head or len(raw) == before.st_size), "history file changed")
    return raw


def copies(places, rel, optional=False):
    seen = set()
    for base in places:
        try:
            seen.add(regular(base, rel))
        except FileNotFoundError:
            continue
    if optional and not seen:
        return None
    check(len(seen) == 1, "missing or divergent history")
    return seen.pop()


def persist(base, rel, raw):
    parent, name = rel.rsplit("/", 1)
    path = directory(base, parent, create=True) / name
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
    check(regular(base, rel) == raw, "history readback conflict")


def listing(places, rel):
    names = set()
    for base in places:
        try:
            names.update(os.listdir(directory(base, rel)))
        except FileNotFoundError:
            continue
    return sorted(names - {".gitkeep", ".DS_Store"})


def path_for(prefix, ident):
    return f"{prefix}/{ident[:4]}/{ident[5:7]}/{ident}.md"


def folder(provider, account, chat, audience_pin=None):
    check(provider in ("Gmail", "WhatsApp") and account and chat, "channel identity required")
    parts = [account] if provider == "Gmail" else [account, chat, audience_pin]
    return ROOT + provider + "/" + digest(parts)


def admitted_group(current, project):
    check(current["transport"] == "whatsapp" and current.get("audience") == current.get("container") == "group"
          and current["project"] == project and current.get("effective_audience") in ("owner-only", "shared")
          and current["surface"] and current["audience_version"] > 0 and DIGEST.fullmatch(current["pin"])
          and DIGEST.fullmatch(current["reader_digest"]), "group history unavailable")
    return folder("WhatsApp", current["account"], current["conversation"], current["pin"])


def render(record):
    meta = dict(record)
    body = meta.pop("text")
    title = " ".join([record["provider"], record["direction"], record["kind"], record["id"], record["key"]])
    # Indent untrusted text, including blank lines, so it cannot supply Markdown links or headings.
    quoted = "\n".join("    " + line for line in body.split("\n"))
    data = (title + "\n\n" + quoted + "\n\n## Evidence\n\n    ").encode() + encode(meta) + b"\n"
    return data + b"checksum-sha256: " + sha(data).encode() + b"\n"


def decode(raw, rel, project):
    data, sep, tail = raw.rpartition(b"\n\n## Evidence\n\n    ")
    check(sep, "missing channel data")
    record = parse(tail.split(b"\n", 1)[0])
    record["text"] = "\n".join(line[4:] for line in data.decode().split("\n", 2)[2].split("\n"))
    prefix = folder(record["provider"], record["account"], record["chat"], record["audience_pin"])
    expected = digest([record[k] for k in ("provider", "account", "chat", "audience_pin", "direction", "kind", "source")])
    check(record["schema"] == "axis.channel-message/v1" and record["project"] == project
          and path_for(prefix, record["id"]) == rel and STAMP.fullmatch(record["id"])
          and record["key"] == expected and render(record) == raw, "invalid channel binding")
    return record


def screen(text):
    return not SENSITIVE.search(text) and "\x00" not in text


def permitted_mail(raw):
    """Screen the decoded headers, all MIME alternatives and each supported text attachment together.

    Unknown binary formats are withheld. No external renderer or attachment program runs here.
    """
    check(type(raw) is bytes and 0 < len(raw) <= READ_LIMIT and screen(raw.decode("utf-8")), "restricted original")
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    files, parts = {"original.eml": raw}, []
    for part in msg.walk():
        check(not part.defects and all(screen(str(value)) for _, value in part.items()), "restricted headers")
        if part.is_multipart():
            continue
        payload = part.get_payload(decode=True)
        check(payload is not None and part.get_content_maintype() == "text" and not part.defects,
              "unsupported attachment")
        content = payload.decode(part.get_content_charset() or "utf-8")
        check(screen(content), "restricted mail part")
        if part.get_filename() or part.get_content_disposition() == "attachment":
            check(len(files) < 1000, "too many attachments")
            files[f"attachment-{len(files):04}.bin"] = payload
        elif part.get_content_type() == "text/plain":
            parts.append(content)
    return files, parts


def evidence(record, state, observed, provider_id=None, links=(), files=None, omissions=()):
    return dict(schema="axis.channel-evidence/v1", project=record["project"], message=record["id"],
                key=record["key"], state=state, observed=observed, provider_id=provider_id,
                links=sorted(set(links)), files=files or {}, omissions=sorted(set(omissions)))


DELIVERY = ("prepared", "submitted", "unknown", "failed", "provider-accepted", "delivered", "acknowledged")


def supplements(places, rel, record):
    support = rel[:-3]
    files, receipts = dict(record["files"]), []
    names = listing(places, support)
    for name in names:
        check(SUPPORT.fullmatch(name), "unclassified channel support")
        if name.startswith("evidence-"):
            raw = copies(places, support + "/" + name)
            receipt = parse(raw)
            check(name == "evidence-" + sha(raw) + ".json" and receipt["message"] == record["id"]
                  and receipt["project"] == record["project"] and receipt["key"] == record["key"]
                  and receipt["schema"] == "axis.channel-evidence/v1"
                  and receipt["state"] in DELIVERY + ("routed", "settled", "observed"), "evidence mismatch")
            for filename, value in receipt["files"].items():
                check(files.setdefault(filename, value) == value, "divergent attachment")
            files[name] = sha(raw)
            receipts.append(receipt)
    check(set(files) == set(names), "incomplete channel support")
    for name, value in files.items():
        check(sha(copies(places, support + "/" + name)) == value, "damaged channel support")
    receipts.sort(key=lambda item: item["observed"])
    providers = {item["provider_id"] for item in receipts if item.get("provider_id")}
    states = {item["state"] for item in receipts}
    check(len(providers) <= 1 and not ("failed" in states and states.intersection(DELIVERY[4:])),
          "conflicting provider evidence")
    return files, receipts


def channel_paths(places, prefix, gaps):
    for year in listing(places, prefix):
        check(re.fullmatch("[0-9]{4}", year), "unclassified channel year")
        for month in listing(places, prefix + "/" + year):
            check(re.fullmatch("0[1-9]|1[012]", month), "unclassified channel month")
            folder_name = prefix + "/" + year + "/" + month
            names = set(listing(places, folder_name))
            for name in sorted(names):
                if STAMP.fullmatch(name) and name + ".md" in names:
                    continue
                if name.endswith(".md") and STAMP.fullmatch(name[:-3]) and name.startswith(year + "." + month + "."):
                    yield folder_name + "/" + name
                else:
                    gaps.add("unresolved channel entry")


def _links(data, project):
    """Only named work links, never untrusted numbers quoted in conversational text."""
    keys = {"team", "job", "thread", "predecessor", "branch", "basis", "submission", "origin_log",
            "parent", "request", "message", "result", "validation", "task", "receipt", "log"}
    if isinstance(data, dict):
        for name, value in data.items():
            if name in keys and isinstance(value, str):
                if name == "submission" and value.endswith(".md") and STAMP.fullmatch(value[:-3]):
                    yield RETAINED + value
                elif name == "origin_log" and STAMP.fullmatch(value):
                    yield "_Axis/Logs/" + value + ".md"
                elif value.startswith(project + "/") and STAMP.fullmatch(value[len(project) + 1:]):
                    yield value[len(project) + 1:]
                elif STAMP.fullmatch(value):
                    yield value
            elif name not in {"source_data", "record", "body"}:
                yield from _links(value, project)
    elif isinstance(data, list):
        for item in data:
            yield from _links(item, project)


def _support(places, prefix, depth=0):
    check(depth < 16, "nested support")
    for name in listing(places, prefix):
        check(not name.startswith(".") and name != "Secrets" and not name.endswith(".lock"), "unsafe support")
        rel = prefix + "/" + name
        try:
            for base in places:
                try:
                    kind = (directory(base, prefix) / name).lstat()
                except FileNotFoundError:
                    continue
                if stat.S_ISDIR(kind.st_mode):
                    yield from _support(places, rel, depth + 1)
                    break
                check(stat.S_ISREG(kind.st_mode), "unsafe support")
            else:
                yield rel, sha(copies(places, rel))
        except FileNotFoundError:
            raise ValueError("unavailable support") from None


def family_paths(places, family, gaps):
    if family == "Channels":
        for kind in ("WhatsApp", "Gmail"):
            top = ROOT + kind
            for name in listing(places, top):
                if not DIGEST.fullmatch(name):
                    gaps.add("unclassified channel")
                    continue
                try:
                    yield from channel_paths(places, top + "/" + name, gaps)
                except FAILURES:
                    gaps.add("unavailable channel")
        return
    top = RETAINED.rstrip("/") if family == "Submissions" else archive.family_dir(family)
    directories = [top]
    if family == "Messages":
        directories.append(top + "/Individual")
        directories.extend(top + "/Teams/" + name for name in listing(places, top + "/Teams") if STAMP.fullmatch(name))
    for prefix in directories:
        for name in listing(places, prefix):
            if name.endswith(".md") and (STAMP.fullmatch(name[:-3])
                                         or family == "Memos" and archive.RECORD_NAME.fullmatch(name)):
                yield prefix + "/" + name
            elif name.endswith(".md") and not name.startswith("_"):
                gaps.add("unclassified " + family + " record")


def read_row(places, project, family, rel):
    raw = copies(places, rel)
    ident = Path(rel).name.split(" - ", 1)[0].removesuffix(".md")
    core.identity(ident)
    row = dict(project=project, id=ident, path=rel, sha256=sha(raw), family=family, files={}, links=[])
    if family == "Channels":
        record = decode(raw, rel, project)
        files, receipts = supplements(places, rel, record)
        links = set(record["links"])
        omissions = set(record["omissions"])
        states = {record["state"]}
        for item in receipts:
            links.update(item["links"])
            omissions.update(item["omissions"])
            states.add(item["state"])
        state = next((s for s in reversed(DELIVERY) if s in states), record["state"])
        if state in DELIVERY[:3]:
            omissions.add("delivery unresolved")
        row.update(text=record["text"], record=record, evidence=receipts, state=state,
                   omissions=sorted(omissions), links=sorted(links), files=files)
    elif family in core.FAMILIES or family == "Submissions":
        if family == "Submissions":
            item = threads.transport.decode(raw)
            check(item["destination"] == project and item["submission"] == ident, "wrong Submission")
        else:
            item = core._decode(raw.decode())
            check(item["project"] == project and item["family"] == family and item["id"] == ident, "wrong record")
            if "/Messages/Teams/" in rel:
                check(item.get("team") == Path(rel).parent.name, "wrong Team message")
        row.update(text=raw.decode(), links=sorted(set(_links(item, project)) - {ident, rel}))
        if family in ("Teams", "Jobs", "Messages", "Submissions"):
            row["files"] = {path.removeprefix(rel[:-3] + "/"): value for path, value in _support(places, rel[:-3])}
    else:
        text = raw.decode()
        links = {v for v in re.findall(r"\]\([^)\n]*?(" + STAMP.pattern + r")(?:\.md| - )", text)}
        row.update(text=text, links=sorted(links - {ident}))
    return row


def link_replies(rows, graph, gaps):
    """Resolve exact native reply IDs only among already authorized records in one conversation."""
    native, parents = {}, {}
    for rel, item in rows.items():
        if item["family"] != "Channels":
            continue
        record = item["record"]
        scope = digest([record[k] for k in ("project", "provider", "account", "chat", "audience", "audience_pin")])
        if record.get("parent"):
            parents[rel] = (scope, digest(record["parent"]))
        if record["direction"] == "incoming":
            native.setdefault((scope, digest(record["source"])), set()).add(rel)
        elif record["direction"] == "outgoing":
            for proof in item["evidence"]:
                if proof.get("provider_id"):
                    native.setdefault((scope, digest(proof["provider_id"])), set()).add(rel)
    for rel, key in parents.items():
        matches = native.get(key, set())
        if len(matches) != 1 or rel in matches:
            gaps.add("unresolved reply reference")
            continue
        parent, = matches
        graph[rel].add(parent)
        graph[parent].add(rel)


def verify_archived(places, path, files, receipts):
    """Compare only the resolved message and its validated support against every prior proof."""
    expected = {path: sha(copies(places, path))}
    expected.update({path[:-3] + "/" + name: value for name, value in files.items()})
    for receipt in receipts:
        if receipt["path"] == path:
            check(all(member in expected and expected[member] == value
                      for member, value in receipt["files"].items()), "archive receipt unresolved")


def receipt_for(root, name, project):
    """Each later proof extends a fixed first receipt. Never replace a prior proof."""
    prefix = "_Axis/HistoryReceipts/"
    check(re.fullmatch(r"[0-9a-f]{64}\.json", name), "unknown receipt")
    receipt = parse(regular(root, prefix + name))
    path = receipt["path"]
    check(receipt["project"] == project and path in receipt["files"], "archive receipt unresolved")
    original = digest(path) + ".json"
    if name != original:
        check(name == digest(receipt) + ".json", "unknown archive receipt")
        base = parse(regular(root, prefix + original))
        check(base["path"] == path and base["project"] == project and path in base["files"]
              and base["files"].items() <= receipt["files"].items(), "archive proof changed")
    return receipt


class History:
    """One authorized project snapshot per call. No stored index, dispatch or work transitions."""

    def __init__(self, store, *, group=None):
        # group() is the isolated operator's existing live audience and project grant verifier.
        # No public command or message can pass a group, a caller-selected prefix or an archive path.
        self.store = store
        threads.private_reader(store)
        self.root, self.project = store.root, store.project_id()
        self.group = group
        current = group() if group else None
        self.prefix = admitted_group(current, self.project) if group else None
        self.audience = self.binding(current) if group else None
        self.guard()

    @staticmethod
    def binding(current):
        return tuple(current[k] for k in ("surface", "reader_digest", "audience_version", "effective_audience"))

    def guard(self):
        threads.private_reader(self.store)
        check(self.store.project_id() == self.project, "project changed")
        if self.group:
            current = self.group()
            check(admitted_group(current, self.project) == self.prefix
                  and self.binding(current) == self.audience, "group changed")

    def places(self, gaps):
        self.guard()
        base, reason = archive._usable(self.root)
        if reason or base is None or base.resolve() != base:
            gaps.add("archive unavailable")
            return (self.root,)
        if not base.exists():
            if archive.archive_inside(self.root) is None or (not self.group and
                    os.path.lexists(self.root / "_Axis/HistoryReceipts")):
                gaps.add("archive unavailable")
            return (self.root,)
        if archive.archive_inside(self.root) is None:
            try:
                check(regular(base, "_Axis/History.project") == (self.project + "\n").encode(), "unbound archive")
            except FAILURES:
                gaps.add("archive unavailable")
                return (self.root,)
        return self.root, base

    def collect(self, families, key=None, channel=None):
        check(channel is None or (CHANNEL.fullmatch(channel) and not self.group), "invalid history view")
        prefix = self.prefix or channel
        gaps, rows, candidates = set(), {}, {}
        places = self.places(gaps)
        selected_id = Path(key).name.split(" - ", 1)[0].removesuffix(".md") if key else None
        for family in families:
            paths = (channel_paths(places, prefix, gaps) if prefix
                     else family_paths(places, family, gaps))
            try:
                for rel in paths:
                    ident = Path(rel).name.split(" - ", 1)[0].removesuffix(".md")
                    if key and selected_id != ident:
                        continue
                    # Submission names are sender handles in a separate domain.
                    identity = ("submission:" if family == "Submissions" else "") + ident
                    candidates.setdefault(identity, set()).add((family, rel))
            except FAILURES:
                gaps.add("unavailable " + family)
        events = set()
        for entries in candidates.values():
            try:
                check(len(entries) == 1, "conflicting identities")
                family, rel = next(iter(entries))
                row = read_row(places, self.project, family, rel)
                if self.group:
                    record = row["record"]
                    check(record["audience"] == "group" and record["audience_pin"] == self.group()["pin"],
                          "outside admitted audience")
                if family == "Channels":
                    event = row["record"]["key"]
                    if event in events:
                        gaps.add("duplicate channel event")
                    events.add(event)
                rows[rel] = row
                gaps.update(row.get("omissions", ()))
            except FAILURES:
                gaps.add("unresolved record" if self.group else "unresolved " + sorted(entries)[0][1])
        if not self.group and {"Channels", "Submissions"}.intersection(families):
            try:
                for name in listing((self.root,), "_Axis/HistoryReceipts"):
                    receipt = receipt_for(self.root, name, self.project)
                    family = "Submissions" if receipt["path"].startswith(RETAINED) else "Channels"
                    if family not in families or (channel and not receipt["path"].startswith(channel + "/")):
                        continue
                    if key and key not in (receipt["path"], Path(receipt["path"]).stem):
                        continue
                    if (receipt["path"] not in rows or any(
                                path not in ({receipt["path"]} | {receipt["path"][:-3] + "/" + n
                                            for n in rows[receipt["path"]]["files"]})
                                or sha(copies(places, path)) != expected
                                for path, expected in receipt["files"].items())):
                        gaps.add("archive receipt unresolved")
            except FAILURES:
                gaps.add("archive receipt unresolved")
        self.guard()
        return rows, gaps

    def search(self, *, query="", families=None, key=None, traverse=False, offset=0, limit=50):
        check(0 <= offset and 1 <= limit <= 500, "invalid page")
        check(not families or set(families) <= set(FAMILIES), "invalid record family")
        check(not self.group or not families or set(families) == {"Channels"}, "history unavailable")
        rows, gaps = self.collect(("Channels",) if self.group else families or FAMILIES,
                                  None if traverse else key)
        by_id = {}
        for rel, item in rows.items():
            by_id.setdefault(item["id"], []).append(rel)

        def resolve(link):
            return [link] if link in rows else by_id.get(link, [])

        selected = set(rows)
        if key is not None:
            roots = resolve(key)
            selected = set(roots) if len(roots) == 1 else set()
            if not selected:
                gaps.add("ambiguous or unavailable reference")
        if traverse or (not families and key is None):
            graph = {rel: set() for rel in rows}
            if traverse:
                link_replies(rows, graph, gaps)
            for rel, item in rows.items():
                for link in item["links"]:
                    matches = resolve(link)
                    if len(matches) == 1:
                        graph[rel].add(matches[0])
                        graph[matches[0]].add(rel)
                    elif not self.group:
                        gaps.add("unresolved reference")
            if traverse:
                queue = list(selected)
                while queue:
                    for neighbour in graph[queue.pop()] - selected:
                        selected.add(neighbour)
                        queue.append(neighbour)
        output = []
        for rel in sorted(selected, key=lambda p: (rows[p]["id"], p)):
            item = rows[rel]
            if self.group:
                # No private work links, account names, counts from other roots, paths or evidence.
                item = {k: item[k] for k in ("id", "text", "state", "omissions")}
                item.update({k: rows[rel]["record"][k] for k in ("direction", "kind", "observed", "provider_time")})
            if query.casefold() in item["text"].casefold():
                output.append(item)
        self.guard()
        return dict(total=len(output), rows=output[offset:offset + limit],
                    next_offset=offset + limit if offset + limit < len(output) else None,
                    coverage="partial" if gaps else "observed", gaps=sorted(gaps))

    def coverage(self, checkpoint=None):
        """Compare checked bytes only. A local commit says nothing about a remote backup."""
        check(not self.group, "history unavailable")
        if checkpoint is not None:
            self.store.require_main()
            check(re.fullmatch("[a-f0-9]{40}|[a-f0-9]{64}", checkpoint), "full commit required")
        rows, gaps = self.collect(("Channels",))
        places = self.places(gaps)
        counts = dict(saved=0, active=0, archived=0, split=0, confirmed_local=0)
        states = {}
        moments, intervals = [], []
        for row in rows.values():
            item, rel = row["record"], row["path"]
            states[row["state"]] = states.get(row["state"], 0) + 1
            moments.append(item["observed"])
            if item["kind"] == "gap":
                intervals.append(item["text"])
            files = unit_files(row)
            check(all(sha(copies(places, p)) == s for p, s in files.items()), "history changed")
            counts["saved"] += 1
            active = all(os.path.lexists(self.root / p) for p in files)
            archived = len(places) > 1 and all(os.path.lexists(places[1] / p) for p in files)
            counts["active"] += int(active)
            counts["archived"] += int(archived)
            counts["split"] += int(not active and not archived)
            if checkpoint and checkpoint_matches(self.root, checkpoint, files):
                counts["confirmed_local"] += 1
        self.guard()
        return dict(project=self.project, records=counts, states=states, remote="unverified",
                    checkpoint=checkpoint or "unchecked", archive="available" if len(places) == 2 else "not available",
                    observed=[min(moments), max(moments)] if moments else [], intervals=intervals,
                    gaps=sorted(gaps), coverage="partial" if gaps else "observed")

    def attachment(self, key, name):
        check(not self.group and SUPPORT.fullmatch(name), "history unavailable")
        result = self.search(families=("Channels",), key=key)
        check(result["total"] == 1, "no unique message")
        row = result["rows"][0]
        check(name in row["files"], "missing attachment")
        raw = copies(self.places(set()), row["path"][:-3] + "/" + name)
        check(sha(raw) == row["files"][name], "attachment changed")
        self.guard()
        return raw


@contextmanager
def writer(history, verify):
    """Single project writer for replay checks and unit moves. An abandoned lock requires review."""
    history.guard()
    verify()
    lock = history.store.io.path("_Temp/channel-history.lock", missing=True, kind="directory")
    deadline = time.monotonic() + 10
    while True:
        try:
            lock.mkdir(mode=0o700)
            break
        except FileExistsError:
            check(time.monotonic() < deadline, "channel history busy")
            time.sleep(0.02)
    info = lock.lstat()
    try:
        history.guard()
        verify()
        yield
        history.guard()
        verify()
    finally:
        check(os.path.samestat(info, lock.lstat()), "history writer changed")
        lock.rmdir()


def extra(places, rel, record, receipt, files, guard):
    for name, raw in files.items():
        path = rel[:-3] + "/" + name
        existing = copies(places, path, optional=True)
        if existing is None:
            guard()
            persist(places[0], path, raw)
        else:
            check(raw == existing, "different original")
    if receipt:
        raw = encode(receipt)
        path = rel[:-3] + "/evidence-" + sha(raw) + ".json"
        guard()
        if copies(places, path, optional=True) is None:
            persist(places[0], path, raw)
    supplements(places, rel, record)


def valid_link(link):
    return (STAMP.fullmatch(link) or
            (link.startswith((RETAINED, "_Axis/Logs/")) and link.endswith(".md")
             and STAMP.fullmatch(link.rsplit("/", 1)[1][:-3]) and link.count("/") ==
             (3 if link.startswith(RETAINED) else 2)))


def safe_event(event, original):
    if original and original.get("raw"):
        try:
            permitted_mail(original["raw"])
        except (ValueError, LookupError, RecursionError, TypeError, AttributeError):
            return False
    return screen(event["body"])


class Recorder:
    """Trusted receiver API. Caller must revalidate the original operator grant at every write."""

    def __init__(self, store, provider, account, verify, *, originals=False, private_backup=False, group=None):
        self.history = History(store, group=group)
        self.store, self.verify = store, verify
        self.provider, self.account, self.originals = provider, account, originals
        self.private_backup = private_backup
        self.guard()

    def guard(self):
        self.history.guard()
        self.verify()
        if not self.private_backup:
            check(not any(os.path.lexists(p / ".git") for p in (self.store.root, *self.store.root.parents)),
                  "history backup permission required")

    def save(self, *, source, chat, sender, direction, text, provider_time=None, parent=None, links=(),
             raw=None, kind="message", state="observed", audience="private", omissions=(), attachment_count=0):
        check(direction in ("incoming", "outgoing", "notice") and kind in (
            "message", "edit", "withdrawal", "progress", "gap", "failure"), "unknown channel event")
        check(state in ("observed", "prepared", "provider-accepted") and audience in ("private", "group", "open"),
              "invalid observation state")
        check(type(text) is str and all(type(v) is str and 0 < len(v) <= 1024 for v in (source, chat, sender)),
              "invalid channel data")
        if provider_time:
            threads.observation_time(provider_time)
        group = self.history.group
        check(bool(group) == (audience == "group"), "unverified group")
        pin = group()["pin"] if group else None
        prefix = folder(self.provider, self.account, chat, pin)
        check(not group or self.history.prefix == prefix, "different group")
        event = digest([self.provider, self.account, chat, pin, direction, kind, source])
        gaps = set(omissions)
        files = {}
        if raw is not None and self.originals and self.provider == "Gmail":
            try:
                files, bodies = permitted_mail(raw)
                if len(bodies) == 1:
                    # Raw MIME text retains the precise permitted words, including long lines and final whitespace.
                    text = bodies[0]
            except (ValueError, LookupError, RecursionError, TypeError, AttributeError):
                gaps.add("restricted or unsupported original")
                text = ""
        elif self.provider == "Gmail" and direction == "incoming":
            gaps.add("original unavailable")
        if attachment_count > len(files) - int("original.eml" in files):
            gaps.add("attachments unavailable")
        if not screen(text) or len(text.encode()) > READ_LIMIT // 2:
            gaps.add("restricted or oversized text")
            text, files = "", {}
        if not screen(encode([sender, self.account, chat, source, parent, list(links)]).decode()):
            raise ValueError("restricted channel metadata")
        check(all(valid_link(link) for link in links), "invalid channel link")
        body = dict(schema="axis.channel-message/v1", project=self.history.project, provider=self.provider,
                    account=self.account, chat=chat, sender=sender, direction=direction, audience=audience,
                    audience_pin=pin, kind=kind, key=event, source=source, parent=parent, text=text,
                    files={name: sha(data) for name, data in files.items()}, provider_time=provider_time,
                    state=state, omissions=sorted(gaps), links=sorted(set(links)))
        with writer(self.history, self.guard):
            unknown = set()
            places = self.history.places(unknown)
            prior = []
            paths = set(channel_paths(places, prefix, unknown))
            proofs = {}
            # A missing archive member might be this event. Never mint around it.
            for name in listing((self.store.root,), "_Axis/HistoryReceipts"):
                receipt = receipt_for(self.store.root, name, self.history.project)
                path = receipt["path"]
                if path.startswith(prefix + "/"):
                    check(path in paths and path in receipt["files"], "missing archived event")
                    check(sha(copies(places, path)) == receipt["files"][path], "archived event changed")
                    proofs.setdefault(path, []).append(receipt)
            for path in sorted(paths):
                headers = set()
                for base in places:
                    try:
                        headers.add(regular(base, path, head=True))
                    except FileNotFoundError:
                        pass
                check(len(headers) == 1, "conflicting event headers")
                fields = headers.pop().decode().split()
                check(len(fields) == 5 and DIGEST.fullmatch(fields[-1]) and fields[3] == Path(path).stem,
                      "unavailable event identity")
                if fields[-1] != event:
                    continue
                found = decode(copies(places, path), path, self.history.project)
                if found["key"] == event:
                    prior.append((path, found))
            check(not unknown and len(prior) <= 1, "replay coverage unavailable")
            if prior:
                path, record = prior[0]
                if path in proofs:
                    support, _ = supplements(places, path, record)
                    verify_archived(places, path, support, proofs[path])
                check(all(record[k] == v for k, v in body.items()), "channel event changed")
            else:
                record = dict(body, observed=now(), session=self.store.session)

                def content(ident):
                    self.guard()
                    record["id"] = ident
                    directory(self.store.root, path_for(prefix, ident).rsplit("/", 1)[0], create=True)
                    return render(record).decode()

                _, path = self.store.io.record("Channels", content, channel=prefix[len(ROOT):], renew_lease=False)
            extra(places, path, record, None, files, self.guard)
            return path

    def note(self, path, state, *, observed=None, provider_id=None, links=(), raw=None, omissions=()):
        """Append a delivery or routing observation. Never change the message or drive a send from it."""
        check(state in DELIVERY + ("routed", "settled", "observed"), "invalid history evidence")
        check(path.startswith(ROOT + self.provider + "/") and CHANNEL.fullmatch(path.rsplit("/", 3)[0])
              and STAMP.fullmatch(Path(path).stem) and path == path_for(path.rsplit("/", 3)[0], Path(path).stem),
              "invalid history reference")
        if self.history.prefix:
            check(path.startswith(self.history.prefix + "/"), "unverified group")
        if observed:
            threads.observation_time(observed)
        check(not provider_id or (isinstance(provider_id, str) and screen(provider_id) and len(provider_id) <= 1024),
              "restricted provider evidence")
        check(all(valid_link(link) for link in links), "invalid evidence link")
        with writer(self.history, self.guard):
            gaps = set()
            places = self.history.places(gaps)
            check(not gaps, "evidence coverage unavailable")
            record = decode(copies(places, path), path, self.history.project)
            check(record["account"] == self.account, "different account")
            files = {}
            omitted = set(omissions)
            if raw and self.originals and self.provider == "Gmail":
                try:
                    files, _ = permitted_mail(raw)
                except (ValueError, LookupError, RecursionError, TypeError, AttributeError):
                    omitted.add("restricted or unsupported original")
            receipt = evidence(record, state, observed or now(), provider_id, links,
                               {name: sha(data) for name, data in files.items()}, omitted)
            support, old = supplements(places, path, record)
            proofs = (receipt_for(self.store.root, name, self.history.project)
                      for name in listing((self.store.root,), "_Axis/HistoryReceipts"))
            verify_archived(places, path, support, proofs)
            for item in old:
                if provider_id and item["provider_id"]:
                    check(item["provider_id"] == provider_id, "different provider receipt")
                if item["state"] == state:
                    check(all(item[k] == v for k, v in receipt.items() if k != "observed"), "changed receipt")
                    return
                check("failed" not in (state, item["state"]) or not {state, item["state"]}.intersection(DELIVERY[4:]),
                      "contradictory outcome")
            extra(places, path, record, receipt, files, self.guard)

    def gap(self, chat, first, last, reason):
        check(reason in ("offline", "held", "missing", "unsupported", "incomplete", "uncertain", "unavailable"),
              "unknown coverage gap")
        threads.observation_time(first)
        threads.observation_time(last)
        return self.save(source=digest([chat, first, last, reason]), chat=chat, sender="operator", direction="notice",
                         text=f"{reason} from {first} through {last}", kind="gap", omissions=(reason,),
                         audience="group" if self.history.group else "private")

    def admit(self, event, original):
        # Hold sensitive material before any ordinary project capture. Keep only a typed omission.
        check(event["account"] == self.account, "different account")
        if not safe_event(event, original):
            self.gap(event["conversation"], event["observed"], event["observed"], "unsupported")
            raise ValueError("restricted channel observation")

    def incoming(self, event, result, log, original=None):
        check(event["account"] == self.account and result["project"] == self.history.project,
              "channel project changed")
        chat = event["conversation"]
        if event["audience"] == "open" and self.provider == "WhatsApp":
            chat = event["sender"]
        links = ["_Axis/Logs/" + log + ".md"] if log else []
        if result.get("capture_receipt"):
            links.append(RETAINED + result["capture_receipt"])
        raw = original and original["raw"]
        if original and raw and self.originals:
            # A previously approved history import can precede live intake. The work link is new evidence.
            prior = self._existing_mail(original["id"], raw, "incoming")
            if prior:
                if sorted(links) != prior["record"]["links"]:
                    self.note(prior["path"], "routed", links=links)
                return prior["path"]
        return self.save(source=original["id"] if original else event["id"], chat=chat,
                         sender=event["sender"], direction="incoming", audience=event["audience"],
                         text=event["body"], provider_time=event["observed"], raw=raw, links=links,
                         parent=event.get("in_reply_to") or event.get("quoted"),
                         attachment_count=event.get("attachment_count", 0))

    def _mail_rows(self):
        return self.history.collect(("Channels",), channel=folder("Gmail", self.account, self.account))

    def _existing_mail(self, gid, raw, direction, message_id=None):
        rows, gaps = self._mail_rows()
        check("archive unavailable" not in gaps, "mail history unavailable")
        matches = []
        for row in rows.values():
            original = row["record"]
            if original["provider"] != "Gmail" or original["account"] != self.account or original["direction"] != direction:
                continue
            by_receipt = message_id and any(r["provider_id"] == message_id for r in row["evidence"])
            if original["source"] == gid or by_receipt:
                check(row["files"].get("original.eml") == sha(raw), "mail original changed")
                matches.append(row)
        check(len(matches) < 2, "ambiguous mail observation")
        return matches[0] if matches else None

    def mailbox_page(self, connector, first, last, folder, cursor):
        """One provider page for an approved interval. A full last page is an explicit coverage gap."""
        self.guard()
        check(self.originals and self.provider == "Gmail" and connector.account == self.account,
              "mail history unavailable")
        check(folder in ("INBOX", "SENT") and (cursor is None or
              isinstance(cursor, str) and re.fullmatch(r"p(?:[2-9]|1[0-9]|20)", cursor)), "invalid mailbox request")
        start, end = [datetime.fromisoformat(v.replace("Z", "+00:00")) for v in (first, last)]
        check(start.utcoffset() is not None and end.utcoffset() is not None
              and 0 < (end - start).total_seconds() <= 86400, "invalid interval")
        # Opening a Gmail conversation may mark it read. Every pass requires a separate project grant.
        connector.primary()
        query = {"q": f"in:{folder.lower()} after:{int(start.timestamp())-1} before:{int(end.timestamp())+1}",
                 "maxResults": 50}
        if cursor is not None:
            query["pageToken"] = cursor
        response = connector.api("GET", "messages", query)
        rows = connector.listing(response, 50)
        following = response.get("nextPageToken")
        seen, gaps = set(), set()
        counts = dict(saved=0, known=0)
        if (len(rows) == 50 and not following) or (following and
                (not isinstance(following, str) or not re.fullmatch(r"p(?:[2-9]|1[0-9]|20)", following)
                 or int(following[1:]) != (int(cursor[1:]) if cursor else 1) + 1)):
            gaps.add("incomplete")
            following = None
        for anchor in rows:
            self.guard()
            thread, items = connector.conversation(anchor["id"])
            check(thread == anchor["threadId"], "changed mail conversation")
            for gid in items:
                if gid in seen:
                    continue
                seen.add(gid)
                self.guard()
                data = connector.fetch(gid, thread=thread, sent=None)
                labels = connector.labels(data)
                if folder not in labels or labels.intersection({"SPAM", "TRASH", "DRAFT"}):
                    continue
                when = datetime.fromtimestamp(int(data["internalDate"]) / 1000, timezone.utc)
                if not start <= when < end:
                    continue
                message = connector.raw_message(data)
                raw = base64.urlsafe_b64decode(data["raw"] + "=" * (-len(data["raw"]) % 4))
                if not safe_event({"body": ""}, {"raw": raw}):
                    gaps.add("unsupported")
                    continue
                sent = "SENT" in labels
                direction = "outgoing" if sent else "incoming"
                if self._existing_mail(gid, raw, direction, str(message.get("Message-ID", "")) if sent else None):
                    counts["known"] += 1
                    continue
                # An uncorrelated Sent copy may be an unresolved operator effect. Never guess from matching words.
                if sent and "delivery unresolved" in self._mail_rows()[1]:
                    gaps.add("uncertain")
                    continue
                source = connector.mail_event(raw, "<gmail." + gid + "@mail.gmail.invalid>",
                                              when.isoformat(), connector.settings["authserv_id"])
                if not source.get("facts", {}).get("body_source") in ("plain", "html-as-text"):
                    gaps.add("unsupported")
                    continue
                mail_item(self, dict(account=self.account, conversation=connector.peer, id=gid, labels=list(labels),
                                     raw=raw, observed=when.isoformat(), text=source["body"]))
                counts["saved"] += 1
        for gap in gaps:
            self.gap(self.account, first, last, gap)
        self.guard()
        return dict(counts, folder=folder, first=first, last=last, next=following, gaps=sorted(gaps),
                    listing="incomplete" if following or gaps else "exhausted")

    def outgoing(self, intent, packet, state, observation=None, original=None):
        check(packet["project"] == self.history.project and packet["destination"]["account"] == self.account,
              "wrong outbound project")
        parent = packet.get("native_reply") or {}
        reference = packet.get("reference", "")
        chat = packet.get("outside", {}).get("to", packet["destination"]["conversation"])
        path = self.save(source=intent, chat=chat, sender=self.account, direction="outgoing",
                         text=packet["body"], state="prepared", links=(reference,) if STAMP.fullmatch(reference) else (),
                         parent=parent.get("in_reply_to") or parent.get("quoted"),
                         audience="group" if self.history.group else "private")
        if state != "prepared":
            receipt = observation or {}
            self.note(path, state, observed=receipt.get("observed"), provider_id=receipt.get("provider_id"),
                      raw=original and original["raw"], omissions=("sent original unavailable",)
                      if self.provider == "Gmail" and state == "provider-accepted" and not original else ())
        return path


def mail_item(recorder, row):
    """One already authorized mailbox observation. Sent items never enter the routing Inbox."""
    check(recorder.provider == "Gmail" and row["account"] == recorder.account, "different mailbox")
    labels = set(row["labels"])
    check(not labels.intersection({"SPAM", "TRASH", "DRAFT"}) and labels.intersection({"INBOX", "SENT"}),
          "unavailable mail")
    msg = BytesParser(policy=policy.default).parsebytes(row["raw"])
    sent = "SENT" in labels
    sender = str(msg.get("From", "unknown"))
    if sent:
        check([a.addr_spec.casefold() for f in msg.get_all("From", []) for a in f.addresses] ==
              [recorder.account.casefold()], "unverified sent copy")
    return recorder.save(source=row["id"], chat=row["conversation"], sender=sender, text=row["text"],
                         provider_time=row["observed"], direction="outgoing" if sent else "incoming",
                         audience="private" if sent else "open", raw=row["raw"],
                         state="provider-accepted" if sent else "observed", parent=str(msg.get("In-Reply-To", "")) or None)


def reconcile(recorder, fetch, first, last, *, cursor=None, pages=10):
    """Bounded read-only adapter for an approved Inbox + Sent listing, including non-Axis sends.

    fetch supplies verified mailbox pages and resolves Sent intents against the operator ledger.
    This function returns the next cursor. Only its caller can persist that cursor or fetch more.
    """
    check(1 <= pages <= 100 and recorder.provider == "Gmail", "invalid reconciliation")
    threads.observation_time(first)
    threads.observation_time(last)
    seen, paths = set(), []
    for _ in range(pages):
        recorder.guard()
        page = fetch(first, last, cursor)
        check(set(page["folders"]) == {"INBOX", "SENT"} and len(page["rows"]) <= 100, "invalid mailbox page")
        for row in page["rows"]:
            if row.get("missing"):
                recorder.gap(recorder.account, first, last, "missing")
                continue
            if row.get("intent"):
                check(row["account"] == recorder.account and "SENT" in row["labels"]
                      and row["observation"]["intent"] == row["intent"]
                      and row["observation"]["packet_digest"] == digest(row["packet"]), "unverified readback")
                path = recorder.outgoing(row["intent"], row["packet"], row["observation"]["state"],
                                         row["observation"], row)
            else:
                path = mail_item(recorder, row)
            paths.append(path)
        if page.get("gap"):
            recorder.gap(recorder.account, first, last, page["gap"])
        if page["next"] is None:
            return dict(paths=paths, next=None, listing="exhausted")
        seen.add(cursor)
        cursor = page["next"]
        check(type(cursor) is str and cursor and cursor not in seen, "mailbox pagination stalled")
    return dict(paths=paths, next=cursor, listing="incomplete")


def unit_files(row):
    rel = row["path"]
    files = {rel[:-3] + "/" + name: value for name, value in row["files"].items()}
    files[rel] = row["sha256"]
    return files


def checkpoint_matches(root, checkpoint, files):
    """Read known paths from a named project-local Git commit. No alternate object store or network."""
    import shutil
    try:
        git = shutil.which("git")
        repo = directory(root, ".git")
        if not git or os.path.lexists(repo / "objects/info/alternates") or os.path.lexists(repo / "commondir"):
            return False
        env = {k: os.environ[k] for k in ("PATH", "SystemRoot") if k in os.environ}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_OPTIONAL_LOCKS="0",
                   GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_TERMINAL_PROMPT="0")

        def read(option, name):
            data = subprocess.run([git, "--no-replace-objects", "--git-dir=" + str(repo), "cat-file", option, name],
                                  env=env, cwd=root, timeout=5, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  check=True)
            return data.stdout
        if read("-t", checkpoint).strip() != b"commit":
            return False
        inside = archive.archive_inside(root)
        for rel, expected in files.items():
            paths = [rel] + ([inside + "/" + rel] if inside else [])
            confirmed = False
            for path in paths:
                name = checkpoint + ":" + path
                try:
                    size = int(read("-s", name))
                except subprocess.CalledProcessError:
                    continue
                if not 0 <= size <= READ_LIMIT or sha(read("blob", name)) != expected:
                    return False
                confirmed = True
            if not confirmed:
                return False
        return True
    except (ValueError, OSError, subprocess.SubprocessError):
        return False


def archive_channel(store, key, authorize):
    return _archive_unit(store, key, authorize, "Channels")


def archive_submission(store, name, authorize):
    """Archive an acknowledged, settled envelope only. Never retire queue work."""
    store.require_main()
    core.identity(name[:-3])
    check(name.endswith(".md"), "invalid Submission name")
    with threads.transport.submissions_lock(store):
        return _archive_unit(store, RETAINED + name, authorize, "Submissions")


def _archive_unit(store, key, authorize, family):
    """Copy and verify one unit. Existing Team and Job archivers keep their own settlement gates."""
    history = History(store)
    root = store.root
    destination, reason = archive._usable(root)
    check(destination is not None and not reason and destination.resolve() == destination,
          "archive unavailable")
    external = archive.archive_inside(root) is None
    tracked = any(os.path.lexists(p / ".git") for p in (root, *root.parents))

    def guard():
        store.require_main()
        store.require_placement()
        check(archive.archiving_level(root) != "Never" and archive._usable(root) == (destination, "")
              and destination.resolve() == destination, "archive held")
        if external:
            try:
                owner = regular(destination, "_Axis/History.project")
            except OSError as error:
                raise ValueError("archive project identity unavailable") from error
            check(owner == (history.project + "\n").encode(), "archive project mismatch")

    with writer(history, guard):
        report = history.search(key=key, families=(family,))
        check(report["total"] == 1 and not {"archive unavailable", "archive receipt unresolved"}.intersection(
            report["gaps"]), "unresolved message")
        row = report["rows"][0]
        rel = row["path"]
        if family == "Channels":
            check(row["state"] not in DELIVERY[:3] and row["record"]["kind"] != "gap", "pending channel item")
        else:
            store.require_history()
            name = Path(rel).name
            check(not os.path.lexists(root / "_Axis/Submissions" / name), "pending Submission")
            threads.transport.settlement(store, name, threads.transport.retained_bytes(store, name))
        for ref in row["links"]:
            if ref.startswith(RETAINED):
                check(not os.path.lexists(root / ("_Axis/Submissions/" + Path(ref).name)), "pending intake")
                check(history.search(key=ref, families=("Submissions",))["total"] == 1, "unresolved intake")
        files = unit_files(row)
        unit = dict(project=history.project, path=rel, files=files)

        def permission():
            guard()
            if family == "Submissions":
                check(not os.path.lexists(root / "_Axis/Submissions" / name), "pending Submission")
            holds = archive._transaction_holds(root)
            check(not any(archive._held(holds, path) for path in files), "transaction holds archive")
            proof = authorize(destination, json.loads(encode(unit)))
            check(proof.get("permission") is True and proof.get("settled") is True
                  and proof.get("unit") == digest(unit), "archive permission or settlement missing")
            if external and tracked:
                check(re.fullmatch("[a-f0-9]{40}|[a-f0-9]{64}", proof.get("checkpoint", "")),
                      "verified private checkpoint required")
            return proof.get("checkpoint") if external and tracked else None

        checkpoint = permission()
        check(not checkpoint or checkpoint_matches(root, checkpoint, files), "private checkpoint mismatch")
        target, error = archive.ensure_archive(root)
        check(target == destination and not error, "archive changed")
        for path, expected in files.items():
            check(permission() == checkpoint, "archive permission changed")
            raw = copies((root, destination), path)
            check(sha(raw) == expected, "archive source changed")
            persist(destination, path, raw)
        # A verified receipt precedes the first source retirement. A repeated call resumes only identical bytes.
        check(all(sha(regular(destination, p)) == value for p, value in files.items()), "archive verification")
        check(permission() == checkpoint, "archive permission changed")
        receipt = dict(unit, checkpoint=checkpoint, location="external" if external else "internal")
        folder = "_Axis/HistoryReceipts/"
        name = digest(rel) + ".json"
        if os.path.lexists(root / folder / name):
            first = receipt_for(root, name, history.project)
            check(first["path"] == rel and first["files"].items() <= files.items(), "archive proof changed")
            if first != receipt:
                name = digest(receipt) + ".json"
        persist(root, folder + name, encode(receipt))
        check(receipt_for(root, name, history.project) == receipt, "archive receipt unresolved")
        for path, expected in files.items():
            if not os.path.lexists(root / path):
                continue
            check(permission() == checkpoint, "archive permission changed")
            check(sha(regular(root, path)) == sha(regular(destination, path)) == expected, "archive changed")
            (root / path).unlink()
        return receipt


def main(argv=None):
    p = argparse.ArgumentParser(description="Inspect observed project history offline")
    p.add_argument("--root", required=True)
    p.add_argument("--session", required=True)
    p.add_argument("--key-file", default="")
    p.add_argument("--family", action="append", choices=FAMILIES)
    p.add_argument("--key", help="record ID or original project-relative path")
    p.add_argument("--text", default="")
    p.add_argument("--traverse", action="store_true")
    p.add_argument("--offset", type=int, default=0)
    p.add_argument("--limit", type=int, default=50)
    p.add_argument("--coverage", action="store_true", help="channel storage and observation coverage only")
    p.add_argument("--checkpoint", help="compare with one explicitly selected private local commit")
    args = p.parse_args(argv)
    store = None
    try:
        store = core.Store(args.root, args.session, proof=args.key_file)
        check(not args.checkpoint or args.coverage, "checkpoint requires coverage")
        view = History(store)
        result = (view.coverage(args.checkpoint) if args.coverage else
                  view.search(query=args.text, families=args.family, key=args.key, traverse=args.traverse,
                              offset=args.offset, limit=args.limit))
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except FAILURES:
        print(json.dumps({"status": "history unavailable"}))
        return 2
    finally:
        if store is not None:
            store.io.close()


if __name__ == "__main__":
    sys.exit(main())

