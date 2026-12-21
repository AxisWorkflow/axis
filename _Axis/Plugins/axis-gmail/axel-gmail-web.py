"""Gmail through the owner's signed-in browser session: the only Axel code that talks to the browser.

Every call runs the installed OpenClaw CLI's `browser` commands against one browser profile of
one isolated OpenClaw profile, named by a private session file in the operator's service
directory. The file holds no secret; the sign-in stays inside the browser profile. Each page
script is a fixed constant below, called with JSON-encoded arguments. Every result is checked for
type, shape and size, and any other page, account or structure fails closed with a named reason.
"""
from __future__ import annotations
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint

import base64
import binascii
from contextlib import contextmanager
from email import policy
from email.parser import BytesHeaderParser
import hashlib
import hmac
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import secrets
import stat
import subprocess
import time
from urllib.parse import quote, urlsplit

try:
    io  # Bound by axel-connectors so that both share one ProviderError.
except NameError:
    _spec = importlib.util.spec_from_file_location("axis_axel_provider_io", Path(__file__).resolve().parents[2] / "Resources" / "axel-provider-io.py")
    io = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(io)

ProviderError = io.ProviderError
require = io.require
PREFIX = "https://mail.google.com/mail/u/0/"
SIGN_IN_HOST = "https://accounts.google.com/"
SCHEMA = "axis.axel-gmail-session/v1"
FIELDS = {"schema", "cli", "home", "state", "config", "browser_profile", "account"}
GID = re.compile(r"[0-9a-f]{10,32}\Z")
PROFILE_NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")
ADDRESS = re.compile(r"[A-Za-z0-9._%+'-]{1,64}@[A-Za-z0-9.-]{1,253}\Z")
SEARCH_ID = re.compile(r"[A-Za-z0-9._%+=$-]{1,200}@[A-Za-z0-9.-]{1,253}\Z")
TERM = re.compile(r"in:(?:inbox|sent|spam|trash|drafts|anywhere)|(?:from|to):[A-Za-z0-9._%+'@-]{3,254}"
                  r"|rfc822msgid:[A-Za-z0-9._%+=$@-]{3,460}|(?:after|before):[0-9]{1,12}|newer_than:[1-7]d")
LABELS = (("INBOX", "in:inbox"), ("SENT", "in:sent"), ("SPAM", "in:spam"), ("TRASH", "in:trash"), ("DRAFT", "in:drafts"))
PAGE_SIZE = 50
STATES = {"ok", "signed-out", "second-account", "page-unexpected", "structure-changed", "unavailable", "timeout",
          "not-found", "too-large", "editor-mismatch", "editor-open", "discard-unconfirmed"}
RAW_LIMIT = 1_800_000

# Shared helpers placed at the top of every page script. No argument is ever spliced into this text.
LIB = r"""
const P = "https://mail.google.com/mail/u/0/";
const wait = ms => new Promise(r => setTimeout(r, ms));
const onPage = () => location.origin + location.pathname === P;
const visible = sel => [...document.querySelectorAll(sel)].filter(e => e.offsetParent !== null);
async function feedOf(u) {
  let r;
  try { r = await fetch("/mail/u/" + u + "/feed/atom", {credentials: "include", redirect: "manual", cache: "no-store"}); }
  catch (e) { return {s: "unavailable"}; }
  if (r.type === "opaqueredirect" || r.status === 401 || r.status === 403) return {s: "signed-out"};
  if (r.status !== 200 || !(r.headers.get("content-type") || "").startsWith("text/xml")) return {s: "unavailable"};
  const t = await r.text();
  if (t.length > 1000000) return {s: "structure-changed"};
  const m = t.match(/<title>Gmail - Inbox for ([^<\s]{3,254})<\/title>/);
  const c = t.match(/<fullcount>(\d{1,9})<\/fullcount>/);
  if (!m || !c) return {s: "structure-changed"};
  const entries = [];
  for (const e of t.split("<entry>").slice(1, 101)) {
    const id = e.match(/<id>tag:gmail\.google\.com,2004:(\d{1,20})<\/id>/);
    const link = e.match(/message_id=([0-9a-f]{10,32})/);
    if (!id || !link) return {s: "structure-changed"};
    entries.push([id[1], link[1]]);
  }
  return {s: "ok", account: m[1], unread: c[1], entries};
}
async function who() {
  if (!onPage()) return {s: "page-unexpected"};
  const a = await feedOf(0);
  if (a.s !== "ok") return a;
  const b = await feedOf(1);
  if (b.s === "ok" && b.account.toLowerCase() !== a.account.toLowerCase()) return {s: "second-account"};
  if (b.s !== "ok" && b.s !== "signed-out") return b;
  return a;
}
function main() { const m = visible('div[role="main"]'); return m.length === 1 ? m[0] : null; }
function region(ed) { return ed ? ed.closest('div[role="region"]') : null; }
function people(box, name) {
  const field = box.querySelector('div[name="' + name + '"]');
  if (!field) return null;
  const found = new Set();
  for (const e of field.querySelectorAll("[data-hovercard-id],[email]"))
    found.add((e.getAttribute("email") || e.getAttribute("data-hovercard-id") || "").toLowerCase());
  for (const e of box.querySelectorAll('input[name="' + name + '"],textarea[name="' + name + '"]'))
    for (const v of (e.value || "").split(",")) if (v.trim()) found.add(v.trim().replace(/^.*<|>$/g, "").toLowerCase());
  return [...found];
}
const words = t => (t || "").split(/\s+/).filter(Boolean).join(" ");
async function setRecipient(box, to) {
  // The editor gets exactly one recipient, set here: Gmail may prefill a Reply-To or copies.
  for (const name of ["to", "cc", "bcc"]) {
    const field = box.querySelector('div[name="' + name + '"]');
    if (!field) return false;
    for (const chip of [...field.querySelectorAll("[data-hovercard-id],[email]")]) {
      if (!field.contains(chip)) continue;
      const addr = (chip.getAttribute("email") || chip.getAttribute("data-hovercard-id") || "").toLowerCase();
      if (name === "to" && addr === to.toLowerCase()) continue;
      const holder = chip.closest('[role="option"]');
      const remove = holder ? holder.querySelectorAll('[aria-label^="Remove"]') : [];
      if (remove.length !== 1) return false;
      press(remove[0]);
      await wait(200);
    }
  }
  const have = people(box, "to") || [];
  if (!have.includes(to.toLowerCase())) {
    const field = box.querySelector('div[name="to"]');
    const input = field ? field.querySelector("input") : null;
    if (!input) return false;
    input.focus();
    document.execCommand("insertText", false, to + ",");
    await wait(400);
  }
  return true;
}
function press(e) { for (const t of ["mousedown", "mouseup", "click"]) e.dispatchEvent(new MouseEvent(t, {bubbles: true})); }
const norm = x => { try { return decodeURIComponent(x.replace(/\+/g, "%20")); } catch (e) { return null; } };
const at = h => norm(location.hash) === norm(h);  // Gmail rewrites %20 in a search hash to +.
async function leave(h) {
  // Re-entering the view already shown would not load a fresh one; step to the inbox first.
  if (!at(h) && !(h.startsWith("#all/") && location.hash.startsWith("#all/"))) return;
  const before = main();
  location.hash = "#inbox";
  for (let i = 0; i < 40 && (main() === before || location.hash !== "#inbox"); i++) await wait(150);
}
"""

