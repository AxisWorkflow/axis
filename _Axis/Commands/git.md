# ^git
> **Purpose:** Commit project changes locally and push them one way to a private remote.

1. Main Agent only. <!-- BEGIN GENERATED: role-gate git -->Auxiliary Agents and Assistants send a Message to Main; Observers refuse this Command; Subagents return the request without acting.<!-- END GENERATED: role-gate git --> Read `host-shell` under [Practices > Flags > Reading Flags] and require valid `yes` for mutation. Read [Practices > GIT] completely and follow its admission, repository-boundary, Subproject, and safety gates.

2. Interpret additional text semantically, never as raw CLI syntax:
	- `status`, `history`, or `diff` uses the read-only mode in [Practices > GIT > Command Modes].
	- `checkpoint {hint}` makes a local checkpoint only; the hint informs the drafted message but is never executed.
	- `connect`, `remote`, or a request to use GitHub enters Private Remote Setup after securing local state.
	- `push` checkpoints local changes, then pushes under [Practices > GIT > Push]; it never authorizes force.
	- `pull`, `fetch`, `receive`, `sync` or any request to bring work in from the remote: explain in one line that Axis pushes one way only and that a project moves to another computer by `^shutdown` and a copy of its folder; change nothing.
	- `undo` delegates to `^undo` and its confirmation.
	- Anything else, including no text, uses bare mode. Do not invent branch, tag, pull-request, rebase, or history-rewrite behavior in version 1.

3. If Git is missing, offer its official platform-appropriate installation per [Practices > GIT > Setup] and wait for approval before changing the machine. If no exact-root repository exists, invoking this Command authorizes Setup: initialize, safety-scan, add, and make the initial local commit. When `project-ready` is valid, follow `_Axis/Resources/Refresh-Project-README.md` immediately before that initial commit. A parent repository or ambiguous Subproject stops for User choice.

4. If the exact-root repository has no remote, checkpoint any local changes, then offer Private Remote Setup. Declining is a successful local-only result. When GitHub is accepted, check/offer `gh`, authenticate through its browser flow, confirm owner/name/private visibility, create the empty remote, establish upstream, push, verify, and record the setup without any credential-bearing URL.

5. With a configured upstream: immediately before an ordinary checkpoint, when `project-ready` is valid, follow `_Axis/Resources/Refresh-Project-README.md` once and include the result in staging. Checkpoint substantive local changes under [Practices > GIT > Checkpoints], then push under [Practices > GIT > Push]. Stop on unfinished Git state or unsafe staged content. Never fetch, pull, merge, rebase, stash/reapply, reset, force, or discard. A refused push holds shared writes and asks User which copy is live, as [Practices > GIT > Push] says.

6. A routine checkpoint or push finishes cleanly: its Git commit is the audit record. Log setup, a safety failure, a refused push, or configuration changes under the owning Practice.

7. Report one concise outcome: local checkpoint status, the push as `pushed`, `local only`, `remote not reached`, or `push refused`, and the one User action needed, if any. STOP.
