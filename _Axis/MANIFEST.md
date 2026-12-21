# Manifest
> **Purpose:** Define core folders and files used with Axis Workflow.

## Project

### Folders

- **`_Axis/`** - Control folder for Axis Workflow.
- **`_Axis/Secrets/`** - Secrets (keys, tokens, credentials).
- **`_Instructions/`** - The Instructions: the project's own files, read together (Project, Plan, Initiatives, Task index, Guidance, Settings, Mindset and Directives), and any other file the project keeps there.
- **`_Inbox/`** - Drop folder for new material; Main Agent files each item into its home.
- **`_Memos/`** - Memos to User: decisions, next steps, findings and project reports; finished ones move to the archive folder.
- **`_Temp/`** - Scratch space for regenerable files and protected recovery. Preserve active recovery, including verified context-hook preimages in `_Temp/Context/hook-rollback/`, until its operation and any rollback are verified. `_Temp/Monitor/` holds one cursor file per monitoring spawner and is safe to delete.
- **`_Trash/`** - Deletion staging - each item is kept through the end of the UTC day after the move, then an automatic sweep deletes it.
- **`_Wiki/`** - Knowledge base for project.

### Files

- **`.gitignore`** - Git exclusions.
- **`.gitattributes`** - Narrow LF text rules for Axis-owned protocol files.
- **`AGENTS.md`** - Sole complete entry instruction source (AGENTS convention: Codex, etc.).
- **`CLAUDE.md`** - Claude entry pointer; exactly `@./AGENTS.md` plus a final newline.
- **`GEMINI.md`** - Entry pointer; exactly `@./AGENTS.md` plus a final newline. A host that reads `AGENTS.md` needs nothing else.
- **`README.md`** - Created by Project Setup as the User-owned Project README with one bounded Axis summary block. It is not in the release download, so before setup its absence is normal and is never reported as missing; a cloned repository carries the Axis GitHub introduction instead.
- **`LICENSE`** - Before setup, generated display copy of the Axis MIT License; after setup, User-owned or absent. Project Setup removes only the pristine Axis copy.

### Instructions

- `_Instructions/DIRECTIVES.md`
- `_Instructions/GUIDANCE.md`
- `_Instructions/MINDSET.md`
- `_Instructions/PLAN.md`
- `_Instructions/PROJECT.md`
- `_Instructions/SETTINGS.md`
- `_Instructions/TASKS.md`

## Axis

### Folders

- `_Axis/Agents/`
- `_Axis/Tracking/`
- `_Axis/Audit/`
- `_Axis/Commands/`
- `_Axis/CX/`
- `_Axis/Dashboard/`
- `_Axis/Flags/`
- `_Axis/Followups/`
- `_Axis/Reminders/`
- `_Axis/Ideas/`
- `_Axis/Logs/`
- `_Axis/Notes/`
- `_Axis/Practices/`
- `_Axis/Rules/`
- `_Axis/Messages/`
- `_Axis/Teams/`
- `_Axis/Jobs/`
- `_Axis/Schedules/`
- `_Axis/Submissions/`
- `_Axis/Resources/`
- `_Axis/Roles/` - the role library: one file per role (its table row, compiled into the helpers, guardrails and Command gates at release, and for a delegated role the Role Text a Subagent receives), the shared conduct and the delegating kit.
- `_Axis/Snapshots/`
- `_Axis/Supervision/`
- `_Axis/Tasks/`
- `_Axis/Updates/` - durable update recovery pointers and compact completion receipts, plus stable `operation.lck` (ignored by Git). Protected unfinished recovery lives under `_Temp/Update-{ID}/`; retention and retirement follow the verified update transaction. A `.DS_Store` file that macOS Finder leaves there is ignored.

### Files

