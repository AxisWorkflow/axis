# Customization: axis-daily-brief
> **Purpose:** Give the owner a daily brief: once a day, what needs them, what changed and what is coming up; `^brief` and `^brief memo` on request.

Axis ships this Customization as its worked example of [Practices > Customizations]. It is on in every project until the owner switches it off.

## What it changes

It replaces the section Daily brief of `_Axis/Practices/Status.md`. That shipped section says only that the brief comes from here; while this Customization is on, agents follow the instructions below in its place.

A Customization cannot change a program, so the programs that serve the brief ship with Axis whether it is on or off, and check whether it is on:

- `_Axis/Resources/status.py --view brief` composes the brief; while this Customization is off it prints one line saying so.
- The notice "Daily brief due today", which `boot.py` and `turn.py` print from `status.py`, appears only while it is on.
- The Settings Daily Brief and Daily Memo stay in `_Instructions/SETTINGS.md` and have no effect while it is off.

`^status`, "what needs me?" and `^brief me` are standard Axis and do not depend on it. The assistant's scheduled routines (`_Axis/Resources/axel-routines.md`) compose their own brief and do not depend on it either.

## Why

An owner who opens a project once a day should learn, without asking, what only they can decide and what moved since yesterday. It ships as a Customization, not as standard practice, so every project holds one real Customization to read and copy, and an owner who does not want the brief can switch it off without touching anything else.

## How it is applied

- It lives in `_Axis/Customizations/axis-daily-brief.md`, like a Customization the owner writes, and its checked data at the end of this file names what it replaces.
- A Customization whose name starts with `axis-` comes with Axis. While its file is exactly as released, it is on without the owner's approval, because it is Axis's own text, as trusted as the shipped Practice it replaces. Start-up does not name it then.
- Start-up names it in its one line when it is switched off, changed or malformed.
- An update replaces it with the release's version under the three-way rules of `^update`: a copy the owner edited is kept while the release leaves this file unchanged, and stays off until the owner enables it as their own ([Practices > Customizations > Enabling]). To change the brief, copy this file under a name of your own.

## How to remove it

- **Switch it off:** ask for it in any words, or with `^customizations`; Main runs `python3 _Axis/Resources/plugins.py customizations disable axis-daily-brief --session {Session ID}`, which writes `- **Enabled:** no` under `## axis-daily-brief` in `_Axis/CUSTOMIZATIONS.md`. The owner may also write that line by hand. From the next turn there is no daily brief and no brief Memo; a request for one gets a single line saying it is switched off. Everything else in Axis works as before.
- **Switch it on again:** set that line to `yes`, or delete the section.
- Do not delete the file: an update brings it back. Switching it off is the way to remove it.

## Daily brief

1. **Needs you:** the list of [Practices > Status > What needs me]; five lines on a terminal, three on a chat.
2. **Since {the previous brief}:** from `_Instructions/TASKS.md`, Tasks completed (`completed:`), Blocked and updated (`updated:`; the index has no blocked-since time) and created (`created:`) since then; new Memos not already listed, except brief Memos; then the newest Log Subjects in `_Axis/Logs/` except the machine Subjects `Session Starting`, `Session Started`, `Shutdown by User`, `Main retired by User (axis retire)`, `Auxiliary Team member allocation`, `Auxiliary Team native launch prepared`, `Main displacement prepared` and `Capability downgrade: ...`. Three lines, then the number left.
3. **Coming up:** open Reminders due within seven days that are not attached to a listed Follow-Up; two lines.
4. **Work:** Active and Blocked Task counts, and the Blocked Task with the oldest `updated:` and its age; `updated: Unknown` is counted, not aged.
5. **Not checked:** each unreadable source or malformed record, an untrusted clock, a malformed Setting; left out when empty.

When 1-3 are empty and everything was checked, the brief is one line: "Brief for {day}: nothing needs you, and nothing changed since {time}."

