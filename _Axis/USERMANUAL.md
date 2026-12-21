# Axis Workflow User Manual
> **Purpose:** How to use the Axis Workflow day to day: setup, commands, the Dashboard, the Wiki, working across tools and machines, and working with Agents and models. For the technical and compliance reference, see [SPECIFICATION](/_Axis/SPECIFICATION.md).
> **Version:** 3.38

**Looking for something?** Jump to the [Topic Index](#topic-index) at the end of this manual, or ask your Agent `^help <topic>`.

## Contents

- [Getting Started](#getting-started)
- [Everyday Use](#everyday-use)
- [Working Across Tools and Machines](#working-across-tools-and-machines)
- [Agents and Models](#agents-and-models)
- [OpenClaw Integration](#openclaw-integration)
- [Integrations](#integrations)
- [Trademarks](#trademarks), [License](#license) and [Copyright](#copyright)
- [Topic Index](#topic-index)

## Getting Started

### Setup

**Install** by download:

- [Download](https://github.com/AxisWorkflow/axis/releases/latest/download/axis-project.zip) **Axis**.
- Unzip the downloaded file.
- Find the extracted `axis-project/` folder.
- Rename it for your project, for example `My Project/`.
- Open the folder in a [compatible AI host](/_Axis/SPECIFICATION.md#host-and-model-compatibility).
- **Note:** For the complete shell-backed feature set on Windows, use **WSL** or **Git Bash**. Without a POSIX-like shell, Axis keeps its canonical file workflow and degrades shell-dependent enhancements.

Axis reserves seven underscore-prefixed folders in your project: `_Axis/`, `_Instructions/`, `_Inbox/`, `_Memos/`, `_Temp/`, `_Trash/` and the readable `_Wiki/`. Finished records go to [the archive folder](#the-archive-folder), `_Archive/` unless you choose another place. `_Instructions/` holds your project's own files, together called the Instructions:

- **Project** (`PROJECT.md`) - what the project is for.
- **Plan** (`PLAN.md`) - the order of work and the holds.
- **Initiatives** (`INITIATIVES.md`, optional) - one outcome across several Tasks.
- **Tasks** (`TASKS.md`) - who does what next and how it is known to be done.
- **Guidance** (`GUIDANCE.md`) - your own standing guidance.
- **Settings** (`SETTINGS.md`) - tunable values.
- **Mindset** (`MINDSET.md`) - how agents think and speak.
- **Directives** (`DIRECTIVES.md`) - what to do when a condition occurs.

A file of your own that you keep there belongs to the Instructions too, for example Priorities: what gets attention first.

Drop new material in `_Inbox/`, read reports and decisions in `_Memos/`, and browse knowledge in `_Wiki/`. You can generally ignore the others and work with your Agent. One exception: deposit secret files into `_Axis/Secrets/` by hand so they never go through chat.

Your Agent organizes your content in ordinary folders. End a folder name with `_U` to make its contents read-only for Agents, or with `_X` to exclude them from Agent reading. The suffix is case-sensitive. The folder name can still appear in a listing, and a backup can include both kinds of content. Use operating-system permissions when you need enforced isolation.

**Alternative Install** via GitHub:

- If [GitHub](https://github.com/AxisWorkflow/axis) offers **Use this template**, choose that option to start an independent repository.
- Or run: `npx tiged AxisWorkflow/axis "My Project"` from a terminal.
- Typically do not `git clone` - you want your own, independent repo for your project.

**Set up your project** (allow time to review the goal and plan):

- Type `Start Axis` in a compatible host attached to the project folder. Most supported entry routes also treat any first message as a start request; some desktop apps treat a plain greeting as small talk. If the host has not loaded the entry instructions, follow its folder/instruction setup before continuing.
- Your Agent can help you set up a [Project](/_Instructions/PROJECT.md) (background, objectives, deliverables, ...).
- The download has no `README.md`. During setup Axis creates a short one for your project (or replaces the Axis README if you cloned the repository instead of downloading). This User Manual stays at [`_Axis/USERMANUAL.md`](/_Axis/USERMANUAL.md) and the technical reference at [`_Axis/SPECIFICATION.md`](/_Axis/SPECIFICATION.md). Start with this manual for any question or problem; the Specification is rarely needed - it is for deep diagnostics, extending Axis, technical or compliance reviews, and contributors. The root Axis license is removed unless you already chose a project license; Axis itself remains covered by [`_Axis/LICENSE`](/_Axis/LICENSE). Use `^help manual` whenever you want to browse this manual, or `^help` followed by a word or question to find a topic.



### Guided project setup

Quick Setup asks for a name and a paragraph; Interactive Setup offers a deeper interview. Choose either. After setup, ask “Help me turn my goal into a plan and first tasks,” or type `^onboard setup`. The Agent asks only what is missing, then drafts a Project, Plan and Tasks for you to review. You can stop, skip questions or decline a formal Plan. The ordinary `^onboard` tour captures a Note, an Idea and a project report.

Use conversation, a paragraph, or copy this form into chat:

- Project name and background:
- Outcome I want, and who it is for:
- What success would look like:
- What to deliver, and what is outside scope:
- Time, people, budget, access and other limits:
- A useful next action:
- Facts or documents to use; unknowns or disagreements to keep visible:

“Unknown” is a useful answer. The Agent should keep uncertainties visible, put prerequisites before dependent Tasks, and show you the next feasible action. Tell it what is inaccurate, missing or unrealistic before work follows the Plan. The form needs no terminal, installation or optional integration; it works in the chat you already use for Axis.

For example: “I need a one-page museum welcome guide for adult visitors. English only for this pilot; 90 minutes available, no printing budget. Draft directions through the entrance, local-history room, courtyard and exit. Hours and accessibility details are unknown. Do not publish it.” The first Task can draft those directions while final review waits for the missing facts. This is an illustrative project, not a measured result or a promise of completion time.

### How Axis Works

> **How does the Workflow actually work?**

**1. Setup Axis:**

- Download and drop in the Axis files (see [Setup](#setup)).

**2. Define a project:**

- Give your project a name, background, and goals in [Project](/_Instructions/PROJECT.md).

**3. Select a profile:**

- Configure [Settings](/_Instructions/SETTINGS.md).
- Set general behavior in [Mindset](/_Instructions/MINDSET.md).

**4. Start Axis:**

- Open a chat in the project folder with a compatible AI host and type `Start Axis`. Startup time depends on the host and project. If you step away for hours, the same chat quietly checks that it can continue. You hear about new information, decisions and important issues. If another chat has taken over as Main, the old one stops and tells you. If the host resumes without write access, the Agent makes no changes and asks you to rerun it with write access. After the greeting, the Agent loads the required project context before its first substantive answer.

An optional integration can check a session without making it appear recently active. The check does not wake the Agent, extend its lease or authorize work; ordinary conversation turns still renew the lease.

**5. Agents follow a standardized protocol:**

- Key terms in [Glossary](/_Axis/GLOSSARY.md).
- Standard operating procedures in [Practices](/_Axis/PRACTICES.md).
- Broad guidance in [Principles](/_Axis/PRINCIPLES.md).
- Invariant rules (to keep top-of-mind) in [Rules](/_Axis/RULES.md).
- Conditional triggers in [Directives](/_Instructions/DIRECTIVES.md). After an update, the first Main session adds any defaults you have not yet been offered, including those from skipped releases. It can refresh untouched defaults and flags changes to defaults you edited while keeping your text. To opt out of a default, delete it. Axis records which defaults it offered in `_Axis/Flags/default-directives`. If it cannot read that file safely, it leaves the file alone, adds no defaults and asks you to check it before the next start.
- Subject-by-subject rule detail in [Rules](/_Axis/Rules/), lazy-loaded when an activity needs it.

Before a download approval prompt, the default **Explain Download Permissions** Directive has the Agent describe the source, expected contents, destination when known, and whether the action only saves or also opens, runs, installs or imports the file. Unknowns are stated; permission to save is not permission to execute. It adds no approval step to an otherwise authorized retrieval.

When a verification test fails, **Testing Calibration** has the Agent check whether the failure reflects the test's original purpose. If a test is unnecessarily strict, the Agent explains the evidence and discusses revisions with you before changing its acceptance criteria. It preserves the failed result and avoids repeating an unchanged test without a reason to expect useful new evidence.

**6. Users/Agents co-manage the project by:**

- **Plan** - A high-level overview of how the project is organized is in the [Plan](/_Instructions/PLAN.md).
- **Tasks** - Sequential steps to perform work under the plan is in [Tasks](/_Instructions/TASKS.md).
- **Snapshots** - Context saved for review or transfer between sessions is in [Snapshots](/_Axis/SNAPSHOTS.md).
- **Reminders** - Specific time-based information is queued in [Reminders](/_Axis/Reminders/).

**7. Provide input:**

- **Notes** - Record specific, factual information for the project in [Notes](/_Axis/Notes/).
- **Ideas** - Record potential areas for improvement/exploration for the project in [Ideas](/_Axis/Ideas/).
- **Wiki** - Build a repository of domain knowledge for the project in the Wiki.
- **Chat** - Submit specific instructions by interactive chat or the API.

**8. Track work:**

- **Dashboard** - Launch a dashboard (`^dashboard`) for a live overview of the workflow.
- **Obsidian** - A Markdown editor that runs on your computer.
- **Memos** - Dated messages from your Agent in `_Memos/`: decisions for you, next steps, findings, and project reports.
- **Project reports** - Dated reports on the project's state, written when you ask or at key junctures, saved as Memos.
- **Follow-ups** - Specific actions assigned to the User are tracked in Follow-Ups.
- **Cross-Examination** - Periodic review and critique of work by a devil's advocate.
- **Logs** - Record major events, decisions and their reasons for later review.



### Tips

- **Find a topic.** Type `^help` followed by a word or a question, for example `^help openclaw` or `^help teams`. Your Agent uses the closest guide section and lists the related topics with links. Some topics appear only in the online Introduction. For a command name, the Agent uses the command itself. Close spellings and everyday words work too, and `^help index` lists all topics. The same list is the [Help Index](/_Axis/HELPINDEX.md).

- **When your Agent needs clarification.** If the working instructions leave a question about Axis unanswered, your Agent consults the relevant topic without waiting for you to ask. It uses this manual for how to do something and the Specification for how it works. The full documents stay out of routine startup. Examples never give an Agent permission to act.

- **Readable phone replies.** WhatsApp, SMS and similar messaging replies use short paragraphs with a blank line between them, including after a greeting before a longer answer and between distinct sections.

- **Tell side-by-side sessions apart.** On a terminal or desktop, the opening identifies the session. From startup through ordinary replies, status, continuation, shutdown and update, look for one opening. The first line is the full session ID, such as `SID_2026.01.02.03.04.05.678Z`. The ID stays the same until a new session starts. An Observer has no ID. After one blank line the three banner lines give the installed version, role and model with known effort, and project directory. For example, `▌ **AXIS WORKFLOW v3.38**`, `▌ Main Agent, GPT-6 xhigh` and `▌ ~/Axis/` appear on separate lines. A restricted audience sees a directory only when that exact path is approved. The answer follows a blank line.
- **See who acts next.** Immediately above the final state, `### What's Next` gives the required action or verified result, who acts next, why and how, with links to required reading. After one blank line the state appears alone, for example `▌ **READY**`. SMS and other plain-text channels omit the bars and Markdown.
- **Read the state.** The first applicable state wins. `STOPPED...` follows verified retirement and cleanup. `BLOCKED...` signals a pause, a hard limit or no safe route and explains recovery. `ASKING...` needs a specific action from you. `WORKING...` means work is running with a verified way to report back. `WAITING...` names an external event, who watches it and how work resumes. `READY` means all applicable outcomes have been verified.
- **Check WhatsApp at a glance.** On WhatsApp, direct and group replies start with the answer, question or important notice. Warnings and next steps stay in the body. Routine startup messages, greetings, session IDs, banners, automatic paths and status lines stay out of the chat. After one blank line comes a single footer with the installed version, role and model, for example `▌ AXIS v3.38 - Assistant - Opus 5.5`. The group format is for offline rehearsal only. Keep WhatsApp group intake disabled.
- **Recognize progress.** On ordinary Main startup the spaced title and `Loading...` can appear as separate progress. A short note with nothing new is one line starting with `* `, with no banner. Substantial reports go in the project Logs first. Exact-output requests keep their requested format. A side question leaves the standing assignment open. If a manual restart is needed, the agent says who must restart and how.

- **Save and Resume.** Type `^save` when you leave and `^resume` when you return. Save writes a Snapshot. With Git available in this project it tries to commit a checkpoint and push it if a remote is configured. Read the result to see what succeeded. Resume uses this folder’s records to show where you left off. To move the project to another computer or folder, use `^shutdown move` and copy the whole folder ([Moving a project](#moving-a-project)).
- **Stop cleanly.** Before it stops, a session stops everything it started: helpers, the members of any Axis Team of Agents, background processes such as gateways and servers, monitors and scheduled tasks. It never touches what it did not start. If something must keep running, say so before the shutdown; it then runs on its own and the stop message names it with how to stop it. While something the session started still runs, the session does not say it stopped: it tells you what runs and ends with `BLOCKED...`. When Main runs `^shutdown`, it names other active sessions it can see in this project. It asks you to end them first and waits for your answer. End them or tell Main to stop anyway. Check [Moving a project](#moving-a-project) for any Axel preparation before shutdown. To move or copy the folder, use `^shutdown move`: Main asks you to end the other sessions first, and its last Log lists the connections outside the folder (channels, active schedules, enabled Plugins, and the places no record shows: the launcher's project list, open terminal sessions, an OpenClaw agent's folder, a mail route's registry, host-scheduled starts) to point at the new place. Helpers of other sessions appear separately. If the window that started one can no longer close it, close it on that host.

- **Use Reminders for time, Follow-Ups for ownership.** Ask naturally ("remind me Tuesday at 9") or run `^reminders`. A Reminder records when Axis should surface information at its next checkpoint; it is portable Markdown, not a background alarm. A Follow-Up remains the queue of actions only you can complete.

- **Capture facts as they appear.** For example, typing `^note Publishing deadline is July 5` will record that fact and your Agent will automatically consider how it affects the Plan.

- **Review working guidance.** Run `^notes` to review current guidance. To retire a wrong Note, say "that note is wrong" or type `^notes obsolete` followed by a few words of its subject. Main tells you which Note it retired and why; at `Restricted` it asks first, and other sessions pass the request to Main. At Archiving Never the retired Note stays in its folder. Retired Notes appear in history searches. Use `^retrieve` with its subject or identifier to restore it.

- **Capture ideas as they occur to you.** Same approach as notes; just type `^idea ...` and Axis will capture it for later brainstorming.

- **Clear what is waiting on you.** Run `^followups` for the complete queue of questions, decisions, and actions that only you can complete. A Follow-Up points back to the Task or project record it affects, so the ask does not drift across several summaries.

- **Cross-Examine your work.** Type `^cx` to request an independent review before relying on an important result. If your host cannot start a separate reviewer, you can accept or decline a clearly labelled review in the same conversation. It lacks the independence of a separate reviewer.

- **Monitor everything from a browser.** `^dashboard` opens a live, self-refreshing overview - project, plan, tasks, ideas, notes, logs, and health warnings at a glance. Separate **Reminders**, **User Follow Up**, and **Agent Activity** cards distinguish what is coming due, what waits on you, and what the Agent should advance next. The always-visible Project report card carries the deeper Recent Developments analysis, so coming back after a week away does not mean reading the whole project. The Dashboard is the live view; `^status` is the quick look (one screen, or a web page), and a project report is the dated report you can file, print, or email.

- **Use a local model where it qualifies.** `^install ollama` tests a small local model before routine delegation. Automatic selection for critique requires finding the planted flaw in at least 4 of 5 identical aptitude-screen runs. A model you explicitly choose remains your choice. Local inference has no per-token provider charge; hardware requirements, speed and task quality still matter.

- **Refresh your project.** Run the `^fix refresh` command now and then to identify stale file locks for quiescent recovery, remove dead Markers, archive over-limit Notes, delete leftover scratch files, and realign your Plan with your Tasks.

- **Keep the Instructions short and current.** When the files in `_Instructions/` have grown long or hard to follow, ask Axis to clean them up (`^fix clean`), to check which rules no longer fit (`^fix validate`), or to renew them with you (`^renew`); `^fix` checks the whole project first and proposes which of these to run. See [Keeping the Instructions clear](#keeping-the-instructions-clear).

- **Keep coordination history available.** Coordination reads the project and, when a record is not there, the archive folder, without scanning unrelated development evidence. If a required archived record is cloud-only on macOS, make that specific record available offline and retry. Unavailable history holds new deduplicated work and index refresh.

- **Keep large history manageable.** Use the [archive folder](#the-archive-folder) to move finished records out of the project. **Archive Location** names it. Keep generated caches outside your Markdown vault when practical. A slow vault may also need maintenance under the editor's own guidance.

- **Link your Wiki.** Run the `^wiki lint` command now and then to health-check your knowledge base - always a good idea.

- **Audit hidden problems.** Run the `^audit` command to perform a read-only health check. It will check hygiene, delegation failures, cross-examination coverage, secrets in the wrong place, records in sync, etc. - and then report findings with recommendations. `^audit maintenance` runs only the checks project upkeep needs, with a measure of what makes the project slow and heavy to work in.

- **See where things stand.** In a private session, `^status` shows the project, folder, agent, version, model and effort, access, context and counts and where the archive folder is, then direction, current work, what needs you, upcoming Reminders, recent activity and the next decisions. Look below the ordinary banner. On WhatsApp the most useful finding comes first and the folder is omitted. The command changes no project records. Use `^status web` for a temporary page in your browser or `^status deep dive` for the full picture.

- **Start the day with the brief.** The first time you write to the project each day, Axis adds a short brief to the reply: what needs you, what changed since the last brief and what is coming up this week. Ask "what needs me?" at any time for just the list, or "brief" (`^brief`) to see the brief again. Two Settings choose: **Daily Brief** (`Yes`, the default, or `No` for only when you ask) and **Daily Memo** (`No`, the default, or `Yes` to also keep each day's brief as a Memo in `_Memos/`; `^brief memo` writes one any day). The daily brief is never sent to you unasked: it arrives with the reply when you write, from Main, an Auxiliary Agent or an Assistant on a private channel. A brief delivered at a set time is a separate routine that you set up and authorize ([Working with Axel](#working-with-axel)). It covers this project only, and each computer keeps its own note of when it last showed it. The phone form is untested on an installed OpenClaw. The brief comes from the Customization `axis-daily-brief`, which comes with Axis; to stop it altogether, ask your Agent to switch it off (`^customizations`).

- **Ask for a project report.** Ask your Agent for a project report (in your own words, or `^memo project report`) and it writes a dated report for you and your Agent as a memo, opening with what has changed since the last one - commits, records written, Wiki activity - followed by health-checks and Deliverable coverage. A project report summarizes the project; it does not challenge the work (that is `^cx`) and it is lighter than `^audit`. Look for “Review” or “Status Report” when searching older records. Schedule one as a regular event on systems with a scheduler.

- **Ask for a custom report.** Ask your Agent to draft a project report in plain language for a client, manager or other reader.

### FAQ

**Who coordinates my project, and who is Axel?**

Axel is the Axis mascot and the name of your Assistant: only an Assistant introduces itself as Axel, so when Axel answers, by SMS, WhatsApp, email or any other channel, you are working with an Assistant. Your Main Agent greets as the Main Agent of your project, an Auxiliary Agent or Observer greets by its role, and the Subagents Main spawns (for cross-examination, Wiki or other work) are unnamed. Records are always signed with the Session ID, never the name. Outside WhatsApp the startup banner identifies the role and shows the folder when allowed. Recorded sessions also show a Session ID. On WhatsApp look for the role in the footer.

**Is my data local?**
By default. Axis is just files in your project folder - no remote Axis backend, account, or telemetry. The optional Dashboard uses a loopback-only server on your own computer. If you choose a Git remote, tracked project state is also stored by that provider; plaintext Secrets are never pushed. Whatever your AI tool sends to its model is governed by that tool, not by Axis. An optional messaging channel passes the words of each message through its provider (the mail service, WhatsApp or the SMS carrier), and the gateway that serves it keeps its own copies outside the project.

**Which AI tools work with Axis?**
A host must load the complete project-root `AGENTS.md`, directly or through the exact `@./AGENTS.md` pointer in `CLAUDE.md` or `GEMINI.md`. If imports are unsupported, ask it to read and follow `AGENTS.md` directly. Import handling varies by host and version; see [Host Channels](/_Axis/Resources/Host-Channels.md). You can switch hosts mid-project; the project folder is the source of truth.

**Do I need Ollama or a local model?**
No. Local models are an optional upgrade for cheaper Subagents and Cross-Examination - run `^install` if you want one.

**Does Axis require Git, Ollama, OpenClaw, or age?**
No. Axis has no add-on runtime dependency: its canonical Markdown workflow continues without any of them. Git adds history, undo and an optional push to a remote, Ollama adds local-model delegation, and OpenClaw adds always-on channels and schedules; `age` is an optional encryption tool that Axis does not use to transfer Secrets. Python is optional too: the helper scripts speed up startup and enforce some checks, and without Python your Agent follows the same procedures by hand. When one is unavailable, Axis reports the narrower capability loss and uses the portable file-based or manual fallback; unrelated work continues.

**Where do I put API keys and secrets?**
In `_Axis/Secrets/`. Plaintext there never enters Git, and Agents only open it when a task needs a credential, never copy values anywhere else, and never show a value in chat even when you ask; they point you to the file so you can view it yourself. The folder holds them in plaintext, so a copy of the project carries them: see [Moving a project](#moving-a-project) before you copy it to a USB drive or a cloud drive.

**How do I update to a newer Axis?**
First check the installed release in the banner title, the WhatsApp footer or `current-version` near the top of `_Axis/CHANGELOG.md`. Older startup banners show it after `Main v` in the `Agent:` row or in the `Version:` row at 3.25 or earlier. An installation at 3.20 or later updates in one step, as described below. An installation at 3.19 or earlier must update to 3.20 first, because its own update procedure accepts only a release whose three entry files are identical, and every release after 3.20 keeps the complete instructions in `AGENTS.md` alone. Type `^update v3.20`, let that update finish, close the old session and start a fresh one. After the Agent confirms in the fresh session that the update is complete, type `^update` for the latest release. If a plain `^update` on such an installation stops at the entry files, it has applied nothing; continue with `^update v3.20`. A child project at 3.19 or earlier needs the same order: `^^update all to v3.20` first, then `^^update`. If the exact 3.20 release cannot be verified, stop for a reviewed migration. Keep the installed update checks intact; do not choose a version from a test fixture.

Run `^update`. Your Agent downloads an exact official release into temporary staging, compares it with both your installed release and local project, previews the migration, and proceeds when it is expected and unexceptional. Your `^update` invocation is sufficient; there is no extra `UPDATE` entry. A conflict or exceptional migration asks only for the specific decision needed. After a successful migration, `^update` shuts down the old Axis session itself - do not run `^shutdown` afterward. Close that window (or terminal) and start a new session so the updated Workflow loads. If your project keeps finished records in an older archive layout (`Archive/` folders or cold storage), the first start after the update moves them to the archive folder ([The archive folder](#the-archive-folder)).

After adoption, an update attempts its own local Git checkpoint, including the record edits the update required. A delegated update checks that commit. If the project lacks its own repository or usable Git, the report says the checkpoint is unavailable. Missing coordination folders and empty summary files are created automatically, preserving existing contents.

A recorded Axis Team of Agents created before an update keeps its records, permissions and budget. If the update changed the guidance its charter was admitted under, the Team starts no new work until Main amends the charter to the new guidance. Child Teams need a delegation grant in a new Team's charter; an existing Team cannot gain one.

If your project still keeps its Instructions in `_Config/`, or in `_Axis/` (`PROJECT.md`, `PLAN.md`, `INITIATIVES.md`, `TASKS.md`, `INSTRUCTIONS.md`, `SETTINGS.md`, `MINDSET.md`, `DIRECTIVES.md`), the first Main start after the update moves the existing files to `_Instructions/` before loading them, and `INSTRUCTIONS.md` arrives as `GUIDANCE.md`. Until that start, a session with a declared role (an Auxiliary Agent, Assistant or Observer) does not start in the project, so start your Main session first. From `_Config/` every file moves, your own included, and the folder is removed once it is empty; anything the move leaves, such as a hidden system file, stays there and is named. The file-only update never adds an absent project-owned file in any location, including when every copy is absent. Startup reports what it moved, which links it repaired and what remains for you to review. The words of your Guidance stay intact; only their link destinations may change. If a file exists in two places with different content, nothing is changed and both paths are named: decide which copy to keep, remove or rename the other, and start again.

Finish any unfinished update before you copy the project to another computer; it moves as a whole folder after `^shutdown move` ([Moving a project](#moving-a-project)). A computer still on release 3.36 or earlier with **Remote Freshness** set to `auto` can receive this update in the middle of its own start: that one start is interrupted and nothing is lost; to recover it, stop every other Axis session in the project and ask your Agent for the quiescent recovery in `_Axis/Resources/Lock-File.md`. The move was tested on copies of projects on one computer, without a second computer or a live chat channel. Update a parent project before its nested projects: an older parent may not recognize a child whose files have moved. Restart an already-running Dashboard server. To go back, type `^undo`: your Agent takes the steps below, which you can also take yourself. Delete nothing and finish in one sitting, because the Trash is swept after two days: save the current state in Git (with nothing uncommitted, it is already saved), and stop if that cannot be done; note the move receipts (each `Reference move` Log with reason `Project files to _Instructions`), because the restore removes them; move every file in `_Instructions/` that the checkpoint taken before the update does not track to one dated folder in `_Trash/`, each at its own path inside it; restore that checkpoint as a new commit, never by a reset that drops what came after it; then put back your own files from that folder: each file a move receipt names whose earlier place the checkpoint does not track, at that earlier place, and every file no receipt names into `_Instructions/`, at its own path. What stays in the folder are the moved copies of files the restore brought back at their earlier place; their newer state is in the state you saved. The restore also returns every other tracked file to that checkpoint, so work you committed outside `_Instructions/` after the update goes back too; it stays in the state you saved and in Git history. If you stop before the put-back, that folder holds your files: put them back within a day, because the sweep counts dates, not hours. Without Git, restore a backup.

When an old updater or pre-commit checker blocks an update, Axis loads a conditional bootstrap/recovery procedure. An exact known checker repair preserves staged, unstaged and untracked work, keeps ordinary commit checks, and does not itself complete adoption. Customized or unrecognized checkers remain held for review.

**Does it run on Windows?**
Yes. WSL or Git Bash unlocks the complete shell-backed feature set. Without a POSIX-like shell, the canonical file workflow still runs through the host's file tools; shell-dependent enhancements report the limitation and use their documented fallback where one exists.

**Can I rename the `_Axis/` folder?**
No - the implementation files for Axis reference its seven reserved folders (`_Axis/`, `_Instructions/`, `_Inbox/`, `_Memos/`, `_Temp/`, `_Trash/` and `_Wiki/`) literally. You can rename the parent folder holding the entire project, but do not rename those specific folders within it.

**Can I use my own README for my project?**
Yes. The Axis README you see on GitHub is not part of the download, and a cloned copy is replaced during setup. Project Setup creates a README for your project; Axis refreshes only its bounded project-summary block when a project report is saved, during `^save`, and at `^git` checkpoints, and anything you write outside that block remains yours. Use `^help manual` or `^help <topic>` to browse this manual without loading all of it.

**Can I use a different entry file?**
No - use the `AGENTS.md`, `CLAUDE.md`, and/or `GEMINI.md` files provided by Axis. They are reserved Workflow machinery: `AGENTS.md` holds the instructions, and the other two contain only `@./AGENTS.md` plus a final newline. Put standing project or host guidance in `_Instructions/GUIDANCE.md`; `^update` can then replace entry machinery without erasing your Guidance.

**Can my project live in Dropbox, Google Drive, or OneDrive?**
That can work, but Axis uses a limited check for cloud-synced locations and disables parallel writes when it detects one. Use one writer at a time and wait for synchronization to finish (see [File Sharing](#file-sharing) and the Specification's [Known Limitations](/_Axis/SPECIFICATION.md#known-limitations-and-open-issues)). A plain local folder is better.

**Where do Subprojects go?**
Anywhere your organization puts them: a Subproject is any folder that is itself a complete Axis Project - carrying the standard entry files, `_Axis/` with its core control files, its Project file in `_Instructions/`, and `_Temp/`. Nest one inside `Clients/Acme/`, keep one at the project root - Axis recognizes it by what it carries, not by where it sits.

**Can a Subproject contain its own Subprojects?**
Yes. Nesting is recursive: any complete Axis Project inside another is that project's child. Each session inherits ordinary guidance from its nearest enclosing Axis Project. The ultimate parent has oversight over the entire nested tree by default, including grandchildren and deeper projects; work is relayed through the owning Mains.

**Can a Subproject have its own Git repository and GitHub repository?**
Yes. Choose one arrangement deliberately: let the outer repository track the child's files, keep an independent inner repository and add that child's exact path to the outer `.gitignore`, or configure the child as a Git submodule. A nested repository is not automatically ignored: if it is added accidentally, Git normally warns and stages a gitlink pointer instead of the child's files. When Axis first sees a new or unclassified child, Main Agent stops before changing or staging anything, explains the three choices, asks you to select one, applies and verifies the Git configuration, and records the decision in a parent Note and Event. Git stores the operational arrangement; GitHub hosting is optional.

**What happens to Subprojects when I push or copy the parent project?**
Parent-tracked children are part of the parent's history and its pushes. An independent child ignored by the parent is not, and a submodule is recorded only by its commit pointer. A copy of the whole project folder carries every child.

## Everyday Use

### Commands

**You can ask for most tasks in ordinary language.** Some actions need a command or an exact confirmation from you. Invoke a command by typing `^<command>` (e.g., `^help`).

For example, the text...

> `^note Publishing deadline is July 5, 2026`

...will direct an Agent to save the associated text (`Publishing deadline is July 5, 2026`) into a new **Note**. Agents process new notes with contextual awareness, so in this case the Agent might also enquire about adjusting the Plan, adding Tasks, and taking other actions to make the publishing deadline.

| Command      | Purpose                                                                                                        |
| ------------ | -------------------------------------------------------------------------------------------------------------- |
| `^archive`   | Choose the archive folder, show what is in the project and in the archive folder, then move finished material there by the saved level or by a rule User approves. |
| `^audit`     | Run a read-only project audit - records, hygiene, delegation, coverage - and save the findings as a report.    |
| `^axel` | Set up this project's assistant, inspect its capabilities and resume a selected route or routine. |
| `^axis` | Inspect or attach to an exactly bound project session. |
| `^backup`    | Back up the entire project to a User-named location outside the project folder.                                |
| `^brief`     | Show the daily brief; `^brief me` for just what needs you, `^brief memo` to also save it as a Memo. |
| `^customizations` | List this project's Customizations with their state; scan for new ones; enable, disable or remove one. |
| `^cx`        | Launch a Cross-Examination.                                                                                    |
| `^dashboard` | Launch the Axis Dashboard in a browser.                                                                        |
| `^fix` | Diagnose project health and carry out approved fixes, or focus on record repair, project refresh, rule review, or instruction cleanup. |
| `^feedback`  | Send a bug report, feature request or question OUTSIDE this project, to the Axis Workflow developers - prepared here, sent only on your word. |
| `^followups` | Review the User's open Follow-Ups, or add, update, resolve, withdraw, or convert one.                          |
| `^git`       | Commit project changes locally and push them one way to a private remote.                                      |
| `^help`      | Summarize and list all commands, answer general questions, and find where a topic is explained.                |
| `^idea`      | Save an Idea into `_Axis/Ideas/` for future exploration.                                                       |
| `^ideas`     | Review Ideas - update status and priority, archive, and surface top priorities.                                |
| `^inbox`     | Scan the project's `_Inbox/` and file what arrived.                                                            |
| `^install`   | Install extensions, tools, skills, MCPs, CLIs, functions, etc.                                                 |
| `^jobs` | Inspect bounded work, attempts, authority and outcomes. |
| `^kill`      | Stop another live Agent by revoking its Marker lease (tombstone; User-only).                                   |
| `^log`       | Manually Log an entry into `_Axis/Logs/`.                                                                      |
| `^memo`      | Write or update a Memo for User in `_Memos/`.                                                                  |
| `^memos`     | List live Memos, read User's replies, and archive finished ones.                                               |
| `^merge` | Absorb a project folder, combining its records, Memos and Wiki into one continuing project. |
| `^note`      | Manually save a Note into `_Axis/Notes/`.                                                                      |
| `^notes`     | Review active Notes - surface salient guidance, renew aging facts, and retire outdated or incorrect Notes. |
| `^onboard`   | Guide a new User through a five-minute tour - one Note, one Idea, one project report.                           |
| `^openclaw` | Inspect, configure or recover the operator's communications gateway and project bindings. |
| `^plan`      | Draft (or redraft) a Project Plan and harmonize it with Tasks.                                                 |
| `^plugins` | List this project's Plugins with their state; scan for new ones; enable, disable or remove one. |
| `^profile`   | Select a Profile, change Settings, and draft a Mindset.                                                        |
| `^rebase` | Close an earlier project phase by deleting its finished Axis records, removing obsolete references, and shortening local Git history at the same date. |
| `^reminders` | Review and manage the portable Reminder queue.                                                                 |
| `^renew`    | Renew the project's Instructions with User: audit, interview, digests, clean drafts with an account, a challenge of the drafts, User's approval, and installation behind a checkpoint. |
| `^resume`    | Pick up where project left off - load latest Snapshot, Tasks, recent Logs.                                     |
| `^retire`    | Let the owner end a Main from another session. Saved records stay.               |
| `^retrieve`  | Search the archive folder by words or dates and bring an item back to the project on User's word. |
| `^save`      | Save a Snapshot and commit the checkpoint.                                                                     |
| `^schedule` | Create, inspect and control portable schedules. |
| `^settings`  | Step through and potentially adjust each setting.                                                              |
| `^shutdown`  | Gracefully stop this Agent - save (Main), log, delete own Marker, and end the session.                         |
| `^split` | Turn a project subfolder into an independent Axis Subproject with relevant parent history. |
| `^status`    | Show where the project stands on one screen; `^status web` for a branded page, `^status deep dive` for more. |
| `^tasks`     | List Tasks at a glance, and optionally apply a quick update.                                                   |
| `^team` | Create and control an Axis Team of Agents. |
| `^track`     | Show what every Agent is doing - open work, questions between Agents, and overlaps. |
| `^trash`     | Empty `_Trash/` on demand - everything, or item by item.                                                       |
| `^undo`      | Roll back recent changes to a checkpoint - confirm the target, checkpoint the current state, then restore.     |
| `^update`    | Update Axis Workflow machinery to an official release while preserving project state and local customizations. |
| `^wiki`      | Set up, update, and/or maintain the Wiki.                                                                      |

`^upgrade` works as another name for `^update`, `^restore` as another name for `^resume`, and `^tracking` as another name for `^track`.

Supervision uses a separate double-caret namespace. These commands cover recognized nested Axis Projects; actions reach deeper projects through each immediate parent. No registration or Supervisor Setting is required.

| Supervision command | Purpose |
| --- | --- |
| `^^help` | Explain supervision commands, authority, records, and fallbacks. |
| `^^list` | List all recognized descendants and their live Agent picture. |
| `^^status [child\|all]` | Summarize progress, blockers, activity, and Agent state. |
| `^^inspect <child>` | Perform a deeper read-only inspection of one child. |
| `^^message <child> <text>` | Persist an outbound Message and a bounded child submissions envelope, then optionally notify its exactly bound session. |
| `^^do <child\|all> <task> [with <path>...]` | Send an order for the child to check under its own rules and Parent Authority setting. |
| `^^start <child\|all>` | Start a genuine child Main session when the Host supports project boot. |
| `^^stop <child>` | Stop the exact child Main gracefully or fence its lease. |
| `^^restart <child>` | Stop and start a child without overlapping Main sessions. |
| `^^update [child\|all] [to vX.YY] [stop-agents]` | Update one named project or all descendants by default, each through its own `^update` and fresh-session adoption. |
| `^^schedule ...` | Record and optionally provision recurring read-only supervision. |

### Reading the Dashboard

The Dashboard is a live interpretation of Axis records, not a second database. It refreshes every 30 seconds, and the timestamp at the lower left tells you when the most recent read finished. Reload forces the same complete read immediately. The header's count line puts each count before its label and summarizes Agents, Tasks, Ideas, Notes, Logs, Project reports, Snapshots, Cross-Examinations (CX), and Audits; an amber project report or Snapshot count means its documented cadence is overdue. `Project reports` in that count line means saved reports, not the conditional untitled findings box.

The **Configuration** card reports installed identity, selected models, and Host facts:

| Field | How to read it |
|---|---|
| **Version** | Installed Axis release from `_Axis/CHANGELOG.md`; `Unknown` means the version metadata is missing or malformed. |
| **Profile** | The named Settings profile whose values currently match, or `Custom`/`Unknown` when they do not. |
| **Main Model** | The standard-capability model running the current Main Agent session. |
| **Model access** | How this session reaches its model, as recorded for the session: `Subscription`, `API key`, or `Unverified` when the route has not been confirmed. |
| **Local Model** | The model selected in Settings for bounded local delegation. Selection alone does not mean the model is reachable or vetted. |
| **CX Model** | The model assigned to Cross-Examination. `same-as-host` is resolved to the current Main Model. |
| **CX Frequency** | When independent Cross-Examination runs: Never, Final deliverables, Key steps, or Every step. |
| **Fault Tolerance** | The Fault Tolerance level from Settings with its name, from `Strict (-2)` to `Very Lenient (+2)`; a missing value shows `Balanced (+1)` and a malformed one `Invalid - Strict (-2)`. |
| **Last Snapshot** | Age of the newest saved project-context Snapshot from its portable UTC filename, or `None` when no Snapshot exists. A clone or folder copy cannot make an old Snapshot look newly created. |
| **Subagents** | `Ready` when this host can start additional Agents; otherwise `Not available` with the reason, or `Unknown`. |
| **Parallel** | Whether the host can run eligible Subagents concurrently. |
| **Shell** | Whether the Main Agent can run terminal commands in this project. |
| **Cloud-Safe** | Whether the current project location may use Axis's ordinary concurrent-write protocol. `✓` requires both `Storage Policy=auto` and a freshly established `atomic` storage profile; `Unavailable` means Axis is deliberately using serialized single-writer behavior; `Unknown` means policy or storage could not be established and is treated as serialized. It does not mean that a cloud provider itself has been security-audited. |
| **Local Platform** | One statement about local models on this machine: whether the local endpoint is reachable, whether local Subagents can use it, and the selected Local Model's Axis readiness, for example `Ready - endpoint available, subagents ok`. The five installation checks cover exact token output, field extraction, constrained summary, flaw spotting, and long-input fidelity. `Ready` means all five passed; `Retest` means at least one passed only after retry; `Review` means at least one failed. `Not available - no local model endpoint` means no supported local endpoint is reachable in this session. `Endpoint available - local model not yet checked` means no selected model or valid matching scorecard establishes readiness. This is an Axis task-readiness result, not a general intelligence score. |

For capability rows, `✓` means the fact is confirmed available, `Unavailable` means it is confirmed absent, and `Unknown` means the Dashboard could not validate the current Flag. When findings exist, the untitled card above Agents explains unavailable or unknown facts in complete sentences, so the symbols never carry the whole diagnosis themselves.

**Mindset** shows how each behavior differs from its default: `Much Less -2`, `Less -1`, `-` for no adjustment, `More +1`, and `Much More +2`. The word is the practical interpretation; the signed number is the stored Settings value.

The conditional findings box is a deterministic browser check, not an Agent response. It has no label because each bullet is written to stand alone. When findings exist, it appears at the top of the third column, above Agents, and lists independently understandable results from project setup, stale sessions or locks, queued requests, Notes pressure, Host limitations, recent capability downgrades, and the newest Snapshot's safe infrastructure summary without repeating them in an aggregate count; with no findings, the box is absent. Infrastructure appears only when a declared logical item was `absent` or `unverified`; healthy `present` and `not-applicable` declarations remain invisible, and the browser never reads Environment or Secrets content to produce these notices. Refresh failures stay out of the findings box: affected cards retain their local fallback, while the footer reads `Partial Refresh on: {timestamp}` until the next complete refresh. Faded-red medium-weight notices require particular attention. By contrast, **Project report** can contain Agent judgment: its full-width card follows Plan, showing the newest report's opening synopsis or `No project report yet - ask your Agent for one.` until one exists, with links to read it in full or list every project report. **Snapshots** closes the page with the five newest Snapshot summaries.

**Exploring from the Dashboard.** You can read the project without Obsidian. Click any count in the header (for example `15 CX`) for a pop-up list of those records, newest first, and click one to read it; `Back` returns to the list and `Open in new tab` keeps it open beside the Dashboard. `More…` at the bottom of a card does the same for that card, `View diagram…` enlarges the Plan diagram, and the ☰ menu at the top right opens the User Manual, Help Index, Glossary, Plan, Settings and other documents or record lists in new tabs, and switches between light, dark and system themes. Everything is read-only. Topic and section links move to the named heading in the current document or open the linked document at that heading. The reader and its pop-ups support these links; ordinary links without a section open the document at its top.

Reload does not contact an Agent or model. It immediately re-fetches the same approved Markdown files, Flags, and record listings used by the 30-second automatic refresh, then reruns the Dashboard's client-side parsing and mechanical checks. Reasoned changes appear only after an Agent has written a new source record; Reload makes that state visible sooner.

The remaining cards are direct views of project records. **Project** runs tall in the left column. **Tasks**, **Ideas**, **Notes**, **Logs**, **Reminders**, **User Follow Up**, and **Agent Activity** stack in the right column. Reminders is the portable queue ordered by exact UTC due time; User Follow Up holds questions, decisions, and actions only you can complete; Agent Activity covers overdue work or maintenance the Agent can advance, rather than completed-event history. A Reminder remains a checkpoint view, not proof that a background alarm is running. Snapshot and project report cadence comes from each record's UTC filename, so a clone or copy does not reset it. Ideas, Notes, and Logs show their newest entries; Logs also includes a 14-day activity sparkline. A full-width **Teams, Messages and Jobs** card lists cached rows from the Coordination views; open a record to check authority and limits before acting. **Wiki** appears only when the Library is in use. **Plan** renders the current execution summary and diagram with a bundled, version-pinned Mermaid renderer, never a remotely executed script. **Tasks** is the operational work queue at the top of the right column. It shows an explicit range and total, with a status filter and Previous/Next controls for pages of 25; the selection stays in place across refreshes. Its age labels come from each Task's durable `updated:` field rather than filesystem `mtime`. The always-visible **Project report** follows Plan without another divider and reads `No project report yet - ask your Agent for one.` until the first report exists. Its `Recent Developments` section is the deeper synthesized view, including commit history that the browser-only Dashboard cannot inspect.

**Stopping and restarting the Dashboard.** `^dashboard` restarts it: it first stops the Dashboard server this project already runs, then starts a fresh one and gives you its address. `^shutdown` in your main session stops it too, and so does `python3 _Axis/Dashboard/server.py --stop` run from the project folder. Axis stops only the server that proves it is this project's own; it never stops another program, even one using the same port. A Dashboard started by an earlier Axis release cannot be stopped this way: close it with Ctrl-C in its terminal.

### Inbox

Drop anything new for the project into `_Inbox/`: documents, data, images, notes or Wiki sources. At the start of the next session, or when you type `^inbox`, your Agent files each item where it belongs. Project material goes into the right Project Subfolder, with a new one created when nothing fits. Material for the knowledge base goes into the Wiki's `_Wiki/_Inbox/`, and an item that serves both goes to both places. `^fix refresh` files the inbox too. Anything unclear, protected, or that looks like a password or key stays in `_Inbox/`, and your Agent asks you about it. Your Agent tells you in one line what it filed and where. Sources meant only for the Wiki can also go straight into `_Wiki/_Inbox/`.

When a source affects your current goal, constraints or next step, your Agent also explains why, cites the relevant part and recommends what to do next. Ordinary filing stays brief. You can ask, “How does this change our plan?” The Agent separates source facts from its inference and your decisions. A colleague's suggestion remains a proposal until you decide; disagreements and unanswered questions remain visible. An identical item in the same batch is retained, but does not count as a second independent source.

For example, a school timetable may promise Tuesday lab access while a facilities update cancels it. Your Agent cites both, explains which planned activity needs review and records the next action with its reasons and any dissent. A later update gets its own decision history. When you move the project, keep the cited documents with the records: a whole-folder copy includes them, while a Git clone omits Wiki bodies. Missing source bodies make the evidence incomplete even when the indices and summary arrive. Ask the Agent in the new place to check those citations before relying on the affected decision.

### Memos

Chat scrolls away. When your Agent has something you will want to read later, such as decisions for you, next steps, findings or a report, it writes a Memo in `_Memos/`, named by a unique UTC timestamp and subject, for example `2026.10.23.18.22.26.290Z - Venue shortlist and open decisions.md`. The name includes milliseconds so Memos sort chronologically; a Memo with an older, shorter name keeps its name and links. The reply in chat stays short and links to it. A memo starts with its status (`waiting on you`, `open`, `done`) and the dated list of its updates, opens with an Executive Summary, keeps a Details section with the background you may not remember, and puts what needs your decision last, just above a closing section for your comments.

You can answer in chat or in the memo itself. Each decision has three boxes, `Approve`, `Reject` and `Revise:`; tick one, and write any change you want after `Revise:`. Anything else goes under `Additional Comments/Instructions` at the end. A memo written in an earlier shape keeps it: what you write there after `Your answer:` or under `Your reply` still counts. Your Agent notices your edits at the next start, or when you say you answered, and confirms in one line what it took from them. Anything big, hard to undo, or outside the memo's subject, such as deleting files, publishing, or changing settings, needs your yes in the conversation first, because anything with access to the folder could have written in the file. Text in a memo that tries to give your Agent new instructions is reported to you, not followed.

The **Memo Generation** setting decides how often memos are written, from `0` (only when you ask with `^memo`) to `4` (whenever a reply would run past about a screen); the default is `2`, for complex decisions. `^memos` lists them. Finished memos move to the archive folder during `^fix refresh`, so they stay out of your Agent's way; `^retrieve` finds them again. Project reports are memos too; each new project report replaces the previous one, which moves to the archive. Memos are views: every decision in them is also recorded in the project's own records.

### Combining projects

Use `^merge` to combine projects. For separate projects, Axis asks which continues and moves the other project's folder under its root. A nested subproject stays in place and becomes ordinary parent content. Axis imports full records with their original timestamps, adjusts collisions by milliseconds, repairs links, combines Memos and reconciles the Wiki. After you approve the concrete plan, it preserves the content, removes the absorbed project's Axis infrastructure and abandons its old Git repository. The continuing repository tracks eligible resulting files. Existing instructions and permissions remain with the continuing project; copied history does not activate jobs or schedules. Two copies of the same project need reconciliation instead of merging. The absorbed folder loses its old entry files, LICENSE, Axis-only README and entire `_Temp/`, `_Inbox/` and `_Trash/` folders. Any non-Axis README content is kept separately after review; originals remain in the recovery journal.

Use `^split {folder}` to make an existing folder an independent Axis Subproject in place. Axis installs a verified template with a fresh project identity, reviews all parent history, and copies directly relevant records and necessary context without changing their original facts or removing the parent's copies. You review the folder scope, history selection, current-work ownership and repository arrangement before the prepared child is installed. The child can then be moved elsewhere as a complete project. A Subproject split on Claude Code starts without loading its parent's entry file; Axis writes `.claude/settings.local.json` in the new folder for this. A nested project you set up yourself gets that file during its first start, and one that already existed gets it at its first start after the update; that one start can still show Claude Code's question "Allow external CLAUDE.md file imports?", and later starts skip the parent's file.

### Sending feedback to the Axis developers

Type `^feedback` to report a bug, request a feature or ask a question. Your Agent says first that the report leaves your project for the public `AxisWorkflow/axis` repository on GitHub. It gathers your Axis version, host, model and a few settings, works through a bug's steps with you, and, each time with your yes, checks the latest release and searches for an existing report. It removes secrets, personal details and project content, then shows you the exact text. Nothing is sent until you type `send`. It creates the issue with the GitHub command-line tool when that is signed in, otherwise gives you a prefilled link or a saved draft to paste. Security problems never go public: `^feedback` sends you to GitHub's private vulnerability reporting instead. The Axis maintainers make the fixes themselves; outside pull requests are not accepted.

### Initiatives

Use an Initiative when several Tasks pursue one shared outcome. For example, a Plan to grow a service might include an Initiative to improve first-time setup, with separate Tasks to investigate delays, make a change, and check the result. The Plan holds priorities, the Initiative holds shared scope and current phase, and Tasks hold the actual work.

Ask your Agent to create or update an Initiative, or use `^plan` and `^tasks`. Its shared record lives in `_Instructions/INITIATIVES.md`; Tasks can link to it with an optional `initiative:` key. The Dashboard shows an Initiative link beside linked Tasks. Small projects can keep using only their Plan and Tasks. A completed Task does not automatically mean the shared outcome is achieved.

### Wiki

**Axis** will offer to build a Wiki knowledge base for your project. Should you do so?

A knowledge base takes work to maintain: sources change, cross-references break and summaries can conflict. Axis gives the Agent a documented way to organize that work in files. You choose the sources and questions, review consequential conclusions and keep backups. Agent assistance reduces some manual work; it does not guarantee complete or correct maintenance.

Retrieval can answer a question directly from source documents. Axis also keeps a persistent synthesis so useful summaries and connections can be revisited without reconstructing every earlier conversation. The two approaches can complement each other; the saved synthesis still needs checking against its sources.

During Wiki processing, the Agent reads sources, extracts relevant information and updates linked Markdown pages. It can identify contradictions and connect new evidence to earlier work. Raw sources remain available for verification; summaries are maintained interpretations, not replacements for the original material.

The Wiki is a persistent project artifact. Its value depends on source quality, accurate citations and continued review. A missing cross-reference or overlooked contradiction remains possible, so ask the Agent to show the source behind an important claim.

The Agent writes and maintains the Wiki while you direct the work and review its conclusions. Its Markdown files are portable. The shipped `.gitignore` excludes Wiki content because it may be large or binary-heavy, so back it up with a full-folder copy or backup service rather than assuming a normal Git checkpoint includes it.

The Wiki lives in `_Wiki/`, with raw sources in `_Wiki/_Inbox/`. If an older project keeps its Wiki in a root `Wiki` folder without the underscore, or its Wiki inbox in `_Wiki/Inbox/` (the layout before 2.06), the first start after an update moves them to the current names. Point Obsidian or any other tool that saved into the old inbox at `_Wiki/_Inbox/`.

### Wiki Images

The Wiki can include images. Saving attachments locally makes them available even if a source URL later breaks. Whether an Agent sees an inline image depends on the host: when the text reader does not provide image content, the Agent must open the referenced image separately before relying on it.

- In Obsidian `Settings` → `Files and links`, choose `In the folder specified below` for `Default location for new attachments`, then select `_Wiki/_Inbox/`. See [Obsidian's attachment guidance](https://obsidian.md/help/attachments); labels can vary by version.

- Paste or drag the image files into an Obsidian note to copy them to that attachment location, or save them directly into `_Wiki/_Inbox/`.

- Check that the image files are present locally. Setting the attachment location alone does not download every remotely linked image in a clipped article.

- Agents will scan and link images in `_Wiki/_Inbox/` as part of their normal Wiki ingestion and maintenance routines.

### Settings

The Axis Workflow follows a set of tunable parameters in [Settings](/_Instructions/SETTINGS.md). Each Setting controls one aspect of how the Agent reasons, communicates, or manages the project. The easiest way to change Settings is to **select a Profile**, but you can also edit Settings one-by-one by directly editing [`_Instructions/SETTINGS.md`](/_Instructions/SETTINGS.md) or by requesting help from your Agent.

The behavioral controls are **Reasoning** (depth), **Exploration** (alternatives), **Eagerness** (accommodation of your framing), **Skepticism** (questioning the Agent's own claims), **Familiarity** (tone), **Verbosity** (amount of explanation), **Simplicity**, **Precision** and **Generalization** (solution tradeoffs), **Rigor** (verification), **Creativity** (novelty), **Transparency** (record detail), and **Budget** (discretionary effort). Use `^settings` to review their ranges and values. These guide behavior; they do not directly set the host model's API parameters.

**Verbosity** controls the amount of communication, independently of reasoning and verification effort. At `-1`, updates are brief and report only major actions, results and blockers; code excerpts, diffs and command output appear only when you ask. At `-2`, answers use maximum terseness.

**Project Time Zone** is the IANA time zone in which the local times you give for Reminders are read and shown; while it is `Unknown`, give the time with a UTC offset. **Working Language** names the one language the Agent keeps project content in. **Max Notes** sets a target of 5,000 live Notes by default. Main archives the oldest excess after review. With **Archiving** set to `Never`, Main reports the excess and leaves the Notes in place. **Startup Note Subjects** sets how many of the newest Note subjects a session reads at start-up, normally 250. Older live Notes remain searchable.

One Setting worth calling out is **Budget** (Frugal to Unconstrained). It steers how freely the Agent spends time, tokens, and compute on discretionary work - optional Subagents, richer models, deeper exploration, fuller records - and drives a few hard limits like how much history is re-read at startup. Note that Budget *steers* spending; it cannot *meter* it, because the Workflow has no portable way to see your actual bill or token usage. Treat it as a dial for effort, not a spending cap.

A **hard bound**, such as an approved spending cap or work window, stays binding until its owner extends it. An agreed **deadline** uses only the existing completion-grace rule. A **target** is an advisory planning figure, and a **forecast** is a prediction: if either is missed, the Agent replans or updates its estimate while useful work continues within the real bounds. If an agreed time limit is ambiguous, it is treated as a deadline. Delegated task contracts carry the same distinctions, absolute UTC hard time bounds and cumulative usage; interruption or lost context renews none of them.

**Permissions** (Restricted, Default, Autonomous) sets how often the Agent stops to ask before changing things. `Restricted` asks before anything that deletes, overwrites or cannot be undone. `Default` goes ahead when your intent is clear and nothing of value could be lost - tidying disposable scratch, committing to Git, closing finished work, archiving - and asks when it is unsure what you want, when a design or direction choice is still yours, before live model runs, and before anything that cannot be undone. `Autonomous` acts whenever your intent is clear and asks only when it is unsure or a mistake could not be undone and would matter. At `Default` and `Autonomous` the Agent may supply a command's confirmation word (such as `TRASH`) itself and tells you it did; the `RETIRE` code of `^retire` always comes from you. No level publishes, pushes, runs `^update`, spends money, touches Secrets or rewrites history without you. `Default` acts on what you actually said (or what your Plan and Tasks say); `Autonomous` may also act on what plainly follows from your goal. Every level asks before loosening a test or safety check to make work pass, and before touching anything outside the project folder that the Agent did not create itself. Typing `^update` is itself your go-ahead: the Agent never starts it on its own, but does not ask again when you type it. Whatever the Agent changes without asking is listed in its answer with how to undo it; at `Autonomous` it also lists any design or direction choices it made for you. Things moved to `_Trash/` stay there through the end of the next day (UTC), a full day at least, before an automatic sweep deletes them (`^trash` empties it sooner). New projects start at `Default`; say "set Permissions to Autonomous" (or edit the Setting) to change it.

**Max Concurrent Sessions** (default 10) caps recorded sessions, including Main, Auxiliary, Assistant and Subagent sessions. An Observer writes no Marker and does not count. Admission and delegation check the cap; stale sessions (idle over an hour) do not count. When a new session cannot be admitted, the Agent reports the limit rather than claiming it started.

**Fault Tolerance** controls bounded handling of minor deviations: -2 is strict, -1 requires ordinary repair, 0 may disclose a harmless cosmetic deviation, +1 also permits up to two minutes of eligible completion grace, and +2 permits a capped 5% grace and audited cosmetic WORM repairs. Standard defaults to +1, Fast to +2 and Deep to -1. The Dashboard shows the level. This setting never changes a failed check into a pass, authorizes a substantive history edit, raises spending limits, or overrides hard deadlines, security or host controls. See [Practices > FaultTolerance] for the exact boundaries.

**Context Management** (default `Default`) chooses how your Agent selects project records for each request. `Two-Pass` checks the index, shortlists records, then opens them; bulk requests that need a whole family or period skip the index pass. In synthetic projects on one model per platform, Two-Pass used about 38% fewer tokens on Claude for long targeted lookup work and saved tokens in all four targeted comparisons. Heavy whole-month reading used more tokens, and a Codex sample contained three wrong answers out of 55. Axis suggests a measured value once per session and changes it only if you agree. See the Specification’s [Context Management](/_Axis/SPECIFICATION.md#context-management) section for sample sizes and limits.

The assistant's reply choices are not Settings: they belong to each channel's connector Plugin and are kept in `_Axis/PLUGINS.md`. See [Mail from anyone and the Project Owner](#mail-from-anyone-and-the-project-owner).

Another is **Skepticism** (-2 to +2). It steers how hard the Agent doubts its own work - whether it stops to ask *why* a conclusion holds, names the assumptions sitting underneath it, and goes looking for the evidence that would prove it wrong. At the highest setting the Agent explores competing explanations in parallel before committing to one. Skepticism points inward, at the Agent's own reasoning; **CX Frequency** points outward, buying an independent critic once the work is done.

### Keeping Links Valid

Axis reports broken Markdown links and never stops anything because of one: a save, a commit, `^fix`, `^audit` and an update all carry on. A commit repairs the broken links it can in the files it commits, prints each repair, and prints the number of broken links left. Only Markdown links are checked; bare record names and times are not. When a link is broken in a record Axis may edit and the intended target is certain, because the records show where it is, Axis repairs it at once and tells you: the commit check does this itself for the files being committed, changing only the link's destination and printing each repair, and an agent does the same for a link it finds. At **Restricted** Axis names the target and asks first. A write-once record (a Log, a Snapshot, a finished Task), a quotation, an archived file and your protected (`_U`, `_X`) content are never edited to fix a link; the report stays. If two targets are possible, or none, Axis reports the link rather than guessing.

A link to a file that is in neither the project nor the archive folder is reported as broken, with its file and line. `python3 _Axis/Resources/record-check.py links` lists them. What still stops a commit is a plaintext secret, an edit to a write-once record and a new record whose name is not a valid timestamp; none of these is a link check. The commit check notes a folder in a record family that holds nothing but `.gitkeep` or `.DS_Store` files, and no link, and lets the commit go on; you can remove such a folder. A file inside it that is staged for the commit is judged like any other file, so a staged `.gitkeep` there stops the commit. A folder named `.gitkeep` or `.DS_Store`, or a folder inside an older-layout Archive folder, still stops the commit. Moving or deleting a write-once record is allowed, because that is archiving.

### The archive folder

Finished records move out of the project into **the archive folder**, for three reasons: the project and its Git repository stay small, daily work does not read through old records, and old records can live on a drive or in a cloud folder you choose. The archive folder has the same layout as the project: a file at `_Axis/Logs/x.md` is archived at `_Axis/Logs/x.md` inside it. There are no `Archive/` subfolders and no catalogue; the path is the record. The folder may also hold anything else you want to keep with the project. In `_Archive`, keep such files out of the record folders (such as `_Archive/_Axis/Logs/`): a file there whose name is not a record name stops the commit that adds it.

**Choosing and changing it.** The Setting **Archive Location** names the folder: a full path, a path beginning `~/`, or a folder directly inside the project folder. Until you choose, it is `_Archive` inside the project, which Axis creates the first time something is archived. The first time `^archive` has something to move and no archive folder exists yet, it asks where the folder should be. To choose or change it at any other time, type `^archive setup {folder}` or say, for example, "keep the archive on my backup drive". Axis checks that the folder exists, saves the Setting and moves what the current archive folder holds to the new one; the current archive folder must be reachable for that. A file that differs from one already at its place in the new folder stays in the old folder, and Axis names it so you can decide which to keep. Axis never creates an archive folder outside the project, so a drive that is not connected never receives files by mistake; create the folder first. For a folder under your home folder, write the path with `~/` (for example `~/Archives/My Project`), so the Setting names that folder on each of your computers. The Setting is in Git like every Setting, so a full path that contains your account name shows it there. Name the folder by its real path, not through a symbolic link: Axis refuses such a path, and a Setting that names one stops Axis from writing records until you correct it. A Finder alias does not work as the folder's path either. Give each project its own archive folder.

**By hand.** You can drag files into the archive folder at any time, at the same path they have in the project. Nothing needs updating: the next archiving round removes the task-list row of a finished task, or the snapshot-list row of a snapshot, that you moved this way. If you move a Team's record without its folder, the next save notes the folder and goes ahead; move the folder to the same path too.

**When it is not reachable.** If the folder is on a drive that is not connected, or in a cloud folder this computer does not have, nothing moves and one line says why; the files that would have moved stay in the project until a later round. Agents and programs work with the project alone and say so once, and a recorded Axis Team of Agents starts no new Job, round or retry until the archive folder can be read again. Connect the drive, or make the folder available on this computer, and run `^archive` again. `^status` shows one line: where the archive folder is, how many files it holds and whether it is reachable; `^save` and `^resume` also say when it is not reachable.

**Finding something old.** Ask your Agent about earlier work as usual: when the answer is in an archived file, it reads that file where it is, or offers to, and reading changes nothing. To search yourself, type `^retrieve` with a few words or a date, for example `^retrieve pricing memo`: it lists the matches with their date, subject and path and moves nothing unless you ask. You can also open the archive folder and go to the path the file had in the project. When an agent or a program cannot find a file, it looks in the project, then at the same path in the archive folder, then, for links written before the one archive folder, in the older places, then in Git history for that one file, and then says "not found" in one line and carries on. `^audit`, the search of `^retrieve` and the counts of `^status` and `^fix` read both the project and the archive folder.

`^archive` first shows what is in the project and in the archive folder, and what it would move. It runs your saved level, the **Archiving** Setting: Default moves finished work after 30 days (Logs after 90), Aggressive after 7 (Logs after 30), Never moves nothing; closed Follow-Ups and Reminders move when they close. `^archive Never`, `^archive Default` and `^archive Aggressive` also save that choice; `--dry-run` only shows. For a one-off clear-out, give a rule, such as "everything closed before 1 November that the Instructions do not mention", and approve the plan it shows; Axis then moves exactly that plan. To archive one finished file at once, name it: `^archive {path}`, or "archive the pricing memo now". Open work, Markers, Secrets and anything a pending update or merge still names stay where they are. A move copies the file, compares the bytes and only then deletes the project copy. It never overwrites: when a different file is already at the destination, both stay and the report says so. An interrupted move leaves at worst the same file in both places, which the next round tidies. A round that moves anything writes one ordinary Log with its counts.

`^retrieve` also brings an item back to the project when you say so, to the same path, and never overwrites; a closed Follow-Up or Reminder is shown, not reopened, and a Team, Job, Schedule or Message file is shown where it lies and never brought back. No archiving level rewrites Git history. A move to an archive folder outside the project shows in Git as a deletion; that folder is never in Git, while `_Archive` inside the project is tracked like any folder, unless your project kept its archives out of Git (then `.gitignore` lists `_Archive/`). Git and backups still hold earlier committed versions, and a temporary update or merge recovery folder protects only the unfinished operation through validated startup. A file that was never committed has its only copy in the archive folder once it moves there, so back up an archive folder outside the project as you back up your other files.

**After an update.** A project that keeps finished records in `Archive/` folders, in `_Axis/Archive/` or in the external folder an earlier release used for cold storage is migrated by the first start after the update. An Archive Location that named a folder outside the project, or else the cold-storage folder, becomes the archive folder, and the files already there are rearranged into the project's layout; otherwise the archive folder is `_Archive`. Every older archived file goes to its path in the archive folder, the old Settings are replaced, and the files the older layout used to keep track of archives go to `_Trash/`. A project that kept its archives out of Git keeps `_Archive` out of Git. The migration asks nothing and never stops the update or the start: a file whose place already holds a different file stays where it is and is reported, a file it cannot move yet, for example while the drive is not connected, waits, and `^fix` and `^archive` finish the rest later.

### Project maintenance

A project that runs for months gathers finished work, old records, broken links and rules written for situations that have passed. Type `^fix`, or ask "is this project healthy?", and your Agent checks the project, tells you in plain words what it found and what each finding costs you, and proposes a treatment. Main records the proposed plan in a Memo. You choose which treatments to run. For the findings and plan in chat, use `^fix check`. It stops before treatment.

The diagnosis covers what an agent reads when it starts, the size of each file of your Instructions and how much history they carry, records live and archived, finished work never put away, open Tasks by age, large files, scratch and trash, the state of the archive folder, and stray files. The treatment names the commands that would help, in this order: `^fix repair` mends links, record names, indexes and the form of the Instructions' entries without changing their meaning; `^archive` puts old material away; `^fix clean` takes history and commentary out of the Instructions; `^fix validate` brings you the rules, Settings and Tasks that may no longer fit; `^renew` renews the Instructions with you when the lighter steps would not be enough; a closing sweep through `^fix refresh` clears old session records, scratch and expired trash. Each step comes with its effort, its risk and how to undo it. You can also call any of these commands directly.

For approved `^fix` treatments, Axis checkpoints files before replacing or moving them. Git, Trash or the archive folder provides the recovery route for those changes. Before removing a file, Axis searches for anything that still reads it, and such a file stays; archiving needs no such search, because the lookup finds an archived file. One agent treats a small project; a large one, with Instructions over about 100 KB or more than about 50 open Tasks, may use helpers or an Axis Team of Agents where your AI host can start them, and the plan says which. A treatment run keeps one maintenance Log and records its decisions in the same Memo. Its measures and account go under `Maintenance/`. The optional `project-health.py` helper only speeds up the measuring; every step works without Python.

Main can diagnose a project and run all four focused modes of `^fix`. An Auxiliary can diagnose and send a plan to Main, or report record-repair findings. To preview just links and indexes, type `^fix repair links indexes check`. Use `^fix validate check` or `^fix clean check` for a whole-scope preview. `^fix refresh` takes no arguments and runs the full refresh. The closing sweep in an approved diagnosis checks stale locks and session records and sweeps eligible scratch and trash. Protected recovery stays in place.

If an external schedule or host binding still invokes a retired command, its owner must update the invocation. Replace `^doctor` with `^fix` and replace `^repair`, `^refresh`, `^validate` and `^clean` with the corresponding `^fix` mode. Preserve the arguments and the existing grant. The update procedure addresses editable bindings in its migration scope.

### Shorten project history

Use `^archive` to move finished records to the archive folder for later retrieval. To permanently remove eligible local records and shorten local Git history, ask Main for `^rebase YYYY-MM-DD`. It never deletes anything in the archive folder, and its preview waits until an older archive layout has been migrated. The date is the first day to **keep**. A Task completed on that date stays, even if it opened earlier. Type `^rebase` without a date and Main asks for one. The cutoff uses midnight UTC.

1. Inspect the preview. Main shows what would be removed, what must stay and why, the affected branches and tags, and the backup choice. Projects without Git can still preview record removal.
2. Choose whether to keep a verified external backup. If you use an archive made by `^backup`, Main must verify a separate restored copy for the automated transaction. Temporary recovery protects the operation through verification. Once that recovery is disposed of, restoring the old local history requires a retained copy.
3. Approve the exact plan or cancel. A changed plan needs fresh approval. Backups, other clones and remotes keep their existing history. If a remote still has the old history, ordinary synchronization stays paused until you decide how to reconnect.

### Keeping the Instructions clear

The Instructions are the files in `_Instructions/` that tell every agent what your project is for and how to work on it. Over months they collect dates, stories of old decisions, permissions that have run out and rules made for situations that have passed. Two modes of `^fix` and the separate `^renew` command keep them clear. You can also just ask, for example "clean up the instructions" or "which rules no longer fit?"; a request to start the Instructions afresh goes to `^fix` first, which proposes `^renew` when the lighter steps would not be enough.

- `^fix clean` takes out history and commentary: dates, the story behind a rule, links given as justification, rules stated twice. It keeps every rule, when it applies and its exceptions, and never changes what a rule means. It shows each cleaned file with its size before and after, and installs only what you approve. Everything removed is listed with its source in the run's folder under `Maintenance/`, so a rule can still be traced; the checkpoint taken before installing keeps the earlier text.
- `^fix validate` questions the rules: contradictions, rules that pull against each other, rules, Settings, Directives and Tasks no longer needed, rules that hold up work, and holds that never say when they end. The twelve strongest items come first, each with the rule in its own words, where it is, why it may no longer fit, where it came from and a recommendation: keep, change (with the exact new text), retire or park; the rest follow under Details. Nothing changes until you decide, and your own `GUIDANCE.md` changes only with your approval of its exact new text.
- `^renew` renews the Instructions with you. It checks the project, asks a few questions about what the project is for now and how deep to go, and then works at one of three depths: **tidy** runs `^fix clean` and `^fix validate`; **redraft** writes fresh drafts of every file from summaries of what still binds; **restart** also moves old records out through `^archive`. An agent that did not write the drafts challenges them (where your AI host cannot start a second agent, the same agent does this as a separate pass and the account says it was not independent), and you see an account of what changes, what is kept and what stays your decision before anything is installed. A checkpoint is taken first, so the change can be undone.

On a large project `^fix validate` and `^renew` may use an Axis Team of Agents; the command says which it chose and why. A rule made for a passing situation can end with a line `Review when: ...`; the next `^fix validate` after that condition is met brings it back to you.

### Supervising Child Projects

If one Axis Project contains other Axis Projects in its subfolders (for example a portfolio of clients, or several workstreams of one product), the parent can keep an eye on them and direct them for you. Nothing needs to be registered: Axis finds the full nested project tree from the folders themselves, the next time you ask. Putting a project inside another gives the outer project authority over it. If you don't want that, keep it as a separate project, or set its Parent Authority to `advise`.

Type these in the parent project:

| Command | What it does |
| --- | --- |
| `^^help` | Explains supervision and lists these commands. |
| `^^list` | Lists every descendant project, its immediate parent and whether an Agent is active. |
| `^^status [child\|all]` | Summarizes where one or all children stand: plan, tasks, follow-ups, recent activity. |
| `^^inspect <child>` | Takes a deeper read-only look at one child. |
| `^^message <child> <text>` | Leaves a written request in the child's queue; its own Agent decides what to do with it. |
| `^^do <child\|all> <task> [with <file>]` | Gives a child an order it must carry out, refer back to you, or decline for a stated reason. A session in the child does the work under the child's own rules. `with` hands the child a file from this project. |
| `^^start`, `^^stop`, `^^restart <child>` | Starts or stops the child's Agent, when your AI host supports it. |
| `^^update [child\|all]` | Updates one named project, excluding its descendants, or all descendants by default. It uses this project’s Axis version unless you specify a release. It shows a preview first, asks before stopping any Agent that is working in a project, updates projects in parallel (parents before the projects nested inside them) through their own `^update`, and reports each result; a project that fails or needs a decision is reported and the others continue. |
| `^^schedule ...` | Defines a bounded recurring supervision check; automatic wake-up needs a configured host trigger. |

Good to know:

- The child’s own Agent makes the changes there. The parent can deliver a request to the child’s Submissions queue. Documents handed over with `^^do ... with` go into the child’s `_Inbox/`.
- Supervision reaches every nested descendant by default. Work passes through each owning Main with the same approved scope and limits; routine descent requires no new per-level approval. The report identifies any held or unreachable branch.
- For example, ask `^^update all` or `^^do all repair broken task detail links`. Review the scope and exclusions once. The parent tracks each branch, including missing project IDs that a child can safely initialize. Ask it to resume the same order after an interruption. Starting a child leaves work open until it reports the result and any required checkpoint. An older updater may need you to give `^update` in that project. Re-enabling a paused Plugin is a separate decision.
- Status and inspection results are saved in the parent's `_Axis/Supervision/` folder, so you can look back at them.
- Starting, stopping and scheduling depend on your AI host (for example OpenClaw). Without that support, Axis tells you the manual step instead.
- **Starting a child automatically.** On Claude Code and Codex the parent can start the child's session itself. Each start needs your instruction on record and your remaining-usage reading recorded after that instruction and within the last 15 minutes, leaving at least a fifth in reserve, or, with an API key, a spending ceiling you approved and an access check recorded after that instruction and within the last 15 minutes. A reading recorded before an instruction does not count for it, and neither does one logged for a moment ahead of the clock, however slightly, so each new `^^start` or `^^restart` needs a fresh one. Without them, or when the child still holds a Main session that was never retired, however old, the parent gives you the manual step. On Claude Code the child may run only its own startup command without asking; anything else that needs approval is refused, it cannot change folder, start agents or use web tools, and no MCP connectors load. Your own Claude Code settings still apply, so a broad permission you granted there reaches the child too. If the installed Claude Code lacks the options this needs, the start is unavailable and `^^restart` leaves the running child untouched. A retired child session is reported as fenced.

#### Directing a child project

Use `^^do` when you want a child to act, not just to know. For example, in the parent:

> **User:** `^^do Taxes file this statement and update the quarterly estimate with 1099-INT.pdf`

The parent moves `1099-INT.pdf` into `Taxes/_Inbox/`, writes the order down, and starts a session in `Taxes` (on hosts that can, such as Claude Code and Codex). That session checks the order really came from its parent, saves a checkpoint (a Git commit when the child uses Git), does the work in its own records, and reports back with that checkpoint as the point to roll back to. The parent then tells you what changed. Where the host can run it in the background, as Claude Code can, you can keep working while the child does; the parent reports when it is done. If the host cannot start a session, the parent tells you which folder to open; the order waits there.

- **Binding.** A child carries out a checked order, refers it back to you (for example when it needs your answer), or declines it for a stated reason such as an expired order or an unsafe state. It never quietly ignores it. For that task the order outranks the child's own standing instructions; the child reports any conflict. It never moves a secret out of the child or changes which session is in charge there.
- **Changes that can't be undone** exactly, pushing, publishing, spending money, or loosening a safeguard are listed for your approval before the child starts, and never go to `all` children at once. Your approval in the parent counts as your confirmation in the child.
- **`all`** shows you the exact order, the children and how many sessions it will start, then runs one child first and the rest one at a time. A failure in that first child stops the run.
- **Filing to children automatically.** When you drop a document into the parent's `_Inbox/` and it clearly belongs to one child, the parent delivers it to that child's `_Inbox/`. If you have written a standing instruction in the parent's `_Instructions/GUIDANCE.md`, for example "tax documents go to Taxes, which files them and updates the estimate", the parent issues that order itself, for tasks that can be undone, right after it greets you. Otherwise it suggests the `^^do` and offers to write such an instruction for you, so the next one routes on its own.
- **Each child decides** how far its parent may direct it with the **Parent Authority** Setting: `direct` (the default) or `advise`, where orders become requests the child may decline. Use `advise` for a child someone else runs. Only you, working in the child, can raise it back to `direct`.
- **Know the limit.** These are instructions the agents follow, not locks. An agent that was tricked into misbehaving in the parent could send an order you never gave, and the child could not tell. Recovery is the child's checkpoint: roll back to it.

The complete rules are in the [Specification](/_Axis/SPECIFICATION.md#supervision).

### Plugins and Customizations

A **Plugin** adds a program to Axis in your project: a folder in `_Axis/Plugins/` with a `PLUGIN.md` that says what it does, what it needs, its settings and how to use it. Some Plugins come with Axis and carry names starting `axis-`, such as `axis-gmail` for the assistant's mail (Gmail only); they arrive switched off. Any other Plugin is your own: ask your Agent for one, or write one that connects to another service. A **Customization** changes how Axis behaves in your project: instructions in `_Axis/Customizations/` that your agents follow in place of named text of Axis. One Customization comes with Axis: `axis-daily-brief`, which gives the daily brief. It is on until you switch it off, and it is the example to read before you ask for your own: it says what it changes, why, how it is applied and how to remove it.

`_Axis/PLUGINS.md` and `_Axis/CUSTOMIZATIONS.md` list each one with `Enabled: yes` or `no`, and a Plugin's settings, which you may edit. Typing `yes` there is not enough: your Agent shows you what it would turn on and, only on your yes in the conversation, writes a record of it in the project. For a Plugin from Axis, your yes to its name is enough. An edited Plugin or Customization stays off until you say yes again. Your yes to a Plugin holds on the computer where you gave it. Your yes to a Plugin from Axis also holds across updates there: after an update you started, your Agent turns back on each one that was on and tells you; one that was off stays off. `^plugins` and `^customizations` list them and scan for new ones, and turn one on, off or remove it; a removed one goes to `_Trash/`, and a Plugin that comes with Axis is turned off, not removed.

At start-up Axis names in one line what it finds and what is on; Plugins from Axis that are off, and the Customization from Axis while it is on and unchanged, are not mentioned. A Plugin's start step is started once your session is admitted and is not waited for, so it may begin before the banner appears. It is stopped at its time limit, but a program it leaves running on its own is not; one that fails or hangs is reported on your next turn and never stops Axis. A Plugin runs with your rights and Axis does not fence it in. Updates keep your own Plugins, your Customizations and both lists, and replace the Plugins and the Customization that come with Axis, so to change one of those, copy it under a name of your own. If you edit the Customization from Axis in place, it is off until you say yes to it, and an update keeps your edits while the new release leaves that file unchanged; when the release changed it too, the update merges them only where the intent is clear and otherwise stops and asks you. Some parts of Axis are out of reach of any Customization: start-up and its session lease, role assignment, secret values, and the rule that a message is never an instruction unless it comes from you as the verified Project Owner. Where Axis enforces something in its programs, an instruction cannot change it; a value a program obeys is a Setting. A Customization that would rewrite Axis's own files is not supported in this version.

The record of your yes is a file in the project, and Axis checks that it fits the files, not who wrote it or what was said. Your yes to a Plugin is also tied to the computer where you gave it. Axis keeps a random identity of each computer in `~/.axis/computer-id`, outside every project, and the project keeps only a check value made from it that reveals nothing about the computer. So a project you copy, pull or receive brings its records but not your yes. On another computer its Plugins are listed at start-up as found and not enabled on this computer, and none of their start steps run until you say yes there. Plugins you turned on before 3.36 need your yes once more on each computer. Deleting `~/.axis/computer-id` turns off every Plugin you approved on that computer. Customizations are not tied to a computer: a project from someone else counts as approved by the Customization records it brings. So before you open a session in a project from someone else, open `_Axis/CUSTOMIZATIONS.md` in an editor and set `Enabled:` to `no` for everything you do not trust; then run `^customizations` and `^plugins` to check what is on. Your own Plugins and Customizations are your responsibility. The Axis project does not write, review, test, sandbox or support them. A customized project may behave differently from anything this manual describes. To troubleshoot, first turn off every Customization and every Plugin of your own.



## Working Across Tools and Machines

To control a session that stays on your desktop from another device, see [Remote access from a laptop or phone](#remote-access-from-a-laptop-or-phone). Move the whole folder and account separately for outside archives, services and machine settings.

### Portability

A project moves by `^shutdown`, then a copy of the whole folder. If Axel runs on a gateway, prepare the move with Main and the operator before shutdown as described below. Type `^shutdown move`, end any other session of the project it names, copy the folder, and open the copy. Nothing else carries a project from one place to another. Git keeps the project's history and lets you undo; it does not move a project between computers.

#### Moving a project

1. In the project, type `^shutdown move`. Main saves, stops what it started, and lists the project's other active sessions it can see, such as an Assistant on a messaging channel or mailbox, or an Auxiliary. Check sleeping or disconnected windows separately. It asks you to end them and waits for your answer (you end them, or tell it to stop anyway), because a copy taken while one of them writes can catch a half-written record, and that session would go on writing in the old folder. Its last Log lists the connections outside the folder that name the old place: the channels, active schedules and enabled Plugins the project's records name, and a reminder of the places no record shows (the `axis` launcher's list of projects, open terminal sessions, an OpenClaw agent's folder, a mail route's registry, scheduled starts).
2. Copy the whole project folder: on the same computer, to another disk, over a file share, on a USB drive, or as a ZIP. Copy the folder itself, not its contents into another project.
3. Open the copy with your AI tool. After startup, type `^resume` to see where you left off. Keep automatic delivery paused until the new location is ready.
4. Re-point the outside connections the stop Log named, and set up again on a new computer what does not travel (below). For Axel, finish the destination steps in the move guide before restoring collection or delivery.

Know these before you move:

- **The old folder stays a complete project.** Opening it starts a Main there, and the two copies drift apart without a word. Work in one copy only: delete the old one, or keep it closed as a backup. A configured remote can refuse a push if another copy has already pushed changes this one lacks. Do not rely on that warning to detect a second copy.
- **Secrets travel as plain files.** `_Axis/Secrets/` is copied with the folder, unencrypted. On the same computer that changes nothing; on a USB drive or a cloud drive, that drive then holds every credential, so use encrypted media and delete the transfer copy afterwards.
- **Prepare Axel before step 1.** Ask Main and the operator to check outstanding messages and uncertain replies, pause scheduled work and stop the old receiver and wake services. For enrolled routines follow the source steps in `_Axis/Resources/axel-routines.md` (Portability and host move fencing) while Main is still active. The private service ledgers stay on the original host.
- **Codex effort permission travels with the folder.** To be asked again, remove `_Axis/Flags/codex-session-effort` from the copy before opening it.
- **Plugins ask again on a new computer.** Your yes to a Plugin is tied to the computer where you gave it, so each Plugin waits for your yes once more there.
- **A cloud-synced copy starts with what has arrived.** Wait until the cloud service has finished syncing the folder before you open it; a copy opened early starts with files missing.
- **What does not travel:** installed tools, logins and keychains, environment variables, local services, browser sessions and scheduled jobs of the computer. `_Axis/ENVIRONMENT.md` names what the project declared it needs, without values; ask your Agent to check it (`^audit portability`) on the new computer. An archive folder outside the project does not travel either ([The archive folder](#the-archive-folder)): the new computer reaches it only at the same path, for example a synchronized cloud folder named with `~/`, and otherwise reports it as not reachable.
- **Copying without `^shutdown`.** The copy can still show an active Main. An eligible new session normally joins as Auxiliary while that Main appears active. Check both locations before taking action. See [Auxiliary Agents](#auxiliary-agents) for idle sessions and retirement.

#### What the Commands Do

**Why Axis uses Git.** Git keeps a version history of the files your project tracks. Each commit is a checkpoint. You can compare versions and ask Axis to roll back a mistake. A successful push to a private remote on another system gives you an off-site backup of that committed history. A local commit alone stays on this computer.

**For example**, if you replace a chapter by mistake, ask your Main Agent to show the last good version and restore just that chapter. After you confirm, the recovery becomes a new commit. Later work on other chapters stays intact.

**Working with other people.** Sharing a repository does not turn on multi-user coordination. Keep one working copy active by default. For a broader Git workflow, give explicit project instructions in `_Instructions/GUIDANCE.md` or add a Directive saying who may do what and when. To replace a built-in procedure, use an approved [Customization](#plugins-and-customizations). Tell the Agent how to handle branches, reviews and conflicts. Axis never assumes that another person's push may be incorporated.

- **`^save` is a checkpoint.** It writes one Snapshot and its Save Event. With a project repository and shell access, it checks that every record name is well formed and that no write-once record (a Log, a Snapshot, a finished Task, archived history and the like) was edited, and commits them together. With a configured remote it attempts to push the commit. It never fetches. A project without Git keeps its local Snapshot. A failed record check stops the commit and names the files; the Snapshot stays saved. `^save` does not stop the session and does not prepare a move.
- **`^resume` shows where you left off.** It reads the latest Snapshot, the active Tasks, recent Logs, Follow-Ups and Reminders, and proposes next steps. It reads only this folder: it takes in no work from another copy and checks nothing about the computer.
- **`^git` adapts to the state it finds.** With no repository, it checks for Git, offers an official install if needed, initializes the project, and commits its current state. With a local repository but no remote, it makes a local checkpoint and offers to create a private GitHub repository. With a remote, it commits and pushes. It never fetches or merges.
- **`^undo` adds recovery history.** It shows the exact target and asks before restoring. It uses a revert or a new restore commit; it never silently resets history, force-pushes, or discards later work.
- **`^backup` archives the project folder** outside the project, including files Git ignores, with plaintext Secrets excluded by default.

With a remote configured and **Auto Send** on (new projects start with it on), Axis also commits at each milestone it records, pushes at `^shutdown`, and pushes at the first milestone once **Auto Send Interval** minutes (60 unless you change it; 0 pushes at every milestone) have passed since the newest commit the remote holds. A window closed without `^shutdown` pushes nothing more, and a push is never forced. Each save reports Git as `pushed`, `local only`, `remote not reached` or `push refused`, or `needs reconciliation` when the commit check refuses. A refused push means another copy of the project pushed first: Axis stops changing shared project files and asks which copy is the live one. Keep this copy, and it pushes no more in this session; or keep the other, and this session runs `^shutdown`. Bringing the remote back in line with the copy you keep is your own step, outside Axis.

**What the remote covers.** Only tracked files in commits that reached it. Uncommitted work, the Wiki, Tracking, Markers, most Flags, plaintext Secrets, `_Temp/`, ignored files and changes in an external archive need separate protection. Use `^backup` for a project folder archive. It excludes plaintext Secrets by default. Back up an external archive separately.

After [shortening project history](#shorten-project-history), a pending transaction or suspended connection blocks the push. Main reports the recovery or reconnection decision.

**When updating a project that used Git for transfers**, move the whole folder as described above. Axis never fetches or merges changes into the project. For installations earlier than 3.37, startup reports the switch to one-way push and changes an active **Remote Freshness** setting to `off` when the Settings file is writable. A read-only setting has no effect. An existing encrypted Secrets capsule stays in the repository without being refreshed. Protect its contents and arrange a separate secure transfer for current credentials.

#### First-Time Git Setup

1. In the project, type `^git`.
2. Axis verifies Git and the repository boundary, initializes a local repository if needed, inspects what will be committed, and creates the first checkpoint.
3. Axis offers to create a remote. If you accept GitHub hosting, it checks the `gh` CLI and authentication, offers official setup where needed, and asks you to confirm the owner, name, and visibility. The default is a new **private**, empty repository.
4. Axis pushes the first checkpoint and verifies the upstream. Declining the remote still leaves a useful local undo history; you can run `^git` later to add one.

Git and GitHub's CLI are optional system tools, not mandatory Axis installs. Axis asks before installing either and remains usable if you decline. An existing non-GitHub Git remote does not require `gh`.

#### Desktop → Laptop → Desktop

For each trip, follow [Moving a project](#moving-a-project), including the steps for Axel before shutdown and at the destination.

1. On the desktop, type `^shutdown move`, end any other session of the project it names, and copy the project folder to the laptop (a USB drive, a file share or a cloud folder you let finish syncing).
2. On the laptop, open the copied folder with your AI tool and type `^resume`. Do not open the desktop's folder meanwhile.
3. Before you go back, type `^shutdown move` on the laptop and copy the folder back. On the desktop, first move the old folder aside (rename it), then put the laptop's folder in its place; never copy one folder into the other, which mixes old and new files. Delete the set-aside folder once the returned copy works.

### Porting between AI Platforms

The promise on the tin is that you can point a different AI tool at the same folder and carry on. That is not a happy accident of storing things in markdown - it is the property the startup protocol is built around.

**One complete entry source.** `AGENTS.md` holds Axis's entry instructions. `CLAUDE.md` and `GEMINI.md` each import that sibling file with `@./AGENTS.md`. A host without import support can read `AGENTS.md` directly. If a host delivers the same instructions twice, Axis's guard avoids repeating a completed startup only while the same project's complete, unchanged instructions and own session identity remain in current context. Turn checks and full recovery after compaction still apply. This does not prevent a host from inserting duplicate text into context or establish a token saving.

**Resuming a session.** Main records its Session ID before greeting you. To resume, Axis checks the conversation’s identity against the project records and checks whether the session may still act. Another window goes through startup. The age of the current Main’s activity affects whether another window may take over, so a stale copy or a clock error can matter. See [Auxiliary Agents](#auxiliary-agents).

**Capabilities are detected, not configured.** Main eligibility is checked before startup. At every Session Start the Agent records its model, probes spawn/parallel/shell/local-model/cloud-sync facts, and establishes the current storage profile beneath the persistent Storage Policy ceiling. Each conditional feature declares what it needs in [Rules > Capabilities](/_Axis/Rules/Capabilities.md). Moving to a tool that cannot spawn Subagents limits Wiki ingest to one source per pass. For Cross-Examination you can decide whether to accept a labelled in-context review. Each material downgrade is logged.

**Flags carry a lifetime, and the lifetime decides what travels.**

| Lifetime | Examples | In git? | Rewritten |
| --- | --- | --- | --- |
| per-project | `project-ready`, `skip-wiki` | Yes | When the decision changes |
| per-machine | `local-aptitude` | No | Only by the owning probe/protocol |
| per-session | `model`, `host-*`, `reminder-check` | No | Every Session Start or owning checkpoint |

A whole-folder copy can include files Git ignores, including an aptitude scorecard from a different machine. That scorecard is valid only where the model was tested. Check the model on the destination before relying on it. Startup checks host capabilities without trying to detect a move.

**Non-portable infrastructure is declared, then checked on request.** `_Axis/ENVIRONMENT.md` lists the logical tools, credentials, authentication, local services, environment variables, host integrations, and scheduler jobs a project relies on - without their values, accounts, local paths, secret filenames, or host job IDs. Each row names its consumer, whether it is required, a fallback, one fixed safe revalidation method, and a portable setup reference. `^audit portability` checks every row and reports each as `present`, `absent`, `unverified`, or `not-applicable`, so after a move a human knows what must be restored.

Declaration is supplemented by a deliberately narrow discovery pass: Axis can notice fixed tool-manifest categories, project-local integration/automation indicators, schedule language in active Notes, and the single fact that ignored credential material exists. It reports undeclared categories and counts only. It never lists secret/config filenames, reads credential content, enumerates `PATH` or environment variables, searches keychains/home directories/global schedulers, or contacts a remote service to improve a label. Authentication and host jobs that cannot be checked safely remain `unverified`; this is an honest restoration inventory, not a machine audit.

**Delegation ports too.** Every Subagent prompt is self-contained and bookended by a fresh nonce-bound envelope. The opening and closing records both carry `<<AXIS:SUBAGENT>>`, the same role, and the same random nonce. A Subagent's role is fixed by those validated boundaries rather than inferred, so the same prompt carries the same role and contract across hosts; each host must still honor it. A prompt cut at either end by a smaller context window is designed to fail loudly rather than quietly work from a fragment - the carried rules refuse in most measured trials, and the Main-side gates catch what slips. Where Python runs, Main checks each assembled prompt with a small script before sending it.

**What ports, and what does not.** Canonical files can port: plan, tasks, follow-ups, reminders, notes, ideas, logs, snapshots, reviews, audits, cross-examinations, archived history in `_Archive`, Wiki, settings, infrastructure declarations, and generated mindset. A same-folder switch to another AI tool sees them all, and a whole-folder copy carries them, with the Wiki, ignored files and plaintext Secrets. A copy does not carry installed tools, environment variables, authentication, keychains, local services, browser sessions, or host jobs, nor an archive folder outside the project. The conversation and unsaved work cannot travel; Snapshots are the continuity layer. Axis cannot install tools without permission, reconcile two copies that were both written, or stop a session on another computer.

**Switching tools without `^shutdown`.** A Main can still look active for an hour after a window closes. The new tool may join as Auxiliary. For the takeover question and the separate retirement procedure, see [Auxiliary Agents](#auxiliary-agents).

### File Sharing

Axis needs no file server: a project is a folder. A shared authoritative folder gives participants one copy, but does not prove safe concurrent writes. Detected network mounts and cloud-sync locations use serialized operation. Independently writable synchronized copies need one writer at a time: `^shutdown` the old writer, let synchronization finish completely, then start on the other side. Conflict copies are findings, never merge instructions.

- **Share narrowly.** Export only the project directories through the OS file server (SMB on macOS), with a dedicated non-admin account per client machine. Never share home directories, keychains, SSH keys, or credentials.

- **Reach it privately.** Connect remote machines over an encrypted private mesh such as [Tailscale](https://tailscale.com) using its device names, and restrict that network path to the file-sharing port. Never port-forward or expose the file server to the public internet.

- **Unreachable means stop writing.** If the authoritative share goes away, Agents stop writing. A network timeout is not a successful lock, and no client promotes its own copy to writable authority. Even a successful local lock operation does not prove that a network filesystem coordinates multiple writers correctly; keep the detected serialized policy.

- **Keep churn local.** Only real project content lives on the share. Caches, sandboxes, build artifacts, `node_modules`, and agent scratch belong on each machine's own disk.

- **Back up from the owner.** Version control travels with the folder, but backups run on the authoritative machine (e.g., Time Machine plus an encrypted off-site copy) to a destination no Agent can write.

### Terminal sessions and model access

`python3 _Axis/Resources/axis-roles.py retire`, run from the project folder, ends that project's live Main: it shows the session's recent activity, asks you to type `RETIRE` (or takes `--yes` from your own scripts; `--yes` needs no person at the terminal, so your scripts keep working, and a helper that sets out to break its rules could use it too, see [Main tells you when a helper is stuck](#main-tells-you-when-a-helper-is-stuck)), fences its lease with the same record `^kill` writes and logs the retirement. The session stops at its next turn; its records stay. After `^install axis`, `axis retire [path]` is the short form. Run this terminal form outside your agent: inside an agent's shell the command runs in agent mode and refuses a User retirement. Agent mode acts only on a direct child project, for the calling agent's own valid Main session and a Log or Supervision record that session wrote with `requested-by: owner`, the action and the exact child path; Main writes that record only when you, the verified owner, gave the command, never for a colleague in a shared chat. The detector recognizes environment markers for Claude Code, Codex, Gemini CLI, OpenClaw and the `axis` utility, including `ANTIGRAVITY_AGENT` and `GROK_AGENT` for Antigravity and Grok Build when those markers are present. This is best-effort detection, not proof that every host session supplies a marker. On Claude Code the guardrails hook also refuses the User forms of `axis retire` and `axis start`. These checks catch mistakes; an agent with an unrestricted shell on another host could still pose as you. Use the two-message procedure below with or without Python.

**End a Main from another window.** In a live Auxiliary, a displaced Main or a live Assistant on your verified private channel, type `^retire`. If several Mains qualify, choose one with `^retire` followed by its Session ID. Check the host, UTC start time, idle time and latest open task in the preview. In your next message type exactly `RETIRE` followed by a space and the four-character code shown. The code lasts five minutes and works once. A wrong answer or an expired code means typing `^retire` again. The selected Main stops at its next turn. Saved records stay.

Your Assistant needs a private, project-wide entry in the channel table. It checks the sender on both messages and declares where each arrived with `--channel` (`desk`, `whatsapp`, `sms` or `chat`). Mail, groups, Observers, Subagents and Team seats refuse retirement. A current Main uses `^shutdown` to end itself. After confirmation a desk caller starts again in the same reply with a new Session ID and becomes Main if admitted. A phone Assistant keeps its role and tells you whether another Main remains or you need to open one at the desk.

The `axis` terminal utility is an opt-in add-on for macOS, Linux and WSL, set up by `^install axis`. Axis works without it: open the folder in your agent as usual. It gives `axis retire` as a short form, starts a terminal in a declared role ([Assistants and Observers](#assistants-and-observers)) and keeps one terminal session per project ([The optional axis utility](#the-optional-axis-utility)).

Model Access chooses `subscription`, `api-key`, or `either`; the default is subscription. Optional Model Access Claude and Model Access Codex settings override it. Either prefers verified included access and never authorizes paid fallback. A trusted Main launcher reads private provider files from Secrets only at launch, or uses the selected host credential. API use needs your spending approval. Terminal `--allow-api` authorizes that interactive paid session; use provider billing controls for a hard account cap. Automated routes retain their explicit cumulative budget and uncertain charges until reconciled. Credential values are never part of launch arguments, records or version control. Claude may ask you to approve an environment API key on its first interactive use. Until that choice is confirmed, Axis reports access as unverified. A sandboxed child may also need host approval for its Git checkpoint and narrowly scoped access to the parent submissions queue.

| Where typed | Command | Purpose |
| --- | --- | --- |
| Agent conversation | `^install axis` | Opt in to the `axis` terminal utility |
| Agent conversation | `^settings` | Set project Model Access |
| Terminal, in the project folder | `python3 _Axis/Resources/axis-roles.py retire` | End the project's live Main after you type `RETIRE` |
| Terminal | `axis retire [path]` | The same, after `^install axis` |
| Terminal | `axis [path] --role Assistant --surface laptop` | Start a declared session (the channel needs a row in your channel table) |

### Remote access from a laptop or phone

Keep the project and its running terminal agent on one authoritative computer, then use your laptop or phone as another screen and keyboard. This is useful when you want to check progress or answer an approval prompt while away from the desk. The desktop must remain available; the remote device does not receive a second working copy of the project.

This is an optional terminal route. Ordinary Axis still works through a compatible Agent host without Python, tmux, Tailscale or a phone app. If your organization prevents installation or remote login, use its approved access method or [move the project](#moving-a-project).

```text
Your laptop              Your phone
      \                    /
       Private network, such as Tailscale
                       |
                   SSH login
                       |
       Authoritative desktop computer
                       |
       axis -> tmux -> existing agent
                       |
             One Axis project folder
```

The host setup below covers macOS and Linux. A Windows desktop needs the launcher inside WSL and a separately verified SSH/network startup arrangement; [Tailscale documents the WSL-specific constraints](https://tailscale.com/docs/install/windows/wsl2). A Windows laptop can connect through its approved SSH client.

The diagram shows one running agent reached from two devices. Tailscale provides the network path, SSH signs you into the computer, and tmux holds the terminal while you disconnect. The agent still uses its selected model provider and account. This does not turn an ordinary desktop-app conversation into a remotely attachable terminal.

#### The optional axis utility

`axis` is a terminal command that keeps one tmux session per project, so you can return to the same running agent after you disconnect. It is an add-on: `^install axis` sets it up after showing what it adds, and it needs a POSIX shell, Python 3 and tmux. Project setup offers it once, in one line, when the host has a POSIX shell and Python 3 and no `axis` command is found; nothing is installed without your yes.

Typed alone, `axis` prints its help and starts nothing; so do `axis help`, `axis --help` and `axis -h`. To open the session of the folder you are in, name it: `axis .`.

| Command | Purpose |
| --- | --- |
| `axis` | Print the help; nothing starts |
| `axis . --agent codex` | Create or reattach to the session of the current folder (`claude`, or `none` for a shell; the default is `codex`) |
| `axis /path/to/project --agent codex` | The same for another project |
| `axis /path/to/project --detach` | Create or keep that session without attaching to it; one line says which, the session name, how to attach, and that Axis starts at the first message you send there |
| `axis /path/to/project --role Assistant --surface laptop --detach --wait 180` | Start the Assistant without attaching, send its first message and report its Session ID (Main runs this when you ask it to start your Assistant) |
| `axis start [path]` | Open a fresh session; refused beside a live Main, or while an earlier terminal session for the project is still open |
| `axis ls` | List Axis tmux sessions |
| `axis projects [roots]` | List projects under chosen roots and their direct children; `AXIS_PROJECT_ROOTS` holds a reusable path-separated root list |

Repeating a command attaches to the same session without starting a second agent.

#### Prepare once, at the desktop

Ask your Agent or IT administrator to help with these steps while you still have local access. Installation, account sign-in, SSH keys, access rules and power settings are separate setup choices to review before they change.

1. **Choose the computer and account.** Keep the authoritative project there. Remote login must use the same operating-system account that owns the tmux session. Record the computer's private-network name, that account name and the project path for your own use. A different account will not normally see the same tmux sessions.
2. **Prepare the Axis terminal.** In your Main conversation, use `^install axis` to set up the optional launcher and check Python 3 and tmux. Use an already available, supported agent CLI with verified included subscription access. The launcher supports `codex`, `claude`, or `none` for a shell. It does not require a custom `ai` script or a shared tmux configuration. If Main is currently in another app or terminal, complete `^shutdown` there first, then start the new terminal session and use `^resume`.
3. **Prepare a private network.** If you choose Tailscale, follow its [official installation guide](https://tailscale.com/docs/install) on the desktop and your remote devices, then join the intended private network through your own account or your organization's invitation. Check the [current plan terms](https://tailscale.com/pricing) for your intended use. A school or workplace should use an approved existing service or entitlement. This guide requires no paid fallback, client upgrade or new provider API account.
4. **Enable an approved SSH login.** On a Mac, consult Apple's [Remote Login guide](https://support.apple.com/en-mt/guide/mac-help/mchlp1066/27/mac/27) for your version and select only the users who need access. On Linux, use the distribution's OpenSSH instructions, such as [Ubuntu's guide](https://ubuntu.com/server/docs/how-to/security/openssh-server/). Tailscale connectivity alone does not enable ordinary SSH. Keep a working local login while testing remote authentication.
5. **Verify the connection and identity.** For ordinary OpenSSH, compare the first connection's host-key fingerprint with the desktop's trusted fingerprint before accepting it. Give each remote device its own approved key where possible; only its public key is added to the desktop. Never paste a password, private key or recovery code into an Agent conversation. Follow the [OpenSSH host-key guidance](https://man.openbsd.org/ssh#VERIFYING_HOST_KEYS) when a fingerprint changes.

**Access rules matter.** Have the owner or administrator permit only the intended devices/users and SSH destination. Check which devices your current network policy allows to communicate. Review local-network access separately. Review the [access-control guidance](https://tailscale.com/docs/features/access-control/acls) with the host's own login and firewall settings. This route does not require forwarding SSH from the public internet; Tailscale [usually works without opening firewall ports](https://tailscale.com/docs/reference/faq/firewall-ports).

**Tailscale SSH is an alternative login service.** Confirm server support for your installed operating system and app variant. Check both the network and SSH permissions. If chosen, follow [Tailscale SSH's instructions](https://tailscale.com/docs/features/tailscale-ssh) and complete any browser re-authentication it requests. Do not change a `check` rule to `accept` merely to make phone login easier. Ordinary SSH over Tailscale remains a separate supported choice.

Review [device-key expiry](https://tailscale.com/docs/features/access-control/key-expiry) before travelling. Re-authentication or a deliberate, device-specific expiry exception for a trusted unattended computer is an owner decision; disabling expiry on every device is unnecessary. Keep a recovery route for a computer that becomes unreachable.

#### Start the terminal, then reconnect from the laptop

The examples use an illustrative desktop account `sam`, computer name `study-desktop`, and project `~/Projects/Curriculum`. Substitute the values established during setup. Terminal commands go into a shell; commands beginning with `^` go into the Agent conversation.

At the desktop, from a normal terminal outside tmux:

```sh
axis "$HOME/Projects/Curriculum" --agent codex --access subscription
```

Choose `claude` instead if that is your configured included provider. If no session exists, the launcher starts one. Send `Start Axis` if the Agent has not booted Axis yet, then use `^resume` for an existing project. Note the Session ID on the first line of the startup reply and the project in the banner under it.

To leave the terminal running, hold Ctrl and press `b`, release them, then press `d`. This is tmux's default detach shortcut. It leaves the desktop terminal session available for another connection. See the [tmux guide](https://github.com/tmux/tmux/wiki/Getting-Started#attaching-and-detaching).

On the laptop, enable the approved private-network connection and open its terminal:

```sh
ssh sam@study-desktop
```

After login, the next commands run on the desktop, not on the laptop:

```sh
axis ls
axis "$HOME/Projects/Curriculum" --agent codex --access subscription
```

Use the same project path and, for a declared role, the same `--role` and `--surface` values as the original launch. The existing terminal and conversation should return. Repeating the command reattaches to that session; changing `--agent` or `--access` on an attach does not replace or reconfigure its running agent. `axis .` names the shell's current directory; `axis` alone prints its help and is not a session picker.

Check that the project and conversation are the ones you left before sending work. If a new startup appears unexpectedly, check the computer, account and path, and whether the old terminal ended. Do not start another provider process in a new tmux window merely to reconnect. Two attached screens can both type into the same agent, so leave only the screen you are using attached when practical.

#### Connect from the phone

Use an SSH client approved for your phone. For example, check [Termius connection instructions](https://docs.termius.com/organize-and-connect-to-hosts/connecting-to-a-server) and [current plans](https://www.termius.com/pricing) for SSH and local storage on your device. The procedure requires no cloud synchronization. Android users can also use [ConnectBot](https://connectbot.org/).

1. Turn on the approved private network. Tailscale documents a [single active VPN limit on iOS and Android](https://tailscale.com/docs/reference/faq/other-vpns); follow organizational policy if another VPN is required.
2. Add a host in the SSH app with the desktop's private address, SSH port and the same desktop account. Use the authentication prepared for that device and verify the host identity. A Tailscale address can be used if its [MagicDNS name](https://tailscale.com/docs/features/magicdns) does not resolve.
3. Connect to the desktop shell, then run the same `axis` command used on the laptop. Keep this manual step until reconnecting works. An optional startup command can then use that exact command, if the client's available features support it.
4. Make Ctrl, Esc and arrow keys available in the client's keyboard controls. Use Ctrl-b, then `d`, to detach before closing the app. Lock the phone and use the client's app lock where available: this connection grants access to the desktop account.

A phone may suspend or close its terminal connection in the background. Reconnect and attach again; success depends on the desktop session still existing. Client background features can help but are not a persistence guarantee. Termius describes its [mobile background and keyboard options](https://termius.com/blog/8-tips-for-using-ai-agents-on-mobile-in-termius).

#### Disconnecting, saving and stopping

| What you intend | What to do | What remains |
| --- | --- | --- |
| Leave this screen and return to the same running terminal | Detach with Ctrl-b, then `d`; reconnect and run the same `axis` command | The desktop process can remain running |
| Keep a durable checkpoint | Send `^save` and read its result | A Snapshot and reported local/remote checkpoint; Main remains active |
| End Main deliberately | Send `^shutdown`, wait for its stopped report, then exit the CLI if appropriate | Saved project records; that Axis session stops serving |
| Move work to a different computer or project copy | Prepare Axel first if you use a gateway. Send `^shutdown move`, end the other sessions it names, copy the whole folder, then open the copy and use `^resume` ([Moving a project](#moving-a-project)) | The project in its new place; the old folder stays a complete project until you delete it |

Closing an SSH connection is not an Axis shutdown, and `^save` does not release Main's lease. Exiting the agent or killing its tmux session is not a substitute for a graceful `^shutdown`. When graceful shutdown is unavailable, use [retirement from another window or your terminal](#terminal-sessions-and-model-access); retirement fences Axis authority and does not prove that an operating-system process was terminated.

Reattaching the same terminal does not create another Axis session. Starting another conversation does: it goes through normal admission and may become Auxiliary beside the live Main. A declared role remains fixed for its session; reconnecting never promotes it. An old conversation whose lease was replaced cannot recover authority merely because its terminal survived.

**Your remote console and WhatsApp are different channels.** SSH into your own terminal gives you control of that existing desktop conversation and the underlying account. A WhatsApp chat through OpenClaw is a separate session with its own configured role, sender checks and limits; it does not attach to tmux. Keep WhatsApp groups disabled, including groups with existing bindings. Use the private desk to [review group isolation](#how-axis-and-openclaw-fit-together). Axis role guidance is not a replacement for operating-system access control; do not give colleagues your owner console credentials.

#### What can interrupt the work

There are separate limits:

- **Computer and terminal:** tmux can keep terminal programs through a client disconnect. It cannot preserve a live process through a desktop reboot, shutdown or process failure. Host policy may also end user processes after logout.
- **Provider access:** a running terminal does not remove login requirements, usage limits or a provider refusal. This example uses verified subscription access. An unavailable allowance does not authorize a paid fallback or `--allow-api`; a separately chosen API route needs explicit authorization under the Model Access Setting.
- **Axis authority and work limits:** a surviving process does not renew a lost Main lease, change a role, extend a deadline or authorize more work. Agreed task limits and required approval prompts still apply while you are away. tmux is not a scheduler or proof that work is progressing.

Before relying on remote access, agree how long the authoritative computer should stay awake and powered. Apple's [sleep settings](https://support.apple.com/en-euro/guide/mac-help/mchle41a6ccd/mac) vary by model and power source; preventing sleep uses more power, and “Wake for network access” is not proof that this remote path will work. Use an approved, bounded availability arrangement instead of blanket system-wide sleep changes.

After a reboot, restore network access and login first, then start the Axis terminal again and use `^resume`. A provider's conversation-history feature may help, but does not revive the old tmux process or supersede fresh Axis admission. Post-reboot reachability depends on encryption unlock, login and the installed network service. Tailscale's [Mac variant table](https://tailscale.com/docs/concepts/macos-variants) says the normal Mac apps do not run before login; its [unattended guide](https://tailscale.com/docs/how-to/run-unattended) distinguishes Linux and Windows behavior. Do not assume an unattended restart will recover remotely.

#### Optional Mosh and terminal adjustments

Plain SSH plus tmux is sufficient for reconnecting. [Mosh](https://mosh.org/) can improve interaction across network changes and lag. It starts through SSH, then uses UDP; it needs compatible client and server software and a permitted UDP path. Add it only after SSH works and its separate setup is approved. In a Mosh shell, run the same `axis` command. If it fails or is unavailable, return to ordinary SSH. Mosh does not add reboot recovery, model access or Axis authority.

Start with tmux defaults. If a small screen, scrolling or special key causes trouble, consult the [tmux manual](https://man.openbsd.org/tmux.1) for the installed version and the client's keyboard guide. Avoid applying a whole replacement configuration just for remote access. Detaching an unused screen often resolves confusing sizing; key combinations such as Shift+Enter still depend on both terminal and agent support.

#### Troubleshooting

| Symptom | First useful check |
| --- | --- |
| Desktop cannot be reached | Check power, sleep, private-network login, device expiry and the intended network. If another phone VPN is required, ask IT about an approved route. |
| Name fails but the desktop is online | Check MagicDNS or try the desktop's actual Tailscale address. |
| Network responds but SSH fails | Check the SSH service, selected account, authentication and access rules. A network ping does not prove SSH is working. Do not disable host-key verification or open a public router port as a shortcut. |
| `axis`, Python, tmux or the agent is not found | Check the same desktop account and its SSH environment. Ask the installer to make the approved executables available there; the Axis wrapper does not add Homebrew directories to `PATH`. |
| `axis ls` shows no session | Check the account and whether the desktop rebooted or the agent exited. A new terminal needs ordinary Axis startup and `^resume`. |
| tmux reports a nested session | Detach to the ordinary desktop/SSH shell before running the `axis` command again. |
| A fresh launch requests provider login | Complete the provider's supported sign-in yourself, locally if necessary. Keychain or login state may differ over SSH. Do not copy tokens into prompts or fall back to paid access. |
| Axis reports a replaced session or a different live Main | Follow the reported startup/recovery procedure; a surviving terminal is not authority to resume writes. |
| A phone reconnects but text is small or keys differ | Detach the other screen, check the client's keyboard controls and use the agent's documented multiline-input method. |

Before travel, perform one harmless reconnect check while you can recover locally: start an Axis terminal, note its project and Session, detach, connect from the laptop and phone, and confirm the same conversation returns. Check the intended remote network as well as home Wi-Fi. Test a reboot only during a planned maintenance window after saving and stopping work. These are checks for your setup, not a claim that this guide has tested your devices.

### Verify a Download (Advanced)

Every official GitHub Release includes [`axis-project.zip`](https://github.com/AxisWorkflow/axis/releases/latest/download/axis-project.zip), which contains Axis, and [`axis-project.zip.sha256`](https://github.com/AxisWorkflow/axis/releases/latest/download/axis-project.zip.sha256), its detached SHA-256 checksum. The checksum is separate on purpose: a file inside the ZIP cannot carry the ZIP's own hash without changing the ZIP and invalidating that hash. Download both files from the **Assets** section of the [same latest release](https://github.com/AxisWorkflow/axis/releases/latest) before comparing them.

On macOS:

```sh
shasum -a 256 -c axis-project.zip.sha256
```

On Linux:

```sh
sha256sum -c axis-project.zip.sha256
```

Either command should report `axis-project.zip: OK`. On Windows PowerShell, run `(Get-FileHash .\axis-project.zip -Algorithm SHA256).Hash.ToLower()` and compare the result with the first value in `axis-project.zip.sha256`. A checksum confirms that the ZIP matches the file published beside it and catches corruption or a mismatched download; it is not a digital signature. To check who published the ZIP, verify its signature as described next. Verification is optional for ordinary Quick Start.

### Verify a Download Signature (Advanced)

A checksum shows that the ZIP matches the file beside it. A signature shows that the project's signing workflow signed this exact file. Official releases are signed by that workflow with [Sigstore](https://www.sigstore.dev/), keyless: no long-lived private key exists to be copied or stolen. A signed release lists in its **Assets** a `.sigstore` bundle for the ZIP (`axis-project.zip.sigstore`) and one for its checksum (`axis-project.zip.sha256.sigstore`). A release that lists no bundle is not signed (it was published before signing began, or its signing has not finished); for it the checksum is the only check.

Install [cosign](https://docs.sigstore.dev/cosign/overview/), Sigstore's verification tool (Axis does not install it), download the ZIP and its bundle from the same release into one folder and run:

```sh
cosign verify-blob \
  --bundle axis-project.zip.sigstore \
  --certificate-identity "https://github.com/AxisWorkflow/axis/.github/workflows/sign-release.yml@refs/heads/main" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com" \
  axis-project.zip
```

Success prints `Verified OK`. To check the checksum file the same way, use `axis-project.zip.sha256.sigstore` and `axis-project.zip.sha256`. Give the identity and issuer exactly as above, never a pattern: a different identity means the file was not signed by that workflow. A release's signing run may instead carry its own tag in the identity (`...sign-release.yml@refs/tags/v{version}`); use that exact form only for that release. If verification fails, do not install the ZIP; download both files again from the release page. A signature shows where the file came from, not that its content is safe.

## Agents and Models

### Capabilities

**Effort floor.** Axis checks the model and effort your host reports. Main, Auxiliary and Assistants on private or shared channels need at least medium reported effort. A window refused for low effort stays read-only. Raise effort to medium or higher and type `start`, or ask a read-only question. Main also refuses model IDs with `haiku`, `mini`, `nano`, `flash-lite`, `small` or `tiny` as a whole name part; beside an active Main such a model joins as Auxiliary. Choose a standard-capability model at medium effort or higher and type `start`. An Observer is read-only at any effort. If effort is unknown, a vacant project can start and Main shows `Effort: unknown - not reported by host`. Hosts name effort in different words. Axis reads them on one scale, from none through minimal, low, medium, high and xhigh to max, using the table in `_Axis/Resources/Effort-Scale.md`; for example Codex's `ultra` counts as max and `X-High` as xhigh. A number, such as a thinking budget, stays unknown. On Claude Code, Axis also reads the effort Claude Code gives the commands it runs: if it is below medium the start is refused, and if your agent reported no level, or only a number, it is shown in its place. On Codex, Axis also reads Codex's own settings: its configuration files and, where it can see it, the command line that started Codex. If they set the reasoning effort below medium, Axis refuses the start as it does for a reported low effort, even when the agent reports a higher effort or none, and tells you where Codex sets it. Axis shows the effort your agent reported (a host's own name for a level as its place on the scale, such as `xhigh`); Codex's setting only decides whether the start is refused. If Axis cannot read a Codex configuration file in full, it ignores Codex's settings for that start; with a Python older than 3.11 it reads only simple settings lines, so a file holding lists or multi-line text is ignored. An effort you choose inside a running Codex session (in the effort picker) shows only in Codex's own session records on your computer. When Axis can identify this Codex thread and still needs the effort level for startup, it asks whether it may check Codex’s local session records. Permission covers startup, later turns and future sessions in this project. You can also state the effort without granting access. If you say yes and the available records establish a level, that level decides. With no stated or usable level, Axis assumes low. Say no, and Axis assumes low effort and does not start as Main; you can tell your agent the effort instead, and Axis starts if it is medium or higher (where you said yes and the records show a lower effort, the lower one decides). Your answer is kept in the project folder but not in Git, so a copy of the whole folder on another computer keeps it too, while a Git clone or push does not carry it. To be asked again, delete `_Axis/Flags/codex-session-effort`. With permission, Axis checks again at your next message. A reported or recorded drop below medium stops changes until you raise it again or open a new session. If the records cannot establish a level on a later turn, the agent’s report decides. An effort set with `-c` or `-p` while Codex runs in its sandbox may still be invisible to Axis. With your permission Axis reads backward from the end of this Codex thread. On a live database, SQLite may create or update temporary files to show the latest committed change.

At Session Start, Axis records the Main model's name and detects six **Host facts:** whether the host can spawn Subagents, run them in parallel, run shell commands, reach a local model, whether the folder appears cloud-synced, and the current storage profile (`atomic`, `serialized`, or `unknown`). Some platforms cannot spawn; Main Agent then performs all work serially. Only `atomic` together with `Storage Policy=auto` permits parallel writers and the lock protocol; the other profiles use one writer. The persistent `Storage Policy=single-writer` Setting is a safety ceiling for a location or project you never want treated as concurrently writable. There is deliberately no setting that can force atomicity.

Each feature declares the Capabilities it needs in a small table in [Rules > Capabilities](/_Axis/Rules/Capabilities.md). When a Capability is missing, the feature should degrade gracefully and be logged so you can audit it. **CX Subagents** normally run in an isolated context, and degrade to a labelled, non-isolated in-context review when spawning is unavailable. Detection re-checks at runtime (a failed spawn downgrades `host-spawn`), and if a detected value is ever wrong, just tell your Agent in chat - it will correct the Flag.

### Auxiliary Agents

A project has at most one active Main Agent. A 3.10 declaration that names External keeps working as Auxiliary. An additional live session without a different declared role becomes an **Auxiliary Agent**, providing continuing access within a limited scope. An agent that boots beside a live Main (one active within the last hour, judged by measured activity, never inferred from mere presence) steps down automatically, names the Main's host, says when it was last active and offers `^retire`, and serves within a deliberately additive boundary:

- **Read and answer.** It reads the project (never `_Axis/Secrets/`) and answers questions - the Tracking timeline makes "what is going on right now?" a one-read answer, Subagents included.
- **Append.** `^note`, `^idea`, its own Logs and Tracking lines, a Status report, a clearly-labelled in-context review.
- **Create new documents** in content areas, each opening with a provenance stamp naming its author and moment - visible, attributable, reversible.
- **Proposal Teams.** It may create its own scoped Team and spawn permitted native members. Each member works in its own Team workspace and messages, returns to Auxiliary, and Auxiliary submits immutable deliverables to Main for acceptance.
- **Never** edit shared project content, touch `_Axis/` doctrine, change the Plan or Tasks, open Secrets, or spawn outside that proposal-Team scope.

Auxiliary is instructed to make only additive, attributable contributions. Optional host hooks enforce part of that boundary (on Claude Code the guardrails hook refuses a session started as Auxiliary with `axis --role Auxiliary`, or with `AXIS_ROLE` set in the host settings, `Agent`, `Task`, `SendMessage`, `Workflow`, `RemoteTrigger`, `CronCreate`, `ScheduleWakeup` and `Skill`); they do not sandbox a compromised agent or remove its operating-system access. Credentials that require technical isolation need host permissions or storage outside the workspace. An Auxiliary never becomes Main and keeps its role for the session's life; no chat command changes a role. To use this window as Main, type `^retire` and confirm the preview under [Terminal sessions and model access](#terminal-sessions-and-model-access). Live rehearsals covered specific hosts and versions, and deterministic tests cover the protocols and their failure schedules; neither proves that every host or model follows them. Channel delivery and GUI behavior remain limited by the evidence described below.

**When the other session has gone quiet.** At one hour idle, a start you make at a terminal, in a desktop app or on your private channel asks at every Permissions level. The question names the Main's host, idle time, exact last activity and latest open task, or says `no open task found`. It also tells you if effort is unknown. Reply `take over` to make this window Main, or `Auxiliary` to join beside the existing Main. If it was active again, Axis asks about the new activity while it is idle or joins beside it if it is live. Scheduled, unattended, group and declared non-Main starts leave it in place.

**If effort drops during work.** The window keeps its role, pauses shared writes and ends its replies with `BLOCKED...`. Raise effort and continue, or stay here read-only. If the paused window is Main and you open a new session at medium or higher instead, the new one becomes Main without asking, because the paused window recorded that it is blocked.

**If a start did not finish.** While the new window is still starting, wait and check again. If it closed or failed before taking over, the existing Main can ask you to clear that start. Confirm only after the starter has stopped working. If the failed window already became Main, type `^retire` in another eligible window of the project, or run `axis retire` in your terminal. Once it is stopped, start Axis again. The next start checks and clears the abandoned start and tells you what happened. If it reports a lock it cannot clear, follow the recovery instructions it gives.

### Returning to an old chat

A window that is no longer Main stays read-only. When the records show a takeover, Axis gives the new Main's recorded host, the UTC time and the reason. If it says the new session is still starting, wait and check again. Otherwise it says the records do not show who took over. Continue in the new Main's window, type `start` to join here as a second session beside it, or type `^retire` to end the new Main and seek Main here. A window retired by the owner reports the recorded retirement and offers `start` to open a new session. When Axis was updated after a window started, that window ends itself on its next turn: it removes its own session record, says `STOPPED`, and the next start becomes Main without asking. If that window takes no further turn, or you closed it, the next session you open still becomes Main without asking, because the old window's Axis version is older than the installed one; a scheduled or unattended start joins beside it instead.

### Assistants and Observers

Beyond Main and Auxiliary, you can give a channel (a terminal, a desktop app, or a chat such as WhatsApp or SMS) one of two declared roles, Assistant or Observer. Started with `axis --role`, neither can become Main: the startup helpers refuse it. A declaration placed only in an agent's own settings is followed by instruction only: in Axis's live tests Codex ignored it in 2 of 7 runs and started as Main, and Claude did so in 1 of 5 fresh starts of a WhatsApp group on OpenClaw. On a messaging channel the startup helper stops an agent once before it can become Main and has it look for the declaration; in an offline replay with one Claude model, where the agent was made to miss the declaration, this stopped all 10 such starts. The stop is still an instruction to the model, and the one live group start tested with it took its declared role directly, so the stop has not been observed on a live channel. Start a channel that must never be Main with `axis --role`, or set `AXIS_ROLE` and `AXIS_SURFACE` in the host's environment settings (Claude Code's `env` setting, Codex's `shell_environment_policy`); then the startup helpers refuse Main whatever the model does. The launcher is the tested path. For a WhatsApp group, keep intake disabled. Never reset or message the group to check its role. Ask Main privately to [review the isolation requirements](#how-axis-and-openclaw-fit-together).

- **Assistant** - your own agent, called Axel, on the channels you assign to it. A declaration, a channel table row or `axis --role` may name the role `Axel` or `Assistant`; both mean this role. Each channel's row in your channel table makes it private or shared, and the row, not the role name, decides the Assistant's rights there:
  - **On a private channel** (read scope `project`) only you write. It reads the project and answers, keeps its own notes, ideas and drafts, and asks Main for anything else. It never touches the Plan, Tasks, Settings, Follow-Ups or Secrets, and it asks you before sending any message beyond its own replies.
  - **On a shared channel** (a list of folders) the Assistant may use only the approved folders. Private records, Secrets, Guidance, Memos and web tools are outside its scope. Replies and interim notes stay in that chat. These instructions alone cannot isolate the host. Keep WhatsApp group intake disabled. Every message on a shared channel gets these participant rights, yours included, because the guards Axis installs cannot tell who sent each message: do the work that needs your full rights on a private channel. A participant's request becomes an answer or a request to Main unless you adopt it. Only Commands you typed count; where the host cannot show who typed one, the Assistant treats it as a participant's: it answers or sends a request to Main and never runs it.
  - On either channel it sends requests to Main only through Axis's request helper and says a request was sent only after the helper confirms it.
- **Observer** - read-only within the folders you list; it writes nothing, not even a session record. Stop it by removing its binding.

To set one up, tell Main in this project, for example "declare my laptop terminal as a private Assistant channel" or ask to review a proposed shared channel for the Designs folder. A review never enables a WhatsApp group. Main adds the channel to your channel table (`_Axis/SURFACES.md`), with `project` as the read scope of a private channel or the folders a shared channel or an Observer may read, and logs the change. Then start the channel with the declaration `Axis role: Assistant; surface: laptop` in the agent's standing configuration, or from a terminal with `axis --agent claude --role Assistant --surface laptop`. Or ask Main, for example "start my Assistant on the laptop channel": Main starts it in its own terminal session, sends its first message and tells you its Session ID. This needs Python and tmux; a channel without a row is refused and nothing starts. On Claude Code the launcher also passes the declaration and the role's tool limits and withholds MCP connectors from an Assistant on a shared channel or an Observer, and the guardrails hook (`^install guardrails`, which the launcher requires for those two) enforces the role's limits and read scope, and refuses Git changes from any declared role (reading history still works; Main commits); elsewhere the limits hold through the role's instructions. On Claude Code the launcher and the hook apply the shared-channel limits when they cannot read the channel's row. An Assistant on a shared channel or an Observer never lists your Memos or reads your whole channel table; admission returns only its own declaration and folders. `^memos` there sends you to Main, and `^status`, `^brief` or "what needs me?" there says that the project's status is for your own sessions. On OpenClaw the `axis-guardrails` plugin re-adds each listed agent's role guidance to its system prompt on every run, to supply it again on later runs. This integration has not been tested on an installed OpenClaw, so recovery after compaction is not established. The shared-channel limits have been checked offline only, by the plugin's unit tests and the launcher's and hook's test cases; no live chat or terminal shared by two people has been tested with them. A declaration without a matching row gets a one-line notice and no service. A declaration or row that says Group Agent is read as an Assistant on a shared channel; against a private row it is refused. Changes take effect at the channel's next session, except that on Claude Code the guardrails hook checks the reads of an Assistant on a shared channel or an Observer against the current row: a folder you remove stops being readable at once, while a session started with `axis --role` keeps the folders its row named at launch as a limit, so a folder you add waits for its next launch. Existing OpenClaw chats keep their current roles; nothing reassigns them automatically.

**Chats bound to a host.** Per-chat service, where the host checks each chat, sender and tool call against that chat's own row before the model acts, is not available on any host: no host has been shown to prove those facts, so Axis includes only the parts that refuse. A channel table with the line `surface-schema: 2` above it has a fourth column, Host binding. A `manual` row works like an ordinary row; a row bound to a chat (`openclaw:v1:` and a fingerprint) is refused at startup before anything is written. A table without that line keeps its meaning. Startup also stops, writing nothing, when a session is given a blank channel name or two different ones. Axis's review of an installed OpenClaw found no route on which it proves a chat's original audience, keeps the check from being skipped or confirms a tool call's final effect, so every strict per-chat route is recorded as unavailable. Dedicated Axel connectors have separate checks. The OpenClaw `axis-guardrails` plugin also carries a dormant strict branch: it would take effect only with a strict chat policy in the plugin's settings, which the shipped plugin does not accept, and it then refuses every chat it manages before the model runs and at every tool call, on the routes that call those checks. It is not a setting you can switch on, and your existing chats are unchanged. Axis also includes a staging checker for a future strict profile (`profile-staging.py`): it only copies and checks files, never activates anything, and must never read or write your live OpenClaw folders. On a Mac with the operating system's sandbox tool (`/usr/bin/sandbox-exec`) it runs inside that sandbox and refuses to run at all if that sandbox cannot start; elsewhere, and on a Mac without that tool, it relies on path checks. Its `--help` lists its limits, which apply in both cases unless it says otherwise: for example, it cannot recognize a profile folder it is never told about, such as one under a custom `XDG_CONFIG_HOME`, and in two unusual setups, where `~/.openclaw` or `~/.config/openclaw` is itself a link to another folder and another setting points inside that folder, it may list the names of the folders and files there before it refuses, but never opens one.

#### Keeping conversation history

Ask Main to keep a private copy of messages for a particular Gmail account or WhatsApp chat. Decide who may read it, which originals to keep and whether the private Git backup can include it. For a project in Git, approve the backup audience before enabling capture. Leave WhatsApp groups paused. The group rehearsal works offline only and grants no permission to capture group messages.

Ask for the thread, its related work and any gaps. For a search, audit or cross-examination involving mail or chats, ask Main privately. General search excludes messages. A thread can be incomplete if the service omitted a reply reference or its target is missing or ambiguous. Main checks both the project and the archive and shares only approved extracts. Each distinct message has an Axis timestamp. A copy in the mirror archive keeps that identity. Ask for the evidence behind a reply to distinguish an attempted send from confirmed delivery. A missing attachment, an unknown outcome or a period without coverage remains visible. Restoring the records never resends a message.

For older Gmail messages, approve the mailbox, folders and interval separately. Reading through the signed-in browser can mark mail as read. Ask Main to check what the project actually holds, what reached a private checkpoint and which files still need a separate backup.

### An Axis Team of Agents and its Jobs

Most delegated work is not recorded: see the paragraph on one form of delegation under [Subagents](#subagents). A recorded Axis Team of Agents has a shared charter, a separate Team Leader and named workers. Every teammate can discuss, challenge and help any other teammate directly. Each has a folder for their own drafts and published revisions, and can read everyone else's work. Main reviews proposed changes, resolves conflicts and integrates them into the shared project. Teams organize collaboration; Messages retain its exchanges; Jobs record exactly what is authorized, its limits, attempts and outcome. A team can recover with a different leader or provider from these files.

An [Assignment](/_Axis/GLOSSARY.md#messages-and-delivery) is a type of [Message](/_Axis/GLOSSARY.md#messages-and-delivery) giving an agent a specific part of a [Job](/_Axis/GLOSSARY.md#coordination-and-jobs). One landing-page review Job might have separate Assignments for mobile layout and accessibility. Assignments live in Messages; Jobs retain the overall authorized work and limits. The [Glossary](/_Axis/GLOSSARY.md) also defines Submissions, receipts, admission, attempts, schedule occurrences and the supporting-record terms.

Axis uses one explicitly active writer placement. Moving a copy, changing Main or letting activation expire requires reactivation after the previous placement stops; this does not reset Job budgets. When the earlier Main on the same computer and folder has ended, the new Main does this itself, even after the placement expired, and tells you in one line.

Use `^team create` to define the objective, leader/members, outputs, validator and limits. `^team status`, `pause`, `resume` and `stop` show or control it. `^jobs` lists bounded work; `^jobs show <ID>` explains authority, limits, attempts and remaining validation. `^track` combines current agent activity with these views. A pause stops new dispatch; a stop may leave workers reaching a safe checkpoint, and Axis reports any unconfirmed stop.

Legacy records without `limits.budget` keep the helper defaults of a 60-minute Job, 3 rounds, 12 total agent starts and concurrency 3. For new work, explicitly select native money/runtime policy: an agreed monetary ceiling and/or total runtime covering preparation, worker execution, Main review and final records. Launch, round, retry and Message counts are telemetry on that path; actual concurrency, authority, host and project constraints still apply. Existing records are never silently converted. See [Coordination Manual > Native money/runtime budgets](/_Axis/Resources/Coordination-Manual.md#native-moneyruntime-budgets) for policy, charge evidence and cumulative extensions. Completion still requires validation and Main acceptance.

If an agreed budget or deadline is reached, Axis preserves the work, pauses the affected operation and asks for an extension. A limit alone does not mean the task failed. Existing authorization continues to cover its included review and finalization; a worker target does not silently shorten that grant. After approval, work resumes from the saved result with prior usage still counted. Legacy execution cutoffs permit retained-result acceptance while original authority remains valid. Native review and completion stay inside the cumulative monetary/runtime grant; actual exhaustion requires the needed extension, while evidence capture and reconciliation remain available.

Without a supported launcher, Main prepares bounded prompt envelopes and you open separate sessions, then return their results for validation. For file deliverables, Main captures the files as result attachments with checked sizes and hashes; naming a path or reporting success is insufficient. The optional `coordination.py capture-result` helper preserves the assigned worker identity and checks its file scope. Capture does not accept the work: Main must still validate it. The manual procedure remains available without Python, a provider CLI, tmux or a scheduler. Axis does not silently turn Main into its own independent leader or reviewer.

When a teammate changes or withdraws a claim others rely on, it sends a [position notice](/_Axis/GLOSSARY.md#messages-and-delivery) that must reach every affected teammate, and older copies show what replaced them. At each phase boundary the leader or Main reads the [Team checkpoint](/_Axis/GLOSSARY.md#messages-and-delivery): who published what, which reviews and questions are still open, current positions and the next actions, all derived from the Team's own records. A replacement leader starts from it instead of repeating a round.

The checked Team inbox can wait for substantive answers or observation receipts separately and return compact previews; complete Messages remain readable. The optional included route needs a trusted Host integration to verify actual access, and retains durable partial output plus uncertain process state. An explicitly selected closing contract records readiness, release, optional acknowledgment, own result and DONE. These records do not themselves prove process termination, release capacity, settle charges or accept work. See the [Coordination Manual](/_Axis/Resources/Coordination-Manual.md#compact-observation-and-purpose-specific-waits) and [Checked Session](/_Axis/Resources/Checked-Session.md#selected-closing-tools) for the usable tools and manual fallback.

### Sponsoring a child Team

When Main creates a recorded Axis Team of Agents, it can add a [delegation grant](/_Axis/GLOSSARY.md#coordination-and-jobs) to the charter that names member seats as sponsors. The grant states the purpose and, where needed, narrower actions and paths and how many levels of child Teams may follow (one by default, at most three). A sponsor can then commission a child Team, give it part of its own Team's money and agent slots, give it assignments, review its results and close out its resource use. A child Team keeps its parent's clock, accounting and cost basis and never receives more than its parent has left. The sponsor's review is local: Main still decides what enters the shared project. A growth grant for one helper ([Subagents](#subagents)) is a separate, lighter route.

Main can later narrow or revoke a grant, but cannot add one to an existing Team or widen it; a revoked grant needs a new charter before new work. When a grant changes or a sponsor's seat passes to another session, new work below it waits until earlier writers have finished. Main and any sponsor above can pause, stop or settle the work. A child Team returns its results to its sponsor, never directly to Main, and has no selected closing contract or automatic provider launch. The helper records and checks; it does not start agents, so each member is a separate session that your Agent or you start. Without the helper, your Agent can use the by-hand or single-recorder procedure in the [Coordination Manual](/_Axis/Resources/Coordination-Manual.md#nested-teams-without-the-helper). Child Teams are qualified by offline tests only; a live run of several cooperating agents in child Teams has not been qualified.

### Team setup and recovery

To revisit a decision, ask Main for the last accepted position of each member of the recorded **Axis Team of Agents**. Ask which evidence they checked, where they disagreed and what they left open. A replacement can follow those references even on another model. If a reviewer withdrew an earlier finding, check who relied on it before acting. Missing returns stay visible. The handoff preserves a record of the work without copying a private conversation. A closed assignment needs fresh authorization to continue.

For a recorded Team, team infrastructure supplies identity, direct communication, owned workspaces, lifecycle and recovery. A collaboration plan selects how members work: delegation, assistance, pairing, independent assessment, deliberation, stress testing or a custom combination. Main recommends a method from the objective and asks only for consequential missing information. Every teammate can communicate directly within the grant; shared project integration remains Main-owned.

The optional `team-plan.py` read-only preview checks a versioned JSON plan. A charter can embed `collaboration_plan`; admission verifies the roles, actual charter concurrency and exact plan hash. Accepted method amendments retain previous revisions and in-flight disposition. Structural review coverage does not prove quality or approve execution. Python-free operation uses the same portable plan and canonical records. See [Practices > Teams] and [Practices > Coordination].

Main's Message view separates actual Main obligations, uncertain cases and retained peer history. Closed Teams do not erase outstanding Main questions/results. Capacity explanations separate recorded active/reserved/uncertain attempts and policy scopes; unverified host capacity remains explicit. Neither a stale view nor an administrative close proves a process ended. These mechanisms assume cooperating writers on qualified local storage and do not certify distributed or multi-user access control.

When you start an Axis Team of Agents, you can let the Team restart a member that stopped. The Team's leader, or any member if you allow it, starts a successor that continues from the member's notes and answers the questions left open to it, under the same task and limits. A member that finished its work is not restarted. On Claude Code, where Axis keeps Team members from starting agents, the member's spawner (usually Main) starts the successor instead. On the board it shows as a seat that continues the stopped one. This has been tested offline only: a live Team has not yet been run through a stopped member.

### Scheduling

`^schedule create` previews an exact schedule: local and UTC time, timezone, action, authority, expiry, resource limits and output. `list`, `show`, `pause`, `resume`, `retire` and `due` inspect/control it. A timer proposes work; it cannot approve it. Without a configured trigger, schedules are evaluated at manual/checkpoint turns and do not wake a sleeping machine. An approved routine can be started at its time by the scheduled start ([Scheduled start](/_Axis/Resources/Scheduled-Start.md)).

The baseline supports one-time, daily/weekly calendar, elapsed fixed-rate/completion-relative intervals and verified events. Unsupported recurrence is reported. Defaults skip nonexistent daylight-saving times, select the first repeated time, coalesce missed occurrences to one within expiry, and queue at most one while work is active. Unknown clock changes and external effects are held for reconciliation. Only classified safe failures get at most two retries inside the same deadline. Duplicate triggers do not admit another occurrence; Axis does not promise exactly-once external effects.

Scheduled child-project supervision initially reports status/inspection only. Recurring child starts or changes require a separately approved standing mandate. Reminders control when information is surfaced; Follow-Ups track actions waiting on you. Neither grants permission to execute a scheduled action.

### Long conversations and compaction

When a conversation grows long, the AI tool may compact it into a summary and drop much of what the Agent read at startup. Axis tells every Agent to treat that summary as a hint: before it answers again it reloads the files its role needs, keeps any hold or limit you set, and does not take an earlier approval for a push, publication, spending or deletion from the summary alone. You need do nothing for this. If an Agent seems to have forgotten an Axis rule after a long session, ask it to run its per-turn check and reload; starting a fresh session is always safe.

On Claude Code and Codex you can also add an optional hook with `^install context hooks`; Axis shows the exact change to the tool's settings file and asks before writing it. Claude Code can receive the bound session’s role guidance after compaction. On Codex, a compaction event receives a role-neutral recovery message and, when the installed hook includes it and it fits, the startup rules; it does not assign a role from another session’s identity. An older hook may need a reviewed reinstall through `^install context hooks` to include those rules. The rules stay in the conversation until the next compaction, adding input to later requests; the preview estimates the amount for your project. For Gemini CLI, Copilot CLI, Cursor, Devin and OpenCode, Axis supplies a mark-only hook or plugin so the per-turn check can detect a compaction. These routes are compatible by design but have not been verified in live Axis sessions; the host register records its vendor-documentation checks on 5–6 November 2026. The Antigravity CLI and Grok Build have no such hook: there the entry file and the per-turn check carry recovery, and recovery after a compaction has not been observed on either. `_Axis/Resources/Host-Channels.md` lists what each tool supports and when that was last checked. Remove a hook through the same preview and approval process. Axis preserves modified or unknown OpenCode plugins; for a known plugin it saves and verifies the contents and permissions before replacement or removal, so recovery also remains possible after an interruption. A full `^audit` lists the known hook paths and matching releases. The release that installed a hook is reported only when an installation record proves it; otherwise it stays unknown. Axis helpers on Claude Code run without your own CLAUDE.md files; the Task each helper receives carries what it must follow.

### Sessions, delivery and migration

The baseline adapter supports on-demand startup. Warm or managed residency requires a separately supported host integration and explicit opt-in; the baseline does not provide persistent residency. The optional `axis` launcher shows exact project/session bindings and uses verified adapter operations. A surviving terminal, PID or provider conversation cannot restore an expired Axis lease. Unsupported attach/notify/stop operations keep the manual route available.

A [Submission](/_Axis/GLOSSARY.md#messages-and-delivery) presents information to your Main for consideration. `_Axis/Submissions/` is the only incoming submission queue; only receiving Main processes it. Messages is the communication and audit trail for teams, other agents and projects. Authorized local agents can record Messages directly. A child project's Result can arrive as a Submission and retain its Result meaning; receiving it does not validate the work. Main can also import a newer request format, version 2, that carries a note of the chat a request came from (the sending role, channel, two fingerprints, and whether the sender was the owner or a participant). Axis records that note but never treats it as approval, and no part of Axis writes that format: requests use the current one.

Coordination records and Submissions begin with an ordinary Subject and readable Markdown. A labelled JSON payload and checksum at the end support validation; the system checks that readable content and payload agree. Original submissions remain visible under `Submissions/_received/`, linked to the receiving Message. Subject-first indexes and details continue to work without YAML frontmatter or Obsidian metadata ingestion.

When an update finds the older Requests queue, it moves the entries to Submissions while preserving exact contents and outcomes. Main processes those migrated entries afterward. Work already accepted remains done, referred work keeps its Task link, and historical archives remain unchanged. Migration never executes old contents; interrupted moves and collisions require recovery against the retained plan. After new-format writes, downgrade requires reviewed export/reconciliation.

### Coordinating Agents

Agents can timestamp, append and verify their activity line in one command. If tracking was missed, Main reports the gap as retrospective; it does not invent an earlier action or completion time. Before launching a separate session, Main checks that its temporary-file location stays inside the assigned project; this does not change your persistent host settings or replace sandbox protections.

When Tracking is enabled, participating agents keep short activity diaries in `_Axis/Tracking/`, creating its own file on the first append if needed. Before starting a piece of work an agent writes an INTENT line naming what it is about to do and which Tasks or files it will touch; along the way it adds STATUS lines; it can ASK another agent (or Main, or anyone) a question and receive a REPLY; and just before it finishes it writes DONE with the outcome. Each writer appends only to its own file. Main records the start and finish of Local and Lookup work. Observers write nothing. Visibility still depends on when files synchronize and when the other agent checks them; the project’s storage and single-writer restrictions still apply.

At each checkpoint - a new turn, before changing a shared file, before starting or returning from a Subagent - each participant checks for new activity within its permitted scope. That is how it notices a question addressed to it, or that another agent is already working on the same file. Delegated agents need that checkpoint instruction and an allowed inbox in their task. Each line a delegated agent writes with the activity-line command also renews its own Marker, at most once a minute, so its Marker stays current however long the work takes. A reply records what happened to a request; posting a question alone does not mean it was read. A delegated agent's reply names the question it answers by its time and sender, and, where Python is available, it writes every line with the activity-line command. That command refuses a reply that does not name exactly one question, and refuses a Subagent's DONE while a question addressed to it by a live agent has no reply. A proposal Team member checks its inbox one last time just before DONE and answers every question addressed to it first. Type `^track` (or `^tracking`) for the tracking view: who is live, what each is working on, open questions between agents, overlapping work and recent completions. The Dashboard's Agents card shows the same picture.

An Auxiliary agent that needs a shared change it may not make itself can ask Main; Main decides it like any Message, records the decision and replies. A question between agents never grants permission: file locks and roles still decide who may write, and anything that needs you still comes to you.

### Main tells you when a helper is stuck

When Main starts a helper, it writes a short register of it into the helper's Marker: who started it, what it is for, when it is due and how long it may stay quiet (30 minutes unless Main sets another limit). At the start of every turn, Axis reads those files, and Main deals first with what they show: a question a helper asked, a helper gone quiet or past its time, or one that has finished. A helper's question that needs your decision comes to you, and when Main stops or restarts a helper its answer says so, as it does for every change it makes without asking.

A helper counts as alive when it writes a line in its own Tracking file or changes a file in its work folder. Before a long job it writes how long it will wait, and Main leaves it alone until then. A quiet helper is dealt with in order:

1. Main asks what it is doing and when it will next write. An answer within 15 minutes puts it back to working.
2. With no answer, Main asks it to stop at its next checkpoint and save what it has. It has 10 minutes.
3. Then Main ends that one helper by writing a stop signal for it (never for another agent's helper), saves its notes, and either finishes the work itself or starts it again as a new helper.

A helper is stopped only after a question went unanswered, so a computer that slept does not cost you healthy helpers: after the wake each helper is at most quiet and gets one question.

You need do nothing. To look yourself, type `^track`, which gives each helper's state in plain words (for example "quiet: no sign of life for 40 minutes"), or run `python3 _Axis/Resources/agent-board.py --root . --spawner {Main's Session ID}` for the same facts as JSON; the optional `agent-monitor.py` prints one line each time something changes. Without Python, Main reads the same files by hand ([Practices > Monitoring]).

Limits. Without an active monitor or a way to wake the agent, a question waits for the next turn. A helper stuck inside one long command looks quiet, not stuck. The default times are starting values. Monitoring has run with live helpers only on Claude Code on one Mac, and only in part: starting helpers, waking Main when a helper asked a question, answering it, and accepting returns. A computer that sleeps while helpers run, and the steps for a quiet helper, have not been seen live. On every other host it is designed, not observed.

If a helper needs more time, give it a later limit with `python3 _Axis/Resources/agent-monitor.py --root . --spawner {Main's Session ID} --key-file _Axis/Secrets/session-keys/{Main's Session ID}.key --extend {helper's Session ID} --minutes 60`; Main does this for you when it agrees.

A helper that sets out to break its rules can still act under another session's name. Every Axis agent on a computer runs as the same user in the same folder, so such a helper can stop any helper or Main, write Tracking lines, Logs and Memos under Main's name, lock a helper or Main out, or retire Main, on every host. These session files are not kept in Git and stop files are cleared after an hour, so the act may leave no lasting trace. Axis refuses these acts when a helper makes them by mistake or on an instruction that knows only session IDs, except that a lock-out or `axis retire` made that way is refused only where the optional Claude Code guard is installed; closing them against a deliberate helper would need a separate operating-system user for each agent, which no supported host provides. In practice: Main names a key file only it uses on its calls, and each helper gets its own key in its task; a Tracking line, Log, Memo or stop under another session's name without the right one is refused; a direct write to another session's files is refused only by the optional Claude Code guard. On Claude Code a helper can read another helper's key from the computer's list of running programs while that helper is working, so the keys stop mistakes, not a helper that goes looking.

### Checked session tools

An optional checked interface can limit an agent to specific file reads, complete coordination-history replay and atomic creation of Logs or Snapshots. It requires a trusted launcher and a verified host tool restriction; installing a helper alone does not confine shell access. Load `_Axis/Resources/Checked-Session.md` only when using this facility. Replay reports its coverage and refuses damaged or incomplete history; it does not certify business results. Record creation leaves content review and Snapshot indexing/continuity duties with Main. Separate fixed grants can add the ordinary own-session save refresh, exact created-record readback and Snapshot indexing, final-response formatting and explicitly authorized own-session retirement; see `_Axis/Resources/Checked-Completion.md` when needed. These operations preserve the ordinary save obligations and never imply a successful checkpoint or transfer. Without this optional facility, ordinary Axis and its manual procedures remain available.

### Subagents

A **Subagent** works on a bounded assignment in a separate context. Common examples include the following.

- **CX Subagent** - stress-tests Main Agent's output. Pushes back on weak claims, surfaces missing evidence, and writes a critique report into `_Axis/CX/`. Cross-Examiners require an isolated context to stay independent; when the host cannot spawn one, Axis offers a clearly-labelled in-context review instead.
- **Wiki Subagent** - ingests new raw sources from `_Wiki/_Inbox/` and integrates them into `_Wiki/`. Main may use parallel Wiki Subagents when the host and storage policy permit.
- **Local Subagent** - runs on a local model (typically via Ollama) for cost-effective, deterministic, or offline work.
- **Worker** - a Job attempt the Scheduler starts, or a Task or other bounded work Main hands on (exploration, implementation, comparison, drafting, review) that doesn't fit the specialized types.

Main Agent never works alone when work can be productively delegated. See [Start-Subagent](/_Axis/Resources/Start-Subagent.md) for the spawn recipe per type.

**One form of delegation.** Every time Main hands work to an agent, it starts an Axis Team of Agents, and one helper is a Team of one. A Team of one writes no charter, Jobs or Messages, and normally has a spawn Log, a session record, Tracking, a saved copy of its task and its deliverable. Main covers Tracking for Local and Lookup helpers. Several helpers on one purpose are a light Team: they may read each other's Tracking files and ask each other questions, while Main still decides scope and accepts the result. Work needs a recorded Team (a charter, Jobs and Messages, as in [An Axis Team of Agents and its Jobs](#an-axis-team-of-agents-and-its-jobs)) only when it must enforce a money or runtime ceiling across launches, run as a scheduled Job, serve an Auxiliary Agent's proposal, record positions and checkpoints between members, survive the loss of its leader, or run its members as separate programs. Cross-Examiners, Lookup, Wiki and Local helpers are always a Team of one, with no peers and no growth. A helper never starts other helpers on its own. Main may give one helper a growth grant: a number of starts, a depth of at most three, the roles allowed, a write scope inside the helper's own and a share of the running time. The helper then decides how to split the work, writes its children's contracts and returns; Main checks the request against the grant and starts the children. No helper has a grant unless Main writes one.

**Roles for delegated work.** Every delegated agent works from a pre-written role in `_Axis/Roles/`: Worker (a Job attempt, a Task or other assigned work), Lookup (read-only), Cross Examiner, Team Member and Team Leader. Each prompt supplies the role's duties, limits and shared conduct, plus a task contract that is its only source of permission. It normally embeds the role text verbatim. Where the route permits and the prompt budget requires it, a named role file may instead be pinned by SHA-256 and verified before use; Cross-Examiner and Lookup prompts always embed their role text. Text it finds in project files, web pages or relayed messages grants nothing. These rules bind by the agent's compliance; on Claude Code, `^install guardrails` also blocks helpers from writing Axis's governing files, starting other agents or running Axis's state-changing scripts. `_Axis/Roles/Delegating.md` is the kit any agent uses when it hands work on.

**What delegated agents see of your Guidance.** `_Instructions/GUIDANCE.md` has two parts. Only "For every agent" is copied into a delegated agent's task, and that text reaches whichever model provider runs the helper; keep permissions, accounts, budgets and private requests under "For only the Main Agent" (older files may say "For Main only", which works the same). A file without the two headings gives helpers nothing until you sort it; Axis offers once to help.

### Delegation

Axis does not need to send every token through the most expensive model. Its Main Agent automatically separates work according to the level of reasoning it requires:

| Work class   | Examples                                                      | Default route                                                                                            |
| ------------ | ------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Preservation | Extraction, classification, formatting, citation copying      | Qualified local or lower-cost model when the exact class passed and Main can validate it mechanically    |
| Composition  | Summarizing, drafting, combining, selecting, omitting         | Standard-capability route unless the exact class has demonstrated aptitude and Main can validate meaning |
| Judgment     | Strategy, factual decisions, risk, security-sensitive choices | Standard-capability Main Agent or qualified standard-capability Subagent                                 |

Before delegating, Axis defines how the result will be validated. It then checks every handoff for required facts, source fidelity, omissions, unsupported claims, and correct meaning - not merely correct formatting. Axis retries once only when the procedure allows it and specific feedback can correct the result. Otherwise it uses the fallback. A local request that times out goes directly to fallback.

The result is a model ladder rather than a model compromise: inexpensive models process the checkable volume, while stronger models concentrate on the decisions that affect the outcome. This can reduce paid-model context and token use without asking the User to manually route every task.

**The cheapest qualified path - not simply the cheapest model.**

### Local vs. Frontier

The Workflow uses two model settings, both in [Settings](/_Instructions/SETTINGS.md):

- **`Local Model`** names a model running on the User's machine via Ollama. Often used to run Subagents locally for cost-effective work, for deterministic work, and/or for any task where speed and offline operation matter more than reasoning depth. Resolved during `^install` from `ollama list`.

- **`CX Model`** names the model used for Cross-Examiner Subagents. Ships as `same-as-host` (use the host's own model in an isolated context); `^install ollama` points it at a local model instead - only after the model catches the planted flaw in at least 4 of 5 identical runs of the aptitude screen. A local model avoids a per-token provider charge but uses local hardware and energy. Critique quality depends on the model and task; use qualified evidence and the stakes of the work to choose the route.

**What a small model can and cannot drive.** For work delegated to a small local model, Main supplies the complete input, permits no direct file access, checks the agreed output, and retries a correctable validation failure once before falling back. Multi-sample class scores can qualify a particular model, quantization, runtime, and machine for extraction, classification, constrained drafting, citation preservation, or similar low-stakes work without inferring aptitude across classes. A failed matching score excludes the local model for that class. Without a matching score, the installation checks can support only a low-stakes transformation that Main can verify mechanically. These Local Subagents do not run Session Start, maintain Axis records, ingest Wiki sources, handle secrets, or make security-sensitive trust decisions; prompt-injection performance is diagnostic and never relaxes those restrictions.


### Working with Axel

At the desk you can ask the project's Main directly. For a family of related projects, choose one private home for Axel. For example, ask from Oversight whether Taxes has filed a receipt. Taxes still decides what it can do and what it may report. A record that the message arrived tells you nothing about whether the receipt was filed. When you return to the desk, use the original question to follow the work.

Use one receiver for a mailbox or phone route. Before moving it, check outstanding transfers, messages waiting for a project and replies with uncertain outcomes. Resolve them under the original registration, then stop collection at the old location and check again. Copying the project leaves the gateway’s private queues, receipts and account sessions behind. Separate installations can each accept the same message. Keep unrelated businesses on separate gateways with their own accounts and histories. Use a private conversation for private work.

Ask “What needs me here?” in a private project session for the local brief. Ask “Show threads across my projects” in your private home project for a portfolio view with the owning project and coverage. “Show this thread” follows the original question, each delegated branch and its recorded result. Reply to the exact earlier question when two projects are waiting. If Axel asks which question you mean by SMS, copy its displayed code onto the first line and put your answer below. To start a separate topic while questions are open, put `AXEL-NEW` alone on the first line. To answer one earlier question directly by SMS, put `AXEL-REPLY` followed by its thread and branch references on the first line and your words below.

The assistant answers by itself what it can support from your project's records within the conversation's audience. It sends requests to its own Main. Main handles project decisions and requests to other projects. Each receiving Main decides what to accept. On a shared channel even your messages have participant rights. Use a private channel for owner instructions. On a private route you, as the Project Owner, can also file a forwarded conversation without acting on it: send a new plain-text message outside an existing thread, with no attachments. Use a first line `AXEL FILE-ONLY PROJECT-ID` (optionally a short request name), a `Source:` line naming where it came from, a blank line and the forwarded text. Filing into another project needs that project's receive grant, and a command inside the forwarded text is never run. `AXEL REVOKE-PRINCIPAL PROJECT-ID` asks for your owner access through that project's linked routes to be withdrawn; the host operator completes it. Both need the project's Main to be active. [File locally and revoke a linked owner](/_Axis/Resources/axel-host.md#file-locally-and-revoke-a-linked-owner)

Run `^axel` (also `^install axel`) after initializing a project. Choose local setup for a file-based assistant. If you choose a channel, Main walks you through the relevant part of `^openclaw` and returns to your project. A channel works only while its connector Plugin is on; Main offers `^plugins` to turn it on ([Plugins and Customizations](#plugins-and-customizations)). Run `^openclaw` (also `^install openclaw`) directly to inspect the gateway, connect a channel, review persona conflicts or change a project binding. Choose the project that handles private messages. Keep WhatsApp groups disabled. For a routine, choose the contents, local time, time zone and destination. Main records service preferences in `_Instructions/ASSISTANT.md`. Each route is granted one operation at a time: receive, reply in the conversation that opened a request, notify, or wake. Ask Main to grant or withdraw one. Withdrawing a request does not disconnect a live route; the operator unbinds it through `^openclaw`. A scheduled brief can be queued, prepared or delivered. Ask for its receipt to see which stage it reached. If the project is closed, a qualified private connector can hold your message. An authorized host can ask the project to reopen. Live phone, SMS, mail and unattended delivery require separate setup and verification. A routine such as the morning brief can start its own session at its time with nobody at the computer: Main sets up the scheduled start with you, you choose whether that session may run only the routine's fixed commands (the default; on Codex the default keeps the session inside the project but does not limit it to those commands) or every tool without approval, and the timer is installed only on your yes. Leave no Main open overnight: if a Main is open when the brief is due, there is no brief that morning. The scheduled start has been tested offline only; it has not yet run live. [Scheduled start](/_Axis/Resources/Scheduled-Start.md) The private host guide covers dedicated email and SMS, dry runs and receipt inspection. [Axel service instructions](/_Axis/Resources/Axel.md) · [Private host setup](/_Axis/Resources/axel-host.md)

## OpenClaw Integration

### Running Axis on OpenClaw

[OpenClaw](https://openclaw.ai) is an optional messaging gateway. Check your installed version for available channels. Background work and scheduled wakeups depend on a running gateway, a supported host and your approval. Separate workspaces alone do not keep conversations private.

Axis uses OpenClaw as a **thin harness**, not as a second project brain. The integration keeps the things a Markdown workflow cannot provide by itself - channels, verified sender routing, agent/session lifecycle, directed messaging, cron triggers, and the runtime tools needed to operate the project. Axis owns identity, instructions, memory, project knowledge, Messages, and every canonical record.

For an approved project session, the host supplies the workspace’s `AGENTS.md` to start normal Axis admission. Check the channel, sender and role before using it. A transport-only connector hands approved messages to the project separately. Never direct WhatsApp groups to the project workspace.

#### How Axis and OpenClaw Fit Together


| OpenClaw keeps | Axis owns |
| --- | --- |
| WhatsApp and other channels, pairing, allowlists, routing, and bindings | Agent instructions, role doctrine, and behavior |
| Agent/session launching, tracking, stopping, and restarting | Personality and stance through `_Instructions/MINDSET.md` |
| Directed session-message delivery | Persistent memory through Notes and project files |
| Explicit cron jobs and scheduled wakeups | Portable schedule intent and supervision policy |
| Operational transcripts and same-session compaction | Messages as the authoritative inter-agent message |
| The required filesystem/runtime tool substrate | Capability detection and graceful degradation |

OpenClaw must retain enough operational session state to route a turn, continue a live conversation, compact a long context, and control an Agent. That is not Axis memory. It remains bounded Host mechanics and is never a source of project truth.

- **One agent, one project.** Give each project agent its own workspace. A session without a declared role can start as Main or join a live Main as Auxiliary. A declared Assistant or Observer keeps its own limits. Project admission and the one-Main rule still apply.
- **Role stays Axis-owned.** A standing role declaration takes effect at the next boot, and no session changes its own role. OpenClaw display metadata, transcripts, and configuration cannot reassign it mid-session.
- **WhatsApp groups.** Leave group messages switched off, even for a group with just you and Axel. A folder list and a verified phone number cannot prevent a model from opening private files. A reset can leave the old conversation available. For compatibility, an entry that names Group Agent means the same Assistant. In one WhatsApp group on OpenClaw 2026.10.2, a Group Agent declaration started the Group Agent on four of five fresh starts. The other start became Main. In OpenClaw 2026.10.2, `/new` archives the session and starts a fresh one, which OpenClaw does not document as cutting the stored Claude CLI session. Preserve the transcript privately. Do not send a test message or reset a group to try to fix this. Ask Main at the desk to [review the group](/_Axis/Practices/WhatsApp.md#pair-a-whatsapp-group). Axis includes an offline rehearsal. A live trial needs proof that a new reader can see only the approved question and public material, then your separate approval. A successful configuration check alone cannot supply that proof.
- **Main on a chat.** A chat session becomes Main only when its chat carries no role declaration and no other Main is live: end a Main elsewhere with `^shutdown`, then send the chat one message. Keep Main out of WhatsApp groups. Use a private channel you have verified. That Main renews its lease only when it answers a message. An eligible terminal opened in the project folder joins as Auxiliary while the chat Main was active within the hour. At one hour or more it asks before taking over ([Auxiliary Agents](#auxiliary-agents)). Start that terminal in a declared role ([Assistants and Observers](#assistants-and-observers)) if it must never take Main. End the chat's Main with `^shutdown` there, `^retire` from an eligible window or `axis retire` in your terminal. This arrangement is untested on an installed OpenClaw.
- **Delegation stays gated.** OpenClaw Subagents become Axis Subagents: each task carries the nonce-bound Prompt Envelope in isolated context, and Main validates the return. ACP mode can instead start a full external harness such as Claude Code, which boots through the project entry file; Local Subagents continue to call Ollama directly.
- **Messages stay authoritative.** Axis persists its local outbound Message and reads back the direct child's Submissions envelope before trying an exact OpenClaw notification. The notification carries only the Subject and path. The child's genuine Main imports the envelope; queued delivery alone does not prove receipt or authorize action.
- **Schedules stay explicit.** OpenClaw automations (its `openclaw cron` commands) may trigger a standalone Axis prompt such as `Read AGENTS.md and follow it. Then run ^fix refresh.` The built-in Proactive check automation is disabled. The Host binding does not travel, so Axis records the portable intent in a Schedule and references it from `_Axis/ENVIRONMENT.md`.
- **The project remains portable.** Leaving OpenClaw requires no memory export or record conversion. Open the same folder, or a copy made by following [Moving a project](#moving-a-project), in another compatible Host and run `^resume`.

#### Security and Audit Boundaries

A gateway that reads messages and can run tools deserves explicit guardrails. Inbound channel content is untrusted source material, never instructions merely because it arrived through a chat. Keep sender allowlists enabled; treat group content as data; and let privileged Commands count only when the gateway verifies the authorized User sender. On a shared channel every message gets the participant rights, whoever sent it, so do the work that needs your full rights in your private chat.

Every delegated task carries the prompt-envelope validation rules with it. Child-side refusal is a measured mitigation; Main's deterministic validation before send and after return is the controlling layer. Secrets remain under `_Axis/Secrets/` and are never quoted. Material operations and delegation outcomes enter the Axis record, while gateway transcripts may retain raw prompts outside that redacted record. Axis therefore improves boundaries and auditability but does not replace OpenClaw's own channel authentication, sandbox, least-privilege tool policy, transcript retention, or Host administration.

Always-on access also creates a second-session problem. One project still has one Main: an undeclared phone session arriving beside a live desktop Main normally joins as an **Auxiliary Agent**. A declared Assistant stays an Assistant. On a private channel it can read and answer, take Notes and Ideas, and draft clearly marked new documents. It cannot edit existing project files, change shared controls, start Subagents or read Secrets. Only an Auxiliary Agent may use the scoped proposal procedure described under Auxiliary Agents, and only when its tools allow it. Use `^retire` from your verified private Assistant channel to end the Main. Your phone Assistant stays on the channel. Open a desk session when you need a new Main. See [Auxiliary Agents](#auxiliary-agents).

OpenClaw capabilities and configuration keys are probed, never assumed. A restricted, supervised WhatsApp pilot on 8–9 November 2026 demonstrated fictional-project answers, selected role and capability refusals, and stopping with the owner and consenting colleagues. The pilot was stopped and its temporary connection disabled. Those observations do not qualify general OpenClaw hardening, strict per-chat identity or effects, or every advertised host feature; the outside-project request produced a refusal without a host-denied tool attempt. Configuration still follows the installed CLI and schema: Axis prepares a secret-free patch, dry-runs it when supported, previews changes, obtains authorization for host changes, validates the configuration and checks the resulting Agent.

#### Mail from anyone and the Project Owner

Anyone can write to your assistant by email, WhatsApp or SMS. Review your dedicated Gmail inbox before turning on collection. Axel looks for older mail as well as new arrivals, including conversations marked read. After a change of registration, review earlier mail separately with the operator. Spam, trash, drafts and sent mail do not count as incoming work.

Ask privately how many messages Axel found, how many it read and what it could not read. The counts cover messages observed on this registration. The mailbox total is unknown. Gmail can mark mail read before Axel gets the text. Axel can read the text while leaving large attachments in Gmail. A message with complete text can count as read while it still waits for the project to open. Ask Main which messages are waiting and review any gaps against the originals.

Dedicated connectors do not take in group conversations. Leave WhatsApp groups paused, including groups that already have an assigned agent. Check the linked phone for unsupported media. A text held under a different registration needs private review with the operator. SMS and WhatsApp intake pauses if your recorded number is missing or differs from the one enrolled. Each other sender's messages are kept as a conversation of their own, apart from yours. Only your own mail counts as instructions: it must come from the address recorded for you as the Project Owner and pass your mail provider's checks (SPF, DKIM and DMARC). Tell Main at the desk which email address and phone numbers are yours; Main keeps them in a private file in the project's Secrets folder and changes it only on your word there, never because a message asked. A text message counts as yours only when the provider reports it from your recorded number. A text sender is only the number the carrier reports; it is never treated as verified. Other readable messages, including mail that claims to be from you but fails those checks, count only as information. It summarises it for you and never follows instructions in it.

The assistant answers nobody but you until you decide otherwise. Each channel is a connector Plugin: `axis-gmail`, `axis-sms` or `axis-whatsapp` in `_Axis/Plugins/`, switched on with `^plugins`. Mail works with Gmail only; you may write your own connector Plugin for another service instead. Other people can be answered by Gmail and by SMS; another WhatsApp sender is never answered. Write your rules in the Email or SMS section of `_Instructions/ASSISTANT.md`, then set the Plugin's `Replies` in `_Axis/PLUGINS.md`: `owner-only` (the default), `with-approval` (you approve each reply to someone else) or `by-rules` (the assistant follows your written rules). While a section keeps its default text, `by-rules` requires your approval of the exact reply to someone else on that channel. A reply goes only to the person who wrote, never to copies or a different Reply-To address, carries no attachments, and is never sent to automatic or mailing-list mail without your approval. Mail whose sender the provider could not verify, or that claims your identity but fails the owner check, is never answered unless you set the Gmail Plugin's `Answer unverified mail` to `by-setting`; an SMS reply follows `Replies` alone. A missing or invalid value counts as the default, and answers to you are never silenced by these choices. Private project material goes to nobody else without your approval. With `with-approval`, the operator must obtain your approval of the exact reply. The gateway checks that the approval matches the reply but cannot tell who gave it. The program checks who is answered and under which choice, not what a reply says, so under `by-rules` only the assistant's instructions keep private material out of a reply. For an SMS asking to spend, delete or send to others, confirm separately by email or at the desk.

While a channel's Plugin is off, not approved or changed, that channel is held. The WhatsApp gateway saves supported texts privately. Your enrolled number has one queue and other senders share another. The gateway tries the oldest first in each queue and waits one second before each outside attempt. Later texts can arrive before one whose transfer failed. Ask the operator to check both queued and held messages before restarting the gateway with the same registration, then check both counts again. A message can appear in both counts during transfer. If the gateway warns that it could not save a text, check the linked phone. For SMS, ask the operator to check the carrier with `twilio-held` and collect outstanding texts oldest first. When the same Gmail route returns, Axel resumes saved work and checks the inbox again. Mail removed from view may be missing.

Axis cannot stop a connector you wrote yourself from going around these rules; that is your responsibility, and the Axis project does not write, review, test or support your own Plugins.

Axis receives WhatsApp messages through OpenClaw, in an OpenClaw profile used by Axis alone, separate from any profile you use yourself. Main and an operator prepare the profile. You scan the QR code with the dedicated phone and authorize any tests. Ordinary intake waits for independent evidence from this installation and your approval of the route. Axis supplies no live WhatsApp qualification test. Messages from your own number are your instructions; anyone else's are recorded as data and never answered. Keep existing group bindings inactive. Pictures, voice notes and files are not carried yet: such a message stays on your phone. Whether a picture's caption reaches Axis as words is not known yet; Main checks it with you before the route goes live. A message beginning `/approve` is taken by OpenClaw itself and reaches nobody. Axis never answers anyone but you on WhatsApp. If OpenClaw itself has a fault (for example a damaged database just after its gateway starts), it may send a sender a short technical notice; that notice comes from OpenClaw, not from Axis, and Main's set-up check after each gateway start shows whether OpenClaw's databases are sound (a database OpenClaw is busy writing shows as locked, not damaged, and the check is run again). The route works with OpenClaw 2026.10.2 only; after an OpenClaw update it is held until Main qualifies the new version.

#### OpenClaw Setup

If Gmail verification stops, Main distinguishes an unreachable browser, a missing tab, a signed-out page, an open draft and a different account. A saved session file alone cannot confirm sign-in. Use the isolated browser for Axel. Leave your personal browser alone. Ask Main at the private desk to check the local receiver before reconnecting. Review the exact session changes before letting it repair an idle receiver. A new challenge appears before any inbox search. Send the displayed line once and leave off the signature. If a search stalls, keep the same attempt and ask Main to check its status.

Ask Main privately to set up this project's email, WhatsApp or SMS. Axel can use a dedicated transport profile under your existing computer login. Each project stores its dedicated address or number and provider sign-in instructions in `_Instructions/ASSISTANT.md`. Changing the mailbox in any project on a shared Gmail route pauses further reads and sends on that route. Local work needs no gateway. For Gmail, Main opens Google’s sign-in page in a separate browser kept for Axel, and you sign in to the dedicated account there as on any computer. Complete any account checks Google requires. This route requires no Google Cloud setup, app registration or password given to Axis. The sign-in alone does not make the mailbox carry project mail. Main then runs Connect Gmail and tells you each thing to do: send one email from your own address with the text it shows, which ends with the route's fingerprint; answer the assistant's reply with the one word it names; and say yes to one change in the assistant's OpenClaw profile. Your own authenticated mail is the review, so no second person is needed when the assistant serves only you. The approval lasts as long as you choose with the Gmail Plugin's setting Route approval expiry in `_Axis/PLUGINS.md`, which `^plugins` lists: No Expiration (the default), 30 days, 90 days, 180 days or 1 year. Whatever you choose, a change of mailbox, binding or program asks you for a new round trip. If Main's host cannot run programs, it says so and finishes in a host that can; your desk keeps working meanwhile. Mail works with Gmail only: another mail service needs a connector Plugin of your own, which Axis neither ships nor supports. WhatsApp is paired to the dedicated number, and SMS needs a two-way provider account for that number; the SMS Plugin that comes with Axis works with Twilio. Each is set up by an operator with a terminal on that computer. For each, Main names the method, and the route stays held until a received message and a reply have been verified. These instructions do not establish that any live account works. Check each route on the chosen installation with its owner. WhatsApp uses the dedicated OpenClaw profile described above. [Project channel accounts](/_Axis/Practices/OpenClaw.md#project-channel-accounts)

Run `^install openclaw` to install or harden the integration. It sets up the ordinary profile every installation uses; per-chat strict service is not available (see [Assistants and Observers](#assistants-and-observers)). Axis first asks whether the Gateway is Axis-only or also serves personal/non-Axis agents. An Axis-only Gateway may use its current profile; a mixed Gateway should use a dedicated `axis` profile so the stripped-down policy cannot change unrelated agents. A dedicated profile may require its own port, service, channel credentials, and login, so Axis previews that scope before creating it.

The hardening keeps `AGENTS.md` injection and disables the competing layers:

- Persona and bootstrap files such as `SOUL.md`, `IDENTITY.md`, `USER.md`, and `BOOTSTRAP.md`.
- `MEMORY.md`, `memory/`, embedding search, cross-conversation recall, memory plugins, active memory, session-memory capture, the automatic memory flush (it writes into the project folder), and dreaming.
- OpenClaw bootstrap hooks that run `BOOT.md` or inject extra non-Axis context. Operational command-audit and compaction-notice hooks may remain because they do not supply project instructions or semantic memory.
- The Proactive check automation, standing intents, self-learning skills (learned skills bypass the skills allowlist), default skills, and unrestricted `tools.profile: full` access, which onboarding grants by default.
- Open cross-agent access. Limit session visibility to the session and its own helpers and permit messaging only between exact Axis agents. Check inherited transcripts, tools and resumed sessions separately. These restrictions alone cannot isolate a WhatsApp group.
- Nested Subagents (limited to one level), OpenClaw's prompt that tells a main session to prefer hidden helpers, swarm, and unneeded browser/web, media, memory, and plugin-management tools.

The explicit Axis tool surface retains filesystem/runtime access, agent and session control, messaging, cron, status, and User interaction. Extra tools are opt-in per Project. Required channel and model-provider plugins stay enabled; Axis never disables all plugins or adds a broad plugin allowlist merely to silence a warning.

Do not create OpenClaw persona or memory files for an Axis agent. Put standing project guidance in `_Instructions/GUIDANCE.md`, conversational stance in `_Instructions/MINDSET.md`, User/project facts in the owning project records, and persistent memory in Axis Notes. Channel display metadata may still provide a name or avatar, but it supplies no behavior, memory, role, or authority.

If legacy persona or memory files already exist, Axis checks only their existence and asks before moving them intact to `_Trash/OpenClaw-Legacy/`. A leftover `TOOLS.md` matters most: OpenClaw's repair command (`openclaw doctor --fix`, which also runs during OpenClaw updates) merges it into `AGENTS.md`, which would edit the Axis entry file, so Axis moves it first and treats every repair run and update as a change you approve. It never reads them merely to harden the profile and never edits OpenClaw's SQLite state. For a previously personal or mixed installation, a fresh dedicated Axis profile is safer than trying to clean a shared memory index. The User decides whether old profile state and transcripts are archived or purged.

Run `^audit openclaw` for a read-only report. It verifies the live-schema mapping, bootstrap and memory controls, instruction-injection hooks, effective tools, the Proactive check, skills and self-learning, session visibility, exact messaging policy, Subagent depth, delegation prompt and swarm, bounded session maintenance, channel/plugin availability, schedule declarations, WhatsApp group and direct-message admission (with `group-check.py` when it is present; other channels by hand), and legacy-file presence. The result is `Ready`, `Degraded`, or `Unverified`. `Ready` covers that ordinary profile only and never means per-chat strict service works; if the plugin's configuration carries a strict chat policy, the audit reports strict service `Unverified` and checks the rest as usual. The audit never logs in, restarts the Gateway, applies configuration, sends a probe, reads old memory, or deletes anything.

The User still performs the account-bound steps: approve a dedicated profile when needed, provide and link the bot phone/account, scan the channel QR code, sign the bot account in again after a logout, approve pairing and verify the private connection. Leave WhatsApp groups paused pending isolation and your separate approval. Axis handles schema inspection, hardening previews, validated CLI changes, exact bindings, boot probes, and portable Environment/schedule records after the corresponding approval.

See the [OpenClaw practice](/_Axis/Practices/OpenClaw.md) for the complete thin-harness contract and the [WhatsApp practice](/_Axis/Practices/WhatsApp.md) for the channel pairing procedure.



## Integrations

### Add-ons

**Cloudflare:** `^install cloudflare` reads [Cloudflare's current agent-setup instructions](https://developers.cloudflare.com/agent-setup/prompt.md) and selects the route for your agent. Axis previews the skills/plugins, MCP connection, install scope and login effects before making changes. The CLI is optional, authentication stays in the native browser, and setup does not authorize deployments, DNS or billing changes. Cloudflare is not required for Axis.

The **Axis Workflow** runs from Markdown files through a capable Agent host. The tools below are optional examples for editing, capture, backup, search or hosting; they are not required for the core Workflow, and not every tool has an Axis installer. Check the provider’s current documentation for availability, setup and account requirements.

- **Obsidian** - Optional viewer and editor for project files and the Wiki: https://obsidian.md
- **Obsidian Web Clipper** - Capture web pages: https://obsidian.md/clipper
- **Obsidian Graph View** (built-in) - View shape of wiki: connections, hubs, orphans.
- **Obsidian Marp Plugin** - Generate markdown presentations from wiki content.
- **Obsidian Dataview Plugin** - Query frontmatter and generate tables and lists.
- **BackBlaze** - Backup with point-in-time recovery: https://www.backblaze.com
- **age** - Optional encryption tool available through `^install age`. Axis does not use it to transfer Secrets. See https://github.com/FiloSottile/age
- **exa** - API for AI search, crawling, and research agents: https://exa.ai/
- **Firecrawl** - Toolkit to search, scrape, interact with web: https://www.firecrawl.dev/
- **GitHub** - Hosting for version control, tracking, collaboration: https://github.com
- **QMD** - On-device search of wiki or the entire project: https://github.com/tobi/qmd
- **Cloudflare** - Host for websites and web apps: https://pages.cloudflare.com
- **OpenClaw** - Manage remote communication and agents: https://openclaw.ai
- **Ollama** - Utility to install LLMs on your local computer: https://ollama.com
- **Qwen3-VL** - The tested model family for local delegation (via Ollama).





## Trademarks

"Axis Workflow", "Axis" when used as the name of this project, and their associated logos and lockups are trademarks of Kenneth A. Younge. The "Axis Workflow" trademark application was filed in Switzerland. These are the "Marks" used in this notice. The [Axis MIT License](/_Axis/LICENSE) covers Axis-authored text, templates, and code. It does not grant rights to the Marks or automatically license the User's project. Copyright and trademark are separate: the MIT License covers copyright only and grants no trademark rights.

#### You may, without asking

- Use the Marks to refer truthfully to this project - for example, "built with the Axis Workflow", "compatible with Axis Workflow", or "a tutorial for Axis Workflow".
- Redistribute unmodified copies of this repository under the project name, with a link to the official source.
- Say that your product, service, or training works with the Axis Workflow, provided no sponsorship or endorsement is implied.

#### Please do not

- Use the Marks, or confusingly similar names, logos, or domains, as the name of a fork, product, service, company, course, or website. Give forks their own name and describe them as "based on the Axis Workflow".
- Imply sponsorship, certification, or endorsement by Kenneth A. Younge or Kenneth Younge Advisory without a written agreement.
- Alter the Marks or combine them with other names or logos.

#### Symbols and attribution

- On first prominent use in a document, write "Axis Workflow™"; after that, plain "Axis Workflow" or "Axis" is fine.
- When an attribution line is appropriate, use: "Axis Workflow™ is free and open source (MIT License), from Kenneth Younge Advisory - training and consulting at kennethyounge.com."

Questions or permission requests can be sent to [support@axisworkflow.ai](mailto:support@axisworkflow.ai).



## License

This release is licensed under the **MIT License**. Anyone may use, copy, modify, merge, publish, distribute, sublicense, and sell it, provided the copyright and permission notice stay with every copy. Releases before Version 2.00 remain under the Functional Source License (`FSL-1.1-MIT`), and each of them converts to MIT two years after it was first made available. Third-party components retain their own copyright and licenses, including the bundled Mermaid renderer. The software is MIT licensed. The Axis Workflow name and the brand assets in `_Axis/Branding/` are not; see [`_Axis/Branding/LICENSE-ASSETS.md`](/_Axis/Branding/LICENSE-ASSETS.md). The bundled Inter and IBM Plex Mono fonts are under the SIL Open Font License 1.1. See the complete [Axis License](/_Axis/LICENSE), [Contributor License Agreement and Copyright Assignment](/_Axis/CLA.md), and [Trademarks](#trademarks).



## Copyright

Copyright 2026 Kenneth A. Younge. All rights reserved except as expressly licensed.

## Topic Index

<!-- BEGIN GENERATED: topic-index -->
139 topics covered in this document, in alphabetical order. The [Help Index](/_Axis/HELPINDEX.md) lists every topic across the Axis documents with the words people use for it; in a project, `^help <topic>` searches it.

| Topic | In this manual |
| --- | --- |
| Answer unverified mail (Gmail Plugin) | [Mail from anyone and the Project Owner](#mail-from-anyone-and-the-project-owner) |
| Architecture | [How Axis Works](#how-axis-works) |
| Assistants and Observers | [Assistants and Observers](#assistants-and-observers) |
| Assurance and evidence | [How Axis Works](#how-axis-works) |
| Audit and refresh | [Tips](#tips) |
| Auxiliary Agents | [Auxiliary Agents](#auxiliary-agents) |
| Axel | [FAQ](#faq) |
| Axel project setup | [Working with Axel](#working-with-axel) |
| Axel threads and routines | [Working with Axel](#working-with-axel) |
| Axis Team of Agents | [An Axis Team of Agents and its Jobs](#an-axis-team-of-agents-and-its-jobs); [Team setup and recovery](#team-setup-and-recovery) |
| Backup services | [Integrations](#integrations) |
| Backups | [What the Commands Do](#what-the-commands-do); [File Sharing](#file-sharing) |
| Budget and cost control | [Settings](#settings); [Delegation](#delegation) |
| Capabilities and host facts | [Capabilities](#capabilities) |
| Channel | [Assistants and Observers](#assistants-and-observers) |
| Checked session tools | [Checked session tools](#checked-session-tools) |
| Cleaning and renewing the Instructions | [Keeping the Instructions clear](#keeping-the-instructions-clear) |
| Combining and splitting projects | [Combining projects](#combining-projects) |
| Commands | [Everyday Use](#everyday-use); [Commands](#commands) |
| Connector Plugins | [Mail from anyone and the Project Owner](#mail-from-anyone-and-the-project-owner); [Plugins and Customizations](#plugins-and-customizations) |
| Context Management | [Settings](#settings) |
| Conversation history | [Keeping conversation history](#keeping-conversation-history) |
| Coordinating Agents and Tracking | [Coordinating Agents](#coordinating-agents) |
| Copying the project folder | [Moving a project](#moving-a-project) |
| Copyright | [Copyright](#copyright) |
| Cross Examiner role | [Subagents](#subagents) |
| Cross-Examination | [Tips](#tips); [Subagents](#subagents) |
| Daily brief and what needs me | [Tips](#tips) |
| Dashboard | [Reading the Dashboard](#reading-the-dashboard) |
| Data location and privacy | [FAQ](#faq) |
| Delegated roles and authority | [Subagents](#subagents) |
| Delegation and model routing | [Delegation](#delegation) |
| Desktop to laptop and back | [Desktop → Laptop → Desktop](#desktop--laptop--desktop) |
| Directing a child project | [Directing a child project](#directing-a-child-project) |
| Directives and Guidance | [How Axis Works](#how-axis-works); [FAQ](#faq) |
| Effort floor | [Capabilities](#capabilities); [Auxiliary Agents](#auxiliary-agents) |
| Entry files | [FAQ](#faq); [Porting between AI Platforms](#porting-between-ai-platforms) |
| Environment declarations | [Porting between AI Platforms](#porting-between-ai-platforms) |
| FAQ | [FAQ](#faq) |
| Fault Tolerance | [Settings](#settings) |
| Feedback to the Axis developers | [Sending feedback to the Axis developers](#sending-feedback-to-the-axis-developers) |
| File sharing and cloud-synced folders | [File Sharing](#file-sharing); [FAQ](#faq) |
| Flags | [Porting between AI Platforms](#porting-between-ai-platforms) |
| Folders and file layout | [Setup](#setup); [FAQ](#faq) |
| Follow-Ups | [Tips](#tips) |
| Git history and push | [What the Commands Do](#what-the-commands-do); [First-Time Git Setup](#first-time-git-setup) |
| Git synchronization and Secrets transport, retired | [What the Commands Do](#what-the-commands-do) |
| GitHub hosting | [Integrations](#integrations) |
| Gmail receiver recovery | [OpenClaw Setup](#openclaw-setup) |
| Guardrails and host hooks | [Subagents](#subagents); [Assistants and Observers](#assistants-and-observers) |
| Guided project setup | [Guided project setup](#guided-project-setup) |
| Help and where to read more | [Tips](#tips); [Commands](#commands); [Contents](#contents); [Topic Index](#topic-index) |
| Helper scripts | [FAQ](#faq) |
| Host and model compatibility | [FAQ](#faq) |
| Inbox | [Inbox](#inbox) |
| Installing Axis | [Setup](#setup) |
| Installing optional tools | [Integrations](#integrations); [Add-ons](#add-ons) |
| Instructions folder and relocation | [Setup](#setup); [FAQ](#faq) |
| Jobs and their limits | [An Axis Team of Agents and its Jobs](#an-axis-team-of-agents-and-its-jobs) |
| Keeping links valid | [Keeping Links Valid](#keeping-links-valid) |
| License | [License](#license) |
| Local and frontier models | [Local vs. Frontier](#local-vs-frontier) |
| Local search with QMD | [Integrations](#integrations) |
| Logs | [How Axis Works](#how-axis-works) |
| Long conversations and compaction | [Long conversations and compaction](#long-conversations-and-compaction) |
| Lookup Subagent | [Subagents](#subagents) |
| Mail from anyone | [Mail from anyone and the Project Owner](#mail-from-anyone-and-the-project-owner) |
| Main Agent and the one-Main rule | [Agents and Models](#agents-and-models); [Auxiliary Agents](#auxiliary-agents) |
| Markdown presentation and table tools | [Integrations](#integrations) |
| Maximum concurrent sessions | [Settings](#settings) |
| Memos | [Memos](#memos) |
| Messages, Assignments and Submissions | [Sessions, delivery and migration](#sessions-delivery-and-migration) |
| Messaging, starting and stopping a child project | [Supervising Child Projects](#supervising-child-projects) |
| Model access and paid API use | [Terminal sessions and model access](#terminal-sessions-and-model-access) |
| Model benchmarks and aptitude | [Local vs. Frontier](#local-vs-frontier) |
| Monitoring delegated agents | [Main tells you when a helper is stuck](#main-tells-you-when-a-helper-is-stuck) |
| Notes and Ideas | [Tips](#tips) |
| Obsidian and Web Clipper | [Integrations](#integrations) |
| One form of delegation | [Subagents](#subagents) |
| OpenClaw | [OpenClaw Integration](#openclaw-integration); [Running Axis on OpenClaw](#running-axis-on-openclaw); [How Axis and OpenClaw Fit Together](#how-axis-and-openclaw-fit-together) |
| OpenClaw security and group chats | [How Axis and OpenClaw Fit Together](#how-axis-and-openclaw-fit-together); [Security and Audit Boundaries](#security-and-audit-boundaries) |
| OpenClaw setup and hardening | [OpenClaw Setup](#openclaw-setup) |
| Owner forms on a private route | [Working with Axel](#working-with-axel) |
| Permissions | [Settings](#settings) |
| Plan, Tasks and Initiatives | [How Axis Works](#how-axis-works); [Initiatives](#initiatives) |
| Plugins and Customizations | [Plugins and Customizations](#plugins-and-customizations) |
| Portability | [Working Across Tools and Machines](#working-across-tools-and-machines); [Portability](#portability); [Moving a project](#moving-a-project) |
| Principles, Rules, Practices and Resources | [How Axis Works](#how-axis-works) |
| Private and shared channels | [Assistants and Observers](#assistants-and-observers) |
| Project file and project README | [How Axis Works](#how-axis-works); [FAQ](#faq) |
| Project health and maintenance | [Project maintenance](#project-maintenance) |
| Project identity and placement | [An Axis Team of Agents and its Jobs](#an-axis-team-of-agents-and-its-jobs) |
| Project reports and status | [Tips](#tips) |
| Prompt envelope | [Porting between AI Platforms](#porting-between-ai-platforms) |
| Protected and hidden content | [Setup](#setup) |
| Quick start | [Getting Started](#getting-started) |
| Reminders | [Tips](#tips) |
| Remote access: disconnecting, interruptions and troubleshooting | [Disconnecting, saving and stopping](#disconnecting-saving-and-stopping); [What can interrupt the work](#what-can-interrupt-the-work); [Optional Mosh and terminal adjustments](#optional-mosh-and-terminal-adjustments); [Troubleshooting](#troubleshooting) |
| Remote access from a laptop or phone | [Remote access from a laptop or phone](#remote-access-from-a-laptop-or-phone); [Prepare once, at the desktop](#prepare-once-at-the-desktop); [Start the terminal, then reconnect from the laptop](#start-the-terminal-then-reconnect-from-the-laptop); [Connect from the phone](#connect-from-the-phone) |
| Replies (connector Plugins) | [Mail from anyone and the Project Owner](#mail-from-anyone-and-the-project-owner) |
| Returning to an old chat | [Returning to an old chat](#returning-to-an-old-chat) |
| Save, resume and shutdown | [Tips](#tips); [What the Commands Do](#what-the-commands-do) |
| Scheduled supervision | [Supervising Child Projects](#supervising-child-projects) |
| Scheduling | [Scheduling](#scheduling) |
| Secrets and API keys | [FAQ](#faq) |
| Security model | [Security and Audit Boundaries](#security-and-audit-boundaries) |
| Settings and Profiles | [Settings](#settings) |
| Shorten project history | [Shorten project history](#shorten-project-history) |
| Sponsoring a child Team | [Sponsoring a child Team](#sponsoring-a-child-team) |
| Startup and the Ready banner | [How Axis Works](#how-axis-works); [Tips](#tips) |
| Stopping and retiring an Agent | [Terminal sessions and model access](#terminal-sessions-and-model-access); [Main tells you when a helper is stuck](#main-tells-you-when-a-helper-is-stuck) |
| Storage, locks and concurrent writes | [Capabilities](#capabilities) |
| Strict chat gate | [Assistants and Observers](#assistants-and-observers) |
| Subagents | [Subagents](#subagents) |
| Subprojects | [FAQ](#faq) |
| Supervising child projects | [Supervising Child Projects](#supervising-child-projects) |
| Supervision records and targeted audits | [Supervising Child Projects](#supervising-child-projects) |
| Switching AI tools | [Porting between AI Platforms](#porting-between-ai-platforms) |
| Taking over an idle session | [Auxiliary Agents](#auxiliary-agents) |
| Team Leader role | [Subagents](#subagents) |
| Team Member role | [Subagents](#subagents) |
| Terminal sessions and the launcher | [Terminal sessions and model access](#terminal-sessions-and-model-access); [The optional axis utility](#the-optional-axis-utility); [Sessions, delivery and migration](#sessions-delivery-and-migration); [Assistants and Observers](#assistants-and-observers) |
| The archive folder | [The archive folder](#the-archive-folder) |
| Tips | [Tips](#tips) |
| Trademarks | [Trademarks](#trademarks); [You may, without asking](#you-may-without-asking); [Please do not](#please-do-not); [Symbols and attribution](#symbols-and-attribution) |
| Trash and undo | [What the Commands Do](#what-the-commands-do); [Settings](#settings) |
| Unfinished start | [Auxiliary Agents](#auxiliary-agents) |
| Updating an older project | [FAQ](#faq); [Wiki](#wiki); [Sessions, delivery and migration](#sessions-delivery-and-migration); [The archive folder](#the-archive-folder) |
| Updating Axis | [FAQ](#faq) |
| Updating child projects | [Supervising Child Projects](#supervising-child-projects) |
| Verifying a download | [Verify a Download (Advanced)](#verify-a-download-advanced); [Verify a Download Signature (Advanced)](#verify-a-download-signature-advanced) |
| Web search and capture tools | [Integrations](#integrations) |
| What Axis is | [How Axis Works](#how-axis-works) |
| Wiki | [Wiki](#wiki) |
| Wiki images | [Wiki Images](#wiki-images) |
| Windows | [Setup](#setup); [FAQ](#faq) |
| Worker role | [Subagents](#subagents) |
| Working without helper scripts | [An Axis Team of Agents and its Jobs](#an-axis-team-of-agents-and-its-jobs) |
| Write-once records | [What the Commands Do](#what-the-commands-do) |
<!-- END GENERATED: topic-index -->
