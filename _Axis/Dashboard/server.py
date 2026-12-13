#!/usr/bin/env python3
"""Loopback-only, read-only HTTP server for the Axis Dashboard."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import html
import ipaddress
import mimetypes
import os
import re
import secrets
import signal
import socket
import stat
import tempfile
import threading
import time
from datetime import datetime, timezone
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

# BEGIN GENERATED: project-files
PROJECT_FILES=('PROJECT.md','PLAN.md','INITIATIVES.md','TASKS.md','GUIDANCE.md','SETTINGS.md','MINDSET.md','DIRECTIVES.md')
def project_file(root,name):
    """Path of project file NAME: in _Instructions/ once moved; before, in _Config/ or _Axis/, where GUIDANCE.md was
    INSTRUCTIONS.md. Newest place first; two differing copies are an error, never a choice."""
    import pathlib
    if name not in PROJECT_FILES:raise ValueError('not a project file: '+str(name))
    old='INSTRUCTIONS.md' if name=='GUIDANCE.md' else name;base=pathlib.Path(root)
    places=[base/'_Instructions'/name,base/'_Config'/old,base/'_Axis'/old];found=[p for p in places if p.is_file()]
    for p in found[1:]:
        if p.read_bytes()!=found[0].read_bytes():raise ValueError('project file differs between '+found[0].relative_to(base).as_posix()+' and '+p.relative_to(base).as_posix()+': '+name)
    return found[0] if found else places[0]
def project_name(root,name):
    """Project-relative name of project file NAME, by the same rule: `_Instructions/NAME`, else its earlier place."""
    import pathlib
    return project_file(root,name).relative_to(pathlib.Path(root)).as_posix()
# END GENERATED: project-files

BLOCKED_PARTS = {
    "Secrets",
    "_Temp",
    "_Trash",
    ".git",
    ".obsidian",
    ".claude",
    ".codex",
    ".cursor",
    ".gemini",
    ".vscode",
    ".trash",
    "node_modules",
}
AXIS_RECORD_FAMILIES = {
    "Agents",
    "Tracking",
    "Tasks",
    "Followups",
    "Reminders",
    "Ideas",
    "Notes",
    "Logs",
    "Reviews",
    "Status",
    "Snapshots",
    "CX",
    "Audit",
    "Teams",
    "Messages",
    "Jobs",
    "Schedules",
}
AXIS_ROOT_FILES = {"CHANGELOG.md"}
# Read-only documents the Dashboard menu and viewer open (2.02): the User Manual, Glossary, Specification,
# Manifest and the Snapshot index. Product documentation and index records only; no Secrets or host files.
AXIS_ROOT_FILES |= {"USERMANUAL.md", "HELPINDEX.md", "GLOSSARY.md", "SPECIFICATION.md", "MANIFEST.md", "SNAPSHOTS.md", "TEAMS.md", "MESSAGES.md", "JOBS.md", "SCHEDULES.md"}
# The project files the Dashboard reads, served from _Instructions/ by exact name, never the folder: the Guidance,
# Mindset and Directives stay outside the read contract. A request for the same name in _Config/ (a page loaded before
# the move) is answered from the same place.
CONFIG_FILES = {"PROJECT.md", "SETTINGS.md", "PLAN.md", "INITIATIVES.md", "TASKS.md"}
DASHBOARD_FILES = {
    "index.html",
    "mermaid-11.16.1.min.js",
    "plan-diagram.svg",
    "plan-diagram.png",
    "plan-diagram.mermaid",
}
FLAG_FILES = {
    "model",
    "model-access",
    "host-spawn",
    "host-parallel",
    "host-shell",
    "host-local-llm",
    "host-cloud-sync",
    "host-storage",
    "local-aptitude",
}
# The brand package's web assets, served read-only so the Dashboard uses the Axis look (2.01).
BRANDING_FILES = {
    ("css", "axis-brand.css"),
    ("fonts", "inter.woff2"),
    ("fonts", "ibmplexmono.woff2"),
    ("fonts", "ibmplexmono-bold.woff2"),
    ("svg", "logo", "logo.svg"),
    ("svg", "logo", "logo-reversed.svg"),
    ("svg", "mark", "mark.svg"),
    ("svg", "mark", "mark-reversed.svg"),
    ("svg", "illustrations", "pattern.svg"),
    ("favicon", "favicon.svg"),
}
WIKI_ADMIN_FILES = {
    "Library-Index.md",
    "Library-Activity.md",
    "Library-Status.md",
}
# Stop and restart ([Practices > Dashboard]): a started server writes its server record, the machine-local
# Flag `_Axis/Flags/dashboard-server` (never served), watches it while it serves, and stops itself when the
# record becomes a stop request naming its token, is removed, or names another token. Axis sends no signal.
RECORD_FLAG = "dashboard-server"
RECORD_STATES = ("running", "stop")
CHALLENGE_HEADER = "X-Axis-Dashboard-Challenge"
PROOF_HEADER = "X-Axis-Dashboard-Proof"
PROOF_CONTEXT = b"axis-dashboard-server-v1\n"
WATCH_SECONDS = 1.0
STOP_WAIT_SECONDS = 5.0
PROBE_SECONDS = 1.5
RECORD_LIMIT = 4096


class DeniedPath(ValueError):
    """Raised when a request is outside the Dashboard's read contract."""


