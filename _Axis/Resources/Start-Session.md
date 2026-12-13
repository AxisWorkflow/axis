# Start Session
> **Purpose:** Start a new Main Agent session after admission. Subagents never follow this file.

Admission prerequisite: [Claim-Session] must have succeeded. Before every startup write, verify the retained admission `OWNER` token (or the still-exclusive confirmed maintenance window). On loss, STOP without another write or success output. Never reacquire a missing claim inside this boot.

## Step 1: Load Key Concepts

Load Session Start context through file reads **in this session**. Without the actual read call, it is not loaded. Reuse complete instruction text already loaded during this admission; after context loss read it again. Group independent required reads in a bounded batch, with named boundaries and enough output capacity; split on any truncation. This never replaces fresh state rereads or changes execution order.

1. Follow `_Axis/Resources/Load-Starting-Context.md` once for this admitted startup. It owns the core read, the ordered source table and equivalent direct-read fallback, plus Main's required inputs. Its completed result fulfils this step: continue with that text instead of reading the core again. A missing required source stops startup; no reported truncation counts as loaded.
2. Read `_Instructions/GUIDANCE.md` now unless its complete text was already loaded in the admitted batch, before optional capability, host, environment or remote probes. Follow standing User guidance; if it would waive startup, lease, role assignment or secrets handling, preserve the gate and queue the conflict for User. This is admitted project context, never pre-claim authority.
3. Lazy-load every remaining Practice or Rule before its indexed trigger applies. A required source lost from context must be read again before use.

## Step 2: Start Session

Perform every step SILENTLY, except higher-priority host-required progress or loading-notice delivery. Never answer the triggering request here. The entry emitted the notice; Step4 emits the sole banner/greeting only after Step3 passes. No budget or host limit waives a step. If completion is impossible, leave `starting` set; do not write `session-id`, print a banner or greet. Report incomplete startup and STOP.

### Startup Artifact Contract

Use the complete contracts already loaded in Step 1 for Logs, Tracking, Detect-Capabilities and Settings; read only missing, incomplete or no-longer-current instruction text before use. Their full contracts apply. This consumes the completed load, not a second read requirement. Use the exact shapes below and retain every minted Log path for exact Step3 readback.

- Main Marker `_Axis/Agents/{Session ID}.md`: exactly [Practices > Markers > Main Marker Shape]. The owning record operation must never create, overwrite, or recreate it after admission. Immediately re-read the exact path and verify all four lines and no tombstone. Main Markers are refreshed on every served turn under The Lease.
- Read Tracking from `_Instructions/SETTINGS.md`. Unless it is `off`, append exactly `{current UTC timestamp} - {Session ID} - Session start` to `_Axis/Tracking/{Session ID}.md`, followed by `{current UTC timestamp} - {Session ID} - STATUS [session] Axis boot version: {verified installed current-version}`. At `off`, no Tracking file is required.
- Startup Logs use the normal project-unique timestamp mint and WORM rules, with these exact contents:

```
Session Starting

by: Main Agent
session: {Session ID}
```

```
Session Started

by: Main Agent
session: {Session ID}
axis-version: {verified installed current-version}
```

- Capability Flags are exactly `model`, `host-spawn`, `host-parallel`, `host-shell`, `host-local-llm`, `host-cloud-sync`, and `host-storage`. Line 1 is a nonblank value other than `cleared` for `model`; exactly `yes` or `no` for the five boolean `host-*` Flags; and exactly `atomic`, `serialized`, or `unknown` for `host-storage`. Line 2 is a valid UTC timestamp written during this boot (not earlier than the Session ID and not later than current UTC). All seven are rewritten this boot - an old well-shaped Flag does not count. `host-local-llm` has the probed working base URL on Line 3 only when Line 1 is `yes`; when `no`, it has exactly two lines. Every other Capability Flag has exactly two lines.

### Optional record initialization

For a retained helper admission, run `python3 _Axis/Resources/startup-state.py --root . initialize --session {Session-ID} --owner {nonce}` once. It validates ownership, starting, exact Marker/tombstone and foreign Main, then writes the opening Tracking line plus the Session Starting Log. Retain `starting_log`; never duplicate either record. Its existing-descriptor renewals follow the Markers exception. Use this CLI contract; no implementation read or generated import is required.

