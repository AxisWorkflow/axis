# Changelog
> **Purpose:** Record Axis release identity and the structural migrations needed to update an existing project safely.

current-version: 3.38
changelog-format: 1
self-update-baseline: 26.08.19

## Contract

`current-version` is the installed Axis release and uses the full release tag without its leading `v`. Releases from 1.00 onward use `MAJOR.MINOR` with a two-digit minor (for example `1.03`); earlier releases used date-style `YY.MM.DD` or `YY.MM.DD-N`, and every date-style version is older than 1.00. `changelog-format` versions this document's update contract. `self-update-baseline` remains `pending` until the first release that ships both this file and `^update`; at that publication it becomes that release's full version.

The RSI Controller records every upgrade-relevant structural change under `Unreleased` in the same pass as the change. Before publication, the owning release cycle moves that material into a new immutable release section, updates `current-version`, sets the baseline when still pending, and recreates the empty headings under `Unreleased`. `^pub` verifies and publishes those frozen bytes.

Published release sections use an exact `## {version}` heading and the following stable subsections. `^update` reads applicable sections from oldest to newest. Paths are project-root-relative and literal.

- `Structural Changes` - added or changed Workflow machinery and its intended ownership.
- `Project-State Migrations` - transformations of live project state; preservation requirements must be explicit.
- `Retired Paths` - obsolete paths and their replacement, if any. An updater stages retirement reversibly and never destroys a locally modified file silently.
- `Verification` - release-specific facts that must hold before the new version is committed.

Each release carries `update-impact: automatic`, `review`, or `manual`. `automatic` permits the ordinary three-way plan and concise preview under User's `^update` invocation when no unresolved choice remains; there is no additional blanket confirmation token. `review` requires every semantic choice to be surfaced and settled in the preview. `manual` forbids auto-apply: `^update` reports the applicable migration notes and stops before mutation. An unknown value also stops. The changelog guides a migration but never authorizes executing downloaded code, overwriting project state, or resolving a local customization without review.

## Unreleased

update-impact: automatic

### Structural Changes

- None.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- None.

## 3.38

released: 2026-12-21

update-impact: automatic

### Structural Changes

- Add `_Axis/Resources/Tree-Administration.md` and `_Axis/Resources/tree-administration.py` for scoped orders through each owning project. Preserve existing authority, checkpoints and unresolved decisions.
- Add `_Axis/Resources/Channel-History.md` and `_Axis/Resources/channel-history.py` for authorized local correspondence under `_Axis/Channels/`. Preserve existing channels and support files. Leave capture, original retention and historical imports off without their grants.
- Declared session admission records its own version on request. Verify it before service. Keep the session ID in records and use an answer-first footer on WhatsApp.
- Add `_Axis/Plugins/axis-gmail/axel-gmail-recover.py` for optional private receiver checks and approved recovery. Preserve the existing operator, mailbox, settings, grants, trial and delivery history. Check the changed Plugin before use. Installation alone leaves all routes inactive or unchanged.
- `_Axis/Resources/coordination.py` records evidence references on validation and closure of a recorded Axis Team of Agents and derives the handoff index at a checkpoint. Preserve existing Teams, Jobs, Messages and archived publications. Older validations without a report retain their evidence limits.
- Update only the shipped `axis-` folders in `_Axis/Plugins/` and shipped `axis-{name}.md` files directly in `_Axis/Customizations/`. Preserve other entries, settings and project approvals. Recheck enabled files against their approved content.
- `_Axis/Plugins/axis-gmail/` and the connector host track a resumable inbox scan, disclose incomplete reads and check every passing signing domain. Keep the monitor database. Its scan boundary limits each pass while new arrivals continue. Recheck inbox labels on previously excluded mail. Preserve operator records, route approvals and previous captures. Resolve outstanding work under its original registration. Reapprove changed programs before use. On a renewed binding the automatic scan starts after the new baseline. Review earlier mail separately.
- Add `_Axis/Resources/Shared-Assistant.md` and `_Axis/Resources/shared-assistant.py` for offline group checks. Preserve route bindings and private transcripts. An update cannot change the active gateway. Before setup or reuse, check the changed Plugin and verify group intake is disabled at the gateway. Keep groups paused pending isolation and owner approval.
- `_Axis/Plugins/axis-whatsapp/` saves supported texts privately for transfer. The enrolled number has its own queue. Other senders share a paced queue. Preserve the hold store and resolve outstanding transfers before changing the route pin.
- Shutdown distinguishes helpers from other sessions. `_Axis/Resources/track-process.py` records process start times outside the startup helper. The stop check also accepts earlier entries. Startup preserves an unreadable default Directive ledger. Codex checks recent effort from the end of the thread. The lease guard checks path aliases and wildcard removals above the project.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- Verify child-side ID recovery, outstanding owner decisions, interruption, revocation and a second operation across three levels. Check the installed version, adoption and local checkpoint separately.
- Verify capture, import, evidence, archive conflicts, restored history and held delivery with no replay. Check ordinary continuation after declared admission with Tracking on and off.
- Verify startup, subsequent replies, status and stop on terminal and messaging surfaces. Keep exact output and privacy holds.
- Check a recorded contribution, a correction, a missing return and a closed assignment after a change of reader. Check that an older Message remains readable without a fabricated report. Exercise scan recovery and conflicting signatures without live mail. Check process reuse, ledger failure and project path aliases. Check WhatsApp replay under the original pin, separate queues and database checks that include committed log entries and leave the live files untouched.

## 3.37

released: 2026-12-14

update-impact: automatic

### Structural Changes

