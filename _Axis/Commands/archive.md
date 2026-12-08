# ^archive
> **Purpose:** Show what is live, archived and in cold storage, then put finished material away by the saved level or by a rule User approves.

Usage: `^archive [Never|Default|Aggressive] [--dry-run] [--before {yyyy-mm-dd}] [--family {Family}]... [--unnamed] [--keep-named-in {folder}]...`, or the same in plain words ("put away everything closed before November that the Instructions do not mention"). Accept case-insensitive levels and normalize `Agressive` to `Aggressive`. Reject unknown, duplicate or conflicting options before any mutation. Main only; another role routes the request to Main.

1. Read [Practices > Archiving]. With no level, use [Settings > Archiving], defaulting to Default only when absent. An explicit valid level is saved before the round. With `--dry-run`, preview the proposed level without saving it or changing any files.

2. **State.** Run `python3 _Axis/Resources/archive-storage.py --root . state`; without Python, list each family folder, its `Archive/`, `_Axis/ColdStorage/`, `_Axis/Archive/` and the Archive Location folder, and count files and bytes. Show User in a few lines: live and archived counts and sizes by family, what cold storage holds and whether its folder is chosen and available, what the older places still hold, cards waiting to finish, and anything left as it is because it is not a record.

3. **Keep-list first.** Read `_Axis/Archive-Holds.json` and the update and merge receipts under [Practices > Archiving > What stays: holds and the keep-list]. For a rule round, add `--unnamed` unless User says otherwise, and `--keep-named-in` for each folder whose programs, schedules or records read old records by path. Ask User once whether anything else must stay; add each answer to the keep-list with its consumer and reason.

4. **Plan.** Run `archive-storage.py --root . plan` with the level or the rule terms; without Python, select by hand under the Practice. Show the selected counts and bytes by family, what stays and why, and whether the round writes its one receipt Log. At Never, report disabled policy moves; completed operational recovery still follows its separate lifecycle.

5. **Approval.** For a level round, do not ask User to pick families again: the command authorizes the routine reversible policy batch under Default/Autonomous Permissions. Apply [Rules > Permissions] to the exact actions it governs, including Restricted approval requirements. A rule round needs User's approval of the plan shown: all, part or none. `--dry-run` stops here.

6. **Messages.** Recover eligible Message closures through [Practices > Messages > Directory discovery and retention], using the saved level and preserving missing-integration holds.

7. **Move.** Run `archive-storage.py --root . run --session {ID}` with the same level or rule terms and, for a rule round, `--approved {digest of the plan shown}`. If the plan changes before the first run, show the new selection for approval. If an interrupted run reports a changed pointer or list, keep the original receipt and resolve the mismatch before continuing. Follow the complete Practice for related support, link corrections, overflow and legacy migration; without Python, follow [Practices > Archiving > Moving into the Archive] by hand. A helper hold is work to review, never permission to force a move.

8. **Cold storage.** While [Settings > Cold Storage Location] is `unconfigured` and archived records are old enough for cold storage, say so in one line with their count and bytes; on User's yes, run the guided choice in [Practices > Archiving > Choosing the folder]. With an approved, available folder: review the exact selection, export, checkpoint the cards, receipts and catalogs, then retire the sources. When the folder is unavailable, keep the sources and finish unrelated local moves. Resume existing bundle IDs instead of duplicating them.

9. **Older places.** When `state` shows content in `_Axis/Archive/` or an external Archive Location, offer the migration in [Practices > Archiving > Migration and legacy Archive Location]: in-project records move into their family Archive; with User's approval, cold storage is bound to the external folder and its records are cataloged in place. When `retire_older_settings` is ready, offer [Practices > Archiving > Retiring the older Settings] and apply it only on User's approval; when it is not, list its reasons as the next steps.

10. **Verify and report.** Verify names, links, identities and required accounting. Use the round's receipt Log as its move Event and record the approved rule in its reason. Report local moves, cold copies and retirement, bytes actually freed, holds, failures and what is next. A saved level persists even if some archive work is deferred. No history rewrite, force-push, new service purchase or cold-history deletion is part of this command.

STOP.
