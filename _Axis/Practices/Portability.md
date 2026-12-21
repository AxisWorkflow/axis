# Portability
> **Purpose:** Keep a project usable when it moves to another computer, host or storage location.

Everything a project knows lives in its folder. A project moves as the whole folder; nothing else carries it. Axis does not transport installed tools or authentication, reconcile two live copies, or preserve unsaved conversation state.

## Moving a Project

A project moves by `^shutdown`, then a copy of the whole folder. There is no other transfer procedure, and nothing in `^save`, `^resume` or start-up prepares for or checks a move.

For a requested move with an Axel gateway, have Main and the operator reconcile outstanding work and stop the old receiver and wake services before shutdown. For enrolled routines, follow [Portability and host move fencing](../Resources/axel-routines.md#portability-and-host-move-fencing) at the source before shutdown and at the destination before service resumes.

When User asks to move the project:

1. Run `^shutdown move`: it names the project's other running sessions, asks User to end them first and waits for the answer (end them, or stop anyway), stops this Main, and its Shutdown Log lists the outside connections to re-point after the move.
2. Tell User to copy the whole folder and to work only in the copy afterwards. A copy taken while any session of the project still runs can catch a half-written record.
3. Say that the old folder stays a complete project: opening it again starts a Main there, and the two copies drift apart without a word. With a remote configured, the second copy's refused push is the only sign.

The copy starts as Main with nothing to reconcile. Infrastructure that does not travel (installed tools, logins, schedules, channels) is re-established on the new computer; `_Axis/ENVIRONMENT.md` names what the project declared.

## State Classes

- **Canonical state** is authoritative project content inside the project folder and intended to survive supported transfers.
- **Host-local state** describes the current machine, harness, or session and is re-detected rather than transported as truth.
- **Portable intent** is durable Markdown describing what should happen when a particular host mechanism is absent.
- **Auxiliary mirror** is an optional host job or presentation layer. It can accelerate delivery but never replaces the Axis record.

`_Axis/ENVIRONMENT.md` declares logical project infrastructure and fallbacks. It is tracked and portable. Current paths, bindings, accounts, health, and credential values never belong there.

## Infrastructure Inventory

The Environment file is the declaration-driven source of truth for non-portable prerequisites. Each real row has exactly these columns: `Kind`, `Infrastructure`, `Purpose / Consumer`, `Need`, `Safe Revalidation`, `Portable Fallback`, and `Re-establish`.

- `Kind` is exactly `tool`, `credential`, `authentication`, `service`, `scheduler`, `environment`, `host-integration`, or `other`.
- `Infrastructure` is a short, non-secret logical name a human can recognize: 1-60 characters with no control character, comma, equals sign, brace, slash, or backslash. It never names an account, machine, credential file, job ID, or local path.
- `Need` is `required` or `optional`. Optional means the project can continue without that item; it does not mean a currently active consumer should fail silently.
- `Safe Revalidation` is data, never a command. It is exactly one of: `tool:{portable executable name}`; `env:{variable name}`; `loopback:{literal http://localhost, http://127.0.0.1, or http://[::1] URL}`; `capability:{boolean host-* Flag}`; or `manual`. Command arguments, shell syntax, paths, redirects, remote URLs, and credential values are invalid here.
- `Portable Fallback` is a short non-secret behavior, or `None` when the consumer must wait.
- `Re-establish` is `Ask User`, one safe project-root-relative documentation/Note path, or a public HTTPS documentation URL with no user information, query, or fragment. It is guidance, never executable content.

Revalidation produces only `present`, `absent`, `unverified`, or `not-applicable` for each declared logical name:

- `present` requires a safe positive observation from the current environment.
- `absent` requires a safe negative observation. A required absent item blocks its consumer until it is restored or its declared fallback is used.
- `unverified` means Axis cannot decide safely. It is never silently upgraded to present.
- `not-applicable` is allowed only for an optional item whose named consumer is demonstrably inactive.

Run the fixed checks without exposing their evidence: an executable check discards the resolved path and all output; an environment check tests only whether the declared variable is nonempty and never reads or prints its value; a loopback URL contains no user information, query, fragment, percent encoding, or whitespace, and its probe has a two-second maximum, follows no redirects, sends no credential, and discards headers and body; a Capability check uses [Practices > Flags > Reading Flags]; and `manual` remains unverified unless current trusted host context or User explicitly confirms only the status. Never contact a remote service merely to turn `unverified` into `present`, and never infer authentication from an installed tool or config file.

Every revalidation (`^audit portability`) supplements declarations with one **bounded discovery** pass. It may inspect only the project root and one ordinary Project-Subfolder level, active Note text, already-visible host tool context, and whether `_Axis/Secrets/` has any plaintext non-placeholder entry. That output-suppressed predicate excludes `.gitkeep`, `.recipient`, `.capsule.age`, `.identity.age`, and `.binding`; public/ciphertext transport metadata alone is not credential material. Exclude `_Axis/` except that predicate and active Notes, plus `_Instructions/`, `_Wiki/`, `_Temp/`, `_Trash/`, recognized Subprojects, dot-directory contents, vendor/cache/build trees, and binary contents. Look only for a fixed small set of tool manifests, credential/config filename patterns, host-integration roots, automation/workflow roots, and schedule words. Match an indicator to a declaration when unambiguous; otherwise report only category and count (or the single fact that credential material exists), never the indicator filename, secret name/value, account, local path, host job ID, or raw host inventory. Bounded discovery proposes a missing declaration; it never installs, authenticates, schedules, mutates, or grants a stronger status.

The fixed discovery vocabulary is deliberately small:

- `tool-manifest`: `package.json`, `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `pyproject.toml`, `requirements.txt`, `Pipfile`, `Gemfile`, `Cargo.toml`, `go.mod`, `Dockerfile`, `compose.yaml`, `compose.yml`, or `Makefile`;
- `credential-config`: root/one-level `.env` or `.env.*`, `.netrc`, `.npmrc`, `.pypirc`, or `credentials*.json` by name only;
- `host-integration`: existence only of root `.claude`, `.codex`, `.cursor`, `.gemini`, or `.vscode`;
- `host-automation`: existence only of `.github/workflows`, `.circleci`, `.gitlab-ci.yml`, `Jenkinsfile`, or `azure-pipelines.yml`;
- `schedule-intent`: at most 250 active Notes containing `cron`, `launchd`, `Task Scheduler`, `scheduled task`, or `schedule`; and
- `credential-material`: one boolean for any non-placeholder entry under `_Axis/Secrets/`.

Inspect at most 1,000 candidate filesystem entries. Hitting a bound adds `scan-truncated=1` and makes discovery `Unverified`; it never widens the scan. A false-positive indicator is a prompt to review/declaration, not evidence that infrastructure exists.

Never enumerate `PATH`, environment variables, a keychain, browser profiles, home-directory configs, global scheduler state, services, or accounts. A declared scheduler may be checked only through an already-authorized host interface for that exact logical job; otherwise it is `unverified`. Axis can therefore identify declared restoration work and useful local signals, not prove that every external dependency has been found.

## Storage Profile

Read `Storage Policy` before using or detecting `host-storage`. Exact `auto` permits detection below. Exact `single-writer`, a missing value, or a malformed value forces `host-storage=serialized`. The policy is a persistent one-way safety ceiling: it can prohibit concurrency but can never force `atomic`.

Under `Storage Policy=auto`, `host-storage` is re-detected each Session:

- `atomic` - same-directory create, replace, readback, and `mtime` behavior required by Axis passed locally and no replica/cloud-sync hazard was detected.
- `serialized` - only one writer may act at a time; readback and explicit writer transfer are required.
- `unknown` - the behavior cannot be established; operate as `serialized` and call the result unverified.

A one-process probe cannot prove distributed atomicity. `serialized` is a User/Agent operating convention, not mechanically enforced mutual exclusion. Lock files do not upgrade an unverified filesystem into a distributed lock service. Only the conjunction of exact `Storage Policy=auto` and valid `host-storage=atomic` permits the ordinary lock protocol or parallel writers.

When User says a location should never be treated as concurrently writable, persist `Storage Policy=single-writer`, rewrite `host-storage=serialized`, and Log the correction. Returning the policy to `auto` removes the ceiling but does not grant atomicity; a fresh successful detection must do that. No `force-atomic` value exists.

## Path and Link Portability

The portable path common subset is project-root-relative, forward-slash separated, and Unicode NFC. Flag rather than silently rename:

- absolute, home-relative, drive-prefixed, backslash-containing, empty, `.`/`..`, control-character, or NUL-bearing paths;
- components ending in a space or period, or matching Windows device names `CON`, `PRN`, `AUX`, `NUL`, `COM1`-`COM9`, or `LPT1`-`LPT9`, case-insensitively and even with an extension;
- any two paths that collide after per-component NFC normalization plus Unicode case-folding, including composed/decomposed and case-only pairs;
- a component over 240 UTF-8 bytes or a project-relative path over 240 Unicode code points; and
- every broken link, every link that escapes the project, and every required symbolic or hard link whose semantics may not survive the intended transfer.

These are portability findings, not authority to rename User content. Traverse no symbolic link during a scan. Exact Reminder targets and other structured path fields apply their stricter owning grammar in addition to this common subset.

## Host Hint

Start-up creates `~/.axis/instance-id` once, when absent and host access permits: one standard Axis timestamp, never rotated. Coordination placement and scheduling read it as a local change hint. It is never a machine identity, credential, lease or move check, and no start-up step compares it with the project. Never place it in tracked state, a Snapshot, Log, Tracking line, Dashboard or visible response. A gitignored `_Axis/Flags/environment-binding` left by an earlier release is read by nothing and may be deleted.

## Compatibility Claims

- **Rehearsed:** the exact host/model family passed the current disposable-board lifecycle battery.
- **Mechanically compatible:** prerequisites and deterministic fixtures pass, without a complete current live campaign.
- **Unverified:** evidence does not support a stronger claim.