- `_Axis/CHANGELOG.md`
- `_Axis/CLA.md` - Canonical Contributor License Agreement and Copyright Assignment.
- `_Axis/CONTRIBUTING.md` - Contribution intake policy and CLA gate.
- `_Axis/LICENSE` - Canonical MIT License for Axis-authored Workflow files.
- `_Axis/USERMANUAL.md` - The User Manual: how to use Axis; explanatory and lazy-loaded during ordinary operation.
- `_Axis/SPECIFICATION.md` - The technical and compliance reference; explanatory and lazy-loaded during ordinary operation.
- `_Axis/HELPINDEX.md` - The Help Index: every documented topic, the words people use for it and its section links; explanatory, read only for `^help`.
- `_Axis/ENVIRONMENT.md`
- `_Axis/GLOSSARY.md`
- `_Axis/MANIFEST.md`
- `_Axis/PRACTICES.md`
- `_Axis/PRINCIPLES.md`
- `_Axis/RULES.md`
- `_Axis/SNAPSHOTS.md`
- `_Axis/TEAMS.md`
- `_Axis/MESSAGES.md`
- `_Axis/JOBS.md`
- `_Axis/SCHEDULES.md`

- `_Axis/Dashboard/index.html`
- `_Axis/Dashboard/mermaid-11.16.1.min.js` - pinned Mermaid renderer.
- `_Axis/Dashboard/mermaid-LICENSE.txt` - Mermaid's MIT license.
- `_Axis/Dashboard/server.py`
- `_Axis/Dashboard/plan-diagram.{mermaid|svg|png}` - optional Plan illustration.


### Optional project files

- Archive folder (_Archive at the project root) - the default [Settings > Archive Location]: finished records at the same path as in the project, created on first use and tracked like any folder unless the project keeps archives out of Git ([Practices > Archiving]). An archive folder outside the project is never in Git.
- `_Axis/AxelFilings/{digest}.json` stores a private filing and its source details. Main creates this folder on the first filing. Preserve across update and transfer.
- `_Axis/Flags/axel-revoked-{digest}` records a project-wide owner revocation across enrolled channels. It is durable project authority and travels with the project.

- Axel service instructions (`ASSISTANT.md` in `_Instructions/`) - optional and project-owned; `^axel` creates them from `_Axis/Resources/Template-Assistant.md` only if absent, and no release ships them.

- `_Axis/Splits/` - created on demand for approved split provenance and recovery; never template history.
- `_Axis/Repairs/` - optional durable originals for audited cosmetic repairs; created on demand, never release history.

- `_Instructions/INITIATIVES.md` - optional shared outcomes and Task groups; absent is valid, and no startup detail load is required.
- Channel table (`_Axis/SURFACES.md`) - optional and User-owned ([Practices > Channels]); Main creates it on the User's first declaration, and absent means no declared channels.
- `_Axis/Branding/` - the product brand package (stylesheet with light and dark themes, WOFF2 fonts, tokens, mark, logo, favicons), shipped read-only and replaced whole by each update; `manifest.json` lists every file with its SHA-256. Its assets are not under the MIT License (see `LICENSE-ASSETS.md`). A project updated by an updater older than 2.01 (from any earlier version) receives it with its next update after 2.01 (updaters before 2.01 cannot install a new folder); absent until then is valid, and the Dashboard and `^status` pages fall back to plain brand colours.
- Plugins folder (`_Axis/Plugins/`) - optional ([Practices > Plugins]): one folder per Plugin with its `PLUGIN.md`. Folders named `axis-` ship with Axis, switched off, and `^update` replaces them; every other folder is the project's own and `^update` never changes or removes it.
- `_Axis/Plugins/axis-gmail/` - Gmail connector Plugin: `PLUGIN.md`, `connector.py`, `start.py`, `axel-gmail-web.py`, `axel-gmail-ingress.py`, `axel-gmail-monitor.py`, `axel-gmail-enroll.py`, `axel-gmail-pilot.py`, `axel-gmail-connect.py`, `axel-gmail-recover.py`.
- `_Axis/Plugins/axis-sms/` - SMS connector Plugin: `PLUGIN.md`, `connector.py`, `start.py`, `axel-sms-ingress.py`.
- `_Axis/Plugins/axis-whatsapp/` - WhatsApp connector Plugin: `PLUGIN.md`, `connector.py`, `start.py`, `axel-openclaw-phone.py`, `axel-whatsapp-setup.py`, `axel-whatsapp-reply.py`, the OpenClaw extension `openclaw-axis-whatsapp/` and the inactive alternative `openclaw-axel-phone/` (`INTEGRATION.md`, `index.mjs`, `openclaw.plugin.json`, `package.json`).
- Plugin list (`_Axis/PLUGINS.md`) - optional and project-owned: which Plugins are on, their settings and the owner's approval. Absent means none is on; no release ships it.
- Customizations folder (`_Axis/Customizations/`) and its list (`_Axis/CUSTOMIZATIONS.md`) - optional ([Practices > Customizations]). Files named `axis-` in the folder ship with Axis, and `^update` replaces them under the three-way rules; every other Customization is project-owned. The list is project-owned: absent means only the shipped Customizations are on; no release ships it and `^update` never changes it.
- `_Axis/Customizations/axis-daily-brief.md` - the daily brief, the shipped example Customization ([Practices > Status > Daily brief]).

