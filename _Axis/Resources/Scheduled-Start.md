# Scheduled start
> **Purpose:** Start an Axis session at a set time for one routine the owner approved, such as the morning brief, with nobody at the computer.

A scheduled start is one command, `axis-scheduled-start.py run`, that any scheduler can call: launchd on macOS, cron elsewhere, or a person at a shell. It asks the routine's wake service whether the routine is due. When it is due and no Main is open in the project, it opens a detached tmux session and starts the agent there through the project's normal entry file and normal start-up (`boot.py --scheduled --interaction headless`). Admission, the lease and the role table decide as for any other start: a scheduled start never takes over a session and never asks a question. The started Main runs only that routine, sends its brief on the approved private route and ends its own session. It saves, commits and pushes nothing.

It builds on the routine and wake machinery in [Axel owner routines](axel-routines.md): the Schedule, its mandate, the wake enrollment and its review stay as described there. This file adds the host part that was missing: the two host callbacks, the agent's start command, and the optional host timer.

## What it needs

- A routine Schedule, active, with `wake` set to `request-main`, a finite mandate (the owner's approval Log) and, for a daily routine, `policies.clock_jump_seconds` above a day (for example `93600`).
- tmux, and Claude Code or Codex signed in for the owner's own account. An API key in the environment is removed for the scheduled agent, so an unattended start never runs on paid API use nobody approved.
- An installed copy of `_Axis/Resources/` (with `_Axis/Plugins/` beside it) outside every project: the wake service refuses host callbacks from inside the project they start.
- A private wake directory (mode 0700) outside every project, enrolled with `axel-wake.py enroll`, with this file's SHA-256 as `--build` (`axis-scheduled-start.py build` prints it).
- For delivery, the qualified private route's bridge directory (`AXEL_SERVICE`).

## The one setting

`axis-scheduled-start.py setup --directory WAKE_DIR --agent claude|codex --model MODEL_ID --effort EFFORT_LEVEL --agent-executable PATH --tmux PATH [--bridge AXEL_SERVICE] [--tools listed|all]` writes `scheduled-start.json` (mode 0600) into the wake directory. It lives there, never in a project file, so nothing inside a project can widen what its scheduled session may do.

`tools` decides how the scheduled agent's tool calls are approved:

| Value | What the agent may do without anyone approving |
| --- | --- |
| `listed` (default) | Only the routine's fixed commands: the exact boot command, `turn.py`, `startup-state.py`, `envelope.py`, `axel-routines.py`, this helper's routine steps, `date -u`, `shasum -a 256`, file reads and one Worker. Anything else is refused at once, not asked. On Codex: the workspace-write sandbox with the wake and bridge directories added. |
| `all` | Every tool call runs without approval (Claude Code `--dangerously-skip-permissions`; Codex `--dangerously-bypass-approvals-and-sandbox`). |

Both values keep the same fixed start text and the same routine mandate, and on Claude Code no MCP servers and no web tools. Under `listed` on Claude Code a save, commit, push or any other command is refused by the host; on Codex `listed` is the workspace-write sandbox, which runs any command inside the project (a commit included) and, with a bridge, reaches the network, so there only the start text keeps the session to the routine; under `all` only the start text keeps the session from them. The owner chooses; `listed` stays until the owner says otherwise.

## The steps of one morning

1. The scheduler runs `python3 -B RUNTIME/axis-scheduled-start.py run --directory WAKE_DIR`.
2. The wake service checks the enrollment, the live review (`wake-review.json`), the mandate, placement and whether the routine is due, and records one ticket. A second run the same morning finds the ticket and starts nothing.
3. With no Main open, `request_normal_entry` writes the ticket's handoff to `WAKE_DIR/handoffs/` (0600) and the fixed start text to `WAKE_DIR/runs/`, then runs `tmux new-session -d` under a name fixed per project. A session of that name already running refuses the start. With a Main open, `request_existing` refuses: a scheduled start never types into an open session, and that occurrence is not started later, even after that Main ends; the routine runs again at its next occurrence.
4. The agent boots. Unless it is the Main, it stops. As Main it runs `routine`, prepares one report Worker, records the dispatch with `dispatch`, starts the Worker, then runs `complete` (which checks the report and sends the brief) and `end` (a closing Log, its own Marker removed, the session identity handed back).
5. `status --directory WAKE_DIR` shows the setting, the wake readiness and the last runs; `WAKE_DIR/runs/{ticket}.log` holds the agent's output. The `routine` step binds the handoff to the Main that runs it; `dispatch`, `complete` and `end` refuse any other session, so `end` never removes another session's Marker.

## The host timer

`axis-scheduled-start.py host-timer print --directory WAKE_DIR --platform launchd|cron --at HH:MM` (or `--every MINUTES`) prints a launchd property list or a crontab line that calls `run`. Nothing is installed by printing. `host-timer install` installs it only with `--approval-log ID`, the owner's approval Log, and, for launchd, the folder named in `--launch-agents`; it prints the command that removes it. The timer may fire more often than the routine; extra runs start nothing.

## Limits

- A Main open when the routine is due, or one that ended less than an hour before without removing its Marker, means that occurrence does not run: the scheduled start refuses to type into it and does not try again for that occurrence. `status` shows the refusal.
- Run the scheduler from launchd, cron or a plain shell, not from inside an agent session: the scheduled agent inherits the environment of the command that started it.
- The scheduled agent runs without a person. Anything it cannot do under `listed` is refused, and the routine stops there with a closing Log.
- Live use needs the operator's review of this build on this host (`wake-review.json`, from a supervised rehearsal on a scratch project) and a qualified private route. Until then the wake service holds every ticket.
- Codex runs are built and tested offline only.

## Undo

Remove the host timer with the printed command, delete `scheduled-start.json`, or fence the enrollment with `axel-wake.py --directory WAKE_DIR fence`. Pausing the Schedule also stops it: a scheduled start never resumes a paused Schedule.
