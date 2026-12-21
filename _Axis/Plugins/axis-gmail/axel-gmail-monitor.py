#!/usr/bin/env python3
"""Scan one part of the dedicated inbox, inspect coverage or repair a history gap."""
import argparse
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint
import importlib.util
import json
from pathlib import Path
import re
import sys
import time

spec = importlib.util.spec_from_file_location("axel_ingress", Path(__file__).with_name("axel-gmail-ingress.py"))
ingress = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ingress)
require = ingress.need
CAPTURE_CHUNK = 250
DELIVERY_CHUNK = 25
SEARCH_SIZE = 50
SEARCH_PAGES = 20
GAP = "gmail-history-gap-reconcile-required"


def history_id(value):
    require(isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,19}", value), "gmail-history-format")
    return int(value)


def page(connector, previous):
    batch = connector.api("GET", "history", {
        "startHistoryId": str(previous), "historyTypes": "messageAdded", "maxResults": 25,
        "fields": "history(id,messagesAdded/message/id),historyId,nextPageToken",
    })
    require(isinstance(batch, dict), "gmail-history-format")
    ceiling = history_id(batch.get("historyId"))
    rows = batch.get("history", [])
    require(isinstance(rows, list) and len(rows) <= 25 and ceiling >= previous, "gmail-history-format")
    messages = []
    latest = previous
    for row in rows:
        require(isinstance(row, dict), "gmail-history-format")
        record = history_id(row.get("id"))
        require(latest < record <= ceiling, "gmail-history-order")
        latest = record
        added = row.get("messagesAdded", [])
        require(isinstance(added, list), "gmail-history-format")
        for item in added:
            message = item.get("message") if isinstance(item, dict) else None
            require(isinstance(message, dict) and ingress.connectors.matches(ingress.GMAIL_ID,
                                                                             message.get("id")), "gmail-history-format")
            messages.append(message["id"])
    more = "nextPageToken" in batch
    require(not more or latest > previous, "gmail-history-no-progress")
    return list(dict.fromkeys(messages)), latest if more else ceiling, more


def baseline(connector):
    profile = connector.api("GET", "profile")
    require(isinstance(profile, dict) and isinstance(profile.get("emailAddress"), str)
            and profile["emailAddress"].casefold() == connector.account.casefold(), "gmail-primary-mailbox-mismatch")
    return history_id(profile.get("historyId"))


