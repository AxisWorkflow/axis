# Version Control
> **Purpose:** Define safe Git setup, local checkpoints, the optional one-way push, and rollback.

Git is optional but recommended. Use Git for version history, local checkpoints and reviewed rollback. A successful push to a private remote on another computer provides an off-site backup of the committed history. A configured private remote receives pushes of the committed history, one way: no Axis command fetches, pulls or merges from a remote into the project. The push is not a backup of the project folder as a whole. Only tracked, pushed versions are covered. Uncommitted work, Wiki content, Tracking, Markers, most Flags, plaintext Secrets, `_Temp/` and ignored files stay outside that backup. `^backup` archives the whole folder with plaintext Secrets excluded by default. Protect external archives separately. A project moves to another computer by `^shutdown` and a copy of its folder ([Practices > Portability]). Creating the remote is the User's decision. After User connects one, `^git`, `^save`, `^shutdown` and Auto Send push to it under Push below without asking each time. This grants no fetch, pull, merge from the remote, rebase, reset, force-push, visibility change, or new remote.

One active working copy is the default. Never infer a multi-user Git workflow from a shared remote. Require explicit project instructions or Directives for additional coordination within these rules. Replacing a shipped instruction requires an owner-approved Customization under [Practices > Customizations]. Keep every applicable role and approval gate.

## Admission and Repository Boundary

- Main Agent only performs setup, checkpoints, pushes, or rollback. Auxiliary Agents and Subagents refuse and route the request to Main.
- Read `host-shell` under [Practices > Flags > Reading Flags]. Git mutation requires valid `yes`; otherwise explain the closest manual action and STOP.
- Resolve the exact project root with `git rev-parse --show-toplevel`. Exact root is eligible. A parent root enters Subproject Repositories below; never initialize or operate on the parent by accident. An inner repository outside an approved Subproject arrangement also stops.
- Refuse while another fresh writer, fresh lock, unresolved Message that affects the same paths, or an unfinished merge, rebase, cherry-pick, revert, bisect, or sequencer operation exists. Never use a new Git operation to cover an incomplete old one.
- Never run raw additional text as a Git CLI tail. Interpret User intent into this Practice's bounded operations.

## Setup

User invoking bare `^git` authorizes local setup when no exact-root repository exists:

1. Check `git --version`. If Git is absent, identify an official installation method for the current platform, present the exact machine change, and offer to perform it. Install only after User approves; failure leaves Axis usable without Git.
2. Before `git init`, inspect the workspace for nested Subprojects (anchor-carrying folders). If any exist, follow Decision Point and Record first: confirm User wants parent version control, select each resulting arrangement, then initialize and apply those choices. If User leaves the parent unversioned, do not initialize or stage it.
3. Check repository identity with `git config --local --get user.name` and `user.email`, then the inherited values. If either is missing, ask User for it and write it repository-locally by default. Never invent an email, copy one from project content, or change global configuration unless User explicitly asks.
4. Run `git init` at the project root. Verify the shipped `.gitignore` and `.gitattributes` exist.
5. Stage with `git add -A`, run the Subproject and staged-content gates under Checkpoints, and commit `axis: initial project state`. A clean initial tree is an error to explain, not permission for an empty commit.
6. Add or update a logical `Git` tool declaration in `_Axis/ENVIRONMENT.md` with `tool:git`, a fallback of working from the local files alone, and official public re-establishment guidance. Write its setup Event before the initial commit when possible; otherwise include it in one immediate setup commit.

**Nested projects:** if `git rev-parse --show-toplevel` points to a PARENT folder, the project already sits inside another repository. A valid Subproject may remain parent-tracked, become an independent ignored repository, or become a submodule; do not `git init` until User chooses below.

**Detachment:** a project must never carry the Axis template's history. Projects installed from the release ZIP have none. If User cloned the public Axis template instead, explain that its history is not project history and obtain explicit confirmation before removing that exact `.git` directory and initializing a fresh repository.

## Private Remote Setup

After local setup, or whenever an exact-root repository has no remote, finish the local commit first and offer a private GitHub remote. Declining leaves a complete local repository and is never an error.

1. Check `gh --version`. If absent, offer an official installation exactly as for Git; do not require `gh` for an existing Git remote or a non-GitHub provider.
2. Check `gh auth status`. If authentication is absent, offer `gh auth login` through its browser flow. Never ask User to paste a token into chat, run a show-token option, copy authentication into `_Axis/Secrets/`, or infer login from an installed CLI.
3. Confirm the owner, repository name, and visibility. Default to private. Create an empty repository - no generated README, license, or `.gitignore` that could introduce unrelated history - then add it as `origin`, establish the current branch's upstream, push normally, and verify both upstream and visibility.
4. Add or update a logical `Git Remote Authentication` declaration in `_Axis/ENVIRONMENT.md` with `manual` revalidation, a fallback of working without the remote (the history stays local), and `Ask User` or public authentication guidance. Record the remote provider and confirmed visibility in one Note and one Event, never a credential-bearing URL or account token.

