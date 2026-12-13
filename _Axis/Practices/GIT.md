# Version Control
> **Purpose:** Define safe, adaptive Git setup, synchronization, checkpoints, encrypted Secrets transport, and rollback.

Git is optional but recommended. A local repository gives the project an undo history; a configured remote also gives `^git`, `^save`, and `^resume` one shared transport. Creating the remote is the User's decision. After User connects one, invoking those Commands is standing authorization for their documented fetch, fast-forward, verified disjoint-path merge, ordinary push, and encrypted-capsule actions. A merge is allowed only by the Diverged procedure below; overlapping or uncertain paths require reviewed reconciliation. This grants no rebase, reset, force-push, visibility change, or new remote.

## Admission and Repository Boundary

- Main Agent only performs setup, synchronization, or rollback. Auxiliary Agents and Subagents refuse and route the request to Main.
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
6. Add or update a logical `Git` tool declaration in `_Axis/ENVIRONMENT.md` with `tool:git`, the full-folder transfer fallback, and official public re-establishment guidance. Write its setup Event before the initial commit when possible; otherwise include it in one immediate setup commit.

**Nested projects:** if `git rev-parse --show-toplevel` points to a PARENT folder, the project already sits inside another repository. A valid Subproject may remain parent-tracked, become an independent ignored repository, or become a submodule; do not `git init` until User chooses below.

**Detachment:** a project must never carry the Axis template's history. Projects installed from the release ZIP have none. If User cloned the public Axis template instead, explain that its history is not project history and obtain explicit confirmation before removing that exact `.git` directory and initializing a fresh repository.

## Private Remote Setup

After local setup, or whenever an exact-root repository has no remote, finish the local commit first and offer a private GitHub remote. Declining leaves a complete local repository and is never an error.

1. Check `gh --version`. If absent, offer an official installation exactly as for Git; do not require `gh` for an existing Git remote or a non-GitHub provider.
2. Check `gh auth status`. If authentication is absent, offer `gh auth login` through its browser flow. Never ask User to paste a token into chat, run a show-token option, copy authentication into `_Axis/Secrets/`, or infer login from an installed CLI.
3. Confirm the owner, repository name, and visibility. Default to private. Create an empty repository - no generated README, license, or `.gitignore` that could introduce unrelated history - then add it as `origin`, establish the current branch's upstream, push normally, and verify both upstream and visibility.
4. Add or update a logical `Git Remote Authentication` declaration in `_Axis/ENVIRONMENT.md` with `manual` revalidation, a full-folder transfer fallback, and `Ask User` or public authentication guidance. Record the remote provider and confirmed visibility in one Note and one Event, never a credential-bearing URL or account token.
5. If bounded Secrets discovery reports plaintext credential material, offer Encrypted Secrets Transport below. Do not list or read the entries.

Creating the remote is the authorization boundary. After it is connected, ordinary `^git`, `^save`, and `^resume` may synchronize with that upstream without asking on each operation. Public visibility, a new remote, or a remote/visibility change always requires a fresh explicit decision.

## Optional Startup Freshness

[Settings > Remote Freshness] is a separate opt-in boundary. New projects ship with `auto`; an existing project keeps its stored value, and a missing Setting means `off`, which preserves Command-only network authority. `on` permits only the bounded once-per-Main-start check in [Check-Remote-Freshness], using an already configured upstream and existing authentication. The helper never merges, stages, commits, pushes, creates an upstream or configures credentials. It suppresses prompts and stops its Git operations within ten seconds. Offline, timeout, unsafe repository/storage or unavailable Python/Git leaves freshness unverified and canonical Axis usable. `auto` adds exactly one integration: the Remote ahead + clean or receive-safe fast-forward from Take one linear action, done at startup before the session reads the project, followed by the remaining Incoming Change Validation steps (the startup lists them). Under `auto` too, diverged histories, substantive local changes and every other state are only reported.

Fresh remote ancestry may recommend `^resume`; it does not authorize receipt or prove that another machine's writer stopped. Local work is preserved even when histories diverge. There is no background check or per-turn fetch. Normal `^git`, `^save` and `^resume` keep the state machine below and never use this earlier observation as a substitute for their own fresh fetch.

## Shared Synchronization State Machine

If `_Axis/Flags/rebase-pending` or `_Axis/Flags/rebase-sync-suspended` is present, stop before any Git send, receive, fetch, integration or Auto Send. Keep the suspension until User decides how to bind the replacement history. Read [the rebase procedure](../Resources/Rebase.md).