The brief reads only the sources named here and in [Practices > Status > What needs me], from the live folders, never the archive folder, and writes no record. Main, an Auxiliary Agent or an Assistant gives it; an Assistant on a shared channel or an Observer gives none, says the project's status is for User's own sessions, and reads nothing to say so.

### When it is shown

With [Settings > Daily Brief] at `Yes` (missing or malformed means `Yes`), each session that gives the brief checks, at its first reply to a message User wrote that day, whether it is due: the project is set up (`_Axis/Flags/project-ready` holds a timestamp) and no brief was shown today. With `No` it is shown only on request; a request in any words, or `^brief`, always shows it. Days run in [Settings > Project Time Zone], or the computer's zone while that is `Unknown`. Never give a due brief on a turn a timer, a background task or another participant started, nor in an exact or machine-readable reply; the day then stays unmarked. Answer User's message first, then give the brief; for a greeting or a request for the brief, the brief is the answer. On the startup turn it replaces the open Follow-Up count and the spoken list of due Reminders; with no brief, state the count as usual.

### Shown once a day

Compose the brief first, then create `_Temp/status/brief/{yyyy-mm-dd}` for the local day without overwriting, holding `shown: {UTC timestamp}`, `session: {Session ID}` and `role: {Role}`: with the helper, or a shell no-clobber write (`set -C`), or else a check that the file is absent just before writing, accepting a rare second brief. If the file exists, another session showed today's brief: do not show it, unless it names this session and was written in this turn (then give it by hand). A brief on request creates a missing file. "Since" runs from the newest earlier file's `shown:` time, else the last 24 hours ("In the last day"). Without a trusted clock create none and give the brief only on request; when the file cannot be created, give the brief and say once that it may appear again today. The files are scratch on this computer, never written, read or deleted when `_Temp`, `_Temp/status` or the brief folder is a link; only Main deletes them, in `^fix refresh`, keeping the newest fourteen and never through a link; `^save` keeps them. Without Python, check for a due brief at startup and when asked.

### Daily memo

With [Settings > Daily Memo] at `Yes` (missing or malformed means `No`), Main also saves the day's brief as a Memo at its first turn that day once the project is set up, whatever [Settings > Daily Brief] says. A request for the daily memo, in any words or `^brief memo`, always writes it or updates today's. Write it under [Practices > Memos] with Subject `Daily brief {yyyy-mm-dd}`, Status `record` and the brief as its Executive Summary (`--format memo` prints it); one with that Subject, live or archived, means today's is written. An Auxiliary Agent or Assistant sends the request to Main instead. Give one line with its link.

### Giving it

1. With `host-shell` valid `yes` and Python 3 available, run `python3 _Axis/Resources/status.py --root . --view brief --session {Session ID} --surface {terminal|chat}` from the project root (add `--if-due` when the notice asked for it) and show its output, on a terminal inside a fenced `text` block. Exit 3 means this session may not give it: say so and stop. Any other nonzero exit or a traceback means composing it by hand under this Customization; never retry in a loop.
2. **Format:** on a terminal titled `BRIEF` with the local day and time, within 80 columns and 24 lines; on a chat within 900 characters, narrowing Subjects first and never dropping "Not checked". Text follows [Practices > Status > Formats].
3. **Memo:** for `^brief memo` or a due Memo, Main writes today's brief Memo under Daily memo above, taking its body from `python3 _Axis/Resources/status.py --root . --view brief --format memo --session {Session ID}` when the helper runs, and gives one line with its link. An Auxiliary Agent or Assistant sends that request to Main under its role file and says it was sent only after the request helper prints `queued` or `already-delivered`.
4. Log one Event only when a Memo was written; a brief alone is not logged.

<!-- axis:customization:begin -->
customization-schema: 1
name: axis-daily-brief
kind: instruction
changes: _Axis/Practices/Status.md > Daily brief
written-for: 3.36
<!-- axis:customization:end -->
