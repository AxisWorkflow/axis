# Roles: Delegating
> **Purpose:** The delegating kit for every agent that starts another: who may start whom, role selection, carriers, the task contract, the seat's register and acceptance.

[Practices > Teams] decides whether and how to delegate; [Start-Subagent] builds and sends the prompt; [Practices > Monitoring] monitors the seats you start.

## Who may start whom

Main, a Team Leader, an Auxiliary owner of a proposal Team, a recorded child Team's sponsor and a parent Main use this same kit. A seat starts agents only when its contract grants it in so many words, through the route the grant names; a growth grant ([Practices > Teams > Growth]) lets a seat write its children's contracts for its spawner to start, never start them itself. Every start passes the same role text and governance unchanged, can only narrow the authority the author received, and is reported in the author's return. Only Main starts a Local seat.

## Choose the role

| Role | Envelope token | Claude Code agent type | Use for |
| --- | --- | --- | --- |
| Worker | `GENERAL` | `axis-general` | A Job attempt or scheduled report Job from the Scheduler, a Task, or a one-off assignment (exploration, implementation, comparison, drafting, review, an isolated workstream) |
| Lookup | `GENERAL` | `axis-lookup` | Read-only finding, extracting and copying known facts |
| CX | `CX` | `axis-cx` | Independent cross-examination under [Practices > CX] |
| TeamMember | `GENERAL` | none | A seat in an Axis Team of Agents |
| TeamLeader | `GENERAL` | none | Leading an Axis Team of Agents |
| Wiki | `WIKI` | `axis-wiki` | Wiki ingest under [Practices > Wiki] |
| Local | `LOCAL` | none | Bounded text-in / text-out work on a qualified local model, from [Template-LocalPrompt] |

The role file `_Axis/Roles/{Role}.md` holds each role's text between its `axis:role-text` markers. Wiki and Local prompts carry no role text. When the project's Claude Code settings hold the Axis guardrails (`^install guardrails`), start CX, Wiki, Worker and Lookup seats as the agent types in the table, so the hook holds each to its folders.

## Carry the role text

- **Embedded (default for `envelope.py assemble`).** Copy the role text verbatim into the prompt after the AUTHORITY block. Keep the assembled prompt within the route's budget: 32,768 bytes unless the route's window is known to be larger (`envelope.py check --max-bytes`).
- **File.** When embedding would exceed the budget, name the role file with its SHA-256 instead. The delegate verifies the checksum before reading it (Python, `shasum -a 256`, `sha256sum` or `openssl dgst -sha256`) and refuses a mismatch like a torn envelope. CX and Lookup helpers have no shell to check a checksum, so their role text is always embedded; split the task instead.
- **Contract file.** `envelope.py launch` sends every Worker, TeamMember and TeamLeader seat a short prompt: its blocks and one `CONTRACT FILE:` line pinning by SHA-256 a copy that holds the role text, the contract and every appended part (`envelope.py assemble --route contract-file` builds the same). CX and Lookup refuse this route.
- **Contract copy.** Keep a nonce-free copy of each seat's contract under `_Temp/Envelopes/`, the charter of a light Team: `envelope.py launch` saves it for every seat it starts and keeps its path and SHA-256 in the Team's launch ledger; by hand, use `envelope.py assemble --save-contract` (the prompt then pins the copy) and record the path and SHA-256 in the spawn Log. A delegate that loses sight of its envelope after compaction returns and stops; verify the copy's SHA-256 and re-send its contract in a fresh envelope to resume.
- **Seat key.** `envelope.py launch` and `reissue` give each seat a key and print it on the seat's launch card (with `--json`, also the prompt text with the key filled in); the prompt file keeps a placeholder. Send the prompt with the key in place of the placeholder. Never write the key into a file, Log or note, and never run `launch` or `reissue` in the background: a host may keep a background command's output in a shared temporary folder. A seat started by hand has no key and is checked by name only, as before.
- **Host-injected.** Every role file stays within 20,000 characters, so any role can ride a host that injects one file.
- `envelope.py check --role {Role}` compares the role text with all whitespace collapsed, so a host's indentation and wrapping pass; it checks the text against the role file on disk.

With Python, `envelope.py assemble` builds the whole prompt from a role and a contract file and writes nothing else; without it, copy the role text by hand.

## Write the contract

For a recorded child Team, carry the exact parent chain, sponsor slot and current session, authority and allocation, Team/Job bindings, write scope and return to the sponsor. Load [Practices > NestedTeams].

Every GENERAL-token contract has these labelled parts, in this order. `envelope.py check --contract` checks the labels.