def normalize_request_path(target: str) -> tuple[tuple[str, ...], bool]:
    """Return decoded path components and whether the URL requested a directory."""
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc or parsed.fragment or target.startswith("//"):
        raise DeniedPath("only origin-form request paths are accepted")
    raw = parsed.path
    if len(raw) > 4096 or not raw.startswith("/"):
        raise DeniedPath("invalid request path")

    decoded = raw
    for _ in range(4):
        newer = unquote(decoded)
        if newer == decoded:
            break
        decoded = newer
    if "%" in decoded or "\\" in decoded or "\x00" in decoded:
        raise DeniedPath("ambiguous path encoding")

    directory = decoded.endswith("/")
    parts = tuple(part for part in decoded.split("/") if part)
    if any(part in {".", ".."} or part.startswith(".") or part in BLOCKED_PARTS for part in parts):
        raise DeniedPath("blocked path")
    return parts, directory


# Memos (2.08): User-facing Markdown memos, project reports among them; listed and read like records, never written. The archive
# folder ([Settings > Archive Location]) stays outside the read contract: the Dashboard shows the project's live records.
MEMO_DIRECTORIES = {("_Memos",)}


def message_record_directory(parts):
    if parts[:2] != ('_Axis','Messages'):return False
    rest=parts[2:]
    return rest==('Individual',) or len(rest)==2 and rest[0]=='Teams' and re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z',rest[1]) is not None


def is_allowed_file(parts: tuple[str, ...]) -> bool:
    if message_record_directory(parts[:-1]) and re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z\.md',parts[-1]):return True
    if len(parts) >= 2 and parts[:-1] in MEMO_DIRECTORIES and parts[-1].endswith(".md"):
        return True
    if len(parts) == 2 and parts[0] == "_Axis" and parts[1] in AXIS_ROOT_FILES:
        return True
    if len(parts) == 2 and parts[0] in ("_Instructions", "_Config") and parts[1] in CONFIG_FILES:
        return True
    if len(parts) == 3 and parts[:2] == ("_Axis", "Dashboard") and parts[2] in DASHBOARD_FILES:
        return True
    if len(parts) == 3 and parts[:2] == ("_Axis", "Flags") and parts[2] in FLAG_FILES:
        return True
    if (
        len(parts) == 3
        and parts[0] == "_Axis"
        and parts[1] in AXIS_RECORD_FAMILIES
        and parts[2].endswith(".md")
    ):
        return True
    # A `.kill` tombstone beside an Agents Marker means that session is dead at any
    # age; served so the Agents card can mark killed sessions as stopped.
    if len(parts) == 3 and parts[:2] == ("_Axis", "Agents") and parts[2].endswith(".kill"):
        return True
    if len(parts) == 3 and parts[:2] == ("_Axis", "Wiki") and parts[2] in WIKI_ADMIN_FILES:
        return True
    if len(parts) >= 4 and parts[:2] == ("_Axis", "Branding") and parts[2:] in BRANDING_FILES:
        return True
    return False


def is_record_directory(parts: tuple[str, ...]) -> bool:
    return len(parts) == 2 and parts[0] == "_Axis" and parts[1] in AXIS_RECORD_FAMILIES


