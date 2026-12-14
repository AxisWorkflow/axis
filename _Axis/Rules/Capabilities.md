# Capabilities
> **Purpose:** Main Agent eligibility, the Host Capability Flags, and how features degrade when one is missing.


**Session eligibility (effort floor and small-model list) is a prerequisite, not a Capability.** Every session role that writes (Main, Auxiliary, and Assistant on a private or shared channel) requires medium effort or higher: startup refuses reported effort of `none`, `minimal`, `off`, `fast` or `low` without writing ([Claim-Session]; the scale, the floor and the reading of each host's values, where numbers stay unknown, are in `_Axis/Resources/Effort-Scale.md`), and `turn.py` returns `EFFORT LOW` (exit 11) if effort drops below the floor mid-session (checked before renewal: the session keeps its role but is not renewed, makes no shared writes and offers to raise effort, open a new session at medium or higher, or go on read-only; a Main records that it is blocked, so that new session takes over without the takeover question). Observer writes nothing and is outside the floor. Unknown effort (omitted or unrecognized) may start Main in a vacant project (showing `Effort: unknown - not reported by host`) and may take over an idle Main only on the owner's yes to a question that names the unknown effort. Main also refuses a shipped list of small model families (`haiku`, `mini`, `nano`, `flash-lite`, `small`, `tiny` as a whole name part between separators, ignoring case) when the start would become Main; an unrecognized model name passes, and a small model at medium effort or higher may still join an eligible non-Main role or run as a bounded Subagent. Codex does not tell the agent its effort, and an effort changed inside a running Codex thread shows only in Codex's own session records; so when a Codex start's effort is still unknown, startup asks the User once whether Axis may read those records for this thread (the answer stays in the Flag `codex-session-effort`, in the project folder but not in Git: a copy of the whole folder carries it, a Git clone or push does not). With a yes, the effort the records show decides; without one, or when the records do not show it, Axis assumes low effort and refuses the start. The User may state the effort instead; the agent passes it as its report. Limit: the effort floor binds only the effort a session or its host reports; omitted effort is treated as unknown, and a false report is not detected; a Codex that names no thread (no `CODEX_THREAD_ID`) keeps the unknown handling. Organizations needing hard enforcement restrict approved models and effort in the host or launcher.

At Session Start, [Start-Session] follows [Detect-Capabilities] to record the running model and detect each Host Capability below in its own Flag (value on Line 1, UTC timestamp on Line 2). Features degrade gracefully when a Host Capability is missing; log every skip so User can audit what dropped.

- `model` - the running model's name as reported by the host; informational (the Dashboard shows it and resolves `same-as-host` with it); `unknown` when not exposed.
- `host-spawn` - the host provides a tool to spawn Subagents; set to `no` on a failed spawn (log the downgrade, continue serially).
- `host-parallel` - multiple Subagents can run at the same time.
- `host-shell` - shell commands run in a POSIX-like shell (Windows cmd/PowerShell = `no`).
- `host-local-llm` - a local model endpoint is reachable from the working environment; re-probed by `^install`. The Flag body carries the working base URL on Line 3.
- `host-cloud-sync` - the project root appears to live in a cloud-synced folder; `yes` disables parallel writes (see [Lock-File > Prerequisites]).
- `host-storage` - current location's write profile: `atomic`, `serialized`, or `unknown`; only `atomic` together with exact `Storage Policy=auto` permits parallel writers and the lock protocol.

The detection procedure (model recording, shell and endpoint probes, cloud-sync heuristics) lives in [Detect-Capabilities] - lazy-load it only when detecting; if User corrects a detected value in chat, update the Flag and log the correction.

Axis features require the following Host Capabilities:

<!-- BEGIN GENERATED: capability-contract -->
| Feature | Needs Host |
| --- | --- |
| Cross-Examination (`^cx`) | `host-spawn` |
| Parallel Subagents - any protocol spawning 2+ at once | `host-spawn` + `host-parallel` + `host-storage` = `atomic` |
| Multi-hypothesis exploration (**Skepticism** = 2) | `host-spawn` |
| Local Subagents | `host-local-llm` |
<!-- END GENERATED: capability-contract -->

**Concurrency is gated once, not per feature.** Any protocol that would run more than one Subagent at the same time - batch Wiki ingest, multi-hypothesis exploration, and anything a later feature adds - may do so only when `host-parallel` is `yes`, `host-storage` is `atomic`, and `Storage Policy` is exact `auto`. Otherwise spawn serially, blocking for each return, and log the constraint. Features inherit this gate; they do not restate it.

**Model choice still constrains Subagents.** Local or otherwise small models are suitable only for bounded work whose output Main can validate against an explicit contract. They never perform Wiki ingest, handle secrets, or make security-sensitive trust decisions. A Wiki Subagent processing untrusted sources must use a standard-capability host model; when that cannot be established, Main Agent ingests serially instead. [Practices > Teams] applies these boundaries when selecting a route and validator.

When a required Host Capability is missing: perform the closest safe degraded alternative (e.g., Main works serially instead of spawning), Log it under [Practices > Logs > Capability Downgrades], and notify User when it materially affects results.
