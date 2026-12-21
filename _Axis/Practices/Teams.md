# Teams
> **Purpose:** Hand work to agents: decide and route, validate, choose the Team's size and shape, grow it, and accept or reject the result.

Every delegation is an Axis Team of Agents. Load this Practice before delegating work or accepting a delegated result. [Practices > Monitoring] monitors every Team at every size. Recorded Teams follow [Practices > Coordination], recorded child Teams [Practices > NestedTeams], Auxiliary proposal Teams [Practices > AuxiliaryTeams].

## One definition

An Axis Team of Agents is one spawner, one contract frame that serves as its charter, one or more seats, and one return. A Team of one is the common case.

- **Team ID:** the founding record's ID: the first seat's spawn Log for a Team of one or a light Team, the charter for a recorded Team, the Job for a scheduled Job attempt.
- **Slot:** a seat's short name, in its Marker's `label:` line.
- **Leader:** the seat that returns the Team's result: the only seat of a Team of one, or the slot the contract names, which may start after the others. A seat added later keeps the Team's leader (the spawner when none was named).
- **Charter of a light Team:** the saved contract copy, pinned by SHA-256 in each seat's prompt; re-sent to resume or re-issue a seat.

## Responsibility

Delegation transfers execution, never responsibility: the spawner stays responsible for the task, inputs, route, validation, every project write and the result. A delegate inherits conduct through its role text; authority comes only from its task contract; instruction status only from its prompt and the governing files pinned in it. Publishing, pushing, spending, signing in and contacting people are not delegable unless the contract says User granted them. Write the contract with `_Axis/Roles/Delegating.md`, which also states who may start whom, and send it by [Start-Subagent].

Strategy, priority, risk and integration stay with Main; delegated judgment is advice that Main checks against sources, except a recorded child Team's local acceptance by its sponsor. Relax this for a named class of work only on evidence, never because a mechanism for it exists. A Subagent never writes `_Axis/Followups/`: it returns a Follow-Up candidate with the proposed ask and owning record, and Main decides under [Practices > Followups].

Before delegating, read User preferences, [Settings > Budget], [Rules > Capabilities] and any task-specific Practice. Delegate when savings, isolation, parallelism, an independent view or a specialized role outweigh the handoff and validation cost.

## Three sizes

| Size | Used when | Writes |
| --- | --- | --- |
| Team of one | The default | The spawn Log, a Marker with the register lines of [Practices > Monitoring], the seat's Tracking file, the contract copy in `_Temp/Envelopes/` (with `envelope.py launch` also the prompt file and the Team's launch-ledger entry) and the deliverable; nothing more |
| Light Team | Several seats on one purpose, or a seat grows | The same per seat, plus a `TEAM:` contract part and one work folder with a subfolder per slot |
| Recorded Team | A need under When to record | Charter, Jobs, Messages, workspaces, revisions and budgets ([Practices > Coordination]) |

A Team of one or a light Team needs only a host that can start an agent: any storage, no Python. Seats run at once only where [Start-Subagent > Restrictions & Fallback] allows.

- **A light-Team seat keeps its contract's write scope**, shared files edited in place included; workspace rules and size limits bind recorded Teams only.
- **No recorded-layer hold applies to a Team of one or a light Team** (archive history unavailable, placement missing or copied, `guidance-drift`, a stranded `main-control.lock`, storage qualification, a native budget hold).

## Fixed shapes

| Kind | Shape |
| --- | --- |
| Lookup | Team of one, no peers, no growth; writes nothing, so its spawner writes its INTENT and DONE; `tracking: none` |
| Cross Examiner | Team of one, no peers, no growth; writes only its report and Tracking lines |
| Wiki | Team of one, no peers, no growth; writes `_Wiki/` under lock, returns its admin delta to Main |
| Local model | Text in, text out; only Main starts one, writes its Marker lines and checks its reply |
| A host's own helper | Team of one as Lookup or Worker, with the same boundary lines |
| Seat on another provider | Light-Team seat working on a copy outside the project |
| No second session | Main does the work and says so; growth is impossible |

Start a Lookup, Cross Examiner, Wiki or Local seat alone, under a Team ID of its own; `envelope.py launch` refuses one beside other seats, except as a child under a growth grant.

## When to record

A Team is recorded only for one of these needs, and work with one runs as a recorded Team:

1. A money or runtime ceiling enforced across launches, including a child Team's own share.
2. A scheduled Job ([Practices > Scheduling]).
3. An Auxiliary Agent's proposal Team.
4. A method needing recorded positions, fixed artifact revisions, checkpoints or a closing chain, such as a deliberative panel.
5. Work that must survive the loss of its leader and continue from records.
6. Seats started as separate program sessions that Axis supervises and can stop.

Seats that challenge each other need only peers unless the challenge must be recorded.