def is_lock_directory(parts: tuple[str, ...]) -> bool:
    if not parts or not parts[-1].endswith(".lock"):
        return False
    parent = parts[:-1]
    return parent in {(), ("_Axis",), ("_Instructions",)} or is_record_directory(parent)


def is_browsable_directory(parts: tuple[str, ...]) -> bool:
    if message_record_directory(parts) or parts==('_Axis','Messages','Teams'):return True
    if parts in {(), ("_Axis",), ("_Instructions",)} or is_record_directory(parts):
        return True
    if parts == ("_Axis", "Dashboard"):
        return True
    if parts == ("_Axis", "Submissions"):
        return True
    if parts in MEMO_DIRECTORIES:
        return True
    return False


def contains_symlink(root: Path, parts: tuple[str, ...]) -> bool:
    current = root
    for part in parts:
        current = current / part
        try:
            if current.is_symlink():
                return True
        except OSError:
            return True
    return False


def resolve_under_root(root: Path, parts: tuple[str, ...]) -> Path:
    root = root.resolve()
    if contains_symlink(root, parts):
        raise DeniedPath("symbolic links are not served")
    candidate = root.joinpath(*parts)
    resolved = candidate.resolve(strict=False)
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise DeniedPath("path leaves project root") from exc
    return resolved


def is_allowed_file_for_root(root: Path, parts: tuple[str, ...]) -> bool:
    return is_allowed_file(parts)


def project_file_parts(root: Path, parts: tuple[str, ...]) -> tuple[str, ...]:
    """Where a served project file is: until the first start after an update has moved it, still in _Config/ or _Axis/."""
    if len(parts) == 2 and parts[0] in ("_Instructions", "_Config") and parts[1] in CONFIG_FILES:
        return project_file(root, parts[1]).parts[-2:]
    return parts


def visible_directory_entries(root: Path, parts: tuple[str, ...]) -> list[tuple[str, bool]]:
    directory = resolve_under_root(root, parts)
    if not directory.is_dir():
        raise FileNotFoundError

    entries: list[tuple[str, bool]] = []
    for child in directory.iterdir():
        name = child.name
        child_parts = parts + (name,)
        if name.startswith(".") or name in BLOCKED_PARTS or child.is_symlink():
            continue
        try:
            if child.is_dir():
                if is_lock_directory(child_parts):
                    entries.append((name, True))
                elif is_record_directory(parts) and not is_browsable_directory(child_parts):
                    continue
                elif is_browsable_directory(child_parts):
                    entries.append((name, True))
            elif child.is_file() and (
                is_allowed_file_for_root(root, child_parts)
                # Submissions are listed by NAME only - the Dashboard's queue count;
                # submitted bodies stay outside the read contract.
                or (parts == ("_Axis", "Submissions") and name.endswith(".md") and not name.startswith("_"))
            ):
                entries.append((name, False))
        except OSError:
            continue
    return sorted(entries, key=lambda item: (not item[1], item[0].lower()))


