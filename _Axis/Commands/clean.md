# ^clean
> **Purpose:** Take history and commentary out of the project's instruction text, keeping every rule, its condition and its exception; show the drafts with their sizes and install only what User approves.

1. Main Agent only. Load [Practices > Maintenance] and [Practices > Renewal]. Read the scope from the additional text:
	- none: every file of `_Instructions/` within [Practices > Renewal > Instruction text];
	- a file, or a file and section: only that;
	- a project file outside `_Instructions/` that agents are told to read and follow, such as a project's own practice: only that file;
	- `check`: steps 2 to 6 for the whole scope, shown in the reply; nothing is written.
	Refuse Axis's own files under `_Axis/`, records, Memos, the Wiki and anything outside the project; say why and name what can be cleaned.

2. Measure each file in scope: bytes and words (`wc -c`, `wc -w`, or the size a file browser shows), and the total an agent reads at start. `_Axis/Resources/project-health.py`, when present, reports the same.

3. Go through each file sentence by sentence under [Practices > Renewal > What to cut and what to keep]: cut (with its kind), keep, or shorten where the shorter words mean the same. Before cutting or rewording a sentence, search scripts, Schedules and tests for a distinctive fragment of it (`grep -rF`); wording that something reads stays. Without a search tool, keep such wording and say the search was not made.

4. Write the clean draft of each file into the run folder ([Practices > Maintenance > Where a run keeps its work]) under its own file name; never edit the live file. Keep its title, Purpose line, headings and order, except a heading left with nothing under it.

5. Write `removed.md` ([Practices > Renewal > Tracing a rule]) and `rules.md`: every rule of the original, one line each, with the place in the draft that carries it. Two copies merged into one are named as such. A rule with no place in the draft is restored before the draft is shown.

6. List, without changing them: sentences that cannot be shortened without changing their meaning, contradictions and rules that look spent or blocking (for `^validate`), and broken references (for `^repair`).

7. Show User, for each file: the size before and after and the share removed; the kinds removed, with counts; two or three before-and-after pairs that show the typical cut; the lists from step 6; links to the drafts, `removed.md` and `rules.md`. Ask for the scope: all, some files or sections, or none. For `GUIDANCE.md`, show its complete new text and ask separately; the approval covers exactly that text.

8. Install what User approved. Take the checkpoint ([Practices > Maintenance] rule 2). Re-read each live file; if it changed after its draft was made, redraft it from the current text and show it again. Replace each approved file with its draft. A file not approved stays as it is; its draft stays in the run folder.

9. Write `account.md` and report in one Log ([Practices > Maintenance > The report]): files changed, sizes before and after, the checkpoint that undoes it, where `removed.md` is, and what was listed for `^validate` and `^repair`, with the command to run next. STOP.
