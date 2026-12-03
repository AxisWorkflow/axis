# Records and WORM
> **Purpose:** Which records are write-once, and the exact line shape of each record family.


- Files in `_Axis/Tasks/` are WORM, once Task is Completed or Cancelled.
- Files in `_Axis/Logs/`, `_Axis/Teams/`, `_Axis/Messages/` and `_Axis/Jobs/` are WORM from creation. Coordination changes append accepted Messages; `_Axis/Schedules/` holds mutable current definitions backed by immutable revision Messages.
- Files in `_Axis/Snapshots/` are WORM, once saved and presented to User.
- Files in `_Axis/CX/` are WORM, once saved and presented to User.
- Files in `_Axis/Audit/` are WORM, once saved and presented to User.
- Memos, Reviews included, are editable ([Practices > Memos]); a Review is a record by its own statement, not a WORM record.
- Files in `_Axis/Supervision/` are WORM, once saved and presented to User.
- Files in `_Axis/Followups/` are mutable only while open; terminal Follow-Ups move to `_Axis/Followups/Archive/` and are WORM.
- Files in `_Axis/Reminders/` are mutable only while open; terminal Reminders move to `_Axis/Reminders/Archive/` and are WORM.
- In a write-once record, cite another record by its bare identifier and family (for example `Log 2026.05.18.22.33.24.230Z`), not by a relative link: paths change when records are archived, identifiers never do. Links are fine in editable files, which `^fix refresh` repairs.
- Exact reference correction is one narrow edit exception: follow [Practices > LinkMaintenance] for Permissions, evidence, the narrow helper and correction Log. Autonomous never asks for repair permission; Default confirms only exceptional or drastic cases; Restricted confirms every repair. The only additional exception is audited, meaning-preserving prose whitespace repair at Fault Tolerance 2 under [Practices > FaultTolerance]. Verified release adoption also permits the transaction-scoped convention repairs in [Check-Update-Handoff], including WORM filenames, wrappers and links. Preserve actual facts, authorship, event dates, failures and spending; ambiguous repairs stay unchanged. The completed adoption receipt binds exact preimages, replacements and path mappings for record checks, and the exact bytes of each reconciliation edit the update required. Outside that transaction, no other content changes. Preserve intentional quotations through exact exceptions, not rewritten history; sealed evidence, update receipts and checked Coordination history remain unchanged.
- Retain Logs and Snapshots unless User approves a `^rebase` transaction or moves inactive history through `^archive`; archived copies remain unchanged and WORM.
- Never overwrite a Review - each has its own timestamped file.
- Task Status values are: Active, Blocked, Completed, Cancelled.
- Log files: Line 1=Subject (≤ 80 chars), Line 2=blank, Line 3=`by:` author (e.g., `by: Main Agent`), Lines 4+ = body.
- Note files: Line 1=Subject (≤ 80 chars), Line 2=blank, Lines 3+ = body (≤ 250 words).
- Idea files: Line 1=Subject, Line 2=blank, then `status:` / `priority:` / `created:` / `reviewed:` fields, then body.
- Follow-Up files: Line 1=`Follow-Up: {ask}` (≤ 80 chars), Line 2=blank, then `type:` / `raised:` / `updated:` / `due:` / `blocks:` / `resolved:` / `outcome:` / `resolution-ref:` fields, then one self-contained ask paragraph.
- Reminder files: Line 1=`Reminder: {subject}` (≤ 80 chars), Line 2=blank, then `created:` / `updated:` / `due-at:` / `timezone:` / `target:` / `reopens:` / `outcome:` fields, then one standalone reminder paragraph.
- Task entries in `TASKS.md`: lowercase field keys `label:` / `status:` / `created:` / `updated:` / `completed:` / `cancelled:` / `delivers:`, one per line (YAML-parseable), then a short description and a `[Details...]` link. `updated:` is an exact UTC timestamp or the migration-only value `Unknown`; `delivers:` is `N/A` when no Deliverable applies, otherwise use the exact Deliverable name from `_Instructions/PROJECT.md`.
- Snapshot entries in `SNAPSHOTS.md`: a `## {timestamp}` heading, a < 200-word summary, and a `[Details...]` link.
- Marker files: Line 1=Subject (`Main: session`, `Auxiliary: {host}`, or `Subagent: {role}`), Line 2=blank. Main and Auxiliary Markers carry `session: {Session ID}` plus the host; Subagent Markers carry start time, return condition, and Log pointer.
- CX Report files: Line 1=`CX: {topic}`; Audit Report files: Line 1=`Audit: {topic}`; Review files: Line 1=`Review: {topic}`; Supervision files: Line 1=`Supervision: {action} - {scope}` (each ≤ 80 chars).
- Directive entries in `DIRECTIVES.md`: a `## {name}` heading with `#### Keywords` / `#### Description` / `#### Triggers` / `#### Behavior` subsections.
- At Default/Aggressive Archiving, archive eligible excess Notes after reviewing current guidance; Never reports excess without moving.
- Automatic Note archiving is purely count-based - there is no time-based expiry of Notes.
- Local archives live under `_Axis/{record-family}/Archive/`; cold storage is external with local catalogs. Legacy Archive Location remains readable. WORM bytes and original IDs remain protected.
- Only Completed or Cancelled Tasks may be archived. After verified movement, remove their active index entries and retain a family Archive pointer; archived status remains discoverable.
- Open Follow-Ups live only in `_Axis/Followups/`; terminal Follow-Ups self-archive unchanged unless Archiving Never retains them locally under `_Axis/Followups/Archive/` and are never restored.
- Open Reminders live only in `_Axis/Reminders/`; terminal Reminders self-archive unchanged unless Archiving Never retains them locally under `_Axis/Reminders/Archive/` and reopening creates a new identity.
- `_Axis/Supervision/` keeps the newest 30 active records; oldest excess records move unchanged to `_Axis/Supervision/Archive/` and remain WORM.

- Merge journals, preserved objects and retirement receipts in `_Axis/Merges/` are retained write-once history; never edit, delete or relocate them without explicit scoped authority.
- Durable update evidence in `_Axis/Updates/` is append-only; never rewrite a completed receipt or erase interrupted prefixes. It is project state, never Temp or release content.

- Split receipts and exact preimages in `_Axis/Splits/` are retained immutable history. Cosmetic repair originals and audit receipts are immutable evidence under [Practices > FaultTolerance].

A User-approved `^rebase` can retire only the exact historical objects and reference edits in its verified transaction. [Rebase procedure](../Resources/Rebase.md).