class AxisDashboardHandler(BaseHTTPRequestHandler):
    server_version = "AxisDashboard/1"

    def parse_request(self) -> bool:
        if not super().parse_request():
            return False
        # Loopback binding alone does not constrain the browser's HTTP origin.
        # Reject duplicates as well as comma-joined authorities; never resolve DNS.
        hosts = self.headers.get_all("Host", [])
        if len(hosts) != 1:
            self.send_error(400, "one Host header is required")
            return False
        if hosts[0].lower() not in self.server.allowed_authorities:
            self.send_error(403, "unsupported Dashboard authority")
            return False
        return True

    @property
    def project_root(self) -> Path:
        return self.server.project_root  # type: ignore[attr-defined]

    def log_message(self, fmt: str, *args: object) -> None:
        print(f"{self.address_string()} - {fmt % args}")

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        super().end_headers()

    def do_GET(self) -> None:
        self._serve(head_only=False)

    def do_HEAD(self) -> None:
        self._serve(head_only=True)

    def do_POST(self) -> None:
        self._method_not_allowed()

    def do_PUT(self) -> None:
        self._method_not_allowed()

    def do_DELETE(self) -> None:
        self._method_not_allowed()

    def do_PATCH(self) -> None:
        self._method_not_allowed()

    def _method_not_allowed(self) -> None:
        self.send_response(405)
        self.send_header("Allow", "GET, HEAD")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _serve(self, head_only: bool) -> None:
        try:
            parts, directory_request = normalize_request_path(self.path)
            if parts == ("_Axis", "Dashboard") and directory_request:
                self._serve_file(parts + ("index.html",), head_only)
                return
            if parts == ("_Axis", "Dashboard", "project-path") and not directory_request:
                self._serve_project_path(head_only)
                return
            if is_lock_directory(parts) and directory_request:
                if not head_only:
                    raise DeniedPath("lock contents are not served")
                self._serve_lock_head(parts)
                return
            if directory_request and is_browsable_directory(parts):
                self._serve_listing(parts, head_only)
                return
            if not directory_request and is_allowed_file_for_root(self.project_root, parts):
                self._serve_file(parts, head_only)
                return
            raise DeniedPath("path is outside the Dashboard read contract")
        except DeniedPath as exc:
            self.send_error(403, str(exc))
        except FileNotFoundError:
            self.send_error(404, "not found")
        except OSError:
            self.send_error(404, "not found")

    def _serve_project_path(self, head_only: bool) -> None:
        """The project folder for the Dashboard title (2.02): shortened to ~/... inside the home folder, like ^status."""
        root = self.project_root.resolve()
        home = Path.home().resolve()
        try:
            shown = "~/" + root.relative_to(home).as_posix() if root != home else "~"
        except ValueError:
            shown = root.as_posix()
        body = (shown + "\n").encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        # A server with a record proves it is that record's server: an HMAC of the caller's
        # fresh challenge under the record's token. The token itself is never sent.
        token = self.server.stop_token  # type: ignore[attr-defined]
        challenges = self.headers.get_all(CHALLENGE_HEADER, [])
        if token and len(challenges) == 1 and re.fullmatch(r"[0-9a-f]{32,128}", challenges[0]):
            self.send_header(PROOF_HEADER, server_proof(token, challenges[0]))
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def _serve_lock_head(self, parts: tuple[str, ...]) -> None:
        path = resolve_under_root(self.project_root, parts)
        if not path.is_dir():
            raise FileNotFoundError
        stat = path.stat()
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.send_header("Last-Modified", formatdate(stat.st_mtime, usegmt=True))
        self.end_headers()

    def _serve_file(self, parts: tuple[str, ...], head_only: bool) -> None:
        try:
            parts = project_file_parts(self.project_root, parts)
        except ValueError as exc:
            # Two differing copies of a project file: that error, never one of them.
            self.send_error(409, str(exc))
            return
        path = resolve_under_root(self.project_root, parts)
        if not path.is_file():
            raise FileNotFoundError
        stat = path.stat()
        suffix = path.suffix.lower()
        if suffix in {".md", ".mermaid", ".kill", ""}:
            content_type = "text/plain; charset=utf-8"
        else:
            content_type = {".woff2": "font/woff2", ".svg": "image/svg+xml", ".css": "text/css; charset=utf-8"}.get(path.suffix) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(stat.st_size))
        self.send_header("Last-Modified", formatdate(stat.st_mtime, usegmt=True))
        if parts == ("_Axis", "Dashboard", "index.html"):
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; connect-src 'self'; img-src 'self' data:; "
                "script-src 'self' 'unsafe-inline'; font-src 'self'; "
                "style-src 'self' 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'",
            )
        elif suffix == ".svg":
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
        self.end_headers()
        if not head_only:
            with path.open("rb") as source:
                while chunk := source.read(64 * 1024):
                    self.wfile.write(chunk)

    def _serve_listing(self, parts: tuple[str, ...], head_only: bool) -> None:
        entries = visible_directory_entries(self.project_root, parts)
        rows = []
        for name, is_directory in entries:
            shown = name + ("/" if is_directory else "")
            href = quote(name) + ("/" if is_directory else "")
            rows.append(f'<li><a href="{href}">{html.escape(shown)}</a></li>')
        title = "/" + "/".join(parts) + ("/" if parts else "")
        body = (
            "<!doctype html><meta charset=\"utf-8\">"
            f"<title>{html.escape(title)}</title><ul>{''.join(rows)}</ul>"
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'")
        self.end_headers()
        if not head_only:
            self.wfile.write(body)


class AxisDashboardServer(ThreadingHTTPServer):
    daemon_threads = True
    # A client may open many connections at once; queue them rather than reset them.
    request_queue_size = 128
    project_root: Path
    allowed_authorities: set[str]
    stop_token: str | None = None


class AxisDashboardServerV6(AxisDashboardServer):
    address_family = socket.AF_INET6


def check_bind_and_root(bind: str, root: Path) -> tuple[ipaddress.IPv4Address | ipaddress.IPv6Address, Path]:
    try:
        address = ipaddress.ip_address(bind)
    except ValueError as exc:
        raise ValueError("--bind must be a loopback IP address") from exc
    if not address.is_loopback:
        raise ValueError("--bind must be loopback; use 127.0.0.1 or ::1")

    root = root.resolve()
    if not (root / "_Axis" / "Dashboard" / "index.html").is_file():
        raise ValueError("project root does not contain _Axis/Dashboard/index.html")
    return address, root


def create_server(bind: str, port: int, root: Path) -> AxisDashboardServer:
    address, root = check_bind_and_root(bind, root)
    server_class = AxisDashboardServerV6 if address.version == 6 else AxisDashboardServer
    server = server_class((bind, port), AxisDashboardHandler)
    server.project_root = root
    actual_port = server.server_address[1]
    host = f"[{address.compressed}]" if address.version == 6 else address.compressed
    server.allowed_authorities = {f"{name}:{actual_port}" for name in (host, "localhost")}
    if actual_port == 80:
        server.allowed_authorities.update({host, "localhost"})
    return server


def record_path(root: Path) -> Path:
    return root / "_Axis" / "Flags" / RECORD_FLAG


def utc_timestamp() -> str:
    now = datetime.now(timezone.utc)
    return now.strftime("%Y.%m.%d.%H.%M.%S.") + f"{now.microsecond // 1000:03d}Z"


def server_proof(token: str, challenge: str) -> str:
    return hmac.new(bytes.fromhex(token), PROOF_CONTEXT + challenge.encode("ascii"), hashlib.sha256).hexdigest()


def read_record_text(root: Path) -> str:
    """The record's text: a regular file of at most RECORD_LIMIT bytes, never read through a link, a FIFO or a
    directory. A missing record raises FileNotFoundError; any other unsafe or unreadable record raises OSError."""
    path = record_path(root)
    if path.is_symlink():
        raise OSError(f"the server record is a symbolic link: {path}")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size > RECORD_LIMIT:
            raise OSError(f"the server record is not a small regular file: {path}")
        data = os.read(descriptor, RECORD_LIMIT + 1)
    finally:
        os.close(descriptor)
    if len(data) > RECORD_LIMIT:
        raise OSError(f"the server record is not a small regular file: {path}")
    return data.decode("utf-8", errors="replace")


def read_record(root: Path) -> dict | None:
    """The server record, or None when it is absent under Reading Flags.

    Line 1 `running` or `stop` whose fields do not name a process, a loopback address, a port
    and a token gives a record marked malformed: nothing can be proved from it.
    """
    try:
        raw = read_record_text(root)
    except FileNotFoundError:
        return None
    lines = raw.splitlines()
    state = lines[0].strip() if lines else ""
    if state not in RECORD_STATES:
        return None
    fields: dict[str, str] = {}
    for line in lines[1:]:
        key, separator, value = line.partition(":")
        if separator:
            fields.setdefault(key.strip(), value.strip())
    record: dict = {"state": state, "raw": raw, "malformed": True}
    try:
        pid, port = int(fields["pid"]), int(fields["port"])
        address = ipaddress.ip_address(fields["address"])
    except (KeyError, ValueError):
        return record
    token = fields.get("token", "")
    if pid > 0 and 0 < port <= 65535 and address.is_loopback and re.fullmatch(r"[0-9a-f]{64}", token):
        record.update(malformed=False, pid=pid, address=address.compressed, port=port, token=token,
                      started=fields.get("started", ""))
    return record


def write_record(root: Path, state: str, fields: list[tuple[str, object]]) -> None:
    """Replace the record in one step: a private temporary file beside it, then a rename."""
    path = record_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".dashboard-server.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(state + "\n" + "".join(f"{key}: {value}\n" for key, value in fields))
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def record_is(root: Path, raw: str) -> bool:
    try:
        return read_record_text(root) == raw
    except FileNotFoundError:
        return False


def remove_record_if_unchanged(root: Path, raw: str) -> bool:
    """Remove the record only while it still reads exactly RAW, so a newer server's record survives."""
    if not record_is(root, raw):
        return False
    try:
        record_path(root).unlink()
    except FileNotFoundError:
        return False
    return True


def authority(address: str, port: int) -> str:
    return f"[{address}]:{port}" if ":" in address else f"{address}:{port}"


def answers_with_token(address: str, port: int, token: str, timeout: float = PROBE_SECONDS) -> bool:
    """True only when the listener on the recorded loopback ADDRESS:PORT proves it holds TOKEN.

    One HEAD request with a fresh challenge; a refused, silent, foreign or wrong answer is False.
    """
    challenge = secrets.token_hex(32)
    deadline = time.monotonic() + timeout
    request = (f"HEAD /_Axis/Dashboard/project-path HTTP/1.1\r\nHost: {authority(address, port)}\r\n"
               f"{CHALLENGE_HEADER}: {challenge}\r\nConnection: close\r\n\r\n").encode("ascii")
    answer = b""
    try:
        with socket.create_connection((address, port), timeout=timeout) as connection:
            connection.sendall(request)
            while b"\r\n\r\n" not in answer and len(answer) < 16384:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                connection.settimeout(remaining)
                chunk = connection.recv(4096)
                if not chunk:
                    break
                answer += chunk
    except OSError:
        return False
    lines = answer.split(b"\r\n\r\n", 1)[0].decode("latin-1").split("\r\n")
    if not re.fullmatch(r"HTTP/1\.[01] 200(?: .*)?", lines[0]):
        return False
    proofs = [line.partition(":")[2].strip() for line in lines[1:]
              if line.partition(":")[0].strip().lower() == PROOF_HEADER.lower()]
    return (len(proofs) == 1 and re.fullmatch(r"[0-9a-f]{64}", proofs[0]) is not None
            and hmac.compare_digest(proofs[0], server_proof(token, challenge)))


def stop_server(root: Path, wait: float = STOP_WAIT_SECONDS) -> tuple[str, dict | None]:
    """Stop this project's server through its record: `none`, `stopped`, `stale` or `unconfirmed`.

    Only a listener that proves the record's token is asked to stop, and only by the record;
    no signal is sent and no process or port the record does not prove is touched.
    """
    for _ in range(3):
        record = read_record(root)
        if record is None:
            return "none", None
        if record["malformed"] or not answers_with_token(record["address"], record["port"], record["token"]):
            if remove_record_if_unchanged(root, record["raw"]):
                return "stale", record
            continue  # the record changed meanwhile: read it again
        if not record_is(root, record["raw"]):
            continue
        fields = [(key, record[key]) for key in ("pid", "address", "port", "token", "started")]
        write_record(root, "stop", fields + [("requested", utc_timestamp())])
        request = read_record_text(root)
        deadline = time.monotonic() + wait
        while True:
            current = read_record(root)
            gone = current is None or current.get("token") != record["token"]
            if gone or record_is(root, request):
                # Confirmed once that listener no longer proves the token: its record is removed
                # by the server, or (when it could not remove it) the stop request is cleared here.
                if not answers_with_token(record["address"], record["port"], record["token"], timeout=0.5):
                    if not gone:
                        remove_record_if_unchanged(root, request)
                    return "stopped", record
            if time.monotonic() >= deadline:
                return "unconfirmed", record
            time.sleep(0.25)
    return "unconfirmed", None


def stop_line(outcome: str, record: dict | None, wait: float) -> str:
    where = ""
    if record and not record["malformed"]:
        where = f"{authority(record['address'], record['port'])}, process {record['pid']}"
    text = {
        "none": "no Dashboard server record for this project",
        "stopped": f"the server at {where} has stopped",
        "stale": (f"cleared the record of a server that no longer answers ({where}); nothing else was touched"
                  if where else "cleared a malformed server record; nothing else was touched"),
        "unconfirmed": (f"the server at {where} did not confirm within {wait:g} seconds; its stop request stays"
                        if where else "the server record kept changing; nothing was stopped"),
    }[outcome]
    return f"Axis Dashboard stop: {outcome} - {text}"


def watch_record(server: AxisDashboardServer, root: Path, token: str, stopping: threading.Event,
                 reasons: list[str], interval: float = WATCH_SECONDS) -> None:
    """Stop the server when its record is replaced by its stop request, or is removed or names another token
    on two reads in a row, so a record seen half-written once is read again."""
    pending = ""
    while not stopping.wait(interval):
        try:
            record = read_record(root)
        except OSError:
            continue  # unreadable for now: keep serving and look again
        if record is None:
            reason = "its server record was removed"
        elif record.get("token") != token:
            reason = "its server record names another server"
        elif record["state"] == "stop":
            reason = "a stop was requested"
        else:
            pending = ""
            continue
        if reason != "a stop was requested" and reason != pending:
            pending = reason
            continue
        reasons.append(reason)
        server.shutdown()
        return


def remove_own_record(root: Path, token: str) -> None:
    try:
        record = read_record(root)
        if record is not None and record.get("token") == token:
            remove_record_if_unchanged(root, record["raw"])
    except OSError:
        pass


def end_on_terminate() -> None:
    """A terminate request ends the server as Ctrl-C does, so it removes its record on the way out."""
    def interrupt(signum: int, frame: object) -> None:
        raise KeyboardInterrupt
    try:
        signal.signal(signal.SIGTERM, interrupt)
    except (AttributeError, OSError, ValueError):
        pass


def main() -> int:
    default_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Serve the Axis Dashboard over loopback only.")
    parser.add_argument("--bind", default="127.0.0.1", help="loopback IP: 127.0.0.1 or ::1")
    parser.add_argument("--port", type=int, default=8000, help="TCP port (default: 8000)")
    parser.add_argument("--stop", action="store_true",
                        help="stop this project's running Dashboard server through its server record, then exit")
    parser.add_argument("--wait", type=float, default=STOP_WAIT_SECONDS, help=argparse.SUPPRESS)
    parser.add_argument("--root", type=Path, default=default_root, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 0.1 <= args.wait <= 60:
        parser.error("--wait must be between 0.1 and 60 seconds")
    if args.stop:
        try:
            outcome, record = stop_server(args.root.resolve(), args.wait)
        except OSError as exc:
            print(f"Axis Dashboard stop: error - {exc}", flush=True)
            return 1
        print(stop_line(outcome, record, args.wait), flush=True)
        return 1 if outcome == "unconfirmed" else 0
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    try:
        address, root = check_bind_and_root(args.bind, args.root)
    except ValueError as exc:
        parser.error(str(exc))
    # A live server of this project is replaced, never doubled: its stop request first, then the start.
    try:
        outcome, record = stop_server(root, args.wait)
        if outcome != "none":
            print(stop_line(outcome, record, args.wait), flush=True)
    except OSError as exc:
        print(f"Axis Dashboard stop: error - {exc}", flush=True)
    try:
        server = create_server(args.bind, args.port, root)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    actual_port = server.server_address[1]
    host = f"[{args.bind}]" if ":" in args.bind else args.bind
    url = f"http://{host}:{actual_port}/_Axis/Dashboard/"
    token = secrets.token_hex(32)
    server.stop_token = token
    stopping, reasons, unwatched = threading.Event(), [], ""
    end_on_terminate()
    try:
        try:
            write_record(root, "running", [("pid", os.getpid()), ("address", address.compressed),
                                           ("port", actual_port), ("token", token), ("started", utc_timestamp())])
        except OSError as exc:
            server.stop_token = None
            unwatched = f"No server record could be written ({exc}); stop this server with Ctrl-C."
        print(f"Axis Dashboard: {url}", flush=True)
        print("Serving approved read-only paths only. Press Ctrl-C to stop.", flush=True)
        if unwatched:
            print(unwatched, flush=True)
        else:
            threading.Thread(target=watch_record, args=(server, root, token, stopping, reasons), daemon=True).start()
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stopping.set()
        server.server_close()
        if not unwatched:
            remove_own_record(root, token)
    if reasons:
        print(f"Axis Dashboard stopped: {reasons[0]}.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
