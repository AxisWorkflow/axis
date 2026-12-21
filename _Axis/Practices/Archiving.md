# Archiving
> **Purpose:** Move finished records to one archive folder with the project's layout, read them there, and bring one back on User's word.

## The archive folder

[Settings > Archive Location] names the archive folder: a full path, a path beginning `~/`, or a folder directly inside the project folder (not inside another of its folders). Absent or empty means `_Archive` inside the project.

- **Same layout.** A file at `X` in the project is archived at `{archive folder}/X`: `_Axis/Tasks/{ID}.md` goes to `{archive folder}/_Axis/Tasks/{ID}.md`. The path is the record; nothing else is written down. The folder may also hold anything else User keeps there.
- **One project per folder.** Record names are unique only within a project, so two projects never share an archive folder.
- **Created only inside the project.** Axis creates `_Archive` and the subfolders inside the archive folder on first use, never an archive folder outside the project. When the folder is not reachable on this computer, nothing moves, one line says why, and readers use the project alone.
- **Home folder.** In the Setting, a value starting `~/` names a folder inside the current user's home folder, so it works on each of User's computers.
- **Real path.** Name the folder by its real path, not through a link (alias): a path through a link stops every record write.
- **Git.** `_Archive` is tracked like any folder, unless the project keeps archives out of Git: then `.gitignore` lists `_Archive/`. An archive folder outside the project is never in Git; a move there shows in Git as a deletion, and Git history keeps every committed version.
- **State.** `python3 _Axis/Resources/archive.py --root . state` prints one line: the Setting, whether the folder is reachable and how many files it holds.
- **Setting it up.** `^archive` sets the folder up with User: `archive.py --root . setup --path {folder}` checks that `_Instructions/` can be written and that a folder outside the project exists and is reached through no link, writes the Setting and moves the files of the previous archive folder to the new one, removing an emptied `_Archive`. Update and merge history (`_Axis/Updates/`, `_Axis/Merges/`) in a previous folder inside the project stays there, where Git keeps it, and setup names it. Without Python, move each file to the same path in the new folder under Moving files, then change the Setting.
- **Older layouts.** A project from before the one archive folder moves to it with `python3 _Axis/Resources/archive-migrate.py --root . run --session {Session ID}`. Start-up lists it as a pending item; `^fix` and `^archive` run it while the old layout remains.

## When records move

[Settings > Archiving] is `Never`, `Default` (the initial value) or `Aggressive`. Read names case-insensitively; accept `Agressive` as `Aggressive`. `^archive {level}` saves a valid level before running; a dry run never saves it.

| Content | Default | Aggressive |
| --- | --- | --- |
| Completed or Cancelled Tasks, closed Ideas, done or superseded Memos | 30 days after closing | 7 days |
| Settled Logs, finished Team and Job records | 90 days | 30 days |
| Messages of a settled Team, closed Individual correspondence, terminal Follow-Ups and Reminders | on closing | on closing |
| Snapshots | all but the newest 10, after 30 days | all but the newest 3, after 7 days |
| Notes over Max Notes, Supervision over the newest 30 | the oldest excess | the same |

`Never` moves nothing. Age comes from closure or the last substantive update recorded in the file, never `mtime`. An age or closure that cannot be trusted holds the record.

## What stays

Check these before selecting a file. A hold is never permission to force a move.

- **Held:** Active or Blocked Tasks; open Memos, Ideas, Follow-Ups and Reminders; unanswered requests; records of an unsettled Team; records named by a pending update or merge (`_Axis/Updates/*/`, `_Axis/Merges/*/`); every record while an update or merge receipt cannot be read. Holds apply whatever the letter case of a path and through links.
- **Never selected:** Markers, Flags, locks, Secrets, `_Instructions/`, `_Temp/`, `_Trash/` and nested Subprojects.
- **Never archived by name, nor brought back:** Git's files (`.gitignore`, `.gitattributes`, `.gitmodules`) in the project folder or a subfolder, and the host settings folders (`.claude`, `.codex`, `.gemini`, `.openclaw`) with any real folder inside the project that one links to. `.gitignore` keeps Secrets, Markers and Tracking out of Git, and a host reads its settings where they lie. `move` also leaves the User's own README, LICENSE, LICENCE, COPYING and NOTICE files in the project folder, whatever their extension; the User moves them by hand.
- A closed record stays terminal wherever it lies; never reopen it.

