# Monitoring
> **Purpose:** Know from Axis records which delegated agents run, what each is doing and what waits for you, and act on quiet, silent and finished ones.

Every spawner follows this for its own seats at every Team size ([Practices > Teams]): Main, an Auxiliary owning a proposal Team, a recorded-Team leader. Load it before a spawn and at each turn while your seats run.

## Register

At spawn, the seat's Marker gets one line each after its other lines; `envelope.py launch` writes them, by hand follow [Start-Subagent > Markers]:

```text
spawned-by: {spawner Session ID}
label: {slot: letters, digits, hyphen}
team: {Team ID}
work: {project path}[, {project path}]
forecast-until: {UTC identifier time}
bound: {UTC identifier time}
quiet-minutes: {integer, default 30}
tracking: helper | manual | none
continues: {earlier seat Session ID}
```

`work:` names at most five paths; `continues:` appears only on a re-issue; `envelope.py launch` and `reissue` also write `key-sha256: {SHA-256 of the seat key}`, never the key itself, and programs then refuse a call under the seat's ID without the key. The Team ID is the spawn Log of the Team's first seat, or a recorded Team's charter. Times use the identifier form of [Practices > Timestamps]. `tracking:` is `none` when the prompt carries no TRACKING line (Lookup, Local, or [Settings > Tracking] below `writes`) and `manual` when the seat appends by hand. In your own Tracking file, write the spawn line at spawn and the return line when you close the seat ([Practices > Tracking > Checkpoints, Not Clocks]). Your seats are every Marker whose `spawned-by:` names you and every spawn line without a return line; never keep a list by hand. A `Subagent:` Marker without `spawned-by:` counts as Main's and is flagged `register-missing`.

## Signs of life

A sign of life is a new line in the seat's own Tracking file, timed by that file's modification time, not by its stamp, or a changed file under its `work:` paths. A Marker's age or renewal, a host notice, a message's text and your own activity are not. Each seat's TRACKING block carries its habits: a progress line at least every 30 minutes of work; before a step it expects to keep it quiet longer than its quiet limit, `STATUS [{scope}] waiting until {UTC identifier time} {what}` (`startup-state.py track --wait-minutes N` writes it); long commands under a time limit no longer than that wait; a notes file in its work folder kept current at each milestone; every question as an ASK.

## States and actions

| State | When | You |
| --- | --- | --- |
| starting | spawned under 10 minutes ago, no Tracking line yet | nothing |
| working | a sign of life within its quiet limit | nothing |
| waiting | its latest STATUS says `waiting until T` and T plus 10 minutes has not passed, or its latest DONE begins with the word `interim` | nothing; an interim return is waiting, never done |
| asking | an open ASK to your Session ID, your role or `any` | answer once with a REPLY |
| quiet | no sign of life for its quiet limit, counted from the later of its last sign and the end of a declared wait; or no INTENT 10 minutes after spawn | stop ladder step 1 |
| silent | a status question unanswered for 15 minutes | stop ladder from step 2 |
| finishing | DONE on disk, while its Marker is present or before your return line | accept from disk, then close it |
| finished | DONE and your return line | nothing |
| ended | no Marker, no DONE, no tombstone, still on your list | with a return in hand, note the missing DONE; otherwise salvage |
| stopped | a tombstone or your `stopped` return line | nothing; check writes after the stop |
| unknown | the monitor saw a gap between its passes of over ten intervals and at least five minutes, such as a sleep | wait 10 minutes before acting on quiet |
| observed | `tracking: none` | quiet only after its `bound:`; send no status question |

