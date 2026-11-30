# ^doctor
> **Purpose:** Check the project's health, explain it in plain words, propose a treatment User can approve in part, run what is approved and report.

Usage: `^doctor` runs the whole procedure; `^doctor check` stops after the diagnosis and changes nothing.

1. Read [Practices > Maintenance]; its rules bind every step. Main runs this command. An Auxiliary Agent runs steps 2 to 5 only and sends the diagnosis and plan to Main by Message; a helper does only the part its contract names.

2. **Measure.** Run `python3 _Axis/Resources/project-health.py --root .` for the plain summary and again with `--format json` for the data; keep both in `_Temp/maintenance/`. Without Python, take the same measures by hand and mark each one you could not take as not measured:
	- a. What an agent reads at start: the sizes of `AGENTS.md`, `_Axis/Resources/Load-Starting-Context.md`, `_Axis/Resources/Starting-Context.md` and `_Axis/Roles/Main.md`; of `GUIDANCE.md`, `PROJECT.md`, `MINDSET.md`, `DIRECTIVES.md`, `PLAN.md` and `TASKS.md` in `_Instructions/`; of `_Axis/SNAPSHOTS.md` and the first lines of the Notes; and of every file the Guidance or the project overlay tells an agent to read at start.
	- b. The size of each file in `_Instructions/`, and how many record identifiers (`yyyy.mm.dd.hh.mm.ss.xxxZ`) and dates each one carries.
	- c. For each record family under `_Axis/`: the live records, those in its `Archive/` folder and those in `_Axis/Archive/{Family}/`, and the live ones older than 90 days (a record's name is its creation time); when [Settings > Archive Location] points to a reachable folder outside the project, the records there by name. Live and archived Memos with their Status.
	- d. In `_Instructions/TASKS.md`: open Tasks (Active, Blocked) by the age of `created:`; Active Tasks not updated in 7 days and Blocked ones in 14; Completed and Cancelled entries still listed; entries without a detail file, and detail files in `_Axis/Tasks/` without an entry. Look for a detail in the Archive folders and the older Archive Location before calling it missing.
	- e. Finished work not put away: Follow-Ups and Reminders in their live folders whose `outcome:` is not `N/A`; Ideas with `status: closed`; Memos with Status `done` or `superseded`; Notes over [Settings > Max Notes]; Supervision records over 30; Snapshot index entries beyond the newest ten.
	- f. Files over 1 MiB outside `_Temp/`, `_Trash/`, `.git` and Axis's own files; the size of `_Temp/` and `_Trash/`; the items in `_Trash/` past their two days.
	- g. The archive binding: [Settings > Archiving], [Settings > Cold Storage Location], and [Settings > Archive Location] as inside or outside the project and reachable or not (never its path in a report); whether `_Axis/Flags/cold-storage-location` exists; whether `_Axis/Archive-Holds.json` exists and reads as valid.
	- h. Stray files in record folders: system files such as `.DS_Store`, names that are not record names, folders that do not belong.

3. **Check.** Run the checks of `^audit maintenance` read-only, without its step 20: no Audit report is written, and this run's report carries the findings.

4. **Diagnose.** Turn the measures and checks into a diagnosis User can read in two minutes:
	- a. Lead with the three findings that cost User most. For each, say what it is, what it costs (slower and costlier starts, agents following stale rules, records that are hard to find, disk space, risk of losing work) and how soon it matters: now, soon, or when convenient.
	- b. Group the rest under: What agents read at start; The Instructions; Records; Finished work not put away; Links and names; Disk; Stray files. Round the numbers.
	- c. Say in one line what is healthy.

5. **Propose a treatment.** Map each finding to the command that treats it:

	| Finding | Treatment |
	| --- | --- |
	| Broken links, malformed record names, Task list and detail files out of step, finished Follow-Ups or Reminders in their live folders, malformed entries in the Instructions, Wiki health, stray files | `^repair` |
	| Old records live, finished Tasks still listed, done Memos, closed Ideas, Notes or Supervision records over their limits, a long Snapshot index, the older Archive Location Setting, bulky closed evidence | `^archive` |
	| Record identifiers, dates and the stories of decisions in the Instructions; long Instructions files | `^clean` |
	| Many open or stale Tasks; rules at cross purposes; Settings or Directives no longer needed; holds with no condition for lifting them | `^validate` |
	| What agents read at start stays heavy after the steps above, or User says the Instructions no longer describe the project | `^renew` |
	| Old session markers and activity files, scratch, trash past its two days | `^refresh` steps 1, 2 and 4 |

	Write the plan as numbered steps in this order: repair, archive, clean, validate, renew, then the sweep. For each step give what it would change, what it leaves, its effort and risk ([Practices > Maintenance > Sizing a run]), whether one agent or helpers do it and why, and what User must decide. Propose `^renew` only when the lighter steps would not be enough, and say why. A finding no command treats, such as a large file of User's own, is reported for User to decide.

6. **Show and ask.** With `check`, present the diagnosis and the plan in chat, and STOP. Otherwise write them in one Memo ([Practices > Maintenance > The report]), one decision per step, and reply in a few lines: the top findings, the steps and the link. Change nothing until User answers. The answer sets the scope: every step, some or none. None ends the run: mark the Memo done, Log the outcome, and STOP.

7. **Prepare.** Create the run folder `Maintenance/{YYYY-MM-DD} doctor/` ([Practices > Maintenance > Where a run keeps its work]) and save the measures as `health.txt` and `health.json` and the diagnosis and plan as `diagnosis.md`. Take the checkpoint.

8. **Treat.** Run the approved steps in order, each by its own command file and within the approved scope. A command run here does not ask again for what User approved and still stops for its own gates and literal confirmations. When a step fails or meets something it does not understand, keep what it did, report it, and go on with the next step that does not depend on it.

9. **Measure again.** Repeat step 2, save `health-after.txt` and `health-after.json`, and compare them with the measures of step 7.

10. **Report.** Write `account.md` in the run folder: what changed, what was kept, what was left and why, and how to undo each change. Log one Event, `Maintenance: doctor - {outcome}`. Update the Memo with the decisions made and the results, and set its Status. Reply with the outcome in a few lines, the before and after of what matters most to User, and the link to the Memo. STOP.
