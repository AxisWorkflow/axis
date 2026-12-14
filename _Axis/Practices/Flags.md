# Flags
> **Purpose:** Define persistent Flags that record durable workflow state.

A Flag is a persistent file that records durable workflow state. A Flag remains valid until the state it records actually changes - Flags do not expire by age. (Timing exceptions: the entry-point files check `starting` and `session-id` for freshness at startup.)

- Flags live in `_Axis/Flags/` and use plain, descriptive filenames (e.g., `project-ready`) - no leading period, so they stay visible in file browsers.
- Write a current UTC timestamp into the body of the Flag when setting it.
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

The lifetime decides whether a Flag is committed: per-project state is committed; per-machine state is gitignored and only its owning command rewrites it; per-session state is gitignored and re-detected at Session Start.

## Flag Details

- `project-ready` - project setup is complete. Set by [Start-Project]; checked by [Start-Session].
- `skip-wiki` - User declined or deferred Wiki setup. Set by [Start-Project]; checked by [Start-Wiki].
- `starting` - Session Start is in flight (an in-flight lock; body = the Session ID). Set under exclusive [Claim-Session] admission; refreshed (`mtime` touch) as [Start-Session] runs; deleted or cleared only after the startup-artifact gate passes before releasing the admission claim as the final startup writes before the Session ID banner and greeting. Age over 2 minutes is diagnostic only; never delete or overwrite unfinished startup without quiescent recovery.
- `session-id` - Session identity and completion. Line 1 = the Session ID (the timestamp printed in the successful-completion Session ID banner; it also names the Main Marker); Line 2 = a UTC timestamp, refreshed on session resume and by `^save` (so `mtime` reads as last activity). Written and read back by [Start-Session] after all startup artifacts validate, then verified again after `starting` is released and before the banner; compared BY VALUE - never by age - by the entry-point resume ladder.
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
- `default-directives` - the default Directives this project has been offered. Line 1 = UTC time of the last change; then one Directive name per line. Written by startup when it first finds it missing or a default not yet in it; read by startup, which never appends again a default named here (`_Axis/Practices/Directives.md`). Per-project: committed. When it is missing, or its Line 1 is not a UTC time, startup writes it with the defaults the release an adopted update came from had shipped (every default an earlier release than 3.37 shipped when no update came before; never one under an omit line), so deleting it brings back only a missing default new since then.
- `config-move` - the move of the project files to `_Instructions/` is unfinished. Line 1 = `moving`. Set by startup before the first change and cleared when that start is complete; while set, the next Main start runs the step again (`_Axis/Resources/Move-Project-Files.md`).
- `push-only-notice` - the owner has not yet been told that Git is push-only. Line 1 = the release an update came from. Set by startup before it consumes an update from a release before 3.37; while set, each Main start runs `push-only-migrate.py` and gives its notice; cleared when that start is complete.
- `local-aptitude` - the Aptitude Check scorecard for the local model on THIS machine. Line 1 = the model name; Line 2 = a UTC timestamp; Line 3 = the five fixture results in order as `PASS`, `RETRY`, or `FAIL` (e.g., `PASS RETRY PASS FAIL PASS`); Line 4 = the repeated flaw-spotting count as `flaw-check: {PASS|FAIL} {found}/5`, `PASS` only at 4 of 5 or better. A scorecard without a valid `flaw-check:` row gives no Cross-Examination evidence. An optional benchmark block follows with `benchmark: transport=ollama quantization={token} context={integer}` (Ollama is the sole supported transport), followed by stable multi-sample results as `class-score: {task-class} {PASS|CONDITIONAL|FAIL} {passed}/{total} first={first-pass}/{total}`. Valid task classes are `extraction`, `classification`, `constrained-drafting`, `citation-preservation`, `prompt-injection-refusal`, and `marker-and-output-contract`; ignore an unverified fingerprint, malformed or unknown row, or class row without its fingerprint rather than granting aptitude. Written by `^install` or an approved local-model benchmark; read by `^audit` and before matching work is delegated locally. A per-machine Flag: it outlives the session but is worthless on another computer, so it is gitignored and never rewritten at Session Start.
- `codex-session-effort` - the User's answer to whether Axis may read Codex's own session records for a Codex thread's effort. Line 1 = `yes` or `no`; Line 2 = a UTC timestamp. Written only by `python3 _Axis/Resources/host-effort.py permission yes|no` on the User's answer to the startup question; read by `boot.py`. Delete it to be asked again. Per-machine: gitignored, so a Git clone or push does not carry it; it stays in the project folder, so a copy of the whole folder does.
- `dashboard-server` - the server record of this project's running Dashboard server. Line 1 = `running`, or `stop` once a stop is requested; then `pid:`, `address:`, `port:`, `token:` and `started:` lines, and `requested:` on a stop request. Written and removed by `_Axis/Dashboard/server.py`; never served by the Dashboard. See [Practices > Dashboard > Stop and restart].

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
