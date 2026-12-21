# Flags
> **Purpose:** Define persistent Flags that record durable workflow state.

Flags remain valid until the recorded state changes. Only `starting` and `session-id` have startup freshness checks.

- Use plain, descriptive filenames in `_Axis/Flags/` without a leading period.
- Include the current UTC timestamp when setting a Flag.
- Create, check, and delete a Flag only as directed by the protocol that owns it.

<!-- BEGIN GENERATED: flag-contract -->
| Flag | Lifetime | Valid Line 1 | Freshness exception |
| --- | --- | --- | --- |
| `project-ready` | per-project | `{yyyy.mm.dd.hh.mm.ss.xxxZ}` | - |
| `skip-wiki` | per-project | `{yyyy.mm.dd.hh.mm.ss.xxxZ}` | - |
| `default-directives` | per-project | `{yyyy.mm.dd.hh.mm.ss.xxxZ}` | - |
| `starting` | per-session | `{yyyy.mm.dd.hh.mm.ss.xxxZ}` | < 2 minutes while startup is in flight |
| `session-id` | per-session | `{yyyy.mm.dd.hh.mm.ss.xxxZ}` | < 60 seconds for the post-start completion check |
| `project-overlay` | per-session | `{yyyy.mm.dd.hh.mm.ss.xxxZ}` | current Session ID on Line 1; schema 1 has four lines; schema 2 has six lines including Project and overlay SHA-256 |
| `promote` | per-session | `{yyyy.mm.dd.hh.mm.ss.xxxZ}` | retired in 3.15 with in-session promotion; a leftover file has no effect, stays ignored by Git and is reported once at startup |
| `model` | per-session | model name or `unknown` | - |
| `model-access` | per-session | `subscription` or `api-key` or `unverified` | - |
| `host-spawn` | per-session | `yes` or `no` | - |
| `host-parallel` | per-session | `yes` or `no` | - |
| `host-shell` | per-session | `yes` or `no` | - |
| `host-local-llm` | per-session | `yes` or `no` | - |
| `host-cloud-sync` | per-session | `yes` or `no` | - |
| `host-storage` | per-session | `atomic` or `serialized` or `unknown` | - |
| `reminder-check` | per-session | `{yyyy.mm.dd.hh.mm.ss.xxxZ}` | current Session ID on Line 1; last trustworthy check on Line 2 |
| `environment-binding` | per-machine | left by a release before 3.37 | read by nothing; may be deleted |
| `local-aptitude` | per-machine | tested local-model name | - |
| `codex-session-effort` | per-machine | `yes` or `no` | - |
| `config-move` | per-machine | `moving` | set before the first change of the move to `_Instructions/`; cleared when that start is complete |
| `push-only-notice` | per-machine | release the update came from | set before an update from a release before 3.37 is consumed; cleared when the start that told the owner is complete |
| `dashboard-server` | per-machine | `running` or `stop` | written by the Dashboard server at start; removed at its clean exit |
<!-- END GENERATED: flag-contract -->

Commit per-project Flags. Git ignores per-machine Flags (only the owning command rewrites them) and per-session Flags (re-detected at Session Start).

## Flag Details

