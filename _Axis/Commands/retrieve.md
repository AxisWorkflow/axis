# ^retrieve
> **Purpose:** Search the archive folder by words or dates and bring an item back to the project on User's word.

Reading an archived file needs no `^retrieve`: find it by the lookup ([Practices > References > Finding a file]) and read it where it is.

Usage: `^retrieve {words, a date or date range, or a path}`, or the same in plain words ("bring back the old memo about pricing"). Any role may search; bringing anything back is Main's, and another role asks Main.

1. Read [Practices > Archiving > Finding and bringing back]. With nothing to search for, ask what to find and STOP.

For correspondence, ask Main on a private surface to use [Private history](../Resources/Channel-History.md#inspect-and-verify-locally) within the approved scope. The general search excludes channel records. Include gaps from both locations. Read in place, without restoring records or replaying actions.

2. **Find.** Turn the request into words, an optional date range and an optional family, and run `python3 _Axis/Resources/archive.py --root . find --text {words}` with `--since`, `--until` and `--family` as needed. Include `--history` when User asks for history or to bring back a retired Note. When nothing matches, widen once: fewer words, then `--body`. Without Python, search the file names and first lines in the archive folder ([Settings > Archive Location]) by hand. When the archive folder is not reachable on this computer, say so in one line and show what the project alone holds. Show up to ten matches, newest first: date, subject and path. Give the total when there are more, and how many retired Notes the search left out.

3. **Read.** When User wants to see a match, read it where it is. Reading changes and reopens nothing; never execute archived code.

4. **Bring back** only on User's explicit word for that item, under [Rules > Permissions]: run `python3 _Axis/Resources/archive.py --root . retrieve --path {project path}`. It moves the file back to the same path in the project, never overwrites, and re-adds a Task or Snapshot index row. Without Python, move it back by hand as the Practice says. For a retired Note, follow [Practices > Notes > Restoring a Note]. A terminal Follow-Up or Reminder is never reopened: show it and offer a new one that references it. Messages, Teams, Jobs and Schedules are shown, never brought back.

5. When an item was brought back, Log one Event naming it, where it came from and the checks made. Report in plain words. STOP.
