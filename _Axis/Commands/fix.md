# ^fix
> **Purpose:** Diagnose project health and carry out approved fixes, or focus on record repair, project refresh, rule review, or instruction cleanup.

## Choose the scope

| Invocation | Start here |
| --- | --- |
| `^fix` | Diagnosis. Measure health, explain findings, propose treatment, then carry out the steps the User selects. |
| `^fix check` | Diagnosis through the findings and plan. Show both in chat. |
| `^fix repair [area ...] [check]` | Record repair. Choose among `names`, `indexes`, `links`, `followups`, `reminders`, `instructions`, `wiki`, and `strays`. Omit areas to select all. |
| `^fix refresh` | Project refresh. Run the full sweep and reconciliation. Takes no arguments. |
| `^fix validate [scope]` | Rule review. Select a file, a file and section, `settings`, `directives`, `tasks`, `holds`, or `check`. |
| `^fix clean [scope]` | Instruction cleanup. Select a file, a file and section, or `check`. |

A repair area may come first. For example, `^fix links indexes check` previews those two areas. Match the mode or area without regard to case and preserve the spelling of file and section arguments. In rule review and instruction cleanup, `check` is a standalone whole-scope preview. An unknown mode, invalid scope, or extra argument ends dispatch before work begins. Show the matching syntax. Clarify an ambiguous file or section.

## Running the command

Apply the selected mode’s role gate before the ordinary Command checkpoint. Main can run any mode. Auxiliary may diagnose and propose, or perform the read-only finding step of record repair, within its role. Route work requiring Main through the role’s normal handoff. Other roles remain bounded by their own authority. Run the Command checkpoint once per invocation.

Follow [Practices > Maintenance] for shared maintenance rules. Start directly at the selected section. In Diagnosis, carry out only the approved treatments. A reference to a step in another section invokes only that step. A treatment returns to Diagnosis when it finishes. Its findings, decisions, evidence and rollback go into the same run account and Memo. Produce one final maintenance Log. When a mode runs directly, it owns its report. In a preview, show findings in chat; keep diagnostic measurements in permitted scratch space and omit installation, project checkpoints and final maintenance records.

## Diagnosis

1. Read [Practices > Maintenance]; its rules bind every step. Main runs this command. An Auxiliary Agent runs steps 2 to 5 only and sends the diagnosis and plan to Main by Message; a helper does only the part its contract names.