### Practices

- `_Axis/Practices/Agents.md`
- `_Axis/Practices/Archiving.md`
- `_Axis/Practices/Commands.md`
- `_Axis/Practices/CX.md`
- `_Axis/Practices/Customizations.md`
- `_Axis/Practices/Dashboard.md`
- `_Axis/Practices/Context.md`
- `_Axis/Practices/Directives.md`
- `_Axis/Practices/Flags.md`
- `_Axis/Practices/Folders.md`
- `_Axis/Practices/Followups.md`
- `_Axis/Practices/GIT.md`
- `_Axis/Practices/Ideas.md`
- `_Axis/Practices/Inbox.md`
- `_Axis/Practices/IndexDetail.md`
- `_Axis/Practices/Initiatives.md`
- `_Axis/Practices/Logs.md`
- `_Axis/Practices/LinkMaintenance.md`
- `_Axis/Practices/Maintenance.md`
- `_Axis/Practices/Markers.md`
- `_Axis/Practices/Mindset.md`
- `_Axis/Practices/Notes.md`
- `_Axis/Practices/OpenClaw.md`
- `_Axis/Practices/Portability.md`
- `_Axis/Practices/Planning.md`
- `_Axis/Practices/Plugins.md`
- `_Axis/Practices/References.md`
- `_Axis/Practices/Submissions.md`
- `_Axis/Practices/Messages.md`
- `_Axis/Practices/Coordination.md`
- `_Axis/Practices/Teams.md` - the one Practice for handing work to agents: every delegation is an Axis Team of Agents (a Team of one, a light Team or a recorded Team).
- `_Axis/Practices/Monitoring.md` - how a spawner knows which seats it started are running, what each is doing and what waits for it, and how it stops a quiet or silent one.
- `_Axis/Practices/AuxiliaryTeams.md`
- `_Axis/Practices/NestedTeams.md`
- `_Axis/Practices/Scheduling.md`
- `_Axis/Practices/Reminders.md`
- `_Axis/Practices/Settings.md`
- `_Axis/Practices/Snapshots.md`
- `_Axis/Practices/Merging.md`
- `_Axis/Practices/Splitting.md`
- `_Axis/Practices/FaultTolerance.md`
- `_Axis/Practices/Memos.md`
- `_Axis/Practices/Renewal.md`
- `_Axis/Practices/Status.md`
- `_Axis/Practices/Subprojects.md`
- `_Axis/Practices/Supervision.md`
- `_Axis/Practices/Tasks.md`
- `_Axis/Practices/Protected.md`
- `_Axis/Practices/Timestamps.md`
- `_Axis/Practices/Channels.md`
- `_Axis/Practices/Tracking.md`
- `_Axis/Practices/Trash.md`
- `_Axis/Practices/WhatsApp.md`
- `_Axis/Practices/Wiki.md`

### Rules

- `_Axis/Rules/Budget.md`
- `_Axis/Rules/Capabilities.md`
- `_Axis/Rules/AuxiliaryAgents.md`
- `_Axis/Rules/HostAndMeta.md`
- `_Axis/Rules/Indices.md`
- `_Axis/Rules/MarkersFlagsAndLocks.md`
- `_Axis/Rules/Permissions.md`
- `_Axis/Rules/ProjectLayout.md`
- `_Axis/Rules/ProtectedContent.md`
- `_Axis/Rules/RecordsAndWORM.md`
- `_Axis/Rules/ReferencesAndLinks.md`
- `_Axis/Rules/Secrets.md`
- `_Axis/Rules/SettingsAndProfiles.md`
- `_Axis/Rules/Speaking.md`
- `_Axis/Rules/Style.md`
- `_Axis/Rules/Subagents.md`
- `_Axis/Rules/Timestamps.md`
- `_Axis/Rules/UntrustedContent.md`
- `_Axis/Rules/Wiki.md`