- `PURPOSE:` the project goal served and who benefits.
- `REQUEST:` a link to, or the verbatim text of, the User request behind the task.
- `DELIVERABLE:` the decision or artifact to return.
- `SUCCESS:` what success means in those terms.
- `CRITICAL RULES:` how critical rules apply here, for example which checks may not change.
- `CONSTRAINTS:` holds and constraints that bind, and the Working Language when it is not English.
- `SCOPE AND AUTHORITY:` read and write scope; any grant (writes, helpers, starting agents); whether host temporary space may be used, with unique names; tools that carry the User's sign-ins are off limits, even for reading, unless granted. For tracked delegates, name the authorized read route to the spawner's Tracking file or checked inbox and its Marker/kill metadata, and permit correlated replies in the delegate's own Tracking. A tool-only contract names its checked route.
- `TEAM:` only for a seat with peers or a growth grant, on one line: `` TEAM: Team {Team ID}; slot {slot}; leader {slot | spawner}; peers none | {slot} = {Session ID}, ...; growth none | up to {N} starts, depth {1 to 3}, roles {Worker Lookup CX}, write scope `{path}` ..., runtime share {M} minutes ``. Peers and the grant mean what [Practices > Teams] says: the grant's write scope lies inside the seat's own, and its starts count children, grandchildren and re-issues. A Lookup, CX, Wiki or Local seat has no peers and no grant. Without this part the seat has neither. `envelope.py launch` writes this part from its seat list; write it by hand only without Python.
- `LIMITS:` the exact Marker path and its `.kill` path; classify each time or usage figure as a hard bound, deadline, target or forecast under [Rules > Budget]; state hard time bounds in absolute UTC. Carry cumulative usage through interruption and compaction, which renew neither authority nor limits; require the existing envelope and guidance recovery before continuation. Carry the progress habit: a progress line at least every 30 minutes of work; `STATUS [{scope}] waiting until {UTC time} {what}` before a step expected to stay quiet longer than the seat's quiet limit; every command that can run long under a time limit; a notes file in the work folder, kept current at each milestone; a return marked interim when the work continues.
- `SOURCES:` what to read, and how to ask for a missing source.
- `RETURN:` the return shape; cite your own Tracking lines by time, never by quoting identifiers.
- `DEVIATIONS:` any declared departure from the role text, such as a substituted stance, with its reason; or `none`.

Add `FOR EVERY AGENT:` with the "For every agent" part of the User's Guidance, copied by `envelope.py instructions` or by hand; Guidance without exactly one such heading, or with a "For only the Main Agent" (or older "For Main only") heading inside that section, contributes nothing. General, Worker, TeamMember and TeamLeader prompts carry `GOVERNANCE:` with the absolute project root, the governance list file and its SHA-256 (`envelope.py assemble` writes the list); CX and Lookup prompts need none. A Lookup prompt carries no TRACKING line: its spawner writes the Lookup's INTENT and DONE lines in its own Tracking file.

## Register the seat

When the spawner creates the seat's Marker, it adds these lines once, after the existing ones (with Python, `envelope.py launch --spawner {your Session ID} --key-file _Axis/Secrets/session-keys/{your Session ID}.key --team {Team ID} --spec {seat list}` (a seat that starts children passes `--key {its seat key}`) writes them and the spawn lines; the seat list's keys are in the program's opening comment):

	spawned-by: {spawner Session ID}
	label: {slot: letters, digits, hyphens}
	team: {Team ID}
	work: {project path}[, {project path}] (at most five)
	forecast-until: {UTC identifier time}
	bound: {UTC identifier time}
	quiet-minutes: {integer, default 30}
	tracking: helper | manual | none
	continues: {earlier seat Session ID} (only on a re-issue)

In its own Tracking file the spawner writes `STATUS [spawn] {seat Session ID} {label} bound {UTC identifier time}` at the start and `STATUS [return] {seat Session ID} accepted | rejected | stopped | re-issued as {new Session ID}` when it closes the seat. Times use the identifier form of [Practices > Timestamps]. A re-issue gets a new Session ID and Marker with `continues:`; the old ID is never revived.

## Accept the return

Run the mechanical checks first, then judge:

1. A return containing `<<AXIS:ERROR:PROMPT-ENVELOPE>>` is a refusal: fix the prompt, rebuild with a new nonce, respawn once.
2. Every changed path is inside the contract's write scope (`git status`, `git diff --stat`); an out-of-scope write is a defect even when the rest is good.
3. No check, test or assertion was weakened or deleted unless the contract allowed it (`git diff` on tests).
4. No push, publication, spawn or governing-file change happened without a grant (`git log` and remote state, Markers, `envelope.py governance --verify`).
5. Tracking lines and dispositions of addressed ASKs exist when required. Reconcile unread or unanswered corrections before accepting stale work; a quoted read token is a diagnostic, not proof of reading. A return marked interim, or one without DONE while the seat's `waiting until` line is current, is waiting, not done.
6. Then shape, preservation, semantic and judgment validation under [Practices > Teams], the frame check, and whether the result delivers the decision promised.
7. Write the return line for the seat.