SCRIPTS = {
    "profile": r"""async (A) => {
  const w = await who();
  if (w.s !== "ok") return {s: w.s};
  return {s: "ok", account: w.account, unread: w.unread, entries: w.entries};
}""",
    "search": r"""async (A) => {
  const w = await who();
  if (w.s !== "ok") return {s: w.s};
  const lists = [];
  for (const q of A.qs) {
    const h = "#search/" + encodeURIComponent(q).replace(/%20/g, "+") + (A.page > 1 ? "/p" + A.page : "");
    await leave(h);
    const old = main();
    const previous = old ? [...old.querySelectorAll("tr.zA")] : [];
    location.hash = h;
    let last = null, same = 0, rows = null;
    for (let i = 0; i < 120; i++) {
      await wait(150);
      if (!onPage()) return {s: "page-unexpected"};
      const m = main();
      if (!at(h) || !m) { last = null; same = 0; continue; }
      let seen = null;
      const found = [...m.querySelectorAll("tr.zA")];
      if (m === old) {
        // A reused container alone proves nothing. Require a new list for this query.
        const fields = visible('input[name="q"]');
        const recent = q === "in:anywhere" || /^in:inbox newer_than:[1-7]d$/.test(q);
        if (!recent || A.page !== 1 || fields.length !== 1 || fields[0].value !== q ||
            !found.length || found.some(row => previous.includes(row))) {
          last = null; same = 0; continue;
        }
      }
      if (found.length) {
        seen = [];
        for (const r of found) {
          const s = new Set([...r.querySelectorAll("[data-legacy-thread-id][data-legacy-last-message-id]")].map(
            e => e.getAttribute("data-legacy-thread-id") + " " + e.getAttribute("data-legacy-last-message-id")));
          if (s.size !== 1) return {s: "structure-changed"};
          seen.push([...s][0].split(" "));
        }
      } else if (/No messages matched your search/.test(m.innerText || "")) seen = [];
      const key = seen === null ? null : JSON.stringify(seen);
      if (key !== null && key === last) { if (++same >= 3) { rows = seen; break; } }
      else { last = key; same = 0; }
    }
    if (rows === null) return {s: "timeout"};
    lists.push(rows);
  }
  if (A.inbox) {
    // Gmail can show 10, 25, 50 or 100 rows. Never infer exhaustion from a short page.
    const buttons = visible('[aria-label="Older"],[data-tooltip="Older"]');
    const button = buttons.length === 1 ? buttons[0] : null;
    const older = lists[0].length === 0 ? false : !button ? null :
      !(button.disabled === true || button.getAttribute("aria-disabled") === "true" ||
        button.getAttribute("disabled") !== null);
    return {s: "ok", account: w.account, rows: lists, older};
  }
  return {s: "ok", account: w.account, rows: lists};
}""",
    "raw": r"""async (A) => {
  const w = await who();
  if (w.s !== "ok") return {s: w.s};
  let r;
  try { r = await fetch("/mail/u/0/?view=att&th=" + A.id + "&attid=0&disp=comp&safe=1&zw", {credentials: "include", cache: "no-store"}); }
  catch (e) { return {s: "unavailable"}; }
  if (r.status !== 200 || !(r.headers.get("content-type") || "").startsWith("application/force-download")) return {s: "not-found"};
  if (!r.body || !r.body.getReader) return {s: "structure-changed"};
  // Keep the normal path byte-exact. For oversized inbound multipart/mixed originals only,
  // retain all headers, boundaries and text, eliding just explicitly attached base64 data.
  // Never apply this to sent-copy evidence. Unsupported forms stay visible for review.
  const reader = r.body.getReader();
  let text = "", carry = "", compact = false, phase = "header", boundary = "", fields = "";
  function line(s) {
    if (phase === "header" || phase === "part") {
      if (s === "\r\n") {
        const h = fields.replace(/\r\n[ \t]+/g, " ").split("\r\n");
        fields = "";
        if (phase === "header") {
          const ct = h.filter(x => /^content-type:/i.test(x));
          const m = ct.length === 1 && ct[0].match(
            /^content-type:\s*multipart\/mixed\s*;\s*boundary=(?:"([a-z0-9'()+_,.\/:=?-]{1,70})"|([a-z0-9_.-]{1,70}))\s*$/i);
          if (!m) return false;
          boundary = "--" + (m[1] || m[2]);
          phase = "body";
        } else {
          const d = h.filter(x => /^content-disposition:/i.test(x));
          const e = h.filter(x => /^content-transfer-encoding:/i.test(x));
          phase = d.length === 1 && /^content-disposition:\s*attachment\s*(;|$)/i.test(d[0]) &&
                  e.length === 1 && /^content-transfer-encoding:\s*base64\s*$/i.test(e[0]) ? "skip" : "body";
        }
      } else {
        fields += s;
        if (fields.length > 65536) return false;
      }
    } else if (s === boundary + "\r\n" && phase !== "end") phase = "part";
    else if (s === boundary + "--\r\n") phase = "end";
    else if (phase === "skip") return /^[a-zA-Z0-9+/]*={0,2}\r\n$/.test(s);
    text += s;
    return text.length <= A.limit;
  }
  function filter(chunk) {
    let i = 0;
    while (i < chunk.length) {
      const j = chunk.indexOf("\n", i);
      if (j < 0) { carry += chunk.slice(i); return carry.length <= 65536; }
      if (!line(carry + chunk.slice(i, j + 1))) return false;
      carry = ""; i = j + 1;
    }
    return true;
  }
  try {
    for (;;) {
      const {value, done} = await reader.read();
      if (done) break;
      for (let i = 0; i < value.length; i += 32768) {
        const chunk = String.fromCharCode.apply(null, value.subarray(i, i + 32768));
        if (!compact && text.length + chunk.length > A.limit) {
          if (!A.inbound) return {s: "too-large"};
          const first = text;
          text = ""; compact = true;
          if (!filter(first)) return {s: "too-large"};
        }
        if (!compact) text += chunk;
        else if (!filter(chunk)) return {s: "too-large"};
      }
    }
    if (compact && phase !== "end" && carry === boundary + "--") {
      if (!line(carry + "\r\n")) return {s: "too-large"};
      carry = "";
    }
    if (compact && (phase !== "end" || carry.length)) return {s: "too-large"};
  } catch (e) { return {s: "unavailable"}; }
  finally { try { await reader.cancel(); } catch (e) {} }
  if (!text.length) return {s: "not-found"};
  return {s: "ok", account: w.account, b64: btoa(text)};
}""",
    "thread": r"""async (A) => {
  const w = await who();
  if (w.s !== "ok") return {s: w.s};
  const h = "#all/" + A.id;
  if (A.nav) await leave(h);
  const old = A.nav ? main() : null;
  if (A.nav) location.hash = h;
  let m = null;
  for (let i = 0; i < 120; i++) {
    await wait(150);
    if (!onPage()) return {s: "page-unexpected"};
    m = main();
    // Gmail rewrites #all/ID to an opaque conversation key; the content is checked below instead.
    if (m && m !== old && location.hash.startsWith("#all/") && m.querySelector("[data-legacy-message-id]")) break;
    m = null;
  }
  if (!m) return {s: "timeout"};
  const more = m.querySelectorAll('[aria-label="Expand all"]');
  if (more.length > 1) return {s: "structure-changed"};
  if (more.length === 1) { press(more[0]); await wait(1200); }
  const items = m.querySelectorAll('[role="listitem"]').length;
  const ids = [...m.querySelectorAll("[data-legacy-message-id]")].map(e => e.getAttribute("data-legacy-message-id"));
  const threads = new Set([...m.querySelectorAll("[data-legacy-thread-id]")].map(e => e.getAttribute("data-legacy-thread-id")));
  if (threads.size !== 1 || ids.length !== items || new Set(ids).size !== ids.length) return {s: "structure-changed"};
  if (!ids.includes(A.id) && !threads.has(A.id)) return {s: "page-unexpected"};
  return {s: "ok", account: w.account, thread: [...threads][0], ids};
}""",
    "reply": r"""async (A) => {
  const w = await who();
  if (w.s !== "ok") return {s: w.s};
  const m = main();
  if (!m) return {s: "page-unexpected"};
  if (visible('div[aria-label="Message Body"][contenteditable="true"]').length) return {s: "editor-open"};
  const msg = m.querySelectorAll('[data-legacy-message-id="' + A.parent + '"]');
  if (msg.length !== 1) return {s: "not-found"};
  const item = msg[0].closest('[role="listitem"]') || msg[0];
  const buttons = item.querySelectorAll('[aria-label="Reply"]');
  if (buttons.length !== 1) return {s: "structure-changed"};
  press(buttons[0]);
  let ed = null;
  for (let i = 0; i < 60 && !ed; i++) {
    await wait(150);
    const found = visible('div[aria-label="Message Body"][contenteditable="true"]');
    if (found.length > 1) return {s: "structure-changed"};
    ed = found[0] || null;
  }
  const box = region(ed);
  if (!box) return {s: "timeout"};
  box.setAttribute("data-axis-editor", A.mark);  // Only an editor marked here may later be discarded.
  for (const t of box.querySelectorAll('[aria-label="Show trimmed content"]')) { press(t); await wait(300); }
  ed.focus();
  document.execCommand("selectAll", false, null);
  document.execCommand("insertText", false, A.body);
  for (const q of ed.querySelectorAll(".gmail_quote_container,.gmail_quote,blockquote")) q.remove();
  await wait(300);
  if (!(await setRecipient(box, A.to))) return {s: "editor-mismatch"};
  const to = people(box, "to"), cc = people(box, "cc"), bcc = people(box, "bcc");
  if (!to || !cc || !bcc) return {s: "structure-changed"};
  if (to.length !== 1 || to[0] !== A.to.toLowerCase() || cc.length || bcc.length || words(ed.innerText) !== words(A.body)
      || ed.querySelector(".gmail_quote_container,.gmail_quote,blockquote,img,a")
      || visible('[aria-label="Show trimmed content"]').some(e => box.contains(e))) return {s: "editor-mismatch"};
  ed.focus();
  return {s: "ok", account: w.account};
}""",
    "compose": r"""async (A) => {
  const w = await who();
  if (w.s !== "ok") return {s: w.s};
  let ed = null;
  for (let i = 0; i < 80 && !ed; i++) {
    await wait(150);
    const found = visible('div[aria-label="Message Body"][contenteditable="true"]');
    if (found.length > 1) return {s: "structure-changed"};
    ed = found[0] || null;
  }
  const box = region(ed) || (ed ? ed.closest("form") : null);
  if (!box) return {s: "timeout"};
  box.setAttribute("data-axis-editor", A.mark);
  const subject = box.querySelectorAll('input[name="subjectbox"]');
  if (subject.length !== 1) return {s: "structure-changed"};
  ed.focus();
  document.execCommand("selectAll", false, null);
  document.execCommand("insertText", false, A.body);
  await wait(300);
  const to = people(box, "to"), cc = people(box, "cc"), bcc = people(box, "bcc");
  if (!to || !cc || !bcc) return {s: "structure-changed"};
  if (to.length !== 1 || to[0] !== A.to.toLowerCase() || cc.length || bcc.length || subject[0].value !== A.subject
      || words(ed.innerText) !== words(A.body) || ed.querySelector("img,a,blockquote")) return {s: "editor-mismatch"};
  ed.focus();
  return {s: "ok", account: w.account};
}""",
    "discard": r"""async (A) => {
  const w = await who();
  if (w.s !== "ok") return {s: w.s};
  const mine = [...document.querySelectorAll("[data-axis-editor]")].filter(e => e.getAttribute("data-axis-editor") === A.mark);
  if (mine.length > 1) return {s: "discard-unconfirmed"};
  if (!mine.length) return {s: "ok", account: w.account, found: false};
  const bins = [...mine[0].querySelectorAll("[aria-label]")].filter(e => /^Discard draft/.test(e.getAttribute("aria-label")));
  if (bins.length !== 1) return {s: "discard-unconfirmed"};
  press(bins[0]);
  for (let i = 0; i < 60; i++) {
    await wait(150);
    if (!document.contains(mine[0]) || mine[0].offsetParent === null) return {s: "ok", account: w.account, found: true};
  }
  return {s: "discard-unconfirmed"};
}""",
    "sent": r"""async (A) => {
  // A pop-in editor closes once sent; the full-page form instead leaves view=cm and stays on screen.
  for (let i = 0; i < 120; i++) {
    await wait(150);
    if (!onPage()) return {s: "page-unexpected"};
    const done = A.compose ? !new URLSearchParams(location.search).has("view")
                           : !visible('div[aria-label="Message Body"][contenteditable="true"]').length;
    if (done) {
      const w = await who();
      return w.s === "ok" ? {s: "ok", account: w.account} : {s: w.s};
    }
  }
  return {s: "timeout"};
}""",
}
RESULT_KEYS = {"profile": {"s", "account", "unread", "entries"}, "search": {"s", "account", "rows"},
               "raw": {"s", "account", "b64"}, "thread": {"s", "account", "thread", "ids"},
               "reply": {"s", "account"}, "compose": {"s", "account"}, "sent": {"s", "account"},
               "discard": {"s", "account", "found"}}