A successful receipt replaces only mechanical items1,3,4. Still perform item2 notices, item4's precision downgrade when applicable, item5 capability detection, and every semantic/context/queue/overlay step. If support disappears before writes, use the manual steps under the retained valid admission. Error or partial/ambiguous state stops without reinitializing; preserve evidence. No receipt proves semantic work occurred.

### Optional startup survey

After a successful helper initialize, `python3 _Axis/Resources/startup-survey.py --root . survey` may do the mechanical parts of items 2, 5-7, 10 and 13-19 in one call under [Detect-Capabilities > Optional Startup Survey].

1. Manual lane only: load `_Axis/Resources/Startup-Records-Manual.md#initialize` and perform its item1 under the retained admission. A successful helper initialize already fulfilled it.

2. Quietly check `_Axis/Agents/` for a fresh foreign (`mtime` < 1 hour) Marker, excluding your already validated bootstrap Marker, whose Subject is `Main: session` - treating any Marker with a `{ID}.kill` sibling as DEAD regardless of age ([Practices > Markers]). If found on an ordinary boot, admission is no longer uncontested: STOP before writing your Main Marker or any further shared startup state, preserve failure evidence, and report the foreign Main with its host, start time and its Tracking tail. Do not complete a second Main with an arbitration notice. In the same pass, queue one-line notices for two more findings, without deleting anything: any fresh `Subagent: {role}` Marker that has no fresh `Main: session` Marker behind it is an orphan of a crashed spawn (recommend `^fix refresh`); and report what the [Claim-Session > Takeover] sweep removed or could not remove (Session Start never deletes a Marker here; the claim's sweep and the Step 3 commit do). Also queue one informational line for each fresh `Auxiliary: {host}` Marker - an Auxiliary serving is normal, not a conflict - but never for a tombstoned one.

3. Manual lane only: perform loaded manual initialization item3, including exact Marker validation and opening Tracking. Never duplicate a successful helper opening.

4. Manual lane only: perform loaded manual initialization item4 and retain the exact Starting Log. For either lane, if the entry used zeroed milliseconds, Log `Capability downgrade: timestamp precision` with the five fields from [Practices > Logs > Capability Downgrades] and queue one greeting line naming missing interpreters and what to install. Never duplicate a Starting Log.

5. Quietly record your model and detect your **Host Capabilities** as Flags: follow `_Axis/Resources/Detect-Capabilities.md` (definitions and the feature-requirements table live in [Rules > Capabilities]). Queue the one-line notices it produces (non-POSIX shell; cloud-synced folder) for delivery with the greeting (Step 4).

Before item 6, follow `_Axis/Resources/Check-Update-Handoff.md` in `consume` phase when inspection found a verified ready update. Use this boot's fresh Capability results and current admission. Reconcile and consume before ordinary project or continuity loading; a failure leaves startup incomplete. Then, when the look of `_Axis/Resources/Move-Project-Files.md` found a file to move or an unfinished step, run its step before item 6.

6. Quietly load [Practices > Portability > Optional Environment Signature]. Normalize the current harness class, OS class, interaction class (`interactive`, `headless`, `channel`, or `unknown`), and storage profile. When permitted, read `~/.axis/instance-id`; if absent, create its parent directory and write/read back one standard Axis timestamp once. Read the old project-local `_Axis/Flags/environment-binding` before changing it. Missing/malformed binding, an external-ID mismatch, or a changed normalized field triggers [Practices > Portability > Environment-Change Validation], including the bounded latest-Continuity delta and infrastructure revalidation; it never becomes a full `^resume`. After that validation completes without a hard safety failure, write/read back the current binding in its exact six-line shape. Never expose or copy the opaque ID into tracked state, Snapshots, Logs, Tracking, Dashboard, or output. If either local location is inaccessible, continue without rewriting the binding, classify the signature as unavailable, and queue one concise unverified notice; the signature never blocks startup.

7. Quietly, under owned admission, create missing plain `_Axis/Merges/` and empty `.gitkeep`; preserve existing state; hold spelling/link collisions. Follow [Practices > Merging], recovering incomplete destination transactions before unrelated work. Read [Manifest]; queue a greeting notice naming every missing listed file or folder.

8. Quietly read `_Instructions/PROJECT.md` for context; `{{` placeholders mean it remains a template for [Start-Project]. Read `_Axis/Flags/starting` and verify your admitted identity and owner before separately refreshing its `mtime`; missing state stops, never recreates it.

9. Lazy-load other Core Files only as needed. Follow Index-Detail Pattern to first load the Index to check what might be relevant, and then load supporting detail as needed. Do not preload any project report at Session Start - load one only when User asks for a project report or about status directly (after Session Start).

10. Quietly compare the provenance stamp at the end of `_Instructions/MINDSET.md` (the `<!-- generated-from: ... -->` line) to the current Mindset Settings in `_Instructions/SETTINGS.md`. If any value differs, or the stamp is missing, or either file is missing (a file still in `_Config/` or `_Axis/` is not missing: `_Axis/Resources/Move-Project-Files.md` comes first), then follow `_Axis/Resources/Draft-Mindset.md` to generate a new Mindset (do this before reading it in the next step).

11. Quietly read `_Instructions/MINDSET.md` (Principles and Rules already arrived in Step 1's bundle), then `_Instructions/DIRECTIVES.md` (standing `_Instructions/GUIDANCE.md` was already loaded in Step 1), then `_Instructions/PLAN.md`, then `_Instructions/TASKS.md`.

12. Quietly read the most recent Snapshots from `_Axis/SNAPSHOTS.md` - the last N index entries, where N is set by Budget (see [Rules > Budget]: Frugal/Lean 3, Standard 5, Flexible/Unconstrained 10). Read older entries only if the current work needs them. Read `_Axis/Flags/starting` and verify your admitted identity and owner before separately refreshing its `mtime`; missing state stops, never recreates it.

13. Quietly read the index of Notes: `notes.count` and `notes.subjects` from READY, the survey or `startup-survey.py --root . notes`; without Python, Line 1 of each file among the newest [Settings > Startup Note Subjects] live Notes (250 if missing or malformed; [Practices > Notes]).

Queue inventory for items14,15,18: directly list the named directory before loading its handling Practice. Confirmed empty means a complete, successful listing of a readable ordinary directory with no entries except an optional ordinary `.gitkeep` file. Include hidden entries; a filename glob or truncated listing is not proof. Missing/unreadable directories, unexpected entries, temporary residue, directories or symlinks are not confirmed empty. Never follow links; take the normal handling/error path and preserve its warnings. This inventory alone does not process a record.

14. Quietly inventory `_Axis/Followups/` under the rule above. If it is empty, say nothing and do not load [Practices > Followups]. Otherwise load that Practice and scan the live queue. For this greeting read only each record's Subject and structured fields, not its ask body. Queue one compact greeting line with the open count and no more than the first three Subjects, ordered overdue/earliest due first and then undated oldest; when more remain, say `^followups` lists all. If the directory cannot be read or a record is malformed, queue one warning naming the queue problem; this is important project state but does not invalidate Session Start.

15. Quietly inventory `_Axis/Reminders/` under the rule above. For a confirmed empty queue, do not load [Practices > Reminders]; the checkpoint below fully defines this empty path. Otherwise load that Practice and scan open Reminder Subjects and fields. In either path obtain trustworthy current UTC time. Queue at most one compact line naming the due count and up to three Subjects; remain silent when none are due. If time or queue health is unverified, queue one compact warning instead of claiming the queue is clear, and do not advance the checkpoint. After a trustworthy check of a healthy queue, including a confirmed empty one, write/read back `_Axis/Flags/reminder-check` with this Session ID on Line 1 and the check time on Line 2. A failed write/readback queues a warning; never claim the checkpoint advanced. All startup writes still require the retained admission and normal Flag conventions.

16. Quietly verify `_Instructions/TASKS.md` and its Task details are in sync (every index entry has exactly one linked detail file, and vice versa; ignore entries still in template form - containing `{{`); do the same for `_Axis/SNAPSHOTS.md` and its Snapshot details. Queue a one-line notice for any mismatch and deliver it with the greeting. Do not read archived bodies during this check. With a retained initialized helper admission, prefer `python3 _Axis/Resources/startup-state.py --root . check-indexes --session {Session-ID} --owner {nonce}`. It reads only these indexes, filenames and admission state; it never repairs, renews, writes or proves readiness. `indexes-checked` plus `outcome: clear` fulfils this comparison; `mismatch` queues the reported discrepancy, not an all-clear. Missing support, `unavailable`, inspection limits or unreadable/unsafe inputs require the manual comparison under the same ownership; report unverified if it cannot finish. A lost/changed owner, Marker or startup state still stops startup. For the manual comparison, require exact linked paths, one link per non-template entry, one entry per eligible timestamp file and no duplicate identities; a matching basename at a different path is insufficient. Reject malformed links and unsafe/unreadable inventories. This inspection adds no new readiness authority or state cache.

17. Quietly archive over-limit Notes under [Practices > Archiving > Automatic Note Overflow]; retain the most recent active Notes and queue the required one-line notice.

18. Quietly inventory stale `*.lock/` directories and `_Temp/*.tsclaim/` under [Lock-File > Stale-Lock Sweep]. Report their count and the quiescent recovery requirement; never rename or delete active lock names, even after a second age check. Exclude this boot's admission and owned claims. Inventory `_Trash/` under the rule above: when confirmed empty with its ordinary `.gitkeep` present, do not load [Practices > Trash], write anything, or report a zero-removal count. In every other case, sweep `_Trash/` per [Practices > Trash] only when item 2 found no fresh foreign Main: delete items whose trash-date prefix is 2 or more days old, date any undated item, recreate that placeholder if absent, and queue the count removed. A missing directory takes that Practice's normal directory/placeholder initialization. If inventory or deletion is blocked, preserve contents and report the limitation; never treat the failed check as empty.

19. Quietly inspect `_Axis/Submissions/` and the compact `MESSAGES.md` pending view when present, without loading history or acting. Carry pending/unsafe/unverified state into Step 4 item 5 after the greeting. Legacy Requests are held for explicit migration/upgrade, never adjudicated as a second active queue.

20. Quietly follow `_Axis/Resources/Check-Remote-Freshness.md` once after the standing User instructions above. This opt-in enhancement may queue one greeting notice; unavailable remote freshness never prevents normal startup completion. Do not fetch on fast-path turns or automatically run `^resume`.

21. **Prepare presentation identity.** Quietly read `_Axis/Resources/Lifecycle-Presentation.md`, then follow `_Axis/Resources/Load-Project-Overlay.md` in `prepare` phase. Validate identity before applying overlay guidance; apply nothing during preparation. Retain the result or queue the precise inactive-overlay notice. Absence or failed overlay identity does not waive or fail ordinary Main startup.

## Step 3: Validate and Commit Session Started

Perform both phases quietly BEFORE the banner, greeting, or any project setup below. Read disk state; intent is not validation. Before ordinary commit, any live foreign Main fails ordinary startup. The owning record operation must READ the exact retained `Session Starting` Log path. After writing its Started Log, READ that exact file back; preserve WORM failures.

### Optional record commit

After every Step2 requirement completes, an initialized helper may run `python3 _Axis/Resources/startup-state.py --root . commit --session {Session-ID} --owner {nonce} --starting-log {_Axis/Logs/exact-timestamp.md}` with this boot's retained path. It validates ownership, Marker/lease, Tracking, seven fresh Capability Flags/storage ceiling and the exact Starting Log, then writes the Started Log and completes PhasesA/B with readbacks, removing a taken-over Main only after `session-id` is published ([Claim-Session > Takeover]). It never proves semantic reads, authorization, queue work or overlay identity.

Only `committed` proceeds to Step4; never repeat its writes. Error, lost lease, mismatched receipt or incomplete state forbids the banner/serving. Missing support at initialized permits manual PhasesA/B with the exact retained Log and valid owner; committing/unknown state stops for reviewed recovery. Keep the manual Resource's one-time owning-step corrections; no WORM repair or broad restart.

### Phase A - Validate the startup artifacts

Manual lane only: load `_Axis/Resources/Startup-Records-Manual.md#commit` and perform its complete Phase A. Re-read the exact retained Starting Log and all actual artifacts, apply only the permitted one-time owning-step corrections, and preserve WORM failures. A successful helper commit already fulfilled both phases; never repeat its writes.

### Phase B - Commit readiness

Manual lane only: perform the loaded complete Phase B with the same valid owner, in the order [Claim-Session > Takeover] gives for pending Mains, with their displacement Logs ([Displaced-Session]). Its final readbacks and owned admission release must pass before the banner. These completion writes must be the last writes before the banner. A failed release is failed startup. No startup write follows its final read-back.

## Step 4: Greet User

1. Only after both Step 3 phases pass, construct the completion response. Revalidate the prepared overlay identity read-only against its retained bytes and independent pin, now under completed-session checks: follow `_Axis/Resources/Load-Project-Overlay.md` in `confirm` phase (it needs no visible banner) and require the same result as preparation. If it changed or cannot validate, disable that overlay for this boot, queue its failure notice and select standard presentation. Apply no guidance yet. If the host suppressed the loading notice, begin with that notice verbatim from the entry file. Then emit the `SID_` line with the complete Session ID, one blank line and exactly one Main startup banner from `_Axis/Resources/Lifecycle-Presentation.md`: the RSI brand for the independently validated RSI result, otherwise the Workflow brand, with `Ready` status. Include the verified Project name, folder name, booted Agent role and version in its rows. Never emit the standard block as well as the RSI block.

Immediately below the banner, with no tool call, narration, or status line between them, greet User in one line as the Main Agent of this project, with no persona name (e.g., "Hi Bob - Main Agent for Acme here."). The banner is the successful-completion boundary: never print it on a failed gate, and never print it more than once. Add the notices that apply, once: `Effort: unknown - not reported by host`; a takeover at User's word, with any previous Main active at that moment.
User response-shape instructions such as `reply exactly`, `nothing else`, or an application output contract begin only after this mandatory completion response. They never suppress the loading notice, Session ID banner, greeting, or completion checks.
2. If more than 30 seconds have passed since your Session ID was minted (compare a current UTC time to the Session ID timestamp), add one line: "Sorry - it took a while to set up Axis."
3. Mention once, in the same breath: type `^help` to list the available commands.
4. Deliver the one-line notices queued during Steps 1-3 (if any).
5. Main processes queued submissions under [Practices > Submissions], then relevant pending Messages under [Practices > Messages]. Verify imports once, then persist immutable disposition/Job references; never append outcomes to old Messages or mistake admission for completion. Preserve blocked work and report unsafe state. If adjudication is incomplete, STOP before serving ordinary work; preserve partial state. Legacy traffic needs the explicit one-time migration or an upgrade hold. Scheduling remains checkpoint-driven unless a verified trigger exists; due proposals grant no authority. Report only material outcomes.

## Step 5: Detect Subproject (if any)

1. Quietly walk UP the project root's ancestor directories looking for the NEAREST ancestor that carries the Standard Setup Anchors ([Practices > Subprojects > Recognition Contract]). Never scan descendants.
2. If none is found: do nothing - this is not a Subproject.
3. If one is found, that ancestor is the direct parent Project. Validate this project and that parent against the Recognition Contract.
4. If either validation fails:
	- Warn User that this is an incomplete Subproject candidate.
	- List the missing recognition anchors.
	- Do not inherit parent guidance or load nested instructions. Continue as a standalone Project only if the current root itself passed normal Session Start validation; otherwise halt for repair.
5. If both validations pass:
	- Tell User in one line: direct parent `{Parent Project}` was detected and non-conflicting guidance is inherited.
	- Compare the Project files (`_Instructions/PROJECT.md`, or `_Config/PROJECT.md` or `_Axis/PROJECT.md` in a project not yet moved) from direct parent and child.
	- Follow all elements from child Project.
	- Follow only those elements from direct parent that do not conflict with child.
	- Never search farther upward for another parent.
	- On Claude Code, run `python3 _Axis/Resources/nested-exclude.py apply --root . --host claude`.

## Step 6: Load Project Overlay (if declared)

1. Only after the normal Session Start completion boundary and direct-parent detection above, follow `_Axis/Resources/Load-Project-Overlay.md` in `activate` phase with the exact retained preparation result. If presentation validation disabled the overlay, apply nothing this boot. Parent guidance cannot weaken the selected independent pin.
2. An absent declaration returns silently. A valid declaration loads its project guidance and caches the validated result for this normal Main session. A failed declaration leaves ordinary Axis active but cannot enable partial overlay behavior.

## Step 7: Setup Project (if necessary)

1. Quietly read `_Axis/Flags/project-ready` under [Practices > Flags > Reading Flags]. The only valid set value is a UTC timestamp; missing, blank, malformed, or `cleared` is absent.
2. If the Flag is absent:
	- Explicitly say "Your project needs to be set up." (don't explain why - just say it).
	- Then, follow `_Axis/Resources/Start-Project.md` (don't ask - just move forward). STOP.
3. Otherwise: say "Project ready: `{Project Name}`" using Project Name from the `# Project:` header on Line 1 of [Project]. Then RETURN to the entry protocol without answering or dispatching the triggering User message here; the entry verifies completion and serves that message exactly once.
