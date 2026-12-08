# Archiving
> **Purpose:** Put finished material where ordinary work does not read it, keep a catalog of what went where, read it in place when a task needs it, and bring an item back on User's word.

## The model

| | The Archive | Cold storage |
| --- | --- | --- |
| Where | Inside the project: each family's own `Archive/` folder, such as `_Axis/Logs/Archive/`, `_Axis/Tasks/Archive/` and `_Memos/Archive/` | Outside the project folder and its Git repository: one folder User chooses, on another drive or in a cloud folder, which need not always be connected |
| What goes there | Finished records, once old enough under the Archiving level or a rule User approves | Archived records once older still, and bulky diagnostics from closed work |
| Its catalog | The folder listing: file names are identities, first lines are subjects | One card per bundle in `_Axis/ColdStorage/`, listing each file with its identity, size, checksum and subject; each family's `Archive/COLD.md` names the bundles that hold its records |
| What it saves | Agent context and live listings; the project and its Git history keep their size | The bytes leave the project folder; Git history keeps what was committed earlier |

- **Live to the Archive.** `^archive` moves finished records by the Archiving level, or for one round by a rule User approves: closed before a date, certain families, not named by the Instructions. Closed Follow-Ups and Reminders move when they close. For retired Notes follow [Practices > Notes > Retiring a Note]. Notes and Supervision records also move on overflow.
- **Archive to cold storage.** Once User has chosen the folder, `^archive` copies old archived records there, verifies the copy, checkpoints the catalog, and only then retires the local copy to `_Trash/`. An offline drive holds this step and nothing else.
- **Reading.** An agent that needs something put away reads it where it lies, under Reading what was put away below.
- **Bringing back.** `^retrieve` finds an item and, on User's word, brings it back: from the Archive to its live folder, from cold storage into the Archive.
- **Older places.** `_Axis/Archive/` and the folder named by [Settings > Archive Location] are searched until their content is moved into the Archive or cataloged as cold storage; then `^archive` retires Archive Location and Archive in Git.
- A move keeps each record's identity, status and bytes, apart from audited link corrections, and never deletes the last copy. Axis never deletes cold storage.

Track the round receipt and its list in Git, including in projects that ignore archived payloads. Temporary working copies and unfinished recovery belong under `_Temp/`; completed recovery goes to dated `_Trash/`, then the normal two-day sweep.

## Reading what was put away

Ordinary work reads live folders. Where it needs to know what was put away (unique identities, a link into the Archive, counts and sizes), it reads file names and sizes in the Archive and the cards in `_Axis/ColdStorage/`. Four checks also open archived files inside the project: the link check (`record-check.py links`) and the default scope of `^audit` read the text of archived records, `^status` reads the first line of the newest Review Memo when that Memo is archived, and at start-up, while the Guidance waits to be sorted, the offer to sort it reads the first line of each archived Follow-Up. The coordination helpers also read archived coordination records, and the move of the project files reads the beginning of every Log for its receipts. Nothing reads the cold storage folder unless a task calls for it, as below; the exception is an Archive Location folder outside the project, which the link check lists and the default `^audit` scope reads until that Setting is retired, also once it is bound as cold storage.

Read what was put away when the task needs it: User asks about the past or for a deep audit; a record you act on cites one that is not live; or the answer depends on a period or subject the live records do not cover and the catalog shows material for it. Find it through the catalog first (`archive-storage.py --root . find`, or by hand as Finding and bringing back says) and open exactly the files the task needs, widening only on evidence. Read a whole family or period, in both places, only for a deep audit User asked for or a question about that whole history. When unsure, answer from the live records and the catalog and offer to read further.

For an archive search or a direct link to an archived Note, check its exact first line (the subject on a cold card). Exclude Notes beginning `OBSOLETE - ` unless the question is about their history or User asks to retrieve one. Use `find --history` for those cases. Report how many matching obsolete Notes the search left out. By hand count only otherwise matching Notes, before limiting the results. If the subject cannot be checked, report the Note as unverified and leave it aside.