Creating the remote is the authorization boundary. After it is connected, `^git`, `^save`, `^shutdown` and Auto Send push to it without asking on each operation. Public visibility, a new remote, or a remote/visibility change always requires a fresh explicit decision.

## Push

A push sends the committed history to the remote, one way. Never run `git fetch`, `git pull`, `git remote update`, or a merge, rebase or reset onto a remote branch for an Axis command; the remote-tracking branch moves only when a push succeeds. Suppress credential-bearing output and never place a remote URL in a Log.

If `_Axis/Flags/rebase-pending` or `_Axis/Flags/rebase-sync-suspended` is present, do not push. Keep the suspension until User decides how to bind the replacement history. Read [the rebase procedure](../Resources/Rebase.md).

1. **Target.** Push the project's one branch to its configured upstream. With no upstream and exactly one remote, the first push sets it (`git push -u {remote} HEAD`); with more than one remote, ask User which one receives the pushes. Never create another branch for project work. With no remote, checkpoints stay local; offer Private Remote Setup only from `^git`.
2. **Push.** Commit first under Checkpoints, then push normally, never with force. A push with nothing new is a successful no-op.
3. **Remote not reached.** A network, authentication or host failure keeps the local commit. Report `remote not reached` and push again at the next occasion.
4. **Refused push.** When the remote refuses because it holds commits this project lacks (Git reports a non-fast-forward or says to fetch first), another copy of the project has pushed work: the sign of a second live copy. Do not fetch, merge, rebase or force. Hold every shared write and tell User in one line that another copy of this project has pushed work this copy does not have, and ask which copy is the live one. After the answer, Log one Event naming the refused push and the answer. When User keeps this copy, continue here and push no more in this session; when User keeps the other copy, run `^shutdown` here. Bringing the remote back in line is User's own step outside Axis.

Report a push as `pushed`, `local only` (no remote, or no push in this session), `remote not reached`, or `push refused`.

## Command Modes

- **Bare `^git`:** no repository means Setup; local changes mean a checkpoint; then, with a remote, push. With no remote it may offer Private Remote Setup.
- **`push`:** checkpoint any local changes, then push.
- **`^save` and `^shutdown`:** commit their checkpoint, then push when a remote is configured.
- **`^resume`:** never contacts a remote.
- **Read-only intent:** `status`, `history`, and `diff` inspect bounded local Git facts without staging, committing, contacting the remote, or writing an Axis Event.
- **Local checkpoint intent:** `checkpoint` commits after all gates but does not push. Additional natural-language text is a commit-message hint, never shell syntax.

## Checkpoints

- Commit locally at meaningful moments: during `^save`, from `^git`, at milestones, and before rollback.
- **Auto Send.** When [Settings > Auto Send] is `on` and an upstream exists, Main commits at each milestone without asking: after each Log Event it writes, other than the `Session Starting`, `Session Started` and `Shutdown by User` lifecycle Logs, and in `^shutdown`. It commits the whole eligible state as `axis: checkpoint - {Log Subject}`. It pushes under Push in `^shutdown`, and at the first such commit after [Settings > Auto Send Interval] minutes have passed since the newest commit the remote holds (`git log -1 --format=%ct @{upstream}`, read locally). A failed gate or a remote not reached pauses sending until the next `^save`, with one line to User; a refused push follows Push.
- During `^save`, write the Save Event before staging. The Snapshot and its audit Event enter the same commit. A later `^shutdown` Event is post-checkpoint operational evidence; it reaches the remote only with a later commit.
- Use `axis: {event}` messages: `axis: initial project state`, `axis: snapshot {timestamp}`, or `axis: checkpoint - {concise semantic summary}`. Draft from the actual diff; never include secret data, local paths, or raw User prose unnecessarily.
- Do not create an empty commit. A clean tree is a successful no-op.
- Before every `git add -A`, run the Subproject gate below. After staging, inspect `git diff --cached` without printing discovered secret values. Block if a staged addition contains a secret-looking value, any `_Axis/Secrets/` path other than `.recipient`, `.capsule.age` or `.identity.age`, a complete nonce-bound Subagent Prompt Envelope under `_Axis/Logs/`, or a raw embedded source block over 8 KB under `_Axis/Logs/`. Report only file and rule. Move plaintext credentials to `_Axis/Secrets/`; replace prohibited prompt/source copies with the redacted metadata required by [Start-Subagent].
- Before a `^git` or Auto Send checkpoint commit, run the commit gate of `^save` step 8, with the same manual fallbacks; a refusal stops the commit and is reported like a blocked staging check.
- Besides the staged-content check above, the commit gate refuses only an edit to a write-once record (moving or deleting one is allowed) and a new record whose name is not a valid timestamp; a file in the archive folder that is not a record is reported and refuses only when staged as new. It repairs the broken links in staged files whose target is certain, prints each repair, prints the number of broken links left, and never refuses because of a link ([Practices > LinkMaintenance]).
- Session Flags, Markers, Tracking, `_Temp/`, `_Trash/`, plaintext Secrets and `.binding`, and Wiki content stay ignored. Only the `_Axis/Secrets/.recipient`, `.capsule.age` and `.identity.age` of a capsule set up before release 3.37 may stay tracked from the Secrets directory (Secrets below). Project Subfolders and parent-tracked Subprojects are committed; exact-path ignored Subprojects are independent; submodules contribute only their gitlink.
- `_Archive` inside the project is committed like any folder. An archive folder outside the project is never in Git; a move there shows as a deletion ([Practices > Archiving]).
- A routine `^git` checkpoint or push uses the Git commit as its audit entry and writes no separate Event after the commit, because that would immediately dirty the committed tree. Log setup, remote/visibility changes, a refused push, rejected safety gates, and rollback as their owning procedures direct; write any Event that belongs in a checkpoint before staging it.
- A failed commit or push is reported exactly. Never claim a push from a local commit alone.