## Moving files

Archiving is a move: copy the file to the same path in the archive folder, compare the bytes, then delete the project copy.

- **Never overwrite.** When a different file already sits at the destination, both stay and the report names them. An interrupted move leaves at worst the same file in both places; the next run deletes the project copy once the bytes match. A Team's record moves after its support files, so a conflict keeps the record and its folder together. A `.DS_Store` never holds a move: in a Team's folder a round moves it with the folder, and one that differs from the archived copy is removed from the project; a record's support folder that holds only `.DS_Store` files and empty folders is removed once the record has moved.
- **A round.** `^archive` and the archiving step of `^fix refresh` run one. `python3 _Axis/Resources/archive.py --root . plan [--level {level}]` lists what would move by age, with counts by family and each held file with its reason, and changes nothing. `run --session {Session ID}` moves those files, updates the indexes and writes one Log with the counts by family and any conflicts or failures; `--dry-run` changes nothing, and an empty round writes nothing. Other commands never start a whole-project archive scan.
- **By rule.** For one round User may approve a rule in place of the ages: `--before {yyyy-mm-dd}` (closed before that date), `--family {Family}` (repeatable) and `--unnamed` (nothing the Instructions name), on `plan` and `run` alike. Holds, the Snapshot and Supervision floors and `Never` still apply. Show the plan; run exactly the plan User approved, or show a new one.
- **Named files.** `archive.py --root . move --path {project path}` (repeat `--path`) archives files at once: a terminal Follow-Up or Reminder on closing, or a file User names. It applies the holds of a round, refuses the entry files and Axis's own files, and moves Team, Job, Schedule and Message records only in a round. It prints one line per path, with the reason for each file it holds.
- **By hand.** Without Python, select by the table and the holds above, copy each file, compare SHA-256 (`shasum -a 256`, `sha256sum` or `openssl dgst -sha256`), delete the project copy, remove each folder the moves left empty up to the family folder (a folder that still holds a file stays; a Team's record goes last, only once its support folder is empty), update the indexes and Log one Event with the counts.
- **User's own moves.** User may drag files to the same path in the archive folder at any time; nothing needs updating. The next round removes the index row of a Completed or Cancelled Task or a Snapshot moved this way. A Team's or Message's support folder left in the project after its record is a note at the next commit, never a refusal: move it to the same path too.
- **Indexes.** A moved Task or Snapshot loses its own row in `_Instructions/TASKS.md` or `_Axis/SNAPSHOTS.md` and no other; a record whose row cannot be identified is held, with the reason. Nothing else is rewritten: a Memo moves like any file, links stay as written, and the lookup finds the moved file.
- **Messages.** They move under [Practices > Messages].
- **Follow-Ups and Reminders.** They move only with valid terminal fields; a malformed closure is held.

### Automatic Note Overflow

Count only live Notes directly in `_Axis/Notes/`; leave out Notes whose first line begins `OBSOLETE - `. At Default or Aggressive, review and renew still-important Notes first, then archive the oldest excess over [Settings > Max Notes] unchanged. For overflow, never stamp or unstamp a Note. At `Never`, report the excess without moving it.

### Automatic Supervision Overflow

At Default or Aggressive, keep the newest 30 Supervision records and archive the older excess unchanged. At `Never`, report the excess without moving it. This bounds active context; it never deletes history.

## Reading what was put away

Ordinary work reads the project. Read archived files when the task needs them: User asks about the past or for a deep audit; a record you act on cites one that is not in the project; or the answer depends on a period or subject the live records do not cover. Find a file through the lookup ([Practices > References > Finding a file]) and open exactly the files the task needs, widening only on evidence. When unsure, answer from the live records and offer to read further.

- **Whole history.** `^audit`, the search of `^retrieve` and the counts of `^status` and `^fix` read the project and the archive folder and combine the results. When the archive folder is not reachable, they say so once and work with the project alone. General search excludes correspondence. For that history, authorized Main uses the [private reader](../Resources/Channel-History.md#inspect-and-verify-locally).
- **Obsolete Notes.** Leave out Notes whose first line begins `OBSOLETE - ` unless the question is about their history or User asks to retrieve one; use `find --history` for those cases. Report how many matching obsolete Notes the search left out. By hand, count only otherwise matching Notes, before limiting the results.
- **Reading changes nothing.** Never edit, move or copy into the project what you read, never reopen a closed record and never execute archived code. A read needs no `^retrieve` and no Log, and resets no age.
- **Who.** Any agent reads archived files as it reads other records.
- In records and reports, name an archived file by its project path.

## Finding and bringing back

`^retrieve` runs this section.

- **Find.** `python3 _Axis/Resources/archive.py --root . find --text {words}` searches file names and first lines in the archive folder. `--since` and `--until` take `yyyy-mm-dd` or a record timestamp (a record's date is its name's timestamp), `--family` narrows, `--body` also searches the text, and `--history` includes obsolete Notes. Without Python, list the family folders in the archive folder and read first lines.
- **Bring back**, one file at a time, on User's word: `archive.py --root . retrieve --path {project path}` moves it to the same path in the project, never overwriting, and re-adds a Task or Snapshot index row. Without Python, move it back under Moving files, the other way round.
  - A Task keeps its status; making it Active again is a separate status change.
  - A retired Note comes back under [Practices > Notes > Restoring a Note] and counts toward Max Notes again.
  - A terminal Follow-Up or Reminder is shown, never brought back to open work: reopening mints a new identity that references it.
  - Messages, Teams, Jobs and Schedules are shown, never brought back.
  - A file at a Git file's path or in a host settings folder stays in the archive folder and is reported as held.
- Log one Event for a file brought back: what, from where and the checks made. A search or a read needs no Log.

## Recovery and Git storage

Temporary recovery protects unfinished operations; Git or backups provide historical undo. Enumerate `_Axis/Updates/*/recovery.json` and `_Axis/Merges/*/recovery.json` before any Temp/Trash sweep (`python3 _Axis/Resources/archive.py --root . protected`). A pending pointer protects its exact owned directory at every Archiving level. Never expire it by age. Validate completion using its owning protocol, not a cleanup filename heuristic.

Updates preserve only their changed paths. Exact committed preimages use verified checkpoint blobs; dirty, untracked or non-Git preimages use minimal temporary copies. Third-value edits always hold recovery. After fresh validated consumption (or verified updater-only completion/rollback), retain a small durable completion receipt and retire temporary payload. The newest accepted release has no special permanent rollback exemption. Legacy accepted transactions compact using their checked manifests.

Merges put new journals and rollback objects in `_Temp/Merge-{ID}/`, with a durable pointer. Unique imported project content and provenance remain in their intended destinations. First fresh combined startup rechecks merged content, ignored outputs, identities and links; only success writes the small validated receipt and retires recovery to dated Trash. Failure/interruption retains it.

Ordinary Git maintenance may pack/prune according to Git's normal reachability and grace rules when the repository is quiescent. Do not rewrite history, expire reflogs aggressively, delete backups, force-push or archive reachable commits automatically. Prevent new reproducible bulky evidence entering Git; keep concise results, exact source identity and reproduction instructions. Git history removal is a separately approved project.
