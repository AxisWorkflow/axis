# Renewal
> **Purpose:** How instruction text is judged and rewritten: what to cut and what to keep, how a rule stays traceable, how a rule is questioned, the three depths of a renewal, and when one agent or a Team does the work.

Load for `^fix clean`, `^fix validate` and `^renew`, and before rewriting a file of the Instructions. [Practices > Maintenance] owns what every maintenance run shares: showing first, losing nothing, the keep-list, sizing, the run folder and the report.

## Instruction text

The files of `_Instructions/`, the project files they tell agents to read and follow, and a project practice User names. Never Axis's own files under `_Axis/`, records, Memos or the Wiki.

- `GUIDANCE.md` is User's own: change it only after User approves the exact new text.
- `SETTINGS.md`: a value changes only under [Practices > Settings]. The descriptions are Axis's text; report history found there instead of cutting it.
- `MINDSET.md` is generated ([Practices > Mindset]); never edit it by hand.
- `DIRECTIVES.md`: removing a default Directive needs its omit line ([Practices > Directives]).
- `TASKS.md`: the fields of an entry are record data; only its prose is instruction text.

## What to cut and what to keep

Test each sentence: would an agent act differently without it? If not, cut it. If so, keep what it requires, in fewer words only where they mean the same.

Cut:

- dates, times, version numbers and record identifiers attached to a rule, unless the rule depends on them;
- the story of a decision: who asked, when, what went wrong first, what was tried;
- links and citations given as justification;
- spent permissions (windows, budgets, counts, grants for work that is over) and orders for features that have shipped;
- words that compare with the past ("no longer", "now", "still", "new"): state the present rule;
- a rule stated a second time: keep it in the file that owns the subject;
- commentary: motivation, reassurance, explanations that change no action, empty modifiers.

Keep:

- the rule, its condition, its exception, its limit and whose decision it is;
- a reference an agent must follow to act;
- one short example where User chose it or the rule is easily misread;
- a review condition;
- wording a program or test reads: search scripts and tests for a fragment before cutting or rewording.

Cleaning never changes what a rule requires, permits or forbids, when it applies or who decides. Where a shorter sentence would change any of these, leave it and list it for `^fix validate`. List a broken reference for `^fix repair`. A contradiction is listed, never resolved by cleaning.

## Tracing a rule

What is cut goes into `removed.md` in the run folder, one entry per passage: file and section; the text, or a faithful summary for a passage over about five lines; its kind from the Cut list; its source: the record or Memo it names, or the commit that introduced it (`git log -S "{fragment}" -- {folder}`), or "source not found". Nothing reads `removed.md` at start. To trace a rule, search the `removed.md` files under `Maintenance/` for its file and section, then follow the source.

## Questioning a rule

A rule is questioned on evidence, never on age or length alone.

| Kind | Evidence that it may no longer fit |
| --- | --- |
| Contradiction | Two rules require incompatible actions in one situation: quote both and name the situation. |
| Cross purposes | Each can be obeyed, but one works against the goal or priority another serves. |
| Spent | The situation it was made for is over: the release shipped, the date passed, the feature exists, the reason for a hold is gone. |
| Orphaned | It names a file, section, Setting, command, role or Task that no longer exists or that nothing dispatches. |
| Blocks progress | Records show work waited, stopped or asked User because of it while nothing it protects was at risk, or agents keep recording exceptions to it. |
| Unused | No procedure reads the Setting, the Directive's trigger never fires, the Task has nothing left to do. |
| Duplicated | The same rule in two places in different words. |
| Open-ended | A hold or parked item with no observable condition for reopening, or a decision listed as open while another rule treats it as made. |

For each candidate find its origin (`removed.md`, `git log -S`, Logs); write "origin unknown" when none is found. Name the counter-case: what would be lost if it went. A rule that guards safety, Secrets, data integrity, a protected area or a decision reserved to User is never recommended weaker without saying so plainly.

User receives, for each item: the rule in its own words, where it is, why it may no longer fit with the evidence, its origin, and one recommendation: **keep** with the reason, **change** with the exact new text, **retire** saying where the text goes, or **park** with a review condition. Rank strongest first by what the rule costs User now: it blocks work; it contradicts another rule; agents act on it wrongly; it misleads; it only adds weight. At most twelve items lead; the rest follow under Details.

## Review conditions

A rule made for a passing situation ends with one line: `Review when: {condition}.` The condition is something an agent can check from the records: a release, a finished Task, a date, "after two releases". `^fix validate` brings up every rule whose condition is met.

## Three depths

| Depth | What happens | When it fits |
| --- | --- | --- |
| Tidy | `^fix clean`, then `^fix validate`, on the existing files. | The files are current; the weight is history and a few stale rules. |
| Redraft | New drafts of every file of the Instructions, written from digests of what still binds. Records stay where they are. | User can no longer get the overview from the files, or most of their text is history or finished work. |
| Restart | Redraft, then old records leave through `^archive` under a rule User approves, behind the keep-list. | Old records weigh on every start, save or test, and User wants history out of sight. |

`^renew` recommends a depth from the audit and the interview; User chooses.

## One agent or a Team

Size the run under [Practices > Maintenance]. `^fix clean` needs one agent; for many files, Subagents may each clean one file against this practice, and Main checks each draft against its rule check before showing it. `^fix validate`, and the digests and challenge of `^renew`, take an Axis Team of Agents at the size [Practices > Maintenance] names or when User asks. Set it up under [Practices > Teams] and [Practices > Collaboration]: independent assessment for the opening notes, then challenge and stress test. The author of the drafts never sits on their challenge. Each seat owns one question:

| Seat | Used by | Question it owns |
| --- | --- | --- |
| Reader, one per part | `^renew` digests | What in this part still binds, where did it come from, and what is dead weight? |
| Keeper (chair) | `^fix validate`, `^renew` challenge | Is a decision User made, a hold or wording a program reads lost or weakened? |
| Challenger | `^fix validate`, `^renew` challenge | Which rules contradict, are spent or orphaned, or work at cross purposes? |
| Progress | `^fix validate` | Which rules made work wait, stop or ask while nothing was at risk? |
| Plain reader | `^fix validate`, `^renew` challenge | Can a fresh agent act on each sentence, and User get the overview at a first reading? What is heavier than its job? |
| Fact-checker | `^renew` challenge | Does the account match what programs, tests and schedules actually read? |

One agent doing the work answers the same questions in the order of the table, the Keeper's last, against its own list.
