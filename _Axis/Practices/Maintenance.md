# Maintenance
> **Purpose:** The rules every maintenance command follows: what it shows before it changes anything, how a run is sized, where it keeps its work, how it reports, and how a plain request reaches it.

`^fix` is the entry. User may also call any of the others directly.

| Command | What it does |
| --- | --- |
| `^rebase YYYY-MM-DD` | Preview removal of finished records and shortening local Git history before the first day to keep. Requires separate approval of the exact plan. |
| `^fix` | Checks the project, explains the findings in plain words, proposes a treatment and runs what User approves. |
| `^audit` | The read-only check; its Weight check measures what makes the project slow and heavy to work in. |
| `^fix repair` | Mends links, record names, indexes, record placement and the form of the Instructions' entries, without changing meaning. |
| `^archive` | Puts old material away, in the Archive or in cold storage. |
| `^fix clean` | Takes history and commentary out of instruction text. |
| `^fix validate` | Questions rules, Settings, Directives and Tasks that may no longer fit. |
| `^renew` | Renews the Instructions with User. |

## Rules for every run

1. **Show first.** Say what was found, what would change and what would stay. Change nothing before User approves the scope: all, part or none. Within the approved scope, [Rules > Permissions] and, for references, [Practices > LinkMaintenance] decide which single actions still need a confirmation. A command run as `check` stops after showing and writes nothing outside `_Temp/`. A level round of `^archive` needs no scope question: the command is the approval for the routine batch of the saved level.
2. **Recovery.** For `^rebase`, follow its separate cutoff, backup, and temporary rollback procedure. For other maintenance: What leaves goes to Git history, `_Trash/` ([Practices > Trash]) or the Archive ([Practices > Archiving]), never to nothing. Before a step that replaces, renames or moves files, take a checkpoint: a Git commit where the project uses Git ([Practices > GIT]), otherwise `^backup`. Write-once records stay write-once; their only edit is an exact reference correction under [Practices > LinkMaintenance].
3. **The keep-list.** Before anything moves or is removed, check what still reads it: the entries of `_Axis/Archive-Holds.json` ([Practices > Archiving > What stays: holds and the keep-list]) and a search of the project for its path and its record identifier in scripts, Schedules, tests, the Instructions and live records. A file something still reads stays where it is; with User's agreement add it to the keep-list with its reader and the reason. User may add entries at any time.
4. **Limits.** Maintenance never changes Axis's own shipped files (its Principles, Rules, Practices, Roles, Commands and Resources), never enters a Subproject, `_Axis/Secrets/` or a name ending `_X`, and changes a `_U` file only as [Practices > Protected] allows. A rule's meaning changes only through `^fix validate` or `^renew`, on User's decision.
5. **Tolerant.** A file or folder the run does not understand is reported and skipped, and the run continues. It stops only where continuing would lose content, break a protected area or spend what cannot be recovered.
6. **No dependencies.** Every step has a form that needs no Python and works on any host. `_Axis/Resources/project-health.py` and the other helpers only speed a step up; without them do the step by hand and say which measures were not taken.
7. **Roles.** Main runs the maintenance commands. An Auxiliary Agent may run `^fix check` or the read-only find of `^fix repair` and send what it found to Main by Message ([Practices > Messages]); a Subagent does only the part its contract names and returns it.

## Sizing a run

Measure first. One agent runs the whole treatment for a small project. Use Subagents ([Practices > Delegation]) or an Axis Team of Agents ([Practices > Teams]) only when the size warrants it or User asks; as a rough line, Instructions over about 100 KB or more than about 50 open Tasks. The treatment plan says which was chosen and why. User's approval of the plan covers the helpers it names; live model work stays within [Settings > Model Access] and the project's own limits.

Give each step its effort in minutes or hours of agent work and its risk:

| Risk | Meaning |
| --- | --- |
| Low | Meaning unchanged; Git or `_Trash/` reverses it exactly. |
| Medium | Many files renamed, moved or rewritten, or something outside the record folders may read them; reversible, but tests or programs may need a look. |
| High | Rules change, or records leave the project. |

## Where a run keeps its work

A run that changes something keeps its work in the Project Subfolder `Maintenance/`, which Main creates under [Practices > Folders] on first use. Each run has one folder named by its date and command, `Maintenance/{YYYY-MM-DD} {command}/`; a second run of the same command on the same day adds ` 2`. The folder holds:

- `health.txt` and `health.json`: the measures before the run; `health-after.txt` and `health-after.json` after it.
- `diagnosis.md`: the findings and the treatment plan as User saw them.
- The drafts and digests the commands write, each with the sources it was made from.
- `account.md`: what changed, what was kept, what was left and why, and how to undo each change.

Scratch stays in `_Temp/maintenance/` and is cleared when the run ends. A run User declines leaves only its Memo and its Log.

## The report

A run ends with one Log ([Practices > Logs]), Subject `Maintenance: {command} - {outcome}` within 80 characters. Its body gives the findings, the approved scope, what changed with its rollback, what was left and why, the measures before and after, and the run folder. A command that `^fix` runs writes no Log or Memo of its own; its findings and changes go in the same run folder and final Log.

When User must decide something, the run writes one Memo ([Practices > Memos]). Each decision in it states the recommendation and offers four boxes:

```
- [ ] I approve as recommended
- [ ] I approve as revised: _________________
- [ ] I reject because: _________________
- [ ] I reject
```

Speak in User's terms ([Rules > Speaking]): what each finding costs them and what the treatment gives back. Name a record identifier only where User must act on it.

## Plain requests

A request to permanently remove records before a date and shorten local Git history starts the read-only `^rebase` preview. Missing dates must be supplied by User. Putting old records away follows `^archive`. Only an approved rebase transaction may retire its exact selected WORM history without using ordinary Trash. See [the transaction procedure](../Resources/Rebase.md).

A plain request to check, mend, tidy, put away or renew the project leads to the same procedure, with the same confirmations. A request about one record or one link User names is no maintenance run: act on it directly. Name the command once in the reply so User can type it next time.

| User says, for example | Follow |
| --- | --- |
| "Is this project healthy?", "Check the project", "Is anything out of date?", "Why does it start so slowly?" | `^fix` |
| "Fix the broken links", "Tidy up the records" | `^fix repair` |
| "Put the old material away", "Move the old logs out", "Clear out old history" | `^archive` |
| "Bring back the archived plan", "Put the old pricing notes back" | `^retrieve` |
| "What did the old memo about the launch say?", "Where did the pricing notes go?" | read in place: [Practices > Archiving > Reading what was put away] |
| "Clean up the instructions", "Take the history out of the rules" | `^fix clean` |
| "Which rules no longer fit?", "Are any Settings or Tasks no longer needed?" | `^fix validate` |
| "Renew the project and explain how it changes", "Renew the instructions" | `^renew` |
| "Start the instructions afresh", "This project has become a mess" | `^fix`, which proposes `^renew` when lighter steps would not be enough |

When a request fits more than one row, or none clearly, run `^fix check` and let the diagnosis choose.