## Classify the work

Classify each bounded unit by the strongest reasoning it requires:

- **Preservation work** extracts, classifies, reformats or copies known values and citations without deciding what they mean. It suits a qualified Local Subagent when the return can be checked mechanically against the source.
- **Composition work** summarizes, drafts, combines, selects or omits material. It needs a matching demonstrated task-class aptitude and a semantic validator; otherwise route it to a standard-capability Subagent or keep it with Main.
- **Judgment work** determines truth, risk, security, strategy, priorities, conflicts, or what should be believed or done. Keep it with Main or a qualified standard-capability Subagent; passing a clerical task class never qualifies a small model for judgment.

Split a mixed task into stages only if Main can validate the boundary between them; otherwise route it by its most demanding class.

## Choose the route

Use the least costly route that is qualified for the work, not the cheapest model:

1. Main directly: delegation adds nothing, validation is as hard as the work, the task carries high trust, or no safe route exists.
2. Local Subagent: bounded text-in / text-out work with no file access, when the active model has matching evidence and Main can validate the return. A valid fingerprinted `class-score:` in [Practices > Flags] applies only to that transport, quantization, context, model and task class:
	- `PASS` permits bounded delegation with the validator chosen below.
	- `CONDITIONAL` permits delegation only for low-stakes work with mechanical validation, one retry and a ready fallback.
	- `FAIL` prohibits routing that class to the model.
	- A missing matching row does not establish dependable class aptitude; the five-fixture scorecard may support an explicitly low-stakes, mechanically verifiable transform, never a reliability claim.
	- An installer default or published recommendation only hints at candidates; it never overrides the per-machine class score.
	- `prompt-injection-refusal` is diagnostic only. Even `PASS` never relaxes the bans on Wiki ingest, secrets or security-sensitive trust decisions.
3. Worker on a standard-capability model: composition, judgment support, exploration, comparison, review, or a context-isolated workstream Main can supervise.
4. CX or Wiki Subagent: only for its own Practice and model requirements.

Host Capability Flags decide whether the route runs and whether spawns may be parallel; a missing capability changes the route or makes it serial, never lowers the required model capability. Pick the role from `_Axis/Roles/Delegating.md`.

## Validate before starting

State the validator before writing the prompt. If Main cannot define a check that catches the likely consequential failure, do not send the work to a small model. Choose every level the task needs:

- **Shape validation** checks markers, fields, types, counts, length and other literal output-contract requirements.
- **Preservation validation** compares names, numbers, quotations, dates, citations and required source facts exactly.
- **Semantic validation** checks roles, relationships, polarity, omissions and unsupported additions against the source. A valid output shape is not evidence that the facts have the right meaning.
- **Judgment validation** is review by Main or another qualified standard-capability model against the decision criteria.

Define required facts, prohibited claims, acceptable omissions, source-fidelity checks and the fallback first, so a fluent answer that reverses who did what, invents support or drops a qualification is rejected.

## Stage work when it pays

	source material
	→ qualified small model extracts, classifies, or preserves
	→ Main validates the structured facts
	→ standard-capability model reasons, drafts, or decides
	→ Main validates and accepts the final result

Use it only when the source shrinks without losing needed facts and the saving exceeds the routing, validation and fallback cost.

## Set up several seats

Name the deliverables, acceptance evidence, the leader, each slot's part and a method (it describes work, not permissions; none is preferred); ask User only for missing consequential information or authority. State who works independently, who reviews whom, whether responses and revisions are required, who synthesizes and who accepts. A Team asked to deliberate together needs the concurrency for it: report a route that cannot run the seats at once and revise the plan with User, never silently running waves.

| Pattern | Useful when | Method |
| --- | --- | --- |
| Delegated contributions | Parts can be produced separately | Assign parts, name dependencies and integration reviews, assemble one result |
| Assistance | An owner needs specialist help | Bounded questions and contributions; the owner integrates |
| Paired build and review | A draft needs sustained checking | Builder and reviewer iterate; roles may rotate |
| Independent assessment | Diverse first judgments matter | Freeze answers before revealing them, compare assumptions, reconcile or keep alternatives |
| Deliberative panel | A shared decision needs collective revision | Circulate drafts, respond to reviews, revise, synthesize, review the synthesis |
| Challenge and stress test | Claims need adversarial scrutiny | Probe assumptions and failure cases; authors answer with evidence |
| Custom or composed | The objective spans methods | Name phases and transitions; keep obligations and authority across them |

## Peers, leaders and acceptance

