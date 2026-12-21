# Status
> **Purpose:** Give project status and owner decisions from current records; the daily brief comes from the shipped Customization `axis-daily-brief`.

`^status` answers "where are we?" in one screen; "what needs me?" lists what only User can do. Each reads current records and writes no record. Main, an Auxiliary Agent or an Assistant gives them; an Assistant on a shared channel or an Observer gives none, says the project's status is for User's own sessions, and reads nothing to say so. The procedures are `_Axis/Commands/status.md` and `_Axis/Commands/brief.md`. The daily brief, which adds what changed and what is coming up, is not part of this Practice: the shipped Customization `axis-daily-brief` provides it (Daily brief, below).

For cross-project requests, use [Axel messaging and threads](../Resources/Axel.md#messaging-and-threads).

## What it shows

- **Short (default):** labelled rows under the ordinary reply frame (Project, Folder except on WhatsApp, Agent, Version, Model, Effort, Access, Context - the Context Management method; Tasks, Notes, Ideas, Followups, Reminders, Agents, Snapshot, Archive), with no Git details; then the sections Summary (the Plan's current direction), Current (Active and Blocked Tasks), Waiting on you (Follow-Ups), Reminders, Recent activity (the newest few Logs and how long ago the last Snapshot and Review were made) and Next decisions (each open Initiative's next decision). Its section caps keep it to at most 71 lines.
- **Full (`^status deep dive`, or any request for more):** the same, plus more Tasks and Logs, the open Initiatives with their phase, recently completed Tasks and record counts - and, for a deep dive, the Agent's own summary of the detail records User asked about.

## What needs me

User asks in any words ("what needs me?", "anything for me?") or with `^brief me`. From the live folders only, never the archive folder, give one list in this order:

1. open Follow-Ups in `_Axis/Followups/` (`resolved: N/A`) whose `due:` date is before today, earliest first, then oldest `raised:`;
2. open Reminders in `_Axis/Reminders/` (`outcome: N/A`) whose `due-at` has passed, earliest first; one whose `target:` is a listed Follow-Up adds "reminder due" to that line instead;
3. the other open Follow-Ups in [Practices > Followups > Ordering and Surfacing] order;
4. Memos in `_Memos/` whose first 2,000 bytes hold `- **Status:** waiting on you`, newest first.

Open with the count and the time of reading; give each line the record's Subject and its state: overdue since, due, waiting how long, or reminder due at (in the Reminder's own `timezone:`). Read only Subjects, structured fields and Memo headers, never `_Inbox/`, Submissions, Messages, Notes, Ideas, `_Axis/Secrets/` or `_X` folders, and show them as plain text: link labels without targets, no code ticks, emphasis or control characters. List at most ten lines on a terminal and five on a chat, then the number left and `^followups`. Leave out a malformed record, a linked record file or a name with an impossible date, and name it under "Not checked". Say "Nothing needs you right now." only when every source was read with a trusted clock. Without one, give each Follow-Up its recorded date, no overdue, today or age, and show Reminders as `Reminder due state unverified`. When User answers an item, Main resolves it under [Practices > Followups]; another role passes the answer to Main as a request.

## Daily brief

The daily brief, its notice "Daily brief due today", `^brief`, `^brief memo` and the daily Memo come from the shipped Customization `axis-daily-brief` (`_Axis/Customizations/axis-daily-brief.md`), the worked example of [Practices > Customizations]. It is on in every project until the owner switches it off. While it is on, follow that file in place of this section.

While it is off, there is no daily brief and no brief Memo: on a request for one, say in one line that the daily brief is switched off in this project and that `^brief me` and `^status` still work. "What needs me?" is given as above either way.

## Formats

- **Text** is the default, for the chat or terminal. It follows the brand's terminal rule (`_Axis/Branding/tokens/tokens.json` > `terminal`): plain text; headings bold, in brand blue only in a real terminal (standard output is a terminal, `TERM` is set and not `dumb`, `NO_COLOR` is unset), with the blue chosen for a light or dark background (`AXIS_THEME=light|dark|plain`, else `COLORFGBG`) and bold only when the background is unknown. Output shown in a chat reply carries no escape codes.
- **Web page** writes `_Temp/status/index.html`: a static, branded page using `_Axis/Branding/` (or a root `Branding/`): logo, fonts, colour tokens and stylesheet, following the operating system's light or dark theme. It lives in `_Temp/` because it is regenerable scratch, not a record; it does not refresh itself. The page ends with the brand's credit line. It never contains Secrets, local account names or anything outside the project's records.
- **Brief:** set by `axis-daily-brief` while it is on.

## Relationship to project reports and the Dashboard

- A project report ([Practices > Memos > Project report]) is the dated record, saved as a Memo in `_Memos/`: what changed since the last report, health-checks, Deliverable coverage. Write one when User asks, at milestones or on a schedule.
- Memos waiting on User are listed by `^status`, newest first, by name only.
- The Dashboard (`^dashboard`) is the live view and needs a local web server.
- `^status` is neither: it is the quick look between them. When User wants to keep or share what they see, offer a project report.

## Implementation

`_Axis/Resources/status.py` is an optional accelerator (Python 3 standard library only). For `^status` it reads `_Instructions/PROJECT.md`, `PLAN.md`, `TASKS.md` and `INITIATIVES.md`, `_Axis/CHANGELOG.md`, and the `_Axis/` folders `Followups/`, `Reminders/`, `Logs/`, `Snapshots/`, `Reviews/` (and pre-2.01 `Status/`), `Notes/`, `Ideas/`, `Submissions/` and `Agents/`, plus `git branch` and `git status` when Git is present; the brief and "what needs me?" read only the sources named above. Its only writes are the web page and the day files under `_Temp/status/`. Its `--view brief` and its due check give no brief while `axis-daily-brief` is off, which they check with `plugins.py` (reading `_Axis/Customizations/`, `_Axis/CUSTOMIZATIONS.md` and an approval Log it names, and checking that the shipped files a Customization names exist). Its `--view needs|brief|due|prune` exits 3 before opening any record when the session's own Marker, or an `AXIS_ROLE` that differs from it, is not a role that gives them; `prune` is Main's alone. Its text is English; in another Working Language compose from `--format json`. Without Python the Agent composes the same by hand.