- **The Archive** and `_Axis/Archive/`: read the file where it is.
- **Cold storage**, and an external Archive Location folder: read the file there, read-only. `python3 _Axis/Resources/archive-storage.py --root . locate --id {identity or path}` says where it lies on this computer and whether it is reachable now. Without Python: find the card in `_Axis/ColdStorage/` that lists the item (each family's `Archive/COLD.md` names its bundles); the file is `{bound folder}/AxisCold/{card ID}/{original path}`, or for a card with `layout: legacy` its `existing_paths` entry, the bound folder being the `path` in `_Axis/Flags/cold-storage-location`. Before relying on the content (a decision, an audit finding, a quotation), compare its SHA-256 with the card (`locate --verify`); when it differs, say so and do not rely on it.
- **Not reachable.** When the cold folder is not connected or not bound on this computer, say so in one line, answer from the catalog what is there (subject, date, size, bundle), and continue. Never create the folder, wait for it or copy around it.
- **Reading changes nothing.** Never edit, move or copy into the project what you read, never reopen a closed record and never execute archived code. A read needs no `^retrieve` and no Log, and resets no age. A path on this computer is for the terminal only: in records and reports, name the logical destination and the original path.
- **Who.** Any agent reads the Archive as it reads other records. Cold storage lies outside the project: Main reads it, and a helper only when its contract names it.

## When records move

[Settings > Archiving] is `Never`, `Default` (initial default) or `Aggressive`. Parse names case-insensitively; accept `Agressive` as `Aggressive`. `Never` stops policy moves, terminal self-archiving and both overflow moves. It does not keep completed operational recovery or regenerable build copies.

| Content | Default | Aggressive |
| --- | --- | --- |
| Completed/Cancelled Tasks, closed Ideas, done/superseded Memos | Archive after 30 days | After 7 days |
| Settled Logs and completed Team/Job support | After 90 days | After 30 days |
| Team Messages after Main integration and full settlement; closed Individual correspondence | On closure | On closure |
| Snapshots | Keep newest 10; archive older after 30 days | Keep newest 3; archive older after 7 days |
| Valid terminal Follow-Ups and Reminders | Archive on closure | Same |
| Notes/Supervision overflow | Existing Max Notes/newest 30 Supervision bounds | Same bounds |
| Archived record bodies | Cold storage after 365 days | After 90 days |
| Bulky unique diagnostics from closed work | Cold storage after 30 days | After 7 days |

Bulky means a file over 1 MiB or an owning bundle over 10 MiB. Keep small decisions, results, reproduction recipes and release receipts local. Retention is minimum eligibility, never a demand to discard useful evidence. Age comes from completion/closure or last substantive update; immutable events use their recorded timestamp, never `mtime`. Untrustworthy age or closure means held.

### Rounds by rule

For one round User may approve a rule in place of the level's ages. Its terms: closed before a date; certain families; nothing the Instructions name; nothing named in folders User names (scripts, tests, specifications). The date replaces the age and nothing else: terminal status, every hold, the Snapshot and Supervision floors, link and support checks still apply, and no rule runs at `Never`. A record is named when its identity or file name appears in such a file; its own row in the Task or Snapshot index does not count. User approves the plan itself, all, part or none: run exactly the plan shown, and show a new plan when it changed. To approve part, narrow the rule until the plan is that part. Put the approved rule in the round receipt's reason.

## What stays: holds and the keep-list

Check these before selecting any path. A hold is work to review, never permission to force a move.

- **Never selected:** Markers, Flags, locks, Secrets, current project content and nested Subprojects.
- **Always held:** Active/Blocked Tasks, open Memos and Ideas, unanswered requests, active recovery, unresolved incidents and current qualification inputs. Age alone does not make a Note obsolete. Closed records remain terminal wherever they reside; readers must not reopen them.
- **The keep-list.** `_Axis/Archive-Holds.json` lists files whose exact local bytes something still needs: `{"schema":1,"holds":[{"path":"relative/path","consumer":"current consumer","reason":"why local bytes are required"}]}`. Main and User add to it. Also held: every record named by `authorization.record` in `_Axis/Updates/*/*.json` or `_Axis/Merges/*/*.json`, and the Log of each pending `recovery.json`; the helper adds these itself.
- **Dependencies.** A historical **retrieval reference** can resolve through a cold card. A **local dependency** needs exact local bytes and holds them. Unclassified existing references are held during migration. Before cold storage, Main reviews current source, specification and verification consumers; a filename, green result or old date is not a dependency classification. Retain causal chains, replay/deduplication identities, budget consumption and outstanding obligations locally until a verified compact consumer replaces their payload dependency. Offline storage never resets authority or spending.

## Moving into the Archive

`^archive` and the archiving phase of `^fix refresh` run a round. Other commands do not start a whole-project archive scan. Startup validates pending operational recovery and may give a compact due notice only. An offline external device never blocks these local moves.

1. **Plan.** Inventory filename, first-line subject, lifecycle fields and size by family; apply the holds above; select exact paths. The optional accelerator `python3 _Axis/Resources/archive-storage.py --root . plan` lists the simple moves and the holds with their reasons, counts and bytes by family, whether the round needs its one receipt Log, and a digest of the plan. Rule terms: `--before {yyyy-mm-dd}`, `--family {Family}` (repeatable), `--unnamed` (nothing the Instructions name) and `--keep-named-in {folder}` (repeatable). `run --session {ID}` executes the same selection; `--approved {digest}` refuses a plan that changed since it was shown; `--level {level}` saves the level on run; `--dry-run` never changes Settings or records. The helper is an accelerator, not permission to ignore what it holds: Main finishes related support, link corrections, overflow and legacy migration by this procedure.
2. **Lock.** For every archive writer, including the manual equivalent, acquire `_Axis/Archive-Operation.lock/` under [Lock-File]; its BATCH heartbeat covers the reviewed archive operation. The accelerator acquires it on atomic storage and verifies ownership before writes. On degraded storage serialize all writers; contention is a hold, never stale-lock reclamation. Acquire any additional indexed-record locks required by their consumer. Team Message closure uses only that Team's control lock and exact move receipt, and Main serializes simple Individual closure; these narrow operations do not take the archive lock.
3. **Receipt.** Verify the selected sources and their empty destinations. Before the first rename, write one UTF-8 list of `[source, destination, sha256]` triples in move order. Use project-relative paths, the lowercase SHA-256 of each source's original bytes, compact JSON and no final newline. Use a new `_Axis/archive-moves-` file with 32 lowercase hex digits and the suffix `.json`. An empty round creates neither list nor Log.

   Write one `Reference move` Log with a blank line, `by: Main Agent`, `session: {Session ID}`, another blank line and an `axis-record-receipt` JSON block. Its fields are `schema` (1), `kind` (`archive-round`), `reason`, `list` (the project-relative list path) and `sha256` (lowercase SHA-256 of the exact list bytes). Sort the keys and indent by two spaces. Keep the Log within 8 KiB and the list within 16 MiB. Verify and retain both unchanged, one Log per list. Stage them together when checkpointing.

   With file tools, use the same recovery records as the helper. Before writing the list, save the receipt fields as sorted, two-space-indented JSON with a final newline in `_Temp/archive-round-{sha256 of those bytes}.prepare`. After writing and reading back the Log, save the same fields plus `log` (its path) in `_Temp/archive-round.json`. Verify the list hash before moving. On retry check the existing preparation, pointer and Log against each other. If the pointer was never written, look up the Log by its list path and reuse the sole match. If the preparation exists but the list was never written, rebuild it only when the current plan reproduces its exact hash and no Log exists. Hold on any conflict.
4. **Move.** Rename same-volume where possible; otherwise copy, hash-readback, then remove the source only after verification. Never overwrite: an existing destination stops that move. Move a record's timestamp-owned support with it, as one dependency-consistent unit. Preserve original IDs, statuses, timestamps and bytes. For relative links affected by the move, use [Practices > LinkMaintenance] to record and qualify destination-only corrections; do not silently change WORM content. Keep explicit historical exceptions valid. On retry count a row as complete only when its source is absent and the destination matches its hash. Move only remaining approved, still eligible rows with unchanged sources and empty destinations. Hold on any mismatch.
5. **Indexes.** Update the Task and Snapshot indexes under Indexed Records below.
6. **Verify.** Run `python3 _Axis/Resources/record-check.py links` and repoint each `MOVED-LINK` whose exact destination is established under [Practices > LinkMaintenance]. Check names, WORM receipts and index consistency.
7. **Report.** Report counts, bytes, paths, exclusions and unresolved holds alongside the round receipt. Once moves and indexes are verified, recheck the recovery records against the receipt, then remove the preparation and pointer. A local move frees no project bytes; Trash placement frees no bytes until Trash is swept.

**Messages.** For catch-up, review Main's integration state, then run `python3 _Axis/Resources/coordination.py --root . --session {ID} archive-closed-messages`. A missing integration receipt is not permission to invent one. Without Python, perform the same closure, physical-exit, liability and unanswered-obligation checks; under the owning Team lock move the complete folder to its empty archived counterpart and retain a compact exact-hash receipt in that Team's state. Preserve lookup through old record/support addresses. If a complex Individual conversation has support or live references, keep it visible until its dependency-consistent move can be verified. No age delay applies to eligible Messages and no cold storage follows automatically.

**Follow-Ups and Reminders** move only with valid terminal fields; malformed closure is held for semantic resolution.

### Indexed Records

Active Task/Snapshot indexes cover the active window. Once a move and its detail are verified, remove the archived row from `_Instructions/TASKS.md` or `_Axis/SNAPSHOTS.md` and keep one family Archive pointer; an archived record needs no active-index row. Initiative links continue to name the original Task identity at its new location. Legacy rows remain readable until migrated.

### Automatic Note Overflow

Count only live Notes directly in `_Axis/Notes/`. Exclude retirements and every Archive. At Default or Aggressive, review and renew still-important Notes first, then move the oldest excess over Max Notes unchanged to `_Axis/Notes/Archive/`. For overflow, never stamp or unstamp a Note. At Archiving Never, report the excess without moving it.

### Automatic Supervision Overflow

At Default/Aggressive, preserve the newest 30 active Supervision records and move older excess unchanged into `_Axis/Supervision/Archive/`; Never reports excess without moving. This is an active context bound, not permission to delete history.

## Cold storage

### Choosing the folder

[Settings > Cold Storage Location] names a logical destination, initially `unconfigured`. While it is, `^archive` mentions in one line any archived records old enough for cold storage, and runs these steps once, on User's yes or request.

1. User names an existing ordinary folder outside the project folder and its repository: another drive, or a folder a cloud service syncs. Never create a missing mount root. When [Settings > Archive Location] names an external folder, offer that folder: its old records can then be cataloged where they lie.
2. A local or synced folder is `verified-local`. Cloud sync proves only a checked local copy; use `verified-remote` only after actual provider confirmation. Set `require_remote` to `true` only when nothing may retire before remote upload is verified; an unverified upload then retains the source.
3. Bind the folder in untracked `_Axis/Flags/cold-storage-location` and set the Setting to `history`:

   ```json
   {"schema":1,"name":"history","path":"/existing/external/folder","durability":"verified-local","require_remote":false}
   ```

   Keep host paths and credentials out of tracked Settings, Logs and catalogs. Each computer binds its own path to the same logical name; an unbound or offline folder holds cold work only.
4. Confirm the folder is available (`archive-storage.py --root . state`, or by listing it) and Log the choice without its path.

Existing backups and cold storage have separate retention; never delete a backup as an archive side effect.

### Copy, checkpoint, retire

1. Review the exact closed selection and its dependency closure. A bundle holds at most 100 exact files and keeps their project-relative names, modes, IDs, SHA-256 and sizes. The helper takes archived records and bulky diagnostics; retained coordination accounting is held until its consumer is independently compacted. For diagnostic exports provide `--selection _Temp/{review}.json`: schema 1, the reviewing session and files keyed by path, each with `sha256`, `closed: true`, `closed_at` UTC, `local_dependencies: []`, `retrieval_references`, `reconstruction: unique|unavailable`, and `bundle_bytes` when using the bundle threshold. Main records the reasons in the round Event; assertions require actual review.
2. Run `archive-storage.py --root . export --session {ID} --path {exact file}` (repeat `--path`). It mints the card `_Axis/ColdStorage/{ID}.md` with each file's subject, copies under `{bound root}/AxisCold/{ID}/`, verifies content and manifest, then writes the local `copied.json` support receipt and the family catalog. Sources remain intact. On interruption resume `export --id {bundle ID}` with the same binding; changed sources or destinations hold without overwrite.
3. Each family catalog is `Archive/COLD.md` (diagnostics: `_Dev/Evidence/COLD.md`), a reserved name that is not a record. Its rows link each card with counts and logical size; during review Main adds date range, subjects and useful keywords, and splits catalogs by year when needed. A card reserves its original identities even offline; it is metadata, not a second Task. Only a verified copied receipt makes references resolvable as cold history.
4. Checkpoint the card, copied receipt and catalogs in Git before retirement. Without Git the helper writes and verifies their independent catalog copies beside the external bundle. Then `retire-cold --session {ID} --id {bundle ID}` rechecks all external bytes, source hashes and current holds before moving sources into dated Trash. No source disappears merely because a copy command returned success. A partially retired bundle resumes from the same dated Trash proof.
5. Report local moves, cold bytes copied, source bytes retired, unavailable destination and remaining holds separately.

Without Python, follow the same steps by hand. The manifest is the list of files, each `{"bytes","mode","record_id","sha256","source"}` with `mode` as a decimal integer, written as JSON with sorted keys, two-space indent and a final newline; `manifest_sha256` is the SHA-256 of exactly those bytes, and `{bound root}/AxisCold/{ID}/manifest.json` holds them. The card lists each file as ``- `{source}`: {subject}`` under `Files:`, then carries one `axis-cold-storage` JSON block with `schema`, `id`, `location`, `relative_path` (`AxisCold/{ID}`), `durability`, `files`, `manifest_sha256` and `created`. `copied.json`, `retirement.json` and `retired.json` in `_Axis/ColdStorage/{ID}/` are `{"id","manifest_sha256","schema"}` in the same encoding, `retirement.json` adding `trash` (`_Trash/{yyyy-mm-dd}--Cold-{ID}`). Copy with modes kept, compare every SHA-256, then write `copied.json` and append the catalog row `| {ID} | {files} | {bytes} | [Details]({link to the card}) |`. Retire only after `git show HEAD:{path}` matches the card, receipt and catalogs: write `retirement.json`, recheck each cold copy, move each source to `{trash}/{original path}`, and write `retired.json` last.

## Finding and bringing back

`^retrieve` runs this section.

- **Find.** `python3 _Axis/Resources/archive-storage.py --root . find --text {words}` searches identities, paths and subjects of Notes retired in place and records in the family Archive folders, `_Axis/Archive/`, the cold storage cards and the Archive Location folder, and every line of the `COLD.md` catalogs. `--since` and `--until` take `yyyy-mm-dd` or a timestamp, `--family` narrows, and `--body` also searches the text of archived files in the project. A record's date is its identity's timestamp. In an external older folder it matches names and checks the stamp on matching Notes. Without Python, list the same folders, read first lines, and search the cards and catalogs for the words.
- **Bring back**, one item at a time, on User's word:
  - From the Archive to its live folder: reverse the verified move with an empty live destination (receipt, rename, readback), restore its index row and repoint links. A Task keeps its status; activation needs a separate directed status change. For a stamped Note follow [Practices > Notes > Restoring a Note]. A retrieved Note counts toward Max Notes again. Never bring a terminal Follow-Up or Reminder back to open work: reopening mints a new identity that references it. Messages, Teams, Jobs and Schedules stay where their own practices place them; show them only.
  - From cold storage into the Archive: Main runs `archive-storage.py --root . retrieve --session {ID} --id {original ID or path}`, which verifies the manifest and the file's hash and writes only that file under `_Temp/ColdRead-{bundle ID}/`; without Python, copy the file from the cold folder. Place the bytes at the record's family Archive path (a card source under `_Axis/Archive/{Family}/` returns to `_Axis/{Family}/Archive/`), never overwriting, and compare SHA-256 with the card. The cold copy and its card stay. The local copy may go to `_Trash/` again on User's word after the same comparison.
  - From `_Axis/Archive/`: move it into its family Archive folder under Moving into the Archive.
- When an item was brought back, Log one Event naming it, where it came from, where it is now and the checks made. A search or a read needs no Log.

## Migration and legacy Archive Location

Archive Location and Archive in Git are legacy read and migration Settings; they never redirect new archives. Readers search the live folder, the family Archive, legacy `_Axis/Archive/{Family}/`, then the configured legacy root before reporting a record missing. Keep that resolver for coordination consumers and for every old reference until it has a verified mapping; unavailable legacy coordination history still holds the admission or accounting that needs it. Never silently change the old external destination or bind it automatically for deletion or offload.

- **In-project legacy archive** (`_Axis/Archive/`): move each record into its family Archive with exact move receipts and verified moves. `Archive in Git = false` remains effective for that old payload: map it to cold storage or hold the migration; never commit it silently.
- **Legacy folder outside the project** (an external Archive Location): inventory it in place and create hash-verified cards and catalog rows; never download and recommit its bodies. With User's approval, bind cold storage to that same folder; then `catalog-legacy --session {ID} --path _Axis/Archive/{Family}/{ID}.md` (repeat `--path`, at most 100) verifies the selected existing files and writes a card with `layout: legacy`, `relative_path` `.` and an exact logical-to-external path map (`existing_paths`). It copies zero payload bytes and never retires external originals. A card records its exact external paths and verification before any reference is redirected. The helper catalogs single records only; any other file holds retirement until User decides about it.

### Retiring the older Settings

Offer this when `archive-storage.py --root . state` reports `retire_older_settings` ready, or when a check by hand finds all of these:

1. `_Axis/Archive/` holds no file other than `.gitkeep`.
2. For an external Archive Location: every record in it is cataloged, it holds nothing else, and cold storage is bound to that same folder.
3. No Teams, Messages, Jobs or Schedules history remains in either older place.
4. No row of `_Instructions/TASKS.md` or `_Axis/SNAPSHOTS.md` links into the older archive.
5. No `_Axis/EXCEPTIONS.md` entry names an `ARCHIVE/` path.
6. No card is waiting for its copy receipt.

Show User both current values and what changes: nothing moves, and old paths resolve through the catalog. On approval, remove the `### Archive Location` and `### Archive in Git` sections from `_Instructions/SETTINGS.md`, keep `_Axis/Archive/.gitkeep`, and Log the retirement with both previous values, which restore them.

### Archive Location

For legacy lookup, a value starting `~/` names a folder inside the current user's home folder. `^save` and `^resume` keep the value portable without asking when replacing an absolute home path with the exact equivalent `~/` binding; log that normalization and move no payload.

## Recovery and Git storage

Temporary recovery protects unfinished operations; Git or backups provide historical undo. Enumerate `_Axis/Updates/*/recovery.json` and `_Axis/Merges/*/recovery.json` before any Temp/Trash sweep (`archive-storage.py protected`). A pending pointer protects its exact owned directory at every Archiving level. Never expire it by age. Validate completion using its owning protocol, not a cleanup filename heuristic.

Updates preserve only their changed paths. Exact committed preimages use verified checkpoint blobs; dirty, untracked or non-Git preimages use minimal temporary copies. Third-value edits always hold recovery. After fresh validated consumption (or verified updater-only completion/rollback), retain a small durable completion receipt and retire temporary payload. The newest accepted release has no special permanent rollback exemption. Legacy accepted transactions compact using their checked manifests.

Merges put new journals and rollback objects in `_Temp/Merge-{ID}/`, with a durable pointer. Unique imported project content and provenance remain in their intended destinations. First fresh combined startup rechecks merged content, ignored outputs, identities and links; only success writes the small validated receipt and retires recovery to dated Trash. Failure/interruption retains it.

Ordinary Git maintenance may pack/prune according to Git's normal reachability and grace rules when the repository is quiescent. Do not rewrite history, expire reflogs aggressively, delete backups, force-push or archive reachable commits automatically. Prevent new reproducible bulky evidence entering Git; keep concise results, exact source identity and reproduction instructions. Git history removal is a separately approved project.
