# ^validate
> **Purpose:** Question the project's rules: find contradictions, rules at cross purposes, rules, Settings, Directives and Tasks no longer needed, rules that block progress and holds with no condition for reopening; bring each to User with a recommendation and apply only what User decides.

1. Main Agent only. Load [Practices > Maintenance] and [Practices > Renewal]. Read the scope from the additional text:
	- none: every file of `_Instructions/` and every file they tell Main to read and follow;
	- a file, or a file and section: only that;
	- `settings`, `directives`, `tasks` or `holds`: that kind, across the Instructions;
	- `check`: steps 2 to 6, shown in the reply; nothing is written.

2. Size the run ([Practices > Maintenance > Sizing a run]) and say whether one agent or a Team does it, and why. A Team takes the seats Keeper, Challenger, Progress and Plain reader ([Practices > Renewal > One agent or a Team]); every seat reads the whole scope and writes its opening note before it reads a peer's.

3. Make the inventory: every rule; every Setting whose value differs from the Axis default; every Directive; every open Task; every hold, parked item, open decision and review condition; each with its place (file and section). Read the previous run's `validate.md` under `Maintenance/`: an item User rejected there comes back only with new evidence.

4. Gather the evidence, read-only:
	- a. Compare the rules subject by subject across files (money, publication, checks and tests, when to ask User, records, schedules, hosts): contradictions and cross purposes, and where a file says which one wins.
	- b. Resolve every file, section, Setting, command, role and Task a rule names. A command counts only when its file exists and something dispatches it: `_Axis/Commands/`, or an exact mapping in a loaded project overlay.
	- c. For each rule tied to a situation, release, date or feature, check the Plan, Tasks, Changelog and Logs: is the situation over?
	- d. For each Setting, find what reads it. For each Directive, find Logs that show it fired and any rule that overrides it. For each open Task, check whether it is done, superseded, duplicated or waiting on something that is gone, and whether the Plan and the Task list agree.
	- e. Read the Logs, Memos and Follow-Ups since the last `^validate`, or of the last 30 days: waits, questions to User, refusals, failed checks and recorded exceptions that trace to a rule.
	- f. Check that every hold, parked item and open decision has an observable condition for reopening, and whether each review condition is met.
	- g. Find the origin of each candidate ([Practices > Renewal > Questioning a rule]).
	Without Python or a search tool, read the files in scope and the newest records by hand, and say which checks were not made.

5. Judge each candidate under [Practices > Renewal > Questioning a rule]: name its kind of evidence, drop it when there is none, name the counter-case, and give one recommendation. A change carries its exact new text; a change to `GUIDANCE.md` is marked as a change to User's own file.

6. Rank strongest first, at most twelve items, the rest under Details. On a Team, the chair merges the seats' notes, keeps each dissent with its seat, and ranks.

7. Give User the list in a few lines in the reply and write the Memo ([Practices > Maintenance > The report]): for each item the rule in its own words, where it is, why it may no longer fit, its origin, the recommendation and the four boxes. Write `validate.md`, the full list with its evidence, in the run folder.

8. Apply only what User decided, each through its own procedure, after the checkpoint ([Practices > Maintenance] rule 2):
	- a rule changed or retired in an instruction file, the retired text added to `removed.md`;
	- a rule parked: its `Review when:` line added;
	- a Setting under [Practices > Settings], and the Mindset regenerated when a Mindset Setting moved;
	- a Directive under [Practices > Directives], with the omit line when a default Directive is removed;
	- a Task changed or cancelled under [Practices > Tasks];
	- `GUIDANCE.md` only with its exact approved text.
	An item rejected or left open changes nothing; record User's answer and reason in `validate.md`.

9. Write `account.md` and report in one Log ([Practices > Maintenance > The report]): what changed and how to undo it, the items left open, and the review conditions to watch next. STOP.
