# ^retrieve
> **Purpose:** Find something that was put away - in the Archive, in cold storage or in an older archive place - and bring it back on User's word.

Reading what was put away needs no `^retrieve`: it is read where it lies under [Practices > Archiving > Reading what was put away].

Usage: `^retrieve {words, a date or date range, or an identity}`, or the same in plain words ("bring back the old memo about pricing"). Any role may find; bringing anything back is Main's, and another role asks Main.

1. Read [Practices > Archiving > Finding and bringing back]. With nothing to search for, ask what to find and STOP.

2. **Find.** Turn the request into words, an optional date range and an optional family, and run `python3 _Axis/Resources/archive-storage.py --root . find --text {words}` with `--since`, `--until` and `--family` as needed. Include `--history` when User asks for history or to bring back a retired Note. When nothing matches, widen once: fewer words, then `--body`. Without Python, search by hand as the Practice says. Show up to ten matches, newest first: where each is (the Archive; cold storage, with its folder available or offline; an older place), its date, subject and path. Give the total when there are more, any matching catalog notes, and what the search left aside.

3. **Read.** When User wants to see a match, read it in place under [Practices > Archiving > Reading what was put away]; `archive-storage.py --root . locate --id {identity or path}` says where it lies and whether it is reachable now. When its cold folder is not reachable, say so, answer from the catalog and continue. Reading changes and reopens nothing; never execute archived code.

4. **Bring back** only on User's explicit word for that item, under the Practice and [Rules > Permissions]: from the Archive to its live folder (receipt, move, readback, index row, links); from cold storage into its family Archive folder (the verified copy of `retrieve`, SHA-256 compared with the card, cold copy kept); from `_Axis/Archive/` into its family Archive folder. For a retired Note, follow [Practices > Notes > Restoring a Note], whether it is stamped in place or in the family Archive. Bring a cold or older copy into the family Archive first. A terminal Follow-Up or Reminder is never reopened: offer a new one that references it. Messages, Teams, Jobs and Schedules are shown, never moved.

5. After any move, run `python3 _Axis/Resources/record-check.py links` and repoint each `MOVED-LINK` under [Practices > LinkMaintenance]. When an item was brought back, Log one Event naming it, where it came from, where it is now and the checks made. Report in plain words. STOP.
