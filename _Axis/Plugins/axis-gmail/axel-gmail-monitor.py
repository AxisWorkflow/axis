#!/usr/bin/env python3
"""Run one bounded history poll or one operator-requested gap repair step."""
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
           WHERE i.route=? AND i.disposition='pending'
           ORDER BY CASE WHEN i.reason='ingress-or-project-unavailable' THEN COALESCE(r.last_hold,1) ELSE 0 END,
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


def poll(host, route, *, initialize=False, repair=False, days=None):
    require(not (initialize and repair) and (days is None or repair), "gmail-monitor-action")
    pin = ingress.gmail_pin(host, route)
    ingress.gmail_scope(host, route, pin)
    with ingress.gmail_db(host) as db:
        schema(db)
        with ingress.gmail_transaction(db, host, route, pin) as connector:
            found = db.execute("SELECT cursor FROM cursors WHERE route=?", (route,)).fetchone()
            if found is None:
                require(initialize, "gmail-monitor-start-required")
                current = baseline(connector)
                db.execute("INSERT INTO cursors VALUES(?,?,?)", (route, pin, str(current)))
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
            retries = db.execute("""SELECT r.message FROM gmail_item_retries r JOIN gmail_items i USING(route,message)
                                    WHERE r.route=? AND i.disposition='deferred' AND r.due<=?
                                    ORDER BY r.due,i.rowid LIMIT ?""",
                                 (route, int(time.time()), max(1, DELIVERY_CHUNK // 4))).fetchall()
            work = work[:DELIVERY_CHUNK - len(retries)] + [row[0] for row in retries]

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
    parser.add_argument("action", choices=["start", "poll", "repair", "renew"])
    parser.add_argument("route")
    parser.add_argument("--days", type=int, choices=range(1, 8), help="owner inbox search window for gap repair")
    parser.add_argument("--expected-old-pin", help="pin of the generation to retire")
    parser.add_argument("--expected-new-pin", help="reviewed pin of the replacement route")
    args = parser.parse_args(argv)
    if args.action == "renew":
        if not args.expected_old_pin or not args.expected_new_pin:
            parser.error("renew requires both expected pins")
    elif args.expected_old_pin is not None or args.expected_new_pin is not None:
        parser.error("expected pins require renew")
    if args.days is not None and args.action != "repair":
        parser.error("--days requires repair")
    try:
        host = (host_factory or ingress.host_api.Host)(args.host_dir)
        if args.action == "renew":
            result = renew(host, args.route, args.expected_old_pin, args.expected_new_pin)
        else:
            result = poll(host, args.route, initialize=args.action == "start", repair=args.action == "repair",
                          days=args.days)
        print(json.dumps(result))
        return 75 if result["status"] in {"gap", "repair-pending", "partial"} else 0
    except Exception as exc:
        print(json.dumps({"status": "held", "reason": ingress.gmail_reason(exc)}))
        return 75


if __name__ == "__main__":
    sys.exit(main())