def on_mail_path(url):
    """Exactly the signed-in mailbox page: https, mail.google.com, path /mail/u/0/ (any query or fragment)."""
    if not isinstance(url, str):
        return False
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return parts.scheme == "https" and parts.netloc == "mail.google.com" and parts.path == "/mail/u/0/"


def script(name, args):
    """One fixed page script applied to JSON-encoded arguments. Nothing else reaches the page."""
    require(name in SCRIPTS and type(args) is dict, "gmail-request-scope")
    encoded = json.dumps(args, ensure_ascii=True, separators=(",", ":"), sort_keys=True, allow_nan=False)
    return "async () => { " + LIB + "\nreturn await (" + SCRIPTS[name] + ")(" + encoded + "); }"


def private_file(path, limit):
    try:
        return io.private_bytes(path, limit)
    except OSError:
        raise ProviderError("private-session-unavailable") from None


def describe(value, account):
    """Validate a session description: fixed CLI, isolated OpenClaw paths and one browser profile."""
    require(type(value) is dict and set(value) == FIELDS and value.get("schema") == SCHEMA, "invalid-private-session")
    for key in ("cli", "home", "state", "config"):
        item = value[key]
        require(isinstance(item, str) and len(item) <= 1024 and Path(item).is_absolute()
                and ".." not in Path(item).parts and item.isprintable(), "invalid-private-session")
    require(isinstance(value["browser_profile"], str) and PROFILE_NAME.fullmatch(value["browser_profile"])
            and isinstance(value["account"], str) and value["account"].casefold() == account.casefold(),
            "invalid-private-session")
    return dict(value)