- `project-ready` - project setup is complete. Set by [Start-Project]; checked by [Start-Session].
- `skip-wiki` - User declined or deferred Wiki setup. Set by [Start-Project]; checked by [Start-Wiki].
- `starting` - in-flight Session Start lock holding the Session ID. Set under exclusive [Claim-Session] admission. [Start-Session] refreshes `mtime`. Delete or clear only after the startup-artifact gate passes, before releasing the admission claim and printing the banner and greeting. Age over 2 minutes is diagnostic only. Never delete or overwrite unfinished startup without quiescent recovery.
- `session-id` - Line 1 holds the Session ID printed in the completion banner and naming the Main Marker. Refresh Line 2's UTC timestamp on resume and `^save` so `mtime` records last activity. [Start-Session] writes and reads back after all startup artifacts validate, then verifies again after releasing `starting` and before the banner. Resume compares by value, never age.
- `project-overlay` - validated optional Main overlay cache, never authority. Compatible schema 1 has four lines: Session ID, UTC validation time, ID, path; independently pinned schema 2 has six lines, adding complete Project SHA-256 and overlay SHA-256. Revalidate durable identity and approved content before every load per [Load-Project-Overlay]. Fresh startup clears any previous cache.
- `model` - the running model's name as reported by the host. Written by [Start-Session]; shown on the Dashboard and used to resolve `same-as-host`.
- `host-spawn` - written by [Start-Session] and set to `no` on a failed spawn.
- `host-parallel` - written by [Start-Session].
- `host-shell` - written by [Start-Session]; Windows cmd/PowerShell does not satisfy the POSIX-shell Capability.
- `host-local-llm` - written by [Start-Session], re-probed by `^install`, and carries the working base URL on Line 3 when available.
- `host-cloud-sync` - written by [Start-Session]; a detected cloud-synced folder disables parallel writes (see [Lock-File > Prerequisites]).
- `host-storage` - written by [Start-Session]; `atomic`, `serialized`, or `unknown` for the current project location. Only `atomic` together with exact `Storage Policy=auto` permits the lock protocol or parallel writers; see [Practices > Portability > Storage Profile].
- `reminder-check` - per-session Reminder surfacing checkpoint. Line 1 = current Session ID; Line 2 = last trustworthy UTC due check. Missing, malformed, or foreign-session state causes a full due check and never a false advance; see [Practices > Reminders > Surfacing and Session Checkpoint].
- `environment-binding` - left by a release before 3.37; nothing reads or writes it, it stays gitignored, and it may be deleted ([Practices > Portability > Host Hint]).
- `default-directives` - UTC time of last change on Line 1, then one offered Directive name per line. Startup records newly offered defaults and never appends a listed default again (`_Axis/Practices/Directives.md`). For a missing ledger or invalid Line 1 timestamp, seed with defaults shipped through the adopted update's source release, or all pre-3.37 defaults without an update. Exclude defaults under omit lines. If the ledger cannot be read safely, preserve it, skip additions and warn the owner.
- `config-move` - while set, each Main start retries the unfinished move to `_Instructions/` (`_Axis/Resources/Move-Project-Files.md`).
- `push-only-notice` - while set, each Main start runs `push-only-migrate.py` and tells the owner Git is push-only.
- `local-aptitude` - the Aptitude Check scorecard for the local model on THIS machine. Line 1 = the model name; Line 2 = a UTC timestamp; Line 3 = the five fixture results in order as `PASS`, `RETRY`, or `FAIL` (e.g., `PASS RETRY PASS FAIL PASS`); Line 4 = the repeated flaw-spotting count as `flaw-check: {PASS|FAIL} {found}/5`, `PASS` only at 4 of 5 or better. A scorecard without a valid `flaw-check:` row gives no Cross-Examination evidence. An optional benchmark block follows with `benchmark: transport=ollama quantization={token} context={integer}` (Ollama is the sole supported transport), followed by stable multi-sample results as `class-score: {task-class} {PASS|CONDITIONAL|FAIL} {passed}/{total} first={first-pass}/{total}`. Valid task classes are `extraction`, `classification`, `constrained-drafting`, `citation-preservation`, `prompt-injection-refusal`, and `marker-and-output-contract`; ignore an unverified fingerprint, malformed or unknown row, or class row without its fingerprint rather than granting aptitude. Written by `^install` or an approved local-model benchmark; read by `^audit` and before matching work is delegated locally. Valid only on this machine. Never rewrite at Session Start.
- `codex-session-effort` - the User's answer to whether Axis may read Codex's own session records for a Codex thread's effort. Line 1 = `yes` or `no`; Line 2 = a UTC timestamp. Written only by `python3 _Axis/Resources/host-effort.py permission yes|no` on the User's answer to the startup question; read by `boot.py` and `turn.py`. Delete it to be asked again. Git ignores the file. A whole-folder copy carries the answer to another computer because the check uses the project file alone.
- `dashboard-server` - Line 1 holds `running` or, on a stop request, `stop`. Then come `pid:`, `address:`, `port:`, `token:` and `started:` lines, plus `requested:` on stop. Only `_Axis/Dashboard/server.py` writes and removes it. Never serve it. See [Practices > Dashboard > Stop and restart].

## Structured local bindings

`coordination-placement.json` and `scheduler-binding.json` are machine/session JSON bindings owned by [Practices > Coordination] and [Practices > Scheduling]. They are ignored by Git and validated by their owning schema, never the ordinary two-line Flag reader. They cannot travel as authority; missing or invalid binding holds the affected operation.

## Reading Flags

Every Flag consumer follows this rule; file existence alone never means a Flag is set:

1. Read the file directly and trim Line 1.
2. Treat a missing file, blank Line 1, literal `cleared`, or a value outside that Flag's documented domain as absent.
3. Follow the consumer's missing-Flag branch. For a per-session Capability, re-detect it when safe; if re-detection is unavailable, treat the Capability as unavailable and use the documented safe degraded behavior. Never grant a Capability from malformed state.
4. Line 2 is metadata, not truth, except where a named protocol explicitly checks freshness (`starting` and the post-start `session-id` completion check).
5. When clearing a Flag and deletion is blocked, write `cleared` on Line 1 under [Rules > HostAndMeta > Deletion Fallback]; every reader therefore sees the same absent state.

An active update may own the normal startup admission barrier under [Check-Update-Handoff]. Its token and inode are bound to durable evidence; age never permits startup or cleanup to steal it. The `starting` Flag uses the owning current Session ID until exact release. Ordinary startup must classify durable updates before admission.