`^git`, `^save`, and `^resume` use this one procedure. Fetch before classifying whenever an upstream exists. `git fetch {remote}` updates remote-tracking references but does not merge project files. Suppress credential-bearing output and never place a remote URL in a Log.

### Resolve the upstream

A project keeps its shared history on one branch, the remote's default branch (`{remote}/HEAD`, usually `main`), so a handoff needs nothing beyond `^save` on one computer and `^resume` on the other. Never create another branch for project work.

1. With exactly one remote, synchronize on its default branch. When the remote names no default, use the current branch's configured upstream; with no upstream, establish one only when the mapping is unambiguous and linear, otherwise ask User. With multiple candidate remotes, stop and ask which is authoritative.
2. **Off the shared branch.** When the current branch is not the shared branch and the local shared branch is absent or an ancestor of `HEAD`, move the local shared branch to `HEAD`, switch to it (no file changes), set its upstream, and say once that the project is back on the shared branch; leave the old branch in place. Then classify against the fetched shared branch, so an outgoing checkpoint sends to the shared branch. When the local shared branch has commits `HEAD` lacks, stop and propose reconciliation. Never send a handoff to a side branch or leave the receiving computer an instruction to switch branches.
3. **Work sent to a side branch.** After the fetch, look for other remote branches strictly ahead of the remote shared branch that contain it: an earlier save sent work there. When their tips form one line that contains `HEAD`, classify against the newest tip instead; a remote-ahead result fast-forwards the shared branch to it, and the next outgoing checkpoint sends it to the shared branch. Name the branch once. Any other arrangement is Diverged.
4. With no remote, use local-only checkpoint behavior and offer Private Remote Setup only from `^git`, not while `^save` or `^resume` is trying to finish.
5. A fetch or authentication failure never destroys a local checkpoint. Report `saved locally; remote not verified` on an outgoing path, or `resumed locally; remote not verified` on an incoming path.

### Classify the graph

After a successful fetch, classify `HEAD...@{upstream}` by commit ancestry, never timestamps, status prose, or version strings:

| Local commits only | Remote commits only | State | Automatic action |
| --- | --- | --- | --- |
| 0 | 0 | equal | None unless local files need a checkpoint |
| positive | 0 | local ahead | ordinary push |
| 0 | positive | remote ahead | fast-forward only when the receiving gate passes |
| positive | positive | diverged | Use the verified disjoint-path procedure below; overlap or uncertainty stops for reconciliation |

Use `git rev-list --left-right --count HEAD...@{upstream}` or an equivalent ancestry check. Never call a state merely ahead or behind from a stale tracking reference.

### Classify local files

- `clean` means no tracked, untracked, deleted, or renamed project change.
- `receive-safe` means the only local differences are verified ignored current-session artifacts and/or untracked session-lifecycle Logs under `_Axis/Logs/{timestamp}.md`. Each eligible Log must be a regular non-link file with a valid unique timestamp name, satisfy [Practices > Logs], and have the exact Subject `Session Starting`, `Session Started`, or `Shutdown by User` with a valid `by: Main Agent` and `session:` line. Its path must be absent from the fetched upstream tree and incoming range. These Logs are append-only operational evidence: hash their bytes before receipt, leave them untracked during the fast-forward, verify the same paths and bytes afterward, and let the next outgoing checkpoint commit them normally. This includes the shutdown tail intentionally written after a handoff save; returning to the original computer must not require discarding that WORM record.
- Everything else is `substantive`. A malformed, modified, colliding, linked, non-lifecycle, or otherwise unverified Log is substantive. Never stash, discard, hide, or overwrite substantive local work; commit it before integrating anything.

### Take one action

- **Equal + clean:** no operation.
- **Equal + substantive local changes:** stage, validate and commit them under Checkpoints. In checkpoint mode, re-fetch, then push only if the result remains local-ahead. In receive mode the commit is `axis: checkpoint - unsent work found on this computer`, sent by the next outgoing checkpoint.
- **Local ahead:** push normally. If the push is rejected, re-fetch and reclassify; never force.
- **Remote ahead + clean or receive-safe:** record the old `HEAD` and any receive-safe Log hashes, run `git merge --ff-only @{upstream}`, verify the new `HEAD` equals the fetched upstream and every preserved Log is byte-identical, then run Incoming Change Validation below.
- **Remote ahead + substantive local changes:** commit the local work as in Equal + substantive, in either mode; the histories now diverge, so continue as Diverged.
- **Diverged:** when no path changed on both sides since the merge base (compare `git diff --no-renames --name-only` from the merge base to each tip), run `git merge --no-ff --no-edit @{upstream}`; never rebase, and stop if Git reports any conflict. Verify that every path changed on either side has that side's committed bytes, Log one Event naming both sides, then run Incoming Change Validation; the next outgoing checkpoint sends the merge. When any path changed on both sides, do not merge: preserve both histories, show the two bounded commit summaries, and propose a reviewed reconciliation.

