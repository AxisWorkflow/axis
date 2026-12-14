# Lifecycle Presentation
> **Purpose:** Present a clear Axis brand banner followed by verified session details.

## Shared style

A new session's first reply starts with the line `SID_{Session ID}`, then one blank line, then its banner or opening, on every channel; this holds for Main and for every declared role with its own Session ID. A Subagent prints none. The `SID_` line carries the Session ID: the complete validated timestamp.

On WhatsApp, SMS and equivalent messaging channels, open with the Messaging Banner of [Rules > Speaking] instead of the banners below, without fences or dividers: the bar and the bold title with the version, then the bar and `{Role title} - {model}` with the effort when known (for example `▌ Main Agent - Opus 5.5 xhigh`); on SMS and other plain-text channels the same lines with no bar and no asterisks. Then one blank line, the greeting, answer or closing notice, one blank line and the status line. Every message you send that carries something new, including interim notes sent through a message tool, gets the Messaging Banner and the status line; a message with nothing new is one line beginning `* `, with no frame; on terminals, text written while you keep working gets no frame. Show no session rows there. The loading notice and a failed startup show the spaced title `A X I S   W O R K F L O W` alone. A declared role takes its banner lines from `boot.py`'s output for its declaration. Use the same opening before compact notices. Keep all startup and lifecycle gates.

On other channels print the banners below as plain text, never in a fence. Every line starts with `> `. Start the Ready block with a quote mark, two spaces, and the level-two heading shown below, then a quoted blank line containing `>` and two spaces. Omit horizontal dividers. Each information row begins with `>` and two spaces, with labels padded with spaces so that every value starts in the same column. Use ordinary spaces, no color codes or emoji; the agent introduces itself in the greeting that follows the banner, not inside it, and only an Assistant names itself Axel. Never shorten an identity.

`Project:` is the Project name from Line 1 of `_Instructions/PROJECT.md` (`_Config/PROJECT.md` or `_Axis/PROJECT.md` in a project not yet moved), `Not set` for an unfilled Project template. Append the verified directory in parentheses on the startup Project row. Show the current home as `~`, a path below it as `~/…`, and other directories in full. Use the project name in the footer. Show `Unavailable` when the directory cannot be verified. `Model:` is the reported model (the `model` Flag) in readable form, for example `claude-fable-5-2` as `Fable 5.2`, an unrecognized form unchanged and `Unknown` when none is reported, followed by one space and the effort only when the effort is known (the host told it at start: `boot.py --effort`). `Agent:` is the role's short name, a space, `v` and `current-version` from the installed `_Axis/CHANGELOG.md` exactly as written (for example `Main v3.25` or `Assistant v3.25`); never take the version from memory, a release page or the folder name. Never print template tokens or guess.

## Main startup

Read Context Management from `_Instructions/SETTINGS.md`. The `Context:` row shows the effective method: `Two-pass` for `Two-Pass`, otherwise `Default` for `Default`, missing, blank or unrecognized values. This display never changes the Setting. The `Time:` row is the local time in the project's time zone (the Project Time Zone Setting; the host's zone when it is `Unknown`) as `YYYY-MM-DD hh:mm`.

The entry file's loading notice prints first, before any tool call, so the user sees Axis at once; the Session ID does not exist yet. Models may print other text while startup runs, so the Ready reply comes whole at the end. Only after every startup completion gate passes, and after any items `boot.py` lists as pending, start the reply with the `SID_` line, one blank line and the banner (`boot.py` prints exactly these lines): on messaging channels the Messaging Banner of Shared style, on other channels the startup banner below. Nothing comes before the `SID_` line: the greeting, the notices and anything a pending item tells the user follow the banner. Immediately follow it with a blank line and the normal greeting, and end the reply with the status line of [Rules > Speaking]. Never print the `SID_` line or the banner without a passed gate, and never omit them after one: they are the visible record of the Session ID. `Ready` means the session is admitted and its startup records are committed, never merely that loading began. The core reading also finishes before any answer other than the greeting or a requested exact reply.