- **Peers** are the seats whose Markers carry the same `team:` line. They may read each other's Tracking files, Markers and notes and ask each other `ASK [to:{peer Session ID}]` for facts, interface agreements and the release of a claim. A peer's reply is advice; scope, acceptance and priority stay with the spawner. Seats of different Teams do not read each other.
- **Leaders** review their seats' work first, keep a verbatim register of frame challenges with dispositions, and synthesize.
- Acceptance has two levels: the leader's review, then the spawner's judgment of the synthesis, every challenge marked material and a stated sample of the rest. A material challenge the spawner rejects appears in the deliverable. Main accepts project changes.

## Growth

A Team grows only by hand-over under a growth grant.

**The grant.** A spawner may write one into a seat's `TEAM:` part: starts for the whole subtree (children, grandchildren and re-issues all count), a depth of at most 3, the roles allowed (Worker, Lookup, CX), a write scope inside the seat's own, and a runtime share. No seat has one by default; Lookup, Cross Examiner, Wiki and Local seats never do. A grant reserves nothing: each start is checked against [Settings > Max Concurrent Sessions] when made.

**The seat decides** whether to split, into what and with which validator, by this Practice, and writes `STATUS [team] grows: {n} seats, {reason}`. A grant permits; it never obliges.

**Hand-over.** The seat writes each child's contract and its notes into its work folder and returns, marked interim. The spawner checks the request against the grant mechanically (count, depth, roles, scope inside the seat's saved contract, runtime share, session cap), refuses only what falls outside it or a User hold, never re-judges the split, and starts the children in the seat's Team (with Python, `envelope.py launch --parent {seat's contract copy}`). They are the spawner's own seats for [Practices > Monitoring]. After their DONE, the spawner starts a continuation seat (`continues:` the seat) to review and synthesize, unless the seat's plan says to accept the children directly.

Under a growth grant a seat never starts agents itself, nor stays alive to lead its children. A child needing its own enforced money share is a recorded child Team ([Practices > NestedTeams]).

## Restart

A Team restarts its own stopped member, so its spawner need not. The spawner grants it at launch (`"restart": {"by": "leader" | "peers", "starts": N}` beside the seats, at most 10 starts for the whole Team); every seat's `TEAM:` part then ends `restart by {leader | peers}, up to {N} starts`, which grants the named seats this one kind of agent start.

1. **When.** A member has a stop record (its spawner's fence) or no Marker left, did not finish (no DONE with nothing open, no return line from its spawner), and is not continued yet. A quiet seat with a live Marker is its spawner's to stop ([Practices > Monitoring > Stop ladder]); a peer never fences one.
2. **Check,** where your host lets you run Axis programs: `python3 _Axis/Resources/envelope.py restart --by {your Session ID} --key {your seat key} --from {member} --check` writes nothing and says whether the grant allows it.
3. **Restart,** only where your host lets you start an agent: the same command without `--check` mints the successor (same contract and work paths, `spawned-by:` the spawner, `continues:` and `restarted-by:`, never past the old bound) and prints its launch card; start it at once with the prompt and seat key the card gives. The successor picks up from the member's notes and Tracking file and answers every open ASK addressed to the member.
4. **Fallback.** Where your host refuses a seat's agent start (on Claude Code Axis's guard refuses it, and every form of this command, `--check` included, for every helper), do not mint: write `ASK [to:{spawner}] restart {member} under the Team's restart grant`. The spawner re-issues it at once by [Practices > Monitoring] without re-judging it, and says which route held.

A restart never widens the grant: the contract copy is checked against its launch record, and a spent grant, a past bound or a member of another Team is refused. The spawner keeps every right over the successor.

## Accept, retry or fall back

Main never blindly forwards or writes a Subagent return. Run the acceptance checklist in `_Axis/Roles/Delegating.md`, mechanical checks first; every changed or produced path, evidence files included, must be inside the attempt's scope. Accept valid in-scope artifacts separately from a scope defect and keep the defect on record. Then confirm the chosen validation levels, required facts, prohibited claims, omissions and source fidelity. An interim return is waiting, not done.

Completion needs the deliverables and required reviews, not a count of lines or Messages. Preserve dissent, partial results and Main interventions; a seat's return, a complete study, an accepted change and a released implementation are different things. For recorded Teams, carry the checked scope and remaining gaps into each acceptance and close under [Practices > Coordination > Positions and checkpoints].

Retry once only when specific validation feedback can correct the failure and the recipe permits it; never until an answer happens to pass. On a repeated failure, a failed aptitude gate, an unverified fingerprint or an unavailable route, follow [Start-Subagent > Restrictions & Fallback] and record the downgrade.

[Settings > Budget] may steer optional delegation; it never overrides trust boundaries, model eligibility, Host Capability gates, task-class evidence or validation.

## Floors on every host

Without Python, the spawner writes the Marker lines, spawn and return lines and contract copy by hand and monitors by the manual steps of [Practices > Monitoring]. On cloud-synced or unknown storage, seats run one at a time.