Re-fetch immediately before every push. A remote race becomes a rejected push and a preserved local commit; reclassify, never force.

### Incoming Change Validation

After a fast-forward or merge:

1. Compare old and new `HEAD`. Validate the checkout is at the fetched commit or the verified merge, no pre-existing substantive local file was removed or overwritten, and every receive-safe lifecycle Log remains byte-identical and untracked. When the incoming range brings a project file back at an earlier place (`_Config/{NAME}.md` or `_Axis/{NAME}.md`) beside its moved copy, merge that content into its copy in `_Instructions/` (`INSTRUCTIONS.md` into `GUIDANCE.md`) and remove the old copy; an old place is never restored.
2. Run Encrypted Secrets Transport in receive mode when configured. A missing tool/identity or a conflict is a portability finding; never silently overwrite plaintext.
3. If the incoming range changed an entry file, `_Axis/CHANGELOG.md`, or anything under `_Axis/Commands/`, `Practices/`, `Rules/`, `Resources/`, or other loaded Workflow machinery, the current in-memory instructions are stale. Say what changed in User terms and require a fresh session: when the incoming range changed the installed `current-version`, the next `turn.py` run ends this session itself (VERSION CHANGED), so run `^shutdown` only if it does not; otherwise run `^shutdown`. Do not continue into `^resume` under old instructions.
4. Otherwise run the complete [Practices > Portability > Always-On Resume Revalidation] before treating the received state as current. Bare `^git` then runs the ordinary `^resume` summary automatically; `^resume` continues its own procedure.

## Command Modes

- **Bare `^git`:** no repository means Setup; a repository with local changes means checkpoint unless those changes are receive-safe and the remote is ahead; a clean or receive-safe remote-ahead repository means receive and resume; local-ahead means push; equal and clean means report current. It may offer Private Remote Setup when none exists.
- **`^save` outgoing:** perform an early fetch and integrate incoming work under Take one action before the Snapshot; work that needs a reviewed reconciliation is remembered as a local-only result. After the portability assessment, encrypted-capsule refresh, Snapshot, and Save Event, checkpoint and push whenever the result is local-ahead.
- **`^resume` incoming:** fetch before reading the saved checkpoint. Move to the shared branch, commit unsent local work, fast-forward or merge under Take one action, receive encrypted Secrets, then revalidate and summarize. Offline/authentication failure continues from local state with remote freshness `Unverified`.
- **Read-only intent:** `status`, `history`, and `diff` inspect bounded Git facts without staging, committing, fetching unless remote freshness was requested, or writing an Axis Event.
- **Local checkpoint intent:** `checkpoint` commits after all gates but does not push. Additional natural-language text is a commit-message hint, never shell syntax.

## Checkpoints