The terminal Ready reply (the fence only marks the example):

```text
SID_{yyyy.mm.dd.hh.mm.ss.xxxZ}

>  ## A X I S   W O R K F L O W
>  
>  Time:     {local time, YYYY-MM-DD hh:mm}
>  Project:  {verified Project name} ({verified project path})
>  Model:    {reported model in readable form, then its effort when known}
>  Agent:    Main v{installed Axis Workflow version}
>  Context:  {effective context-management method}
>  Status:   Ready
```

Only an independently validated RSI Main identity replaces the title with the spaced uppercase title for Axis RSI. Axis Workflow and Axis RSI share the same metadata and gates. A stale cache, folder or Project name alone never selects RSI. Failed startup has no `SID_` line or Ready banner. Do not print a second banner after overlay activation. Under Fast Boot `boot.py` prints a fixed banner before the overlay is validated, so it uses the Workflow title; an RSI identity is announced by the overlay activation notice and applies to later presentation.

## Shutdown and update

After verified shutdown start with the `SID_` line of the session that stopped and one blank line, then use the startup banner's form and rows, with `Stopped` in the `Status:` row; on messaging channels the Messaging Banner of Shared style, with the status in the notice. Retain the just-ended session details before removing its live records; this is a stopped-session receipt, not a fresh Main startup. An RSI Main keeps its validated boot brand. Auxiliary and Subagent shutdown use the Workflow brand and their actual role, with their own known identifier in an `Agent ID:` row directly after the `Agent:` row; omit an unavailable identifier. A Subagent prints no `SID_` line.

A stopped block (`Stopped` or `Updated and stopped`) exists only after the clean-up: print it only when `turn.py --stop-check` printed `STOP CHECK: CLEAN` (without Python, when the same check by hand under `^shutdown` step 3 found nothing still running; or when `turn.py`'s own retirement printed the `STOPPED` status line), so nothing the session started still runs. Directly before the stopped text, the block reports the clean-up in the one `Clean-up:` line that check prints, which names anything kept running at the owner's word with how to stop it. While something the session started still runs, print no stopped block: say what still runs and how to stop it, and end with `BLOCKED...`.

Follow the banner with `This session has stopped. Start a new session to continue.` and the status line `▌ **{Project} - STOPPED...**` as the last line (on SMS with no bar and no asterisks). If a Snapshot was saved, identify it immediately before the banner. Successful update shows `Updated and stopped` in the `Status:` row, adds the verified old and new versions as rows directly after the `Agent:` row (on messaging channels, in the notice with the status), and retains the required fresh-session instruction. Never print Ready, a startup greeting or the Messaging Banner after a terminal lifecycle block.

## Compact notices

Resume, Auxiliary readiness, role changes and startup failures remain compact notices, not new success banners. Use `Axis Workflow | Resumed`, `Axis Workflow | Auxiliary`, `Axis Workflow | Main`, or `Axis Workflow | Startup incomplete` where the owning procedure permits. Preserve the required cause, state and User decision. Fixed loading notices and machine/error tokens remain verbatim. Promotion reuses its one normal Main startup; demotion reuses Auxiliary readiness.

## Final response

Before each actual final application answer, apply [Rules > Speaking]: its Messaging Banner and its status line `▌ **{Project} - {STATE}...**`, using the displayed project name, on every surface. A session held until the owner chooses (a takeover, a contested or lost lease, low effort, a read-only host, a held start or merge, a version stop not yet retired) ends with `BLOCKED...`. `STOPPED...` only follows a session that has ended and removed its Marker: shutdown, update, a tombstone, or a version stop after `turn.py --retire-stopped`, and only when nothing it started still runs. Do not use the lifecycle banner for an ordinary answer. Subagent returns have no final-response decoration; a message with nothing new is a one-line `* ` ping. Exact-output and machine-readable contracts retain their required shape.