## Update checkpoints

Every completed update has its own local checkpoint before ordinary work resumes. After fresh-session adoption, startup migrations and compaction, Main stages the eligible update state, its receipts and reconciliation records, runs the Secrets and complete-envelope checks plus the commit gate of `^save` step 8, then commits locally as `axis: adopt update {transaction}`. The staged completion receipt binds each reconciliation edit to its exact bytes, so an edit the update required passes the write-once check without User action; any other change to a write-once record still refuses. This includes delegated `^^update`: the child Main owns its checkpoint; the parent verifies the reported commit and never writes the child's Git state. An updater-only first step checkpoints after `finish-updater` before step two. The move of the project files to `_Instructions/`, with its receipts and repairs, enters this checkpoint; a move made at a start that adopted no update is committed the same way before ordinary work, as `axis: move project files to _Instructions`. Do not initialize Git just for an update, commit through a parent's repository, or push merely because adoption finished.

Before the pre-update and updater-only checkpoints, identify the installed checker version and test the actual staged view, including configured hooks. The target checker must already be installed by a supported verified transaction before it runs; an old checker refusal cannot be hidden by a no-verify commit. After adoption, verify that the commit exists, contains the transaction and adopted version, and leaves no eligible update changes uncommitted; fresh session lifecycle files may follow it. Parent `^^update` requires this evidence, not just a reported version. A first Git commit still checks all new records.

If no exact-root repository or usable Git exists, report the local update and checkpoint unavailable. If a real gate fails, report `checkpoint blocked` with the check and exact paths immediately, preserve receipts and continue only unrelated safe work. Repair under current authority or follow [Practices > FaultTolerance > Checker defect on an authorized path]; never postpone an unexplained refusal until the next save. No checkpoint Event is written after its commit merely to report success.

## Secrets

Plaintext `_Axis/Secrets/` stays ignored, even in a private repository, and Secrets never travel through Git: no Axis command seals, sends or receives them. A copy of the project folder carries them unencrypted ([Practices > Portability]).

A project that set up the encrypted capsule before release 3.37 keeps `_Axis/Secrets/.recipient`, `.capsule.age` and `.identity.age` tracked as they are. They hold the Secrets of their last seal and are no longer refreshed; untrack them only on User's instruction. Its identity stays outside the project at `~/.axis/keys/{key-id}.agekey`. Capsules already pushed stay in the remote's history, readable by anyone who has that history and the identity or its password: if either is exposed, rotate every credential they held.

## Subproject Repositories

Every recognized Subproject uses one explicit arrangement:

1. **Parent-tracked.** The Subproject has no inner `.git` file or directory. The parent's repository versions all child files alongside its own. The parent's history, and every push of it, includes the Subproject.
2. **Independent repository.** The Subproject carries its own `.git` repository and may push to its own remote or hosted GitHub repository, one way as under Push: no Axis command fetches into it. Add that child's exact root-relative path to the parent's `.gitignore` (for example, `/Clients/Acme/`). The parent's history and its pushes do not include the child; a copy of the whole project folder does. Never write a broad ignore rule that covers many nested projects at once, because that would also hide parent-tracked children and the required `.gitkeep`.
3. **Intentional submodule.** Add the Subproject with `git submodule add`, so the parent records `.gitmodules` and a gitlink to one child commit. The parent's history holds only that pointer; a copy of the whole project folder carries the child's files.