- Commit locally at meaningful moments: during `^save`, from `^git`, at milestones, and before rollback.
- **Auto Send.** When [Settings > Auto Send] is `on` and an upstream exists, Main sends at each milestone without asking: after each Log Event it writes, other than the `Session Starting`, `Session Started` and `Shutdown by User` lifecycle Logs, and in `^shutdown`. Seal configured Secrets as for `^save`, commit the whole eligible state as `axis: checkpoint - {Log Subject}`, fetch, integrate under Take one action in checkpoint mode, and push when local-ahead. A reconciliation that needs review, a failed gate, or an unreachable remote pauses sending until the next `^save` or `^resume`, with one line to User.
- During `^save`, write the Save Event before staging. The Snapshot and its audit Event enter the same commit. A later `^shutdown` Event is post-checkpoint operational evidence and is not promised to a Git clone unless another commit includes it.
- Use `axis: {event}` messages: `axis: initial project state`, `axis: snapshot {timestamp}`, or `axis: checkpoint - {concise semantic summary}`. Draft from the actual diff; never include secret data, local paths, or raw User prose unnecessarily.
- Do not create an empty commit. A clean tree is a successful no-op.
- Before every `git add -A`, run the Subproject gate below. After staging, inspect `git diff --cached` without printing discovered secret values. Block if a staged addition contains a secret-looking value, any `_Axis/Secrets/` path other than `.recipient`, `.capsule.age` or `.identity.age`, a complete nonce-bound Subagent Prompt Envelope under `_Axis/Logs/`, or a raw embedded source block over 8 KB under `_Axis/Logs/`. Report only file and rule. Move plaintext credentials to `_Axis/Secrets/`; replace prohibited prompt/source copies with the redacted metadata required by [Start-Subagent].
- Before a `^git` or Auto Send checkpoint commit, run the commit gate of `^save` step 11, with the same manual fallbacks; a refusal stops the commit and is reported like a blocked staging check.
- Besides the staged-content check above, the commit gate refuses only an edit to a write-once record (moving or deleting one is allowed) and a new record whose name is not a valid timestamp; a file in the archive folder that is not a record is reported and refuses only when staged as new. It repairs the broken links in staged files whose target is certain, prints each repair, prints the number of broken links left, and never refuses because of a link ([Practices > LinkMaintenance]).
- Session Flags, Markers, Tracking, `_Temp/`, `_Trash/`, plaintext Secrets and `.binding`, and Wiki content stay ignored. When configured, only `_Axis/Secrets/.recipient`, `.capsule.age` and the optional `.identity.age` are tracked from the Secrets directory. Project Subfolders and parent-tracked Subprojects are committed; exact-path ignored Subprojects are independent; submodules contribute only their gitlink.
- `_Archive` inside the project is committed like any folder. An archive folder outside the project is never in Git; a move there shows as a deletion ([Practices > Archiving]).
- Routine `^git` checkpoint/push/receive uses the Git commit as its audit entry and writes no separate Event after the commit, because that would immediately dirty the synchronized tree. Log setup, remote/visibility changes, Secrets-capsule configuration, rejected safety gates, reconciliation, and rollback as their owning procedures direct; write any Event that belongs in a checkpoint before staging it.
- A failed commit or push is reported exactly. Never claim remote synchronization from a local commit alone.

## Update checkpoints

Every completed update has its own local checkpoint before ordinary work resumes. After fresh-session adoption, startup migrations and compaction, Main stages the eligible update state, its receipts and reconciliation records, runs the Secrets and complete-envelope checks plus the commit gate of `^save` step 11, then commits locally as `axis: adopt update {transaction}`. The staged completion receipt binds each reconciliation edit to its exact bytes, so an edit the update required passes the write-once check without User action; any other change to a write-once record still refuses. This includes delegated `^^update`: the child Main owns its checkpoint; the parent verifies the reported commit and never writes the child's Git state. An updater-only first step checkpoints after `finish-updater` before step two. The move of the project files to `_Instructions/`, with its receipts and repairs, enters this checkpoint; a move made at a start that adopted no update is committed the same way before ordinary work, as `axis: move project files to _Instructions`. Do not initialize Git just for an update, commit through a parent's repository, or push merely because adoption finished.

Before the pre-update and updater-only checkpoints, identify the installed checker version and test the actual staged view, including configured hooks. The target checker must already be installed by a supported verified transaction before it runs; an old checker refusal cannot be hidden by a no-verify commit. After adoption, verify that the commit exists, contains the transaction and adopted version, and leaves no eligible update changes uncommitted; fresh session lifecycle files may follow it. Parent `^^update` requires this evidence, not just a reported version. A first Git commit still checks all new records.

If no exact-root repository or usable Git exists, report the local update and checkpoint unavailable. If a real gate fails, report `checkpoint blocked` with the check and exact paths immediately, preserve receipts and continue only unrelated safe work. Repair under current authority or follow [Practices > FaultTolerance > Checker defect on an authorized path]; never postpone an unexplained refusal until the next save. No checkpoint Event is written after its commit merely to report success.

## Encrypted Secrets Transport

Plaintext `_Axis/Secrets/` remains ignored even in a private repository. The optional capsule tracks only `_Axis/Secrets/.recipient` (public configuration) and `.capsule.age` (one encrypted archive whose interior hides the plaintext filenames). The private identity lives outside the project at `~/.axis/keys/{key-id}.agekey`; it never enters Git, chat, records, a Snapshot, Dashboard, or a Subagent in plain form. The one exception is the optional `.identity.age`: the same identity encrypted with User's password (see Password Unlock below).

### Enable once

