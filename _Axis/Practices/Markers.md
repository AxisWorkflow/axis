# Markers
> **Purpose:** Define ephemeral activity Markers and each Agent's lease.

Markers live in `_Axis/Agents/`, named `{yyyy.mm.dd.hh.mm.ss.xxxZ}.md` under [Practices > IndexDetail]. Subjects are `Main: session`, `Auxiliary: {host}` or `Subagent: {role}`. Create a Marker when activity starts; delete a Subagent's when it returns. They are ephemeral, gitignored and not WORM; durable state goes in Flags. Never archive a Marker; blocked deletion follows [Rules > HostAndMeta > Deletion Fallback] by clearing or moving to `_Trash/`.

## Main Marker Shape

The canonical Main bootstrap shape is exactly four lines, with one final newline:

```text
Main: session

session: {Session ID}
host: {nonempty host}
```

Claim-Session creates and verifies this shape before Start-Session; never use it for lease repair.

## Liveness

A Marker is fresh only while `mtime` is under 1 hour old; a future-dated Main counts as live. A sibling `{ID}.kill` is DEAD at any age. Every liveness scan checks that sibling. At or over 1 hour a Marker is stale, but its own session may resume it (The Lease). No age takes over a Main; only the owner's answer or the Main's block record does ([Claim-Session > Takeover]). Admission and `^fix refresh` delete non-Main Markers stale over 24 hours. An orphan is a fresh `Subagent:` Marker with no fresh Main behind it: report the crashed-spawn evidence; `^fix refresh` clears it once stale.

An ordinary host close leaves a Marker to age out. Successful `^shutdown`, `turn.py --retire-stopped` or verified User-invoked `^update` with its required restart deletes the actor's own Marker. Main renews on each served turn. A fresh foreign Main requires [Lock-File] coordination; ordinary startup refuses contested admission. Tracking is advisory activity, never authority.

## The Lease

READ your own Marker and check its tombstone at every turn start and immediately before every shared write or lock/identifier claim. Judge the read, THEN renew its `mtime` as a SEPARATE action. Never chain renewal to the read or use a bare `touch`: renewal never creates a Marker. The entry executes this for both Main's banner and Auxiliary's minted boot record. Lock-File and Timestamps own their pre-write checks, including append-only records that take no file lock.

- A tombstone means KILLED: make no file writes, tell User on your surface and stop this Axis identity permanently.
- Idle is not lost: an own Marker that is stale but present, with no tombstone and (for Main) no live foreign Main and `session-id` still naming this session, is renewed on the next turn, a seat's also on its next own Tracking line. Resume silently. Tell User only about new information, a decision, an important issue or a status they requested. If another Main took over, stop shared writes and tell User.
- A Marker missing WITHOUT a tombstone means lost lease: stop all writes and follow [Displaced-Session]. Never re-register the old ID; never recreate it to continue. User may request a fresh Axis session through full admission; the old identity stays retired.
- A renewal refused by a read-only host (sandbox or file system) is not a lost lease: make no shared writes, never create or repair a Marker, and ask User to rerun with write access.
- Inside a long turn, renew about every 30 minutes.
- Tombstones are written only by sender-verified User `^kill`, the owner's `^retire`, `axis retire` from a terminal, a held Main clearing an unfinished start with User approval ([Displaced-Session]), and a spawner or child-Team sponsor for its own seat ([Practices > Monitoring]). `^fix refresh` silently removes a tombstone older than 1 hour only after its Marker is gone.

The qualified startup-state.py record operations, `turn.py` and, at most once a minute, `track` on a seat's own line may renew the validated existing file descriptor after programmatic read/judgment. Check exact content, inode and tombstone before and after; this cannot create a missing pathname. Turn-start Agent renewal stays SEPARATE.