2. **Measure.** Run `python3 _Axis/Resources/project-health.py --root .` for the plain summary and again with `--format json` for the data; keep both in `_Temp/maintenance/`. Without Python, take the same measures by hand and mark each one you could not take as not measured:
	- a. What an agent reads at start: the sizes of `AGENTS.md`, `_Axis/Resources/Load-Starting-Context.md`, `_Axis/Resources/Starting-Context.md` and `_Axis/Roles/Main.md`; of `GUIDANCE.md`, `PROJECT.md`, `MINDSET.md`, `DIRECTIVES.md`, `PLAN.md` and `TASKS.md` in `_Instructions/`; of `_Axis/SNAPSHOTS.md` and the newest live Note subjects under [Settings > Startup Note Subjects]; and of every file the Guidance or the project overlay tells an agent to read at start.
	- b. The size of each file in `_Instructions/`, and how many record identifiers (`yyyy.mm.dd.hh.mm.ss.xxxZ`) and dates each one carries.
	- c. For each record family under `_Axis/`: the live records, those in the archive folder ([Settings > Archive Location]) when it is reachable, and the live ones older than 90 days (a record's name is its creation time). Live and archived Memos with their Status.
	- d. In `_Instructions/TASKS.md`: open Tasks (Active, Blocked) by the age of `created:`; Active Tasks not updated in 7 days and Blocked ones in 14; Completed and Cancelled entries still listed; entries without a detail file, and detail files in `_Axis/Tasks/` without an entry. Look for a detail by the lookup ([Practices > References > Finding a file]) before calling it missing.
	- e. Finished work not put away: Follow-Ups and Reminders in their live folders whose `outcome:` is not `N/A`; Ideas with `status: closed`; Memos with Status `done` or `superseded`; live Notes over [Settings > Max Notes]; Supervision records over 30; Snapshot index entries beyond the newest ten.
	- f. Files over 1 MiB outside `_Temp/`, `_Trash/`, `.git` and Axis's own files; the size of `_Temp/` and `_Trash/`; the items in `_Trash/` past their two days.
	- g. The archive folder: [Settings > Archiving]; [Settings > Archive Location] as inside or outside the project, reachable or not, and its file count (`python3 _Axis/Resources/archive.py --root . state`); whether an older archive layout waits for its migration.
	- h. Stray files in record folders: system files such as `.DS_Store`, names that are not record names, folders that do not belong.

3. **Check.** Run the checks of `^audit maintenance` read-only, without its step 20: no Audit report is written, and this run's report carries the findings.

4. **Diagnose.** Turn the measures and checks into a diagnosis User can read in two minutes:
	- a. Lead with the three findings that cost User most. For each, say what it is, what it costs (slower and costlier starts, agents following stale rules, records that are hard to find, disk space, risk of losing work) and how soon it matters: now, soon, or when convenient.
	- b. Group the rest under: What agents read at start; The Instructions; Records; Finished work not put away; Links and names; Disk; Stray files. Round the numbers.
	- c. Say in one line what is healthy.

5. **Propose a treatment.** Map each finding to the command that treats it:

	| Finding | Treatment |
	| --- | --- |
	| Broken links, malformed record names, Task list and detail files out of step, finished Follow-Ups or Reminders in their live folders, malformed entries in the Instructions, Wiki health, stray files | `^fix repair` |
	| Old records live, finished Tasks still listed, done Memos, closed Ideas, Notes or Supervision records over their limits, a long Snapshot index, an older archive layout | `^archive` |
	| Record identifiers, dates and the stories of decisions in the Instructions; long Instructions files | `^fix clean` |
	| Many open or stale Tasks; rules at cross purposes; Settings or Directives no longer needed; holds with no condition for lifting them | `^fix validate` |
	| What agents read at start stays heavy after the steps above, or User says the Instructions no longer describe the project | `^renew` |
	| Old session markers and activity files, scratch, trash past its two days | `^fix refresh` steps 1, 2 and 4 |

	Write the plan as numbered steps in this order: repair, archive, clean, validate, renew, then the sweep. For each step give what it would change, what it leaves, its effort and risk ([Practices > Maintenance > Sizing a run]), whether one agent or helpers do it and why, and what User must decide. Propose `^renew` only when the lighter steps would not be enough, and say why. A finding no command treats, such as a large file of User's own, is reported for User to decide.

6. **Show and ask.** With `check`, present the diagnosis and the plan in chat, and STOP. Otherwise write them in one Memo ([Practices > Maintenance > The report]), one decision per step, and reply in a few lines: the top findings, the steps and the link. Change nothing until User answers. The answer sets the scope: every step, some or none. None ends the run: mark the Memo done, Log the outcome, and STOP.

7. **Prepare.** Create the run folder `Maintenance/{YYYY-MM-DD} fix/` ([Practices > Maintenance > Where a run keeps its work]) and save the measures as `health.txt` and `health.json` and the diagnosis and plan as `diagnosis.md`. Take the checkpoint.

8. **Treat.** Run the approved steps in order. Use Record repair, Instruction cleanup and Rule review below for those treatments. For the sweep, use only Project refresh steps 1, 2 and 4. Use the existing archive or renewal command only when that treatment was approved. A command run here does not ask again for what User approved and still stops for its own gates and literal confirmations. When a step fails or meets something it does not understand, keep what it did, report it, and go on with the next step that does not depend on it.

9. **Measure again.** Repeat step 2, save `health-after.txt` and `health-after.json`, and compare them with the measures of step 7.

10. **Report.** Write `account.md` in the run folder: what changed, what was kept, what was left and why, and how to undo each change. Log one Event, `Maintenance: fix - {outcome}`. Update the Memo with the decisions made and the results, and set its Status. Reply with the outcome in a few lines, the before and after of what matters most to User, and the link to the Memo. STOP.

## Record repair

1. Read [Practices > Maintenance]; its rules bind every step. Main runs this mode. Auxiliary runs step 2 read-only and reports what it found. Other roles follow their own authority.

2. **Find.** Run each selected area's existing check, read-only. Each area is mended by the procedure named here:

	| Area | What it covers | Check and repair procedure |
	| --- | --- | --- |
	| `names` | Malformed and duplicate record names | Project refresh step 5, items a to g |
	| `indexes` | The Task list and the Snapshot index against their detail files | Project refresh step 6, first paragraph. An entry whose detail is archived is removed, as `^archive` does, when the record is finished; otherwise it is reported. An entry with no detail anywhere and a detail with no entry are reported, never invented or deleted. |
	| `links` | Broken Markdown links | `python3 _Axis/Resources/record-check.py links`, mended under [Practices > LinkMaintenance]: after the checkpoint, `python3 _Axis/Resources/record-check.py repair-links --all` repairs every link whose target is certain, with the commit gate's bounds, prints each repair and counts what is left; without Python, the bounded manual review of Project refresh step 6 |
	| `followups` | Finished Follow-Ups left in the live folder | Project refresh step 7 |
	| `reminders` | Finished Reminders left in the live folder | Project refresh step 8 |
	| `instructions` | The form of the entries in `_Instructions/` | Below |
	| `wiki` | The Wiki, only when it is in use | `^wiki lint`, `_Axis/Commands/wiki.md` section 6 |
	| `strays` | System files, unknown files and folders in record folders | The strays list of `_Axis/Resources/project-health.py`, or by hand as Diagnosis step 2h; reported only |

	**The form of the Instructions' entries.** Check each entry against its Practice and mend its form only: Task entries against the field keys, order and `[Details...]` link of [Practices > Tasks]; Initiative sections and their Task links against [Practices > Initiatives], as Project refresh step 10 checks them; Directives against the Keywords, Description, Triggers and Behavior headings of [Practices > Directives]; each Setting against its single `**Value:**` line ([Practices > Settings]); the Mindset's provenance stamp as Project refresh step 11 checks it. A form repair keeps every value, status and sentence. A value that is missing or unreadable is reported, never guessed.

3. **Show.** List for each area what was found, each change as old and new, and what is left and why: an ambiguous target, a link in a write-once record (it stays as written), a decision for User. With `check`, STOP here.

4. **Approve.** User approves every area, some or none. Within that scope [Rules > Permissions] decides which repairs still need a confirmation. During Diagnosis, its approval is this approval.

5. **Repair.** Follow this order, each area by its procedure: names, indexes, links, followups, reminders, instructions, wiki. Take the checkpoint before the first rename or rewrite. Report each stray by path and kind and leave it where it is; what happens to it is User's decision.

6. **Verify.** Run the checks of step 2 again for the repaired areas. Count repaired, left and not checked separately.

7. **Report.** Log one Event, `Maintenance: fix repair - {outcome}`, with the counts for each area, every old-to-new name, what was left and why, and the rollback. During Diagnosis, add this to the run folder's account instead. Reply in a few lines. STOP.

## Project refresh

1. Main Agent only. Inventory stale `*.lock/` directories and `_Temp/*.tsclaim/` under [Lock-File > Stale-Lock Sweep]. Report them; never age-delete or rename a candidate during an ordinary refresh. Reclaim only during the separately established [Lock-File > Quiescent Recovery] window. Then sweep `_Trash/` per [Practices > Trash]: delete items whose trash-date prefix is 2 or more days old, date any undated item, recreate `.gitkeep` if absent, and list what was removed in the final report; if the host blocks the deletion, count the contents and remind User to empty `_Trash/`. In the same pass, sweep `_Axis/Tracking/`: delete tracking files older than 7 days (telemetry, not evidence - no per-item approval; see [Practices > Tracking]), recreate `.gitkeep` if absent, and note the count in the final report. Also delete silently each `.kill` tombstone in `_Axis/Agents/` whose `mtime` is over 1 hour and whose Marker `{ID}.md` is absent - see [Practices > Markers > The Lease]; step 2 handles a tombstone whose Marker is present.

2. Check `_Axis/Agents/` for Markers older than 24 hours (a Marker between 1 and 24 hours old may belong to an idle session that will resume; report it, do not delete it): delete each under [Rules > Permissions] (`Restricted` offers each first) and report it (see [Practices > Markers]). In the same pass, treat the same way any Marker that has a `{ID}.kill` sibling REGARDLESS of age - that session is already stopped, and on a delete-blocked surface the killer could not remove it, so it lingers reading as live. Delete the Marker first; once it is verified absent, delete its tombstone too if the tombstone's `mtime` is over 1 hour, else leave the tombstone for a later refresh. Where the Marker's deletion is declined or fails, keep the tombstone.

   When clearing a stale foreign Main Marker, record displacement intent and verified removal under [Displaced-Session], including its exact ID, host, measured idle time and authorization basis. An idle persistent conversation may still be open; never infer that its host ended.

3. Apply bounded active-record overflow. If live Notes exceed [Settings > Max Notes], follow [Practices > Archiving > Automatic Note Overflow]. If `_Axis/Supervision/` contains more than 30 records, archive the oldest excess unchanged under [Practices > Archiving > Automatic Supervision Overflow] until 30 remain. Report both counts separately.

4. First enumerate protected recovery via `python3 _Axis/Resources/archive.py --root . protected` or read the exact pending update/merge pointers. Exclude every unfinished recovery directory regardless of age or Archiving level. Resume lifecycle validation rather than deleting it. Clear the remaining `_Temp/` - exclude timestamp claims unless Quiescent Recovery is established, keep the newest fourteen day files in `_Temp/status/brief/` (`status.py --view prune` deletes the rest, never through a link; [Practices > Status > Daily brief]), and never silently: list every file and why it is regenerable or already preserved, then delete under [Rules > Permissions]: files verifiably regenerable or preserved elsewhere proceed at `Default`; anything of uncertain value is confirmed except under a clear `Autonomous` judgment with a rollback. Anything User might ever ask for again belongs in a Project Subfolder - offer to move it instead of deleting.

5. Repair malformed record names. Scan the canonical Index-Detail directories (`_Axis/Agents/`, `_Axis/Audit/`, `_Axis/CX/`, `_Axis/Followups/`, `_Axis/Ideas/`, `_Axis/Logs/`, `_Axis/Notes/`, `_Axis/Reminders/`, `_Axis/Snapshots/`, `_Axis/Reviews/`, `_Axis/Supervision/`, `_Axis/Tasks/`, `_Axis/Teams/`, `_Axis/Messages/`, `_Axis/Jobs/`, `_Axis/Schedules/`) for any file whose name is not exactly `{yyyy.mm.dd.hh.mm.ss.xxxZ}.md` (ignore `.gitkeep` and non-record temporary siblings). Do this BEFORE the sync check below - malformed names produce spurious mismatches there. Renaming a record to the convention repairs its identity; it does not edit its content, so it does not violate WORM.
	- a. Derive the corrected name from what the old one already carries, never by inventing a time: seconds present but no milliseconds or `Z` (`...ss.md`) takes `.000Z`; milliseconds present but no `Z` (`...ss.xxx.md`) takes `Z`; another date format that still carries a full date and time is rewritten into the Axis form; a name carrying no recoverable time at all falls back to the file's `mtime`. If even that is unusable, ask User rather than guessing.
	- b. If the corrected name already exists, increment the milliseconds and retry, per [Rules > Timestamps].
	- c. Skip live Markers. A `Main: session` Marker in `_Axis/Agents/` with `mtime` under 1 hour and NO `.kill` sibling is named with its Session ID and cross-referenced by `_Axis/Flags/session-id` - renaming it breaks session identity. A malformed Marker that is already stale gets deleted by step 2 instead and is never archived.
	- d. Present the full list first - old name, new name, and which rule produced it - and rename under [Rules > Permissions] (a mechanical rename derived by rule a proceeds at `Default`; an ambiguous one is confirmed). Where the project uses git, rename with `git mv` so history follows the file.
	- e. Relink references in files you may edit, including the `[Details...]` link in `_Instructions/TASKS.md` or `_Axis/SNAPSHOTS.md`, under [Practices > LinkMaintenance]; a write-once record keeps its links as written. Record the old-to-new mapping in this refresh's Event.
	- f. Repair duplicate identifiers the same way: when one timestamp names two records across the canonical directories and timestamp-prefixed Memos in `_Memos/`, in the project and the archive folder combined (Subprojects excluded), keep the older or index-linked record under the contested name and rename the other by incrementing its milliseconds to the first free value per [Practices > Timestamps]. For a Memo, preserve its subject suffix and obtain User approval under [Practices > Memos] before renaming. Present the list, rename under [Rules > Permissions], and relink per item e. Renaming repairs identity, not content, so it does not violate WORM.
	- g. After approved repairs, re-run [Practices > Archiving > Automatic Supervision Overflow] if newly valid Supervision filenames leave more than 30 active records.

6. Verify that `_Instructions/TASKS.md` and the Task details, and `_Axis/SNAPSHOTS.md` and the Snapshot details, are in sync (ignore entries in template form); report any mismatch. A record is in one place, the project or the archive folder: the same bytes in both are an interrupted move, which the next archive round tidies; different bytes in both are reported. Then run `python3 _Axis/Resources/record-check.py links` and report its count of broken links; without Python, review the links of the files changed since the last refresh by hand and mark the rest unchecked.
	- Repair a broken link at once under [Practices > LinkMaintenance] in a file you may edit when its target is certain; never edit a write-once record to fix a link, nor quoted history or protected content. Report each repair and the rest without guessing a replacement. Broken links never stop the refresh.
	- When an exact-root Git repository exists, run `record-check.py names` and `write-once` without changing the real index: use a disposable alternate Git index initialized from `HEAD` holding the eligible working changes under the same eligible-path and Secrets rules; never stage excluded or child content. Report each refusal as `checkpoint blocked`, naming its check and paths, and keep findings already in `HEAD` apart from new ones; report the broken-link count of `links --staged` as information. With unavailable Git/Python, report checkpoint assessment unverified.

7. Validate Follow-Ups under [Practices > Followups]. Finish a crash-left or pending-archive move only when a live record is already validly terminal: archive it unchanged (`python3 _Axis/Resources/archive.py --root . move --path {path}`) and report it. While the archive folder is not reachable, leave it live and report the pending count. Never invent an answer, outcome, or resolution reference. Surface malformed records, dangling `blocks:` targets, duplicate open asks, and open records found in the archive folder. Do not auto-correct their meaning; recommend `^followups` for User-directed resolution.

8. Validate Reminders under [Practices > Reminders]. Finish a crash-left or pending-archive move only when a live record is already validly terminal; while the archive folder is not reachable, leave it live and report the pending count. Close an open Reminder only when its exact target is deterministically terminal; update a target only when the lookup ([Practices > References > Finding a file]) finds it. Surface malformed fields, duplicate intent, dangling or ambiguous targets, untrusted time, and open records in the archive folder. Never invent an outcome or time; recommend `^reminders` for semantic decisions.

9. Validate `_Axis/ENVIRONMENT.md` mechanically under [Practices > Portability > Infrastructure Inventory]: exact columns, Kind/Need domains, fixed non-executable Safe Revalidation token, safe fallback/reference, and no current-health or secret/host-binding data. Do not probe infrastructure, read Secrets, or mutate declarations here. Surface malformed or missing declarations and bounded undeclared-signal counts; propose exact rows but apply them only with User approval.

10. If the Plan or Tasks use Initiatives, check the referenced sections and reciprocal membership under [Practices > Initiatives]; report missing/duplicate keys, contradictory outcomes or phases, and orphaned Task links. Do not invent membership. Then realign Plan and Tasks - they drift apart silently, and nothing else checks. Skip quietly if `_Instructions/PLAN.md` is still in template form (contains `{{`). Otherwise compare the `## Execution Path` stages against Active and Blocked Tasks and report three things: stages carrying no Task, Tasks that map to no stage, and stages whose work is finished while their Tasks stay open. Propose one specific fix per finding (a Task to add, a Task to cancel, a stage or finished Initiative to close) and apply each under [Rules > Permissions] - `Default` and `Autonomous` apply a fix the records show plainly (a finished stage or Initiative, a Task already superseded) and confirm one that chooses new direction; recommend `^plan` when the Plan itself no longer describes the work.

11. Refresh the Mindset. Compare the provenance stamp at the end of `_Instructions/MINDSET.md` to the Mindset Settings in `_Instructions/SETTINGS.md`; on any mismatch, or a missing stamp, regenerate per [Draft-Mindset] and tell User which Settings moved.

12. Surface stale work from each Task's durable `updated:` field, never detail-file `mtime`. Flag Active Tasks older than 7 days, Blocked Tasks carrying no stated reason or blocked more than 14 days, and `updated: Unknown` for review. For a Blocked Task awaiting a specific User action, create or reuse a Follow-Up only after User confirms the ask. Ask User whether each is still live, then update (advancing `updated:`), cancel, or leave it per their answer; at `Default` and `Autonomous`, close a Task yourself when its own records prove it finished or superseded, and report it.

13. File the project's `_Inbox/`: run `^inbox` ([Practices > Inbox]) so new arrivals reach their homes, including `_Wiki/_Inbox/`, before the Wiki check. Then archive finished Memos under [Practices > Memos] > Archiving and report what moved in one line.

14. Refresh the Wiki, only if the Wiki is in use. Diff `_Axis/Wiki/Input-Index.md` against a live listing of `_Wiki/_Inbox/` and report any source that has never been ingested (recommend `^wiki`). Then run the quick health check per [Practices > Wiki > Review], or suggest `^wiki lint` for the full pass.

15. Surface what is overdue - recommend, do not run: an active Note older than 30 days (`^notes`); Ideas never reviewed or last reviewed over 30 days ago (`^ideas`); an overdue open Follow-Up (`^followups`); a due or unhealthy Reminder (`^reminders`); no project report in the last 7 days ([Practices > Memos > Project report]); no Snapshot in the last 48 hours (`^save`); `_Instructions/PROJECT.md` still carrying `{{` placeholders, meaning setup never finished.

16. Run one [Practices > Archiving] round at the saved Archiving level, as `^archive` steps 2 to 4 and 6 to 8 do, including its migration of an older archive layout; do not ask for families or a folder again. Include missed eligible Team and Individual Message closures under [Practices > Messages]. When the archive folder is not reachable, nothing moves; say so in one line.

17. Report what was swept, deleted, archived, regenerated, realigned, and flagged, then Log one Event for the refresh (include any old-to-new filename mapping from item 5); when Diagnosis selects sweep steps, add the report to its run folder instead ([Practices > Maintenance > The report]). STOP.

## Rule review

1. Main Agent only. Load [Practices > Maintenance] and [Practices > Renewal]. Read the scope from the additional text:
	- none: every file of `_Instructions/` and every file they tell Main to read and follow;
	- a file, or a file and section: only that;
	- `settings`, `directives`, `tasks` or `holds`: that kind, across the Instructions;
	- `check`: steps 2 to 6, shown in the reply; nothing is written.

2. Size the run ([Practices > Maintenance > Sizing a run]) and say whether one agent or a Team does it, and why. A Team takes the seats Keeper, Challenger, Progress and Plain reader ([Practices > Renewal > One agent or a Team]); every seat reads the whole scope and writes its opening note before it reads a peer's.

3. Make the inventory: every rule; every Setting whose value differs from the Axis default; every Directive; every open Task; every hold, parked item, open decision and review condition; each with its place (file and section). Read the previous run's `validate.md` under `Maintenance/`: an item User rejected there comes back only with new evidence.

4. Gather the evidence, read-only:
	- a. Compare the rules subject by subject across files (money, publication, checks and tests, when to ask User, records, schedules, hosts): contradictions and cross purposes, and where a file says which one wins.
	- b. Resolve every file, section, Setting, command, role and Task a rule names. A command counts only when its file exists and something dispatches it: `_Axis/Commands/`, or an exact mapping in a loaded project overlay.
	- c. For each rule tied to a situation, release, date or feature, check the Plan, Tasks, Changelog and Logs: is the situation over?
	- d. For each Setting, find what reads it. For each Directive, find Logs that show it fired and any rule that overrides it. For each open Task, check whether it is done, superseded, duplicated or waiting on something that is gone, and whether the Plan and the Task list agree.
	- e. Read the Logs, Memos and Follow-Ups since the last rule review (including a review before command consolidation), or of the last 30 days: waits, questions to User, refusals, failed checks and recorded exceptions that trace to a rule.
	- f. Check that every hold, parked item and open decision has an observable condition for reopening, and whether each review condition is met.
	- g. Find the origin of each candidate ([Practices > Renewal > Questioning a rule]).
	Without Python or a search tool, read the files in scope and the newest records by hand, and say which checks were not made.

5. Judge each candidate under [Practices > Renewal > Questioning a rule]: name its kind of evidence, drop it when there is none, name the counter-case, and give one recommendation. A change carries its exact new text; a change to `GUIDANCE.md` is marked as a change to User's own file.

6. Rank strongest first, at most twelve items, the rest under Details. On a Team, the chair merges the seats' notes, keeps each dissent with its seat, and ranks.

7. Give User the list in a few lines in the reply and write the Memo ([Practices > Maintenance > The report]): for each item the rule in its own words, where it is, why it may no longer fit, its origin, the recommendation and the four boxes. Write `validate.md`, the full list with its evidence, in the run folder.

8. Apply only what User decided, each through its own procedure, after the checkpoint ([Practices > Maintenance] rule 2):
	- a rule changed or retired in an instruction file, the retired text added to `removed.md`;
	- a rule parked: its `Review when:` line added;
	- a Setting under [Practices > Settings], and the Mindset regenerated when a Mindset Setting moved;
	- a Directive under [Practices > Directives], with the omit line when a default Directive is removed;
	- a Task changed or cancelled under [Practices > Tasks];
	- `GUIDANCE.md` only with its exact approved text.
	An item rejected or left open changes nothing; record User's answer and reason in `validate.md`.

9. Write `account.md` and report in one Log ([Practices > Maintenance > The report]): what changed and how to undo it, the items left open, and the review conditions to watch next. STOP.

## Instruction cleanup

1. Main Agent only. Load [Practices > Maintenance] and [Practices > Renewal]. Read the scope from the additional text:
	- none: every file of `_Instructions/` within [Practices > Renewal > Instruction text];
	- a file, or a file and section: only that;
	- a project file outside `_Instructions/` that agents are told to read and follow, such as a project's own practice: only that file;
	- `check`: steps 2 to 6 for the whole scope, shown in the reply; nothing is written.
	Refuse Axis's own files under `_Axis/`, records, Memos, the Wiki and anything outside the project; say why and name what can be cleaned.

2. Measure each file in scope: bytes and words (`wc -c`, `wc -w`, or the size a file browser shows), and the total an agent reads at start. `_Axis/Resources/project-health.py`, when present, reports the same.

3. Go through each file sentence by sentence under [Practices > Renewal > What to cut and what to keep]: cut (with its kind), keep, or shorten where the shorter words mean the same. Before cutting or rewording a sentence, search scripts, Schedules and tests for a distinctive fragment of it (`grep -rF`); wording that something reads stays. Without a search tool, keep such wording and say the search was not made.

4. Write the clean draft of each file into the run folder ([Practices > Maintenance > Where a run keeps its work]) under its own file name; never edit the live file. Keep its title, Purpose line, headings and order, except a heading left with nothing under it.

5. Write `removed.md` ([Practices > Renewal > Tracing a rule]) and `rules.md`: every rule of the original, one line each, with the place in the draft that carries it. Two copies merged into one are named as such. A rule with no place in the draft is restored before the draft is shown.

6. List, without changing them: sentences that cannot be shortened without changing their meaning, contradictions and rules that look spent or blocking (for `^fix validate`), and broken references (for `^fix repair`).

7. Show User, for each file: the size before and after and the share removed; the kinds removed, with counts; two or three before-and-after pairs that show the typical cut; the lists from step 6; links to the drafts, `removed.md` and `rules.md`. Ask for the scope: all, some files or sections, or none. For `GUIDANCE.md`, show its complete new text and ask separately; the approval covers exactly that text.

8. Install what User approved. Take the checkpoint ([Practices > Maintenance] rule 2). Re-read each live file; if it changed after its draft was made, redraft it from the current text and show it again. Replace each approved file with its draft. A file not approved stays as it is; its draft stays in the run folder.

9. Write `account.md` and report in one Log ([Practices > Maintenance > The report]): files changed, sizes before and after, the checkpoint that undoes it, where `removed.md` is, and what was listed for `^fix validate` and `^fix repair`, with the command to run next. STOP.