- `_Axis/Merges/` - project-owned merge journals and preserved objects; `retired.json` marks a historical source. Created missing-only; never replaced by updates.

### Commands

- `_Axis/Commands/archive.md`
- `_Axis/Commands/audit.md`
- `_Axis/Commands/backup.md`
- `_Axis/Commands/brief.md`
- `_Axis/Commands/axis.md`
- `_Axis/Commands/schedule.md`
- `_Axis/Commands/jobs.md`
- `_Axis/Commands/team.md`
- `_Axis/Commands/cx.md`
- `_Axis/Commands/dashboard.md`
- `_Axis/Commands/feedback.md`
- `_Axis/Commands/fix.md`
- `_Axis/Commands/followups.md`
- `_Axis/Commands/git.md`
- `_Axis/Commands/help.md`
- `_Axis/Commands/idea.md`
- `_Axis/Commands/ideas.md`
- `_Axis/Commands/inbox.md`
- `_Axis/Commands/install.md`
- `_Axis/Commands/kill.md`
- `_Axis/Commands/log.md`
- `_Axis/Commands/merge.md`
- `_Axis/Commands/split.md`
- `_Axis/Commands/memo.md`
- `_Axis/Commands/memos.md`
- `_Axis/Commands/plugins.md`
- `_Axis/Commands/customizations.md`
- `_Axis/Commands/note.md`
- `_Axis/Commands/notes.md`
- `_Axis/Commands/onboard.md`
- `_Axis/Commands/plan.md`
- `_Axis/Commands/profile.md`
- `_Axis/Commands/rebase.md`
- `_Axis/Commands/reminders.md`
- `_Axis/Commands/renew.md`
- `_Axis/Commands/resume.md`
- `_Axis/Commands/retire.md`
- `_Axis/Commands/retrieve.md`
- `_Axis/Commands/save.md`
- `_Axis/Commands/settings.md`
- `_Axis/Commands/shutdown.md`
- `_Axis/Commands/status.md`
- `_Axis/Commands/tasks.md`
- `_Axis/Commands/track.md`
- `_Axis/Commands/trash.md`
- `_Axis/Commands/undo.md`
- `_Axis/Commands/update.md`
- `_Axis/Commands/wiki.md`

### Resources

- `_Axis/Resources/axis-launch.py` - Optional tmux project launcher: reattachment, a detached start that reports itself in one line, and Main's start of the Assistant on request (`--wait`).
- `_Axis/Resources/axis-roles.py` - two-turn `^retire`, the owner's terminal `axis retire` and `axis start`, and supervised direct-child actions.
- `_Axis/Resources/model-access.py` - Shared launch-time subscription/API credential selector.
- `_Axis/Resources/message-paths.py` - Nested, archived and legacy Message identity lookup.
- `_Axis/Resources/message-archive.py` - Closed, integrated and settled Message retention.
- `_Axis/Resources/team-allocation.py` - Team resource grants, nested shares and settlement.
- `_Axis/Resources/team-delegation.py` - Parent-chain authority, sponsor operations and delegation fences.
- `_Axis/Resources/nested-team.py` - Sponsor command interface and fence completion.
- `_Axis/Resources/adoption-harmonize.py` - Verified adoption's best-effort convention repairs and temporary recovery.

- `_Axis/Resources/auxiliary-team.py` - Scoped Auxiliary proposal Team operations; no provider launch.

- `_Axis/Resources/coordination-layout.py` - Missing-only coordination state layout during owned Main startup.
- `_Axis/Resources/supervision-tree.py` - Read-only recursive subproject coverage and ancestry.
- `_Axis/Resources/Tree-Administration.md` - Owner instructions, handoffs and recovery across nested projects.
- `_Axis/Resources/Shared-Assistant.md` - Public input and isolation checks before a shared trial.
- `_Axis/Resources/shared-assistant.py` - Offline handoff rehearsal. No live group driver.
- `_Axis/Resources/tree-administration.py` - On-demand inventory, authorized relays and child-side repairs.
- `_Axis/Resources/Displaced-Session.md` - No-write displaced-session recovery and persistent-host restart boundary.
- `_Axis/Resources/Context-Check.md` - Recovery sets and the no-Python path after compaction.
- `_Axis/Resources/Connect-Sources.md` - conditional material relevance after Inbox filing; existing Wiki and decision records.