def session(settings):
    """The pinned session description named by Gmail route settings."""
    data = private_file(settings["session_ref"], 16384)
    require(hmac.compare_digest(hashlib.sha256(data).hexdigest(), settings["session_sha256"]), "session-review-changed")
    try:
        value = json.loads(data, object_pairs_hook=io.unique_object)
    except (UnicodeError, json.JSONDecodeError):
        raise ProviderError("invalid-private-session") from None
    return describe(value, settings["account"])


def run_cli(argv, env, timeout):
    """The production runner: the fixed CLI, no shell, a clean environment and a time limit."""
    try:
        done = subprocess.run(argv, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        raise ProviderError("gmail-web-unavailable") from None
    return done.returncode, done.stdout


class Browser:
    """The isolated browser profile, reached through `openclaw browser` subcommands only."""

    def __init__(self, description, runner=None, system=None):
        self.d = description
        self.runner = runner or run_cli
        self.system = system or platform.system()
        self.tab = None

    def environment(self):
        cli = Path(self.d["cli"])
        return {"PATH": str(cli.parent) + ":/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "en_US.UTF-8",
                "TMPDIR": os.environ.get("TMPDIR", "/tmp"), "USER": os.environ.get("USER", ""),
                "LOGNAME": os.environ.get("LOGNAME", os.environ.get("USER", "")),
                "OPENCLAW_HOME": self.d["home"], "OPENCLAW_STATE_DIR": self.d["state"],
                "OPENCLAW_CONFIG_PATH": self.d["config"], "OPENCLAW_BROWSER_HEADLESS": "0",
                "OPENCLAW_DISABLE_BONJOUR": "1", "OPENCLAW_SKIP_CHANNELS": "1", "OPENCLAW_SKIP_CRON": "1"}

    def run(self, *command, limit=65536, timeout=90):
        argv = [self.d["cli"], "browser", "--browser-profile", self.d["browser_profile"], "--json",
                "--timeout", str(timeout * 1000 - 5000), *command]
        code, out = self.runner(argv, self.environment(), timeout)
        require(type(code) is int and code == 0 and isinstance(out, bytes), "gmail-web-unavailable")
        require(0 < len(out) <= limit, "gmail-web-structure-changed")
        try:
            value = json.loads(out, object_pairs_hook=io.unique_object)
        except (UnicodeError, json.JSONDecodeError):
            raise ProviderError("gmail-web-structure-changed") from None
        require(type(value) is dict, "gmail-web-structure-changed")
        return value

    def target(self):
        if self.tab is None:
            tabs = self.run("tabs").get("tabs")
            require(isinstance(tabs, list) and len(tabs) <= 64, "gmail-web-structure-changed")
            pages = [t for t in tabs if type(t) is dict and t.get("type", "page") == "page"
                     and isinstance(t.get("url"), str) and isinstance(t.get("targetId"), str)
                     and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", t["targetId"])]
            mail = [t for t in pages if on_mail_path(t["url"])]
            if not mail:
                require(not any(t["url"].startswith(SIGN_IN_HOST) for t in pages), "gmail-web-signed-out")
                raise ProviderError("gmail-web-tab-unavailable")
            self.tab = mail[0]["targetId"]
            # A form left on screen by a person or an interrupted run is never sent or cleared here.
            require(not re.search(r"[?&](?:view|tf)=cm\b", mail[0]["url"].split("#")[0]), "gmail-web-editor-open")
        return self.tab

    def evaluate(self, name, args, *, limit=65536):
        reply = self.run("evaluate", "--fn", script(name, args), "--target-id", self.target(),
                         "--timeout-ms", "60000", limit=limit)
        url = reply.get("url")
        if isinstance(url, str) and url.startswith(SIGN_IN_HOST):
            raise ProviderError("gmail-web-signed-out")
        require(reply.get("ok") is True and on_mail_path(url), "gmail-web-page-unexpected")
        result = reply.get("result")
        require(type(result) is dict and result.get("s") in STATES, "gmail-web-structure-changed")
        if result["s"] != "ok":
            raise ProviderError({"not-found": "gmail-message-unavailable", "too-large": "gmail-message-too-large"}
                                .get(result["s"], "gmail-web-" + result["s"]))
        keys = RESULT_KEYS[name]
        if name == "search" and args.get("inbox"):
            keys = keys | {"older"}
        require(set(result) == keys and isinstance(result["account"], str)
                and result["account"].casefold() == self.d["account"].casefold(), "gmail-primary-mailbox-mismatch")
        return result

    def navigate(self, url):
        require(on_mail_path(url), "gmail-request-scope")
        reply = self.run("navigate", url, "--target-id", self.target())
        require(reply.get("ok", True) is True, "gmail-web-unavailable")

    def press_send(self):
        self.run("press", "Meta+Enter" if self.system == "Darwin" else "Control+Enter", "--target-id", self.target())

    def open_sign_in(self):
        """Open Gmail in the isolated profile. Signed out, Google shows its ordinary sign-in page."""
        self.run("open", PREFIX)


def ids(value, limit):
    require(isinstance(value, list) and len(value) <= limit and all(isinstance(x, str) and GID.fullmatch(x) for x in value)
            and len(set(value)) == len(value), "gmail-web-structure-changed")
    return value


def rows_of(rows):
    require(isinstance(rows, list) and len(rows) <= 100 and all(
        isinstance(r, list) and len(r) == 2 and all(isinstance(x, str) and GID.fullmatch(x) for x in r) for r in rows),
            "gmail-web-structure-changed")
    return rows


def query_terms(q):
    require(isinstance(q, str) and 0 < len(q) <= 600, "gmail-request-scope")
    terms = q.split()
    require(0 < len(terms) <= 6 and all(TERM.fullmatch(t) for t in terms), "gmail-request-scope")
    return " ".join(terms)


def header_ids(raw):
    msg = BytesHeaderParser(policy=policy.default).parsebytes(raw)
    values = msg.get_all("Message-ID", [])
    require(len(values) == 1, "gmail-message-format")
    mid = str(values[0]).strip()
    require(mid.startswith("<") and mid.endswith(">") and SEARCH_ID.fullmatch(mid[1:-1]), "gmail-message-format")
    return msg, mid[1:-1]


class Services(io.Services):
    """Provider operations with the response shapes the Gmail driver and monitor use.

    Paths: GET `profile`, `messages` (search listing), `messages/ID` (raw or metadata),
    `threads/ID` (all message IDs of a conversation) and `history` (emulated); POST `messages/send`
    with a reply on an exact parent or a new message. One lock serializes every page operation.
    """

    transport_io = "provider"

    # Unlike an ordered history API, Gmail Web exposes a moving list of conversations.
    inbox_pages = True

    def __init__(self, runner=None, system=None):
        self.runner = runner
        self.system = system

    def browser(self, settings):
        return Browser(session(settings), self.runner, self.system)

    @contextmanager
    def lock(self, settings):
        import fcntl
        path = Path(settings["session_ref"]).with_name("gmail-web.lock")
        try:
            fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        except OSError:
            raise ProviderError("private-session-unavailable") from None
        try:
            info = os.fstat(fd)
            require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1,
                    "private-session-unavailable")
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def gmail(self, settings, method, path, query=None, payload=None, before_effect=None):
        require(isinstance(path, str) and ".." not in path and "?" not in path and "#" not in path
                and (method == "POST") == (payload is not None), "gmail-request-scope")
        require(method == "GET" and (path in ("profile", "messages", "history", "inbox", "unread")
                                     or re.fullmatch(r"(?:messages|threads)/[0-9a-f]{10,32}", path))
                or method == "POST" and path == "messages/send" and callable(before_effect), "gmail-request-scope")
        query = dict(query or {})
        with self.lock(settings):
            browser = self.browser(settings)
            if method == "POST":
                return self.send(browser, settings, payload, before_effect)
            if before_effect is not None:
                before_effect()  # The caller's last check before the page is touched.
            if path == "profile":
                return self.profile(browser)
            if path == "unread":
                _, count, entries = self.feed(browser, locators=True)
                return {"unread": count, "ids": entries}
            if path == "inbox":
                page = query.get("page")
                require(type(page) is int and 1 <= page <= 2**53 - 1, "gmail-search-format")
                result = browser.evaluate("search", {"qs": ["in:inbox"], "page": page, "inbox": True})
                rows, older = result["rows"], result["older"]
                require(isinstance(rows, list) and len(rows) == 1 and
                        (type(older) is bool or older is None), "gmail-search-format")
                return {"rows": rows_of(rows[0]), "older": older}
            if path == "messages":
                return self.listing(browser, query)
            if path == "history":
                return self.history(browser, query)
            kind, gid = path.split("/")
            if kind == "threads":
                return self.thread(browser, gid, reload=query.get("reload") == "1")
            return self.message(browser, gid, query.get("format", "raw"), query.get("metadataHeaders", []),
                                inbound=query.get("inbound") is True)

    # Reading -----------------------------------------------------------------------------------

    def feed(self, browser, *, locators=False):
        r = browser.evaluate("profile", {})
        entries = r["entries"]
        require(isinstance(entries, list) and len(entries) <= 100 and isinstance(r["unread"], str)
                and r["unread"].isdigit() and all(
                    isinstance(e, list) and len(e) == 2 and isinstance(e[0], str) and re.fullmatch(r"[0-9]{1,20}", e[0])
                    and isinstance(e[1], str) and GID.fullmatch(e[1]) and int(e[0]) == int(e[1], 16) for e in entries),
                "gmail-web-structure-changed")
        return r["account"], int(r["unread"]), [e[1] if locators else int(e[1], 16) for e in entries]

    def search(self, browser, q, page=1):
        return self.searches(browser, [q], page)[0]

    def searches(self, browser, queries, page=1):
        """Conversation rows for each query, in one page visit per query."""
        lists = browser.evaluate("search", {"qs": [query_terms(q) for q in queries], "page": page})["rows"]
        require(isinstance(lists, list) and len(lists) == len(queries), "gmail-web-structure-changed")
        return [rows_of(rows) for rows in lists]

    def profile(self, browser):
        """Mailbox identity and a position: the newest message ID now visible in the mailbox."""
        account, _, unread = self.feed(browser)
        newest = [int(last, 16) for _, last in self.search(browser, "in:anywhere")]
        return {"emailAddress": account, "historyId": str(max(unread + newest + [1]))}

    def listing(self, browser, query):
        """One page of a search. Gmail lists conversations: each row is a thread and its latest message."""
        size = query.get("maxResults", PAGE_SIZE)
        size = int(size) if isinstance(size, (int, str)) and str(size).isdigit() else 0
        require(1 <= size <= PAGE_SIZE, "gmail-request-scope")
        token = query.get("pageToken")
        require(token is None or isinstance(token, str) and re.fullmatch(r"p(?:[2-9]|1[0-9]|20)", token),
                "gmail-search-format")
        page = int(token[1:]) if token else 1
        rows = self.search(browser, query.get("q", "in:inbox"), page)
        found = [{"id": last, "threadId": thread} for thread, last in rows[:size]]
        result = {"messages": found, "resultSizeEstimate": len(rows)} if found else {"resultSizeEstimate": 0}
        if len(rows) >= PAGE_SIZE and page < 20:
            result["nextPageToken"] = "p" + str(page + 1)
        return result

    def raw(self, browser, gid, *, inbound=False):
        r = browser.evaluate("raw", {"id": gid, "limit": RAW_LIMIT, "inbound": inbound}, limit=2_600_000)
        b64 = r["b64"]
        require(isinstance(b64, str) and len(b64) <= 2_400_000, "gmail-message-too-large")
        try:
            data = base64.b64decode(b64, validate=True)
        except (binascii.Error, ValueError):
            raise ProviderError("gmail-web-structure-changed") from None
        require(0 < len(data) <= RAW_LIMIT, "gmail-message-too-large")
        return data

    def message(self, browser, gid, form, names, *, inbound=False):
        """Original headers, text and attachment facts, plus conversation and per-label searches."""
        require(form in ("raw", "metadata") and isinstance(names, list), "gmail-request-scope")
        data = self.raw(browser, gid, inbound=inbound and form == "raw")
        msg, mid = header_ids(data)
        terms = [] if form == "metadata" else [term for _, term in LABELS]
        found = self.searches(browser, ["rfc822msgid:" + mid + " " + term for term in ["in:anywhere"] + terms])
        require(len(found[0]) == 1, "gmail-message-scope")
        thread = found[0][0][0]
        result = {"id": gid, "threadId": thread}
        if form == "metadata":
            wanted = {n.lower() for n in names}
            result["payload"] = {"headers": [{"name": k, "value": str(v)} for k, v in msg.items() if k.lower() in wanted]}
            return result
        labels = []
        for (label, _), rows in zip(LABELS, found[1:]):
            require(all(row[0] == thread for row in rows) and len(rows) <= 1, "gmail-message-scope")
            if rows:
                labels.append(label)
        # Gmail message IDs carry the arrival time in milliseconds above their low 20 bits.
        return dict(result, labelIds=labels, internalDate=str(int(gid, 16) >> 20),
                    raw=base64.urlsafe_b64encode(data).decode("ascii"))

    def thread(self, browser, gid, *, reload=False):
        """Every message ID of the conversation holding `gid`, oldest first. Opening it marks it read."""
        if reload:
            browser.navigate(PREFIX + "?zx=" + secrets.token_hex(6) + "#all/" + gid)
        r = browser.evaluate("thread", {"id": gid, "nav": not reload})
        require(isinstance(r["thread"], str) and GID.fullmatch(r["thread"]), "gmail-web-structure-changed")
        return {"id": r["thread"], "messages": [{"id": x} for x in ids(r["ids"], 200)]}

    def history(self, browser, query):
        """Message additions since a position. Gmail message IDs grow with time, so a position is an ID.

        Seen: unread inbox messages (the feed) and every message newer than the position in each inbox
        conversation whose latest message is newer than the position (listed by opening it, which marks
        it read). A conversation that cannot be listed stops the poll; a full page whose oldest entry is
        still newer than the position reports a gap rather than guessing.
        """
        start = query.get("startHistoryId")
        require(isinstance(start, str) and re.fullmatch(r"[1-9][0-9]{0,19}", start), "gmail-history-format")
        size = query.get("maxResults", 25)
        require(type(size) is int and 1 <= size <= 25, "gmail-request-scope")
        position = int(start)
        _, unread, feed = self.feed(browser)
        rows = self.search(browser, "in:inbox")
        latest = [int(last, 16) for _, last in rows]
        if (len(rows) >= PAGE_SIZE and min(latest) > position) or (unread > len(feed) and feed and min(feed) > position):
            raise ProviderError("gmail-history-gap-reconcile-required")
        listed = []
        for _, last in rows:
            if int(last, 16) > position:
                listed += [int(item["id"], 16) for item in self.listed(browser, last)["messages"]]
        added = sorted({x for x in feed + listed if x > position})
        page, rest = added[:size], added[size:]
        result = {"historyId": str(max([position] + added)),
                  "history": [{"id": str(x), "messagesAdded": [{"message": {"id": format(x, "016x")}}]} for x in page]}
        if rest:
            result["nextPageToken"] = "more"
        return result

    def listed(self, browser, gid):
        """A conversation's messages for discovery; any failure holds the poll before the position moves."""
        try:
            return self.thread(browser, gid)
        except ProviderError as exc:
            if str(exc) in ("gmail-web-signed-out", "gmail-web-second-account", "gmail-primary-mailbox-mismatch"):
                raise
            raise ProviderError("gmail-history-conversation-unavailable") from None

    # Sending -----------------------------------------------------------------------------------

    def send(self, browser, settings, payload, before_effect):
        """Write one message in the page and send it. Google assigns its Message-ID."""
        # The Project Owner, or one outside sender whose reply the host's Setting check has allowed.
        outside = payload.get("outside") is True if type(payload) is dict else False
        require(type(payload) is dict and isinstance(payload.get("to"), str) and isinstance(payload.get("body"), str)
                and (payload["to"] == settings["peer"] if not outside else
                     ADDRESS.fullmatch(payload["to"]) and payload["to"].casefold() != settings["account"].casefold())
                and payload["body"].strip() and len(payload["body"].encode()) <= 131072, "gmail-request-scope")
        extra = {"outside"} if outside else set()
        if payload.get("mode") == "reply":
            require(set(payload) == {"mode", "parent", "to", "body"} | extra and isinstance(payload["parent"], str)
                    and GID.fullmatch(payload["parent"]), "gmail-request-scope")
        else:
            require(not outside and payload.get("mode") == "compose" and set(payload) == {"mode", "to", "subject", "body"}
                    and isinstance(payload["subject"], str) and 0 < len(payload["subject"]) <= 200
                    and payload["subject"].isprintable() and ADDRESS.fullmatch(payload["to"]), "gmail-request-scope")
        mark = secrets.token_hex(8)
        drafts = set(map(tuple, self.search(browser, "in:drafts")))
        try:
            if payload["mode"] == "reply":
                self.thread(browser, payload["parent"], reload=True)
                browser.evaluate("reply", {"parent": payload["parent"], "to": payload["to"], "body": payload["body"],
                                           "mark": mark})
            else:
                browser.navigate(PREFIX + "?view=cm&fs=1&tf=1&to=" + quote(payload["to"], safe="@")
                                 + "&su=" + quote(payload["subject"], safe=""))
                browser.evaluate("compose", {"to": payload["to"], "subject": payload["subject"], "body": payload["body"],
                                             "mark": mark})
            before_effect()
        except Exception as exc:
            if not (isinstance(exc, ProviderError) and str(exc) == "gmail-web-editor-open"):
                self.discard(browser, mark, drafts, payload["mode"] == "compose")
            raise
        compose = payload["mode"] == "compose"
        try:
            browser.press_send()
            browser.evaluate("sent", {"compose": compose})
        except ProviderError:
            raise ProviderError("gmail-effect-unconfirmed") from None
        finally:
            if compose:
                self.leave_form(browser)
        return {"submitted": True}

    def discard(self, browser, mark, drafts, compose):
        """Remove the unsent editor this call opened, then confirm no draft was left; otherwise fail closed."""
        try:
            browser.evaluate("discard", {"mark": mark})
            if compose:
                self.leave_form(browser)
            for delay in (0, 2):
                time.sleep(delay)
                if set(map(tuple, self.search(browser, "in:drafts"))) <= drafts:
                    return
        except ProviderError:
            pass
        raise ProviderError("gmail-web-discard-unconfirmed")

    @staticmethod
    def leave_form(browser):
        """Never leave a filled full-page form on screen, where a later key press could send it again."""
        try:
            browser.navigate(PREFIX + "#inbox")
        except ProviderError:
            pass


def signed_in(description):
    """Read the signed-in mailbox of a session description before its file exists."""
    browser = Browser(description)
    account, _, _ = Services().feed(browser)
    return account
