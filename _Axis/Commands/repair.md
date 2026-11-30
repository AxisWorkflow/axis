# ^repair
> **Purpose:** Mend the project's records without changing their meaning: record names, indexes, links, finished Follow-Ups and Reminders, the form of the Instructions' entries and the Wiki; report stray files.

Usage: `^repair [area ...] [check]`, with the areas `names`, `indexes`, `links`, `followups`, `reminders`, `instructions`, `wiki` and `strays`. No area runs them all; `check` shows what would change and changes nothing. An unknown area stops the command before any change, with the list of valid areas.

1. Read [Practices > Maintenance]; its rules bind every step. Main runs this command; another role runs step 2 only and reports what it found.

2. **Find.** Run each selected area's existing check, read-only. Each area is mended by the procedure named here:

	| Area | What it covers | Check and repair procedure |
	| --- | --- | --- |
	| `names` | Malformed and duplicate record names | `_Axis/Commands/refresh.md` step 5, items a to g |
	| `indexes` | The Task list and the Snapshot index against their detail files | `_Axis/Commands/refresh.md` step 6, first paragraph. An entry whose detail moved is a moved link (`links`); an entry with no detail anywhere and a detail with no entry are reported, never invented or deleted. |
	| `links` | Broken, malformed and moved references, including links left behind by archiving | `python3 _Axis/Resources/record-check.py links --archive`, repaired under [Practices > LinkMaintenance] with its write-once corrections, exceptions and recorded moves; without Python, the bounded manual review of `_Axis/Commands/refresh.md` step 6 |
	| `followups` | Finished Follow-Ups left in the live folder | `_Axis/Commands/refresh.md` step 7 |
	| `reminders` | Finished Reminders left in the live folder | `_Axis/Commands/refresh.md` step 8 |
	| `instructions` | The form of the entries in `_Instructions/` | Below |
	| `wiki` | The Wiki, only when it is in use | `^wiki lint`, `_Axis/Commands/wiki.md` section 6 |
	| `strays` | System files, unknown files and folders in record folders | The strays list of `_Axis/Resources/project-health.py`, or by hand as `_Axis/Commands/doctor.md` step 2h; reported only |

	**The form of the Instructions' entries.** Check each entry against its Practice and mend its form only: Task entries against the field keys, order and `[Details...]` link of [Practices > Tasks]; Initiative sections and their Task links against [Practices > Initiatives], as `_Axis/Commands/refresh.md` step 10 checks them; Directives against the Keywords, Description, Triggers and Behavior headings of [Practices > Directives]; each Setting against its single `**Value:**` line ([Practices > Settings]); the Mindset's provenance stamp as `_Axis/Commands/refresh.md` step 11 checks it. A form repair keeps every value, status and sentence. A value that is missing or unreadable is reported, never guessed.

3. **Show.** List for each area what was found, each change as old and new, and what is left and why: an ambiguous target, a write-once record that allows no exact correction, a decision for User. With `check`, STOP here.

4. **Approve.** User approves every area, some or none. Within that scope [Practices > LinkMaintenance] decides which link repairs still need a confirmation, and [Rules > Permissions] decides the rest. Under `^doctor`, its approval is this approval.

5. **Repair.** Follow this order, each area by its procedure: names, indexes, links, followups, reminders, instructions, wiki. Take the checkpoint before the first rename or rewrite. Report each stray by path and kind and leave it where it is; what happens to it is User's decision.

6. **Verify.** Run the checks of step 2 again for the repaired areas. Count repaired, acknowledged, left and not checked separately; an exception is not a repair.

7. **Report.** Log one Event, `Maintenance: repair - {outcome}`, with the counts for each area, every old-to-new name, what was left and why, and the rollback. Under `^doctor`, add this to the run folder's account instead. Reply in a few lines. STOP.
