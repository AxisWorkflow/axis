# ^archive
> **Purpose:** Choose the archive folder, show what is in the project and in the archive folder, then move finished material there by the saved level or by a rule User approves.

Usage: `^archive [Never|Default|Aggressive] [--dry-run] [--before {yyyy-mm-dd}] [--family {Family}]... [--unnamed]`, `^archive setup {folder}`, `^archive {path} ...`, or the same in plain words ("put away everything closed before November that the Instructions do not mention", "archive the pricing memo now", "keep the archive on my backup drive"). Accept case-insensitive levels and normalize `Agressive` to `Aggressive`. Reject unknown, duplicate or conflicting options before any change. Main only; another role routes the request to Main.

1. Read [Practices > Archiving]. With no level, use [Settings > Archiving], defaulting to Default only when absent. An explicit valid level is saved before the round. With `--dry-run`, preview the proposed level without saving it or changing any files.

2. **State.** Run `python3 _Axis/Resources/archive.py --root . state` and show its lines: where the archive folder is, whether it is reachable on this computer, how many files it holds, and what waits to move. Without Python, read [Settings > Archive Location] (absent or empty means `_Archive`), check that the folder exists and count its files. When it is not reachable, say so in one line; nothing moves this run.

3. **Older layout.** When `state` reports an older archive layout waiting, run `python3 _Axis/Resources/archive-migrate.py --root . run --session {Session ID}` and report its line. A conflict it reports leaves both files where they are; ask User only about that file.

4. **Plan.** Run `python3 _Axis/Resources/archive.py --root . plan --level {level}`, adding the terms of a rule round: `--before` (closed before that date, in place of the ages), `--family` (only those families) and `--unnamed` (hold what the Instructions name); every other hold and floor still applies. Without Python, select by hand under [Practices > Archiving > Moving files]. Show the counts by family, what stays and why. At Never, nothing moves.

5. **Setup.** When User names a folder, or the plan moves files and the archive folder does not exist yet, ask once where it should be: `_Archive` inside the project (the default) or an existing folder elsewhere, such as another drive or a cloud folder, written as a full path or a path beginning `~/`. Run `python3 _Axis/Resources/archive.py --root . setup --path {folder}`; without Python, follow [Practices > Archiving > The archive folder]. Axis never creates a folder outside the project: a missing one is reported and nothing changes.

6. **Approval.** For a level round, do not ask User to pick families again: the command authorizes the routine reversible policy batch under Default/Autonomous Permissions. Apply [Rules > Permissions] to the exact actions it governs, including Restricted approval requirements. A rule round needs User's approval of the plan shown: all, part or none; to approve part, narrow the rule until the plan is that part. Files User names are archived on that word. `--dry-run` stops here.

7. **Move.** Run `python3 _Axis/Resources/archive.py --root . run --level {level} --session {Session ID}` with the same rule terms; when the plan changed since User approved it, show the new one first; for named files, `python3 _Axis/Resources/archive.py --root . move --path {path} ...`. It leaves Git's files, host settings folders and the User's README and LICENSE files in place and says so. Messages of a settled Team follow [Practices > Messages > Directory discovery and retention]. Without Python, move by hand under [Practices > Archiving > Moving files]. A different file at the destination leaves both and is reported. A hold is work to review, never permission to force a move.

8. **Report.** A round writes one Log with its counts by family, any rule, conflicts and failures: `run --session` writes it, and by hand you do; an empty round writes none. For named files, Log one Event naming them. Report what moved, what was held and why, conflicts, and what is next. A saved level persists even when the archive folder is not reachable. Never delete anything in the archive folder; User may. No history rewrite, force-push or new service purchase is part of this command.

STOP.
