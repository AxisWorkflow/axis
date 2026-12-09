# ^renew
> **Purpose:** Renew the project's Instructions with User: audit, interview, digests, clean drafts with an account, a challenge of the drafts, User's approval, and installation behind a checkpoint.

1. Main Agent only. Load [Practices > Maintenance] and [Practices > Renewal]. The additional text `tidy`, `redraft` or `restart` proposes a depth for the interview; `check` runs steps 2 and 3 without writing anything, so step 2 measures without saving an audit report, and stops with the recommended depth.

2. Audit. Use an `^audit` report from today if there is one; otherwise run `^audit`. Add the weight: the size of each file of the Instructions and of everything an agent reads at start; open, finished and stale Tasks; holds and open decisions; records live and archived by family. `_Axis/Resources/project-health.py`, when present, reports these.

3. Interview User briefly, in plain words, one question at a time:
	- What is the project for now, and who uses its results?
	- What should a fresh agent know on its first day, and what gets in the way today?
	- Which decisions or rules must stay word for word?
	- How deep: tidy, redraft or restart ([Practices > Renewal > Three depths]), with the recommendation from step 2 and its reason.
	- What must not change while the run works?
	Record the answers in `interview.md` in the run folder ([Practices > Maintenance > Where a run keeps its work]). For tidy, run `^fix clean` and then `^fix validate` inside this run, their accounts in its folder and its Log covering them, and go to step 11.

4. Plan the run: the parts for the digests, one agent or a Team ([Practices > Maintenance > Sizing a run]), the effort in hours and the risk. Tell User, then continue.

5. Digests. Split the Instructions and the open work into parts, for example: project and plan; tasks; initiatives; the Guidance and any development rules; settings, directives and notes; the machinery, meaning what programs, tests, schedules and releases read. For each part write a digest in `review/` with five sections:
	- **Still true and needed**, each item with its source;
	- **Dead weight**, with sizes and examples;
	- **Contradictions and stale statements**;
	- **For the clean version**;
	- **Could not determine**.
	When a digest is done, record its size and SHA-256 (`shasum -a 256`, `sha256sum` or `openssl dgst -sha256`; without one, its size) in `review/seals.txt`. A digest is not edited after drafting starts.

6. Drafts. One writer writes every file of the Instructions afresh from the digests, not by editing the old files, under [Practices > Renewal > What to cut and what to keep], into `drafts/` under the live names. Every item under **Still true and needed** maps to a line of a draft or to a reason in the account. Carry over unchanged: Setting values, unless User chose otherwise in the interview; wording a program or test reads; and `GUIDANCE.md`, apart from history User agrees to drop.

7. The account, `account.md`:
	- each draft: the file it replaces, its size before and after, what changed;
	- what the drafts keep, and what they leave out;
	- what adopting them does not decide: every point a draft had to settle that stays User's;
	- what a restart must keep: the files the machinery digest says programs, tests, schedules or releases read;
	- the ways to adopt, each with its work and risk, and the recommendation.

8. Challenge. Agents that wrote none of the drafts review the drafts and the account against the digests and User's words: lost, stale, unusable, heavier than its job, wrong ([Practices > Renewal > One agent or a Team]). Where no second agent can start, run the challenge as a separate pass after re-reading the digests, and say in the account that it was not independent. Apply what holds up; record in the account each change applied and each not applied, with its reason; keep dissent.

9. User's inspection. Write the Memo ([Practices > Maintenance > The report]): one decision on adopting the drafts, with the ways from the account and the recommendation; for restart, one on the rule by which old records leave; and one for each point that adopting does not decide. Point User to `drafts/` and `account.md`. Answer questions; revise a draft on request and say what changed.

10. Install what User approved. Take the checkpoint ([Practices > Maintenance] rule 2). Leave in place, byte for byte, every file the machinery digest names. Re-read each live file; if it changed after the digests were made, carry the change into its draft and show it. Replace each approved file; `GUIDANCE.md` only with its exact approved text. Close or re-point open Tasks the drafts drop, under [Practices > Tasks]. For restart, run `^archive` with the rule User approved. Run the project's own checks, if it has any.

11. Write the account's final section and report in one Log ([Practices > Maintenance > The report]): the depth, the files replaced, sizes before and after, what was kept, the decisions still open (also added to the Plan's list of what waits for User), the checkpoint that undoes the change, and the run folder. STOP.