Flags: `overdue` (past `forecast-until:`; information only), `past-bound` (stop ladder from step 2), `peer-waiting` and `not-reading` (an ASK to a peer, or to the seat while it shows life, unanswered for 15 minutes), `undeliverable` (an ASK to a stopped, ended or finished seat), `retired-identity` (a line under an ID that a `continues:` Marker replaced; nobody's sign of life), `write-after-stop` (a change under its `work:` paths after the stop, except under a path another seat of yours holds: a seat that continues it, or one that runs or returned with a return line other than stopped, holds its `work:` paths from its spawn and the paths its INTENT scopes and `STATUS [claims]` lines name from each line, until its return line; a stopped or ended seat holds nothing) and `register-missing`.

These limits are the defaults; no Setting changes them. A seat's `quiet-minutes:` line overrides its quiet limit. A seat becomes silent only after an unanswered status question, so after a sleep every seat is at most quiet; a seat silent before the sleep is held too, since its 15 minutes may have run while the computer slept. The per-turn check holds the same 10-minute grace after a gap between turns; its check-only, recovery and gate modes keep a running grace but never start one. The monitor and the per-turn check wake the spawner for an open ASK whose author still has a Marker, or has none but a tombstone younger than 24 hours; an ASK whose author has neither is shown once, as ORPHAN, and never wakes it. Whether to act on an ASK follows the orphan rule of [Practices > Tracking].

## Questions, peers and claims

An ASK stays open until a REPLY names it. Peers, the seats with the same `team:` line, ask each other directly under [Practices > Teams > Peers, leaders and acceptance]; conflicts between peers and anything for the User go to the spawner, which sees every exchange on its board and may overrule one. A claim is an open INTENT scope or a `STATUS [claims] {paths}` line; it ends at its holder's DONE, stop or end. A taker writes `STATUS [claims] takes over {paths} from {Session ID}`.

## Returns

The DONE line and the deliverable on disk are the return: accept from disk under `_Axis/Roles/Delegating.md` > Accept the return, even before the host return arrives; then write your return line and delete the seat's Marker. A host may still hold a returned seat as continuable (Claude Code does until it is stopped). Once you no longer need it, close it on the host and write `STATUS [ended] {seat} closed`; until then every stop lists it as running. A DONE whose text begins with `interim` hands work back: the board shows the seat waiting, not finishing; start what it names, then close the seat (fence and re-issue, or a return line). A host return without DONE while the seat's `waiting until` line is current is interim: the seat is waiting, not done.

## Stop ladder

1. Status question: `ASK [to:{seat}] status: what are you doing, what is next, when will you next write?`, plus a host nudge where one exists. A REPLY within 15 minutes returns it to working.
2. Stop request: `ASK [to:{seat}] stop at your next checkpoint: update your notes, write DONE with what you have, and return.` Wait 10 minutes.
3. Fence: `python3 _Axis/Resources/startup-state.py --root . stop --session {your Session ID} --key-file _Axis/Secrets/session-keys/{your Session ID}.key --target {seat} --reason {text}` (a seat that leads others passes `--key {its seat key}` instead) writes `{seat}.kill` with `killed-by: {your Session ID}`, after checking that the seat's `spawned-by:` names you; without Python, check that line and write the three lines `^kill` writes. Never stop another spawner's seat. Write your `stopped` return line.
4. Host stop, after the fence, never instead of it.
5. One Log Event with the evidence: the last sign of life and the unanswered questions.
6. Salvage: the seat's notes, its Tracking lines, and `git status` and `git diff --stat` limited to its write scope; mark each change complete, partial or unknown; flag writes after the stop; never replay an uncertain outside effect.
7. Finish the work or re-issue it once.

Never continue a returned or stopped seat under its old Session ID. Re-issue with `envelope.py reissue --spawner {your Session ID} --key-file _Axis/Secrets/session-keys/{your Session ID}.key --from {seat}`: a new Session ID and Marker with `continues: {old ID}`, the same contract with the ID replaced, and the earlier notes named as sources. It works for every seat `envelope.py launch` started, refuses a seat whose Marker is under an hour old and untombstoned (stop it first), and fences the old seat by step 3 before minting, finished or not; the Tracking helper then refuses lines under the old ID (`lease_killed`), even after its successor's Marker is gone.

A Team with a restart grant restarts its own stopped seat ([Practices > Teams > Restart]); the successor keeps `spawned-by:` you and adds `restarted-by:` and `continues:`, so it is your seat like any other. When a seat asks you to restart a member under the Team's restart grant, its host refused the Team its own start: re-issue that member at once without re-judging it, and say in your return line which route held.

## Tools

- `python3 _Axis/Resources/agent-board.py --root . --spawner {your Session ID}` (or `--team {Team ID}`, `--tree`) shows each seat's state, flags, last sign of life with its evidence, and open questions. It writes nothing. In its JSON, `watching` is the count of seats shown; the key name is frozen for programs that read it.
- `python3 _Axis/Resources/agent-monitor.py --root . --spawner {your Session ID}` (optional) prints one line per new event, reports every open item when it starts, keeps one cursor file in `_Temp/Monitor/` and ends when your Marker is gone. `--once` makes one pass and exits 3 when something needs you; `--exit-on-event` exits 3 at the first such event; a seat waiting on an interim DONE counts as such an event. A second monitor for the same spawner on the same computer prints SECOND-MONITOR; stop one of them.
- `python3 _Axis/Resources/agent-monitor.py --root . --spawner {your Session ID} --extend {seat} --minutes N` (or `--until {UTC identifier time}`) gives a running seat of yours a later bound. It writes `STATUS [bound] {seat} until {UTC identifier time}` in your own Tracking file through the Tracking helper (pass `--key` or `--key-file` as for `track`); the board takes the newest such line of the seat's spawner over the Marker's `bound:`. Never edit a seat's Marker to move its bound.
- `turn.py` lists up to six `Handle before answering:` items at every turn while you have seats, and says when your monitor has stopped. Handle them first. This works on every host; between turns nothing runs, so on a host that cannot wake you a question waits for your next turn.
- A host accelerator only wakes you: a background command that ends (such as `agent-monitor.py --exit-on-event`), a host monitor of its output, a message into a running seat, a host scheduler. On any wake, read the board and act on the records, never on the notice's text.

## Without Python

Each step is one command over a glob, never a loop over a typed list; on a host without a shell, read the same files with its file tools.

1. Your seats: `grep -l 'spawned-by: {your Session ID}' _Axis/Agents/*.md`, `grep -h -e ' - STATUS \[spawn\]' -e ' - STATUS \[return\]' _Axis/Tracking/{your Session ID}.md` and `grep -l 'killed-by: {your Session ID}' _Axis/Agents/*.kill`.
2. For each seat: its Marker, `tail -n 3 _Axis/Tracking/{seat}.md` and `ls -lt {work path} | head -3`, and its newest bound line: `grep -h ' - STATUS \[bound\] {seat} until ' _Axis/Tracking/{your Session ID}.md | tail -n 1`.
3. Questions to you: `grep -h -e ' - ASK \[to:{your Session ID}\]' -e ' - ASK \[to:{your role}\]' -e ' - ASK \[to:any\]' _Axis/Tracking/*.md`; one is closed once any file has `REPLY [re:{its time} {its sender}]`.
4. Apply the table above and act.

## Limits

- A seat stuck inside one tool call looks like any quiet seat: it gets a status question and, unanswered after 15 minutes, the stop ladder. So does a seat that forgot to declare a long wait.
- A seat whose sandbox refuses its writes looks quiet until its return says so.
- `write-after-stop` reads file times, not authors: a stopped seat's own late write under a path another seat holds is not flagged, and neither is a deletion inside a folder that holds such a path. Salvage still checks `git status` over the seat's write scope.
- Seats run as programs outside the project are seen only at their start and end.
- The default limits are starting values, not measured optima.
- Monitoring has run against live seats only on Claude Code on one Mac, once and in part: launches, the background monitor waking the spawner on a seat's question, replies, returns, a spawner's stop and re-issue of its own seat, and growth by hand-over through its continuation seat. The per-turn seat items, a sleep or wake, a status question and a stop request have not been seen live; on every other host it is designed, not observed.