A nested Git repository is NOT automatically ignored by the parent. If a parent runs `git add` on an unignored embedded repository, Git normally warns and stages the directory as a gitlink (mode `160000`); it does not stage the child repository's ordinary files. That is incomplete unless User intentionally selected a submodule.

### Decision Point and Record

Git stores the arrangement; Axis does not duplicate it as a Setting. The authoritative state is the parent's tracked files, the exact child rule in `.gitignore`, or the `.gitmodules` entry plus gitlink.

Main Agent must STOP and ask User to select one of the three arrangements when User creates/moves a nested Project, a new immediate child is ambiguous, parent version control is enabled around a child, or the staging gate finds an incomplete/conflicting arrangement. Ask before initializing/removing a repository, editing `.gitignore` or `.gitmodules`, adding a remote, or staging the child. Explain what the parent's history and its pushes include. Never silently choose parent-tracked merely because a child has no `.git`.

If the parent is not a Git repository, parent-tracked and submodule modes require enabling parent version control. A child may still be independent, but enabling the parent later reopens this decision.

After User chooses:

- **Parent-tracked:** require no inner `.git`, exact ignore rule, or `.gitmodules` entry. Removing existing child history needs separate confirmation.
- **Independent repository:** retain/initialize the child's repository and add only its exact path to the parent ignore rules.
- **Intentional submodule:** require a retrievable child remote and use the normal submodule procedure so `.gitmodules` and gitlink agree.

Apply the choice when `host-shell=yes` and Git is available; otherwise provide and later verify the exact changes. After applying it, verify the exact repository state; never claim or record a completed configuration that was not verified. Write one parent-project Note and one Event with subject `Subproject repository arrangement: {path}` recording the non-secret operational evidence. Git remains the operational source of truth.

Before any parent-level `git add -A`, inspect every KNOWN nested Subproject - recognized Subprojects and incomplete candidates alike. A child with no inner `.git` whose files are not already parent-tracked is unconfigured, not automatically parent-tracked. If any child is new, ambiguous, contradictory, or incomplete, follow this Decision Point and STOP.

## Rollback

- Determine whether User means uncommitted changes, one path, one commit, or the whole project. Show the exact target and affected paths, then confirm before overwriting working content.
- Preserve unrelated current work with a normal safety checkpoint when one can be created. A clean tree needs no pre-undo commit.
- Undo a whole commit with `git revert --no-commit {commit}`, inspect the inverse, write its Event, and commit it as `axis: revert {summary}` so published history stays linear and reversible.
- Restore one file/folder with `git restore --source={commit} -- {path}`, inspect the result, write its Event, then commit it as `axis: restore {summary}`.
- Restore an old whole-tree state into a new recovery commit with its Event; never use `reset --hard` or rewrite shared history.
- The move of the project files to `_Instructions/` has no way back of its own: the next start moves them again. To go back behind the update that brought it, delete nothing and finish in one sitting, because `_Trash/` is swept after two days: after the safety checkpoint, which this way back requires (on a clean tree the last commit is that checkpoint; when none can be made, stop and report it), note each `Reference move` Log with reason `Project files to _Instructions`, because the restore removes them; move every file in `_Instructions/` that the checkpoint taken before the update does not track to one dated folder in `_Trash/`, each at its own path inside it; restore that checkpoint into a new commit, as above; then put back from that folder each file a noted Log names as target whose source the checkpoint does not track, at that source, and into `_Instructions/`, at its own path, every file no noted Log names. What stays in the folder are the moved copies of files the restore brought back at their earlier place; their newer state is in the safety checkpoint. The restore also returns every other tracked file to that checkpoint, work committed outside `_Instructions/` after the update included; that work stays in the safety checkpoint and in history. If it stops before the put-back, tell User the folder's path: it holds User's files until they are put back.
- Verify the resulting diff/commit and Log the confirmed recovery before its final checkpoint when an Axis Event is needed. The recovery commit reaches the remote with the next push.

## Cautions

- A remote receives pushes; it is not a distributed Axis lease. Session Markers are intentionally ignored, so the remote cannot show that another copy stopped. Run `^shutdown` before copying the folder, and keep one copy working; a refused push is the only later sign of a second copy, and without a remote there is none.
- Cloud-synced folders can corrupt repository state and file locks; prefer a plain local folder for Git-backed projects.
- The pushed history omits Wiki content, plaintext Secrets, ignored independent Subprojects, host authentication, installed tools, machine/session Flags, Markers, Tracking, scratch, and Trash. A copy of the whole folder, or `^backup`, carries them.

## Local history cutoff

`^rebase` follows [the rebase transaction](../Resources/Rebase.md). Suspend pushes to an upstream on the old graph. Reconnecting requires a separate User decision.