1. Require an exact-root repository, valid `host-shell=yes`, Git, `tar`, and the official `age` plus `age-keygen` CLIs. If `age` is absent, explain the optional installation and offer an official platform-appropriate install after User approval. Axis remains usable and plaintext Secrets remain local when declined.
2. Run `bash _Axis/Resources/secrets-capsule.sh init` from the project root. The helper generates one project identity outside the project, writes only public configuration and verified ciphertext into the tracked exceptions, and returns a public key ID - never a secret value or filename.
3. Recommend Password Unlock below, so other computers need only a password. Otherwise tell User to copy `~/.axis/keys/{key-id}.agekey` once to the same conventional location on each authorized computer. Either way, keep one protected recovery copy. Do not open or print it. Recommend full-disk encryption; anyone who gets both identity and capsule can decrypt every historical capsule.
4. Add or update required Environment declarations for `Secrets Encryption Tool` (`tool:age`) and `Project Secrets Identity` (`manual`). Their fallback is manual Secrets transfer and their re-establishment guidance is public documentation or `Ask User`; no key ID/path enters the declarations.
5. Stage and safety-check only `.recipient` and `.capsule.age`, write one configuration Event before the commit, commit, and push only to the already approved remote. Confirm private visibility once as defense in depth; if it cannot be verified, obtain User confirmation before the first capsule push.

### Send automatically

Before any outgoing `^git` checkpoint, Auto Send or repository-backed `^save`, run `bash _Axis/Resources/secrets-capsule.sh status` when `.recipient` or `.capsule.age` exists.

- `ready` or `local-changes`: run `seal`, verify `sealed`, then stage the two tracked files with the project checkpoint.
- `incoming`, `conflict`, or `unbound`: do not seal over an incoming state; stop the remote push and resolve receipt first.
- missing tool/identity, `locked`, malformed state, or unsafe tree: preserve plaintext, do not replace the last valid capsule, mark Secrets transfer Degraded/Unverified, and never claim those Secrets were sent.
- `disabled`: plaintext remains ignored; when credential material exists, report that Git omits it without listing names.

The helper permits only ordinary files/directories, rejects links, special files, unsafe archive paths, duplicates, and oversized inventories, writes ciphertext atomically, decrypts it back for verification, and emits status tokens only. Never substitute a home-grown cipher, Base64, ZIP password, or a secret passed through chat.

### Receive automatically

After an incoming fast-forward, or during `^resume` when the capsule is configured, run `bash _Axis/Resources/secrets-capsule.sh receive`.

- `current` means plaintext matches the last verified capsule.
- `received` means incoming ciphertext was verified and installed through a verified pre-change copy plus checked exit rollback.
- `local-changes` means no incoming capsule change exists; keep the local plaintext for the next save.
- `error:secret-conflict` means both local plaintext and incoming ciphertext changed from their binding. Preserve both, reveal no names, and ask User which computer is authoritative before any replacement.
- `error:locked` means the identity is absent but a password copy exists: give User the exact terminal command, `cd {absolute project path} && bash _Axis/Resources/secrets-capsule.sh unlock`, tell them to type the password at that prompt and never in the chat, and receive again once it prints `unlocked`. Under Fast Boot, `boot.py` already prints this notice with the path filled in, and also covers a missing `age` (install command) and a missing key with no password copy (`password-set` on a computer that has the key, then `unlock` here).
- missing identity/tool or malformed/unsafe input leaves plaintext untouched and becomes a named infrastructure restoration item.

The gitignored `.binding` stores only content digests needed to recognize a safe round trip. A full-folder copy carries it; a clone reconstructs it after the first verified receive. The helper decrypts in permission-restricted operating-system temporary storage and makes a verified pre-change plaintext/binding copy under `_Axis/Secrets/.recovery.*/` (mode 700) before mutation. An ordinary error or trapped exit attempts rollback, checks every operation, and verifies the restored plaintext digest and binding bytes. Only verified rollback or successful receive permits recovery-copy deletion. A failed rollback returns exit 4 and `error:recovery-required`, preserves the last complete originals and binding in that protected ignored directory, and blocks subsequent initialization, receive, or seal. `status` reports `recovery-required`; any such token overrides an earlier ordinary error. Do not retry a transfer, claim restoration, or clean the recovery directory. Stop Secrets synchronization, report only the recovery state (no names, values, or paths), and have the User restore from the retained original copy through a trusted local surface. Verify the saved `original-digest` and binding before explicitly removing recovery residue. Untrappable process or machine failure takes the same recovery-required path on the next invocation; unrelated project work may continue.

### Password Unlock (optional)

