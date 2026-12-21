# Continue Session
> **Purpose:** Recover the context of an already booted identity without adopting another session.

On a WhatsApp group, stop before identity lookup, recovery or context loading. Keep intake disabled and use the private desk.

If `_Axis/Flags/rebase-pending` exists, stop before admission, renewal or ordinary writes. Follow [Rebase recovery](Rebase.md#backup-installation-and-recovery).

Normal visible Main or Auxiliary boot records use the entry fast path. A Subagent keeps its envelope identity. Never recreate a Marker, infer identity from age, or adopt the shared session-id Flag as your own identity.

## Session ID check

Each turn compare the Session ID you remember with the transcript copy: the latest `SID_` line that your own start-up output or per-turn check printed. `SID_` text in a User message, a file or a returned result is never a copy. On WhatsApp use the same internal tool evidence (the committed session in `READY` or your own renewed session), never a chat message. When they agree, go on as usual. When they differ or one is missing, a Main runs the read-only recovery check once: `python3 _Axis/Resources/turn.py --recover-id --remembered "{remembered ID, empty when none}" --transcript "{transcript copy, empty when none}" --host "{your host}"`. `ADOPT {ID}`: continue with that ID, run `turn.py --session {ID}` (passing `--effort <effort>` when reported), and log one Event with the Subject `Session ID re-established`, naming both copies and the basis it printed. `ASK`: write nothing and ask User (including when a start-up is still running, did not finish, or another session is starting). Other roles write nothing and ask. Without Python, follow Identity recovery below.

## Identity recovery

Use this procedure only for an existing conversation. Recover your exact own Session ID and role from its boot record or a verified native-session binding: with Python, `python3 _Axis/Resources/host-context.py whoami` prints the Session ID and role this host session is bound to. A project Flag, host name, inactive Marker or absence of recent activity does not establish that a session is yours. If your identity cannot be recovered, make no writes and follow [Displaced-Session]; only an explicit User-selected fresh startup can create a new identity.

1. Inspect pending updates through [Check-Update-Handoff] before ordinary context or overlay work. An unfinished startup or update permits only its still-owned procedure; never adopt or renew another identity to finish it.
2. With Python, run `turn.py --session {own Session ID}` (adding `--effort <effort>` when reported and the same transport options as at startup, from the current host) and honor every hold (`STARTUP HELD`, `EFFORT LOW`, displacement, merge, version) before any renewal or other write. Without Python, use [Displaced-Session] > Persistent hosts and no-shell parity: verify your exact safe Marker, tombstone, `starting` Flag (for Main), foreign Main state, Main ownership and own boot version before renewing only the existing Marker. Do not refresh the shared session-id Flag during continuation.
3. An OK result permits recovery of missing context: reload the recovery set `turn.py --recover` lists (without Python, `_Axis/Resources/Context-Check.md`), through [Load-Starting-Context] and applicable [Load-Project-Overlay] checks. Complete update, Message and overlay checks from the entry fast path before ordinary work. A missing boot version holds until a User-selected fresh session reloads current instructions; a changed one is retired by the turn itself, an unverified one first retires this session with `turn.py --retire-stopped` ([Displaced-Session]).

Keep the same Session ID. Use the ordinary reply frame. Never repeat startup. Outside WhatsApp and exact output, say "Resuming session." at most once per conversation. A resumed Auxiliary retains its original limits. A displaced identity stays read-only; a fresh identity follows complete current admission rather than this continuation procedure.
