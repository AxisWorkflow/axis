# Move Project Files
> **Purpose:** Move the project files into `_Instructions/`, from `_Config/` or `_Axis/`, by hand when `boot.py` cannot. Same result and records as its step.

Load this Resource only while a project file exists in `_Config/` or `_Axis/`, `_Config/` holds another file, or `_Axis/Flags/config-move` begins `moving`. The project files, in the order of the move: `SETTINGS.md`, `GUIDANCE.md`, `MINDSET.md`, `DIRECTIVES.md`, `PROJECT.md`, `PLAN.md`, `INITIATIVES.md`, `TASKS.md`. In `_Config/` and `_Axis/` the Guidance is named `INSTRUCTIONS.md`; it always arrives as `GUIDANCE.md`. Below, `{NAME}` is a project file's name in `_Instructions/` and `{OLD}` the name it had at the earlier place. Run every command from the project root.

## The look

Read-only. Run it before the claim, and again as the first act of the step.

	for n in SETTINGS INSTRUCTIONS MINDSET DIRECTIVES PROJECT PLAN INITIATIVES TASKS; do m=$n; [ $n = INSTRUCTIONS ] && m=GUIDANCE; new=; same=
	  for f in "_Instructions/$m.md" "_Config/$n.md" "_Axis/$n.md"; do
	    if [ -L "$f" ] || { [ -e "$f" ] && [ ! -f "$f" ]; }; then echo "conflict: $f is a link or not a plain file"; elif [ ! -f "$f" ]; then :
	    elif [ -z "$new" ]; then new=$f; elif cmp -s "$new" "$f"; then same="$same $f"; else echo "conflict: $f and $new differ"; fi; done
	  case $new in '') ;; _Instructions/*) [ -n "$same" ] && echo "redundant:$same";; *) echo "move: $new${same:+ (identical:$same)}";; esac
	done
	for d in _Instructions _Config; do if [ -L $d ] || { [ -e $d ] && [ ! -d $d ]; }; then echo "conflict: $d is not a plain folder"; fi
	  ls -a | grep -ix "$d" | grep -vx "$d" | sed "s/^/conflict: differs from $d only in letter case: /"; done
	[ -d _Config ] && [ ! -L _Config ] && find _Config -mindepth 1 \( -name '.*' -o -type l -o -name '*[][*?\\]*' -o -name '*_X' -o \( -name '*_X.*' ! -name '*_X.*.*' \) -o -name '*_U' -o \( -name '*_U.*' ! -name '*_U.*.*' \) -o -name Secrets -o \( ! -type d ! -type f \) -o \( -type d \( -exec test -e '{}/AGENTS.md' \; -o -exec test -e '{}/_Axis' \; \) \) \) -prune -print | sed 's/^/stray: /'
	[ -d _Config ] && [ ! -L _Config ] && find _Config -mindepth 1 \( -name '.*' -o -type l -o -name '*[][*?\\]*' -o -name '*_X' -o \( -name '*_X.*' ! -name '*_X.*.*' \) -o -name '*_U' -o \( -name '*_U.*' ! -name '*_U.*.*' \) -o -name Secrets -o \( ! -type d ! -type f \) -o \( -type d \( -exec test -e '{}/AGENTS.md' \; -o -exec test -e '{}/_Axis' \; \) \) \) -prune -o -type f -print | grep -vxE '_Config/(SETTINGS|INSTRUCTIONS|MINDSET|DIRECTIVES|PROJECT|PLAN|INITIATIVES|TASKS)\.md' | sed 's/^/other: /'
	sed -n 1p _Axis/Flags/config-move 2>/dev/null || true

- `move: {path}` the file is to move from that place; `(identical: ...)` names older copies with the same bytes. `redundant: ...` the file is already in `_Instructions/` and those older places hold the same bytes. No line: the file is only in `_Instructions/`, or nowhere, which the Manifest check reports.
- `other: _Config/{path}` a file of the User beside the eight; it moves to `_Instructions/{path}`. When `_Instructions/{path}` exists with the same bytes it is redundant; with other bytes, or as a link or a folder, it is a conflict. A `_Config/GUIDANCE.md` is a conflict while `_Config/INSTRUCTIONS.md` or `_Axis/INSTRUCTIONS.md` is still to move: both would arrive as `_Instructions/GUIDANCE.md`. A folder of `_Config/` that holds `AGENTS.md` or `_Axis` belongs to another project: it is a stray.
- `stray: {path}` a hidden entry (such as `.DS_Store`), a link or other special file, a private `_X` or `_U` name (`notes_X.md`, not `notes_X.v2.md`), `Secrets`, a name with `[`, `]`, `*`, `?` or `\`, or a folder that holds another project. It stays where it is; the notice names it. Strays never stop the start.
- `moving` as the last line: an earlier step did not finish. The step runs again even when nothing is left to move.
- In a Git project, while anything is to move, run `git check-ignore --` with the `other:` paths, then with `_Instructions/{NAME}` of the eight and the destination of each `other:` file whose path the first run did not print (Git already ignores those where they are, so their destination is not asked); every path the second run prints is a conflict. Without Git there is no such test; say so in the notice.
- Any `conflict:` line, at any time, stops the start: write nothing, tell User each path and what to do, and STOP.
	- Two copies differ: when a `Reference move` Log names the newer copy as `target` with the SHA-256 that copy has now, it is the copy in use and the older one appeared later: merge what is needed into the newer copy, then remove the older one. Otherwise keep one copy and remove or rename the other.
	- A link or not a plain file: replace it with a plain file holding the content.
	- `_Instructions` or `_Config` is not a plain folder: rename or remove that entry. Letter case: rename it to the exact name, or to another name.
	- Ignored by Git: remove the ignore rule.

An `_Instructions/` that holds none of the project files is used as it is. Leave everything else in it untouched.

## Reads before the step

Start-up text names `_Instructions/{NAME}`. Until the step has moved a file, read it where this rule finds it, newest place first:

	project_file() { o=$1; [ "$1" = GUIDANCE.md ] && o=INSTRUCTIONS.md; f=; for p in "_Instructions/$1" "_Config/$o" "_Axis/$o"; do [ -f "$p" ] || continue; if [ -z "$f" ]; then f=$p; elif ! cmp -s "$f" "$p"; then echo "project file differs between $f and $p: $1" >&2; return 1; fi; done; echo "${f:-_Instructions/$1}"; }

Two differing copies are an error, never a choice, and Settings missing at every place never mean a default. This covers the Guidance of the admitted loading batch and of Start-Session Step 1, and every Settings read before the step: the takeover limit, Tracking and Storage Policy.

## The step

Main only, under the retained startup admission, where [Start-Session] Step 2 calls it: after an update is consumed, before the Project file is read. A failure, or a conflict found only here, leaves startup incomplete: STOP, tell User, and keep the startup lock, `starting` and your Marker in place. After [Lock-File > Quiescent Recovery] the next start looks again and continues.

1. Run the look again. Write `_Axis/Flags/config-move` with `moving` on Line 1 and the current UTC time on Line 2. Decide for each file to move the link rule of its content: the `_Axis` rule when it, or an identical copy, is in `_Axis/`; otherwise the `_Config` rule. Add one line `rule {target} {rule}` per file to the Flag, and keep a rule already there: it holds after an identical copy has gone to the Trash and after an interruption. Create `_Instructions/` when absent, and each folder of `_Config/` (empty ones too) at the same place under `_Instructions/`. Remove any `.{name}.axis-config-move` an earlier run left in `_Instructions/`, `_Config/` or `_Axis/`.
2. For each `move:` file, in the order above, then each `other:` file:
	- a. **Older identical copies first.** Move each one to `_Trash/{YYYY-MM-DD}--{OLD}` under the naming of [Practices > Trash], after checking that it still has the bytes of the file that moves. No receipt.
	- b. **Rebase its links in place.** A link is `[text](destination)` on any line, code spans and fenced blocks included; the destination holds no space and ends at the first `)`. In angle brackets, change the path between them. Leave reference definitions (`[label]: path`), destinations with a title or a space, and HTML `href` or `src`; note for the notice each of those the move breaks, and each link changed inside code. Only Markdown files are read; any other file moves byte for byte.
		- The `_Axis` rule: leave a destination that begins with `../`, `/`, `#` or a scheme such as `https:`, and one that is the name of a project file, with or without a `#fragment`; `INSTRUCTIONS.md` becomes `GUIDANCE.md`. In every other destination drop a leading `./` and put `../_Axis/` in front: `Tasks/{ID}.md` becomes `../_Axis/Tasks/{ID}.md`.
		- The `_Config` rule: change a destination only when it leads to a file that moves too and, read from the file's new place, would no longer lead there; then write the path from the new place to that file's new place, keeping its fragment: `INSTRUCTIONS.md` becomes `GUIDANCE.md`, `../_Config/TASKS.md` becomes `TASKS.md`, and in `_Config/sub/` `../INSTRUCTIONS.md` becomes `../GUIDANCE.md`. Everything else stays.
		- Write the result to a temporary file beside the original, then `mv` it over the original. In `INSTRUCTIONS.md` change link destinations only and count them for the notice; never change its words or a path it names in plain text.
	- c. **Correct earlier paths, in `DIRECTIVES.md` and `SETTINGS.md` only.** Change each `_Config/{OLD}` and `_Axis/{OLD}` of the eight to `_Instructions/{NAME}`, in text, code spans and fenced blocks alike, and nothing else. Leave one that is part of a longer path, directly after a letter, a digit, `.`, `/`, `-` or `_`, or directly before a letter, a digit, `-` or `_` (`../_Axis/TASKS.md`, `_Config/TASKS.md-old`), and leave every link destination as 2b left it. With `f` the file's path:

			e='(SETTINGS|MINDSET|DIRECTIVES|PROJECT|PLAN|INITIATIVES|TASKS)\.md'; n='_Instructions/(GUIDANCE|SETTINGS|MINDSET|DIRECTIVES|PROJECT|PLAN|INITIATIVES|TASKS)\.md'; t="$(dirname "$f")/.$(basename "$f").axis-config-move"; b=$(grep -oE "$n" "$f" | wc -l)
			LC_ALL=C sed -E -e :a -e 's#(^|[^[:alnum:]_./-])(_Config|_Axis)/INSTRUCTIONS\.md($|[^[:alnum:]_-])#\1_Instructions/GUIDANCE.md\3#' -e 's#(^|[^[:alnum:]_./-])(_Config|_Axis)/'"$e"'($|[^[:alnum:]_-])#\1_Instructions/\3.md\4#' -e ta "$f" > "$t" && mv "$t" "$f" && echo "$f: $(( $(grep -oE "$n" "$f" | wc -l) - b )) corrected"

		The command does not know links: put back a change it made inside a link destination, such as after `#` or `parent:`. Keep each file's count for the notice.
	- d. **Receipt.** Take the SHA-256 of the file as it now is (`shasum -a 256`, `sha256sum` or `openssl dgst -sha256`). A `Reference move` Log that already holds this source, target and SHA-256 is used again. Otherwise run `python3 _Axis/Resources/record-check.py record-move --session {Session ID} --path {source} --to {target} --reason 'Project files to _Instructions'`, or without Python write a new Log, named by the entry's timestamp command, with exactly:

			Reference move

			by: Main Agent
			session: {Session ID}

			```axis-record-receipt
			{
			  "kind": "move",
			  "reason": "Project files to _Instructions",
			  "schema": 1,
			  "sha256": "{SHA-256}",
			  "source": "{source}",
			  "target": "{target}"
			}
			```

		The source is `_Config/{OLD}`, `_Axis/{OLD}` or `_Config/{path}`; the target `_Instructions/{NAME}` or `_Instructions/{path}`.
	- e. **Move, never by a hard link.** `cp -p {source} {target folder}/.{name}.axis-config-move`; confirm `{target}` is absent; `mv -n` the temporary file onto `{target}`; confirm the temporary file is gone and `{target}` has the receipt's SHA-256; only then `rm {source}`.
3. For each `redundant:` file, and each `other:` file already in `_Instructions/` with the same bytes: apply 2b by the noted rule and 2c to the copy in `_Instructions/` through a temporary file beside it, move each older copy to `_Trash/` as in 2a, then `mv` the temporary file over the copy. No receipt.
4. **Remove `_Config/` once it is empty.** Remove its empty folders from the deepest up, then `_Config/` itself. When something is left (a stray), keep the folder and name what it holds in the notice.
5. **Repair links in editable records.** In open Tasks, open Follow-Ups, open Reminders, Notes, Ideas, the index files in `_Axis/` that carry no checksum, and live Memos (`_Memos/*.md`), change each link destination that resolves to a moved file's earlier place (`_Config/{OLD}`, `_Axis/{OLD}` or `_Config/{path}`) so that it resolves to its place in `_Instructions/`, keeping its fragment: in `_Axis/Tasks/`, `../../_Config/PLAN.md` becomes `../../_Instructions/PLAN.md` and `../INSTRUCTIONS.md` becomes `../../_Instructions/GUIDANCE.md`. Leave every write-once, archived, coordination or checksummed record, and every Task, Follow-Up or Reminder that is closed on disk or at the last commit.
6. **Correct path fields.** In `blocks:` of open Follow-Ups and `target:` of open Reminders, replace each earlier path of a moved file by its path in `_Instructions/`. Do not advance `updated:`.
7. **Notice, Log and checkpoint.** Tell User in one notice with the greeting: that the project files are now in `_Instructions/`, together the Instructions, and that the Guidance is `_Instructions/GUIDANCE.md`; the files moved, by earlier place, and the old copies sent to the Trash; the links changed inside code and the forms left that now break (2b); the number of link destinations adjusted in the Guidance; the number of earlier paths corrected in `SETTINGS.md` and in `DIRECTIVES.md` (2c); the records repaired and fields corrected; every other mention of `_Config/{OLD}` or `_Axis/{OLD}` left as text inside the moved files, by count and place, unchanged; each entry of `_Axis/EXCEPTIONS.md` that names a moved file, to renew under [Practices > LinkMaintenance]; each stray left where it is, and `_Config/` when it stays; and that a Dashboard server started earlier must be restarted. Log one Event with Subject `Project files moved to _Instructions`. When this start adopted an update, the move enters the adoption checkpoint; otherwise commit it before ordinary work as `axis: move project files to _Instructions` under [Practices > GIT > Update checkpoints]. Without Git, say that no checkpoint was made.
8. Clear `_Axis/Flags/config-move` when this start is complete, after its `Session Started` Log; a start interrupted before that runs the step again and repeats the notice.