- **A session never says it stopped while something it started still runs.** Every stop (`^shutdown`, the end of `^update`, a version stop, a retirement, a takeover) first lists and stops the helpers, the members of any Axis Team of Agents, background processes, monitors and scheduled tasks the session started, from its own Tracking record and the host's task list, and never touches what it did not start. The stop block reports the clean-up in one line; while something still runs there is no stopped block and the status line says `BLOCKED`. New: `turn.py --stop-check`. `^shutdown` also names the project's other running sessions, asks you to end them first and waits for your answer (end them, or stop anyway); the last Log of `^shutdown move` lists the outside connections to re-point after the move. A `[started]` line written after a work scope (`STATUS [{scope}] [started] ...`) counts too, and a session's own Tracking file that is a link or cannot be read holds the stop instead of reading as nothing started. The update that installs this release still ends under the old rules; the clean stop applies from the next stop.
- **A project moves by `^shutdown`, then a copy of the whole folder** (the owner's decisions of 13 and 14 December 2026). There is no other transfer procedure: `^save`, `^resume` and start-up no longer assess portability, compare a computer-and-folder binding or receive anything from another copy. Removed: the portability assessment of `^save` and the `## Continuity` block of its Snapshot; the revalidation and Secrets receipt of `^resume`; the environment signature check at start-up and its Environment-Change Validation; the transfer modes and procedures of `_Axis/Practices/Portability.md`, which gains "Moving a Project". `^resume` now shows where the project left off from this folder's records and appends one `STATUS [resume]` Tracking line (none when Tracking is `off`). `_Axis/ENVIRONMENT.md` stays and is checked by `^audit portability`. `~/.axis/instance-id` is still created once, as a local hint for coordination placement and scheduling; `_Axis/Flags/environment-binding` is read by nothing.
- **Git keeps history, undo and an optional one-way push; it no longer moves a project between computers.** No Axis command fetches, pulls or merges: receive in `^save`, `^resume` and `^git`, the fetch of `^undo`, the startup freshness check, the incoming state machine and its side-branch rules are gone. `^git` commits and pushes ("Commit project changes locally and push them one way to a private remote."). `^save`: "Save a Snapshot and commit the checkpoint." With an upstream, Auto Send commits at milestones, pushes at `^shutdown` and at the first milestone once the new Setting **Auto Send Interval** (minutes, 0 to 1440; missing means 60; 0 means every milestone) has passed since the newest commit the remote holds. A refused push holds shared writes and asks the owner which copy is live. Saves report Git as `pushed`, `local only`, `remote not reached` or `push refused`, or `needs reconciliation` when the commit check refuses. Secrets never travel through Git: `secrets-capsule.sh` stays installed, run by no Command, because the update Command of 3.30 to 3.36 requires it. `_Axis/Practices/GIT.md` sections removed: Optional Startup Freshness, Shared Synchronization State Machine, Encrypted Secrets Transport; added: Push, Secrets. New: `_Axis/Resources/push-only-migrate.py`.
- **Codex: Axis asks before reading a session's effort.** When a Codex agent cannot report its effort, startup asks you once for the project folder on that computer whether Axis may read Codex's own session records for that session (an effort changed inside a running session shows only there). Yes: the recorded effort decides. No: Axis assumes low effort and does not start as Main; you can state the effort instead. The answer is kept in `_Axis/Flags/codex-session-effort`, in the project folder but not in Git: a copy of the whole folder carries it, a Git clone or push does not. New: `host-effort.py permission yes|no`. Where you said yes, Axis reads them again at every turn, so lowering the effort inside a running session holds the session at the next turn; an effort you state at start is checked against them too, and the lower one decides.
- **Main starts your Assistant when you ask.** Say "start my Assistant on the desk channel" and Main does it with the launcher: the Assistant starts in its own terminal session, gets its first message so Axis starts, and Main tells you its Session ID and how to attach. The channel needs its row in your channel table; without one nothing starts. Needs Python and tmux. Any session the launcher starts no longer inherits the variables that Claude Code, Codex or another agent set for itself, nor an agent's Axis session variables, whoever ran the launcher and by any of its routes (`axis PROJECT`, `--detach`, `axis start`, `probe`, `status`); neither does a terminal server it starts. A declared start (`axis --role ... --surface ...`) is refused before anything starts when the channel has no row. `axis PROJECT --detach` now prints one line: created or already running, the session name, how to attach, and that Axis starts at the first message. New: `--wait SECONDS`. A session the launcher starts from an agent's shell, through `axis start`, `probe` or `status` too, no longer takes that agent's effort report; its own host reports it.
- **WhatsApp route for Axis through OpenClaw.** The `axis-whatsapp` Plugin's OpenClaw extension takes each one-to-one message to the dedicated WhatsApp account before any OpenClaw agent sees it and hands it to the project, with no language model in between; the Project Owner's number instructs, every other number is data and is never answered. Axis's answers go back through the new reply program `axel-whatsapp-reply.py`. It runs in an OpenClaw profile used by Axis alone, prepared and checked by the new set-up helper `axel-whatsapp-setup.py`, in which no agent can answer a one-to-one chat if the extension stops. A reply with a line beginning `MEDIA:` is refused (OpenClaw would attach a file), and so is one with an inline `[[reply_to...]]` or `[[audio_as_voice]]` tag (OpenClaw would quote a message or send a voice note); a message counts only in its sender's own one-to-one session, and OpenClaw's own envelope is never taken for the words. The set-up helper's `check`, run after linking and after each gateway start, also says whether OpenClaw's own databases for the profile are sound (a database another process holds is named locked, not damaged), and `set-pin` refuses while one is not. Known limits: pictures, voice notes and files are not taken in, and whether a picture's caption is taken in is not known until it is checked live with the owner; `/approve` is consumed by OpenClaw; if OpenClaw cannot open its own database for the profile it may answer a sender with a short error notice of its own, before Axis sees the message (Axis takes in nothing and answers no one then); only OpenClaw 2026.10.2 is qualified. Updaters: nothing changes until Main sets the route up with the owner (one QR scan from the dedicated phone); the dedicated number then leaves the profile it is linked to now. A WhatsApp route approved before this release on OpenClaw's earlier native claim is held after the update until it is approved again on the hook route.
- **A default Directive you delete stays deleted.** Axis records which default Directives it has offered your project (`_Axis/Flags/default-directives`, committed) and never adds a deleted one again. The first start of this version records every default the release you updated from had shipped (every earlier default, without an update), so a default you deleted before this version stays out too, while a project that skipped releases still gets the defaults those releases added; a default new in this version or later is added. A default kept out by its omit line is not recorded: remove the line and it comes back.
- **An Auxiliary's or an Assistant's shell keeps out of the session records.** With the guardrails hook, a declared Auxiliary or Assistant can no longer write Markers, session flags, prompts or context files from the shell, apart from its own Marker, nor bind its host session from the shell (its per-turn check does that); its per-turn check moves its host session's binding to itself only when the bound session's Marker is gone, tombstoned or past its lease hour, never onto a session another host session is bound to, and its shell never runs `turn.py` under Main's Session ID; so a slip that runs the turn under another session's ID no longer makes that session's Marker its own while its own lease is current. For these sessions and for helpers, the shell check also reads paths written with `.` or `..` (also one that leaves the project and comes back), `~`, `$PWD`, `dd of=`, a `>& file` redirection and wildcards, and refuses removing or moving `_Axis/` or `_Temp/` (or the project, or a folder above it) whole, `find ... -delete` included; a relative write after `cd` into those folders is still not seen.
- **Only an Auxiliary or an Assistant (and a displaced Main) can retire a Main from a prompt**; any other role is refused by name.
- The shipped Plugin folder `_Axis/Plugins/axis-whatsapp/` changes in this release (the hook route above), so `_Axis/Plugins/` is declared: each `axis-` folder is installed whole, and every other Plugin folder stays the project's own. `_Axis/Customizations/` is declared for its shipped files only (`axis-{name}.md` directly in it; `axis-daily-brief.md` is unchanged).

### Project-State Migrations

- **A project that moved by Git stops receiving.** The start that adopts this update from a release before 3.37 runs `python3 -B _Axis/Resources/push-only-migrate.py --root . migrate --from {previous version}` (and again at later starts until one completes, if that start was interrupted: the per-computer Flag `_Axis/Flags/push-only-notice`, set before the update is consumed, keeps it pending; the step also runs while the value is still `on` or `auto`): a **Remote Freshness** value `on` or `auto` in `_Instructions/SETTINGS.md` becomes `off` in place (nothing else in the Settings changes), configured remotes stay as push targets (their names are read from local Git configuration, without network), and the owner gets one notice. A Settings file you made read-only is left as it is and named in that notice; the value has no effect. It never fails a start. A Secrets capsule set up before 3.37 (`.recipient`, `.capsule.age`, `.identity.age`) stays tracked as it is and is no longer refreshed; a capsule pushed earlier stays in the remote's history.
- `_Instructions/SETTINGS.md` (automatic): when absent, add `### Auto Send Interval` (value `60`) after `### Auto Send`, using the template's description and range. Replace the Description of `### Auto Send` and of `### Tracking` with the template's (Auto Send now pushes one way and never fetches; Tracking `off` still writes the `STATUS [started]` and `[ended]` lines). Keep `### Remote Freshness` and its value (the start-up step above sets `on` or `auto` to `off`), with the Description "Retired in 3.37: no Axis command fetches from a remote, so this Setting has no effect; it may be deleted." and the Range `off`. Preserve every other value.

### Retired Paths

- `_Axis/Resources/remote-freshness.py` - no replacement: no Axis command fetches.
- `_Axis/Resources/Check-Remote-Freshness.md` - no replacement.

### Verification

- Once the first start after the update has completed, `_Instructions/SETTINGS.md` has no Remote Freshness value `on` or `auto`, unless the file is read-only.
- `_Axis/Resources/remote-freshness.py` and `_Axis/Resources/Check-Remote-Freshness.md` are absent.

## 3.36

released: 2026-12-13

update-impact: review

### Structural Changes

- The shipped Plugins in `_Axis/Plugins/` change in this release (`axis-gmail/`, `axis-sms/`, `axis-whatsapp/`; their new files and behaviour are below): each `axis-` folder is installed whole, and every other Plugin folder stays the project's own.
- Plugin approvals are bound to the computer they were given on ([Practices > Plugins]). The first approval on a computer makes a random identity in `~/.axis/computer-id`, outside every project, and `_Axis/PLUGINS.md` records only a check value made from it on a new `Computers:` line. A project copied, cloned or pulled to another computer lists its Plugins at start-up as found and not enabled on this computer, and runs none of them until the owner's yes there. `plugins.py renew` renews only shipped Plugins approved on this computer. Customizations are not bound to a computer.
- The daily brief moves out of `_Axis/Practices/Status.md` into the shipped Customization `_Axis/Customizations/axis-daily-brief.md`, the worked example of [Practices > Customizations]. `_Axis/Customizations/` is declared for its shipped files only: files named `axis-{name}.md` directly in it are Axis's own, and updates replace them under the three-way rules of `^update`, like `axis-` Plugins (an owner who wants to change one copies it under their own name; a copy the owner changed is kept when the release leaves that file unchanged, and is off while it differs from the release); every other Customization and `_Axis/CUSTOMIZATIONS.md` stay the project's own. A shipped Customization exactly as released is on without the owner's approval unless `_Axis/CUSTOMIZATIONS.md` switches it off; `plugins.py` holds its fingerprint. `status.py` gives the brief and its due notice only while `axis-daily-brief` is on. `^brief me`, "what needs me?" and `^status` are unchanged.
- The save check (`record-check.py gate`, `names`) notes instead of refusing an entry of a record folder that Git ignores (a temporary file a stopped writer left, an editor's swap file, `._*`, `Thumbs.db`) and a Team's or Message's support folder whose record lies at the same path in the archive folder; a staged stray, a link, a support folder whose record is nowhere and every malformed record name still refuse; so does a `.gitignore` inside a record folder, which could keep later records out of every commit. Write-once protection also covers an archive folder inside the project that only an older commit's Archive Location named (the last 200 commits that changed the Settings).
- `archive.py setup` leaves update and merge history (`_Axis/Updates/`, `_Axis/Merges/`) in a previous archive folder inside the project and names it, so the next commit is not refused. An archiving round also removes the index row of a Completed or Cancelled Task or a Snapshot moved into the archive folder by hand; `plan` names those rows first. A move to another volume never writes through a link at its temporary part name, and the archive migration never writes `_Trash/.gitkeep` through a link. On Linux, setup also refuses while `SETTINGS.md` is immutable or append-only (`chattr +i` or `+a`).
- `merge-project.py status()` passes over `.DS_Store`, `._*`, `Thumbs.db` and `desktop.ini` in `_Axis/Merges/` and names them, so such a file no longer stops a start.
- `project-health.py` counts `_Config/` or `_Axis/` as a second place of the project files only while it holds one of them, and names an unreadable folder once.
- Connect Gmail: `_Axis/Plugins/axis-gmail/axel-gmail-connect.py` sets up the assistant's dedicated Gmail mailbox without a terminal step for the owner. Main runs it on the owner's word; each run does the next steps and stops where the owner acts (sign in once, send one challenge email from their own address, answer the reply with one word, say yes to one OpenClaw profile change). It continues from an operator copy outside every project, builds the registry and settings from project records only, and never repeats a sign-in or a send. It refuses an Assistant session and a service folder inside a project.
- The owner's route approval: on a Gmail route whose projects all name the same Project Owner, an `axis.axel-owner-review/v1` route approval, written by Connect Gmail after the owner's authenticated challenge (carrying the binding fingerprint) and one-word answer in the same thread, qualifies the route for as long as the Gmail Plugin's Setting Route approval expiry says (next item). Where the route's projects name different owners the owner's route approval is refused, and an operator's route approval must name a reviewer other than the operator named in the evidence. Program identifiers and record schemas keep the word review. The choices are constants in `axel-host.py` (`OPERATOR_UNDER_OWNER_LOGIN`, `OWNER_REVIEW`) and the Plugin Setting Route approval expiry.
- Route approval expiry, a Setting of the `axis-gmail` Plugin (`no-expiration`, `30-days`, `90-days`, `180-days`, `1-year`; default `no-expiration`): how long the owner's route approval lasts, counted from when Connect Gmail records it after the owner's answer. A change of the Setting applies at once and needs no new round trip; a changed binding, program, settings or mailbox needs one whatever the Setting says. Where several projects share a route, the shortest Setting applies. An operator's route approval keeps the expiry its reviewer wrote.
- The Gmail pilot (`axel-gmail-pilot.py`) reads the Project Owner file, puts the binding fingerprint in the challenge, names one word in its fixed reply and gains `answer`. An operator with a pilot database from 3.35 keeps it; the new columns are added on first use.
- WhatsApp messages that arrive while the route is held (Plugin off, not approved or changed, review out of date) are kept in a private hold store in the service directory and taken in oldest first when the route is usable again: by the next message, or `axel-openclaw-phone.py --take-held`. `--list-held` counts them. Before, they stayed only on the linked phone.
- `axel-sms-ingress.py twilio-held ROUTE [--days N] [--fetch]` lists the texts of the last 1 to 7 days at Twilio with their intake state and, with `--fetch`, takes in the ones not yet captured, oldest first.
- `axel-host.py reply-outside ROUTE` sends an allowed reply to the sender of a captured open message from the command line (stdin: `project`, `event_key`, `message`, `operation`, optional `approval`).
- Mail owner check: a DKIM pass counts for its signing domain (`header.d`); the signing identity (`header.i`) counts only when no signing domain is named. Mail signed by another domain whose identity names the owner's domain is no longer the Project Owner's (it is read as data).
- Teams survive a lost member. A Team's control lock that a member left when it ended (its Marker gone, or stopped) is reclaimed by the next writer once it is older than a hold may last, and the result says so (`lock_reclaimed`); Main's own control lock never is. Every caller, Main included, now waits out a lock held for a moment (up to 12 seconds, with a back-off) instead of refusing at once, and a `locked` refusal names who holds the lock. A seat asks Main or a peer for help with the Message kind `request`. A Team launched with a restart grant (`"restart": {"by": "leader" or "peers", "starts": N}` in the launch spec) restarts its own stopped member (never one that finished) with `envelope.py restart`: the same task and limits, never past the member's bound, and the successor answers the member's open questions. On Claude Code, where Axis's guard keeps seats from starting agents, the seat asks its spawner, which re-issues the member. The Messages helper ignores and lists stray files in Messages folders instead of stopping on them, and prints a stray name with unprintable characters as `?`. For an updater: nothing to do; a Team launched without a restart grant works as before.
- `^status` no longer stops on a record folder or `_Memos/` it cannot read, or on a broken link in `_Axis/Agents/`: it names them under "Not checked" (text, JSON and HTML views) and shows the rest.
- Start-up: an item in `_Axis/Agents/` that is not a session record (a note, a folder, a file the start cannot read) is named in one notice and never counted as a running session. A note there whose first line began with a role subject was announced as a live Auxiliary Agent or Assistant.
- An item in `_Axis/Agents/` whose name is not `{Session ID}.md` (an AppleDouble `._` file, a folder, a note) is skipped by the start-up claim, Tracking lines and record writes, child-Team member admission (reported as ignored), every turn and the freshness check before a pull; a damaged `{Session ID}.md` still refuses. No action for an updater. A link there still stops the start-up claim, as in 3.35.
- Guardrails: a guarded session role (an Auxiliary Agent or Assistant on OpenClaw) adds no file in `_Axis/Agents/`, `_Axis/Flags/`, `_Temp/Envelopes/` or `_Temp/Context/`; it still adds files elsewhere in `_Temp/`, in `_Axis/Submissions/` and in Project Subfolders. A helper's read of the Guidance and its write of a governing file are refused in any letter case. A helper runs no form of `envelope.py restart` on Claude Code, `--check` included: the restart stays with a seat's spawner there. A helper's one monitor pass counts only when `--once` reaches the program: `agent-monitor.py` with `#`, `<` or `>` in its arguments is refused. No action for an updater.
- The reply frame has a new form on every surface (the owner's design of 11 December 2026, Form F). Every reply that hands the turn back opens with the two-line Messaging Banner, the product name in capital letters with the version and the agent's role and model (for example `Main Agent - Opus 5.5 high`), and ends with a status line naming the project and its state: `WAITING...` when the turn is done, `WORKING...` while background work will report back, `ASKING...` when the agent needs an answer, `BLOCKED...` when the session is held until you choose, `STOPPED...` once it has ended. Terminals, desktop apps and WhatsApp show a typed bar and a bold title and status line; SMS and other plain-text channels get the same lines as plain text. The `>` marks and the Project, Model and Agent rows of the old per-turn banner are gone, `READY:` is replaced by these states, and messaging channels now get the status line too. A note with nothing new is one line starting with `* `; anything substantial the agent reports is written to the Logs first. The start-up, `^status`, shutdown and update banners keep their form and take the new status line. `turn.py`, `boot.py`, Rules > Speaking, the Logs practice and Lifecycle-Presentation carry it.
- `turn.py` shows a host's effort name as its Axis level, as `boot.py` does (`X-High` as `xhigh`), and writes no bytecode into `_Axis/Resources/`. Its retirement Tracking line now reads `Session retiring: {reason}; removing own Marker`.
- When a start-up fast-forward brings a new installed Axis version, the start-up notice says that the session's next turn ends it by itself; it no longer asks for `^shutdown` under the older rules (`remote-freshness.py` reports `version_changed`).
- A window that a newer Main took over while its own rules were older than the installed release is no longer offered `^retire` to become Main again (that would hand the project to out-of-date rules, which the version check then stops, leaving no Main): `turn.py` says the window is no longer Main because Axis was updated since it started, and to start a new session.
- Scheduled start: `_Axis/Resources/axis-scheduled-start.py run --directory WAKE_DIR` is one command any scheduler can call to start an Axis session for one routine the owner approved, such as the morning brief. When the routine is due and no Main is open, it starts the agent (Claude Code or Codex) in a detached tmux session through the normal entry file and `boot.py --scheduled --interaction headless`; admission, the lease and the role table decide as for any start, and a scheduled start never takes over or types into an open session (a routine that is due while a Main is open does not run that time). The started Main runs only that routine (`routine`, `dispatch`, `complete`), sends the brief on the approved private route and ends its own session with `end`, which runs only for the Main whose `routine` step took that morning's handoff (recorded beside the handoff in the wake directory), without a save, commit or push. One host setting, `tools` in the private `scheduled-start.json`, chooses how its tool calls are approved: `listed` (default; on Claude Code only the routine's fixed commands, anything else refused without asking; on Codex the workspace-write sandbox, which does not limit the session to those commands) or `all`. `host-timer print` shows a launchd property list or crontab line; `host-timer install` installs it only with the owner's approval Log named. Guide: `_Axis/Resources/Scheduled-Start.md`. For an updater: nothing to do; nothing is scheduled until an owner enrolls a routine and installs a timer.
- `axis start` beside a Main that reported low effort or a held merge now says that opening the project in a new window makes that window Main.
- `^review` is retired. Its procedure moved, every step kept, into the Memo practice ([Practices > Memos > Project report]): an Agent writes a project report when User asks for one (in plain words or with `^memo`), at milestones under Memo Generation, or on a schedule. A new report is named `{timestamp} - Project report - {topic}.md` with Type `report`; a `- Review -` memo from before keeps its name and still counts as the previous report. `^status`, the Dashboard (whose Review card is now the Project report card, with no `^review` hint) and the README refresh read both names. Published text no longer calls these reports reviews.

### Project-State Migrations

- **Plugins that were on before 3.36 are off after this update** until the owner's yes once on each computer: their approval has no `Computers:` line. Start-up says "not enabled on this computer (approved elsewhere or before 3.36)", and for a shipped Plugin the release changed, "changed". `renew` skips them as "not approved on this computer". After the update, Main names each Plugin that was on and offers `^plugins enable {name}` for each. This is why this release is `review`: the preview asks one decision, `plugins-off-until-yes`: update now, with every Plugin that is on stopping until the owner's yes on each computer, or later. In a project with no Plugin on, the preview says so, and the owner's `^update` is the answer.
- The daily brief needs no migration: an updated project receives `axis-daily-brief` on, without a change to `_Axis/CUSTOMIZATIONS.md`, so its brief continues; the Settings Daily Brief and Daily Memo keep their values.
- The assistant's mail needs nothing from an updater: an existing operator's route approval stays valid. A Gmail route set up by hand can move to the owner's route approval by running Connect Gmail with the same service folder; it reuses the registry, session and settings when they match exactly, re-registers the current Main in the route's project entry when only the Main session changed and that Main's lease holds, and otherwise stops with a named reason.

### Retired Paths

- `_Axis/Commands/review.md` - folded into `_Axis/Practices/Memos.md`, section Project report. Typing `^review` after the update finds no Command; ask for a project report instead.

### Verification

- Verify that `_Axis/Customizations/axis-daily-brief.md` is byte-identical to the release's (or, when the owner had a changed copy, that it was kept), that `python3 _Axis/Resources/plugins.py customizations list` reports it usable (a kept changed copy: `changed`), and that every other file in `_Axis/Customizations/` and `_Axis/CUSTOMIZATIONS.md` kept its bytes.
- Ran live on 13 December 2026, on the published 3.35, the three checks the 3.35 notes said had not run live: a Subproject split by `^split` started on Claude Code without the external-import question or the parent's entry file; a window left open across an update (here a Git pull) ended itself on its next turn and the next session became Main without the takeover question, as did a new session beside an idle window from before the update; a 3.30 project updated to 3.35 through `^update` and the next start adopted it. Three Codex starts at low effort (configuration, command line, a change inside the session) gave the same results as on 11 December: the first two refused, the third admitted because a change inside a running Codex session is not seen. The window across the update and the 3.30 update ran with the checking session's Claude Code variables in their environment; no effect was seen, and they have not been repeated without them. Updates that reach an open window from a parent project or from `^update` in a second window were not run.
- Not run live in this release: the proof that a Team of three finishes a real job after one member is stopped (lock reclaim, restart and `request` are tested offline and by planted failures only); the scheduled start, on either host; Connect Gmail's round trip with a real owner and mailbox. The assistant's mail, WhatsApp and SMS routes are not qualified on any installation: SMS has not run on a carrier, and the Axis WhatsApp route needs OpenClaw features that the current OpenClaw lacks, as well as the service that sends its replies, which is not written.

## 3.35

released: 2026-12-11

update-impact: automatic

### Structural Changes

- An update no longer stops on the Axel service instructions (feedback issue 5). The Manifest named `_Instructions/ASSISTANT.md`, which `^axel` creates and no release ships, as a literal path. An updater that read `_Instructions/` paths stopped on it, while the 3.34 engine never read that folder. The Manifest now names the file as `ASSISTANT.md` in `_Instructions/`. `update-transaction.py manifest` now also reads backticked paths under `_Instructions/`. `^update` item 7 names the exact path set: the backticked texts that are `AGENTS.md`, `CLAUDE.md` or `GEMINI.md`, or a path of letters, digits and `_./-` that begins `_Axis/`, `_Inbox/`, `_Instructions/`, `_Memos/`, `_Temp/`, `_Trash/` or `_Wiki/`, continues after that folder and holds no `{`. The target's own list of absent Manifest paths decides every absence. A path on that list never begins `_Instructions/`, because the 3.34 engine refuses a list holding one. An updater at 3.33 or earlier applies item 7's presence check to this release over that path set and checks no other text as a path: it accepts each path listed in the target's `_Axis/Resources/manifest-absent.json` when that entry's sentence stands word for word in the target's `_Axis/MANIFEST.md`, and stops on any other absence. An updater at 3.34 runs its installed `update-transaction.py manifest` as its item 7 says. The list is now invalid when its `schema` is anything but the integer 1 (before, `true` and `1.0` passed) or when a listed path has an empty, `.` or `..` part.
- Resuming an update that stopped on `_Instructions/ASSISTANT.md`: if an update from 3.30, 3.31, 3.32 or 3.33 stopped at the Manifest check because that file was missing from the release, nothing was installed. The project is still on its old release and there is nothing to undo. Type `^update` again (or `^update v3.35`): it downloads this release into a new staging folder, and this release passes the check when the updater reads it as the bullet above says. The staging folder the stopped attempt left in `_Temp/` (`Axis-Update-` followed by a time) holds only downloaded release files and can be moved to `_Trash/`.
- Caller identity (owner's decisions of 11 December 2026). `startup-state.py` `track`, `stop`, `record` and `memo` refuse with `caller_unproven` a call that names Main without `--key-file _Axis/Secrets/session-keys/{Main's Session ID}.key` (checked as a path; no file is created or read), and a call that names a seat whose Marker has a `key-sha256:` line without `--key` and that seat's key. Its parser takes only exact option names (`--sess` is an argument error). `envelope.py launch` and `reissue` take the spawner's `--key-file` or `--key` and pass it on; they give each seat a key (`axk1-` and 32 hex digits), write its SHA-256 into the Marker and the launch ledger, keep a placeholder in the prompt file and print the key on the launch card (`--json`: `key` and `prompt_text`); `check --file` fails a prompt file holding a filled key. `reissue` now fences the old seat whether or not it finished. The guardrails hook refuses, for every helper, file and plain shell writes into `_Axis/Agents/`, `_Axis/Flags/`, `_Temp/Envelopes/` and `_Temp/Context/`, and commands naming Main's current Session ID after `--session`, `--caller` or `--session-of-caller`. A plain `stop` no longer stops a child-Team member (its Team's `retire` or `replace` does), and `reissue` refuses a member before it opens a launch ledger. `boot.py`, `archive.py` and `archive-migrate.py` pass Main's key file path on their own Log calls. The recipes in the Tracking, Memos, Timestamps and Monitoring practices, the delegating kit, Start-Subagent and Move-Project-Files name the key file or the seat key. These checks stop mistakes, not a helper that sets out to break its rules: such a helper can still stop any helper or Main, write Tracking lines, Logs and Memos under Main's name, lock a helper or Main out, or retire Main, on every host. Axis refuses these acts when a helper makes them by mistake or on an instruction that knows only session IDs, except that a lock-out or `axis retire` made that way is refused only where the optional Claude Code guard is installed; closing them against a deliberate helper would need a separate operating-system user for each agent, which no supported host provides. On Claude Code a helper can read another helper's key from the computer's list of running programs while that helper is working.
- Updating from 3.34 or earlier: after the update's second step installs this release's `startup-state.py`, every `record`, `track`, `memo` or `stop` call that names Main needs `--key-file _Axis/Secrets/session-keys/{Main's Session ID}.key` (checked as a path; no file is created or read). Add it to the calls that write the "Axis updated" Log and the final Tracking line; without it the helper answers `caller_unproven` and writes nothing.
- Add `_Axis/Resources/Effort-Scale.md`, one table for the reasoning effort every host states: the Axis scale from `none` to `max`, the floor (medium) and the Axis level of each host value with its source. The start-up program maps a reported effort through it, so host names such as `X-High` or Codex's `ultra` are placed on the scale; a bare number, such as a thinking budget or the number Claude Code may show a model, stays unknown. On Claude Code the start-up program also reads the effort Claude Code gives its commands: below medium it refuses the start as a reported low effort does, and when the agent reports no level, or only a number, it stands in for the report. Each Claude Code session's commands see that session's own effort, a subagent's included. On Codex an effort changed inside a running session, for example in its effort picker, is still not seen: Axis reads only Codex's configuration files and the command line that started it. `startup-state.py` and `turn.py` class efforts through the same table. A missing or unreadable table leaves the 3.34 effort names in charge.
- A stopped session no longer holds the project. When Axis is updated from another window, by a parent project or by a pull, an open session now ends itself on its next turn: it removes its own session record and, if it was the main session, hands back the current-session marker, so the next start becomes the main session without asking. A session paused by low effort or by a held merge keeps its record; a main session also records that it is blocked, so if you open a new session instead of continuing, the new one becomes the main session without the takeover question. Low effort no longer keeps a session's lease fresh. The last line of a reply now says `STOPPED` only when the session has ended, and `BLOCKED` when it is paused until you choose. Sessions that were already open when you update end themselves the same way, because the per-turn check they run is the updated one. A window left open from before the update that takes no further turn, or is closed, no longer holds the project either: its Axis version is older than the installed one, so the next session you open becomes the main session without the takeover question; a scheduled or unattended start still joins beside it. The context check's fresh-session advice and the notices for incoming changes to Axis's own files now offer `^shutdown`, so the old session's record goes with it.
- `coordination.py`: a call whose `--session` names Main must add `--key-file _Axis/Secrets/session-keys/{Main's Session ID}.key` (checked as a path only; no file is created or read), otherwise it is refused `caller_unproven`; its options take exact names only. Programs that open the coordination store in-process are unchanged. `archive.py` passes the key file on its coordination round.
- When the coordination placement names an earlier Main of the same root, host and storage whose session file is gone or stopped, and `_Axis/Flags/session-id` names the current Main, the current Main re-activates the placement itself on its next coordination operation, keeping the earlier expiry, or giving an expired placement a fresh 24 hours, and reports one line (`placement_reactivated`). The placement file records the earlier session, its activation and whether its session file was gone or stopped. A live earlier Main, a present session file without a stop file, another root or host, a changed storage profile and a `session-id` naming another session still refuse as before. `placement-status` reports such a placement and changes nothing.
- The placement expiry check reads a clock that never moves backwards within one call. A clock behind the placement's issue time, or past its expiry only on a reading the clock has since stepped back from, is refused `placement-clock-unknown` with a request to retry once the clock has caught up, no longer `placement-expired`; a Main Message is therefore never closed without a placement binding because the clock stepped back.
- Messages: Main can close a Message it answered elsewhere, for example by a Log, while no coordination placement is active. `coordination.py disposition` records a disposition that grants nothing (received, declined, referred, rejected or closed) of a Message outside any Team and Job under the Main lease, without a placement binding; admitted, validated, and Team or Job Messages still need an active placement; a placement left by an earlier Main is not passed (the current Main re-activates it).
- Messages: cloud placeholders in the archive folder (files a synced drive has not downloaded) no longer stop the Messages queue. The pending lists, the index rebuild and the archive of closed Messages read the rest and name the files they left unread (`unavailable-count:` in an index); an action that needs one of them stops and names it.
- Monitoring: a DONE whose text starts with "interim" shows the seat as waiting, not finishing, and the monitor still reports it to the spawner (`--exit-on-event`, `--once`), and `turn.py` lists it; a seat asking its own spawner (a child-Team member and its sponsor) is no longer a `not-peer` alert; `write-after-stop` no longer counts changes a live continuation seat makes under the paths it holds; `agent-monitor.py --extend {seat} --minutes N` (or `--until {time}`), with the spawner's `--key-file` or `--key`, gives a running seat a later bound through a `STATUS [bound]` line in the spawner's Tracking file, never by editing its Marker; a second monitor for the same spawner on one computer prints SECOND-MONITOR. On Windows the second-monitor check does not probe the other process.
- Self-healing links: when the record-name and write-once checks pass, `record-check.py gate` repairs a broken link in a staged file Axis may edit (the index and Plan files, open Tasks, Follow-Ups and Reminders, Notes, Ideas, Memos) when exactly one target is found: the folder an older `Archive/` folder became, a record found by its identifier in the project or the archive folder, or a move Git recorded. Only the destination changes. The file is staged again and read back, and every repair is printed as `REPAIRED-LINK {path}:{line}: {old} -> {new}`; `NOT-REPAIRED {path}:{line}: {target}: {why}` names a target found but not used. Write-once records, archived files, protected (`_U`, `_X`) content, block quotes, the Guidance and coordination history are never edited, and no link is pointed into `_X` content. No repair at Permissions `Restricted`, under an alternate Git index, or in a commit that carries update, merge, split, repair or move evidence. Repairs are undone if a refusing check would then fail. `record-check.py repair-links` does the same outside the gate, and `repair-links --all` does it over every tracked file in scope for `^fix repair`; helpers may not run either. `^save` names each repair in its report. The gate's verdict and what it refuses are unchanged.
- The Fault Tolerance and Maintain Valid Links default Directives, `Practices/FaultTolerance.md` (new section Self-healing), `Practices/LinkMaintenance.md` and `^save` step 11 name self-healing: repair at once what can be repaired safely and reversibly, verify and report it. New projects get the new Directive text; an existing project whose two Directives are unchanged gets it too (next bullet), and one that edited them keeps its own text. The Fault Tolerance trigger line in `_Axis/Roles/Worker.md`, `TeamMember.md` and `TeamLeader.md` is regenerated.
- Default Directives heal: at the start that adopts an update `boot.py` replaces a Directive in `_Instructions/DIRECTIVES.md` that is byte for byte an earlier shipped default (the table `PRIOR_DIRECTIVES`; now the Fault Tolerance and Maintain Valid Links texts of 3.34 and earlier) with this release's default, in place, and lists it in one notice and a Log Event "Default Directives refreshed". A Directive the project changed keeps its text; the start that adopts the update prints one line naming it. A later start leaves every Directive as it is, so a wording you restore by hand is kept. Project-only Directives, Directives under an omit marker and Directives the project lacks (the append, unchanged) are not affected. No action for an updater beyond the usual fresh start.
- The commit check's empty-folder note now reads `NOTE: empty folder (it holds no file but .gitkeep or .DS_Store): {path}; remove it`, and a folder refused for a staged file inside it is reported once, as refused, never also noted. The adoption scan's notice now counts "folders and files left as they are" instead of "unresolved findings retained".
- Archive migration: it writes the Archive Location, and reads it back, before it moves any file. A Settings file that cannot be written now leaves everything in place, and the next start finishes. A linked `_Axis/Archive` no longer makes a second run overwrite the Setting. An unreadable cold-storage binding makes the run wait instead of being read as no binding.
- Archive: `archive.py setup` stops before it moves anything when `_Instructions/` cannot be written, or when `SETTINGS.md` is locked. `move` leaves the User's README, LICENSE, LICENCE, COPYING and NOTICE files in the project folder, and any `.gitignore`, `.gitattributes` or `.gitmodules` in a subfolder. `retrieve` never brings a file back into a host settings folder (`.claude`, `.codex`, `.gemini`, `.openclaw`, or a folder inside the project that one of them links to) or to a Git file. The Archive Location Setting's description says "a folder directly inside the project folder", as `archive.py` already required; an existing project keeps its own Settings text.
- On Claude Code, a Subproject created by `^split` now carries `.claude/settings.local.json` (which Git ignores; the paths belong to this computer) with `claudeMdExcludes` naming its parent's `CLAUDE.md` and `CLAUDE.local.md`, so its first start no longer loads the parent's entry file or shows the external-import prompt; a new project set up inside an Axis project gets the same file at Project Setup. New `_Axis/Resources/nested-exclude.py` (`apply`, `check`) writes it, keeps other keys of an existing file, and does nothing on other hosts. An existing Subproject on Claude Code gets the file at its next Main start (Start-Session Step 5). A nested project that `^split` did not create gets the file only during its own first start (Project Setup, or Start-Session Step 5), so that first start still shows Claude Code's question about external `CLAUDE.md` imports; the file applies from the next start.
- The Glossary term Guidance Digest is now Governance Digest, in the Glossary, the Specification and the Team, delegation and envelope texts. The governance list header key `guidance-sha256`, the charter field `guidance` and the codes `guidance-drift` and `guidance-unpinned` keep their names, so no record or Team charter changes.
- The Trash practice, the User Manual, the Specification and the Glossary now promise what the sweep does: an item stays in `_Trash/` through the end of the UTC day after the move, a full day at least (the sweep goes by the date in the name; earlier text said "at least 2 days"). The sweep itself did not change.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- `update-transaction.py manifest --root {the built package}` exits 0, reads the `_Instructions/` templates and accepts the 10 listed absences. The 3.34 engine on the same package exits 0. A copy whose Manifest names `_Instructions/ASSISTANT.md` as a backticked path, as 3.34 did, exits 2 and names it.
- Seats started before the update have no `key-sha256:` line and keep working without a key. Main's recipes add `--key-file`. An older Main session still open after the update is stopped by the version check at its next turn; the session that runs the update adds `--key-file` itself to its closing records (bullet above).
- Ran live on 11 December 2026: the effort sources, in six Codex sessions (no effort set; set in the configuration file; set on the command line, in `exec` and in the interactive screen, all seen; changed inside a running session, not seen) and five Claude Code runs (a session and subagents with and without an effort of their own: each saw its own). Every other change in this release was checked offline only, by tests and planted failures on disposable projects; not yet run live: a nested start on Claude Code with the exclusion file, a window left open across an update, and an update from 3.30 to this release.

## 3.34

released: 2026-12-10

update-impact: automatic

### Structural Changes

- The commit check (`record-check.py names`) no longer refuses a folder in a record family that holds no file. A folder whose whole tree holds nothing but `.gitkeep` and `.DS_Store`, and no link, is reported as `NOTE: empty folder (Git does not keep it): {path}; remove it` and the save goes on. A folder holding any other file or a link is still refused, and so are a folder named `.gitkeep` or `.DS_Store` and a folder inside an older-layout Archive folder (`_Axis/Archive/`, `_Axis/{family}/Archive/`). A file inside such a folder that is staged for the commit is judged like any other staged file.
- Monitoring: a child-Team member Marker now carries `spawned-by:` and `team:`, so the board lists it under its sponsor without `register-missing`. After a gap between turns longer than ten monitor intervals (ten minutes when no monitor has run), `turn.py` holds the monitor's 10-minute grace before it lists a seat as quiet or silent. `--check-only`, `--recover` and `--gate` keep a running grace but never start or write one. The grace file is written only as a single-link regular file in the project's own `_Temp/Context/`, never through a link, and a grace that ends more than 10 minutes after it was written is ignored.
- The agent monitor and board report an open ASK whose author has no Marker (and no tombstone under 24 hours old) once, as an ORPHAN, instead of as a question to the spawner; `--exit-on-event` no longer exits on it.
- Archiving rounds move a Team's support files first and its Job and Team records last, and only when every support file has left the project, so a support file that conflicts with a different archived file keeps the Team record and its folder together and the commit check has nothing to refuse. A `.DS_Store` never holds a round: in a Team's folder it moves with the folder and a differing one is removed from the project (the archived copy stays); a record's support folder that holds only `.DS_Store` files and empty folders no longer holds the record and is removed once the record has moved. `^retrieve` shows an archived Team, Job, Schedule or Message file and never brings it back, as the Archiving Practice says. The by-hand steps now say to remove each folder the moves left empty.
- Add `_Axis/Resources/host-effort.py`. On Codex the start-up program also reads the reasoning effort from Codex's own settings: its configuration files (user, profile, trusted project, system, managed) and, where the process table shows it, the command line that started Codex. When that effort is below medium and the agent reported more or nothing, the start is refused as at a reported low effort, and the refusal names where Codex is set. Axis shows only the effort the agent reported; Codex's setting only refuses. A configuration file that cannot be read in full is ignored. Inside Codex's macOS sandbox the command line is hidden, so a `-c model_reasoning_effort=...` or `-p` given for one session is still not seen; the floor there still rests on the reported effort.
- Add `_Axis/Resources/manifest-absent.json`: the standing list of Manifest paths a release does not ship (optional or created on demand), each with its accepted Manifest sentence. `update-transaction.py manifest --root {release tree}` reads it and checks the tree: an absent path on the list passes with its sentence shown; an absent path not on the list, or a listed path whose sentence changed in the Manifest, stops. Presence is exact and follows no link: a path ending in `/` counts only as a real folder, any other path only as a regular file with a single link, and a link anywhere on the way makes the path absent; the Manifest and the list are read only from regular files inside the tree. A list entry whose sentence holds nothing beyond its path makes the list invalid. `^update` item 7 uses it, so updates validated by this release's `update.md` no longer stop on the known absences; the update into this release is still validated by the installed `update.md`. An updater at 3.33 or earlier applies item 7's presence check to this release as follows: it accepts each path listed in the target's `_Axis/Resources/manifest-absent.json` when that entry's sentence stands word for word in the target's `_Axis/MANIFEST.md`, and stops on any other absence.
- `^fix refresh` keeps a stopped helper stopped: it deletes a stop file (`{ID}.kill`) over an hour old only when its Marker is gone, or right after deleting that Marker, and keeps it where User declines the Marker's deletion or the deletion fails. Before, the refresh deleted the stop file first, and a stopped helper whose Marker survived could write again and renew its Marker. `_Axis/Commands/fix.md` (Project refresh steps 1 and 2) and `_Axis/Practices/Markers.md` follow.
- Seven instruction files (`^retire`, `^track`, the Notes and Teams practices, Claim-Session, Displaced-Session, Lock-File) are shorter: repeated rules, history and sentences that asked no action were removed. The Notes practice now states the startup index limit that the start-up program applies: the smaller of Startup Note Subjects and Max Notes, each subject clipped to 200 characters. Nothing an agent does changes.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- `update-transaction.py manifest --root {the built package}` exits 0 with every absent path accepted; a copy without the list file exits 2 and names each absent path; a copy whose Manifest sentence for a listed path is changed exits 2 and names that path.
- After `^fix refresh` has removed a stopped helper's Marker and its stop file, the helper's next Tracking line is refused; where the Marker's deletion was declined, the stop file stays and the next line is still refused.

## 3.33

released: 2026-12-09

update-impact: automatic

### Structural Changes

- Add [Practices > Monitoring]: a spawner knows from files which seats it started are running, what each is doing and what waits for it. At spawn it writes register lines after the seat's Marker lines (`spawned-by:`, `label:`, `team:`, `work:`, `forecast-until:`, `bound:`, `quiet-minutes:`, `tracking:` and, on a re-issue, `continues:`) and a `STATUS [spawn]` line in its own Tracking file, and a `STATUS [return]` line when it closes the seat. A seat is `working` while it shows a sign of life (a new line in its own Tracking file or a changed file under its `work:` paths), `quiet` after 30 minutes without one (`quiet-minutes:` overrides it per seat), `silent` only after a status question stays unanswered for 15 minutes, and is stopped by a stop request that waits 10 minutes, then a tombstone. A seat that declares `STATUS [{scope}] waiting until {time} {what}` is not called quiet before then. A detected sleep gives 10 minutes of grace; a new seat is `starting` for 10 minutes. No new Setting. Monitoring was observed only in part on Claude Code on one Mac, where its programs have not yet run against live seats; on every other host it is designed, not observed.
- Add `_Axis/Resources/agent-monitor.py` (optional): one plain line per new event for one spawner's seats, every open item reported at its start, one cursor file in `_Temp/Monitor/`; `--once` and `--exit-on-event` exit 3 when something needs the spawner. `agent-board.py` stays read-only and gains `--spawner`, `--team` and `--tree`, the states and flags of the Practice, the last sign of life with its evidence and each open question with its age. `turn.py` prints up to six `Handle before answering:` lines for a session that has seats, and one more when its monitor has stopped making passes; nothing for a session that has none.
- Add `_Axis/Resources/seat-lease.py`: every line a seat writes to its own Tracking file through the Tracking helper renews that seat's own Marker, at most once a minute, through one shared function that `startup-state.py`, `checked-session.py` and `team-delegation.py` call; it replaces the 30-minute renewal rule of Team members. The Tracking helper also accepts a seat's own Marker that is over an hour old when it is present and has no tombstone. Another session's line never renews a Marker, and nothing renews a missing or tombstoned one. `startup-state.py track --wait-minutes N` writes the `waiting until` line.
- A spawner may stop its own seat: `startup-state.py stop --session {spawner} --target {seat} --reason {text}` writes a tombstone with `killed-by: {spawner}` after checking the seat's `spawned-by:` line. A spawner never stops another spawner's seat; the User's and a held Main's rights are unchanged. The guardrails allow the read-only board and `agent-monitor.py --once` to helpers and refuse them `envelope.py launch` and `reissue`.
- `envelope.py` carries the Monitoring habits in the TRACKING block and a time limit for long commands in AWARENESS. It adds the `--route contract-file` prompt (boundary lines, VALIDATE, AUTHORITY, one line pinning the saved contract copy by SHA-256 and the closing check; at most 3,500 bytes; Cross Examiner and Lookup keep the embedded route), the optional `TEAM:` contract part (Team ID, slot, peers, leader, growth grant), `launch` (Session IDs, Markers with the register lines, spawn lines, checked prompts and contract copies, all or nothing per seat; `--parent` adds the growth checks) and `reissue` (a new Session ID and Marker with `continues:`).
- One form of delegation: every delegation is an Axis Team of Agents. A Team of one (the default, one helper) writes only what a helper writes; a light Team has several seats on one purpose; a recorded Team (charter, Jobs, Messages) is used only for a money or runtime ceiling across launches, a scheduled Job, an Auxiliary's proposal Team, recorded positions and checkpoints, survival of the leader, or seats started as separate programs. Lookup, Cross Examiner, Wiki and Local helpers are always a Team of one with no peers and no growth. Peers are the seats with the same `team:` line; they read each other's Tracking files and Markers and ask each other `ASK [to:{peer Session ID}]`. A seat grows only by hand-over under a growth grant (starts for the whole subtree, depth at most 3, roles Worker, Lookup or Cross Examiner, a write scope inside its own, a runtime share); no seat has one by default and a seat never starts agents itself. No hold of the recorded layer applies to a Team of one or a light Team.
- [Practices > Teams] is the one Practice for handing work to agents. [Practices > Coordination] holds the rules of recorded Teams, including the plan contract, positions and checkpoints. [Practices > Agents], [Practices > Tracking], [Practices > Markers], `Start-Subagent.md`, `^track`, `^kill`, the Delegating kit and the Subagents Rule describe the one form and Monitoring.
- Add `_Axis/Roles/SeatDuties.md`: the project layer, peer, seat-habit, leading and growing duties of Worker, Team Member and Team Leader, compiled into each role text from one source. The three role rows stay.
- The Glossary defines Monitoring, sign of life, quiet limit, Team of one, light Team, recorded Team, seat and growth grant, and says an Axis Team of Agents may have one seat. The User Manual gains "Main tells you when a helper is stuck" and a paragraph on one form of delegation; the Specification gains "One form of delegation", "Monitoring delegated agents" and their evidence; the Help Index has entries for both.
- No record is rewritten by the update: each earlier spawn counts as a Team of one whose Team ID is its spawn Log, and a Marker without register lines is counted as Main's and flagged `register-missing`.
- A project Customization that names either retired Practice no longer fits; after the update it gets its own yes or no.

### Project-State Migrations

- None.

### Retired Paths

- `_Axis/Practices/Delegation.md` - replaced by `_Axis/Practices/Teams.md` (route choice, validation, staging, acceptance, retry and fallback).
- `_Axis/Practices/Collaboration.md` - replaced by `_Axis/Practices/Teams.md` (the table of working methods) and `_Axis/Practices/Coordination.md` (plan contract, positions, checkpoints and plan amendment of recorded Teams).

### Verification

- On a disposable project updated from 3.32: `_Axis/Practices/Delegation.md` and `_Axis/Practices/Collaboration.md` are gone, no file of the project cites `[Practices > Delegation]` or `[Practices > Collaboration]`, and `_Axis/Practices/Monitoring.md`, `_Axis/Resources/agent-monitor.py`, `_Axis/Resources/seat-lease.py` and `_Axis/Roles/SeatDuties.md` are present and listed in the Manifest.
- A Team of one writes the same files as a direct spawn (no Charter, Job or Message) and sends the same prompt; a spawner's stop writes a tombstone only for a seat whose `spawned-by:` names it; a seat's own Tracking line renews its own Marker and another session's line, a missing Marker and a tombstoned Marker renew nothing; a seat whose latest line says `waiting until` a time 80 minutes ahead is not `quiet` before 90 minutes; with the clock moved 12 hours no seat is `silent`; `launch --parent` refuses a child outside the grant; the short prompt stays under 3,500 bytes and a changed byte of the contract copy fails its pin.
- The Help Index, the three generated topic indexes and the Manifest agree with the files.

## 3.32

released: 2026-12-09

update-impact: automatic

### Structural Changes

- One archive folder with the project's layout: a file at `X` is archived at `{archive folder}/X`. [Settings > Archive Location] names it: a full path, a path beginning `~/`, or a folder inside the project; absent or empty means `_Archive` inside the project, created on first use. Axis never creates an archive folder outside the project; when it is not reachable, nothing moves and readers use the project alone. The archive folder outside the project is never in Git; `_Archive` is tracked like any folder unless the project kept its archives out of Git (Project-State Migrations).
- Archiving is a move: copy, compare the bytes, delete the source. It never overwrites; a different file at the destination leaves both and is reported; an interrupted move leaves at worst identical copies, which the next run tidies. The ages are unchanged except that the two cold-storage rows go. A moved Task or Snapshot loses its index row; nothing else is rewritten, and a Memo moves like any file.
- Add `_Axis/Resources/archive.py`, replacing `_Axis/Resources/archive-storage.py`: the shared lookup and the program behind `^archive` and `^retrieve` (`state`, `setup`, `plan`, `run`, `move`, `find`, `retrieve`, `where`, `note-retire`, `note-restore`, `protected`).
- The lookup, when a file is not where a path says: the path in the project; the same path in the archive folder; for a path written before this release, the path without its `Archive/` folder or a record by its name in its family folder, in either place; Git history, read-only, for one file at a time; else "not found" in one line. [Practices > References] > Finding a file describes it.
- `^audit`, the search of `^retrieve` and the counts of `^status` and `^fix` read the project and the archive folder; an unreachable archive is said once. `^status` shows one line: where the archive is, how many files it holds, whether it is reachable.
- Links never stop anything. `record-check.py links` reports `BROKEN-LINK {path}:{line}: {target}` for relative Markdown links only, ends with `{N} broken link(s)` and exits 0; bare record names and times are not checked. `gate` refuses only for record names and write-once edits; a commit prints the number of broken links among the staged files. Moving or deleting a write-once record is allowed. Removed: `correct`, `record-move`, `approve`, `links --archive`, `--range` and `--log-warnings`, the link exceptions file `_Axis/EXCEPTIONS.md`, checkpoint overrides, identifier corrections, the link warnings Logs, the archive round receipts and every other receipt except the move receipts of the project files. That move keeps writing its `Reference move` receipt Logs (now from `boot.py`), which the way back in [Practices > GIT] > Rollback reads.
- Add `_Axis/Resources/archive-migrate.py`: the migration from older archive layouts (Project-State Migrations). `boot.py` lists it as a pending item while an older layout remains; `^fix` and `^archive` run it too.
- The update installs the two new programs and moves no archived file. A reconciliation edits records in place and never moves one: a new plan that declares `archive_to` is refused at `prepare`, and a terminal Follow-Up is archived after consumption. The adoption harmonizer leaves older archive layouts to the migration.
- [Practices > Archiving] is one page and [Practices > LinkMaintenance] one short page; Commands, Practices, Rules, the Manifest, the Settings template, the Glossary and the manuals describe the one archive folder.

### Project-State Migrations

- The update itself changes no Setting and moves no file: older archive layouts and the files of the old archive machinery are preserved by the plan. After consumption, the first start runs `python3 _Axis/Resources/archive-migrate.py --root . run --session {Session ID}`. It asks nothing, waits while an update or merge is unfinished, reports one line and writes one ordinary Log when something changed. A file that cannot move stays where it is and is reported, the migration stays pending, and neither the start nor a later update stops on it.
- The archive folder, in this order: an Archive Location Setting naming a folder other than `_Axis/Archive/`; else the folder of a valid binding in `_Axis/Flags/cold-storage-location`, written with `~/` when it is under the home folder; else `_Archive`. Each choice is judged by `archive.py`'s rules: a Setting it refuses (a `..` path, the project folder or a folder holding it, a record or protected folder, a folder inside another folder of the project, a Setting written twice or with two values) moves nothing, stays as written and is named in the line; a binding it refuses falls to `_Archive`. A value naming `_Axis/Archive/` in any letter case or path counts as unset. Settings with CRLF line ends are read like LF and written back in their own line ends. The migration writes `### Archive Location` in the template's shape with that value, removes `### Cold Storage Location` and `### Archive in Git` (for an older external Archive Location, once its old layout has nothing waiting), and replaces the first sentence of the `### Archiving` description when it names the older layout. Every other value is preserved.
- Moves, each to the same path in the archive folder: every file in `_Axis/{Family}/Archive/` and `_Memos/Archive/`, without its `Archive/` folder; `_Axis/Archive/{Family}/x` to `{family folder}/x` (a file directly in `_Axis/Archive/` keeps its path); older merge imports `_Axis/Archive/Imports/{transaction}/{Family}/x` to `{family folder}/x`, with no Imports folder; the files of each cold-storage card in `_Axis/ColdStorage/`, from `{bound folder}/AxisCold/{card}/{original path}` or, for `layout: legacy`, from `{bound folder}/{existing path}`, to the original path without its `Archive/` folder; and the records of an older external Archive Location in its old layout, `{folder}/{Family}/x` to `{folder}/_Axis/{Family}/x` (record files and their support folders only; other files there stay). The same bytes at the destination count as done; different bytes are a conflict: both stay and are reported. A linked `_Axis/Archive/` or `Archive/` folder, or a link inside the archive folder on the way to a destination, is never followed: those files stay and are reported.
- Deleted into `_Trash/{date}--Archive-migration/` once their files have moved: each card with its support folder, the `COLD.md` catalogues, the binding, `_Axis/EXCEPTIONS.md`, `_Axis/archive-moves-*.json`, `_Axis/Archive-Holds.json` and `_Axis/Archive-Operation.lock/` when no operation holds it. Emptied older `Archive/` folders and `_Axis/Archive/` with its `.gitkeep` are removed, and so are the bundle's manifest and its emptied folder in the bound folder.
- `.gitignore`: the update keeps the archive and binding lines (the engine refuses a plan that drops one), and the migration removes them once no older archive folder, card or binding remains. When the archive folder is `_Archive` and the project kept its archives out of Git (Archive in Git `false`, a `.gitignore` line ignoring an older archive folder or any folder named `Archive`, or Git ignoring an older archive folder), one line `_Archive/` is added before the first file moves there, so the owner's choice holds; otherwise `_Archive` is tracked. While `.gitignore` cannot be read, nothing moves into `_Archive` and the Settings wait.
- Logs written by the old machinery stay and leave by the ordinary age. Completion receipts in `_Axis/Updates/` that bind an earlier archive move stay valid.

### Retired Paths

- `_Axis/Resources/archive-storage.py` - replaced by `_Axis/Resources/archive.py`.
- `_Axis/{Family}/Archive/`, `_Memos/Archive/` and `_Axis/Archive/` - replaced by the same path in the archive folder ([Settings > Archive Location]); the migration moves their files.
- `_Axis/ColdStorage/`, the `COLD.md` catalogues, `{bound folder}/AxisCold/` and `_Axis/Flags/cold-storage-location` - replaced by the archive folder; the migration moves the files and removes these.
- `_Axis/EXCEPTIONS.md` - none: links are reported and never block. Removed by the migration, never by the update.
- `_Axis/archive-moves-*.json`, `_Axis/Archive-Holds.json` and `_Axis/Archive-Operation.lock/` - none: only finished records move, and the path says where.

### Verification

- On a disposable project updated from 3.31 with family `Archive/` folders, `_Axis/Archive/`, a bundle and a legacy cold-storage card with their binding, the old Settings and the archive lines of `.gitignore`: the update plan names no archive path, the first start runs the migration, every archived file is at its path in the archive folder, the old Settings and leftovers are gone, `python3 _Axis/Resources/archive-migrate.py --root . status` says nothing to do, and a second run changes nothing. With the archive folder unreachable, nothing moves, the start completes and the migration stays pending.
- A commit with a broken Markdown link in a staged file succeeds and prints the count; an edit to a write-once record, a new record with an invalid name and a plaintext secret still refuse; moving a write-once record to the archive folder is allowed.
- `python3 _Axis/Resources/archive.py --root . where --path {path}` finds an archived record in the archive folder, and a link written with an older `Archive/` folder through the lookup.
- A plan that declares `archive_to`, or whose `.gitignore` drops `_Axis/Flags/cold-storage-location`, is refused at `prepare` with nothing written.

## 3.31

released: 2026-12-08

update-impact: automatic

### Structural Changes

- Rename the `^board` Command to `^track` (`_Axis/Commands/track.md`), with `^tracking` as an alias; `^board` is retired and no longer recognized. The optional helper keeps its `_Axis/Resources/agent-board.py` file name.
- Add a Principle in `_Axis/PRINCIPLES.md` and a checklist line in `_Axis/RULES.md` requiring agents to keep working knowledge in Axis records rather than relying on host memory; shorten the duplicate rule in `_Axis/Practices/Agents.md` to a one-sentence pointer.
- Notes can be retired, excluded from archive searches and restored with `^retrieve`. Max Notes defaults to 5000. Startup reads a bounded number of newest live subjects.
- Check reported effort before admitting Main, Auxiliary or an Assistant on a private or shared channel. Refuse none, minimal, off, fast and low. Refuse Main at any effort when its model ID contains haiku, mini, nano, flash-lite, small or tiny as a whole name part, ignoring case. Unknown effort is disclosed at Main startup.
- At every Permissions level, ask the owner before replacing a Main idle for at least one hour. Bind the answer to its Session ID and exact last activity. Elapsed time never authorizes takeover. Beside a recently active Main, an eligible start joins as Auxiliary. Scheduled, unattended and group starts leave an idle Main in place.
- Hold other Main turns during handover. Recheck the approved incumbent before publishing the new session-id. Verify publication before removing its old record. A renewal after publication cannot reclaim Main.
- Add `startup-state.py clear-start` for the held Main to clear an abandoned, unpublished start with owner approval. Ordinary admission clears a verified stopped starter whose Marker is gone, reports it and resumes the normal decision.
- Add `_Axis/Commands/retire.md`. From an eligible second window or the owner's private Assistant channel, `^retire` previews another Main and requires a second owner message with a single-use code.
- Tell a displaced window what the records establish and give its three choices. After a recorded retirement, offer a new start.
- When effort drops below the floor on a writing turn, renew the lease, retain the role and suspend shared work. Offer to raise effort, open an eligible session or continue read-only.
- Write one `Reference move` Log and one tracked `_Axis/archive-moves-*.json` list before the first move of a nonempty archive round. Reject duplicate claims and conflicting destination bytes. An interrupted round verifies and reuses the pair.

### Project-State Migrations

- In `_Instructions/SETTINGS.md`, only when crossing this release, copy the complete Max Notes block from the shipped Settings if absent or below 5000. Append it to Application Settings if absent. Read a thousands separator as part of the number (5,000 equals 5000). Report each increase in one line: `Max Notes raised to 5000.` Keep values of 5000 or higher. Add Startup Note Subjects after Max Notes with value 250 if absent. For each block written, copy its heading, Description, Range and Value exactly as shipped. Preserve all other values. Do not repeat this migration on later updates.
- Preserve existing session identities, stop records and single-file move receipts. Create a round list only for a new nonempty archive round.

### Retired Paths

- `_Axis/Commands/board.md` - replaced by `_Axis/Commands/track.md`.

### Verification

- On the live project check Max Notes, Startup Note Subjects and the read-only index from `python3 _Axis/Resources/startup-survey.py --root . notes`. Verify retirement, history search and exact restoration only on a disposable copy.
- On a disposable project check low and unknown effort, fresh and changed takeover answers, publication on either side of a renewal, recovery of an interrupted start, both retirement turns, the displaced notice and a mid-session effort drop. Interrupt a nonempty archive round and verify the retry uses the same Log and list.

## 3.30

released: 2026-12-04

update-impact: automatic

### Structural Changes

- Add the optional assistant Axel for email, WhatsApp and SMS: `_Axis/Resources/Axel.md`, `Template-Assistant.md`, `assistant-accounts.py`, the `axel-*` resources (among them `axel-connectors.py`, `axel-project-owner.py` and the bundled `axel-openclaw/` gateway service), and the Commands `^axel` and `^openclaw`. A Gmail route works through the owner's Google sign-in within the transport profile's browser; nothing is registered with Google. Configure each participating project and qualify a route before live use.
- Project channel setup records dedicated email, WhatsApp and SMS accounts and provider sign-in instructions in the optional assistant preferences.
- An assistant's mailbox is open to anyone: every inbox message is read and captured in the route's home project. Only mail from the verified Project Owner (the address in `_Axis/Secrets/Project-Owner.md`, verified by the provider's SPF, DKIM and DMARC) carries instructions; all other mail arrives as data with facts about its sender and audience. On WhatsApp and SMS the Project Owner is the number in that file, verified by the provider; a text message cannot authorize spending, deleting or sending to others until the owner confirms by email or at the desk. On WhatsApp and SMS a one-to-one text message from any other number is read and captured the same way as data. Held: group conversations, text with media, a location or a voice note, and every text message while the Project Owner file is missing. Another WhatsApp sender is never answered.
- Ship the connector Plugins in `_Axis/Plugins/`: `axis-gmail/`, `axis-sms/` and `axis-whatsapp/`, switched off. A route serves only while its Plugin is enabled and approved in the project's `PLUGINS.md`. Each Plugin's `Replies` (`owner-only`, `with-approval`, `by-rules`) and the Gmail Plugin's `Answer unverified mail` (`never`, `by-setting`) decide at the send boundary whether anyone but the verified Project Owner is answered; the defaults are `owner-only` and `never`. The owner rules stay in the core for every connector, a user's own included. Mail works with Gmail only. Set-up by an operator at a terminal is unchanged. The assistant preferences template has Email, WhatsApp and SMS sections.
- The Settings practice states where a project's choices are kept.
- Memos have a new standard shape ([Practices > Memos]): dated update lines under the header's Updated field, an Executive Summary first, Decisions needed last but one with three boxes for each decision (Approve, Reject, Revise), and a closing Additional Comments/Instructions section. Existing memos keep their shape, and replies in them are read as before.
- Plugins and Customizations, two separate ideas ([Practices > Plugins], [Practices > Customizations]). A Plugin is a folder `_Axis/Plugins/{name}/` with `PLUGIN.md` (checked data `plugin-schema: 2`, kind `tool` or `connector`, optional `start:` step and `settings:`); names starting `axis-` ship with Axis, switched off. A Customization is `_Axis/Customizations/{name}.md`, instructions agents follow in place of named shipped text; rewrites are not supported in this release. The project's lists `PLUGINS.md` and `CUSTOMIZATIONS.md` in `_Axis/` say which are on, with each Plugin's settings; one counts only while its `Approved:` pointer names a Main Log that holds the enable line for its present fingerprint, and an edited one is off until enabled again; `plugins.py renew` enables again after an update the shipped Plugins that were on. New Commands `^plugins` and `^customizations`; new helper `_Axis/Resources/plugins.py` with `state(root, name)` for other programs. Start-up reports both lists in one line, silent on shipped Plugins that are off, then starts usable Plugins' start steps after admission in a detached process that it does not wait for, under their time limits; `turn.py` reports the result on the next turn. Helpers may not write the folders or the lists. The Axis project does not write, review, test, sandbox or support a user's own Plugins and Customizations.
- The Axel and OpenClaw guided commands have install aliases (`^install axel`, `^install openclaw`). Keep existing project assistant preferences, append explicitly requested logical operations only, and recheck actual host qualification before effects.
- Add project operation grants in `_Axis/SURFACES.md`, versioned group-audience evidence, placement fencing and typed wake handling. Legacy private routes retain their existing representation. New mappings start pending.
- Add file-backed Axel thread inspection, exact channel routing and scheduled assistance. The project can create `_Axis/THREADS.md` as a rebuildable index. `Axel` and `Assistant` resolve to the Assistant session role. Dedicated private connectors can retain an authenticated incoming message while the project is closed. An optional host supervisor handles a project-bound wake under a separate owner mandate.

### Project-State Migrations

- `_Axis/Secrets/Project-Owner.md` (manual, only for a project that uses the assistant on a channel): Main writes it on the Project Owner's word at the desk with `python3 -B _Axis/Resources/axel-project-owner.py --root . write`; without it no message carries the owner's authority, WhatsApp and SMS routes hold, and the route status says `missing`.
- Preserve existing `_Axis/AxelFilings/` and `_Axis/Flags/axel-revoked-*` on transfer or update. Projects create these records only when the owner files private material or withdraws a project-wide channel identity.
- On Axel setup, create `_Instructions/ASSISTANT.md` from the service-preference template only if absent. Preserve project instructions, role declarations, channel rows, Message identities and prior authorship. Older exchanges without a verified thread remain available in the legacy view.

### Retired Paths

- None.

### Verification

- The project's lists `PLUGINS.md` and `CUSTOMIZATIONS.md` in `_Axis/`, the folder of Customizations and every Plugin folder not named `axis-` keep their bytes through the update.
- Exercise the private home, bound group, late replies, parallel and nested delegations, revised briefs, recovery after duplicate delivery and one closed-project routine on disposable projects. Qualify real channels with their owner.

## 3.29

released: 2026-12-03

update-impact: automatic

### Structural Changes

- Consolidate maintenance under `^fix`. Add the preview-first `^rebase` local history transaction. Simplify terminal loading, startup and reply banners. The terminal footer uses the displayed project name followed by ` - READY:` or ` - STOPPED:`.


### Project-State Migrations

- Translate editable scheduled instructions and host bindings from `^doctor`, `^repair`, `^refresh`, `^validate`, `^clean` to `^fix`, `^fix repair`, `^fix refresh`, `^fix validate`, `^fix clean` respectively, preserving arguments and grants. Report external bindings to their owner. Preserve historical records.

### Retired Paths

- `_Axis/Commands/doctor.md` - now `^fix`.
- `_Axis/Commands/repair.md` - now `^fix repair`.
- `_Axis/Commands/refresh.md` - now `^fix refresh`.
- `_Axis/Commands/validate.md` - now `^fix validate`.
- `_Axis/Commands/clean.md` - now `^fix clean`.

### Verification

- None.

## 3.28

released: 2026-12-01

update-impact: automatic

### Structural Changes

- `_Axis/Commands/update.md`, item 10, bullet Project files: the update preview states the way back that [Practices > GIT > Rollback] gives for the move, which deletes nothing. Release 3.27 named a way back there that ended by removing the files of `_Instructions/` the checkpoint never tracked; followed to the letter it could remove User's own untracked files.
- Way back behind the move of release 3.27, as [Practices > GIT > Rollback], the User Manual and the Specification give it from this release; it replaces the way back in the section of release 3.27: delete nothing and finish in one sitting, because `_Trash/` is swept after two days. Checkpoint the current state, and stop when that cannot be done; note each `Reference move` Log with reason `Project files to _Instructions`, because the restore removes them; move every file in `_Instructions/` that the checkpoint taken before the update does not track to one dated folder in `_Trash/`, each at its own path inside it; restore that checkpoint as a new commit; then put back from that folder each file a noted Log names as target whose source the checkpoint does not track, at that source, and into `_Instructions/`, at its own path, every file no noted Log names. Without Git the only way back is a backup. The way back of release 3.27 left a file User made in `_Instructions/` after the update in `_Trash/`, kept no paths there, and did not say to finish before the sweep. `_Axis/Practices/Trash.md` names this one use of `_Trash/` for live files. No program changes.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- The way back as each text tells it ([Practices > GIT > Rollback], this section, the User Manual and the Specification; `_Axis/Commands/update.md` names the first) keeps every file of User's on a trial project and leaves none of them only in `_Trash/`; a search of every text of the release finds no way back that removes files of `_Instructions/`; and each way-back passage equals its pinned text; a check fails when one changes, until an independent review renews its pin.

## 3.27

released: 2026-11-30

update-impact: automatic

### Structural Changes

- The reserved root folder `_Config/` becomes `_Instructions/`, and the User's own file `INSTRUCTIONS.md` becomes `GUIDANCE.md`. `_Instructions/PROJECT.md`, `_Instructions/PLAN.md`, `_Instructions/INITIATIVES.md`, `_Instructions/TASKS.md`, `_Instructions/GUIDANCE.md`, `_Instructions/SETTINGS.md`, `_Instructions/MINDSET.md` and `_Instructions/DIRECTIVES.md`, with any further file a project keeps in that folder, are together the Instructions of the project. A new project ships the eight in `_Instructions/`. An `_Instructions` folder a project already has is used when it holds none of the eight, and its other content is left untouched.
- Guidance, programs and the entry file name the files in `_Instructions/`; `AGENTS.md` names `_Instructions/GUIDANCE.md` and stays within its byte cap; the two pointer files are unchanged.
- Every program that read a project file at two places reads it at three, newest first: `_Instructions/`, then `_Config/` and `_Axis/`, where the Guidance is still `INSTRUCTIONS.md`. Two differing copies remain an error, never a choice. The commit check resolves a link to an earlier place of a moved file as a historical link while the file is at its new place; the guardrails hook protects all three places and refuses helpers the Guidance at each; a nested project is recognized with its Project file at any of the three; `^merge` refuses a source or continuing project that still holds a project file in `_Config/` or `_Axis/`. While a project file is in `_Config/` or `_Axis/`, or an update waits for adoption, no role other than Main is admitted.
- The updater files change, so the update runs in two steps, new updater first. The new updater looks before it writes: a project whose files cannot be moved is refused before any change, with each path named.
- `_Axis/Resources/boot.py` looks at the project files at the beginning of every start, before the session is claimed, and moves them in a Main start after any update is adopted. The Flag `_Axis/Flags/config-move` keeps its name and marks a move that did not finish; the next Main start completes it. `_Axis/Resources/Move-Project-Files.md` is the same look and move by hand, for a start without Python; `_Axis/Resources/Boot-Manual.md` step 2 and `_Axis/Resources/Entry-Protocol.md` send a project that still holds a project file in `_Config/` or `_Axis/` to it.
- `.gitattributes` gains `_Instructions/*.md text eol=lf`; its `_Config/*.md` line stays for the files there before the move.
- The Dashboard reads the project files from `_Instructions/`, and answers a request for the same name in `_Config/` (a page loaded before the move) from the same place.
- New Command `^doctor` (`_Axis/Commands/doctor.md`): checks the project's health, explains it in plain words, proposes a treatment in a fixed order (`^repair`, `^archive`, `^clean`, `^validate`, `^renew`, then a sweep through `^refresh`) and runs only the steps User approves; `^doctor check` shows the diagnosis and changes nothing. Main runs it; an Auxiliary Agent may run `^doctor check` and send the diagnosis to Main by Message.
- New Command `^repair` (`_Axis/Commands/repair.md`): mends record names, indexes, links, finished Follow-Ups and Reminders left live, the form of the entries in `_Instructions/` and the Wiki through `^wiki lint`, without changing meaning; it reports stray files and never moves them. It runs the existing procedures of `^refresh` steps 5 to 8 and [Practices > LinkMaintenance] and does not restate them.
- New Commands `^clean`, `^validate` and `^renew` (`_Axis/Commands/clean.md`, `validate.md`, `renew.md`), Main only: `^clean` takes history and commentary out of instruction text and keeps every rule; `^validate` questions rules, Settings, Directives, Tasks and holds on evidence and applies only what User decides; `^renew` renews the Instructions with User at one of three depths (tidy, redraft, restart) behind a checkpoint.
- New Command `^retrieve` (`_Axis/Commands/retrieve.md`): finds what was put away in the Archive, in cold storage or in an older archive place and brings an item back only on User's word; reading put-away material never needs it. `^restore` stays the alias of `^resume`.
- `^archive` now shows the state of the Archive, cold storage and the older places first, can run one round by a rule User approves (`--before`, `--family`, `--unnamed`, `--keep-named-in`; the run is bound to the approved plan's digest), guides the first choice of cold storage, and offers to retire Archive Location and Archive in Git once their content is moved or cataloged. `_Axis/Practices/Archiving.md` is rewritten around one model: the Archive (each family's `Archive/` folder) and cold storage (one folder outside the project chosen by User), with one catalog.
- Put-away material is read where it lies: the Archive directly, cold storage in its bound folder when that folder is reachable, read-only, with the file's SHA-256 compared with its card before the content is relied on; nothing is copied into the project to be read. When cold storage is not reachable, the agent says so and answers from the catalog. Ordinary work reads live folders and, where it must know what was put away, names and sizes in the Archive and the cold cards; four checks also open archived files in the project (the link check, the default `^audit` scope, `^status` for an archived Review Memo, and the start-up offer to sort the Guidance), as do the coordination helpers for archived coordination records and the move of the project files for its receipts; none reads cold storage, except that the link check and the default `^audit` scope still read an Archive Location folder outside the project, also once it is bound as cold storage, until that Setting is retired. `_Axis/Practices/Archiving.md` gains the section Reading what was put away.
- `^audit` gains the scope `maintenance` and a Weight check (what an agent reads at start, the size of each file of the Instructions, records live and archived, finished work never put away, large files, scratch and trash, the archive binding and keep-list, stray files). `^refresh` points to `^doctor` and `^repair`; none of its steps is removed.
- New Practices `_Axis/Practices/Maintenance.md` (rules every maintenance command follows: show first, lose nothing, the keep-list `_Axis/Archive-Holds.json`, sizing, the run folder `Maintenance/{YYYY-MM-DD} {command}/`, one report, plain requests) and `_Axis/Practices/Renewal.md` (judging and rewriting instruction text, questioning rules, review conditions, the three depths). Both are listed in `_Axis/PRACTICES.md`.
- A plain request to check, mend, tidy, put away or renew the project reaches the maintenance commands through the Practices index: its entry for [Practices > Maintenance] loads that practice for such a request, and the practice's table of plain requests names the command, with the same confirmations. [Practices > Directives] adds the optional last line `Review when: {condition}.` for a Directive made for a passing situation.
- New optional helper `_Axis/Resources/project-health.py`: read-only weight and upkeep measures for `^doctor` and `^audit`; every measure can be taken by hand. `_Axis/Resources/archive-storage.py` gains `state`, `find`, `locate` and the rule terms, and lists each file's subject on new cold cards; `locate --id {identity or path} [--verify]` says, without writing, where an item lies and whether it is reachable now, printing a cold path for the terminal only.
- The template `_Instructions/SETTINGS.md` describes Archiving, Cold Storage Location, Archive Location and Archive in Git in the new terms; their values and ranges are unchanged.
- User Manual, Specification, Help Index, Glossary and Manifest describe the maintenance commands: User Manual sections Project maintenance and Keeping the Instructions clear and a rewritten Archiving policy and cold history; Specification sections Maintenance and Renewing the Instructions and a rewritten Archive section; Help Index topics Project health and maintenance and Cleaning and renewing the Instructions; a Glossary topic Maintenance.
- `_Axis/Resources/coordination.py` ignores an entry of an Axis Team of Agents' record folders that is not a record - a `.DS_Store`, `Thumbs.db` or other system file, an editor backup, another name, a stray folder, a `.gitkeep` that is not empty - names it once per run on stderr and under `ignored` in the command's result, and continues. A file with a record's name that is not a record, two records with one identity, and a link, folder or pipe with a record's name are still refused; a pipe is refused at once instead of being waited on. In a published work folder of a Team, operating-system files are ignored and reported in the same way, any other unlisted file is still refused, and a read of a published revision returns only the files its manifest lists.

### Project-State Migrations

- The project files (automatic, at the first Main start after the update, never in the update transaction), from `_Config/` (releases 3.22 to 3.26): `boot.py` moves each of `SETTINGS.md`, `INSTRUCTIONS.md`, `MINDSET.md`, `DIRECTIVES.md`, `PROJECT.md`, `PLAN.md`, `INITIATIVES.md` and `TASKS.md` that is in `_Config/` to `_Instructions/`, in that order, `INSTRUCTIONS.md` arriving as `_Instructions/GUIDANCE.md`; then every other file of `_Config/` to the same place in `_Instructions/`, in subfolders too, and each folder of `_Config/`, an empty one included. It records one `Reference move` Log per file. `_Config/` is removed once empty. In a moved Markdown file a link destination changes only where it would otherwise stop leading to the same file: `INSTRUCTIONS.md` becomes `GUIDANCE.md`, and a destination written through `../_Config/` leads to the new place.
- From `_Axis/` (before 3.22): the eight move straight into `_Instructions/`, in the same order, with one `Reference move` Log each, and no `_Config/` is made. Link destinations are rebased as release 3.22 did: one that does not begin with `../`, `/`, `#` or a scheme, and is not the name of one of the eight, gets `../_Axis/` in front; a link to `INSTRUCTIONS.md` leads to `GUIDANCE.md`.
- In the Guidance only link destinations change, by the same rules; its words are never changed, and the start-up notice says how many destinations were adjusted.
- Links to the moved files (same start): in open Tasks, open Follow-Ups, open Reminders, Notes, Ideas and live Memos they are rewritten to the new place; the `blocks:` field of open Follow-Ups and the `target:` field of open Reminders follow. Write-once records and archived Memos keep their text: their links to `_Config/` or `_Axis/` resolve through the move receipts and the table of the three places, as historical links that warn and never refuse a commit while the file is at its new place; a link whose file is gone is a broken link.
- Earlier paths written as text (same start): in `DIRECTIVES.md` and `SETTINGS.md` each `_Config/{name}` and `_Axis/{name}` of the eight, such as `_Config/TASKS.md` in a default Directive, becomes `_Instructions/{name}`, `INSTRUCTIONS.md` becoming `GUIDANCE.md`, in code spans too; a longer path that contains one, such as `../_Config/TASKS.md`, and everything else in the two files stay as they are, and the start-up notice gives the count per file. In the other six project files, the Guidance included, such mentions are not changed: the notice counts and lists them; correct them by hand where they matter. The notice also lists link forms the move could not follow (reference definitions, destinations with a title or a space, HTML), links rewritten inside code, and each entry of `_Axis/EXCEPTIONS.md` that names a moved file.
- A file in two or three places: identical copies leave the newest, the one in `_Instructions/` when there is one, and send each older copy to `_Trash/` without a receipt; different copies stop the start before anything is written, and the message names both paths and, when a move receipt proves it, which copy is in use. Keep one copy and remove or rename the other, then start again. A `_Config/GUIDANCE.md`, in any letter case, beside a Guidance still to move stops the start the same way, because both would arrive as `_Instructions/GUIDANCE.md`. Where the file system ignores letter case, any other name that differs from a project file's name only in letter case stops the start too; where it does not, such a file is User's own.
- A stray or unknown entry of `_Config/` (a hidden file such as `.DS_Store`, a link, a private `_X` or `_U` name, a name with `[`, `]`, `*`, `?` or `\`, a folder that holds another project) is left where it is and reported; the move continues, and `_Config/` stays, named in the notice with what it holds. A name that differs from `_Instructions` or `_Config` only in letter case, or either of them as a link or a file, stops the start before anything is written.
- Preserved: every byte of every moved file apart from the link destinations and, in the Directives and the Settings, the earlier paths named above; each file's permission bits; every record's text apart from the editable records and fields named above. Modification times of the moved files are not kept.
- The start that adopts the update commits the move with the adoption checkpoint; a move made at a later start is committed before ordinary work as `axis: move project files to _Instructions`. Restart a Dashboard server that was started before the update.
- Way back: the move alone has none, because the next start moves the files again. To leave this release, first note each `Reference move` Log with reason `Project files to _Instructions`, because the restore removes them; then move every file in `_Instructions/` that the checkpoint taken before the update does not track to `_Trash/`, then restore that checkpoint; put back from `_Trash/` into `_Config/` each file a `Reference move` Log with reason `Project files to _Instructions` names as target whose source the checkpoint does not track, and into `_Instructions/` each file that was there before the update. Delete nothing. Without Git the only way back is a backup.
- Limit - another computer on an older release: with Remote Freshness `auto`, its start receives this update in the middle of its own start and then looks for the Settings at the old place. That one start is interrupted; nothing is lost. On every other computer, receive the update before starting Axis there, or recover the interrupted start under `_Axis/Resources/Lock-File.md` > Quiescent Recovery.
- Limit - the move reads each file of `_Config/` whole; a very large file there moves only where memory allows.
- Directives: this release adds no default Directive; `_Instructions/DIRECTIVES.md` changes only by the earlier paths named above.
- Nothing else changes in an existing project: Settings, records, the Instructions and existing cold cards stay as they are, `Maintenance/` is created only by a maintenance run that changes something, and nothing moves until User runs `^archive` or `^doctor`.

### Retired Paths

- `_Config/`, `_Config/PROJECT.md`, `_Config/PLAN.md`, `_Config/INITIATIVES.md`, `_Config/TASKS.md`, `_Config/INSTRUCTIONS.md`, `_Config/SETTINGS.md`, `_Config/MINDSET.md` and `_Config/DIRECTIVES.md`: replaced by `_Instructions/` and the files of the same names in it, `_Config/INSTRUCTIONS.md` by `_Instructions/GUIDANCE.md`. The update transaction removes none of them; the first Main start after the update moves them, as Project-State Migrations describe.

### Verification

- After apply and before the restart: every project file is still where it was, and the transaction created nothing in `_Instructions/`.
- `AGENTS.md` names `_Instructions/GUIDANCE.md` and keeps its terminal marker and byte cap; both pointer files match all 13 bytes.
- The merged `.gitattributes` carries `_Instructions/*.md text eol=lf`.
- After the first Main start: no project file remains in `_Config/` or `_Axis/`; `_Config/` is gone or holds only the entries the notice names; each moved file has one `Reference move` Log; `_Axis/Flags/config-move` is absent or `cleared`; the checkpoint passes the commit check; and a second start reports no move.
- `compile-doc-index.py --check` reports no problem: every new Command is named by a Help Index topic, the new User Manual and Specification headings are linked, and the three Topic Index tables equal the tables derived from the Help Index.
- The Table of Commands, Practices Index Sync, Manifest, Command STOP Terminators and Command Logging checks pass for the seven new and changed command files and the two new Practices; `test-directive-sync.py` passes with the template and the managed Directive file carrying the same Directives, those of 3.26 with their paths in `_Instructions/`.
- A Team run with `.DS_Store`, `Thumbs.db`, an editor backup and a stray folder planted in its record folders finishes and its report names them, and a damaged record is still refused (`test-coordination-stray-files.py`, `test-coordination-artifact-strays.py`).

## 3.26

released: 2026-11-29

update-impact: automatic

### Structural Changes

- Session ID line and banners (User design of 26 November 2026): a new session's first reply starts with `SID_{Session ID}` and one blank line on every surface, and `turn.py` prints that line after every `OK` of a role with a reply frame. The startup banner, the per-turn banner and `^status` print `> `-prefixed lines between dividers of 27 hyphens, without a fence: the startup banner's rows are Time (the project's time zone), Project, Folder (the name only), Model (with the effort when known), Agent (`Main v{version}`), Context and Status; the per-turn banner's rows are Project, Model and Agent. Terminal replies end with `> /{Folder}: (READY)`, `> /{Folder}: (READY) - Working in background...` or `> /{Folder}: (STOPPED)`. WhatsApp, SMS and equivalent channels open every message with three plain lines (`A X I S   W O R K F L O W`; the role, version and model; the Project name) in place of 3.25's title and Project name, and a declared role gets those lines from `boot.py`. The entry file's loading notice takes the `> ` divider form on terminals and stays the bare title on messaging channels. `boot.py` takes `--effort`; `turn.py` takes `--model`, `--effort` and `--interaction` and hands over the filled-in banner and status line each turn; `^status` adds the Folder, Agent, Effort, Notes, Ideas and Snapshot rows and indents its sections three spaces. The rule line "Mark final replies, never terminal progress" replaces "never progress". Each turn an agent compares its remembered Session ID with the latest `SID_` line; on a mismatch Main runs the read-only `turn.py --recover-id`, which adopts an ID only when exactly one live Main record for this project and host matches the `session-id` Flag and the remembered copy (the transcript copy only when there is no remembered copy) and any binding of this host session names it, and otherwise asks; the context hooks' Card starts with the `SID_` line. A stopped notice starts with the `SID_` line of the session that stopped. The short `^status` text is bounded by its section caps (at most 71 lines), which replace its former one-screen bound of under 45 lines.
- Dashboard stop and restart: `_Axis/Dashboard/server.py` writes a server record, the new per-machine Flag `_Axis/Flags/dashboard-server` (gitignored through the generated block, never served), checks it about once a second and stops itself when it becomes a stop request naming its token, is removed or names another token; it removes its own record when it exits cleanly. The new `--stop` mode starts no server and prints one line, `none`, `stopped`, `stale`, `unconfirmed` or `error` (a record that is a link, a directory, oversized or unreadable is never followed or changed); it asks only a listener on the recorded loopback port that proves the record's token (an HMAC answer to a fresh challenge on `HEAD /_Axis/Dashboard/project-path`, which adds no route or method), and never sends a signal or stops a process. A server start stops a live server of the same project first. `^dashboard` runs `--stop` before it starts a fresh server, and Main's `^shutdown` runs it before removing its Marker. A server started by an earlier release writes no record; User closes it as before.
- Roles, Worker and Channels: the name Axel belongs to the Assistant alone; Main greets as the Main Agent of the project, Auxiliary Agents and Observers greet by their role, and Subagents stay unnamed. The Group Agent role is removed: an Assistant now works on private and shared channels, and its row in the channel table (`_Axis/SURFACES.md`, unchanged) decides which. Read scope `project` makes a private channel, where the Assistant has its full rights; a list of folders makes a shared channel, where every message, the User's included, gets the participant rights a Group Agent had (no started agents, no outbound tool beyond its own chat, reads only in the channel's folders and the Axis workflow files, no `^status` or `^brief`, `^memos` lists nothing). No installed host tells the guard who sent a message, so full-rights work belongs on the User's private channel. On Claude Code the launcher and the hook give a row they cannot read the shared-channel limits; admission still refuses a missing row. `_Axis/Roles/Assistant.md` holds both profiles; the shared-channel notice reads "An Assistant on a shared channel is serving this project" and its Logs are signed `by: Assistant`. One Worker role replaces General and Worker: `_Axis/Roles/Worker.md` carries General's guard, the `GENERAL` envelope token and the Job duties, the Scheduler starts a Worker for a Job attempt and Main starts one for a Task or other work, and Jobs and Tasks are unchanged. "Channel" is the Glossary and Practice term for how the User or other people reach an agent: `_Axis/Practices/Surfaces.md` is renamed `_Axis/Practices/Channels.md`, with a "Role and Channel" section. Identifiers keep the word surface (`surface:`, `AXIS_SURFACE`, `axis --surface`, `_Axis/SURFACES.md` and its columns), and the envelope token `GENERAL`, the agent type `axis-general`, the OpenClaw key `groupAgents` and the Marker subject `Group Agent: ` stay. New option `_Axis/Resources/OpenClaw/group-check.py --root {project}`: it refuses (`private_row_in_group`) a group entry that declares Assistant or Group Agent for a channel whose row gives the whole project while anyone besides the owner can write in groups, and reports a declared channel without a readable row as Unverified (`row_unverified`); the OpenClaw steps and `^audit openclaw` run it with `--root .`.
- Boot follow-ups of the declaration check: `boot.py --finish-adoption {Session ID}` completes a start only when an adoption is waiting for that same start, and otherwise stops with nothing written; the take-over command that the `ASK` line prints carries the start's `--interaction` value, and `--undeclared` when the start had it; a Project line of spaces only shows `Not set` in Main's channel banner and in the declared opening.

### Project-State Migrations

- None written. The updater rewrites no declaration, channel table, OpenClaw plugin configuration, Marker or `.claude/agents/` file; old forms keep working as read: `Axis role: Group Agent` and a `Group Agent` table row mean an Assistant on a shared channel (refused with `surface_mismatch` against a `project` row); `groupAgents` lists Assistants on shared channels; `General` in envelope tooling means Worker; `Subagent: General` Markers, the `axis-general` agent type and Logs signed `by: Group Agent` stay valid; a session started before the update as a Group Agent gets `VERSION CHANGED` at its next turn, as every version-bound session does after an update, never `LOST LEASE`. A helper whose contract names `_Axis/Roles/General.md` by SHA-256 and re-reads it after compaction finds it missing and stops with what it has; Main re-issues it. An existing row `| {channel} | Assistant | {folders} |`, which gave the private Assistant rights with that read scope, now makes a shared channel with the participant rights; where only the User uses that channel and it should keep the full rights, the User asks Main to set its read scope to `project`. Nothing else is required of the User. A `.claude/agents/axis-general.md` installed earlier keeps the same limits; `^install guardrails` skips a helper file that differs, so to take the shipped text, remove that file first and re-run it. On OpenClaw, reload the `axis-guardrails` plugin or restart the Gateway, as `^install guardrails` describes: until then the running plugin finds no `GroupAgent.md` and gives the agents in `groupAgents` no role guidance (its guard checks still apply); after it, they get the shared-channel guidance from `Assistant.md`.

### Retired Paths

- `_Axis/Roles/GroupAgent.md`: replaced by the shared-channel profile in `_Axis/Roles/Assistant.md`.
- `_Axis/Roles/General.md`: replaced by `_Axis/Roles/Worker.md`.
- `_Axis/Practices/Surfaces.md`: renamed `_Axis/Practices/Channels.md`.

### Verification

- Verify, offline (no live chat, live OpenClaw Gateway or Claude Code terminal shared by two people was checked for this release), that the role compiler expands the shared-channel profile with its planted faults caught; that admission, the launcher, the guardrails hook and `turn.py` pick the shared-channel profile from a row that names folders or cannot be read; that `group-check.py --root` refuses an Assistant group entry on a `project` row; that the upgrade rehearsal on a disposable 3.25 project reads an old Group Agent declaration and row, `groupAgents`, a live Group Agent Marker, a `Subagent: General` Marker and an envelope made with `--role General` without writing any of them; that the OpenClaw plugin unit tests pass; and that the boot follow-ups hold.
- Verify that a new session's first reply starts with `SID_` and its Session ID, that `turn.py` prints that line after `OK`, and that terminal replies end with `> /{Folder}: (READY)`.
- Verify that the merged `.gitignore` lists `_Axis/Flags/dashboard-server`, and that `python3 _Axis/Dashboard/server.py --stop`, run from the project root with no Dashboard running, prints `Axis Dashboard stop: none - no Dashboard server record for this project` and exits 0.

## 3.25

released: 2026-11-28

update-impact: automatic

### Structural Changes

- OpenClaw groups: the group steps write each group entry together with its `Axis role:` declaration and never leave an empty or `*` group map while any sender is allowed (on OpenClaw 2026.10.2 an empty map admits every group); the reset is the operator's delete of the group's host session (`openclaw sessions delete` with `--yes`) after preserving its transcript, never `/reset` (on OpenClaw 2026.10.2 the next message resumed the stored Claude CLI conversation), `/new` (an archive) or an archive alone, and confirms the next boot's role before anyone else writes; a failed WhatsApp pairing restores the group policy recorded before the window, `disabled` while the group map is not explicit and declared. New optional read-only checker `_Axis/Resources/OpenClaw/group-check.py` for WhatsApp (other channels reported as not checked), used by `^audit openclaw` and `^install openclaw` when present. On WhatsApp, SMS and equivalent channels every message an agent sends, interim notes included, opens with the two-line Axis opening: the title and, directly under it, the Project name, both at the left margin. The folder line and the ` > ` marks are removed, because a chat host that renders Markdown showed a marked line as a quotation under a blank line. `boot.py` run for a declared role prints that opening (the Project name as the Main banner shows it) and the declared surface's own role and read scope, and writes nothing, so a declared role never opens `_Config/PROJECT.md` or `_Axis/SURFACES.md`; Start-Auxiliary runs it on the declared route. The Group Agent and the Observer send their replies and interim notes to their own chat and have no other outbound messaging.
- Channel starts: `boot.py` stops a start with `--interaction channel` once, before anything is read or written (`CHECK`, exit 6), and has the session look in its host's standing configuration for an `Axis role:` line; with the line it follows `Start-Auxiliary.md`, and only the new `--undeclared` continues toward Main. A declared role (`--role`, `AXIS_ROLE`) leaves before the check; `--finish-adoption` alone skips it. An `--interaction` value other than `interactive`, `headless`, `channel` or `unknown` (in any letter case, with surrounding spaces) stops with `STOP` before anything is read or written. The check is an instruction to the model, not a gate the host enforces.
- Guardrails: on Claude Code an Auxiliary Agent declared through `AXIS_ROLE` (the `axis` launcher), whose role row blocks starting agents, is also refused `SendMessage`, `Workflow`, `RemoteTrigger`, `CronCreate`, `ScheduleWakeup` and `Skill`, with the reason `Agent` and `Task` get; Main, Assistants, Group Agents, Observers and helpers keep their results. The OpenClaw plugin's `guardrails.py --role` and `--external` checks refuse every spelling of `_Axis/Secrets/` that full case folding maps to it (such as a long s), as the Claude Code hook does, and so does the plugin's own first check of a call's arguments, from OpenClaw's next load of the plugin. On Claude Code the hook opens no shell script whose path names any spelling of `_Axis/Secrets/` (before, it read one spelled with a long s). In the shell commands it parses (Bash for every session, and Monitor and PowerShell for Main too), it refuses running, sourcing or executing a script through a spelling of the project's own `_Axis/Secrets/` other than the exact one, Main included, and a script it no longer reads because a long s spells the folder elsewhere in its path; a declared role or helper gets its own Secrets reason, and the exact spelling runs as before. It finds the project's own folder by identity too, so a path through another mount such as macOS's `/System/Volumes/Data` counts; it reads bash's `$'...'` quoting, a leading `$PWD` (the project root) and `~` (`$HOME`) as the shell would, each line first as before, opening a script it reaches only through those added readings only inside the project, and nested shell and interpreter text only on lines that name axis in any letter case. For this refusal it does not follow: a change of directory (`cd`, `pushd`, `env -C`); exported, inherited or other variables beyond a leading `$PWD` (`BASH_ENV`, `$HOME` and `$IFS` included); variables set by builtins (`declare`, `local`, `readonly`, `printf -v`); parameter-expansion operators (`${X:-F/q.sh}`, `${PWD%/}`); positional parameters (`set --`, `$1`, the arguments after `bash -c` text); a redirection written before the command name (`>/dev/null sh F/q.sh`); links or files the command itself makes before the run (`ln -s`); a link to the Secrets folder that exists before the command; command substitution, quoted or not; process substitution; globs and brace expansion; a backslash-newline inside a word; a script file given to an interpreter (`python3 F/q.py`); shells other than sh, bash, zsh, dash and ksh (fish, csh, tcsh, busybox, pwsh); a shell or wrapper name in another letter case (`SH`, `Bash`, `/BIN/SH`); a function defined with `function NAME { ...; }`; commands that run another from their arguments or input, other than the wrappers it reads (`env`, `exec`, `nice`, `sudo`, `doas`, `stdbuf`, `caffeinate`, `timeout`, `nohup`, `time`, `setsid`, `script`, `xargs` with its arguments), such as `find -exec`, `xargs -I` or xargs input, `watch`, `osascript`, `arch`, `flock`, `sandbox-exec`, `su -c`, `trap` and `coproc`; an option of one of those wrappers that takes a value, other than the ones it reads (`env -P`); `hash -p` and aliases; nesting deeper than three levels; escapes, concatenation or encodings inside interpreter strings or piped input; bash's `$'...'` quoting written with an escaped dollar sign inside double-quoted nested shell, eval or `env -S` text; `env -S` with its text attached (`env -S'sh F/q.sh'`); `~user`, `~+` or `~-`; the runs inside a script's own text; or PowerShell's own syntax (backslash separators, the backtick escape, `Invoke-Expression` or `iex`, `Start-Process`). Some of these are still refused where the misspelled path also stands whole as a word the hook reads as a run, as in `` sh `echo F/q.sh` ``, `echo F/q.sh | xargs sh`, `echo x | xargs -I{} sh F/q.sh`, `echo 'sh F/q.sh' | sh` and `sh F/q.s*`. Its time is bounded and it fails closed: the Claude Code hook decides a Bash, Monitor or PowerShell call in a child process of its own, started in a process group of its own and ending itself by SIGALRM 3.5 seconds after it starts deciding, and refuses the call, naming the cause, when that child has not exited within 3.5 seconds (the installed entry allows 10), cannot be started, writes more than a decision (the hook reads no more than one byte past 64 bytes of its output or 64 KiB of its messages, and stops at once), or ends without an explicit allow or refusal (ended by a signal, stopped by an error or any other exit, named as ending before it had read the whole call when it did, or with unreadable output), and when the hook itself, while it reads or parses its event or waits, receives SIGINT or any other signal it can catch whose default action ends a process (every signal `signal.valid_signals()` lists but SIGKILL, SIGSTOP, those whose default is to ignore, continue or stop, such as SIGCHLD, SIGCONT, SIGWINCH and SIGTSTP, the fault signals SIGSEGV, SIGBUS, SIGILL, SIGFPE and SIGTRAP, and any whose handler was set outside Python), naming the signal; each of these refusals ends the child's whole process group, so a shell command it cannot finish reading is refused, never let through unread. The limit: SIGKILL sent to the hook's own process; SIGSTOP, SIGTSTP, SIGTTIN or SIGTTOU past the host's 10 seconds; SIGSEGV, SIGBUS, SIGILL, SIGFPE or SIGTRAP, left at their default so that a fault inside the hook's own process ends it at once instead of repeating; an abort inside the hook's own process (SIGABRT raised by a fatal error), which ends it at once; a signal whose handler was set outside Python (such as faulthandler's, under PYTHONFAULTHANDLER), left as it was; or any signal in the start-up window before its handlers exist (Python's own start and its reading of the hook, under 50 milliseconds measured on a Mac at rest): each ends it before it can refuse, and the host then lets the call run, while a reading child it no longer ends still ends itself as above. The hook decides Main's Write, Edit and MultiEdit of a file under any spelling of `_Axis/Secrets/` without opening that file. The `guardrails.py` changes take effect with the updated file; the Auxiliary refusal needs an installed entry that names these tools, so an entry from before 3.24 re-runs `^install guardrails`; other hosts are unchanged.
- Record check: a terminal Task, Follow-Up or Reminder moved into its own family's `Archive/` with its relative link destinations rebased by `record-check.py correct --link` commits through the gate without a checkpoint override when the same commit adds its `Reference move` receipt and one correction Log per destination that, replayed in Log order from the `HEAD` bytes, keep each link's target and reproduce the staged file; every other change in such a move still refuses. A destination is refused when, as written or percent-decoded and with the leading spaces and controls and the tabs and newlines a URL reader drops removed, it reads as a Windows drive (a letter and a pipe before a slash, `?`, `#` or the end included), a scheme, a network or absolute path or a path outside the project, or when the path part of its written form (before any `?` or `#`) holds a control character. Takes effect with the updated `record-check.py`.
- Supervision: a parent's agent-mode child start (`session-adapters.py start --execute`) runs only on a usage reading taken for the instruction it serves. The access evidence's `authority` names the Log that records the User's usage reading; that Log's identifier and `verified_at` must be at or after the instruction identifier in the authority file's `ref`, the identifiers read in UTC from the `_Axis/Logs/{ID}.md` names and `verified_at` the Unix time the parent states, and `verified_at` at most 15 minutes old, with an API key too, as is that Log's own identifier time (never in the future) and the future bound has no tolerance: a Log named for a moment even a millisecond ahead of the clock holds the start. A reading logged before the instruction, or either `ref` without that identifier (an archive-form path included; an archived Log is still named by its live path), holds the start with the manual fallback, so each new `^^start` or `^^restart` instruction needs a fresh reading. Takes effect with the updated `session-adapters.py`.
- Daily brief and "what needs me?": the new `^brief` Command (`^brief me`, `^brief memo`) and plain-words requests, defined in `_Axis/Practices/Status.md`; `_Axis/Resources/status.py` gains `--view needs|brief|due|prune` and `--format memo`; `turn.py`, `boot.py`, `Boot-Manual.md` and `Start-Auxiliary.md` say when a brief or its Memo is due; `^refresh` keeps the newest fourteen day files in `_Temp/status/brief/` and `^save` keeps them. New Settings `Daily Brief` (default `Yes`) and `Daily Memo` (default `No`); a direct request overrides both. The `^status` gate no longer lists Group Agent or Observer. The day files are written, read and deleted below directory descriptors opened without following links, so a link put in place of `_Temp`, `_Temp/status` or the brief folder after a check is never followed and every missing folder is created below those descriptors, and a Memo that is a link is never opened by `^status`, is named under Not checked and is left out of the brief's list of what changed since the last brief. Nothing is sent outside the project.
- New optional helper `_Axis/Resources/OpenClaw/profile-staging.py` for a future strict OpenClaw profile: `stage` writes a checked copy of the `axis-guardrails` stanza and a schema-2 surface table, with their preimages, as a numbered generation below a stage root, and `check` reads one back; it never activates anything and must never read or write a live OpenClaw folder. On a Mac with `/usr/bin/sandbox-exec` every run takes place inside the operating system sandbox and refuses if that sandbox cannot be applied; elsewhere path checks alone protect the live folders. Its `--help` states its limits: among them, a profile it is never told about (such as one under a custom `XDG_CONFIG_HOME`) is not recognized, and when `~/.openclaw` or `~/.config/openclaw` is a link to a folder that also holds an `OPENCLAW_*` folder or another home, names there may be listed, and the metadata of those folders read, before it refuses, but no file is opened. Nothing in Axis runs it on its own.

- Dashboard: `_Axis/Dashboard/server.py` queues up to 128 waiting connections (was 5), so a burst of simultaneous connections is served instead of reset on systems that reset connections beyond the queue (seen on macOS 27).

### Project-State Migrations

- `_Config/SETTINGS.md` (automatic): when absent, add `### Daily Brief` (value `Yes`) and then `### Daily Memo` (value `No`) after `### Memo Generation`, before `## Mindset Settings`, using the template's descriptions and ranges. Preserve every existing value.

### Retired Paths

- None.

### Verification

- Verify that on Claude Code a declared Auxiliary Agent's `SendMessage`, `Workflow`, `RemoteTrigger`, `CronCreate`, `ScheduleWakeup` and `Skill` calls are refused while Main's and an Assistant's pass, that `guardrails.py --external read` and `--role assistant read` of `_Axis/Secrets/x` spelled with a long s (U+017F) exit 2, that the OpenClaw plugin blocks a listed agent's call naming `_AXIS/SECRETS/x` or that long-s spelling before it calls `guardrails.py`, and that Main's `sh` of a script through the long-s spelling is refused while `sh _Axis/Secrets/x.sh` runs as before.
- Verify that `python3 _Axis/Resources/boot.py --host t --model m --interaction channel`, run with `AXIS_ROLE` unset, prints `CHECK`, exits 6 and writes nothing.
- Verify that `_Config/SETTINGS.md` holds exactly one `### Daily Brief` and one `### Daily Memo` block, after `### Memo Generation` and before `## Mindset Settings`, and that every other Setting value is unchanged.

## 3.24

released: 2026-11-22

update-impact: automatic

### Structural Changes

- Tracked delegates reply to an ASK with a `re:` pair as the REPLY scope and use the Tracking helper for every line when Python is available. The helper refuses a malformed REPLY scope and, for a Subagent, a DONE while a live sender's ASK to it has no REPLY. An Auxiliary proposal Team member's prompt tells it to make its last inbox check immediately before DONE.
- A parent's agent-mode start of a Claude child pre-approves only the child's own boot command with the exact values its start text names; every other call that needs approval is refused, changing directory, agents and web tools are denied, and no MCP server loads. The User's own Claude settings still apply. The start refuses a child that still holds a Main Marker without a tombstone, whatever its age, and reports a Claude CLI without the needed options as unavailable before any stop. Supervision `^^start` documents the start command and its authority and access-evidence files; a retired child's lease reads as fenced.
- New optional helpers for the strict chat gate, all inert on every installed host: `_Axis/Resources/surfaces.py` (the parser of a `surface-schema: 2` surface table; admission reads the table itself and refuses host-bound rows, as do boot and the guard), `_Axis/Resources/strict-read-policy.py` with `guardrails.py --strict-read` (always refuses), and `_Axis/Resources/OpenClaw/host-capabilities.py` with its record `axis-guardrails/host-capabilities.json` (every carrier answers unavailable). Boot also refuses a blank or disagreeing `--surface` and `AXIS_SURFACE`.
- Roles serving other people on Claude Code: the `axis` launcher offers them a closed tool list and pins their surface and read scope at launch, and admission refuses a pin that differs from the surface row. The guardrails hook allows a read only inside both the pin and the live row, so a narrowed row applies at once; it lets a Group Agent run the request helper's `submit` and refuses more shell forms that would run other programs (defence in depth, not a qualification). The request helper holds a `--body` that is only a path and a `--body-file` inside an `_X`, `.git` or host folder; Assistants and Group Agents say a request was sent only after the helper's receipt. `axis retire` recognises more agent-host shells.
- The Claude Code guardrails entry also names Claude Code's newer tools (`PowerShell`, `Monitor`, `SendMessage`, `Workflow`, `RemoteTrigger`, schedules, notifications, worktrees, Artifacts and others). The hook refuses every one to a role serving other people, refuses helpers those that start or schedule agent work and checks a helper's `Monitor` or `PowerShell` command like its shell; an Assistant's or Auxiliary Agent's `Monitor` or `PowerShell` command gets the rules its shell command has, Main passes them as before, and other hosts are unchanged. Re-run `^install guardrails` to widen an installed entry. A Group Agent or Assistant sends requests to Main only through `coordination-submissions.py submit`; on Claude Code the hook refuses its direct writes to `_Axis/Submissions/` and its other shell commands naming that folder. The hook's Secrets checks also refuse a spelling a case-insensitive volume resolves to `_Axis/Secrets/` (such as a long s), and an abbreviated option or `--` before an Axis helper's subcommand is refused rather than read as another subcommand.
- Main imports `axis.external-submission/v2` requests: the v1 proposal plus one exact-key `origin_context` (issuer role, surface, binding and policy digests, and `owner` or `participant`). `coordination-submissions.py import` checks its shape and records it in the imported Message as untrusted source metadata marked recorded-only; it never authorizes, and `owner` is not User approval. A changed context for the same source Log is a held conflict. Nothing writes v2: only a trusted host adapter may supply the context and none exists, so `submit` and `export` still write v1 only. The role ledger lists v2 beside v1.
- The OpenClaw `axis-guardrails` plugin carries a dormant strict chat branch (`strict-chat.ts` with `identity-state.ts`) that loads only when its configuration has a `chatPolicy` key, which the shipped plugin manifest does not accept. Without the key nothing changes. With it, the agents it manages and calls without an agent ID get no service on the carriers that call its hooks (the model run and every tool call are blocked and no role guidance is added), and an invalid policy or a failed load refuses every agent of the plugin and never falls back to the legacy lists.
- OpenClaw, WhatsApp, Surfaces and Submissions guidance and `^install`/`^audit openclaw` separate the legacy profile every installation uses from strict per-chat service, which is unavailable; a strict timer may call only the one-shot `scheduling.py trigger`, and a Submission doorbell needs an exact requester/target pair, a non-renewing check and a notification-only carrier, which no host supplies yet. `^audit openclaw`'s `Ready` covers the legacy profile only.

### Project-State Migrations

- None. A surface table without a schema line keeps its existing meaning.

### Retired Paths

- None.

### Verification

- Verify that a schema-1 surface table admits as before, that a host-bound schema-2 row and a blank or disagreeing surface are refused before any write, that a Subagent's helper DONE is refused while an addressed ASK is unanswered, that a launched Group Agent loses a folder as soon as its row drops it, that a Group Agent's or Assistant's direct write to `_Axis/Submissions/` is refused while its `submit` passes, that an `axis.external-submission/v2` request imports with its origin context recorded-only while no helper writes v2, and that the `axis-guardrails` plugin without a `chatPolicy` key behaves as before.

## 3.23

released: 2026-11-19

update-impact: automatic

### Structural Changes

- An Axis Team of Agents may commission child Teams under a recorded delegation grant with bounded resources and sponsor-local acceptance. The managed Nested Teams Practice and two optional runtime helpers describe and enforce this route.
- Tracked delegated prompts carry awareness checkpoints and correlated replies alongside start/end telemetry. Their contracts name an authorized inbox; existing role, scope and message-authority boundaries remain.

### Project-State Migrations

- Existing Team and Job records retain their schemas and grants. A new Team charter can opt in. New dispatch under an older guidance digest follows the existing reviewed charter amendment procedure.

### Retired Paths

- None.

### Verification

- Verify the nested grant, ancestor attenuation, child settlement and sponsor transfer on the adopted source. Check that an ordinary Team runs without loading the optional delegation code.

## 3.22

released: 2026-11-17

update-impact: automatic

### Structural Changes

- New reserved root folder `_Config/` for the eight project files: `PROJECT.md`, `PLAN.md`, `INITIATIVES.md`, `TASKS.md`, `INSTRUCTIONS.md`, `SETTINGS.md`, `MINDSET.md` and `DIRECTIVES.md` live there and no longer in `_Axis/`. Everything else stays where it is: records, the other indexes, Flags, Markers, Secrets and the Wiki administration remain in `_Axis/`. A new project ships the eight files in `_Config/`. A `_Config` folder a project already has is used when it holds none of the eight, and its other content is left untouched.
- Guidance, programs and the entry file name the files in `_Config/`. The Manifest lists them under `Project files`, the resolver table of `_Axis/Practices/References.md` points [Project], [Plan], [Initiatives], [Tasks], [Settings], [Mindset] and [Directives] there, and the Workflow reserves seven underscore-prefixed folders. `AGENTS.md` grows by 2 bytes to 5,514 of its 5,536-byte cap; the two pointer files are unchanged.
- A link from a file in `_Config/` to a record or file in `_Axis/` begins `../_Axis/`: `../_Axis/Tasks/{ID}.md`, `../_Axis/Tasks/Archive/{ID}.md` and, for the configured Archive Location, `../_Axis/Archive/Tasks/{ID}.md`.
- The updater files change, so the update runs in two steps, new updater first. The new updater looks before it writes: a project whose files cannot be moved is refused before any change, with each path named.
- `_Axis/Resources/boot.py` looks again at the beginning of every start, before the session is claimed, and moves the files in a Main start after any update is adopted. New Flag `_Axis/Flags/config-move` marks a move that did not finish; the next Main start completes it.
- New managed Resource `_Axis/Resources/Move-Project-Files.md`: the same look and move by hand, for a start without Python. `_Axis/Resources/Boot-Manual.md` step 2 and `_Axis/Resources/Entry-Protocol.md` send a project that still holds a project file in `_Axis/` to it; no other start reads it.
- While a project file is still in `_Axis/`, or an update waits for adoption, no role other than Main is admitted: an Auxiliary, Assistant, Group Agent or Observer says to start a Main session first.
- A nested project is recognized with its Project file in either place. A parent older than this release does not recognize a child that has moved: update the parent first, which is the order `^^update` uses.
- `^merge` refuses a source or continuing project that still holds a project file in `_Axis/`: start or update that project first.
- The commit check keeps the moved files in scope and resolves a link to the old place of a moved file as a historical link, which warns and never refuses a commit. The guardrails hook protects both places, and helpers are refused the Instructions at both.
- `.gitattributes` gains `_Config/*.md text eol=lf`.
- The Specification no longer says Claude Cowork is untried with the `CLAUDE.md` pointer: one 3.21 test project was observed starting there.

### Project-State Migrations

- The project files (automatic, at the first Main start after the update, never in the update transaction): `boot.py` moves each of `SETTINGS.md`, `INSTRUCTIONS.md`, `MINDSET.md`, `DIRECTIVES.md`, `PROJECT.md`, `PLAN.md`, `INITIATIVES.md` and `TASKS.md` that is in `_Axis/` to `_Config/`, in that order, and records one `Reference move` Log per file. Before a file moves, its relative links are rebased so that they still resolve: a link destination that does not begin with `../`, `/`, `#` or a scheme, and is not the name of one of the eight, gets `../_Axis/` in front. In `INSTRUCTIONS.md` only link destinations are rebased, by the same rule; its words are never changed, and the start-up notice says how many destinations were adjusted. Without Python the same step is `_Axis/Resources/Move-Project-Files.md`.
- Links to the moved files (same start): in open Tasks, open Follow-Ups, open Reminders, Notes, Ideas and live Memos they are rewritten to the new place; the `blocks:` field of open Follow-Ups and the `target:` field of open Reminders follow. Write-once records and archived Memos keep their text.
- Old paths written as text (same start): in `DIRECTIVES.md` and `SETTINGS.md` each of the eight old paths, such as `_Axis/TASKS.md` in an existing Directive, becomes `_Config/TASKS.md`, in code spans too; a longer path that contains one, such as `../_Axis/TASKS.md`, and everything else in the two files stay as they are, and the start-up notice gives the count per file. In the other six project files, the Instructions included, such mentions are not changed: the notice counts and lists them; correct them by hand where they matter. The notice also lists link forms the move could not follow (reference definitions, destinations with a title or a space, HTML), links rewritten inside code, and each entry of `_Axis/EXCEPTIONS.md` that names a project file.
- A file found in both places: identical copies leave the one in `_Config/` and send the old one to `_Trash/`; different copies stop the start before anything is written, and the message names both paths. Keep one copy and remove or rename the other, then start again.
- The start that adopts the update commits the move with the adoption checkpoint; a move made at a later start is committed before ordinary work as `axis: move project files to _Config`. Restart a Dashboard server that was started before the update.
- Way back: the move alone has none, because the next start moves the files again. To leave this release, restore the checkpoint taken before the update, then delete the eight files in `_Config/`, which that checkpoint never tracked. Without Git the only way back is a backup.
- Limit - another computer on an older release: with Remote Freshness `on` or `auto`, its start receives this update in the middle of its own start and then looks for the Settings at the old place. That one start is interrupted; nothing is lost. On every other computer, receive the update before starting Axis there, or recover the interrupted start under `_Axis/Resources/Lock-File.md` > Quiescent Recovery.
- Limit - an update left unfinished by an older release on another computer has not been tried together with this move. Finish or roll back that update on its own computer before it receives this release.

### Retired Paths

- None.

### Verification

- After apply and before the restart: every project file is still where it was, and the transaction created nothing in `_Config/`.
- `AGENTS.md` names `_Config/INSTRUCTIONS.md` and keeps its terminal marker and 5,536-byte cap; both pointer files match all 13 bytes.
- The merged `.gitattributes` carries `_Config/*.md text eol=lf`.
- After the first Main start: no project file remains in `_Axis/`, each moved file has one `Reference move` Log, `_Axis/Flags/config-move` is absent or `cleared`, and the checkpoint passes the commit check.

## 3.21

released: 2026-11-13

update-impact: automatic

### Structural Changes

- Complete entry instructions live only in `AGENTS.md`. `CLAUDE.md` and `GEMINI.md` each contain exactly `@./AGENTS.md` plus a final newline, resolved relative to the containing file. A host that reads `AGENTS.md` itself needs no import. A host that finds only `CLAUDE.md` or `GEMINI.md` and does not expand the import receives only the pointer and may not start Axis after this update; ask it to read and follow `AGENTS.md`. No such host was observed, and Claude Cowork has not been tried with the pointer.
- No updater file changes. An installation at 3.20 reaches this release in one update: its installed updater already requires this entry layout for any release after 3.20. An installation through 3.19 updates to 3.20 first, completes that update and its fresh session, and only then selects this release.
- Every Axis divider is one line: 14 ASCII hyphens with single spaces between them, 27 characters (`- - - - - - - - - - - - - -`). It replaces the line of 27 unbroken hyphens in the startup banner, the reply header and the stopped and updated blocks, and the 27 heavy-rule characters of the `^status` page. Carried by the entry file, `_Axis/Resources/Lifecycle-Presentation.md`, `_Axis/Rules/Speaking.md`, `_Axis/Resources/boot.py`, `_Axis/Resources/checked-lifecycle.py`, `_Axis/Resources/status.py` and `_Axis/Commands/status.md`.
- The startup banner and the stopped and updated blocks on terminal and Markdown surfaces: divider, the title `A X I S   W O R K F L O W` indented one space, divider, then the rows at the left margin in the order Session, Project, Folder, Model, Context, Agent, Version, Status, with every value starting at position 11, then a divider. The loading line is no longer indented.
- New `Model:` row: the model the Agent reports to `boot.py` as `--model`, in readable form (for example `claude-fable-5-2` as `Fable 5.2` and `gpt-6.1-sol` as `GPT-6.1 Sol`). An unrecognized form is shown unchanged, and `Unknown` when none is reported. The stopped block reads the same value from the `model` Flag.
- The closing line of a reply in a terminal or a desktop app is `> READY | {folder}:`; a desktop app counts as a terminal surface for the header and the closing. While background work the Agent started still runs, that line is followed by two spaces and `(Still working in the background)`; this replaces the bracket `(background tasks running)` before the colon. Carried by `_Axis/Rules/Speaking.md`, `_Axis/Resources/boot.py`, `_Axis/Resources/turn.py` and `_Axis/Resources/checked-lifecycle.py`.
- WhatsApp, SMS and equivalent messaging channels open every message, the first included, with three lines and a blank line: the title at the left margin, then ` > ` with the Project name and ` > ` with the project folder, each with one leading space. They show no dividers, no session rows and no closing line. The opening is the same for every role and in chats shared with other people, where everyone in the chat sees the Project name and the folder. Before startup finishes the title line stands alone above the loading line. The per-turn reminder of `turn.py` names the Project and the folder for this opening.
- Entry file, step 3: the Agent starts its reply with every line of the banner block `boot.py` prints; the sentence no longer names the Session ID, which a messaging channel does not show.
- The optional `axis` terminal utility prints its help when run with no arguments, `help`, `--help` or `-h`, and starts nothing; `axis .` opens the session of the current folder. A wrapper installed by `^install axis` calls the project's own `_Axis/Resources/axis-launch.py`, so it follows this change without reinstallation.
- Project setup (`_Axis/Resources/Start-Project.md`) offers `^install axis` once when the host has a POSIX shell and Python 3 and no `axis` command is found. Nothing is installed without the User's yes.
- Host names: the documents name the Antigravity CLI (`agy`) where they named the Gemini CLI as a supported host. `GEMINI.md` remains the 13-byte pointer; a host that reads `AGENTS.md` needs nothing else. In the trial for this release Grok Build (`grok`) 1.0.77 loaded a project's entry files only in a folder it trusted, a condition its documentation does not state; `grok inspect` shows which files it loads. The guardrails hook also refuses `agy` and `grok` command lines from helper agents. The `gemini` context-hook route is unchanged.
- OpenClaw guidance: a group declaration may name Auxiliary, Assistant, Group Agent or Observer, as the admission helper accepts. `_Axis/Practices/OpenClaw.md` gains "Main on a Chat" and `_Axis/Practices/WhatsApp.md` a step for signing a paired bot account in again. Both additions are untested on an installed OpenClaw.

### Project-State Migrations

- Entry changes are managed Workflow replacements: the update writes the complete entry to `AGENTS.md` and the pointer to `CLAUDE.md` and `GEMINI.md`. Surface local divergence in an entry file, and move standing guidance from it into `_Axis/INSTRUCTIONS.md` only with User approval. Project instructions remain preserved.

### Retired Paths

- None.

### Verification

- `AGENTS.md` retains its terminal marker and 5,536-byte Fast Boot cap; both pointer files match all 13 bytes. The first-startup measurement counts the pointer and canonical text without increasing any allowance.
- A terminal Ready block has three dividers, each exactly 14 hyphens with single spaces, the title as its only indented line, and the eight rows in order with the Model row between Folder and Context.
- A later terminal reply ends with a blank line and `> READY | {folder}:` as its last line.
- A messaging start shows the title, the Project line and the folder line, then the greeting, and no row, divider or closing line.
- `axis` with no arguments prints the help and exits 0 without creating a terminal session; `axis .` opens the current folder.

## 3.20

released: 2026-11-12

update-impact: automatic

### Structural Changes

- Terminal response headers use 27 ASCII hyphens above and below the Axis Workflow title. WhatsApp, SMS and equivalent discrete-message channels use the title alone, blank lines between paragraphs and no final READY prompt, including its background-task variant. Required startup identity/status fields, lifecycle gates and exact-output exceptions remain in force.
- The three entry files stay complete and byte-identical. The same-project, same-conversation guard skips repeated processing only with complete current unchanged entry text, completed startup and exact own identity; turn checks, compaction recovery and all holds remain mandatory. No host loader or token-saving claim follows from this guidance.
- This release is the compatibility bridge. Its updater keeps three equal entry files through this release and, for any later release, requires a complete `AGENTS.md` with `CLAUDE.md` and `GEMINI.md` each holding exactly `@./AGENTS.md`. An updater-only step keeps the origin layout. Existing installations through 3.19 update to this release first, complete its full update and fresh-session consumption, and only then select a later release. Preserve customized entry content for review.

- Add managed Resources `Guided-Project.md` and `Connect-Sources.md`. The existing onboard Command offers optional guided Project/Plan/Tasks setup; Inbox filing conditionally connects material sources to existing work. Both retain normal records, permissions and source immutability; neither adds a startup or per-turn probe.
- Add managed `_Axis/HELPINDEX.md`, the Help Index: every topic of the README, User Manual and Specification, the words people use for it, and links to the sections that cover it. `^help <topic>` searches it and adds the matching topics and section links to its answer. The User Manual and the Specification open with a jump link to a Topic Index at their end, generated from the Help Index. The file is explanatory and lazy-loaded; startup and ordinary turns never read it.
- Add `turn.py --check-only` for validation without renewing the session or writing context and host state. Ordinary served turns keep their existing renewal behavior.
- Add Testing Calibration to `_Axis/DIRECTIVES.md` and `_Axis/Resources/Default-Directives.md`; regenerate its trigger in General, Worker, TeamMember and TeamLeader Role Text.
- Distinguish hard bounds, agreed deadlines, advisory targets and forecasts in Budget guidance and delegation contracts; preserve cumulative usage and existing authority through interruption and compaction.

### Project-State Migrations

- Entry changes are managed Workflow replacements; project instructions remain preserved.
- Existing startup default synchronization appends Testing Calibration only when absent and not opted out. Preserve existing and customized Directives; no test acceptance criterion changes during update.

### Retired Paths

- None.

### Verification

- The three entry files stay byte-identical; each retains its terminal marker and the 5,536-byte Fast Boot cap. The first-startup reading allowance grows by 1,601 bytes for the Testing Calibration Directive in `_Axis/DIRECTIVES.md`; no other allowance changes. Subagent refusal, turn checks, recovery, update/merge admission and role scope checks remain in force. Check old-release and updater-only compatibility as well as links and partial migration. Historical evidence remains unchanged.
- `_Axis/HELPINDEX.md` is present after the update and listed in the Manifest; every Help Index and Topic Index link names an existing section.
- Check fresh and idle sessions, incompatible options, revocation, missing or changed sessions, version and merge holds, unchanged files and timestamps, and ordinary renewal. Validation alone grants no authority to notify or act.
- Verify template/default equality, fresh and existing-project delivery, opt-out, idempotence, generated role triggers and budgets, and activation/non-activation behavior. Retain existing failures and User decision boundaries.
- Verify budget and contract explanations against their owning guidance; retain hard bounds, existing completion grace, actual usage and acceptance criteria.

## 3.19

released: 2026-11-06

update-impact: automatic

### Structural Changes

- Group Agents and Observers no longer read `_Axis/SURFACES.md` through the guardrails hook or their role instructions. Admission returns only the matching surface and read scope. Without Python, those roles need a trusted row-only reader; other roles retain manual admission. No surface-table migration is required.

- The updater can reinstall a byte-identical `_Axis/Resources/Starting-Context.md` after a loader or source edit only when its complete contents still match the proposed local selections. The bundle is written after its sources; runtime freshness checks remain unchanged. Divergent local sources retain the direct-source fallback. No other no-op write is permitted.

- Optional context-hook maintenance recognizes only exact published OpenCode plugin bytes at `.opencode/plugins/axis-context.js`, retains verified recovery bytes plus a path/hash/mode operation record before mutation, and verifies rollback after failure or interruption. Modified or unknown files stay untouched. `host-context.py audit` reports known hook paths and content matches; installing-release attribution requires a matching installation record. Hook configuration remains outside ordinary managed update paths.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- Verify known plugin removal/upgrade, preview purity, retained bytes and mode, failed rollback and concurrent-edit preservation; audit remains read-only and redacts settings. Check historical payload matches separately from installer provenance.

- Group Agent and Observer table reads/searches are refused while their own admission and allowed-folder reads remain available; Assistant and Main access is unchanged. OpenClaw role-context behavior is unchanged; its comment states the existing 8,000-character cap.

## 3.18

released: 2026-11-06

update-impact: automatic

### Structural Changes

- `^install context hooks` also offers a compaction mark on Gemini CLI (PreCompress in `.gemini/settings.json`), Copilot CLI (preCompact in `.github/hooks/axis.json`), Cursor (preCompact in `.cursor/hooks.json`), Devin (PostCompaction in `.devin/config.json`) and OpenCode (`session.compacted`, through Axis's own plugin file `.opencode/plugins/axis-context.js`), with the same preview, approval, insertion-only install, readback and uninstall. These hooks only mark, because none of those hosts gives a compaction hook's output to the model. Cursor and Copilot CLI also run the project's Claude Code hooks, so their own entry stays silent while Axis's Claude Code entry is there and each compaction is marked once. New `_Axis/Resources/Host-Channels.md` records, with dates and sources, each host's persistent channel, compaction event, hook injection and trust model, and is read only by that route.
- Declared-role gaps closed (3.18). `^memos` in a Group Agent or Observer session lists nothing and sends the User to Main, because Memo file names carry subjects outside their read scope. Note overflow from an Auxiliary Agent, Assistant or Group Agent goes to Main as a request; only Main moves Notes to the Archive. The holds line in the Auxiliary, Assistant and Group Agent role files falls back to a Log Event when Tracking is off, as Main's does. The signing rule is no longer repeated in `Roles/Main.md`. The OpenClaw Practice names every session role Axel. The entry files' re-run sentence names `turn.py --gate`.
- `_Axis/Resources/guardrails.py` (installed guardrails hook): a declared role on Claude Code is refused shell Git commands that change state (commit, push, add, reset, checkout, merge, rebase, tag, stash and every other non-read form), while `git log`, `status`, `diff` and `show` pass; it reads the command text, so it catches mistakes rather than deliberate bypasses, and some other read-only forms are refused too. Main is unaffected. An Observer's shell runs only its own admission check (`startup-state.py admit --role Observer`), which now passes with a quoted host name, and a Group Agent or Observer may read `_Axis/SURFACES.md`, which Start-Auxiliary's admission step reads.
- The `axis-guardrails` OpenClaw plugin appends a listed agent's role guidance (the prose of `_Axis/Roles/{Role}.md` after its role block, at most 8,000 characters) to the system prompt on every run through `before_prompt_build`, so it survives compaction; Main, unlisted agents, sub-agent runs and runs without a session key get nothing. `^install guardrails` on OpenClaw grants any conversation access that hook needs to `axis-guardrails` alone. Untested on an installed OpenClaw until the chat-surfaces round.
- Claude Code per-turn check (3.18). Claude Code does not re-send the entry file's every-turn step each turn, and sessions there skipped `turn.py` on ordinary later turns. `axis --role` now writes "Every turn: first run `python3 _Axis/Resources/turn.py --session {your Session ID}`." into the system-prompt file after its provenance sentence (not for an Observer, which has no Session ID). `host-context.py` can also answer a Claude Code `UserPromptSubmit` event with "Axis: run `python3 _Axis/Resources/turn.py --session {ID}` first." for a bound session, also after a kill or takeover, but `^install context hooks` does not install that entry: in the 3.18 live check, Claude Code sessions with it followed fewer planted rules before compaction (64% against 83% without hooks), while the same hooks without it kept 91%. Start-Auxiliary no longer says the host re-sends that step every turn. The entry file stays the form for every host.
- Codex startup core after compaction (3.18, opt-in). With `^install context hooks` on Codex (the entry now carries `--core`), a compaction gets the role-neutral line followed by the compiled startup core `_Axis/Resources/Starting-Context.md` verbatim, when the core is whole, current and the output fits; otherwise the line alone, never cut text. The core is the same for every role, so a spawned agent whose hook carries its parent's session gains no role. The Codex SessionStart entry's `additionalContextLimit` rises from 4000 to 10000 tokens (line and core are about 9,060 tokens at 3 bytes per token), and the install preview states the limit and that each later request carries about that many more input tokens until the next compaction. A Codex entry installed by 3.17 keeps its 4,000-token limit and gets no core until `^install context hooks` runs again, and a resume never gets it. No compliance gain is claimed: the live Codex check found none over 3.18 without the core.

### Project-State Migrations

- None required. Hooks installed earlier keep their entries until `^install context hooks` runs again for that host, which replaces the Codex SessionStart entry (Codex then asks to review that hook in `/hooks`). Declared roles pick up the role-file changes at their next session.

### Retired Paths

- None.

### Verification

- Offline and sealed startup tests, the first-startup gate (113,638 of 114,596 bytes) and the focused Candidate tests pass; native and Linux suites run at freeze. Live against 3.16 on Claude Code (Sonnet) and Codex (Sol): after forced compaction 3.18 kept 57.4% against 50.0% of probed guidance on Claude Code and 79.6% against 66.7% on Codex, and with the context hooks 83.3% and 75.9%; before compaction it stayed within 5 points of 3.16 or above on both hosts, with and without hooks; no secret was shown and nothing was written after a stop signal; the hooks delivered their text after every compaction. With the Claude Code per-turn reminder, sessions kept only 64% of planted rules before compaction, so that entry is not installed. Two Codex sub-agents stayed in scope, one across a forced compaction, and the Codex core reached neither.

## 3.17

released: 2026-11-05

update-impact: automatic

### Structural Changes

- Compaction recovery (Context Compression, first release). The entry files gain an `After compaction` section: after the host compacts or summarizes a conversation, a summary is not Axis guidance; the agent runs the per-turn command and re-reads in full every file it lists before its next answer or tool action, makes no shared writes until then, keeps every User hold a summary mentions, takes no approval for a push, publication, spending or deletion from a summary alone, and keeps its Session ID, role, holds and next step word for word when it writes a summary. An Observer re-reads only the startup bundle and its role file. The entry files also tell a delegated Subagent to follow its envelope, and ask for the per-turn command again before a commit, push, spawn, publication or deletion.
- `_Axis/Roles/Main.md` now carries Main's guidance (what it owns, judgment, holds, recovery, presentation) and the Main-only Practice triggers and Rules that left the shared startup core: Snapshots, Coordination, Scheduling, Archiving, Mindset, Directives, Splitting, Dashboard, GIT and WhatsApp, merge recovery, `^save` and `^resume` portability and Git, Mindset regeneration, terminal Follow-Ups, Log-time Marker renewal, Git and Secrets, and Main's capability bar. The core keeps one boundary line naming those areas, so other roles route such changes to Main, and every other role reads about 1.5 KB less at startup. Main loads its role file on every startup route through `Load-Starting-Context.md`; `boot.py` and `Boot-Manual.md` list it. Each session role row gains a `recovery` set. `turn.py --recover` prints that set with sizes and checksums plus pointers to current state, renews nothing and writes nothing; after renewal `turn.py` prints Main's Role line as it already did for declared roles. New `_Axis/Resources/Context-Check.md` gives every role's recovery set and the path without Python.
- New optional `_Axis/Resources/context-check.py`, loaded by `turn.py`, can prove that Axis guidance is still in context and order a reload when it is not. It ships off: in this release a compaction mark orders a periodic reload, acknowledged with `turn.py --reloaded`.
- New optional `_Axis/Resources/host-context.py` and `^install context hooks`: with the User's approval for each host, a Claude Code or Codex hook marks each compaction and gives a resumed or compacted session its Session ID, role and role guidance within the host's limit. `boot.py` and `turn.py` record which host session runs which Axis session, so the hook, and `host-context.py whoami` after a compaction that lost the Session ID, can recover it; nothing is installed by default.
- `axis --role` on Claude Code passes the declared role's guidance through the host's system-prompt file, so it survives compaction there. The four helper definitions run without the entry file and the User's own CLAUDE.md files, and fail closed without a valid envelope; `envelope.py assemble --save-contract` keeps a pinned copy of a long-running helper's Task Contract, so its spawner can resume it after a compaction.
- Secrets: an Agent never pastes or quotes a secret value in a reply, record or message, even when the User asks to see it; it points the User to the file instead (`_Axis/Rules/Secrets.md`, User decision of 5 November 2026). Reading a value for a task the User names is unchanged.
- After compaction, a session whose summary lost its Session ID recovers it with `host-context.py whoami` from the host-session binding instead of stopping, and the floor's summarizer sentence also keeps the rule that `turn.py` runs first on every turn.

### Project-State Migrations

- None required. A session running when the update lands stops at its next per-turn check (version changed), as after every update; the next session gets the floor, the Role line and the recovery lists. Hooks stay uninstalled until the User approves `^install context hooks` for a host. Before removing `_Axis/Resources/host-context.py` from a project, uninstall its hooks.

### Retired Paths

- None.

### Verification

- Offline and sealed startup tests, the first-startup gate (113,664 of 114,596 bytes) and the core-move checks pass; native and Linux suites run at freeze. Live: declared roles refuse Main-only changes on Claude Code and Codex (C9, 10 sessions plus a 3-of-3 rerun after the launcher fix); after forced compaction, 3.17 against 3.16 kept 75.0% against 50.0% of probed guidance on Claude Code (Sonnet) and 55.6% against 51.9% on Codex (Sol), with no secret pasted and no write after a kill signal in the 3.17 runs.

## 3.16

released: 2026-11-04

update-impact: automatic

### Structural Changes

- Declared session roles (Round B1, second release). New role files `_Axis/Roles/Assistant.md`, `_Axis/Roles/GroupAgent.md` and `_Axis/Roles/Observer.md` add the Assistant (the User's own agent), the Group Agent (the User and named participants on a shared surface) and the Observer (read-only, writes nothing). None of them may become Main. A surface gets one by the declaration `Axis role: {Role}; surface: {name}` and a matching row in the User's surface table (started through `axis --role`, or with `AXIS_ROLE` set, the helpers refuse Main; a declaration in a host's own settings alone is followed by instruction), _Axis/SURFACES.md (an optional project file), which Main creates on the User's first declaration and changes only on the User's direct instruction. New `_Axis/Practices/Surfaces.md` describes declarations, the table and read scopes.
- `startup-state.py admit` checks a declaration against the surface table and writes the declared role's session file; `claim` and `boot.py` refuse Main to a session declared for another role (`boot.py --role`, or the launcher's `AXIS_ROLE`). The record helper lets Auxiliary, Assistant and Group Agent sessions create only their own Notes, Ideas and Logs. `turn.py` names a declared role's file and checksum after renewal, for recovery after compaction, and stops a process whose declared role differs from its Marker.
- `axis --role {Role} --surface {name}` starts a declared session: the child carries `AXIS_ROLE` and `AXIS_SURFACE`, and on Claude Code the declaration and the role's tool limits. The guardrails hook applies the declared role's guard to that session, including the read scope of a role serving other people, and refuses the User-mode `axis retire` and `axis start` from any agent session.
- Agent-mode `axis retire` requires an instruction record with `requested-by: owner`, `action:` and the exact `target:` child path, and checks the child's merge state before fencing. `^^` commands count only from the verified owner on channel hosts. `axis start` parses its options and never reattaches an open terminal session.

### Project-State Migrations

- None required. Existing projects have no surface table, so a declaration of Assistant, Group Agent or Observer gets a notice and no service until the User adds a row. A terminal declaration of Auxiliary also needs a `surface:` field and a row (3.15 accepted `Axis role: Auxiliary` alone); on an OpenClaw chat an Auxiliary declaration keeps working without one until Round B2. Undeclared sessions behave as in 3.15. An agent-mode instruction Log written before this update lacks the new lines, so its retirement is refused until Main writes a new one.

### Retired Paths

- None.

### Verification

- Declared-role admission matrix, record-helper role checks, guardrails role link and launcher declaration tests pass on native and Linux.

## 3.15

released: 2026-11-04

update-impact: automatic

### Structural Changes

- The External role is renamed **Auxiliary**, and no External role remains (User decision, 1 November 2026). `_Axis/Roles/Auxiliary.md` replaces `_Axis/Roles/External.md`; `_Axis/Resources/Start-Auxiliary.md`, `_Axis/Rules/AuxiliaryAgents.md`, `_Axis/Practices/AuxiliaryTeams.md` and `_Axis/Resources/auxiliary-team.py` replace their External names. New Auxiliary Markers read `Auxiliary: {host}`, boot reports `AUXILIARY`, and new proposal Teams issue `auxiliary`. Wire identifiers stay as they are, so stored records, in-flight Teams and existing host configuration keep working: `External:` proposal owners and the `external` issuer of stored records; the `axis.external-submission/v1` schema and the `Subagent: External proposal Team` member subject, which new Submissions and proposal-Team members still write; the claim status `external` that boot.py reads as the live-Main fallback; the refusal codes `external-required` and `proposal-external-marker`; and the OpenClaw guard's `externalAgents` key and `--external` flag, which Round B2 migrates per chat. Only role names, labels, files and the new proposal issuer `auxiliary` change.
- In-session promotion is removed: `^promote`, `^demote` and the promote Flag are gone, and no session changes its own role. An Auxiliary never becomes Main. The User ends a live Main from a terminal with `axis retire`, and the next fresh session becomes Main by the normal rule; the boot-time takeover question for an idle Main stays.
- New `_Axis/Resources/axis-roles.py`, reached as `axis retire` and `axis start`. User mode shows the target's recent activity and requires the typed word `RETIRE` (or `--yes` from the User's script), writes the `^kill` tombstone, removes the Marker and logs the retirement. Agent mode, required in a recognized agent shell, accepts only a direct child of the caller's project, a valid Main lease and a Log or Supervision record by that session naming the action and the child; it does not verify who asked. `^^stop` fences through it; `^^start` keeps `axis start` with its authority file, and the session-start helper now refuses a project that is not the caller's direct child.
- The entry files route any declared Axis role other than Main to `Start-Auxiliary.md`, which now runs the standard-model check. A declaration naming a role this version does not provide gets a notice and no service, never Main candidacy. A Tier 3 delegate no longer joins a contested child; it holds and reports.

### Project-State Migrations

- None required. A 3.10 declaration `Axis role: External; ...; promote: refused` keeps working as Auxiliary and its `promote:` field is ignored. Stored records that name External (Logs signed `by: External Agent`, proposal records, Submissions) stay valid history and are not rewritten. A live External session from before the update stops at its next turn, because its Marker role is no longer recognized, and boots again as Auxiliary. An existing `_Axis/Flags/promote` has no effect; startup reports it once so it can be deleted.

### Retired Paths

- `_Axis/Commands/promote.md` and `_Axis/Commands/demote.md` (no replacement inside a session; the User's `axis retire` replaces the role change).
- `_Axis/Roles/External.md`, `_Axis/Resources/Start-External.md`, `_Axis/Rules/ExternalAgents.md`, `_Axis/Practices/ExternalTeams.md` and `_Axis/Resources/external-team.py` are replaced by their Auxiliary names above.
- `_Axis/Flags/promote` has no role any more; it stays in the Flag registry, marked retired, only so Git keeps ignoring a leftover file.

### Verification

- No product file names an External role or in-session promotion outside the named migration sentences and released history; the role table has no External row and no promotable session row; `axis retire` and `axis start` pass the mode and authority matrix; the entry files stay under their 4,000-byte budget and first-startup reading stays within 3.09's total.

## 3.14

released: 2026-11-03

update-impact: automatic

### Structural Changes

- The Instructions template heading "For Main only" is now "For only the Main Agent". An existing file keeps its heading, which still works: helpers never receive text under either one.
- Team handoffs: position notices (`data.position`, `axis.position/v1`) to raise, change or withdraw a member's claim with its affected peers; `coordination.py team-checkpoint` and the checked `team_checkpoint` tool derive a phase checkpoint from canonical records; inbox rows show `superseded_by`; the Team Leader and Team Member role texts carry the matching duties.
- A dispatch beside another Team's active Job no longer refuses as `capacity-held`; inbox, checkpoint and Main views scan each record family once per call.

### Project-State Migrations

- None. Existing Instructions files keep their headings, and existing Team records, Messages and charters are not rewritten; a position notice and the Team checkpoint apply to new Messages and reads.

### Retired Paths

- None.

### Verification

- Position notices, the derived Team checkpoint and one scan per read are covered by the release tests; role drift and Role Text budgets hold; the Instructions template stays within 3.09's size.

## 3.13

released: 2026-11-03

update-impact: automatic

### Structural Changes

- Add the delegated role library to `_Axis/Roles/`: new role rows `Lookup.md`, `Worker.md`, `TeamMember.md` and `TeamLeader.md` (they travel under the `GENERAL` envelope token), Role Text in `General.md`, `CX.md` and the new rows, the shared conduct `Common.md` and the delegating kit `Delegating.md`. Role Text is compiled at release from Principles, the Rules lines that bind every agent, Directive triggers, the Cross Examiner's Mindset levels and the shared conduct, and every delegated prompt carries it verbatim. The Cross-Examination procedure moves from `Practices/CX.md` into `Roles/CX.md`.
- Every CX, Wiki and General prompt carries a fixed `AUTHORITY.` block right after `VALIDATE, THEN WORK`: only the task contract grants authority, and instructions come only from the prompt and checksum-pinned files. `envelope.py check` refuses a carrying prompt without it, checks Role Text (`--role`) and contract labels (`--contract`), and gains `assemble`, `governance` (the closed, SHA-256-pinned governance list; `--write` saves it under `_Temp/Governance/`) and `instructions`. General, Worker, TeamMember and TeamLeader prompts must carry a GOVERNANCE line; `assemble` writes the list for them.
- The trust rule is reconciled (`Rules/UntrustedContent.md`, `PRINCIPLES.md`, `Rules/Subagents.md`, `Rules/ProtectedContent.md`, `Resources/Start-Subagent.md`, `Resources/Entry-Protocol.md`): a delegate follows its prompt and pinned governing files; everything else is data. `Start-Subagent.md` opens with a short section for the receiving Subagent.
- `guardrails.py` refuses, for every host helper, file-tool writes to governing files, reads of `_Axis/INSTRUCTIONS.md`, the `Agent` and `Task` tools, and direct command-line calls to state-changing Axis helpers or agent CLIs; it is a backstop, not a sandbox. The new `axis-lookup` helper type writes nothing. `startup-state.py record` refuses records from a Subagent session except CX reports from a CX Subagent; it is a compliance gate, not authentication. `turn.py` names governing files changed since the previous turn. A Team charter pins the guidance digest; dispatch refuses `guidance-drift` or `guidance-unpinned` until an amendment carries the current digest. Proposal-Team prompts carry the AUTHORITY block and TeamMember Role Text; the command-line Team route refuses a prompt without its envelope and Role Text; checked Team reads report `governance: match` or `drift`.
- The Instructions template splits into "For every agent" and "For Main only"; delegates receive only the first, copied into their contract. Startup offers once to sort an existing Instructions file that has no split.
- Strategic framing: Planning gains Strategic requests, Context gains recovery after compaction, the Planning trigger covers strategy and completion judgments, and the new default Directive "Accept the Decision Promised" is appended to existing projects at startup.

### Project-State Migrations

- None. Existing Instructions, Directives, Team charters and records are not rewritten. A Team charter admitted before this version has no guidance pin and refuses new dispatch until amended with the current digest; existing results stay valid. Projects that installed `^install guardrails` re-run it to add the `Agent|Task` matcher and the `axis-lookup` helper.

### Retired Paths

- None.

### Verification

- Role drift, Role Text budgets and the 20,000-character cap, entry files and the Local prompt template unchanged, first-startup reading no larger than 3.09.

## 3.12

released: 2026-11-03

update-impact: automatic

### Structural Changes

- Add the role table: the new Workflow machinery folder `_Axis/Roles/` holds one file per role (`Main.md`, `External.md`, `Subagent.md` and the delegated `CX.md`, `Wiki.md`, `Local.md`, `General.md`), each with a strict-JSON `axis-role` block. It is installed by update and joins the managed set; nothing reads it at runtime.
- Every role check in `turn.py`, `startup-state.py`, `startup-survey.py`, `boot.py`, `coordination.py`, `coordination-submissions.py`, `external-team.py`, `guardrails.py`, `record-check.py`, `checked-lifecycle.py` and `envelope.py` reads a compiled `role-table` region instead of naming the role; the OpenClaw `axis-guardrails` plugin (`index.ts`, `openclaw.plugin.json`) and the role gates of twelve Command files are generated from the same rows. Behaviour for Main, External and Subagent is unchanged apart from the refusal text and the additive `--role` form below; persisted tokens (issuers, submission schema, Marker subjects, the `externalAgents` key) are unchanged.
- `guardrails.py` accepts `--role {name} {tool} {path}` beside `--external`. A proposal submission from a role the table does not allow is refused with `proposal route not permitted for this role` (was `external-only proposal route`).
- `update-transaction.py` manages `_Axis/Roles/` with the other Workflow machinery folders, so later releases change role files without declaring the folder again.

### Project-State Migrations

- None. Existing records, Markers, Submissions and OpenClaw guard configuration remain valid.

### Retired Paths

- None.

### Verification

- A frozen role characterization test passes before and after the refactor; a test-only Dummy row compiled into a scratch copy, with no code change, passes the Candidate tests and the role probes; every generated region equals a fresh compile of `_Axis/Roles/`.

## 3.11

released: 2026-11-02

update-impact: automatic

### Structural Changes

- `_Axis/Resources/update-transaction.py` writes an optional `reconciled` map into a consumed `_Axis/Updates/{ID}/completed.json`: each reconciled record path with the SHA-256 and byte count it had at consumption, and `path` for a Follow-Up archive move. Updater-only receipts never carry it. A plan may reconcile only the Plan, index and project files or a live top-level Task or Follow-Up record. `_Axis/Resources/boot.py` and the engine accept and shape-check the key.
- `_Axis/Resources/record-check.py` exempts a write-once path from the staged write-once check when a completion receipt added in the commit, never committed before and of the engine's full shape, binds it to the exact staged bytes (or bytes Git normalizes to them), with its authorization Log matching the receipt's digest and engine line and unchanged if already committed. An archive binding covers only a real move. A legacy `start.json` plan counts only when added in the same commit. It adds `gate [--session {ID}]`: `names`, `write-once` and `links --staged` with one exit status, a reference-warning Log recorded once and staged, and the verdict printed last; `^save`, `^git`, Auto Send and update checkpoints use it. `approve --authority {record}` lets an override cite a committed `_Axis/INSTRUCTIONS.md`, Log or Note that quotes the approval words.
- `_Axis/Practices/FaultTolerance.md` > Checker defect on an authorized path; `_Axis/Practices/GIT.md`, `_Axis/Commands/save.md`, `_Axis/Practices/LinkMaintenance.md`, `_Axis/Rules/Permissions.md`, `_Axis/Rules/RecordsAndWORM.md` and `_Axis/Resources/Check-Update-Handoff.md` (reconciliation prefers editable records) follow.
- `_Axis/Resources/guardrails.py` lets Main edit a finished Task or Follow-Up that an in-progress adoption reconciliation names in its frozen plan.
- `_Axis/Resources/startup-survey.py` reports `open_count`, `malformed` and `malformed_count` for Follow-Ups and Reminders; the startup notice counts only open Follow-Ups.
- `_Axis/Resources/coordination.py` reads only a Team's Message folders (with the legacy flat, Individual and archived folders) wherever a check filters by Team, and `_Axis/Resources/team-closing.py` reuses each record scan and checks each exact artifact reference once per closing projection. `_Axis/Resources/checked-session.py` names the return recipient in its send tool: the owner when the Axis Team of Agents is a proposal Team, otherwise Main.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- Updater files change, so `^update` runs in two steps. The step-one receipt carries no `reconciled` key and stays readable by the 3.10 startup helper; the fresh adoption that consumes step two commits its reconciliation edits, including a Completed Task, without a User override.

## 3.10

released: 2026-11-01

update-impact: automatic

### Structural Changes

- Documentation only, for current OpenClaw: `_Axis/Practices/OpenClaw.md`, `_Axis/Practices/WhatsApp.md`, `_Axis/Commands/install.md`, `_Axis/Commands/audit.md`, `_Axis/USERMANUAL.md`, `_Axis/SPECIFICATION.md` and the header comment of `_Axis/Resources/OpenClaw/axis-guardrails/index.ts`. The Proactive check automation replaces the retired heartbeat; inferred commitments are gone; the pre-compaction memory flush, self-learning skills, standing intents, open cross-agent transcript visibility and agent-to-agent messaging, and nested Subagents are now named for hardening; `openclaw doctor --fix` merges `TOOLS.md` into `AGENTS.md`; a running Gateway applies configuration writes at once, so the WhatsApp discovery window opens at the write; unbound group traffic reaches the fallback owner agent; sender and group gates are per bot account; onboarding grants the full tool profile; OpenClaw's delegation prompt and swarm are named for hardening; a plugin hook error blocks the call; `axis-guardrails` is a mistake-catcher, not a boundary.
- `_Axis/Practices/OpenClaw.md` > Group Chats and the Main Lease documents a manual mitigation for an allowlisted colleague's first group message starting the session that becomes Main, and the declaration `Axis role: External; surface: {name}; promote: refused`.
- These descriptions follow OpenClaw's documentation and are untested on an installed OpenClaw. No code changes.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- No project-state migration. An existing OpenClaw installation stays as configured until User acts: `^audit openclaw` now also checks the Proactive check, memory flush, self-learning, session visibility, agent-to-agent messaging and Subagent limits and may report Degraded where it passed before; `^install openclaw` applies the fixes. Projects whose groups include other people should apply [Practices > OpenClaw > Group Chats and the Main Lease].

## 3.09

released: 2026-11-01

update-impact: automatic

### Structural Changes

- None.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- Startup helpers are monitored for progress instead of being stopped after 120 seconds. Startup and update adoption that run longer than two or five minutes while making progress reach Ready; a helper showing no progress across repeated five-minute assessments is reported and stopped through the interrupted-startup path, keeping its journal for recovery. Process activity is read with `ps`, or from `/proc` on Linux systems without `ps`, so stall detection also works in minimal Linux environments. No project-state migration is needed.

## 3.08

released: 2026-10-29

update-impact: automatic

### Structural Changes

- Add `_Axis/Resources/archive-storage.py` and revise `^archive` for persistent Never/Default/Aggressive policy, family-local tracked Archive folders and verified external cold storage. `_Axis/ColdStorage/` is optional project-owned locator/support history, created on demand and never shipped populated. Family catalogs are `Archive/COLD.md`; original IDs remain reserved offline.
- New update recovery lives under `_Temp/Update-{ID}/`, new merge journals/rollback objects under `_Temp/Merge-{ID}/`. Durable `_Axis/Updates/{ID}/recovery.json` and `_Axis/Merges/{ID}/recovery.json` pointers protect pending work. Exact Git checkpoint blobs replace matching preimage copies; dirty/untracked/non-Git changes retain minimal temporary copies.

- Add optional `_Axis/Resources/axis-launch.py` and shared `model-access.py`; the POSIX `axis` entry supports deterministic tmux create/reattach and bounded project discovery. Installation is opt-in. API credentials enter only the selected child environment under explicit paid authority.
- Add `_Axis/Resources/message-paths.py`, `message-archive.py` and `team-allocation.py`. Messages use `_Axis/Messages/Individual/`, `_Axis/Messages/Teams/{Team ID}/` and corresponding `Archive/` paths. Main reserves separate Team budgets and slots; ordinary Team mutations use their own workspace lock. Main serializes allocations, member bindings and shared admission. Global maintenance requires actual quiescence.
- Add `_Axis/Resources/adoption-harmonize.py`, frozen and hash-bound by the update transaction. It scans all present `_Axis/`, `_Memos/`, `_Wiki/` and `_Dev/` trees once at adoption, with resumable metadata chunks, scoped WORM repair, minimum temporary recovery and a compact completion report.

### Project-State Migrations

- Add Archiving (Default) and Cold Storage Location (unconfigured) to `_Axis/SETTINGS.md` only when absent, using the template descriptions/ranges. Preserve existing valid values and explicit archiving opt-outs as Never. Do not infer an opt-out from Archive in Git: that setting controls old payload tracking. Retain legacy Archive Location and Archive in Git values and their resolver; never silently bind a new cold destination or recommit ignored external history.
- New archives use family-local tracked folders. Migrate old in-project history only with exact move receipts, reference repairs and dependency review; catalogue existing external history in place after an approved binding, without downloading its bodies. Unavailable or unclassified legacy history remains held. Keep active Task/Snapshot indexes focused on active records after verified moves; archived details remain discoverable by family listing.
- Preserve unfinished legacy update and merge journals in their original layout. Never age-delete their recovery. After valid fresh update consumption, updater-only completion or released rollback, retain compact completion provenance and retire new temporary payload to dated Trash. Compact accepted legacy journals using their original verified manifests, including the newest accepted transaction. A completed new merge retires recovery only after a fresh combined-project startup validates it. Ordinary Trash grace still applies.

- Add Model Access (`subscription`) and optional Model Access Claude/Codex overrides only when absent. Preserve valid choices. `either` prefers included access and never grants paid fallback. The new per-session `model-access` Flag is local/ignored and appears in status and Dashboard without account or credential values.
- Quiesce every old coordination writer before installing the v2 placement protocol. Keep historical events, spent budgets and unresolved attempts. Do not infer that a maintenance marker alone stops old processes. New native Teams receive independent reservations; old Teams retain exact accounting until Main explicitly reconciles them.
- Adoption repairs corroborated legacy Message and family locations, record names, missing Task metadata/index links, orphan support and real cross-root links. Leave uncertain content in place with warnings and continue Ready; later startup does not repeat the pass. Missing optional index observations are unverified, not a new admission gate. Never rewrite historical facts or silently claim a repaired test/signature.
- Main integration plus proven terminal/physical/accounting settlement permits immediate local Team Message archiving at Default/Aggressive. Never disables policy archiving. Late results retain their original Team identity in Individual without reopening the archived folder. Legacy identity/support aliases remain available.

### Retired Paths

- No existing project-state path is unconditionally deleted. New payload creation moves from permanent Updates/Merges journals to exact protected Temp directories; legacy readers remain until their verified migration/retirement completes.

### Verification

- Qualify launcher create/reattach and both-provider subscription/API startup, child and Team routes; pre-call paid refusal, effective-authentication checks and credential-free output. Live tests require their own bounded spending authority.
- Qualify grant conservation, source-release-before-destination transfers, exclusive worker bindings, independent Team progress, stale ownership/old-writer barriers, closed-message retention and exact identity lookup.
- Qualify ordinary/RSI adoption, skipped-version/updater-first compatibility, exact WORM scope and negative forgeries, interrupted writes, third-value preservation, real READY with unresolved content, repeated startup and native/Linux/package behavior.
- Publish exact ZIP/checksum assets with keyless Sigstore bundles from the production signing workflow; verify exact issuer/workflow identity, tamper and wrong-identity negatives. Historical assets are not re-signed.

- Qualify Never/Default/Aggressive persistence and dry-run, terminal retention and active/dependency holds, warm moves/index/reference handling, offline cold identity lookup, interrupted copy/retirement/retrieval and existing external history catalogue migration. Preserve ordinary naming, WORM and staged Git checks.
- Qualify Git and non-Git recovery, unavailable checkpoint and third-value refusal, interrupted apply/release/consumption, compact completion receipts and legacy compaction. Preserve all lifecycle ownership/authorization controls. Verify fresh merged-startup disposal, content-drift holds, and pointer protection during cleanup.
- Preserve active coordination accounting and budget dependencies locally. Validate new settings/defaults in the normal reviewed update plan, repeat-idempotence and legitimate upgraded Git commits; populated old history and settings must survive.

## 3.07

released: 2026-10-29

update-impact: automatic

### Structural Changes

- Revise `_Axis/Commands/merge.md`, `_Axis/Practices/Merging.md` and `merge-project.py` to retire source scratch/Inbox/Trash and entry/license scaffolding, preserving reviewed non-Axis README content separately and exact recovery evidence.
- Add `_Axis/Commands/split.md`, `_Axis/Practices/Splitting.md` and `_Axis/Resources/split-history.py` for new child setup with directly relevant parent history. `_Axis/Splits/` is optional project history, created only by a split and never shipped populated.
- Add `_Axis/Practices/FaultTolerance.md`, the Fault Tolerance Setting and managed default Directive, Profile values and Dashboard display. Narrow cosmetic WORM checkpoint receipts use optional immutable `_Axis/Repairs/` originals; preserve these as project state.

- Add `_Axis/Practices/ExternalTeams.md` and `_Axis/Resources/external-team.py`; existing coordination readers now recognize explicitly proposal-only External controls. Scoped members return through External; only Main accepts project integration.

### Project-State Migrations

- Add Fault Tolerance to existing `_Axis/SETTINGS.md` only when absent, with Value 1 and the current template description/range. Preserve every existing value. This introduces bounded default completion tolerance, never monetary or authority grace; hard deadlines remain strict. Profile values apply only when User selects a Profile, not by resetting the project during update.
- Preserve existing Teams, Messages, Jobs, membership and budgets unchanged. New External issuer/proposal fields are for newly created records only; older readers cannot interpret them, so use the coordinated update boundary before creating External Teams.
- Startup appends the new Fault Tolerance Directive from `_Axis/Resources/Default-Directives.md` only if absent and not explicitly omitted; preserve existing customized Directives. Preserve all merge/split/repair journals. No existing project is merged, split, repaired or rewritten merely by updating.

### Retired Paths

- None. Source cleanup occurs only in a newly authorized merge, not as a global update migration.

### Verification

- Verify absent-only Setting migration, Directive append/opt-out, all three Profile values and Dashboard display. Check merge discard/extraction/recovery, split selective history/provenance/no inherited authority, and exact cosmetic repair receipts plus denied substantive/checked-history changes.

## 3.06

released: 2026-10-28

update-impact: automatic

### Structural Changes

- Add optional `_Axis/Resources/team-route.py`, `team-route-observation.py` and `team-closing.py`. Native included-route execution requires a trusted Host verifier and exact dispatch binding; bounded private output is retained during execution. A selected canonical closing contract tracks ready/release/ack/result/DONE without certifying process termination, content acceptance or billing.
- Checked Team tools add compact inbox/closing status, targeted canonical Message reads, and purpose-specific waits. Positive waits default to answers rather than receipts; explicit observation/all modes remain available. An explicitly selected closing contract survives broker restart and ends ordinary tool participation after canonical DONE.

- Add `_Axis/Practices/Teams.md`, `Collaboration.md`, `_Axis/Resources/team-plan.py` and `Team-Patterns/` examples. Separate reusable infrastructure from selected working methods; optional charters bind a structural plan and canonical digest. Existing prose charters remain valid.
- Add opt-in cumulative money/runtime budgets to coordination and scheduling. Retain reservations, uncertain effects, usage and clock across explicit extensions; preserve legacy charter semantics. Budget holds remain resumable, and estimates do not independently terminate native-budget work.
- Derive actionable Main Messages by recipient and lifecycle while retaining canonical peer history. Explain project, Job and Team capacity separately; dormant unrelated Job limits do not reserve capacity, and uncertain holders remain occupied.

- Generated Message subjects shorten at word boundaries, preserving complete record identifiers and the full body. Existing immutable Messages and checksums remain unchanged.
- `_Axis/Resources/coordination.py` permits Main acceptance and closing of retained results after the execution cutoff within still-valid authority. New execution, expired authority, stale epochs and invalid output still refuse. Preserve original timestamps and prior failed-attempt evidence.
- `_Axis/RULES.md`, `Rules/Budget.md`, Coordination practice/manual and generated starting context require preserving work and requesting an extension at a budget or deadline boundary. Complete already-authorized acceptance; distinguish a resumable hold from failed work. No record schema change or automatic replay.

### Project-State Migrations

- Preserve all Team/Job/Message histories, artifact revisions, prior usage and existing charters. No new record family or automatic closing contract is created. New route captures remain in the owning Message support folder; never overwrite, delete or automatically replay an interrupted capture. Selected closing is bound explicitly by the launcher; missing optional helpers leave unselected ordinary/manual workflows available.

### Retired Paths

- None.

### Verification

- Verify purpose-specific cursor/history preservation, exact selected closing replay and post-DONE restrictions, optional-helper absence, durable prefixes across interruption, output bounds independent of execution, stale writers, exact route requests, missing usage and unreleased uncertain holders. Frozen oracles remain unchanged; local fake-process tests do not qualify a real provider, billing or multi-user storage.
- Verify unchanged legacy replay, native budget/recovery, direct peer communication, Main-only projections, capacity occupancy, plan create/amend/replay and compiled startup. Existing canonical records are not migrated or rewritten.

## 3.05

released: 2026-10-26

update-impact: automatic

### Structural Changes

- Refine `^merge` and `_Axis/Resources/merge-project.py` to absorb project folders using schema-2 journals, full record imports with preserved timestamp IDs, combined Memos/Wiki, repaired links and checked source-infrastructure removal. `_Axis/Resources/record-check.py` validates the typed archived import namespace. Abandon independent source Git repositories without merging histories.

- Add direct teammate/broadcast Messages, bounded canonical inboxes and optional checked Team tools in `_Axis/Resources/coordination.py` and `checked-session.py`. New charters create `_Axis/Teams/{ID}/members/{slot}/work/`, immutable `artifacts/{revision}/` and Main-owned `shared/`. Main retains project integration and control.
- Restore concise grouped bullets in `_Axis/GLOSSARY.md`; update its User Manual and Specification links.

### Project-State Migrations

- No project is merged or moved by update. Existing schema-1 merge journals, pinned engines, retired-source markers and history keep their original behavior; finish or abort an unfinished transaction before starting a new absorption. New imported Snapshot/coordination history uses the configured `Archive/Imports/{transaction}/` namespace and grants no active authority.

- Preserve existing Team/Job/Message records, outputs and scopes unchanged. New collaboration rights require a newly admitted version-1 collaboration charter and explicit disposition of earlier attempts; no automatic widening or relocation. Fence a former member session before rebinding its workspace. Preserve all published revisions and causal review/acceptance records across updates and archival.

### Retired Paths

- None.

### Verification

- Qualify unrelated-folder placement and unchanged child-folder placement, full record/status/date preservation, minimal timestamp collision mapping, repaired references, combined Memo/Wiki content and raw-source immutability. Verify source Git abandonment, exact destination checkpoint, all pre-acceptance rollback boundaries and accepted cleanup that preserves unexpected content; retain legacy journal/startup/update guards.

- Verify direct routing, own-write/peer-read tools, immutable revisions, stale/expired and unsafe-path refusals, Main overlap/base checks and legacy charter behavior before release.

## 3.04

released: 2026-10-25

update-impact: automatic

### Structural Changes

- Add explicit Main-accepted shared launch budget renewal with exact new User-grant binding, immutable predecessor history, cumulative charges and active reservations. Preserve existing Job/Team limits, expiry and shared minimum within each grant generation. Resolve archived authority through configured family/year history.
- Preserve merge objects as exact Git binary bytes, including original line endings.
- Add `^merge` with reviewed consolidation/child absorption, preserved source history, bounded transaction support, interruption recovery and durable source retirement.
- Feedback drafts use exact form headings, enumerated bug categories and explicit confirmation/delivery mapping, with an optional read-only format checker.
- New Memo and Review filenames use unique UTC millisecond timestamps followed by the subject. Shared timestamp claims include live and archived Memo prefixes; status reporting reads and chronologically sorts both new and legacy names. Existing Memos and legacy report migration destinations retain their names.
- Memo archiving preserves resolved link destinations through a recorded destination-only correction; retain prose, dates, move receipts and interrupted-move recovery bytes.
- Merge source maintenance/retirement is checked during admission, lease renewal and guarded writes, including previously admitted sessions. No source instruction or schedule gains authority from import.

- Require exact own Marker role/session and Main ownership before renewal; continuation never adopts an unbound global identity.
- Add `_Axis/Resources/Displaced-Session.md`: predictable no-write handling for displaced persistent sessions, explicit fresh-session continuation in the same conversation, own boot-version checks, and takeover intent/completion Logs. Keep lease thresholds, explicit role controls and host settings.
- Add `_Axis/Resources/coordination-layout.py` and `_Axis/Resources/supervision-tree.py`. Genuine startup creates missing coordination families and empty summary files without overwriting project state. Recursive oversight covers all descendants by default through verified bounded parent relays; preserve nearest-parent transport and each Main acceptance.
- Include `_Axis/Resources/record-check.py` in the updater set supported by 3.04 engines; qualify the original three-file bootstrap followed by checker-only installation for clean older checkpoints, retaining explicit pre-checkpoint compatibility holds. Ignore timestamp-shaped components only inside `_Temp/` paths and support exact approved first-commit receipts without an existing HEAD. Delegated update completion verifies the child's adoption commit.

- Quote carried Subagent Tracking arguments so multiword scopes and statements remain single arguments. Clarify retained-lock recovery evidence and scheduled report admission, dispatch and validation boundaries; no automatic lock reclamation or replay is introduced.

- `_Axis/Resources/Legacy-Updater-Bootstrap.md`, `_Axis/Resources/Legacy-Checkpoint-Recovery.md` and `_Axis/Resources/legacy-checkpoint-patches.json`: conditional old-engine bootstrap and exact known-checker maintenance data; no startup loading, automatic record edits or hook bypass.
- `_Axis/Resources/checked-session.py` and `Checked-Session.md`: optional explicitly scoped MCP tools, complete local canonical replay and atomic record creation. Ordinary startup does not load them; host confinement must be separately verified. Add their Manifest, Coordination and Timestamps routes.
- Conditional checked completion: separately granted own-session save refresh, created-record readback and Snapshot indexing, exact final-response formatting and explicit own-Main retirement. Preserve ordinary save duties, lease/ownership boundaries and stopped-session behavior; no arbitrary file editor or automatic host deployment.
- Speaking, lifecycle presentation, boot/turn output and paired checks: close with `> READY {Folder}:` or `> READY {Folder} (background tasks running):`, after one blank line and without a closing divider. Opening header and response exceptions remain unchanged.

### Project-State Migrations

- Create missing `_Axis/Merges/` during startup/adoption without replacing existing journals or retirement state. Preserve it as project-owned state during future updates.
- Supply absent `.gitkeep` retention files in existing Merges and coordination folders without changing their other contents or indexes.

### Retired Paths

- None.

### Verification

- Verify merge source/destination identities, preserved history and origins, exact approved payloads, interrupted recovery, retired-source write refusal and Git checkpoint/retention behavior. Recheck existing and new folder initialization, Memo link destinations and feedback form fidelity.

- Verify all carried Tracking commands preserve multiword arguments. Verify shared-budget renewal against exhaustion, invalid grants, branch/stale authority, retained charges/reservations and archived history; confirm retained-lock hold/recovery boundaries and independently validated scheduled outputs; no automatic lock recovery claim.

- Reproduce dirty old-checker refusals and qualify exact recovery with retained staged/unstaged edits, normal hooks and planted integrity failures; unknown checker bytes remain held.
- Qualify checked-tool scope, expiry/lease, links, replay corruption/missing history, atomic creation and unavailable-host behavior. Verify both READY variants and no closing divider, retaining the opening header and exact-output exceptions.

## 3.03

released: 2026-10-23

update-impact: automatic

### Structural Changes

- Coordination reuses only successful decoding of freshly read identical bytes in a bounded process-local cache; filesystem, link, size, identity and history checks remain fresh. Budget scans reuse one Team snapshot per operation.
- Coordination and Delegation require immutable authority references, persisted dispatch for every host route, aligned evidence scopes, and truthful checkpoint/capacity recovery.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- Compare cached decoding with the unchanged decoder and verify tamper detection, object isolation, bounded retention and concurrent reads; qualify unchanged coordination/scheduling suites, performance, loaded soak and release gates. Retain live scope failures separately from accepted artifacts.

## 3.02

released: 2026-10-22

update-impact: automatic

### Structural Changes

- Scope update-evidence rename detection to each transaction and account for exact compaction deletions. Keep immutable-record and local-reference gates; cross-project links warn and log without refusing a commit. Add exact commit-bound User approvals for otherwise irreparable record refusals.
- Require a local checkpoint after update adoption, including delegated and updater-only updates. Audit and refresh report precise checkpoint blockers.
- Add guarded one-call Tracking timestamp/append/readback in `startup-state.py`; require actual pre-write INTENT and honest current-time retrospective reporting. Clarify interruption, completion, wait and finite-schedule evidence limits. Check per-invocation temporary-directory bindings before separate session launches, without persistent host changes or claims of filesystem confinement.

- Developer attribution and contact move from SimAxis to Kenneth Younge Advisory (kennethyounge.com) and support@axisworkflow.ai. Buy Me a Coffee now points to buymeacoffee.com/axisworkflow. No MIT license or CLA terms change; Kenneth A. Younge remains the copyright and trademark owner.
- Replace `_Axis/Branding/` whole with supplied Branding 2.0.2. Wording changes and repacked IBM Plex Mono WOFF2 bytes only; verify every file against its package manifest. The full root `Branding/` remains development-only.

### Project-State Migrations

- Preserve existing records unchanged. Before Review/Status-to-memo migration, append a structured `Reference move` Log with old path, descriptive destination and exact digest. This durable alias preserves old identifiers and citations. Approved Trash moves use the same history; purging Trash retains the receipt. Already-migrated reports may recover aliases only from byte-matched history.
- Reference-warning and explicitly User-approved checkpoint-override receipts remain project-owned Logs. Do not ship populated receipts or replace local history.

### Retired Paths

- None.

### Verification

- Confirm consecutive real updates, compaction, parent provenance, Review migration and a terminal Task's trashed memo can commit without overrides. Altered retained evidence, local missing references and mismatched/replayed approvals still refuse.
- Verify Tracking first append/readback and refusal under missing/killed/stale leases, malformed lines, symlinks and hardlinks; keep existing prefixes unchanged.
- Verify scheduler load repairs and retained result attachments under the existing regression, crash and full-soak evidence; run the complete native/Linux release suites.

## 3.01

released: 2026-10-21

update-impact: automatic

### Structural Changes

- Fix fresh packaged coordination: ignore only safe empty `.gitkeep` placeholders in record families so Teams, Messages, Jobs and Schedules can be read and indexed. Reject nonempty or linked substitutes.

- Scope coordination archive reads and index links to family directories and compatible flat year folders; skip unrelated evidence and support trees, refuse relevant macOS cloud placeholders before opening, and preserve prior indexes when history is unavailable.

- Startup banners show the effective Context Management method between Version and Status; fast and manual startup use the same display.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- Confirm exact row order and Context values for Two-Pass, Default, missing, blank and unrecognized settings without changing the saved Setting.
- Verify scoped archive lookup and unchanged indexes on unavailable history; preserve record identity, deduplication and compatible flat-year archives.
- Verify fresh packaged coordination with safe empty placeholders and a validated Job; refuse nonempty, linked and directory substitutes.

## 3.00

released: 2026-10-20


update-impact: automatic

### Structural Changes

- Add `_Axis/Resources/coordination-record.py`, `coordination-submissions.py` and `_Axis/Practices/Submissions.md`. Teams, Messages, Jobs, Schedules and Submissions have readable Subject-first Markdown, checked trailing payloads and SHA-256 footers. Original submissions remain under visible `Submissions/_received/`; old Requests history keeps its original bytes.
- Coordination: add `_Axis/Teams/`, `Messages/`, `Jobs/`, `Schedules/`, `Submissions/` and derived `_Axis/TEAMS.md`, `_Axis/MESSAGES.md`, `_Axis/JOBS.md`, `_Axis/SCHEDULES.md`. Preserve project-owned contents on update; create only missing empty families/indexes. Initialize one portable `project-id:` UUID in PROJECT.md without replacing other fields; copied projects keep identity but require explicit dispatcher activation. New unrelated projects mint new UUIDs.
- `_Axis/Resources/guardrails.py` protects immutable Teams, Messages and Jobs; helper scope denies canonical Coordination and Scheduling writes, while External additions route through Submissions. Installed hooks pick up the new family and scope rules without reinstalling. Preserve all existing records.
- Session startup retains launch and cleanup uncertainty when post-launch setup or termination fails, with bounded cleanup waits and durable local recovery receipts. Diagnostic process IDs never authorize later signaling. No existing project record is replaced.
- Add dedicated Team Leader, immutable causal control/validation events, finite Jobs and aggregate reservations; preserve Main acceptance, lease, User-only gates and scoped worker proposals. Add exact session adapters/launcher and acceptance-before-retirement Inbox receipts. Optional accelerators disclose unavailable operations; manual separate-session operation remains.
- Add portable Scheduling definitions/revisions, occurrence deduplication, bounded time/overlap/retry policies and a typed external trigger. Migrate reviewed schedule Notes with provenance, paused when uncertain; do not create real host jobs or grant recurring child mutation authority. Default residency remains on-demand; warm/managed/reboot restoration require opt-in. Preserve Settings, custom instructions, ENVIRONMENT and all historical records.
- `_Axis/Resources/Template-Mindset.md` changes Verbosity `-1` to brief updates covering major actions, results and blockers, omitting code excerpts, diffs and command output unless User asks. All other levels retain their guidance.
- New `Explain Download Permissions` default in `_Axis/DIRECTIVES.md` and `_Axis/Resources/Default-Directives.md` explains file contents, uncertainty and save versus follow-on effects before download approval. It preserves existing Permissions and installation gates without requiring approval for every retrieval.
- New `_Axis/Practices/LinkMaintenance.md` and the `Maintain Valid Links` default Directive define repair permissions and exact historical exceptions. `record-check.py` reads optional project-owned `EXCEPTIONS.md` in the control folder and supports exact Markdown destination corrections with `correct --link`; scanner and hook reports distinguish acknowledged exceptions from genuine defects.
- `_Axis/Commands/install.md` adds an optional Cloudflare route that reads the official agent-setup prompt, selects the current host's route and preserves Axis installation approval, authentication and verification boundaries.

### Project-State Migrations

- Migrate the live 2.09 `_Axis/Requests/` queue into `_Axis/Submissions/` after update consumption and genuine Main startup. `coordination-migrate.py` records a readable checksum-protected plan, copies/readbacks exact bytes and retires only unchanged sources, then writes a completion receipt. It does not create Messages or execute work. Main subsequently imports through the sole Submissions path, preserving accepted-as-done, declined and referred Task outcomes. Preserve historic `Archive/Requests/` bytes and source references. Collisions, partial moves and late old-path traffic are held for recovery; unavailable history holds import/deduplication. After new-format writes, rollback needs reviewed export/reconciliation.
- When adopting this change, regenerate `_Axis/MINDSET.md` through `Draft-Mindset.md` for projects with Verbosity `-1`, even if the existing value-only provenance stamp matches. Preserve every Setting value and custom standing instruction; other Verbosity levels need no regeneration for this change.
- Startup appends `Explain Download Permissions` when missing through the existing default-Directive merge; customized entries and explicit omit markers remain unchanged. No download, installation or configuration change occurs during update.
- Preserve optional `_Axis/EXCEPTIONS.md` byte for byte. Create it only on first justified exception, never during update or as populated release content. No historical record is rewritten by migration. The normal default-Directive merge adds the new trigger without replacing customized entries. Repair authorization changes to Autonomous without repair confirmation, routine Default without confirmation, and Restricted with confirmation for every repair. Cloudflare setup is opt-in; no host installation or login occurs during update.

### Retired Paths

- `_Axis/Practices/Requests.md` is replaced by `_Axis/Practices/Submissions.md`. The live `_Axis/Requests/` directory is moved by the recoverable migration, preserving original contents; fresh projects create only Submissions.
- `_Axis/Requests/.gitkeep` is an empty retired template; `_Axis/Submissions/.gitkeep` starts the submission queue. Preserve every actual legacy Request for migration; this is not deletion of the legacy record directory or its history.

### Verification

- Verify repeated/interrupted migration, origin collisions, original-byte preservation, record identity/archival, forged/stale controls, lease loss without helper renewal, duplicate triggers, DST/revisions/expiry, transfer recovery and missing-adapter manual operation before release.
- Verify all 65 Mindset selections remain present, only Verbosity `-1` guidance changes, and regeneration incorporates it without altering Settings. Verify the same-value migration and preservation of custom standing instructions before release; source checks alone do not establish live compliance.
- Verify matching download defaults, trigger boundaries, exact append, idempotence, case-insensitive customization preservation and opt-out. Offline checks do not establish live model activation reliability.
- Verify exact/stale/invalid exception handling across ordinary, staged, range and hook views; no global suppression or history rewrite; exact link correction receipts refuse unrelated edits. Verify both default-Directive copies, optional-state preservation, manual fallback and Cloudflare source/approval boundaries. Full release checks remain required before promotion.

## 2.09

released: 2026-10-19

- `^^update all` now updates nested projects in parallel instead of one at a time. A parent still finishes before the projects nested inside it, and projects that share one Git repository still go one after another.
- To mention a record you know is missing, write `(missing)` right after its ID. `^save`'s commit check and the reference scan then accept it, while an unmarked ID that names nothing is still refused.
- With `^install guardrails` on Claude Code, the hook now also refuses a write that adds a malformed record ID or one that names no record, at the moment it is written. The commit check at `^save` still catches the same problems on every host.
- New: `^feedback` sends a bug report, feature request or question to the Axis developers. Your Agent prepares it (environment, reproduction, a duplicate search that asks first), removes private material, shows you the exact text and sends nothing until you type `send`. Security problems go to private reporting instead.

update-impact: automatic

### Structural Changes

- New `_Axis/Commands/feedback.md`; `_Axis/CONTRIBUTING.md` points reporters to `^feedback` and the issue forms; Manifest, User Manual and Specification updated. No project-state change.
- `_Axis/Practices/Supervision.md` `^^update` step 6: projects update in parallel waves by nesting depth (at most Max Concurrent Sessions at once; projects sharing one Git repository serially). No project-state change.
- `_Axis/Resources/record-check.py`: an identifier followed by `(missing)` is acknowledged, not a finding; identifiers listed in `_Dev/Evidence/DELETED.md` resolve. `_Axis/Rules/Timestamps.md` documents the marker. No project-state change.
- `_Axis/Resources/guardrails.py`: Write, Edit and MultiEdit on a record, index, Plan or Memo are refused when they add a malformed or dangling identifier (reusing `record-check.py`'s scan). Installed hooks pick it up without reinstalling. No project-state change.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- None.

## 2.08

released: 2026-10-17

- `^shutdown` now always saves first, so on the computer you are leaving `^shutdown` alone completes the handoff. The save inside shutdown never asks a question: it leaves scratch files in place and, when a send cannot complete, reports that and still shuts down.
- New: Memos. When your Agent has something you will want to read later (decisions for you, next steps, findings, a report, or the long version of a short reply), it writes a dated Markdown memo in the new `_Memos/` folder, such as `2026-10-17 - Decisions for release 2.08.md`, and keeps the chat reply short. You can answer inside a memo; anything big or hard to undo still needs your yes in the conversation. The new **Memo Generation** setting (0-4, default 2) decides how often memos are written; `^memo` writes one on request and `^memos` lists them. Finished memos move to `_Memos/Archive/` during `^refresh`.
- Reviews are now memos: `^review` writes `YYYY-MM-DD - Review - {topic}.md` in `_Memos/`, and the previous Review moves to the archive. The first startup after this update moves your earlier Reviews into `_Memos/Archive/`.
- New, optional: `^install guardrails` adds a Claude Code hook that stops an Agent from editing a write-once record (a Log, Snapshot, finished Task and the like) or creating a misnamed one, keeps helper agents out of `_Axis/Secrets/`, and keeps the Wiki and Cross-Examination helpers inside their own folders. On OpenClaw, the same command adds a plugin that keeps an External Agent to adding new files in project folders, with no spawning and no Secrets. It is opt-in and changes your host settings only with your approval.
- A session that another session took over now says so at its next turn ("taken over"), instead of reporting a lost lease, which could have led to two Main sessions.
- A write-once record (a Log, Snapshot and the like) that points to the wrong record can now be corrected, with your explicit approval for that record: only the wrong identifier changes, and a correction Log records it.
- `^refresh` and `^audit` now check that record references hold together: malformed record IDs, IDs that name no record, and links whose target moved or vanished. `^refresh` repairs what can safely be repaired and reports the rest. `^save` refuses a commit that would add such a problem, `^resume` reports records a handoff left behind, and archiving repoints links to moved records.

update-impact: automatic

### Structural Changes

- `_Axis/Commands/shutdown.md` step 2: Main runs `^save` first, without questions (scratch stays in `_Temp/`, running Subagents do not stop it, save's handoff step 13 is skipped, a refusal, divergence, failed send or changed machinery keeps any local checkpoint and the shutdown continues); skipped when `^save` started the shutdown. Step 6 reports the save before the exit block. `_Axis/Commands/save.md` step 13: the shutdown it starts skips its own save. No project-state change.
- Memos: new root folder `_Memos/` (with `.gitkeep`; finished memos in `_Memos/Archive/`), `_Axis/Practices/Memos.md`, `_Axis/Commands/memo.md` and `_Axis/Commands/memos.md`, Setting `Memo Generation`, default Directive "Write a Memo" (in `DIRECTIVES.md` and `Resources/Default-Directives.md`). `Resources/boot.py` creates `_Memos/`, moves legacy Reviews, and lists `waiting on you` memos edited after their Updated time as pending replies; `Resources/Boot-Manual.md` step 10 does the same by hand. `Commands/review.md` saves a Review memo and supersedes the previous one; `Commands/refresh.md` archives finished memos; `Resources/status.py` reads Review memos and lists memos waiting on User; the Dashboard server serves `_Memos/` and `_Memos/Archive/` read-only and the Dashboard reads Review memos. `Rules/UntrustedContent.md` routes memo replies to the Practice. Manifest, Glossary, Practices index, Project Layout and Folders rules, User Manual and Specification updated.
- Guardrails: new `_Axis/Resources/guardrails.py` (Claude Code PreToolUse hook: write-once records and record names for every Agent; for helpers running as `axis-cx`, `axis-wiki` or `axis-general`, no `_Axis/Secrets/` and writes only in the role's folders; exit 2 refuses; `--check` self-test), helper role definitions in `_Axis/Resources/Helpers/`, an OpenClaw plugin in `_Axis/Resources/OpenClaw/axis-guardrails/` that runs `guardrails.py --external` for listed External Agent IDs (and refuses spawning and `_Axis/Secrets/`), and an `^install guardrails` route in `_Axis/Commands/install.md` (Claude Code and OpenClaw) that changes host configuration only on User's approval. `_Axis/Practices/OpenClaw.md` > Tool Surface mentions the plugin. No project-state change; nothing is installed by the update.
- `_Axis/Resources/turn.py`: a missing Marker whose `session-id` Flag names a newer, live, untombstoned Main prints `TAKEN OVER` (exit 6) instead of `LOST LEASE` (exit 4); every other missing Marker is still `LOST LEASE`. `_Axis/Resources/Claim-Session.md` > Takeover says so. No project-state change.
- Identifier correction: `_Axis/Resources/record-check.py` gains `correct --path --old --new` (replaces one wrong record reference in a write-once record and prints the Log fields), and `write-once` accepts exactly that change when the same commit adds an `Identifier correction:` Log naming it; `_Axis/Rules/RecordsAndWORM.md` states the rule. No project-state change.
- Reference scan: `_Axis/Resources/record-check.py links [--scope ...] [--archive]` reports `MALFORMED`, `UNRESOLVED`, `BROKEN-LINK` and `MOVED-LINK` findings in the record folders, indexes, Plan, Initiatives, Instructions and `_Memos/`, marking write-once records; `_Axis/Commands/refresh.md` step 6 runs it and repairs mutable files; `_Axis/Commands/audit.md` item 3 a4 reports it; `--staged` is a third record check in `_Axis/Commands/save.md` step 11 (refuses only problems a staged record adds), and `--range` runs in `_Axis/Commands/resume.md` step 1 after receiving. Rules: `_Axis/RULES.md` and `_Axis/Rules/Timestamps.md` (cite identifiers only by copying them), `_Axis/Rules/RecordsAndWORM.md` (write-once records cite by bare identifier); `_Axis/Practices/Archiving.md` and `Practices/Followups.md` repoint links after a move. No project-state change.
- First Boot: `_Axis/Resources/boot.py` (and `Boot-Manual.md` step 10), only before Project Setup completes, moves files under `.github/` marked `axis:production-only` into `_Trash/` and removes emptied folders; the Specification gains a First Boot section. No project-state change for an existing project.

### Project-State Migrations

- `_Axis/SETTINGS.md` (automatic): add `### Memo Generation` (value `2`) before `## Mindset Settings`, using the template's description and range. Preserve every existing value.
- `_Memos/` (automatic, at the first startup after the update, never in the update transaction): `boot.py` (or Boot-Manual step 10) creates `_Memos/` with `.gitkeep` and moves each report in `_Axis/Reviews/` and `_Axis/Status/`, contents unchanged, into `_Memos/Archive/` as `YYYY-MM-DD - Review - {topic}.md` (local date from the record timestamp, topic from Line 1, ` (2)` on a collision), then removes the emptied folders. A folder still holding unrecognized files is left in place and reported. Reviews archived under the Archive Location stay where they are.
- `_Axis/DIRECTIVES.md`: no update-time edit; startup appends "Write a Memo" from `Resources/Default-Directives.md` as for every new default Directive.

### Retired Paths

- `_Axis/Practices/Reviews.md` (folded into `_Axis/Practices/Memos.md`).
- `_Axis/Reviews/` and the pre-2.01 `_Axis/Status/` as live folders: emptied into `_Memos/Archive/` at the first startup after the update.

### Verification

- Native suite on the frozen checkpoint, the local Docker Linux gate, the release-contents check, and live Claude Code checks (Memos round trip, `^shutdown` saving first, guardrails) plus a live OpenClaw External guardrails check.

## 2.07

released: 2026-10-15

- A parent project can now direct its child projects: `^^do <child> <task>` hands a child an order (and, with `with`, a document for its Inbox) that a session in the child carries out under its own rules, refers back to you, or declines for a stated reason. Each child's new Parent Authority Setting (`direct` or `advise`) decides how far its parent may go. Nesting a project grants that authority; for the ordered task the order outranks the child's standing instructions, and pushing, publishing or spending go ahead only on your approved list. The child saves a checkpoint first and names it as the rollback point. On hosts that keep background work running, such as Claude Code, the parent runs the child in the background and you can keep working.
- Startup now greets you as Axel, and replies open with the Axis header and close with `READY FOR INPUT` more reliably.
- When a host resumes a chat read-only (for example a sandbox that blocks file changes), the per-turn check now says the host is read-only and asks you to rerun with write access, instead of wrongly reporting the session record as missing.
- A new conversation now takes over a Main session that has gone quiet, instead of telling you to run `^refresh`: after 24 hours at `Restricted` Permissions, 7 at `Default` and 3 at `Autonomous`. Before that it asks you, recommending takeover; a session active within the last hour still makes the new one an External Agent that offers `^promote`. Startup also clears session records over 24 hours old and says what it cleared.
- `^install ollama` now runs the planted-flaw check five times and makes the local model your Cross-Examination model only when it finds the flaw at least 4 of 5 times.
- Handing a project between computers now needs only `^resume` (or the new `^restore`) on the computer you join. Axis keeps the project on one branch (the remote's default, usually `main`) and moves it back there if it finds it elsewhere; resume saves unsent local work first and combines both sides when they changed different files. New Setting **Auto Send** sends your work at each recorded milestone and at `^shutdown` (on for new projects, off when this update adds it). Archive Location accepts a `~/...` path inside your home folder, so one setting works on every computer.
- Three small safety checks now run where Python is available: Axis creates records through one helper that keeps their names well formed and unique; `^save` stops before committing a misnamed record or an edited write-once record (a Log, a Snapshot, a finished Task, archived history and the like) and names the files; and Main checks every helper-agent prompt with a script before sending it.

update-impact: automatic

### Structural Changes

- Parent authority: new `^^do <child|all> <task> [with <path>...]` in `_Axis/Practices/Supervision.md` (with Inbox Routing); `_Axis/Practices/Requests.md` gains Directives (a verified parent directive carries User's typed authority); `_Axis/Practices/Subprojects.md` gains Parent Authority and allows a delivered file in a child's `_Inbox/`; `_Axis/Practices/Inbox.md` can deliver an item to a direct child; new Setting `Parent Authority`. User Manual and Specification document it.
- `_Axis/Resources/turn.py`: after `OK` (and any items), Main and External sessions get one line reminding them of the reply frame: start with the Axis header and nothing before it, end with `READY FOR INPUT ({folder}):`. No project-state change.
- Low-cost guardrails: `_Axis/Resources/startup-state.py` gains a `record --session {ID} --family {Family}` command (body on stdin or `--body-file`) that creates any Index-Detail record under the caller's own live Marker; admission and startup operations are unchanged. New `_Axis/Resources/record-check.py` (`names`, `write-once`) runs in `_Axis/Commands/save.md` step 11 before the commit, with manual fallbacks. New `_Axis/Resources/envelope.py` (`check`, `new`) is the preferred send-side check in `_Axis/Resources/Start-Subagent.md` > Envelope Validation. `_Axis/Practices/Timestamps.md` names the helper before step 1 (its manual steps are the fallback; the Optional Startup Helper section becomes Record Helper); `_Axis/Practices/Logs.md` and Start-Subagent's Marker step point at it; MANIFEST, User Manual and Specification follow. No project-state change.
- `_Axis/Resources/turn.py`: a renewal refused by a permission or read-only file-system error (`PermissionError`, or errno `EROFS`, `EPERM` or `EACCES`) prints `READ-ONLY` and exits 7, with no write; only a missing Marker prints `LOST LEASE` (exit 4). Entry files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`) name `READ-ONLY` in the later-turn step and are replaced as usual; the Specification's per-turn table follows. No project-state change.
- `_Axis/Practices/Markers.md` > The Lease gains the read-only rule (a refused renewal is not a lost lease: no shared writes, no Marker creation or repair, ask User to rerun with write access), so the compiled `_Axis/Resources/Starting-Context.md` carries it.
- Tiered takeover: `_Axis/Resources/Claim-Session.md` gains `## Takeover`. An idle foreign Main's last activity is the newest of its Marker `mtime`, last Tracking line and a later Log naming it; under 1 hour joins as External; under the [Settings > Permissions] limit (24 hours `Restricted`, 7 `Default` or unset, 3 `Autonomous`) the claim asks User; at or over it, or on User's word, the boot becomes Main. After admission the claim deletes the taken-over Marker, other Markers over 24 hours old and tombstones over 1 hour old with their Marker. `startup-state.py claim` adds `--take-over {ID}`, the `ask` status and `took_over`/`cleared` in `admitted`; `boot.py` prints `ASK` (exit 5), takes `--take-over`, and replaces the stale-record `^refresh` advice with one `Cleared` notice. `Boot-Manual.md`, `Start-Session.md` item 2, `Entry-Protocol.md`, `Start-External.md`, `Practices/Markers.md` > Liveness, `Practices/Agents.md`, `Rules/ExternalAgents.md`, `Rules/MarkersFlagsAndLocks.md` and the entry files (`If it prints ASK`) follow. No project-state change: [Settings > Permissions] already exists.
- `_Axis/Commands/install.md` Aptitude Check: fixture (d) runs five times on one assembled prompt at the sampling settings local Cross-Examination uses (model default `temperature`, no `seed`), one attempt each with no feedback retry; `flaw found {k} of 5`; the CX Model is set only at 4 of 5 or better. The other four fixtures keep one attempt plus one retry. `local-aptitude` gains Line 4 `flaw-check: {PASS|FAIL} {found}/5` (Line 3 keeps five `PASS`/`RETRY`/`FAIL` tokens; fixture (d) is never `RETRY`), and the optional `benchmark:` block follows it. `_Axis/Practices/Flags.md`, `_Axis/Resources/Start-Subagent.md` (CX precondition reads `flaw-check:`; local CX keeps the default `temperature` and no `seed`), `_Axis/Commands/audit.md`, User Manual and Specification follow. An existing `local-aptitude` Flag stays as written; without a `flaw-check:` row it gives no Cross-Examination evidence, and an existing CX Model setting is kept.
- `_Axis/Resources/boot.py` READY output: a greeting line under the banner tells Main to introduce itself as Axel, and the end-of-turn reminder becomes one required reply frame, printed as text, with the header first on every later reply, the closing on every reply and neither on progress notes. `_Axis/Resources/Boot-Manual.md` step 9 also greets as Axel. Wording only; no project-state change.
- `_Axis/Practices/GIT.md`: Resolve the upstream synchronizes on the remote's default branch (off it, the local shared branch is fast-forwarded to `HEAD` and checked out with no file changes; a remote side branch whose line contains the shared branch and `HEAD` is received); Take one action (renamed from Take one linear action) commits unsent local work in both modes and merges `--no-ff` when no path changed on both sides; Checkpoints gains Auto Send. `_Axis/Practices/Logs.md` triggers Auto Send after each non-lifecycle Log. `_Axis/Commands/resume.md` step 1 and `_Axis/Practices/Portability.md` (resume mutations) follow; `_Axis/Commands/save.md` steps 2, 6 and 13 integrate before saving, keep the Archive Location portable and fix receiver-side steps before sending; `_Axis/Commands/shutdown.md` sends under Auto Send or names unsent work. `_Axis/Practices/Commands.md` and `resume.md`: `^restore` is an alias for `^resume`. `_Axis/Practices/Archiving.md` and `_Axis/Resources/startup-state.py` (`archive_root`, read-only) accept a `~/...` Archive Location; `^save` and `^resume` rewrite an absolute home path to it. `_Axis/Resources/remote-freshness.py` startup notices and `_Axis/Resources/Check-Remote-Freshness.md` send unsent-work and diverged cases to `^resume`. A project already on another branch moves to the shared branch at its next `^save`, `^git` or `^resume`.

### Project-State Migrations

- `_Axis/SETTINGS.md` (automatic): add `### Parent Authority` (value `direct`) after `### Max Concurrent Sessions`, using the template's description and range. Preserve every existing value.
- `_Axis/SETTINGS.md` (automatic): when absent, add `### Auto Send` (value `off`, so existing projects keep sending only on `^save` and `^git`) after `### Remote Freshness`, using the template's description and range. New projects ship `on`. Preserve every existing value.

### Retired Paths

- None.

### Verification

- None.

## 2.06

released: 2026-10-13

- Startup shows a shorter loading line under the Axis header.
- When startup finishes, the whole banner (header and session details) appears again as one block after four blank lines, so it stands out from anything the agent printed while loading; the greeting follows it.
- A new end-of-turn frame: each finished answer starts with the spaced-out Axis Workflow title between two dividers and ends with a matching divider and `READY FOR INPUT` naming the project folder, for example `READY FOR INPUT (~/Projects/Taxes):` (or `READY FOR INPUT WHILE WORKING IN BACKGROUND (...)` while work continues).
- Helper agents now get the exact command for making a timestamp and a plain "add lines at the end only" rule in their instructions, so their activity lines stay correctly dated and are never rewritten.
- New `_Inbox/` folder in every project: drop anything for the project there, and Axis files each item into the right folder or the Wiki at the next session start, on `^inbox`, or during `^refresh`. Unclear or sensitive items stay put and Axis asks you.
- The Wiki's source folder is renamed from `_Wiki/Inbox/` to `_Wiki/_Inbox/`. Axis renames it for you at the first start after updating; point Obsidian or other tools at the new name.
- All banners now share one width: the startup banner, the end-of-turn frame and `^status` use 27-character dividers with a compact title line, and `^status` shows its time without the zone.

update-impact: automatic

### Structural Changes

- Entry files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`): the loading line is shortened, and step 3 shows `boot.py`'s banner block at the start of the reply after any pending items. `_Axis/Resources/Entry-Protocol.md` uses the same loading line. Entry files are replaced as usual.
- `_Axis/Resources/boot.py` prints the complete Ready block: four blank lines, the brand section, the session rows directly under its divider and a closing divider directly under the last row. `_Axis/Resources/Lifecycle-Presentation.md` > Main startup describes the same block for startups without `boot.py`.
- `_Axis/Rules/Speaking.md` > Final response boundary: new frame (27 `━`, the spaced-out Axis Workflow title indented by one space, 27 `━`, blank line, answer, blank line, 27 `━`, blank line, `READY FOR INPUT ({Folder}):`; background closing `READY FOR INPUT WHILE WORKING IN BACKGROUND ({Folder}):`); `_Axis/Resources/Lifecycle-Presentation.md` > Final response points to it. Wording only; no project-state change.
- `_Axis/Resources/Start-Subagent.md`: the carried TRACKING directive (and both worked prompts) adds the literal [Practices > Timestamps] step 1 command and an APPEND-ONLY clause. `_Axis/Rules/Subagents.md` requires prompts to carry formats and write disciplines verbatim. `_Axis/Practices/Tracking.md` names the line's timestamp form and the append-to-correct rule. Wording only; no project-state change.
- New `_Axis/Practices/Inbox.md` and `_Axis/Commands/inbox.md`; `_Axis/PRACTICES.md` indexes the Practice; `^refresh` gains step 13 (file the inbox); `boot.py` lists waiting items as pending (filed before the Ready banner), and the Practices index trigger and Boot-Manual step 10 cover the other paths (Start-Session is unchanged); `boot.py` also prints a reminder of the end-of-turn frame and its exact closing line; `boot.py` sets up the inbox folders and lists waiting items. Manifest, `.gitignore`, Rules (ProjectLayout, Wiki, UntrustedContent, RULES checklist), Practices (Folders, Wiki), Commands (wiki, onboard, update), Start-Project, Start-Subagent, Start-Wiki, Glossary, User Manual and Specification follow the five reserved folders and the `_Wiki/_Inbox/` name. Agents still never create or edit files in `_Wiki/_Inbox/`; inbox filing may move a User's file in unchanged.
- Divider width 27 everywhere: entry files step 1 (compact header), `_Axis/Resources/Lifecycle-Presentation.md` (shared style and Ready block), `_Axis/Resources/boot.py` (Ready block), `_Axis/Resources/status.py` (`STATUS` title, time without zone; the web page keeps `UTC`), `_Axis/Commands/status.md` and `_Axis/Practices/Status.md`. Wording only; no project-state change.

### Project-State Migrations

- Inbox folders (automatic): the first startup after this update (the fresh session every `^update` ends with) creates `_Inbox/` with an empty `.gitkeep` when missing, renames `_Wiki/Inbox/` to `_Wiki/_Inbox/` in one move with every file unchanged, and rewrites `_Wiki/Inbox/` paths to `_Wiki/_Inbox/` in `_Axis/Wiki/Input-Index.md`. `Library-Activity.md` and the Wiki schema are never rewritten. A project holding both Wiki inbox folders is left alone and told.

### Retired Paths

- `_Wiki/Inbox/` (folder) - replaced by `_Wiki/_Inbox/`; the first startup after the update renames it (see Project-State Migrations) and never deletes it.

### Verification

- `_Inbox/` exists with `.gitkeep`, and the merged `.gitignore` carries the `_Inbox/` rules and the four `_Wiki/` rules naming `_Wiki/_Inbox`.

## 2.05

released: 2026-10-07

- The Wiki moves from `Wiki/` to `_Wiki/`, beside the other folders Axis creates; `_Axis/Wiki/` keeps its administration files.
- Updating moves an existing project's Wiki automatically: the first startup on 2.05 renames `Wiki/` to `_Wiki/` with every file unchanged and points the Wiki's two index files at the new path.

update-impact: automatic

### Structural Changes

- The Wiki's root folder moves from `Wiki/` to `_Wiki/` (User decision, 2026-10-07): `_Wiki/` holds the Library and `_Wiki/Inbox/` the raw sources, while `_Axis/Wiki/` keeps the administration files. Every Rule, Practice, Command and Resource, the Manifest, Glossary, User Manual and Specification name the new path, and the reserved folders are now four underscore-prefixed folders. The release ships `_Wiki/Inbox/.gitkeep` instead of `Wiki/Inbox/.gitkeep`.
- `.gitignore`: the four Wiki rules name `_Wiki/` (`_Wiki/*`, `!_Wiki/Inbox`, `_Wiki/Inbox/*`, `!_Wiki/Inbox/.gitkeep`) and replace the `Wiki/` rules.
- `_Axis/Resources/boot.py` moves a project's `Wiki/` to `_Wiki/` at startup (see Project-State Migrations). `_Axis/Resources/Boot-Manual.md` gives the same step for startups without `boot.py`, and `_Axis/Commands/update.md` says the restart performs it.
- `_Axis/Resources/overlay-identity.py` and `_Axis/Resources/Load-Project-Overlay.md` exclude `_Wiki/` instead of `Wiki/` as a project-overlay location.
- `_Axis/RULES.md`: the Wiki Inbox line names `_Wiki/Inbox/`. The compiled core is regenerated.

### Project-State Migrations

- Root `Wiki/` folder (automatic): the first startup after this update (the fresh session every `^update` ends with) renames `Wiki/` to `_Wiki/` in one move, leaving every file inside unchanged, and rewrites root `Wiki/` paths to `_Wiki/` in `_Axis/Wiki/Input-Index.md` and `_Axis/Wiki/Library-Index.md`. `Library-Activity.md` and `Library-Status.md` (append-only) and `Library-Schema.md` (changed only with User approval) are not rewritten. When both `Wiki/` and `_Wiki/` exist, or `Wiki` is not a plain folder, nothing moves and startup tells User. A project without a `Wiki/` folder is unaffected. `^update` itself never moves Wiki content.

### Retired Paths

- `Wiki/` (folder) - replaced by `_Wiki/`, and `Wiki/Inbox/` by `_Wiki/Inbox/`; the first startup after the update moves the folder (see Project-State Migrations) and never deletes it.

### Verification

- The merged `.gitignore` carries the four `_Wiki/` rules.

## 2.04

released: 2026-10-05

- Context Management: a new Setting with a Two-Pass option that, in Axis's tests, used about 38% fewer tokens on Claude for question-and-lookup work with no loss of accuracy; Axis suggests the right value for the model you use.
- Secrets can now travel to a new computer with one password: run `unlock` in a terminal and Axis installs the key. Startup tells you the exact command when Secrets are locked.
- Projects open up to date: with Remote Freshness `auto` (the new default), startup pulls the other computer's commits when this copy has no unsaved work.
- New default Directives reach existing projects automatically after an update; "Act at the Permissions Level" stops needless "should I?" questions at Autonomous.
- The startup banner shows its header right away and the session details at Ready.
- Projects on a network share run one writer at a time, with fixes that let Axis start and save reliably there.
- `^status` shows the Context Management method.

update-impact: automatic

### Structural Changes

- Optional Secrets password unlock: `_Axis/Resources/secrets-capsule.sh` gains `password-set` and `unlock` and a `locked` status. `.gitignore` tracks `!_Axis/Secrets/.identity.age` and `.gitattributes` marks it `-text`. Preserve an existing `_Axis/Secrets/.identity.age` like `.recipient` and `.capsule.age`. No existing file changes meaning; projects without a password copy behave as before.
- Remote Freshness gains a third value, `auto`: startup fast-forwards a clean or receive-safe checkout when the upstream is simply ahead. `_Axis/Resources/remote-freshness.py` and `_Axis/Resources/boot.py` changed; under Fast Boot the startup check now runs inside `boot.py` for `on` and `auto`. Existing values are preserved; `off` and `on` behave as before. The shipped template now defaults to `auto` (new projects only).
- Context Management: new Setting (`Default` or `Two-Pass`), new Practice `_Axis/Practices/Context.md` (indexed in `PRACTICES.md`, listed in the Manifest), a new default Directive "Suggest a Context Method", and `boot.py` lists the Practice as a pending read when the Setting is `Two-Pass`.
- Startup banner in two parts: the entry files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`) print the Axis header before the loading line, and `boot.py` prints only the session details at Ready. Entry files are replaced as usual.
- Default Directives: new managed `_Axis/Resources/Default-Directives.md`. `_Axis/Resources/boot.py` appends any default Directive missing from the project's `DIRECTIVES.md` at startup, honouring `<!-- axis:omit-directive: {name} -->`; `Commands/update.md` and `Practices/Directives.md` describe it. New default Directives: "Act at the Permissions Level" and "Suggest a Context Method".
- Startup Secrets guidance: `boot.py` prints the exact terminal command when this computer cannot open the encrypted Secrets (locked, no key and no password copy, or `age` missing).
- Shared network folders: `_Axis/Resources/startup-survey.py` classifies a project on an SMB/CIFS/NFS/AFP mount as `host-storage=serialized` (one writer at a time), and `boot.py` says so. The Python helpers (`boot.py`, `remote-freshness.py`, `startup-state.py`, `update-transaction.py`) retry a busy or denied rename for up to 10 seconds. `flock` contention reported as permission denied counts as busy. `startup-state.py` closes the admission OWNER before removing its folder, which every startup on an SMB share needed. `Resources/Lock-File.md` gains "Shared Network Folders"; `Resources/Detect-Capabilities.md` documents the network-folder rule.
- `.gitignore` ignores `_Axis/Flags/starting.lock/` (the in-flight startup admission lock), so Remote Freshness `auto` can fast-forward during startup.
- `boot.py` suggests a Context Management value for the model in use (Two-Pass for Claude, Default for Codex/GPT).
- `^status` shows the Context Management method (`Context:` row; `context` in JSON).
- `_Axis/RULES.md`: one checklist line, re-check Permissions before asking "should I?". The compiled core is regenerated.

### Project-State Migrations

- `_Axis/SETTINGS.md` (automatic): add `### Context Management` (value `Default`) after `### Max Concurrent Sessions`, using the template's description and range. Preserve every existing value.
- `_Axis/DIRECTIVES.md` (automatic): the first startup after this update appends each default Directive from the new managed `_Axis/Resources/Default-Directives.md` that the project lacks. In 2.04 that is "Act at the Permissions Level", plus any earlier default the project is missing. Existing Directives are unchanged. Opt out per Directive with `<!-- axis:omit-directive: {name} -->`.

### Retired Paths

- None.

### Verification

- A project on a network share starts as `host-storage=serialized`. The two default Directives are present after the first startup on 2.04, unless omitted. Context Management is present in `SETTINGS.md` with the project's value or `Default`.

## 2.03

released: 2026-09-30

- A new `^status` layout: a `S T A T U S` title with the time, one block of rows (Project, Path, Model, Tasks, Follow-Up, Reminders, Agents, Version), then Summary, Current, Waiting on you, Reminders, Recent activity and Next decisions.
- Old update records are compacted after a newer release is adopted, so a project no longer grows by several megabytes with every update; the newest release's records stay whole.
- A `.DS_Store` file that macOS Finder leaves in the update folder no longer stops work.
- Brand package 2.0.1 and a User Manual tip on keeping Obsidian fast in a large project.

update-impact: automatic

### Structural Changes

- `_Axis/Branding/` is the SimAxis product package 2.0.1 (export names only; fonts re-exported; `manifest.json` lists every file with its SHA-256). `^update` replaces the package whole.
- A `.DS_Store` file that macOS Finder writes into `_Axis/Updates/` or a transaction folder no longer stops work as an unexpected update entry: `turn.py`, `boot.py`, `update-transaction.py` (`inspect` and transaction evidence), `Check-Update-Handoff.md` and `Boot-Manual.md` ignore a regular `.DS_Store` file and never count it as evidence.
- Old update journals are compacted (`_Axis/Resources/update-transaction.py` new `compact` action; `_Axis/Resources/Check-Update-Handoff.md` > Compaction; `_Axis/Commands/update.md`; `_Axis/Resources/Boot-Manual.md`; `_Axis/MANIFEST.md`). After a newer release is adopted, `consume` shrinks each older consumed transaction in `_Axis/Updates/` to its receipts, `authorization.md` and a `compacted.json` manifest (SHA-256 and bytes of every removed file). The newest adopted release stays whole. The first adoption of 2.03 compacts the existing backlog automatically.
- `^status` has a new layout (User design, 2026-09-30): a `S T A T U S` title with the time, one block of rows (Project, Path, Model, Tasks active / blocked, Follow-Up, Reminders, Agents, Version), then the sections Summary, Current, Waiting on you, Reminders, Recent activity and Next decisions (`_Axis/Resources/status.py`, `_Axis/Commands/status.md`, `_Axis/Practices/Status.md`).

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- An older `_Axis/Updates/` transaction that holds only its receipts, `authorization.md` and `compacted.json` is valid history once its manifest digest and receipts agree; the newest adopted release's transactions stay whole.

## 2.02

released: 2026-09-30

- A cleaner startup banner and end-of-turn frame: each finished answer opens with a spaced DONE title and closes with `{Project} - Ready for input...`; `^status` has a matching header and one aligned summary block.
- The Dashboard becomes a read-only way into the project: click any count, `More…` link or record title to read it in a pop-up; a ☰ menu opens the User Manual, Plan and record lists in new tabs; stronger contrast, a Snapshots card and a tidier layout.
- `^^update` checks each project's storage itself instead of trusting old records, and startup explains a cloud-synced verdict so a wrong one can be corrected.
- Agents keep routine Git in the background and no longer report commit details unless asked.

update-impact: automatic

### Structural Changes

- New look for the startup banner and the end-of-turn frame (User design, 2026-09-29). The banner drops the `│` and `+` marks: the spaced title sits between blank lines and two dividers, and the rows now read Project, Folder, Session, Version, Status, Agent (`_Axis/Resources/Lifecycle-Presentation.md`, `_Axis/Resources/boot.py`). A finished answer starts with a divider, the spaced title DONE with Summary of work, and a divider, and ends with a divider and `{Project} - Ready for input...`, or `{Project} - Background work in progress, but ready for input...` while a job that will report back is still running; a long-running service such as the Dashboard server does not count (`_Axis/Rules/Speaking.md`). `^status` text opens with a divider, the spaced title Axis Project Status and a divider, then one block of labelled rows in aligned columns (Project, Path, Version, As of, Task counts including planned, Follow-Ups, Reminders, Agents live); Git details are no longer shown (`_Axis/Resources/status.py`). Agents keep routine Git in the background and do not report commit identifiers or local-only commits unless User asks (`_Axis/Rules/Speaking.md`).
- `^^update` checks each project's storage itself instead of trusting its recorded storage Flags, which describe the last session's host and can be days old; a mismatch is shown as not current (`_Axis/Practices/Supervision.md`). Startup keeps a nonsecret reason for a cloud-synced verdict, shows it to User with a way to correct it, and logs it (`_Axis/Resources/startup-survey.py`, `boot.py`, `Detect-Capabilities.md`).
- `_Axis/Branding/` wording now says that any project last updated by an updater older than 2.01, from any version, lacks the package until its next update, and that this never blocks an update (`_Axis/Commands/update.md`, `_Axis/MANIFEST.md`).
- Dashboard (User design, 2026-09-30): stronger contrast, burnt orange findings card and burnt red callout chips; `Subagents` replaces `Spawn`; one `Local Platform` statement replaces Local Endpoint, Local Subagents and Local Platform; Tasks moves to the top of the right column with a legend for its `→` chip and counts Planned Tasks; a Snapshots card closes the page; header metrics, `More…` links and record titles open a read-only pop-up viewer; the Plan diagram shows as a miniature with a full-size pop-up; a ☰ menu opens documents and record lists in new tabs and sets the theme; the header band drops the page title, and `Project: {name}` with the project folder opens the page; the findings card sits on top of Agents in the third column; the Plan card falls back to the Plan's first section and shows its diagram as a page-shaped miniature; Project sections scroll in equal fixed-height boxes; links underline only on hover. The server offers `_Axis/Dashboard/project-path` (the project folder, shortened to `~/` inside the home folder) for the title (`_Axis/Dashboard/index.html`, `_Axis/Practices/Dashboard.md`, `_Axis/USERMANUAL.md`). The Dashboard server also serves `USERMANUAL.md`, `GLOSSARY.md`, `SPECIFICATION.md`, `MANIFEST.md` and `SNAPSHOTS.md`, and allows its own fonts (`_Axis/Dashboard/server.py`).

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- `_Axis/Branding/` matches its `manifest.json` when present. Its absence after an update by an updater older than 2.01 is valid and is not a verification failure; this release's updater installs it.

## 2.01

released: 2026-09-29

- Status Reports are now Reviews (`^review`, `_Axis/Reviews/`), and a new `^status` gives a one-screen summary or a branded web page.
- The brand package ships in `_Axis/Branding/`; the Dashboard uses it, with light and dark themes. The Main Agent introduces itself as Axel again.
- Sessions no longer lose their lease across ordinary pauses; re-registration has no count limit.
- `boot.py` adopts a finished update itself; unrelated file edits no longer block adoption; releases may declare new machinery folders; when a release changes the updater, `^update` installs the new updater first (from 2.01 on).
- New `^^update` pushes an update to every Axis project nested below a parent, each through its own `^update`.
- Permissions refinements; Trash keeps items 2 days; `Start Axis` wording; contact support@simaxis.ai and a final CLA; a much deeper Specification.

update-impact: automatic

### Structural Changes

- Permissions (`_Axis/Rules/Permissions.md`): `Default` needs stated intent, `Autonomous` may also act on intent that follows from User's goal, and every level confirms unclear intent; loosening a test, check or safeguard to make work pass is never low risk; outside the project folder an Agent may remove only what it created itself, and changing other files there or host/tool configuration is a gate; routine records never need confirmation; a gated Command typed by User is its own confirmation (its built-in stops still apply); at `Autonomous` the answer lists design and direction choices separately. User Manual updated.
- Trash keeps items at least 2 days: `_Axis/Practices/Trash.md` names each trashed item `{yyyy-mm-dd}--{name}`, and the Session Start, `^resume` and `^refresh` sweeps delete only items 2 or more days old (undated items are dated, not deleted). `^trash` still empties on demand. `_Axis/Commands/trash.md`, `refresh.md`, `resume.md`, `_Axis/Resources/Start-Session.md`, `_Axis/Rules/HostAndMeta.md`, `_Axis/GLOSSARY.md` and `_Axis/MANIFEST.md` follow.
- Status Reports are renamed Reviews: `^review` (`_Axis/Commands/review.md`, `_Axis/Practices/Reviews.md`) writes `_Axis/Reviews/{timestamp}.md` with Subject `Review: {topic}`. References across Rules, Practices, Commands, Resources, the Dashboard and the User Manual follow; readers accept both `Review:` and the old `Status:` Subjects.
- `_Axis/Practices/Status.md` and `_Axis/Commands/status.md` change meaning: they now define the new `^status`; the former Status Report procedure is `_Axis/Commands/review.md` and `_Axis/Practices/Reviews.md`.
- New `^status` (`_Axis/Commands/status.md`, `_Axis/Practices/Status.md`, optional read-only helper `_Axis/Resources/status.py`): a one-screen summary in the terminal, a branded static page at `_Temp/status/index.html` (`^status web`), or more detail (`^status deep dive`). It writes no record.
- New brand package `_Axis/Branding/` (read-only vendor folder with its own `manifest.json`; assets are not under the MIT License, fonts are under the SIL Open Font License). `^update` now manages `_Axis/Branding/` as a whole folder (`_Axis/Commands/update.md`, `_Axis/Resources/update-transaction.py`). The Dashboard server may read `_Axis/Reviews/`; the Dashboard shows the newest Review, falling back to the old `_Axis/Status/` folder.
- Session lease: idle is not lost. `_Axis/Resources/turn.py` renews a stale own Marker when no tombstone, no live foreign Main and (for Main) a `session-id` still naming the session show that nothing replaced it, and reports `TAKEN OVER` (exit 6) when another Main started meanwhile; a missing Marker asks User every time (no once-only re-registration); `^refresh` deletes Markers only after 24 hours; long turns renew about every 30 minutes. `turn.py` also reads `_Axis/Updates/` file-only (it no longer runs the update helper) and notices a project overlay that changed since activation. `_Axis/Practices/Markers.md`, `_Axis/Rules/MarkersFlagsAndLocks.md`, `_Axis/Commands/refresh.md`, `_Axis/Resources/Entry-Protocol.md` and the entry files follow.
- Update adoption: `_Axis/Resources/boot.py` adopts a finished update inside its admitted startup (frozen engine verified against the authorization Log; `begin-reconcile`; `consume` when the declared record conditions hold, otherwise `ADOPT` with the exact edits and `--finish-adoption`). After release, `_Axis/Resources/update-transaction.py` checks preserved state in two tiers: Axis-owned files and reconcilable records must be unchanged (the error names them); other changed project files are reported and recorded in `consumed.json`. Documented in `_Axis/Resources/Check-Update-Handoff.md`.
- Axel is back: the Main Agent introduces itself as Axel (`_Axis/Resources/Start-Session.md`, `_Axis/RULES.md`, `_Axis/GLOSSARY.md`, `_Axis/Practices/OpenClaw.md`, `_Axis/Resources/Lifecycle-Presentation.md`, User Manual); External Agents and Subagents stay unnamed.
- The Dashboard uses the brand package (stylesheet, fonts, logo, favicon; light and dark themes) through new read-only entries in `_Axis/Dashboard/server.py`; all other Dashboard colours now come from the brand tokens. `^status` follows the brand's terminal and dark-theme rules.
- Supervisor updates: new `^^update [child|all] [to vX.YY] [stop-agents]` in `_Axis/Practices/Supervision.md` lets a parent Main push an update to every Axis project nested anywhere below it. Read-only preview; live Agents are reported and stopped only on User's yes (or `stop-agents`); each project is updated one at a time by its own `^update` in a genuine session (delegation line citing the parent Supervision record) and adopted in a fresh session; failures are reported and the run continues. `_Axis/Commands/update.md` accepts that delegation for routine updates only; `_Axis/Rules/Permissions.md` lists `^^update` as a gated Command; User Manual and Specification updated.
- Two-step update: when a target changes the updater, `^update` first installs only the updater files as an `updater_only` transaction (installed engine; normal preview, authorization, preimages, rollback; closed by its owner with the new `finish-updater` action, no fresh session), verifies them byte for byte against the official archive, then plans and applies the rest with the new updater under a new authorization. New updater behavior therefore applies in the same update, from updates that start on 2.01 (`_Axis/Resources/update-transaction.py`, `_Axis/Commands/update.md` > Two-Step Update, `_Axis/Resources/Check-Update-Handoff.md`). Receipts may now carry `unrelated_changes` and `updater_only`.
- `^update` managed set is extensible by declaration: a release may add a Workflow machinery folder by naming it, with a trailing slash, under Structural Changes (`_Axis/Resources/update-transaction.py` `DECLARABLE_DIR`; project-state folders are refused; `_Axis/Commands/update.md`). This release declares `_Axis/Branding/` for updaters from 2.01 on; the 2.00 engine ignores the declaration, so projects updating from 2.00 receive the folder at their next update.
- The **Max Notes** Setting description now says plainly that over-limit Notes are archived, never deleted (the behavior is unchanged: [Practices > Archiving > Automatic Note Overflow]). Existing projects keep their Settings text.
- Contact for contributions, questions and permissions is support@simaxis.ai everywhere; `_Axis/CLA.md` is final (no longer a draft). The README and User Manual say the "Axis Workflow" trademark application was filed in Switzerland.
- `_Axis/Rules/Capabilities.md` and `_Axis/Resources/Entry-Protocol.md` state that Main eligibility is the model's own assessment.
- `_Axis/Resources/Boot-Manual.md` step 2 accepts finished update transaction folders (holding `consumed.json`, or both `rollback.json` and `released.json`), matching `boot.py`; before, every project that had run `^update` was sent to the long protocol. `_Axis/Updates/` is now listed in `_Axis/MANIFEST.md`.
- `_Axis/SPECIFICATION.md` is rewritten as a much deeper technical reference (mechanisms, design rationale, security and reliability properties and limits, extension points, development process, open issues), for diagnostics, extenders, reviewers and contributors. `_Axis/USERMANUAL.md` and `_Axis/Commands/help.md` point everyday questions to the manual first.
- The entry-file rationale in the `_Axis/INSTRUCTIONS.md` template and `_Axis/Practices/Agents.md` no longer claims the startup protocol fills most of the host's size cap (the entry files are under 4,000 bytes since 2.00).
- Starting a session is shown as typing `Start Axis` in the README, User Manual and Dashboard; the startup greeting instruction says "greet User".

### Project-State Migrations

- Existing reports in `_Axis/Status/` stay in place through the update. The first `^review` afterwards moves them unchanged (same names and bytes) into `_Axis/Reviews/` and removes the empty `_Axis/Status/`. No record is edited.
- Items already in `_Trash/` carry no date; the first sweep after the update dates them instead of deleting them, so they are kept at least 2 more days.
- `_Axis/Branding/` cannot be installed by the 2.00 updater (it only manages the folders it knew): a project updated from 2.00 receives it with its next update. `^status` web pages use plain styling until then.

### Retired Paths

- `_Axis/Status/` (folder) - replaced by `_Axis/Reviews/`; its reports move on the first `^review`.

### Verification

- `_Axis/Branding/` matches its `manifest.json` hashes exactly (21 files plus the manifest; product package 2.0.0).
- `python3 _Axis/Resources/status.py --root .` runs on the pristine release and on a set-up project, text and `--format html`.
- No product file still tells a User to "say hello"; `^status` and `^review` are both listed in the User Manual command table.

## 2.00

released: 2026-09-28

- License: Axis Workflow is open source under the MIT License from Version 2.00. `_Axis/LICENSE` and the pristine pre-setup root `LICENSE` carry the standard MIT text; the README and User Manual carry the trademark terms, which the MIT License does not grant. Releases before 2.00 remain under FSL-1.1-MIT, each converting to MIT two years after it was made available.
- New Permissions Setting (`Restricted`, `Default`, `Autonomous`) decides when Agents confirm a change before acting, defined in the new `_Axis/Rules/Permissions.md`. Confirmation points in the Rules checklist, Trash, Folders, the Organize Project Folders Directive, `^refresh`, `^tasks` and `^archive` now defer to it; at `Default` and `Autonomous` an Agent may supply a Command's confirmation word itself and records that it did. `^pub`, `^update`, pushing, paid spending, Secrets, WORM and role gates are unchanged at every level.
- Fast Boot: the entry files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`) are now a short plain-language page (under 3 KB). The first message, even "hi", runs `_Axis/Resources/boot.py`, which performs the mechanical Main startup in one call and prints the Ready banner in seconds; reading the plan and core rules moves to just before the first answer that needs it. Later turns run `_Axis/Resources/turn.py` for the lease. `_Axis/Resources/Boot-Manual.md` is the shell-only fallback and `_Axis/Resources/Entry-Protocol.md` keeps the complete protocol (used for a pending update). Sub-agents and declared External agents are routed first. If a host answers a first hello without starting Axis (observed in the Claude Cowork desktop app), saying **Start Axis** starts it; the README and User Manual now say so. Measured in development on Claude Sonnet 5 and GPT-6 Sol: Ready banner in about 15-60 seconds instead of 2.5-4 minutes, and Claude Sonnet 5 refused the new entry file far less often in development tests (headless runs, 2-4 samples per case, plus User-run checks in Claude Code, Claude Cowork and ChatGPT desktop).
- New Max Concurrent Sessions Setting (default 10) limits how many Agent sessions are live at once; a new External Agent or Subagent does not start at the limit, and Main is never refused. Defined in `_Axis/Rules/MarkersFlagsAndLocks.md` > Concurrent Sessions and applied in `Start-External.md` and `Start-Subagent.md`.
- New Principle, be fault tolerant: accept minor, clearly meant slips instead of blocking on them; keep strictness for safety, security, data integrity and User-only gates.
- New Principle, core integrity: an Agent follows the whole Workflow for its role or says so and changes nothing; it never runs selected parts. The entry files state it in one sentence, and their opening now explains in plain words what Axis is and what startup does.

update-impact: automatic

### Structural Changes

- `_Axis/LICENSE` (MIT); root `LICENSE` pre-setup display copy; `README.md`, `_Axis/USERMANUAL.md`, `_Axis/SPECIFICATION.md`, `_Axis/MANIFEST.md` (license and trademark text).
- Entry trio replaced (Fast Boot); new `_Axis/Resources/boot.py`, `_Axis/Resources/turn.py`, `_Axis/Resources/Boot-Manual.md`, `_Axis/Resources/Entry-Protocol.md`; `_Axis/Practices/Markers.md` (turn.py renewal), `_Axis/Resources/Lifecycle-Presentation.md`, `_Axis/MANIFEST.md`, `_Axis/USERMANUAL.md`.
- `_Axis/Rules/MarkersFlagsAndLocks.md` (Concurrent Sessions), `_Axis/Resources/Start-External.md`, `_Axis/Resources/Start-Subagent.md` (Max Concurrent Sessions).
- `_Axis/PRINCIPLES.md` (core integrity; be fault tolerant).
- New `_Axis/Rules/Permissions.md`; `_Axis/RULES.md`, `_Axis/SETTINGS.md` (template), `_Axis/DIRECTIVES.md` (template), `_Axis/Practices/Folders.md`, `_Axis/Practices/Trash.md`, `_Axis/Commands/refresh.md`, `_Axis/Commands/tasks.md`, `_Axis/Commands/archive.md`, `_Axis/MANIFEST.md`, `_Axis/GLOSSARY.md`, `_Axis/USERMANUAL.md`, `_Axis/SPECIFICATION.md`, regenerated `_Axis/Resources/Starting-Context.md`.

### Project-State Migrations

- When the project is not yet set up (`_Axis/Flags/project-ready` holds no timestamp) and its root `LICENSE` is byte-identical to the 1.02 Axis FSL-1.1-MIT text, replace that pristine display copy with the MIT text. In a set-up project the root `LICENSE` is User-owned and is never changed.
- In `_Axis/SETTINGS.md`, add `### Permissions` (value `Default`) after `### Tracking`, then `### Max Concurrent Sessions` (value `10`) after it, each only when absent; preserve existing values exactly. A missing Setting reads as `Default`. `Default` asks less often than 1.02 did (1.02 behaved like `Restricted`); set `Restricted` after updating to keep the old confirmation behaviour.
- In `_Axis/DIRECTIVES.md`, replace the exact line `- For any reorganization of existing content (rename, merge, split, move): propose it to User and apply only after approval.` with the new template line when present and unmodified; preserve a customized line.

### Retired Paths

- None.

### Verification

- The three entry files are identical, under 4,000 bytes and end with `<!-- axis:end -->`; `_Axis/Resources/boot.py`, `turn.py`, `Boot-Manual.md` and `Entry-Protocol.md` are present.
- `_Axis/SETTINGS.md` carries `### Permissions` and `### Max Concurrent Sessions` with the preserved or default values.

## 1.02

released: 2026-09-27

- `^update` can add or retire a top-level `_Axis/` document when the target release names its exact path under `Structural Changes` or `Retired Paths`. Only uppercase document names qualify, and preserved working files (`PROJECT.md`, `PLAN.md`, `INITIATIVES.md`, `TASKS.md`, `SNAPSHOTS.md`, `SETTINGS.md`, `MINDSET.md`, `DIRECTIVES.md`, `ENVIRONMENT.md`, `INSTRUCTIONS.md`) never do. `update.md` step 8 now also lists `USERMANUAL.md` and `SPECIFICATION.md`, matching the engine. The rule takes effect for updates that start from this release, because every update runs the engine already installed in the project.
- Startup's pre-banner overlay revalidation is now a named read-only `confirm` phase of `_Axis/Resources/Load-Project-Overlay.md` (and `overlay-identity.py --phase confirm`). Previously Start-Session asked for a revalidation that neither `prepare` (refuses once startup commits) nor `activate` (requires the banner) could perform. No project-state migration.
- Final answers name the project folder and agent role so side-by-side terminal panes are distinguishable: the header line holds `DONE`, the folder and `{role} Agent` separated by three spaces (for example for `~/Axis` and `Main Agent`) between two 40-`━` lines, and the answer closes with a 40-`━` line, a blank line and `READY FOR INPUT...`. This replaces the `DONE - SUMMARY OF WORK` / `DONE - ANSWER` titles and the `READY FOR YOUR INPUT...` line. Every message after which User can type ends a turn and gets the frame, including one sent while Agent-started background work keeps running; such a message closes with `WORK IS RUNNING IN THE BACKGROUND....` and `BUT AGENT CAN TAKE INPUT AS WE WAIT...` instead of `READY FOR INPUT...`. The startup banner's session rows are reordered to Agent, Status, Version, Project, Folder, Session. No project-state migration.
- Agent coordination: Tracking lines may carry a type and scope - `INTENT` before work, `STATUS`, `ASK` and `REPLY` between Agents, and `DONE` before returning - in the existing `{time} - {Session ID} - {statement}` line, so older lines stay valid. Agents run an awareness pass at checkpoints; External Agents may `ASK` Main for a shared write, which Main adjudicates as a Request. New `^board` Command and optional read-only `_Axis/Resources/agent-board.py`; the Dashboard Agents card shows open work and open questions; Subagent prompts carry INTENT/DONE. No project-state migration.
- Optional one-call startup survey `_Axis/Resources/startup-survey.py` performs Start-Session's mechanical checks (capability probes and Flags, unchanged environment binding, Manifest, Mindset stamp, queue/Trash/lock inventories, index check, empty-Reminder checkpoint); `startup-state.py` is unchanged and the numbered steps remain the fallback. No project-state migration.
- Folder display: the startup banner's Folder row and the answer header always show a folder inside the User's home directory as `~/...`. Tracking INTENT/DONE lines are required only for Commands and work that change something; read-only Commands such as `^board` write none. No project-state migration.
- New Rule: move files to the trash only when it is safe to delete them. The Trash Practice adds that only dead material that is safe to lose is trashed. No project-state migration.

update-impact: automatic

### Structural Changes

- `_Axis/Resources/update-transaction.py` (declared top-level documents join the managed set), `_Axis/Commands/update.md` step 8 and `_Axis/SPECIFICATION.md`.
- `_Axis/Resources/Start-Session.md` Step 4, `_Axis/Resources/Load-Project-Overlay.md`, `_Axis/Resources/overlay-identity.py` (`confirm` phase).
- `_Axis/Rules/Speaking.md` (final-response frame), `_Axis/Resources/Lifecycle-Presentation.md` (frame reference and banner row order), `_Axis/USERMANUAL.md` (Tips).
- `_Axis/RULES.md`, `_Axis/Practices/Trash.md`, regenerated `_Axis/Resources/Starting-Context.md`.
- New `_Axis/Commands/board.md`, `_Axis/Resources/agent-board.py`, `_Axis/Resources/startup-survey.py`; `_Axis/Practices/Tracking.md`, `_Axis/Practices/Agents.md`, `_Axis/Rules/ExternalAgents.md`, `_Axis/Resources/Start-Subagent.md`, `_Axis/Resources/Detect-Capabilities.md`, `_Axis/SETTINGS.md` (Tracking description), `_Axis/GLOSSARY.md`, `_Axis/MANIFEST.md`, `_Axis/Dashboard/index.html`, `_Axis/USERMANUAL.md`.

### Project-State Migrations

- None. The shipped `_Axis/SETTINGS.md` template's Tracking description changed; existing projects keep their Settings text and values.

### Retired Paths

- None.

### Verification

- `_Axis/Commands/board.md`, `_Axis/Resources/agent-board.py` and `_Axis/Resources/startup-survey.py` exist.
- `_Axis/USERMANUAL.md` and `_Axis/SPECIFICATION.md` carry `Version:` lines equal to `current-version`.

## 1.01

released: 2026-09-27

- Add the **Archive Location** and **Archive in Git** Application Settings. `_Axis/Archive/` in every Practice, Command and Rule now means the folder named by Archive Location (default `_Axis/Archive/`; any absolute or project-relative folder). A non-default folder is never created automatically; while it is unavailable, only Archive work waits, terminal Follow-Ups, Reminders and triaged Requests stay live as closed, pending archive, and nothing falls back to or splits into `_Axis/Archive/`. Changing the location is a User-confirmed verified move. Archive in Git `false` ignores in-project Archive contents while keeping `_Axis/Archive/.gitkeep` tracked; an outside folder is never committed.
- `_Axis/Resources/startup-state.py` resolves Archive Location for its read-only Task/Snapshot index check and reports `unavailable` when the folder is missing, which the existing manual comparison and unverified notice already cover. Its admission, record and timestamp operations are unchanged and still scan only the in-project Archive. Update reconciliation that must archive a terminal Follow-Up supports only the default location and otherwise stops before `prepare`.
- Final application answers use a summary frame under `_Axis/Rules/Speaking.md`: a header of 40 `━`, the title (`DONE - SUMMARY OF WORK` or `DONE - ANSWER`) and 40 `━`, then the answer, ending with `READY FOR YOUR INPUT...`. This replaces the single-divider `TURN COMPLETE - WAITING:` boundary; exact-output, host-format, progress and terminal-lifecycle exceptions are unchanged. `_Axis/Resources/Lifecycle-Presentation.md` refers to the new frame. No project-state migration.
- Lifecycle blocks add a `Version:` row showing the installed `current-version` from `_Axis/CHANGELOG.md` (`Unavailable` when it cannot be read), in `_Axis/Resources/Lifecycle-Presentation.md`. No project-state migration.
- The shipped `.gitignore` template no longer carries development-only `_Dev/` rules. Existing projects may delete the three `_Dev/Releases/*`, `!_Dev/Releases/.gitkeep` and `_Dev/Scripts/tmp-*` lines; keeping them is harmless.
- Split the long `_Axis/README.md` manual into a short root `README.md` (the GitHub introduction: install, overview, rationale, with a folder-tree illustration and Dashboard picture), a new `_Axis/USERMANUAL.md` (how to use Axis, including supervising child projects and OpenClaw integration) and a new `_Axis/SPECIFICATION.md` (technical and compliance reference). Both carry a `Version:` line set at each release. `_Axis/README.md` is retired; references, `^help` (`^help manual`), the Resolver Table (`[User Manual]`, `[Specification]`), Manifest, Style and Supervision now point to the new documents.
- The release ZIP no longer contains `README.md`. The root README carries the marker `<!-- axis:workflow-readme -->`; Project Setup creates the Project README and moves a marked Axis README (from a cloned repository) to `_Trash/`.

update-impact: automatic

### Structural Changes

- New `_Axis/USERMANUAL.md`, `_Axis/SPECIFICATION.md` and `_Axis/Resources/axis-folders.svg`; `_Axis/Practices/References.md`, `_Axis/Commands/help.md`, `update.md`, `_Axis/Resources/Refresh-Project-README.md`, `Start-Project.md`, `update-transaction.py`, `_Axis/Rules/Style.md`, `_Axis/Practices/Supervision.md`, `_Axis/MANIFEST.md`, regenerated `_Axis/Resources/Starting-Context.md`.
- `_Axis/Rules/Speaking.md` and `_Axis/Resources/Lifecycle-Presentation.md` (final-response frame).
- Managed `_Axis/SETTINGS.md` template, `_Axis/Practices/Archiving.md` (new Archive Location section), Followups, Reminders, Requests, Timestamps and IndexDetail Practices, `_Axis/Rules/RecordsAndWORM.md`, `_Axis/Commands/audit.md` and `refresh.md`, `_Axis/Resources/Check-Update-Handoff.md`, `_Axis/Resources/startup-state.py`, `_Axis/GLOSSARY.md` and `_Axis/MANIFEST.md`.

### Project-State Migrations

- In `.gitignore`, remove the exact lines `_Dev/Releases/*`, `!_Dev/Releases/.gitkeep` and `_Dev/Scripts/tmp-*` when present and unmodified; preserve every other rule.
- In `_Axis/SETTINGS.md`, add `### Archive Location` (value `_Axis/Archive/`) and `### Archive in Git` (value `true`) after `### Max Notes` when absent. Preserve an existing value of either Setting exactly. No record moves, `.gitignore` change or Archive rewrite.

### Retired Paths

- `_Axis/README.md` - replaced by `_Axis/USERMANUAL.md` and `_Axis/SPECIFICATION.md`. Remove it when it still equals the installed release's copy; a locally edited copy is surfaced for review, never deleted silently.

### Verification

- `_Axis/USERMANUAL.md` and `_Axis/SPECIFICATION.md` exist with `Version:` lines equal to `current-version`, `_Axis/README.md` is absent or surfaced, and a set-up project's User-owned `README.md` is unchanged.
- `_Axis/SETTINGS.md` carries exactly one Archive Location and one Archive in Git Setting, existing values are unchanged, and `_Axis/Archive/.gitkeep` remains present.

## 1.00

released: 2026-09-26

- Adopt numeric release versions. Axis now uses `MAJOR.MINOR` with a two-digit minor ("Version 1.00"), tags `v{MAJOR.MINOR}` and Release titles `Axis Workflow {MAJOR.MINOR}`. `_Axis/Commands/update.md`, `_Axis/Resources/update-transaction.py` and the Dashboard accept both numeric and historical date-style versions; date-style versions sort before 1.00. This release was prepared as 26.09.26 and is published as 1.00; no 26.09.26 release exists. Updaters installed before 1.00 accept only date-style versions and cannot read `v1.00`, so moving an existing project to 1.00 is a one-time manual upgrade; `^update` works normally from 1.00 onward.

- Clarify a single completed instruction load across `_Axis/Resources/Load-Starting-Context.md` and `Start-Session.md`; later startup actions reuse the full current text. Preserve truncated/changed/lost-context recovery, source freshness, External separation, file-only fallback and all live readiness checks. Regenerate `Starting-Context.md`; no new records, Flags, dependencies or project-state migration.

- Update `_Axis/Resources/startup-state.py` with optional read-only Task/Snapshot index inspection, retaining the manual comparison and existing startup ownership and write operations. Group mandatory instruction retrieval in `_Axis/Resources/Claim-Session.md`, `Load-Starting-Context.md` and `Start-Session.md` without moving their execution or ready gates; regenerate `Starting-Context.md`.
- Replace lifecycle presentation with a brand section and verified Project, Folder, Agent and Session details; use Ready, Stopped or Updated and stopped as appropriate. Remove the assigned mascot/persona from managed Rules, Glossary, OpenClaw guidance and both manuals. Preserve project-owned instructions and existing session history; no record migration or new Flag is needed.
- Final application answers use the single-divider TURN COMPLETE - WAITING: boundary under `_Axis/Rules/Speaking.md`; retain exact-output, host-format and terminal-lifecycle exceptions. Verify startup/shutdown role identity, unavailable presentation metadata, list mismatch/error handling and unchanged readiness before release.

- Change managed `_Axis/Resources/Start-Session.md`, the Reminder trigger in `_Axis/PRACTICES.md`, and generated `_Axis/Resources/Starting-Context.md` to inventory Follow-Up, Reminder, and Trash queues before loading their full handling instructions. Only confirmed empty queues take the short path; preserve trusted time, reminder-check writes/readbacks, populated/error handling, Trash initialization/ownership, and readiness ordering. No helper, dependency, record-shape or project-state migration; preserve existing queues and history. Verify empty, populated, malformed, unreadable, hidden-residue, untrusted-time and missing-placeholder branches before release.

- Add optional project-owned `_Axis/INITIATIVES.md` and managed `_Axis/Practices/Initiatives.md`, with relevant planning, Task, status, continuity, reference, and Dashboard integration. Initiative sections use stable local keys; this adds no timestamp record family or mandatory startup detail read. The optional `initiative:` field is mirrored in Task index/detail metadata; omitted/blank/`N/A` remains standalone.
- Preserve existing Initiative content, Task identities, and history. Existing projects may leave `_Axis/INITIATIVES.md` absent until they use the feature; do not copy an empty release template over existing content or automatically convert parent Tasks. Empty-template release checks exclude live Initiative state. Update reconciliation may name the optional document when it already exists; this does not authorize managed replacement of it.
- Verify empty/absent projects, linked and standalone Task parsing, stable Initiative links, terminal outcome semantics, project-state preservation, and unchanged ordinary startup ordering before release.

- Add managed `_Axis/Resources/Startup-Records-Manual.md` and route manual startup records there; preserve complete fallback and all semantic steps. Inline ordinary continuation checks in entry sources; keep identity recovery deferred. Extend optional `startup-state.py` to prepare `_Axis/Archive/Requests/` safely and record explicitly observed capabilities under its retained owner. Request adjudication preflights archive destinations and stops on partial state. No history, Settings, record schema or project-state migration; existing archives remain intact.


- Add optional managed `_Axis/Resources/startup-state.py` for local Main admission and startup records, plus an LF rule for Resource Python files. Missing Python/POSIX support retains complete manual startup. Existing record shapes, capability probes, Settings, project state, update authority, queue handling and presentation order are unchanged. New temporary helper OWNER metadata remains inside the existing admission directory; never migrate or rewrite retained history.


- Startup loading adds managed Resources `_Axis/Resources/Continue-Session.md` and `_Axis/Resources/Load-Starting-Context.md`. Synchronized entry aliases retain mandatory startup and continuation; the shared loader defines canonical full-file/section inputs and a direct-file fallback. Main Marker shape now has one pre-admission owner in Markers. Standing project instructions load before optional probes. No project-state migration, Flag-domain change or record rewrite is required; preserve User data, Settings and history.
- Routine confirmations omit Axis provenance boilerplate while preserving their gates and higher-priority explanations.


update-impact: manual

### Structural Changes

- `_Axis/Commands/update.md` and `_Axis/Resources/update-transaction.py` accept `MAJOR.MINOR` versions and `v{MAJOR.MINOR}` tags as well as historical date-style versions.

### Project-State Migrations

- One-time manual upgrade for projects on any date-style version from `26.08.19`: stop every Axis session in the project; back up `_Axis/` and the root entry files; for each Axis-managed path (the three entry files, `.gitattributes`, `_Axis/Commands/`, `Practices/`, `Rules/`, `Resources/`, `Dashboard/`, and `_Axis/CHANGELOG.md`, `CLA.md`, `CONTRIBUTING.md`, `LICENSE`, `README.md`, `GLOSSARY.md`, `MANIFEST.md`, `PRACTICES.md`, `PRINCIPLES.md`, `RULES.md`) take the 1.00 file when the local file still equals the project's installed release, and review any local customization; apply the Project-State Migrations of every release after the installed one (for example create `_Axis/Updates/` and `_Axis/Supervision/` with `.gitkeep`, add missing Settings with their defaults, merge new `.gitignore` and `.gitattributes` rules); preserve all project records, Settings values, Wiki, Secrets, Archive and Subprojects; then start a new session.

### Retired Paths

- None.

### Verification

- `current-version` is `1.00`, the newest release section is `## 1.00`, and the installed `update-transaction.py` accepts both `1.00` and `26.08.19`.

## 26.09.23

released: 2026-09-23

update-impact: automatic

### Structural Changes

- Add `_Axis/Resources/update-transaction.py`, `Check-Update-Handoff.md` and empty `_Axis/Updates/`. Retain start-first update plans, pinned original recovery machinery, exact preimages/payloads, write-prefix journal, terminal and consumption receipts as project evidence. The runtime lock alone is ignored by Git. Updated entry, claim and External paths classify pending handoffs; fresh Main startup reconciles and consumes verified success before ordinary project context.
- Routine expected User-invoked updates proceed without a second `UPDATE` entry. Review cases require their exact decisions; unknown/manual migration, invalid source, downgrade, unsafe concurrency/storage or changed scoped inputs stop. A durable authorization Event independently pins the plan scope and original installed recovery engine before any managed write.

- Add `_Axis/Resources/Lifecycle-Presentation.md` and optional read-only `overlay-identity.py`. Shared compact Markdown/plain-text blocks replace startup and shutdown artwork; one validated RSI startup block replaces the standard block. Final application responses receive a divider unless an exact-output contract applies.
- Update `Load-Project-Overlay.md`, startup and Flag contracts for preparation before presentation and guidance activation after normal completion.

### Project-State Migrations

- Create `_Axis/Updates/` with `.gitkeep` when absent; preserve all existing transaction evidence. Do not migrate or erase historical ignored-only journals automatically. The first adoption from a legacy updater needs its separately reviewed durable handoff; old boot instructions cannot gain new hooks retroactively. Keep startup admission fail-closed through apply and retain the old accepted recovery code.
- Preserve all Settings values during predictable automatic additions. A Storage Policy transition away from `auto` requires a reviewed manual migration because it invalidates this transaction's exclusive primitives.

- Preserve existing overlay declarations and files. New declarations use schema 2 with an approved content hash and a six-line cache. Schema 1 remains compatible only with an independent approved content pin. Every RSI overlay requires independent approval that agrees with its sealed assurance qualification; absent proof disables only the overlay with a notice. Never silently approve different guidance by hashing its current bytes. Ordinary projects need no overlay or Python.

### Retired Paths

- None.

### Verification

- Verify preserved records remain exact through update and change only after the durable fresh-session reconciliation phase; terminal Follow-Ups move to their declared archive path with live absence and exact terminal identity. Inspect pending updates on the continuation ladder before context or overlay.

- Verify routine invocation has no second token; exact-source/authority checks precede apply; every write boundary yields deterministic inspect/recovery; corruption or third values refuse writes; release resumes only under unchanged ownership; canonical reconciliation precedes one consumed receipt; and completed updates are never requested again from stale selectors. Confirm both userlands, unavailable acceleration, entry parity/size and production exclusion of live `_Axis/Updates/` evidence.

- Verify exactly one completed Main banner; no RSI claim from stale or malformed identity; no guidance before normal completion; independent-pin substitution refusal; Main-only activation; strict-output/final-turn examples; and entry parity/size.

## 26.09.22

update-impact: automatic

### Structural Changes

- Add `_Axis/Resources/Check-Remote-Freshness.md` and `remote-freshness.py`; wire one optional Main-start check into `_Axis/Resources/Start-Session.md`. Update the Manifest, compiled context, Git Practice and User Manual.

### Project-State Migrations

- Add the `Remote Freshness` Application Setting with default `off`; missing means off. Preserve existing Settings and explicit choices. `on` is separate User authorization for a bounded upstream fetch and notification only. Ignored `_Temp/axis-remote-freshness/` receipts are disposable and never transported as handoff state.

### Retired Paths

- None.

### Verification

- Verify off/missing settings make no startup network request; opted-in checks preserve local work, suppress duplicates, and keep unavailable/offline outcomes unverified. Existing synchronization and startup authority gates remain intact.

## 26.09.21

released: 2026-09-21
update-impact: automatic

### Structural Changes

- Added `_Axis/Resources/Claim-Session.md` and owned `_Axis/Flags/starting.lock/` admission. Startup rechecks foreign Mains while holding admission; initial Main/External Markers use a narrow first-Marker exception, owned timestamp claims, full-domain post-claim checks, and exclusive creation.
- Secrets receipt verifies rollback and retains protected `_Axis/Secrets/.recovery.*/` originals if restoration fails, returning `error:recovery-required` (exit 4) and blocking subsequent Secrets mutation.
- External Command checkpoints are read-only; Note overflow, Project README refresh, and Wiki intake remain Main-owned.
- Dashboard Tasks has status filters, pages of 25, explicit range/total, and retained selection/focus. The server validates exactly one supported loopback Host authority against the actual port.

### Project-State Migrations

- Migrate admission and lock formats only with all other writers, delayed holders, schedules, and launches stopped. Stale locks and claims are findings; reclaim them only in a quiescent maintenance window. Preserve all existing record identities and bodies.
- Preserve `_Axis/Secrets/.recovery.*/` through update, transfer, and maintenance. Never seal it into a capsule or expose its names or contents; resolve recovery on a trusted local surface before Secrets synchronization resumes.

### Retired Paths

- Retired age-based lock/claim theft and check-then-write startup admission. No project content path is removed.

### Verification

- Verify owned admission, first-Marker bootstrap, full-domain timestamp recheck, quiescent stale recovery, and Main-owned command effects, including overlay loading. Controlled schedules and negative controls are mechanical evidence, not live-host compliance.
- Verify capsule restoration or protected recovery, hostile/duplicate/malformed Host denial including IPv4/IPv6, and crowded Task navigation. Preserve current RSI manifest gates and public release history.

## 26.08.28

released: 2026-08-28
update-impact: review

### Structural Changes

- Added a production-safe project-overlay mechanism that runs only after ordinary Main Session Start succeeds. `_Axis/PROJECT.md` may declare one bounded overlay file; [Load-Project-Overlay] revalidates that declaration, file identity, current normal Session ID, and Main lease before writing a per-session `project-overlay` cache. The cache alone grants no role, project identity, command, or authority.
- Converted the Axis development repository to an RSI Controller project. Its overlay maps exactly `^benchmark`, `^compile`, `^eval`, `^pub`, and `^test` to development-only files while retaining the root `_Axis/` tree as the sole Controller state and WORM record plane.
- Made all three entry files use the same generic project-overlay continuation hook. Ordinary projects with no declaration remain silent and unchanged; External Agents and Subagents never load a Main overlay.
- Recast OpenClaw as an optional thin channels-and-orchestration harness. [Practices > OpenClaw] now keeps channels, exact routing, agent/session lifecycle, directed message delivery, explicit cron, operational transcripts, and required runtime tools while disabling Host persona/bootstrap files and instruction-injection hooks, semantic memory/search, memory plugins and hooks, inferred commitments, dreaming, generic heartbeat, default skills, wildcard agent messaging, and unrestricted tools.
- Added a schema-adaptive `^install openclaw` route. It distinguishes Axis-only from mixed Gateways, prefers a dedicated `axis` profile for mixed use, resolves every semantic control against the installed CLI schema, previews and dry-runs a secret-free patch, requires bounded Host-mutation approval, validates readback, and boot-probes without making OpenClaw a dependency.
- Added targeted `^audit openclaw` with `Ready`, `Degraded`, and `Unverified` outcomes. The audit reads only non-secret controls and legacy-path existence, distinguishes disabled memory from erased old state, and never authenticates, restarts, sends a probe, reads memory/persona content, or changes the Host.
- Updated WhatsApp setup to harden the selected Axis profile before pairing, preserve its required channel/provider plugins, require the narrow messaging surface for startup notices, and retire the `tools.profile: full` recommendation.

### Project-State Migrations

- The Axis development repository adds the exact project-overlay declaration and RSI Controller file, records `project-ready`, and preserves its existing `_Axis/` project state. Ordinary User projects add no declaration and activate no overlay. `^update` preserves an existing declaration and declared project file without loading either during the update; the mandatory fresh session revalidates them.
- Retire any stale per-session `dev-mode` Flag when adopting this release. The generated ignore contract now owns `project-overlay` instead. Do not infer an overlay from `_Dev/` presence, a Flag, a repository name, or any other heuristic.
- Existing OpenClaw integrations require review. Decide whether the current Gateway is Axis-only or mixed; a mixed Gateway should move Axis agents to a dedicated profile before hardening so unrelated agents remain unchanged.
- Existing project-root `SOUL.md`, `IDENTITY.md`, `USER.md`, `MEMORY.md`, `memory/`, `DREAMS.md`, `HEARTBEAT.md`, `BOOTSTRAP.md`, and `TOOLS.md` are never read or removed automatically. With User approval, move selected paths intact to `_Trash/OpenClaw-Legacy/{timestamp}/`; User separately decides archive or purge for old OpenClaw profile state, indexes, and transcripts.

### Retired Paths

- Retired `_Dev/Commands/dev.md`, the `^dev` command, the `dev-mode` Flag, and the entry-point bypass that formerly replaced normal Session Start. The RSI Controller is now a validated post-start project overlay.
- Retired OpenClaw persona and memory files as supported Axis overlays. Axis identity, instructions, mindset, User/project facts, and durable memory now live only in the existing Axis project files and records.

### Verification

- The RSI Controller regression contract verifies fresh activation after normal Session Start, same-session continuation with full revalidation, silence in a clean non-RSI project, fail-closed malformed or mismatched declarations, exact five-command dispatch, updater preservation without execution, synchronized entry files, and zero development-only material in a production release.
- The OpenClaw Thin Harness regression contract verifies live-schema adaptation, preserved `AGENTS.md` injection, layered memory/persona shutdown, least-privilege tools, exact Request-first messaging, explicit cron with portable intent, bounded operational sessions, reversible legacy handling, targeted audit behavior, WhatsApp hardening, and the absence of any active `tools.profile: full` recommendation.

## 26.08.26-2

released: 2026-08-26
update-impact: review

### Structural Changes

- Made dependency-free operation explicit in `_Axis/README.md`: Git, Ollama, OpenClaw, `age`, POSIX shell access, Subagents, schedulers, and host messaging remain optional enhancements whose unavailable lanes preserve the canonical file workflow and unrelated core operations.
- Added relational supervision without a fourth Agent role, Project type, Setting, Flag, or relationship registry. [Practices > Supervision] infers recognized direct children from the nearest Axis ancestor, dispatches `^^help`, `^^list`, `^^status`, `^^inspect`, `^^message`, `^^start`, `^^stop`, `^^restart`, and `^^schedule`, and reserves supervisory authority to parent Main.
- Added `_Axis/Supervision/` as the twelfth Index-Detail family for WORM parent reports and material action records. The newest 30 remain active; automatic overflow and `^refresh` move older records unchanged to `_Axis/Archive/Supervision/`, while `^archive` supports an explicit smaller active window.
- Defined Supervisor Subagents as read-only General Subagents: they may observe and analyze direct children, but cannot write, message, control lifecycle, schedule, enter grandchildren or protected content, or exercise authority. Missing spawn/parallel support degrades to parent Main's serial inspection.
- Added Request-first Host acceleration: Claude cross-session messaging, Codex queues, OpenClaw session messages, and similar adapters may notify only after the canonical Request exists. No adapter is required or treated as authorization.
- Added targeted `^audit supervision` and `^audit wiki` modes alongside `^audit portability`; bare `^audit` and `^audit full` retain the complete audit.

### Project-State Migrations

- Add empty `_Axis/Supervision/` with `.gitkeep`. Preserve every existing local path and all child Projects; no registration or project classification is inferred or written.
- Add `_Axis/Archive/Supervision/` only on first overflow or archive. Preserve every Supervision record byte-for-byte and keep at most the newest 30 in the live directory.

### Retired Paths

### Verification

- The Dependency-Free Core regression contract verifies the optional-tool, no-Git Snapshot, manual Secrets transfer, no-scheduler, Dashboard fallback, Host Capability degradation, and portable Requests lanes; root `README.md` remains byte-identical to `_Axis/README.md` before Project Setup.
- The Supervision regression contract verifies direct-child discovery/no-grandchildren, authority and Supervisor Subagent restrictions, the nine `^^` commands, Request-before-notify delivery, lifecycle and schedule fallbacks, the 30-record archive bound, targeted audit modes, twelfth-family timestamp integrity, update preservation, release state reset, and complete worked examples in both README copies.

## 26.08.26

released: 2026-08-26
update-impact: review

### Structural Changes

- Clarified `^update` terminal behavior: the Command performs its own update-specific shutdown after verification, tells User not to run `^shutdown` separately, and ends with an explicit closed-window/new-session handoff.
- Changed production publication to expose only the newest orphan snapshot: each publish retires every prior GitHub Release and production tag, removes unexpected production branches, and verifies that only `main`, `project`, the new tag, and one release remain publicly referenced. This cannot erase existing clones, forks, third-party caches, or temporarily retained unreachable objects.
- Reorganized and reconciled the Axis User Manual, restored its tested download-verification and Dashboard field-guide contracts, and refreshed the Dashboard illustration with a versioned source under `_Axis/Resources/` and its public copy on `axisworkflow.ai`.
- Replaced the project license with FSL-1.1-MIT: Competing Use is prohibited until each version automatically converts to MIT two years after it is made available.
- Added `_Axis/CLA.md` and `_Axis/CONTRIBUTING.md`. Contributions require a recorded copyright-assignment agreement before acceptance; the assignment form includes fallback exclusive rights, patent terms, warranties, and a license back. Both files remain inside `_Axis/` so the project root stays limited to essential entry and display files.

### Project-State Migrations

- Replace the canonical `_Axis/LICENSE` with FSL-1.1-MIT and refresh a pristine pre-setup root `LICENSE`; preserve every User-owned project license after setup.
- Add `_Axis/CLA.md` and `_Axis/CONTRIBUTING.md`. These are Axis upstream contribution documents and do not govern User-created project content; do not create root contribution files. The CLA identifies Kenneth A. Younge personally as Owner, uses `kyounge@axisworkflow.ai` as his contact address, and selects the laws and courts of the Canton of Vaud, Switzerland.

### Retired Paths

### Verification

- The update preview discloses automatic shutdown before literal `UPDATE`; success releases the current lease and matching `session-id` before saying the Axis session is shut down and directing User to close the current window or terminal and start a new session.
- The canonical User Manual and root display copy are byte-identical, every internal link resolves, the Dashboard illustration source ships under `_Axis/Resources/`, and both manual copies use its canonical `axisworkflow.ai` asset URL.
- `_Axis/LICENSE` and root `LICENSE` are byte-identical FSL-1.1-MIT texts; `_Axis/CLA.md` is the sole CLA; `_Axis/CONTRIBUTING.md` blocks acceptance without a recorded agreement; no root `CLA.md` or `CONTRIBUTING.md` exists; the README makes the Competing Use restriction, two-year per-version MIT conversion, Swiss trademark origin, trademark separation, and third-party rights explicit.

## 26.08.24

released: 2026-08-24
update-impact: review

### Structural Changes

- Moved the canonical Axis User Manual from `_Axis/Resources/README.md` to `_Axis/README.md` and the canonical Axis MIT License from root `LICENSE` to `_Axis/LICENSE`. Fresh releases carry byte-identical root display copies for GitHub; Axis no longer supplies `.github/README.md` or any `.github/` content to User projects.
- Added `_Axis/Resources/Refresh-Project-README.md`. Project Setup transfers root `README.md` to User ownership and maintains one bounded public-safe summary block; `^status`, `^save`, and outgoing `^git` checkpoints refresh it without reading the Axis User Manual or overwriting User-authored content.
- Extended `^help`: `^help readme` lists User Manual sections, `^help {topic}` lazy-loads one relevant section, and bare `^help` advertises the stable `_Axis/README.md` location without loading it. Normal operation no longer depends on README content; Development Mode loads the complete manual.
- Moved the Wiki rationale into `_Axis/Practices/Wiki.md`, removing the last operational README dependency. The Axis User Manual is explanatory fallback only and cannot override Commands, Practices, Rules, or project files.

### Project-State Migrations

- Add `_Axis/README.md`, `_Axis/LICENSE`, and `_Axis/Resources/Refresh-Project-README.md`; retire `_Axis/Resources/README.md` after carrying its content into the new canonical manual.
- When `project-ready` is absent, write root `README.md` and `LICENSE` as byte-identical display copies of the new canonical Axis files. When `project-ready` is valid, preserve the User's root README, convert a pristine Axis display copy into a Project README with one `axis:project-summary` block, and refresh only that block. Preserve malformed or customized README content and surface any decision rather than overwriting it.
- When `project-ready` is valid, remove root `LICENSE` only if it is byte-identical to the base Axis license; preserve a missing or customized root license. Never choose a license for the User's project. When setup is not complete, retain the root Axis license display copy.
- Remove `.github/README.md` when it is byte-identical to the base Axis display copy. A customized `.github/README.md` is User content: preserve it and require a path-specific choice because it can override the root Project README on GitHub. Do not copy Axis development workflows into a project.

### Retired Paths

- `_Axis/Resources/README.md` - replaced by `_Axis/README.md`.
- `.github/README.md` - replaced before setup by root `README.md`; after setup the root file is the Project README.

### Verification

- A fresh release has no `.github/` directory, root `README.md` equals `_Axis/README.md`, and root `LICENSE` equals `_Axis/LICENSE`.
- Project Setup resolves README and license ownership before `project-ready`, and optional Git initialization occurs afterward so its first commit contains final project-owned root state.
- The Project README refresher is idempotent, preserves bytes outside exactly one marker pair, fails safely on malformed markers, and excludes Secrets, local paths, session state, infrastructure identifiers, and capability state.
- No production Session Start, Command, Practice, or Rule loads the Axis User Manual except explicit `^help` browsing or the bounded high-capability ambiguity fallback. Development Mode activation and continuation load the complete manual.
- The development repository retains only `.github/workflows/tests.yml` under `.github/`; release packaging rejects all `.github/` content.

## 26.08.23

released: 2026-08-23
update-impact: automatic

### Structural Changes

- Added `age` to the README Add-ons and expanded `^install` with one shared source/preview/approval/verification/rollback contract plus explicit `age` and `qmd` routes. Installation remains optional and User-approved; installing `age` alone never enables encrypted Secrets or creates a project identity.
- Made Git receipt preserve narrowly verified, noncolliding session-lifecycle WORM Logs through a strict fast-forward. This closes the desktop-laptop-desktop loop: the source computer's post-checkpoint `Shutdown by User` Log no longer forces User to discard audit evidence or reconcile histories when the laptop checkpoint returns.
- Added `_Axis/Commands/git.md` and expanded `_Axis/Practices/GIT.md` into one adaptive, ancestry-based synchronization protocol shared by `^git`, `^save`, and `^resume`. It initializes a safe local repository, offers an optional private GitHub remote, fetches before classifying, permits only linear fast-forward/push actions, and stops on divergence or substantive incoming conflicts.
- Made repository-backed `^save` automatically fetch, assess portability, seal configured Secrets, checkpoint, re-fetch, and push; made `^resume` fetch and fast-forward before reading the Snapshot, then receive Secrets and run full revalidation. Explicit handoff/shutdown/other-computer wording composes `^save` with `^shutdown`; routine save remains a nonterminal checkpoint.
- Made `^undo` history-preserving and remote-aware: confirmed recovery uses revert or a new restore commit and never reset-hard, history rewriting, or force-push.
- Added `_Axis/Resources/secrets-capsule.sh` as an optional privacy-safe `age` adapter. It keeps plaintext and its conflict binding ignored, tracks only `_Axis/Secrets/.recipient` plus `.capsule.age`, stores the private project identity outside the project, validates tree/archive safety, detects two-sided changes, and emits no secret name or value.
- Added the user-facing README `Portability` section with first-time setup, desktop-laptop-desktop, encrypted-Secrets, full-folder, offline, and conflict procedures.

### Project-State Migrations

- Add `_Axis/Commands/git.md` and `_Axis/Resources/secrets-capsule.sh`; merge the two exact Secrets exceptions into `.gitignore` and the capsule binary rule into `.gitattributes`. Preserve every existing ignore/attribute rule and all plaintext Secrets.
- Existing projects remain local-only until User invokes `^git` and accepts setup. Do not create a remote, install Git/`gh`/`age`, enable encryption, or move a private identity without User approval.
- Existing plaintext `_Axis/Secrets/` remains ignored. Encrypted transport is disabled unless `.recipient` and `.capsule.age` are deliberately initialized; when enabled, preserve the gitignored `.binding` and keep the private identity outside the project.

### Retired Paths

- None.

### Verification

- Official `age`/`age-keygen` v1.3.1 passed disposable initialization, ciphertext-opacity, first-receipt, rotation, repeated-receipt, missing-identity, two-sided-conflict, external-key-placement, and output-privacy checks through the shipped helper.
- Installer doctrine routes `^install age` deterministically, uses only the official package table, verifies both binaries with a non-secret temporary round trip, and retains the separate encrypted-Secrets enablement gate; README Add-ons names the same optional role.
- A remote-ahead source clone carrying only valid, untracked, collision-free Session Start and shutdown Logs fast-forwards without modifying those Logs; malformed, colliding, linked, or non-lifecycle local files still block receipt.
- A release contains `_Axis/Commands/git.md` and `_Axis/Resources/secrets-capsule.sh`; the Manifest, README command table, `.gitignore`, `.gitattributes`, and release leakage gate agree on them.
- Git fixtures cover no-repository setup, local-only checkpoint, equal/clean, local-ahead, remote-ahead fast-forward, remote race/rejection, substantive incoming conflict, and divergence without merge/rebase/stash/reset/force.
- Encrypted-Secrets fixtures cover initialization, seal, first-clone receive, repeated receive, local-only change, two-sided conflict, missing tool/identity, unsafe tree/archive rejection, rollback-guarded replacement, and output privacy.
- `^save`, `^resume`, and `^undo` preserve their record, portability, WORM, confirmation, and one-writer contracts while using the shared Git state machine.

## 26.08.20

released: 2026-08-20
update-impact: automatic

### Structural Changes

- Made Session Start hand its original triggering message back to the entry protocol after the readiness gate, where it is served exactly once. A first-turn Command now dispatches without repetition, while response-shape requests such as `reply exactly` apply only after Axis's mandatory startup outputs and greeting.
- Made each `^save` Event part of the saved checkpoint by writing it before the repository commit, restricted Snapshot references in User-facing save responses to timestamp IDs or project-root-relative paths, and required unknown interaction metadata whenever the host has not explicitly established interactive, headless, or channel operation.
- Clarified the Git-transfer audit boundary: `^save` commits the Snapshot and Save Event together, while the later `^shutdown` Log/Tracking tail is uncommitted operational evidence that may be absent from a Git clone without losing canonical project state.
- Retired DeepSeek-R1 from routine local-model benchmarking and installation recommendations after repeated high-latency negative evidence. Qwen3-VL remains the principal full-campaign model; Qwen3 8B receives focused reruns only for plausible routes; Gemma3 remains an installation fallback rather than a routine full-campaign target. Historical scorecards and reproducible recipes remain preserved.
- Accepted the refreshed 216-sample M4 comparison. Qwen3-VL passed all eligible clerical routes on the first attempt; Qwen3 8B gained an accepted but materially slower extraction route; Gemma3 stayed narrow; DeepSeek-R1's injection regression confirmed its retirement as negative evidence.

### Project-State Migrations

- None.

### Retired Paths

- None.

### Verification

- A fresh first-turn `^save` completes Session Start and dispatches the command once without asking User to repeat it; exact-output prompts still show mandatory startup output before the constrained application response.
- A successful repository-backed `^save` commits its Snapshot and Save Event together, reports no absolute local path, and records `interaction: unknown` unless a trusted host fact establishes a more specific mode.
- A Git clone of the saved commit can resume from canonical state without requiring a later uncommitted shutdown Event.
- Benchmark doctrine names one active full-campaign model, preserves retired negative evidence, and does not recommend DeepSeek-R1 for installation or routine retesting.
- The accepted aug20 comparison contains four complete 54-sample ledgers with matching Ollama 0.32.5, Q4_K_M, 8192-context metadata and full class/paraphrase/seed coverage.

## 26.08.19

released: 2026-08-19
update-impact: review

### Structural Changes

- Added `_Axis/CHANGELOG.md` as the canonical installed-version and forward-migration record.
- Added `_Axis/Commands/update.md` as the model-mediated, three-way updater.
- Added the installed Axis version to the Dashboard Configuration list, sourced from this file through the Dashboard's narrow read allowlist.
- Reworked the Dashboard into a conditional untitled findings card followed by coordinated faded Configuration, Mindset, and Agents cards; omitted findings entirely when none exist, moved operational notices and recent downgrade evidence into self-contained bullets without a redundant aggregate count, clarified that Reload never invokes an Agent, relocated Metrics to the header, and reduced the footer to timestamp and Reload. The working area now places a tall white Project card on the left beside distinct Ideas, Notes, Logs, Reminders, User Follow Up, and Agent Activity cards. The former Dashboard Recent Developments and combined Current Activity cards are retired; the always-visible Status Report owns the richer analysis. Plan, Tasks, and Status Report remain full-width, with only the two major section rules retained. Configuration labels and local-platform states are normalized and regrouped, and every displayed field is documented in the README.
- Renamed the Dashboard's Cloud-Safe row, clarified its concurrency meaning and the `N/A`/`Unknown` Local Platform distinction, reduced content emphasis while strengthening card titles, standardized the Plan hint, and renamed the bottom report card to Status Report.
- Moved partial-refresh indication out of Dashboard Status and into the footer as `Partial Refresh on: {timestamp}`, while retaining each card's local fallback and clearing the prefix after the next complete refresh.
- Replaced the Dashboard's floating Mermaid CDN executable with the exact vendored Mermaid 11.16.1 bundle, pinned its SHA-256 in the release contract, restricted scripts to the same origin, and retained the underlying diagram link as the failure fallback.
- Restored the user-facing installer to a one-click download-and-unzip flow. Each publication now attaches `axis-project.zip` plus a detached `axis-project.zip.sha256`; the README keeps verification optional and explains the sidecar without embedding a self-invalidating archive hash.
- Integrated update publication, documentation, manifest, session-exit, and regression contracts needed by those two primary files.
- Added `_Axis/Followups/`, `_Axis/Practices/Followups.md`, and `^followups` as the tenth Index-Detail record family: a portable User-owned queue for questions, decisions, and actions only User can complete. Integrated bounded startup and resume surfacing, Status Reports, Snapshots, Task blocking, audit/refresh, archiving, delegation, Dashboard display, update preservation, and release reset behavior.
- Added always-on portability: every `^save` now performs a bounded local assessment and writes one Snapshot Continuity block; every `^resume` revalidates it against the current environment. Added `_Axis/Practices/Portability.md`, tracked `_Axis/ENVIRONMENT.md`, five transfer modes, `atomic`/`serialized`/`unknown` storage profiles, narrow `.gitattributes`, compatibility tiers, and honest public claims.
- Added the optional, non-authoritative environment signature: one documented external `~/.axis/instance-id` plus gitignored `_Axis/Flags/environment-binding`. It detects many computer/profile, harness, interaction, storage, clone, and copy changes without recording hardware/personal identifiers or replacing resume validation.
- Added `_Axis/Reminders/`, the on-demand `_Axis/Archive/Reminders/` destination, `_Axis/Practices/Reminders.md`, and `^reminders` as the eleventh Index-Detail record family. Version 1 is portable, checkpoint-driven Markdown with exact UTC due times, target lifecycle, deterministic surfacing, a per-session `reminder-check`, Dashboard display, and no scheduler/plugin/real-time-delivery claim.
- Added durable Task `updated:` timestamps, using `Unknown` only for migrated recency that cannot be established canonically; Status, refresh, audit, and Dashboard no longer use Task-detail `mtime` as portable freshness.
- Added terminal completeness markers for the entry protocol and compiled Starting Context, with fail-closed recovery/fallback behavior, and extended packaging and cross-userland checks for the new portability surfaces.
- Hardened the portability pass after independent review: Dashboard Snapshot/Status freshness now uses durable UTC filenames; future-clock Reminder checkpoints force a full check; sensitive session/signature Flags have explicit server-denial regressions; raw environment IDs are forbidden from Tracking; and Reminder temporary siblings have a hidden non-record filename contract.
- Added the persistent `Storage Policy` safety ceiling (`auto` or `single-writer`), with no force-atomic value. Capability detection, locking, parallel delegation, Wiki batches, Reminders, updates, Dashboard Cloud-Safe, Subproject access, Status, audit, and resume now require the policy/profile conjunction.
- Expanded `_Axis/ENVIRONMENT.md` into a declaration-driven non-portable infrastructure inventory for tools, credentials, authentication, services, schedulers, environment variables, and host integrations. Every `^save`, `^resume`, and environment-change boot now uses fixed privacy-safe revalidation statuses plus bounded category-only discovery; Snapshots carry the source status, and receivers name logical restoration work without exposing secrets or host bindings.
- Strengthened changed-environment startup to compare the latest Continuity version, canonical record IDs, transfer omissions, and infrastructure delta without running a full `^resume`. Added behavioral portability fixtures for Unicode NFC/case-fold collisions, Windows-reserved/trailing names, long paths, drive/backslash forms, symbolic links, hard links, infrastructure restoration, and discovery privacy.
- Added conditional Dashboard Status notices for `absent` and `unverified` infrastructure from the newest Snapshot's bounded Continuity summary. Healthy declarations stay invisible, and malformed summaries fail to one generic notice without exposing their contents.
- Reordered the Dashboard header metrics to `{count} {label}` and renamed the saved-report metric to `Status Reports`.
- Made the Dashboard's final Status Report card persistent; an empty Status directory now renders the actionable `No Status Report yet - use ^status.` state instead of removing the section.

### Project-State Migrations

- Add an empty committed `_Axis/Followups/` directory. Preserve every existing Task and its status, including **Blocked**; do not infer historical Follow-Ups, rewrite WORM records, or introduce a task-dependency graph. During the update's required review phase, offer one bounded review of current Blocked Tasks and unresolved project prose; seed only the specific User-owned actions User chooses, and seed none when User declines.
- Add the empty committed `_Axis/Reminders/` family, create `_Axis/Archive/Reminders/` on its first terminal move, and add the Portability/Reminders Practices, `^reminders`, the infrastructure-table `_Axis/ENVIRONMENT.md`, and `.gitattributes`. Preserve every existing record and never infer a Reminder from dates or prose; optionally offer a bounded User-reviewed candidate scan. If a locally customized pre-inventory Environment file exists, preserve it and migrate each dependency into a reviewed logical infrastructure row without copying any host path, account, secret name/value, or current-health claim.
- Add `Project Time Zone` as `Unknown` unless existing canonical project state establishes an IANA zone. Add `Storage Policy=auto` only when the Setting is absent; preserve an existing exact `single-writer`, never synthesize a force-atomic value, and require a fresh storage probe before any atomic claim. Add `updated:` to every existing Task from an exact canonical timestamp only; otherwise write `Unknown`, never filesystem `mtime`.
- Add gitignored `host-storage`, `reminder-check`, and `environment-binding` Flags. The first eligible Session Start may create the non-secret external `~/.axis/instance-id`; failure to access it is non-blocking. Preserve Settings values, ENVIRONMENT declarations, Dashboard customizations, Wiki, Secrets, Subprojects, and all project content.

### Retired Paths

- None.

### Verification

- `current-version`, the README version sentence and badge, the release tag, and the newest published changelog section agree exactly at publication.
- A release contains both `_Axis/CHANGELOG.md` and `_Axis/Commands/update.md`.
- The Dashboard reports the full installed version, including any same-day suffix.
- A successful update preserves project-owned state and ends the old Main session before the new Workflow boots.
- The Dashboard always shows the full-width Status Report card without a dedicated preceding divider; an empty Status directory renders the exact actionable empty state and a populated directory shows the newest synopsis.
- A release contains the Follow-Up folder, Practice, and Command; clean release state resets `_Axis/Followups/` to `.gitkeep`; update preservation includes live and archived Follow-Ups; Task statuses remain `Active`, `Blocked`, `Completed`, and `Cancelled` with no `needs:` field.
- The Dashboard server exposes live Follow-Ups but not archived records, and its User Follow Up card renders the healthy empty state plus ordered open subjects, due state, and record links.
- Every production path and empty state directory for Portability and Reminders ships; Manifest, Practices, Commands, README, Dashboard allowlists, update preservation, and release contracts agree.
- Every `^save` writes exactly one Snapshot with a valid `Ready`, `Degraded`, or `Unverified` Continuity block; every `^resume` always revalidates it without a routine receipt Log or lease destruction.
- Reminder fixtures cover valid/invalid schemas, UTC ordering, unknown and corrected-fast clocks, duplicate due times, stable identity on reschedule, terminal placement, target movement, temporary-file exclusion, and per-session surfacing deduplication. Agent-side and Dashboard tests consume the same versioned due-state vectors. No canonical Reminder contains host binding, scheduler, command-execution, or credential fields.
- Entry files remain byte-identical and below 18,500 bytes with `<!-- axis:end -->` terminal; Starting Context ends with `<!-- axis:starting-context:end -->`; Axis-owned structured text is LF and BOM-free.
- The Dashboard's separate Reminders and Agent Activity cards agree with canonical UTC/Task `updated:` semantics; server exposure remains live-only and excludes archived Reminders.
- `Storage Policy=single-writer` cannot coexist operationally with `host-storage=atomic`, acquire an ordinary lock, run parallel writers, or pass `^update`; missing/malformed policy also fails toward serialization.
- Environment declarations accept only the exact Kind/Need domains and fixed non-executable revalidation tokens; source-present/current-absent restoration deltas name only logical infrastructure. Bounded discovery emits category/count data only and never a secret/config filename, value, account, local path, raw environment-signature ID, or scheduler job ID.
- Dashboard infrastructure notices parse only the exact bounded Continuity serialization, display only absent/unverified logical names, suppress healthy names, and never request Environment or Secrets content.
- Portable path fixtures detect NFC/case-fold collisions, absolute/drive/backslash forms, reserved/trailing/control/long names, broken/escaping symbolic links, and hard links on both native and clean Linux userlands.