A password lets a new computer receive Secrets without copying the key file. The identity stays the same; only its delivery changes.

- **Set or change the password:** give User the exact command `cd {absolute project path} && bash _Axis/Resources/secrets-capsule.sh password-set` to run in their own terminal window, on a computer that already has the identity. `age` asks for the password twice; leaving it empty makes `age` generate a strong one and show it once. The helper writes `_Axis/Secrets/.identity.age` (the identity encrypted with the password, using age's scrypt mode). Commit it with the next checkpoint.
- **New computer:** `status` reports `locked` when the identity is absent and `.identity.age` exists. User runs `bash _Axis/Resources/secrets-capsule.sh unlock` in their own terminal. A correct password installs the identity at `~/.axis/keys/{key-id}.agekey` (mode 600) after checking that it matches `.recipient`; a wrong one changes nothing (`error:wrong-password`). After that the computer needs no password, and `receive` works as usual.
- The password is typed only into `age`'s own prompt. Agents have no terminal, so the helper refuses with `error:needs-terminal` when run by an Agent. Never ask User to type the password into chat, a record, an environment variable or a command line.
- Tradeoff: anyone who has both the repository and the password can install the identity and read every capsule in history. Use a long password, keep the repository private, and after a suspected exposure follow the rotation advice below.

Revoking a repository collaborator does not revoke a copied identity. If the identity is exposed, rotate every credential represented in historical capsules, create a new project identity, and review Git history/repository access. Encryption provides confidentiality for the repository copy, not endpoint isolation or proof that a remote writer was trustworthy.

## Subproject Repositories

Every recognized Subproject uses one explicit arrangement:

1. **Parent-tracked.** The Subproject has no inner `.git` file or directory. The parent's repository versions all child files alongside its own. A clone of the parent includes the Subproject.
2. **Independent repository.** The Subproject carries its own `.git` repository and may have its own remote or hosted GitHub repository. Add that child's exact root-relative path to the parent's `.gitignore` (for example, `/Clients/Acme/`). A clone of the parent does not include the child; clone the child separately into the same path. Never write a broad ignore rule that covers many nested projects at once, because that would also hide parent-tracked children and the required `.gitkeep`.
3. **Intentional submodule.** Add the Subproject with `git submodule add`, so the parent records `.gitmodules` and a gitlink to one child commit. A clone must run `git submodule update --init --recursive` (or use a recursive clone) to populate the child.

A nested Git repository is NOT automatically ignored by the parent. If a parent runs `git add` on an unignored embedded repository, Git normally warns and stages the directory as a gitlink (mode `160000`); it does not stage the child repository's ordinary files. That is incomplete unless User intentionally selected a submodule.

### Decision Point and Record

Git stores the arrangement; Axis does not duplicate it as a Setting. The authoritative state is the parent's tracked files, the exact child rule in `.gitignore`, or the `.gitmodules` entry plus gitlink.

Main Agent must STOP and ask User to select one of the three arrangements when User creates/moves a nested Project, a new immediate child is ambiguous, parent version control is enabled around a child, or the staging gate finds an incomplete/conflicting arrangement. Ask before initializing/removing a repository, editing `.gitignore` or `.gitmodules`, adding a remote, or staging the child. Explain what the parent clone includes. Never silently choose parent-tracked merely because a child has no `.git`.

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
- Fetch/reclassify before rollback. Remote-ahead or divergent history stops until User chooses a reconciliation.
- Verify the resulting diff/commit, Log the confirmed recovery before its final checkpoint when an Axis Event is needed, and push the recovery commit when the configured upstream remains linear.

## Cautions

- A remote is transport, not a distributed Axis lease. Session Markers are intentionally ignored, so one clone cannot prove another computer stopped. Run `^shutdown` before opening a different writable copy.
- Cloud-synced folders can corrupt repository state and file locks; prefer a plain local folder for Git-backed projects.
- Git clones still omit Wiki content, plaintext Secrets when the encrypted capsule is disabled/unavailable, ignored independent Subprojects, host authentication, installed tools, machine/session Flags, Markers, Tracking, scratch, and Trash. `^save` and `^resume` report those omissions; a full-folder transfer remains the universal fallback.
- GitHub authentication must be established on each computer before it can fetch the encrypted capsule. Never put the bootstrap credential inside that capsule.

## Local history cutoff

`^rebase` follows [the rebase transaction](../Resources/Rebase.md). Suspend synchronization with an upstream on the old graph across startup, save and resume. Reconnecting requires a separate User decision.