- `_Axis/Resources/Continue-Session.md`
- `_Axis/Resources/rebase-project.py`
- `_Axis/Resources/rebase-git.py`
- `_Axis/Resources/rebase-records.py`
- `_Axis/Resources/Rebase.md` - transaction, dependency and Git procedures for an explicitly approved history cutoff
- `_Axis/Resources/Load-Starting-Context.md`
- `_Axis/Resources/Startup-Records-Manual.md` - complete manual startup record fallback, loaded only when selected.
- `_Axis/Resources/track-process.py` - record a started process and its start time when available.
- `_Axis/Resources/startup-state.py` - optional local startup record accelerator and `record` command for any Index-Detail record; its `track` command renews the writing seat's own Marker, and its `stop` command writes a spawner's tombstone for its own seat; manual startup, minting and the by-hand steps remain available.
- `_Axis/Resources/record-check.py` - optional `^save` checks of record names and write-once files before a commit; the manual checks remain available.
- `_Axis/Resources/envelope.py` - optional send-side Subagent envelope check (carried blocks, Role Text, Task Contract labels), nonce generator, prompt assembler, governance list and Guidance extractor; it writes a governance list file on request, and `launch` and `reissue` (a spawner's, never a helper's) write a seat's Marker, spawn line, saved contract copy and prompt, and the Team's launch ledger, all under `_Temp/Envelopes/` except the Marker and the spawn line, with a short contract-file prompt; Main's reading check and the by-hand spawn remain available.
- `_Axis/Resources/status.py` - optional `^status` and `^brief` helper; its only writes are under `_Temp/status/`; the Agent can compose the same by hand.
- `_Axis/Resources/plugins.py` - optional Plugins and Customizations helper: `list`, `check` and `state()` read and hash only; `scan`, `enable-record`, `disable` and `remove` change only the two lists (and move a removed item to `_Trash/`), for a live Main session with a Main Log of the project owner's yes; `activate` runs usable Plugins' start steps after start-up and `run` runs one usable tool, each with a stripped environment, its time limit and capped output. boot.py calls it for one start-up line and to launch the start steps; turn.py reports their result. Without Python the Agent makes the same checks by hand.
- `_Axis/Resources/project-health.py` - optional read-only measure of a project's weight and upkeep for `^fix` and `^audit`; the same measures can be taken by hand.
- `_Axis/Resources/startup-survey.py` - optional one-call startup survey; the numbered Start-Session steps remain available.
- `_Axis/Resources/boot.py` - one-command Main startup used by the entry files.
- `_Axis/Resources/host-effort.py` - read-only effort source used by `boot.py`: reads the effort table `Effort-Scale.md`, the reasoning effort that Codex's configuration files or its visible command line set for this session, and the effort Claude Code gives its commands (`CLAUDE_EFFORT`); an observed effort below the floor refuses the start as a reported one does; a missing or unreadable source changes nothing.
- `_Axis/Resources/Effort-Scale.md` - the effort table: the Axis effort scale, the floor below which a role that writes does not run, and the Axis level of each value hosts use, with its source; `host-effort.py` reads it for `boot.py`.
- `_Axis/Resources/turn.py` - per-turn lease check and renewal used by the entry files; it also lists what a session's seats need (`Handle before answering:`).
- `_Axis/Resources/host-context.py` - Optional compaction hook command (`^install context hooks`): marks a compaction, gives a resumed or compacted session its Session ID, role and role guidance, a Codex compaction the startup core, and each Claude Code prompt the per-turn command; `bind`, `whoami`, `install`, `uninstall` and read-only `audit`. Plugin replacement/removal accepts only exact known bytes at listed paths and retains verified rollback bytes.
- `_Axis/Resources/Host-Channels.md` - dated register of each host's persistent channel, compaction event, hook injection and trust model, and the `^install context hooks` route it allows; read by that route, never at startup.
- `_Axis/Resources/context-check.py` - optional content check loaded by `turn.py`: proves Axis guidance is still in context and orders a reload when it is not; ships off in 3.17, where a compaction mark orders a periodic reload instead.
- `_Axis/Resources/Boot-Manual.md` - shell-only startup when `boot.py` cannot run.
- `_Axis/Resources/Entry-Protocol.md` - the complete startup and per-turn protocol; the path for a pending update.
- `_Axis/Resources/Move-Project-Files.md` - manual move of the Instructions into `_Instructions/` from the place an earlier release kept them; loaded only while one is still there.
- `_Axis/Resources/agent-board.py` - optional read-only tracking view for `^track`, the awareness pass and Monitoring (states, flags, open questions per spawner or Team); reading the files directly remains available.
- `_Axis/Resources/agent-monitor.py` - optional Monitoring program: prints one line per new event for one spawner's seats and keeps one cursor file in `_Temp/Monitor/`; the board and the per-turn check give the same states without it.
- `_Axis/Resources/seat-lease.py` - the shared lease functions: renewal of a seat's own Marker after its own activity (a Tracking line through the helper, a checked Team tool call, a child-Team sponsor call), and a tombstone for a seat the issuer started or, for a child-Team sponsor, its own member; the functions live in `startup-state.py` (its `track` and `stop`), and this module loads them for `checked-session.py` and `team-delegation.py`.
- `_Axis/Resources/Claim-Session.md`
- `_Axis/Resources/Default-Directives.md` - the shipped default Directives; startup adds any missing from the project's `DIRECTIVES.md`.
- `_Axis/Resources/merge-project.py` - optional local merge preview, preservation, approved apply/abort and durable retirement support.
- `_Axis/Resources/feedback-format.py` - read-only bug/feature draft format checker; never sends or grants consent.
- `_Axis/Resources/guardrails.py` - optional host hook (`^install guardrails`) that refuses an Agent's edit to a write-once record or a malformed new record name, and a helper's use of `_Axis/Secrets/`, writes outside its role's folders or to governing files, starting other agents, or running state-changing Axis helpers, and a declared role's shell Git changes.
- `_Axis/Resources/strict-read-policy.py` - inert, pure strict read comparison for a future qualified chat adapter (`guardrails.py --strict-read`); it grants no read, and the strict mode refuses every request.
- `_Axis/Resources/surfaces.py` - parser of a `surface-schema: 2` channel table, used by boot and the guardrails hook; admission reads the table itself and checks this file's pinned identity. Host-bound rows are refused until a qualified host adapter exists.
- `_Axis/Resources/Helpers/axis-cx.claude-agent`, `axis-wiki.claude-agent`, `axis-general.claude-agent`, `axis-lookup.claude-agent` - helper role definitions `^install guardrails` copies into `.claude/agents/` as `.md` files; `axis-general` is the Worker's.
- `_Axis/Resources/OpenClaw/axis-guardrails/openclaw.plugin.json` and `index.ts` - optional OpenClaw plugin (`^install guardrails`) that applies `guardrails.py --external` to agents configured as Auxiliary Agents, and `--role` for the declared roles' configuration keys, and appends each listed agent's role guidance to its system prompt on every run.
- `_Axis/Resources/OpenClaw/axis-guardrails/strict-chat.ts` and `identity-state.ts` - the plugin's dormant strict chat branch, loaded only when the plugin configuration has a `chatPolicy` key; on every installed build it refuses every chat in its domain.
- `_Axis/Resources/OpenClaw/host-capabilities.py` and `axis-guardrails/host-capabilities.json` - read-only record and checker of what the installed OpenClaw build can guarantee to the strict chat gate; every carrier answers unavailable.
- `_Axis/Resources/OpenClaw/transport-profile.json` - inactive, credential-free profile settings for transport setup.
- `_Axis/Resources/Axel.md`
- `_Axis/Resources/Template-Assistant.md`
- `_Axis/Resources/axel-connectors-README.md`
- `_Axis/Resources/axel-connectors.py`
- `_Axis/Resources/axel-filing.py`
- `_Axis/Resources/axel-gateway-map.py`
- `_Axis/Resources/axel-host.md`
- `_Axis/Resources/Channel-History.md` - Private capture, retrieval and archive procedure.
- `_Axis/Resources/channel-history.py` - Approved correspondence, evidence and coverage checks across both roots.
- `_Axis/Resources/axel-host.py`
- `_Axis/Resources/axel-incoming-wake.py`
- `_Axis/Resources/axel-plugin-start.py` - the one-line start report every shipped connector Plugin runs.
- `_Axis/Resources/axel-openclaw/index.js`
- `_Axis/Resources/axel-openclaw/openclaw.plugin.json`
- `_Axis/Resources/axel-openclaw/package.json`
- `_Axis/Resources/axel-openclaw/sms.js`
- `_Axis/Resources/axel-project-grants.py`
- `_Axis/Resources/axel-project-owner.py`
- `_Axis/Resources/axel-provider-io.py`
- `_Axis/Resources/axel-routines-before-bed.json`
- `_Axis/Resources/axel-routines.md`
- `_Axis/Resources/axel-routines.py`
- `_Axis/Resources/axel-routing-contract.py`
- `_Axis/Resources/axel-routing-handoff.md`
- `_Axis/Resources/axel-routing-handoff.py`
- `_Axis/Resources/axel-routing-offline.py`
- `_Axis/Resources/axel-routing-surface.py`
- `_Axis/Resources/axel-routing.py`
- `_Axis/Resources/axel-setup.py`
- `_Axis/Resources/axel-threads-view.py`
- `_Axis/Resources/axel-threads.py`
- `_Axis/Resources/axis-scheduled-start.py` - optional scheduled start of one approved routine: the scheduler command, the host callbacks, the woken Main's routine steps and the host timer.
- `_Axis/Resources/Scheduled-Start.md` - guide to the scheduled start.
- `_Axis/Resources/axel-wake.py`
- `_Axis/Commands/axel.md` and `_Axis/Commands/openclaw.md` - project assistant and dedicated gateway setup.
- `_Axis/Resources/assistant-accounts.py` - optional project channel account settings and sign-in guidance.
- `_Axis/Resources/OpenClaw/group-check.py` - optional read-only checker of one OpenClaw configuration file for WhatsApp group and direct-message admission (an admitted group without a valid declaration, an empty or `*` group map with allowed senders, direct messages open to anyone besides User); reports every other channel as not checked, prints no identifier or path and never runs OpenClaw. `^audit openclaw` and `^install openclaw` use it when present.
- `_Axis/Resources/OpenClaw/profile-staging.py` - operator-run H3 staging checker: stages a copied, stopped profile's `axis-guardrails` stanza with the schema-2 channel table as a numbered generation with retained preimages and checks it back; it refuses every live OpenClaw path and never activates anything (activation needs a qualified outer latch, which no installed build has).
- `_Axis/Resources/team-plan.py` - optional structural plan validator.
- `_Axis/Resources/Team-Patterns/meta-team.json`, `assistance.json`, `delegated-report.json` - editable examples, never execution authority.
- `_Axis/Resources/coordination.py`
- `_Axis/Resources/coordination-record.py`
- `_Axis/Resources/coordination-submissions.py`
- `_Axis/Resources/coordination-migrate.py`
- `_Axis/Resources/coordination-transfer.py`
- `_Axis/Resources/coordination-view.py`
- `_Axis/Resources/checked-session.py`, `_Axis/Resources/Checked-Session.md`, `_Axis/Resources/checked-lifecycle.py` and `_Axis/Resources/Checked-Completion.md` - optional scoped session tools and complete canonical replay; load only for that consumer.
- `_Axis/Resources/Legacy-Updater-Bootstrap.md`, `_Axis/Resources/Legacy-Checkpoint-Recovery.md` and `_Axis/Resources/legacy-checkpoint-patches.json` - conditional old-engine bootstrap and exact checker repair data.
- `_Axis/Resources/scheduling.py`
- `_Axis/Resources/session-adapters.py`
- `_Axis/Resources/team-route.py` - optional native included-route runner with an explicit trusted Host verifier; direct Host/manual execution remains available.
- `_Axis/Resources/team-route-observation.py` - optional process and usage observation; missing telemetry stays unavailable, never inferred billing or completion.
- `_Axis/Resources/team-closing.py` - optional selected canonical closing contract; unselected Teams keep their existing procedure.
- `_Axis/Resources/axis`
- `_Axis/Resources/Coordination-Manual.md`
- `_Axis/Resources/Detect-Capabilities.md`
- `_Axis/Resources/Draft-Mindset.md`
- `_Axis/Resources/Lock-File.md`
- `_Axis/Resources/Check-Update-Handoff.md`
- `_Axis/Resources/archive.py` - the shared lookup every program uses when a file is not where expected, and the archive program behind `^archive` and `^retrieve`: state, setup, plan and move by age, search, bringing back, Note retirement and recovery protection. A program that cannot load it works with the project alone.
- `_Axis/Resources/archive-migrate.py` - moves records from older archive layouts into the archive folder at the first start after an update; never stops the update or the start.
- `_Axis/Resources/push-only-migrate.py` - the 3.37 update step: at the start that adopts the update, sets Remote Freshness `on` or `auto` to `off` and gives the owner one notice; never stops the start.
- `_Axis/Resources/update-transaction.py`
- `_Axis/Resources/manifest-absent.json` - the standing list of Manifest paths a release does not ship, each with its accepted Manifest sentence; `update-transaction.py manifest` reads it.
- `_Axis/Resources/Load-Project-Overlay.md`
- `_Axis/Resources/Lifecycle-Presentation.md`
- `_Axis/Resources/overlay-identity.py`
- `_Axis/Resources/Refresh-Project-README.md`
- `_Axis/Resources/secrets-capsule.sh` - the encrypted Secrets capsule helper of releases before 3.37; no Command runs it. Updaters of 3.30 to 3.36 require it in a release.
- `_Axis/Resources/Start-Auxiliary.md`
- `_Axis/Resources/Start-Project.md`
- `_Axis/Resources/Guided-Project.md` - Optional Project, Plan and Tasks interview, loaded only when selected through onboarding.
- `_Axis/Resources/Start-Session.md`
- `_Axis/Resources/Start-Subagent.md`
- `_Axis/Resources/Start-Wiki.md`
- `_Axis/Resources/Starting-Context.md` - Pre-compiled starting context.
- `_Axis/Resources/Template-LocalPrompt.md`
- `_Axis/Resources/Template-Mindset.md`
- `_Axis/Resources/Template-Profiles.md`
- `_Axis/Resources/split-history.py`
- `_Axis/Resources/nested-exclude.py` - writes `claudeMdExcludes` for enclosing Axis projects into a Subproject's `.claude/settings.local.json` on Claude Code.
- `_Axis/Resources/axis-dashboard-meridian.png` - README illustration of the default Dashboard, shown on a fictional demo project.
- `_Axis/Roles/Main.md`, `_Axis/Roles/Auxiliary.md`, `_Axis/Roles/Subagent.md` - session role rows.
- `_Axis/Roles/Assistant.md`, `_Axis/Roles/Observer.md` - declared session role rows with their guidance; `Assistant.md` holds both Assistant profiles, private and shared channel.
- `_Axis/Roles/CX.md`, `_Axis/Roles/Wiki.md`, `_Axis/Roles/Local.md`, `_Axis/Roles/Lookup.md`, `_Axis/Roles/Worker.md`, `_Axis/Roles/TeamMember.md`, `_Axis/Roles/TeamLeader.md` - delegated role rows; all but Wiki and Local carry Role Text.
- `_Axis/Roles/Common.md` - shared conduct compiled into every delegated Role Text.
- `_Axis/Roles/SeatDuties.md` - the seat duties of Worker, Team Member and Team Leader (project layer, peers, seat habits, leading and growing), compiled into those three Role Texts.
- `_Axis/Roles/Delegating.md` - the delegating kit: role selection, carriers, the Task Contract and acceptance.
- `_Axis/Resources/axis-folders.svg` - README illustration of an Axis project folder.

## Wiki

### Folders

- `_Axis/Wiki/` - Wiki bookkeeping by Agents (indexes, activity, status, schema).
- `_Wiki/_Inbox/` - Raw input sources for the project (domain subject matter).
- `_Wiki/` - Collection of markdown files forming a knowledge base.

### Files

- `_Axis/Wiki/Input-Index.md`
- `_Axis/Wiki/Library-Index.md`
- `_Axis/Wiki/Library-Activity.md`
- `_Axis/Wiki/Library-Status.md`
- `_Axis/Wiki/Library-Schema.md`