def schema(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS gmail_scans (
            route TEXT NOT NULL, pin TEXT NOT NULL, cycle INTEGER NOT NULL DEFAULT 1,
            page INTEGER NOT NULL DEFAULT 1, pages INTEGER NOT NULL DEFAULT 0, reason TEXT, unread INTEGER,
            peak INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(route,pin));
        CREATE TABLE IF NOT EXISTS gmail_scan_tail (
            route TEXT PRIMARY KEY, pin TEXT NOT NULL, cycle INTEGER NOT NULL, last_item INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS gmail_seen (
            route TEXT NOT NULL, pin TEXT NOT NULL, message TEXT NOT NULL, cycle INTEGER NOT NULL,
            eligible INTEGER NOT NULL, PRIMARY KEY(route,pin,message));
        CREATE TABLE IF NOT EXISTS gmail_threads (
            route TEXT NOT NULL, pin TEXT NOT NULL, thread TEXT NOT NULL, anchor TEXT NOT NULL,
            cycle INTEGER NOT NULL, state TEXT NOT NULL, PRIMARY KEY(route,pin,thread));
        CREATE INDEX IF NOT EXISTS gmail_thread_work ON gmail_threads(route,pin,state);
        CREATE TABLE IF NOT EXISTS gmail_pages (
            route TEXT PRIMARY KEY, ids TEXT NOT NULL, offset INTEGER NOT NULL,
            next_cursor TEXT NOT NULL, more INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS gmail_gaps (
            number INTEGER PRIMARY KEY, route TEXT NOT NULL, pin TEXT NOT NULL, expired TEXT NOT NULL,
            phase TEXT NOT NULL, baseline TEXT, days INTEGER, since INTEGER, until INTEGER, token TEXT,
            pages INTEGER NOT NULL DEFAULT 0, search_end TEXT, coverage TEXT NOT NULL DEFAULT 'incomplete');
        CREATE UNIQUE INDEX IF NOT EXISTS gmail_open_gap_per_pin ON gmail_gaps(route,pin) WHERE phase != 'finished';
        CREATE TABLE IF NOT EXISTS gmail_retired_items (
            route TEXT NOT NULL, pin TEXT NOT NULL, sequence INTEGER NOT NULL, message TEXT NOT NULL,
            disposition TEXT NOT NULL, reason TEXT, attempts INTEGER, due INTEGER, last_hold INTEGER,
            PRIMARY KEY(route,pin,message));
        CREATE TABLE IF NOT EXISTS gmail_retired_pages (
            route TEXT NOT NULL, pin TEXT NOT NULL, ids TEXT NOT NULL, offset INTEGER NOT NULL,
            next_cursor TEXT NOT NULL, more INTEGER NOT NULL, PRIMARY KEY(route,pin));
    """)


def pending(db, route):
    return [row[0] for row in db.execute(
        """SELECT i.message FROM gmail_items i LEFT JOIN gmail_item_retries r USING(route,message)
           WHERE i.route=? AND i.disposition IN ('pending','awaiting-origin')
           ORDER BY CASE WHEN i.reason='gmail-label-recheck' THEN 1 ELSE 0 END,
                    CASE WHEN i.reason='ingress-or-project-unavailable' THEN COALESCE(r.last_hold,1) ELSE 0 END,
                    i.rowid LIMIT ?""",
        (route, DELIVERY_CHUNK))]


def capture(db, host, route, pin, cursor, connector):
    saved = db.execute("SELECT ids,offset,next_cursor,more FROM gmail_pages WHERE route=?", (route,)).fetchone()
    if saved:
        raw, offset, next_cursor, more = saved
        ids = json.loads(raw)
    else:
        connector.primary()
        connector = ingress.gmail_scope(host, route, pin)
        try:
            ids, next_cursor, more = page(connector, history_id(cursor))
        except ValueError as exc:
            if str(exc) != GAP or not ingress.gmail_provider_error(exc):
                raise
            db.execute("INSERT INTO gmail_gaps(route,pin,expired,phase) VALUES(?,?,?,'required')",
                       (route, pin, cursor))
            return {"status": "gap", "reason": GAP, "coverage": "incomplete"}
        offset = 0
        if len(ids) > CAPTURE_CHUNK:
            # Snapshot one validated, provider-size-bounded page. Never re-fetch a moving page by offset.
            db.execute("INSERT INTO gmail_pages VALUES(?,?,?,?,?)",
                       (route, json.dumps(ids, separators=(",", ":")), offset, str(next_cursor), int(more)))
    end = offset + CAPTURE_CHUNK
    chunk = ids[offset:end]
    ingress.gmail_enqueue(db, route, chunk)
    if end < len(ids):
        db.execute("UPDATE gmail_pages SET offset=? WHERE route=?", (end, route))
        more = True
    else:
        if saved:
            db.execute("DELETE FROM gmail_pages WHERE route=?", (route,))
        # This is a discovery checkpoint. Every ID it covers is now in the durable queue.
        db.execute("UPDATE cursors SET cursor=? WHERE route=? AND pin=?", (str(next_cursor), route, pin))
    return {"status": "more-pending" if more else "current", "observed": len(chunk)}


def gap_report(db, number):
    phase, days, since, until, pages, ending, coverage = db.execute(
        "SELECT phase,days,since,until,pages,search_end,coverage FROM gmail_gaps WHERE number=?", (number,)).fetchone()
    return {"status": "repaired" if phase == "finished" else "repair-pending",
            "coverage": coverage, "scope": "searchable-inbox", "days": days,
            "after": since, "before": until, "pages": pages, "search_end": ending,
            "missing": "expired-history-including-mail-outside-search-or-no-longer-visible"}


def search_page(db, host, route, pin, connector, gap, days):
    number, phase, reviewed_days, since, until, token, pages = gap
    if phase == "required":
        reviewed_days = days if days is not None else 2
        require(type(reviewed_days) is int and 1 <= reviewed_days <= 7, "gmail-reconcile-window")
        since = int(time.time()) - reviewed_days * 86400
        cutover = db.execute("SELECT retired_at FROM gmail_retired WHERE route=? AND new_pin=?",
                             (route, pin)).fetchone()
        if cutover:
            since = max(since, cutover[0])
        fresh = baseline(connector)
        expired = db.execute("SELECT expired FROM gmail_gaps WHERE number=?", (number,)).fetchone()[0]
        require(fresh >= history_id(expired), "gmail-history-order")
        until = int(time.time()) + 1
        db.execute("""UPDATE gmail_gaps SET phase='searching',baseline=?,days=?,since=?,until=?
                      WHERE number=?""", (str(fresh), reviewed_days, since, until, number))
        # Commit the chosen baseline and fixed window before the first page request.
        return
    require(days is None or days == reviewed_days, "gmail-repair-window-changed")
    connector.primary()
    connector = ingress.gmail_scope(host, route, pin)
    query = {"q": f"in:inbox after:{since} before:{until}",  # the whole inbox: mail from anyone is read
             "includeSpamTrash": "false", "maxResults": SEARCH_SIZE,
             "fields": "messages(id,threadId),nextPageToken"}
    if token is not None:
        query["pageToken"] = token
    batch = connector.api("GET", "messages", query)
    rows = connector.listing(batch, SEARCH_SIZE)
    next_token = batch.get("nextPageToken")
    require("nextPageToken" not in batch or (isinstance(next_token, str) and 0 < len(next_token) <= 4096
                                             and next_token.isascii() and next_token.isprintable()), "gmail-search-format")
    ingress.gmail_enqueue(db, route, connector.expand(rows, since, until))
    ending = None
    if next_token is None:
        ending = "listing-exhausted"
    elif next_token == token:
        ending = "repeated-page-token"
    elif pages + 1 >= SEARCH_PAGES:
        ending = "page-limit"
    db.execute("UPDATE gmail_gaps SET phase=?,pages=pages+1,token=?,search_end=? WHERE number=?",
               ("draining" if ending else "searching", None if ending else next_token, ending, number))


def renew(host, route, old_pin, new_pin):
    """Archive the previous intake and start the qualified replacement at its own baseline."""
    require(isinstance(old_pin, str) and old_pin and isinstance(new_pin, str) and new_pin
            and new_pin != old_pin, "gmail-renew-pin-mismatch")
    with ingress.gmail_db(host) as db:
        schema(db)
        with db:
            db.execute("BEGIN IMMEDIATE")
            pins = db.execute("SELECT pin FROM gmail_routes WHERE route=? UNION SELECT pin FROM cursors WHERE route=?",
                              (route, route)).fetchall()
            require(pins == [(old_pin,)] and not db.execute(
                "SELECT 1 FROM gmail_retired WHERE route=? AND pin IN (?,?)", (route, old_pin, new_pin)).fetchone(),
                "gmail-renew-pin-mismatch")
            connector = ingress.gmail_scope(host, route, new_pin)
            fresh = str(baseline(connector))
            # The replacement index scopes open gaps to their pin. Retire the legacy
            # route-only index in the same transaction as the first successful renewal.
            db.execute("DROP INDEX IF EXISTS gmail_open_gap")
            old = db.execute("SELECT cursor FROM cursors WHERE route=?", (route,)).fetchone()
            db.execute("INSERT INTO gmail_retired VALUES(?,?,?,?,?,?,'incomplete')",
                       (route, old_pin, new_pin, old[0] if old else None, fresh, int(time.time())))
            db.execute("""INSERT INTO gmail_retired_items(route,pin,sequence,message,disposition,reason,attempts,due,last_hold)
                          SELECT i.route,?,i.rowid,i.message,i.disposition,i.reason,r.attempts,r.due,r.last_hold
                          FROM gmail_items i LEFT JOIN gmail_item_retries r USING(route,message) WHERE i.route=?""",
                       (old_pin, route))
            db.execute("""INSERT INTO gmail_retired_pages(route,pin,ids,offset,next_cursor,more)
                          SELECT route,?,ids,offset,next_cursor,more FROM gmail_pages WHERE route=?""", (old_pin, route))
            retained = dict(db.execute("SELECT disposition,COUNT(*) FROM gmail_items WHERE route=? GROUP BY disposition",
                                       (route,)))
            saved = db.execute("SELECT ids,offset FROM gmail_pages WHERE route=?", (route,)).fetchone()
            remaining = len(json.loads(saved[0])) - saved[1] if saved else 0
            gaps, unresolved = db.execute("""SELECT COUNT(*),COUNT(CASE WHEN phase!='finished' THEN 1 END)
                                             FROM gmail_gaps WHERE route=? AND pin=?""", (route, old_pin)).fetchone()
            db.execute("DELETE FROM gmail_pages WHERE route=?", (route,))
            db.execute("DELETE FROM gmail_item_retries WHERE route=?", (route,))
            db.execute("DELETE FROM gmail_items WHERE route=?", (route,))
            db.execute("""INSERT INTO gmail_routes VALUES(?,?) ON CONFLICT(route)
                          DO UPDATE SET pin=excluded.pin""", (route, new_pin))
            db.execute("""INSERT INTO cursors VALUES(?,?,?) ON CONFLICT(route)
                          DO UPDATE SET pin=excluded.pin,cursor=excluded.cursor""", (route, new_pin, fresh))
            # Recheck the runtime receive grant as well as qualification after the provider read.
            ingress.gmail_scope(host, route, new_pin)
    return {"status": "renewed", "scope": "new-mail-from-now", "coverage": "incomplete",
            "missing": "history-between-generations", "retained_items": retained,
            "retained_total": sum(retained.values()), "unqueued_page_ids": remaining,
            "prior_gaps": gaps, "prior_open_gaps": unresolved}


# Gmail Web has no stable history API. A cursor alone misses old unread mail and
# messages a person or a reply already marked read. Walk the entire visible list
# in bounded steps. New feed entries get a chance even during a long walk.
WEB_THREADS = 2
WEB_DELIVERIES = 3
SKIPPED = ("gmail-echo-ignored", "gmail-message-quarantined", "gmail-outside-inbox")


def has_inbox_pages(connector):
    return getattr(getattr(connector, "services", None), "inbox_pages", False) is True


def cutover(db, route, pin):
    renewed = db.execute("SELECT new_baseline FROM gmail_retired WHERE route=? AND new_pin=?",
                         (route, pin)).fetchone()
    return history_id(renewed[0]) if renewed else 0


def observe(db, route, pin, cycle, ids):
    """Keep a distinct record even of IDs the current binding cannot ingest."""
    floor = cutover(db, route, pin)
    admitted = []
    for message in ids:
        require(ingress.connectors.matches(ingress.GMAIL_ID, message), "gmail-search-format")
        eligible = int(message, 16) > floor
        if eligible:
            # A message restored as read never appears in the unread feed. A thread
            # alone cannot prove its labels. Recheck once per scan under this pin.
            db.execute("""UPDATE gmail_items SET disposition='pending',reason='gmail-label-recheck'
                          WHERE route=? AND message=? AND (disposition='omitted' OR
                            (disposition='refused' AND reason IN ('gmail-outside-inbox','gmail-message-quarantined')))
                          AND NOT EXISTS (SELECT 1 FROM gmail_seen WHERE route=? AND pin=? AND message=? AND cycle=?)""",
                       (route, message, route, pin, message, cycle))
        db.execute("""INSERT INTO gmail_seen VALUES(?,?,?,?,?)
                      ON CONFLICT(route,pin,message) DO UPDATE SET cycle=excluded.cycle""",
                   (route, pin, message, cycle, eligible))
        if eligible:
            admitted.append(message)
    ingress.gmail_enqueue(db, route, sorted(set(admitted), key=lambda x: int(x, 16)))


def list_inbox(db, host, route, pin):
    """Save the page before opening any thread. An open changes Gmail's unread flags."""
    key = (route, pin)
    with ingress.gmail_transaction(db, host, route, pin) as connector:
        db.execute("INSERT OR IGNORE INTO gmail_scans(route,pin) VALUES(?,?)", key)
        cycle, page = db.execute("SELECT cycle,page FROM gmail_scans WHERE route=? AND pin=?", key).fetchone()
        threads = db.execute("""SELECT 1 FROM gmail_threads WHERE route=? AND pin=? AND state='pending'
                                LIMIT 1""", key).fetchone()
        # Drain this finite set before a new scan could refill it with the
        # same excluded IDs. New unread mail can still join on every poll.
        draining = False
        if not page and not threads:
            db.execute("""INSERT INTO gmail_scan_tail
                          SELECT ?,?,?,COALESCE(MAX(rowid),0) FROM gmail_items WHERE route=?
                          ON CONFLICT(route) DO UPDATE SET pin=excluded.pin,cycle=excluded.cycle,last_item=excluded.last_item
                          WHERE pin!=excluded.pin OR cycle!=excluded.cycle""", (*key, cycle, route))
            draining = db.execute("""SELECT 1 FROM gmail_items WHERE route=? AND disposition='pending'
                                     AND (reason IS NULL OR reason='gmail-label-recheck')
                                     AND rowid<=(SELECT last_item FROM gmail_scan_tail WHERE route=?) LIMIT 1""",
                                  (route, route)).fetchone()
        if not threads and not page and not draining:
            cycle, page = cycle + 1, 1
            db.execute("UPDATE gmail_scans SET cycle=?,page=1,pages=0,peak=0,reason=NULL WHERE route=? AND pin=?",
                       (cycle, *key))
        feed = connector.api("GET", "unread")
        require(type(feed) is dict and type(feed.get("unread")) is int and feed["unread"] >= 0
                and isinstance(feed.get("ids"), list) and len(feed["ids"]) <= 100, "gmail-search-format")
        observe(db, route, pin, cycle, feed["ids"])
        # A fresh unread-inbox observation may follow a prior archive, removal or quarantine.
        # Recheck labels at delivery. Never reopen a successful capture on this signal.
        db.executemany("""UPDATE gmail_items SET disposition='pending',reason=NULL
                          WHERE route=? AND message=? AND (disposition='omitted' OR
                          (disposition='refused' AND reason IN ('gmail-outside-inbox','gmail-message-quarantined')))""",
                       ((route, message) for message in feed["ids"]))
        db.execute("UPDATE gmail_scans SET unread=?,peak=MAX(peak,?) WHERE route=? AND pin=?",
                   (feed["unread"], feed["unread"], *key))
        connector = ingress.gmail_scope(host, route, pin)
        if threads or draining:
            return
        try:
            batch = connector.api("GET", "inbox", {"page": page})
            require(type(batch) is dict and "older" in batch and (batch["older"] is None or type(batch["older"]) is bool)
                    and isinstance(batch.get("rows"), list) and len(batch["rows"]) <= 100, "gmail-search-format")
        except ValueError as exc:
            if not ingress.gmail_provider_error(exc) or str(exc) not in {"gmail-web-timeout", "gmail-search-format"}:
                raise
            # A stale page of a moving search must not strand the whole delivery queue.
            ingress.gmail_scope(host, route, pin)
            db.execute("UPDATE gmail_scans SET page=0,reason='listing-unavailable' WHERE route=? AND pin=?", key)
            return
        rows, older = batch["rows"], batch["older"]
        reason = None if older is not None else "pagination-unconfirmed"
        if not rows and page == 1 and (feed["unread"] or feed["ids"]):
            reason = "empty-listing-with-unread-mail"
        floor = cutover(db, route, pin)
        fresh = 0
        for row in rows:
            require(isinstance(row, list) and len(row) == 2 and all(
                ingress.connectors.matches(ingress.GMAIL_ID, value) for value in row), "gmail-search-format")
            thread, anchor = row
            previous = db.execute("SELECT cycle FROM gmail_threads WHERE route=? AND pin=? AND thread=?",
                                  (*key, thread)).fetchone()
            if previous == (cycle,):
                reason = "listing-changed"
            else:
                fresh += 1
            # Never open a conversation entirely before a binding change.
            state = "pending" if int(anchor, 16) > floor else "prior-binding"
            if state == "prior-binding":
                observe(db, route, pin, cycle, [anchor])
            db.execute("""INSERT INTO gmail_threads VALUES(?,?,?,?,?,?)
                          ON CONFLICT(route,pin,thread) DO UPDATE SET
                          anchor=excluded.anchor,cycle=excluded.cycle,state=excluded.state""",
                       (*key, thread, anchor, cycle, state))
        # No advancing cursor on an empty nonterminal page or a repeating list.
        if not fresh and (rows or older is not False):
            reason, older = "listing-no-progress", False
        db.execute("""UPDATE gmail_scans SET page=?,pages=pages+1,reason=COALESCE(?,reason)
                      WHERE route=? AND pin=?""", (0 if older is False else page + 1, reason, *key))
        ingress.gmail_scope(host, route, pin)


def open_thread(db, host, route, pin):
    with ingress.gmail_transaction(db, host, route, pin) as connector:
        row = db.execute("""SELECT thread,anchor,cycle FROM gmail_threads
                            WHERE route=? AND pin=? AND state='pending' ORDER BY rowid LIMIT 1""",
                         (route, pin)).fetchone()
        if not row:
            return False
        thread, anchor, cycle = row
        try:
            actual, messages = connector.conversation(anchor)
            require(actual == thread and anchor in messages and len(messages) == len(set(messages)),
                    "gmail-search-format")
            state = "listed"
        except ValueError as exc:
            if not ingress.gmail_provider_error(exc) or str(exc) not in {
                    "gmail-search-format", "gmail-web-timeout", "gmail-web-structure-changed",
                    "gmail-message-unavailable", "gmail-history-conversation-unavailable"}:
                raise
            # A broken conversation must not silently vanish or freeze the rest.
            messages, state = [anchor], "unlisted"
        ingress.gmail_scope(host, route, pin)
        observe(db, route, pin, cycle, messages)
        db.execute("UPDATE gmail_threads SET state=? WHERE route=? AND pin=? AND thread=?",
                   (state, route, pin, thread))
        return True


def report(db, route, pin):
    """The read count needs both a distinct locator and a full-body receipt for this pin."""
    key = (route, pin)
    scan = db.execute("SELECT cycle,page,pages,reason,unread,peak FROM gmail_scans WHERE route=? AND pin=?", key).fetchone()
    cycle, page, pages, reason, unread, peak = scan or (0, 1, 0, None, None, 0)
    seen = db.execute("SELECT COUNT(*) FROM gmail_seen WHERE route=? AND pin=? AND cycle=?", (*key, cycle)).fetchone()[0]
    threads = dict(db.execute("SELECT state,COUNT(*) FROM gmail_threads WHERE route=? AND pin=? GROUP BY state", key))
    pending_threads, unlisted = threads.get("pending", 0), threads.get("unlisted", 0)
    older = db.execute("SELECT COUNT(*) FROM gmail_seen WHERE route=? AND pin=? AND eligible=0", key).fetchone()[0]
    counts, problems = {}, {}
    read = waiting = excluded = found = 0
    for disposition, why, proven, count in db.execute("""
            SELECT i.disposition,i.reason,r.message IS NOT NULL,COUNT(*)
            FROM gmail_items i LEFT JOIN gmail_reads r ON r.route=i.route AND r.message=i.message AND r.pin=?
            WHERE i.route=? GROUP BY i.disposition,i.reason,r.message IS NOT NULL""", (pin, route)):
        if disposition == "refused" and why in SKIPPED:
            excluded += count
            continue
        found += count
        counts[disposition] = counts.get(disposition, 0) + count
        if disposition == "waiting-for-project":
            waiting += count
        if proven and disposition in {"captured", "waiting-for-project"}:
            read += count
        elif disposition != "pending" or why and why != "gmail-label-recheck":
            kind = why or "read-unconfirmed"
            problems[kind] = problems.get(kind, 0) + count
    gaps = db.execute("SELECT COUNT(*) FROM gmail_gaps WHERE route=? AND pin=? AND coverage='incomplete'", key).fetchone()[0]
    if not page and not pending_threads and peak > seen:
        reason = reason or "unread-count-exceeds-listing"
    prior = db.execute("SELECT COUNT(*) FROM gmail_retired WHERE route=? AND coverage='incomplete'",
                       (route,)).fetchone()[0]
    blocked = bool(reason or unlisted or problems or older or gaps or prior)
    more = bool(page or pending_threads or found != read)
    status = "partial" if blocked else "more-pending" if more else "current"
    steps = []
    if page or pending_threads or counts.get("pending") or counts.get("deferred"):
        steps.append("Continue polling. Saved work resumes automatically.")
    if reason or unlisted:
        steps.append("Check Gmail's inbox view and pagination. The next scan retries missing conversations.")
    if problems:
        steps.append("Use issues privately to find unread IDs. Check originals and retry recoverable IDs with gmail-receive.")
    if "read-unconfirmed" in problems:
        steps.append("Review earlier receipts with the owner. Do not replay a capture without proof of its contents.")
    if "gmail-storage-full" in problems:
        steps.append("Free space without removing the ledgers, then poll again.")
    if older or gaps or prior:
        steps.append("Review the previous route or missing period with the owner before recovering older mail.")
    if waiting:
        steps.append("Check the host for any tickets still waiting and resume them through the approved project route.")
    return dict(status=status, scope="dedicated-inbox", cycle=cycle, pages=pages, gmail_unread=unread,
                coverage="incomplete" if blocked or more else "listed-only", mailbox_total=None,
                seen_this_scan=seen, found=found, read=read, unread=found-read, excluded=excluded, before_renewal=older,
                pending_threads=pending_threads, unlisted_threads=unlisted, listing_issue=reason,
                history_gaps=gaps, earlier_bindings=prior, waiting_at_intake=waiting, states=counts, item_reasons=problems,
                summary=f"Found {found} distinct messages on this route and read {read}. The mailbox total is unknown.",
                next=steps)


def inspect(host, route, *, issues=False, offset=0):
    pin = ingress.gmail_pin(host, route)
    ingress.gmail_scope(host, route, pin)
    with ingress.gmail_db(host) as db:
        schema(db)
        with ingress.gmail_transaction(db, host, route, pin):
            require(db.execute("SELECT 1 FROM cursors WHERE route=? AND pin=?", (route, pin)).fetchone(),
                    "gmail-monitor-start-required")
            if not issues:
                return report(db, route, pin)
            # The explicit, operator-only view returns locators. Normal output never does.
            rows = db.execute("""SELECT i.message,COALESCE(i.reason,i.disposition) FROM gmail_items i
                    LEFT JOIN gmail_reads r ON r.route=i.route AND r.message=i.message AND r.pin=?
                    WHERE i.route=? AND r.message IS NULL AND NOT
                      (i.disposition='refused' AND COALESCE(i.reason,'') IN (?,?,?))
                    UNION ALL SELECT anchor,'conversation-unavailable' FROM gmail_threads
                      WHERE route=? AND pin=? AND state='unlisted'
                    ORDER BY 1,2 LIMIT 26 OFFSET ?""", (pin, route, *SKIPPED, route, pin, offset)).fetchall()
            return dict(status="issues", items=[dict(message=m, reason=r) for m, r in rows[:25]],
                        next_offset=offset+25 if len(rows) > 25 else None)


def inbox_poll(db, host, route, pin):
    list_inbox(db, host, route, pin)
    for _ in range(WEB_THREADS):
        if not open_thread(db, host, route, pin):
            break
    with ingress.gmail_transaction(db, host, route, pin):
        work = pending(db, route)
        retries = due_retries(db, route, 1)
        check = db.execute("""SELECT message FROM gmail_items WHERE route=? AND disposition='pending'
                              AND reason='gmail-label-recheck' ORDER BY rowid LIMIT 1""", (route,)).fetchone()
        limit = WEB_DELIVERIES - len(retries)
        work = work[:limit]
        if check and check[0] not in work:
            work[-1:] = [check[0]]
        work += retries
    for message in work:
        row, retry = ingress.gmail_deliver(db, host, route, pin, message)
        if retry and row["status"] == "held":
            raise ingress.connectors.ProviderError(row["reason"])
    with ingress.gmail_transaction(db, host, route, pin):
        return report(db, route, pin)


def due_retries(db, route, limit):
    return [row[0] for row in db.execute("""
            SELECT r.message FROM gmail_item_retries r JOIN gmail_items i USING(route,message)
            WHERE r.route=? AND i.disposition='deferred' AND r.due<=?
            ORDER BY r.due,i.rowid LIMIT ?""", (route, int(time.time()), limit))]


def poll(host, route, *, initialize=False, repair=False, days=None):
    require(not (initialize and repair) and (days is None or repair), "gmail-monitor-action")
    pin = ingress.gmail_pin(host, route)
    web = has_inbox_pages(ingress.gmail_scope(host, route, pin))
    with ingress.gmail_db(host) as db:
        schema(db)
        if web and not initialize and not repair:
            with ingress.gmail_transaction(db, host, route, pin):
                require(db.execute("SELECT 1 FROM cursors WHERE route=? AND pin=?", (route, pin)).fetchone(),
                        "gmail-monitor-start-required")
                # Do not discard an earlier monitor's saved page or bypass a held history gap.
                saved = db.execute("SELECT 1 FROM gmail_pages WHERE route=?", (route,)).fetchone()
                gap = db.execute("SELECT 1 FROM gmail_gaps WHERE route=? AND pin=? AND phase!='finished'",
                                 (route, pin)).fetchone()
            if not saved and not gap:
                return inbox_poll(db, host, route, pin)
        with ingress.gmail_transaction(db, host, route, pin) as connector:
            found = db.execute("SELECT cursor FROM cursors WHERE route=?", (route,)).fetchone()
            if found is None:
                require(initialize, "gmail-monitor-start-required")
                current = baseline(connector)
                db.execute("INSERT INTO cursors VALUES(?,?,?)", (route, pin, str(current)))
                if web:
                    return {"status": "started", "scope": "dedicated-inbox", "coverage": "incomplete",
                            "next": "Poll to collect the backlog and new arrivals."}
                return {"status": "started", "scope": "new-mail-from-now"}
            if initialize:
                return {"status": "already-started"}
            gap = db.execute("""SELECT number,phase,days,since,until,token,pages FROM gmail_gaps
                                WHERE route=? AND pin=? AND phase!='finished'""", (route, pin)).fetchone()
            if gap and not repair:
                return {"status": "gap", "reason": GAP, "coverage": "incomplete"}
            if repair and not gap:
                last = db.execute("SELECT MAX(number) FROM gmail_gaps WHERE route=? AND pin=?", (route, pin)).fetchone()
                return gap_report(db, last[0]) if last[0] else {"status": "no-gap"}
            result = {"status": "more-pending", "observed": 0}
            work = pending(db, route)
            if gap and days is not None and gap[2] is not None:
                require(days == gap[2], "gmail-repair-window-changed")
            # Even an unconfirmed host receipt for a single item must not freeze discovery.
            only_unconfirmed = work and db.execute("SELECT reason FROM gmail_items WHERE route=? AND message=?",
                                                   (route, work[0])).fetchone() == ("ingress-or-project-unavailable",)
            if not work or only_unconfirmed:
                if gap:
                    if gap[1] != "draining":
                        search_page(db, host, route, pin, connector, gap, days)
                else:
                    result = capture(db, host, route, pin, found[0], connector)
                    if result["status"] == "gap":
                        return result
                work = pending(db, route)
            # Reserve some delivery capacity for due retries while new items keep arriving.
            retries = due_retries(db, route, max(1, DELIVERY_CHUNK // 4))
            work = work[:DELIVERY_CHUNK - len(retries)] + retries

        held = omitted = 0
        for message in work:
            row, retry = ingress.gmail_deliver(db, host, route, pin, message)
            if retry and row["status"] == "held":
                raise ingress.connectors.ProviderError(row["reason"])
            held += row["status"] == "held"
            omitted += row["status"] == "omitted"

        with ingress.gmail_transaction(db, host, route, pin):
            backlog = bool(pending(db, route))
            if gap:
                number = gap[0]
                phase, fresh = db.execute("SELECT phase,baseline FROM gmail_gaps WHERE number=?", (number,)).fetchone()
                if phase == "draining" and not backlog:
                    db.execute("UPDATE cursors SET cursor=? WHERE route=? AND pin=?", (fresh, route, pin))
                    db.execute("UPDATE gmail_gaps SET phase='finished' WHERE number=?", (number,))
                result = gap_report(db, number)
            elif backlog:
                result["status"] = "more-pending"
            unresolved = dict(db.execute("""SELECT disposition,COUNT(*) FROM gmail_items
                                            WHERE route=? AND disposition IN ('deferred','needs-review')
                                            GROUP BY disposition""", (route,)))
            if unresolved:
                result.update(deferred=unresolved.get("deferred", 0), needs_review=unresolved.get("needs-review", 0))
                result["item_reasons"] = dict(db.execute("""SELECT reason,COUNT(*) FROM gmail_items
                    WHERE route=? AND disposition IN ('deferred','needs-review') GROUP BY reason""", (route,)))
                if not gap:
                    result.update(discovery=result["status"], status="partial")
            return dict(result, held=held, omitted=omitted)


def main(argv=None, *, host_factory=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-dir", required=True, type=Path)
    parser.add_argument("action", choices=["start", "poll", "repair", "renew", "status", "issues"])
    parser.add_argument("route")
    parser.add_argument("--offset", type=int, help="start of a private issues page")
    parser.add_argument("--days", type=int, choices=range(1, 8), help="owner inbox search window for gap repair")
    parser.add_argument("--expected-old-pin", help="pin of the generation to retire")
    parser.add_argument("--expected-new-pin", help="reviewed pin of the replacement route")
    args = parser.parse_args(argv)
    if args.offset is not None and (args.action != "issues" or not 0 <= args.offset < 2**63):
        parser.error("--offset requires issues and a nonnegative index")
    if args.action == "renew":
        if not args.expected_old_pin or not args.expected_new_pin:
            parser.error("renew requires both expected pins")
    elif args.expected_old_pin is not None or args.expected_new_pin is not None:
        parser.error("expected pins require renew")
    if args.days is not None and args.action != "repair":
        parser.error("--days requires repair")
    try:
        host = (host_factory or ingress.host_api.Host)(args.host_dir)
        if args.action in {"status", "issues"}:
            result = inspect(host, args.route, issues=args.action == "issues", offset=args.offset or 0)
        elif args.action == "renew":
            result = renew(host, args.route, args.expected_old_pin, args.expected_new_pin)
        else:
            result = poll(host, args.route, initialize=args.action == "start", repair=args.action == "repair",
                          days=args.days)
        print(json.dumps(result))
        return 75 if result["status"] in {"gap", "repair-pending", "partial"} else 0
    except Exception as exc:
        reason = ingress.gmail_reason(exc)
        step = ("Free space in the private service and project folders. Keep the ledgers and poll again."
                if reason in {"gmail-storage-full", "gmail-history-storage"} else
                "Restore the approved mailbox and route, then poll again. Check status for saved work.")
        print(json.dumps({"status": "held", "reason": reason, "coverage": "incomplete", "next": step}))
        return 75


if __name__ == "__main__":
    sys.exit(main())
