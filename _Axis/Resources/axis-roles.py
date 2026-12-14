#!/usr/bin/env python3
"""Role actions for the `axis` utility: end a live Main (`retire`) and open a fresh session (`start`).

  axis retire [project] [--session ID] [--reason TEXT] [--yes]
  axis-roles.py retire-prepare [project] --caller ID [--session TARGET]
  axis-roles.py retire [project] --from-prompt --challenge CODE --caller ID
  axis retire CHILD --from PARENT --session-of-caller ID --instruction RECORD   (agent mode)
  axis start [project] [--agent codex|claude|none]

User mode is for the person at a terminal: it shows the target session and asks for the typed word RETIRE (or takes
--yes from the User's own scripts). Prompt mode checks a one-use code prepared by another session. In agent mode the caller names its own
Main session, the target must be a direct child of the caller's project, and a Log or Supervision record written by that
session must carry `requested-by: owner`, `action:` and the exact `target:` child path; Main writes it only for the
verified owner, never for another allowed sender. Both modes write the same tombstone `^kill` writes and remove the Marker;
the retired session stops at its next turn check and there stops what it started. These checks catch mistakes; an agent with an unrestricted shell
could still pose as the User. The guardrails hook refuses User mode from a Claude Code agent shell; elsewhere only the
host's own command rules prevent it. No session ever changes its own role."""
import argparse
from contextlib import ExitStack
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time
import tempfile
from types import SimpleNamespace

SID = re.compile(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z\Z')
HOUR = 3600
# Environment markers that agent hosts set in the shells they run; best effort, documented as such. Claude Code's
# shell also sets AI_AGENT, CLAUDE_CODE_EXECPATH, CLAUDE_CODE_SESSION_ID and CLAUDE_PID, so blanking two names does not
# pass for the User's terminal.
AGENT_ENV = ('CLAUDECODE', 'CLAUDE_CODE_ENTRYPOINT', 'AI_AGENT', 'CLAUDE_CODE_EXECPATH', 'CLAUDE_CODE_SESSION_ID', 'CLAUDE_PID',
             'CODEX_SANDBOX', 'CODEX_SANDBOX_NETWORK_DISABLED', 'CODEX_THREAD_ID', 'GEMINI_CLI', 'ANTIGRAVITY_AGENT', 'GROK_AGENT',
             'OPENCLAW_SESSION_KEY', 'OPENCLAW_AGENT_ID', 'AXIS_AGENT_SESSION', 'AXIS_ROLE', 'AXIS_SURFACE', 'AXIS_READ_SCOPE')
ANCHORS = ('_Instructions/PROJECT.md', '_Config/PROJECT.md', '_Axis/PROJECT.md')  # the brief, in any of its places
ACTIONS = {'retire': ('retire', 'stop', 'restart'), 'start': ('start', 'restart')}


class RoleActionError(Exception):
    pass


def need(ok, message):
    if not ok:
        raise RoleActionError(message)


def module(name):
    path = Path(__file__).with_name(name + '.py')
    need(path.is_file() and not path.is_symlink(), name + '.py is unavailable; follow the manual steps in the User Manual')
    spec = importlib.util.spec_from_file_location('axis_roles_' + name.replace('-', '_'), path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    if name == 'startup-state' and not all(hasattr(os, flag) for flag in ('O_NOFOLLOW', 'O_NONBLOCK')):
        # The shared merge reader and Log writer use no-follow reads and exclusive creates.
        # Adapt only this private copy of the helper. Never change the process's os module.
        def open_record(path, flags, mode=0o777):
            flags |= getattr(os, 'O_BINARY', 0)
            if flags & os.O_CREAT and flags & os.O_EXCL:
                return os.open(path, flags, mode)
            value.need(not flags & (os.O_CREAT | os.O_TRUNC | os.O_APPEND), 'unsafe_path', path)
            expected = os.lstat(path)
            value.regular(expected, path)
            fd = os.open(path, flags | getattr(os, 'O_NONBLOCK', 0))
            try:
                value.need(os.path.samestat(expected, os.fstat(fd)), 'unsafe_path', path)
            except BaseException:
                os.close(fd)
                raise
            return fd

        value.os = SimpleNamespace(**dict(vars(os), O_NOFOLLOW=getattr(os, 'O_NOFOLLOW', 0),
                                          O_NONBLOCK=getattr(os, 'O_NONBLOCK', 0), open=open_record))
    return value


def agent_shell(env=None):
    env = os.environ if env is None else env
    return sorted(k for k in AGENT_ENV if env.get(k))


def project(value):
    p = Path(value).expanduser()
    need(p.is_dir() and not p.is_symlink(), 'not a project folder: ' + str(value))
    p = p.resolve(strict=True)
    need(any((p / a).is_file() for a in ANCHORS), 'not an Axis project: ' + str(p))
    return p


def nearest_project(path):
    for p in path.parents:
        if any((p / a).is_file() for a in ANCHORS):
            return p
    return None


def regular(path):
    return path.is_file() and not path.is_symlink() and path.stat().st_nlink == 1


def live_mains(root, now=None, *, include_idle=False, exact=False, exclude=None):
    """Untombstoned Mains, newest ID first. Future timestamps still hold the role."""
    now = time.time() if now is None else now
    found = []
    agents = root / '_Axis/Agents'
    if not agents.is_dir():
        return found
    for p in agents.glob('*.md'):
        try:
            if p.stem == exclude or not SID.match(p.stem) or not regular(p) or p.with_suffix('.kill').exists():
                continue
            lines = p.read_text(errors='replace').splitlines()
            if lines[:1] != ['Main: session']:
                continue
            if exact and not (len(lines) == 4 and lines[1] == '' and lines[2] == 'session: ' + p.stem
                              and lines[3].startswith('host: ') and lines[3][6:].strip()):
                continue
            age = now - p.stat().st_mtime
        except FileNotFoundError:
            continue  # The record went away between enumeration, reading and stat.
        if age >= HOUR and not include_idle:
            continue
        host = next((l[6:] for l in lines if l.startswith('host: ')), 'unknown')
        idle_minutes = int(age // 60) if age >= 0 else None
        found.append({'session': p.stem, 'host': host, 'idle_minutes': idle_minutes, 'marker': p})
    return sorted(found, key=lambda m: m['session'], reverse=True)


def tracking_tail(root, sid, count=5):
    p = root / '_Axis/Tracking' / (sid + '.md')
    if not regular(p):
        return []
    return [l for l in p.read_text(errors='replace').splitlines() if l.strip()][-count:]


def describe_main(main):
    idle = main['idle_minutes']
    who = f"Main {main['session']} on {main['host']}"
    if idle is None:
        return f"{who} still holds the role. Its last activity time is in the future. Check the clock."
    label = 'Idle' if idle >= HOUR // 60 else 'Live'
    return f"{label} {who}, last active {idle} minutes ago."


def target_main(root, session):
    mains = live_mains(root, include_idle=True)
    if session:
        need(SID.match(session), 'invalid Session ID')
        match = [m for m in mains if m['session'] == session]
        need(match, f'no live Main session {session} in {root}')
        return match[0]
    need(mains, f'no live Main in {root}; nothing to retire')
    if len(mains) > 1 and any(m['idle_minutes'] is None or m['idle_minutes'] >= HOUR // 60 for m in mains):
        raise RoleActionError('Choose a Main with --session.\n' + '\n'.join(describe_main(m) for m in mains))
    need(len(mains) == 1, 'more than one live Main: ' + ', '.join(m['session'] for m in mains) + '; name one with --session')
    return mains[0]


def own_lease(root, sid):
    """The caller's Main lease, checked the way turn.py checks it."""
    need(SID.match(sid or ''), 'agent mode requires --session-of-caller with your Session ID')
    marker = root / '_Axis/Agents' / (sid + '.md')
    need(regular(marker), 'your Main Marker is missing; you hold no lease')
    need(not marker.with_suffix('.kill').exists(), 'your session was stopped by the User')
    lines = marker.read_text(errors='replace').splitlines()
    need(len(lines) == 4 and lines[:3] == ['Main: session', '', 'session: ' + sid] and lines[3].startswith('host: '), 'your Marker is not a Main lease')
    need(0 <= time.time() - marker.stat().st_mtime < HOUR, 'your Main lease has expired; renew it on your next turn first')
    flag = root / '_Axis/Flags/session-id'
    need(regular(flag) and (flag.read_text().splitlines() or [''])[0].strip() == sid, 'the project session-id names another session')


def instruction(root, sid, record, action, child_rel):
    """A Log or Supervision record by this session that carries the owner's request: `requested-by: owner`, an
    `action:` line naming this action and an exact `target:` line naming the child."""
    need(SID.match(record or ''), 'agent mode requires --instruction naming a Log or Supervision record')
    for family in ('Logs', 'Supervision'):
        p = root / '_Axis' / family / (record + '.md')
        if regular(p):
            text = p.read_text(errors='replace')
            need(re.search(r'(?m)^session: ' + re.escape(sid) + r'\s*$', text), 'the instruction record was not written by your session')
            need(re.search(r'(?m)^requested-by: owner\s*$', text), 'the instruction record does not show the verified owner asked (requested-by: owner)')
            need(re.search(r'(?m)^target: ' + re.escape(child_rel) + r'\s*$', text), 'the instruction record does not name exactly target: ' + child_rel)
            need(re.search(r'(?m)^action: (?:' + '|'.join(ACTIONS[action]) + r')\s*$', text), 'the instruction record does not name the ' + action + ' action')
            return family + '/' + record
    raise RoleActionError('instruction record not found: ' + record)


def merge_ready(root):
    """A merge source, a retired source or malformed merge state refuses before any fence."""
    state = module('startup-state')
    try:
        state.Startup(str(root)).merge_access()
    except state.Fault as exc:
        raise RoleActionError('the project is held by merge state (' + exc.code + '); nothing changed') from None


def agent_target(parent, child):
    """A direct child of the caller's project; never the caller's own project or an ancestor."""
    need(child != parent, 'agent mode never acts on its own project')
    need(child not in parent.parents, 'agent mode never acts on an ancestor')
    need(parent in child.parents, 'the target is not inside your project; unrelated projects are refused')
    need(nearest_project(child) == parent, 'only a direct child; route deeper actions through the child\'s Main')
    return child.relative_to(parent).as_posix()


def read_flag(state, io, name):
    path = io.path(name, missing=True)
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0)
    try:
        fd = state.os.open(path, flags)
    except FileNotFoundError:
        return b''
    try:
        return state.read_fd(fd, name)
    finally:
        os.close(fd)


def starting_session(state, io):
    lines = read_flag(state, io, '_Axis/Flags/starting').splitlines()
    first = lines[0].strip().decode('ascii', errors='replace') if lines else ''
    return first if SID.fullmatch(first) else None


def replace_session_flag(state, io, sid, exclude=None):
    name = '_Axis/Flags/session-id'
    flag = io.path(name, missing=True)

    def still_owned():
        return read_flag(state, io, name).splitlines()[:1] == [sid.encode()]

    with ExitStack() as opened:
        # A hand-back ahead of us may replace the file while we wait on its old inode.
        while state.fcntl is not None:
            try:
                fd = state.os.open(flag, os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
            except FileNotFoundError:
                return
            except PermissionError:
                if not still_owned():
                    return
                raise
            opened.callback(os.close, fd)
            info = os.fstat(fd)
            state.regular(info, name)
            state.fcntl.flock(fd, state.fcntl.LOCK_EX)
            try:
                current = flag.lstat()
            except FileNotFoundError:
                return
            if os.path.samestat(info, current):
                break
            opened.close()
        # Windows must close reads of the destination before replacing it.
        while still_owned():
            mains = live_mains(io.root, exact=True, exclude=exclude)
            starting = starting_session(state, io)
            owners = [m['session'] for m in mains if m['session'] not in (sid, starting)]
            owner = owners[0] if len(owners) == 1 else 'cleared'
            value = (owner + '\n' + state.stamp() + '\n').encode()
            temp = flag.with_name('session-id.' + secrets.token_hex(12) + '.tmp')
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0), 0o644)
            try:
                with os.fdopen(fd, 'wb', buffering=0) as staged:
                    state.write_fd(staged.fileno(), value)
                if starting != starting_session(state, io):
                    continue
                if still_owned():
                    os.replace(temp, flag)
                    need(read_flag(state, io, name) == value, 'the saved flag differs from what was written')
                return
            finally:
                temp.unlink(missing_ok=True)


def hand_back_session_flag(root, sid, result=None, *, exclude=None):
    state = module('startup-state')
    io = state.Startup(str(root))
    try:
        replace_session_flag(state, io, sid, exclude)
    finally:
        if result is not None:
            starting = starting_session(state, io)
            if starting:
                result['warning'] = f'Session {starting} is still starting. You may need to finish or clear its start-up.'


def tombstone(root, sid, killed_by, reason, *, verify_marker=None, exclude=None):
    agents = root / '_Axis/Agents'
    kill = agents / (sid + '.kill')
    stamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    body = f'killed-by: {killed_by}\n{stamp}\n{reason}\n'
    need(not agents.is_symlink() and agents.is_dir(), 'unsafe _Axis/Agents folder')
    if verify_marker:
        verify_marker()
    try:
        fd = os.open(kill, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o644)
    except FileExistsError:
        raise RoleActionError(f'session {sid} was already stopped') from None
    with os.fdopen(fd, 'w') as h:
        h.write(body)
    need(kill.read_text() == body, 'tombstone readback failed')
    marker = agents / (sid + '.md')
    try:
        if verify_marker:
            verify_marker(stopped=True)
        marker.unlink()
        removed = True
    except (OSError, RoleActionError):
        removed = False
    result = {'tombstone': kill.relative_to(root).as_posix(), 'marker_removed': removed}
    try:
        hand_back_session_flag(root, sid, result, exclude=exclude)
    except Exception as exc:
        result['flag_error'] = f'The session ended, but its identity flag could not be verified: {exc}'
    return result


def log_writer(root):
    """The target project's Log writer, prepared before any fence so a missing helper or folder refuses first. It mints
    under the ordinary timestamp claim without a session lease, because the User holds none."""
    state = module('startup-state')

    class UserWriter(state.Startup):
        sid = 'user'

        def guard(self, starting=True, foreign=True):
            self.merge_access()  # no session lease; the merge barrier still applies to every write

    try:
        writer = UserWriter(str(root))
        writer.merge_access()  # a merge source or retired source refuses here, before any fence
    except state.Fault as exc:
        raise RoleActionError('the project cannot record the retirement (' + exc.code + '); nothing changed') from None

    def write(subject, body):
        content = subject + '\n\nby: User (axis utility)\n\n' + body.rstrip('\n') + '\n'
        return writer.record('Logs', lambda _: content, renew_lease=False)[1]
    return write


PENDING = '_Axis/Flags/retire-prompt.json'
ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'
AGAIN = 'Prepare again with ^retire.'


def was_main(state, io, sid):
    folder = io.path('_Axis/Logs', kind='directory', missing=True)
    logs = sorted((p for p in folder.glob('*Z.md') if SID.fullmatch(p.stem)), reverse=True)
    for path in logs[:300]:
        try:
            with os.fdopen(io.open_existing('_Axis/Logs/' + path.name), 'rb') as stream:
                # Only the header and the first two event fields can identify the Main.
                prefix = stream.read(4096)
                if len(prefix) == 4096:
                    prefix = prefix[:prefix.rfind(b'\n')+1]
                lines = [line.rstrip(b'\r').decode('utf-8') for line in prefix.split(b'\n', 6)[:6]]
        except (OSError, UnicodeError, state.Fault):
            continue
        if len(lines) < 4 or not lines[0] or lines[1]:
            continue
        subject, _, author, session = lines[:4]
        if author == 'by: Main Agent':
            if session == 'session: ' + sid:
                return True
            if (subject == 'Main displaced' and re.fullmatch(r'session: ' + SID.pattern, session)
                    and lines[4:5] == ['displaced-session: ' + sid]):
                return True
        if author == 'by: User (axis utility)' and not session:
            if subject in ('Main retired by User', 'Main retired by User (axis retire)') and lines[4:5] == ['session: ' + sid]:
                return True
            if (subject == 'Main retired by User (^retire)' and len(lines) == 6
                    and re.fullmatch(r'caller: ' + SID.pattern, lines[4]) and lines[5] == 'target: ' + sid):
                return True
    return False


def prompt_caller(state, io, sid, target, channels):
    need(SID.fullmatch(sid or ''), 'Supply your own Session ID.')
    name = '_Axis/Agents/' + sid
    raw = io.read(name + '.md', optional=True)
    lines = raw.splitlines() if raw else []
    row = state.role_of_subject(lines[0]) if lines else None
    declared = os.environ.get('AXIS_ROLE', '').strip()
    declaration = state.role_named(declared)
    roles = {r['name'] for r in (declaration, row) if r}
    where = [line[9:] for line in lines if line.startswith('surface: ')]
    surface = os.environ.get('AXIS_SURFACE', '').strip()
    need(not channels or len(channels) == 1, 'Name just the channel where the owner sent this message.')
    transport = channels[0] if channels else 'desk'
    for value in [surface, *where, transport]:
        parts = re.findall('[a-z]+', value.lower())
        need(not any(word in ('mail', 'email', 'gmail', 'mailbox', 'protonmail', 'imap') for word in parts),
             'Mail cannot retire a Main. Use a desk session or a private chat.')
        need('group' not in parts, 'A group channel cannot retire a Main. Use a desk session or a private chat.')
    need('GroupAgent' not in roles, 'A Group Agent cannot retire a Main.')
    need('Observer' not in roles, 'An Observer cannot retire a Main.')
    # A positive list from the role table (3.37): only these session roles retire a Main; any other is refused by its title.
    other = next((r for r in (declaration, row) if r and r['name'] not in ('Main', 'Auxiliary', 'Assistant')), None)
    need(other is None, (other['article'].capitalize() + ' ' + other['title'] + ' cannot retire a Main.') if other else '')
    need('team' not in declared.lower(), 'A Team seat cannot retire a Main.')
    need(not declared or declaration, 'This role cannot retire a Main.')
    need(raw is None or row, 'The calling role cannot be verified.')
    need(len(roles) <= 1, 'The calling role does not match this session.')
    need(not io.exists(name + '.kill'), 'The calling session was stopped.')
    role = next(iter(roles), 'Main')
    need(len(where) <= 1 and (not surface or not where or where == [surface]), 'The calling channel has changed.')
    surface = surface or next(iter(where), '')
    if raw:
        need([line for line in lines if line.startswith('session: ')] == ['session: ' + sid],
             'The calling session cannot be verified.')
    if surface:
        channel = state.Admission(str(io.root)).surfaces().get(surface)
        need(channel and channel[1] is None and channel[0]['name'] == role,
             'Use the owner’s private channel or a desk session.')
    need(role != 'Assistant' or surface, 'Use the owner’s private channel or a desk session.')
    need((channels or role != 'Assistant') and transport in ('desk', 'whatsapp', 'sms', 'chat'),
         'Name the channel where the owner sent this message (desk, whatsapp, sms or chat).')
    if role == 'Main':
        owner = (io.read('_Axis/Flags/session-id', optional=True) or '').splitlines()[:1]
        need(sid != target and not (raw and owner == [sid]), 'Main uses ^shutdown to end its own session.')
        if raw:
            need(owner and SID.fullmatch(owner[0]), 'Project ownership cannot be verified.')
        else:
            need(was_main(state, io, sid), 'The project cannot confirm this session was Main here. Use a live Auxiliary.')
        return 'displaced Main', transport
    need(raw and time.time() - io.path(name + '.md').stat().st_mtime < HOUR,
         'Open a live session before retiring a Main.')
    return role, transport


def creation_time(fd, info):
    # Birth time distinguishes a newly created file even when the file system immediately reuses the inode.
    if hasattr(info, 'st_birthtime_ns'):
        return info.st_birthtime_ns
    if hasattr(info, 'st_birthtime'):
        return info.st_birthtime
    if os.name == 'nt':  # Windows Python before 3.12 exposes creation as ctime.
        return info.st_ctime_ns
    if sys.platform.startswith('linux'):
        import ctypes
        import struct
        statx = getattr(ctypes.CDLL(None), 'statx', None)
        if statx is not None:
            # Linux statx(2), AT_EMPTY_PATH on our open fd. The fixed 256-byte ABI puts btime at byte 80.
            result = ctypes.create_string_buffer(256)
            if statx(fd, b'', 0x1000, 0x800, ctypes.byref(result)) == 0 and struct.unpack_from('=I', result)[0] & 0x800:
                seconds, nanos = struct.unpack_from('=qI', result, 80)
                return seconds * 1000000000 + nanos
    return None


def target_record(state, io, sid, *, check_stop=True):
    need(SID.fullmatch(sid), 'Choose a valid Main Session ID.')
    name = '_Axis/Agents/' + sid
    if check_stop:
        need(not io.exists(name + '.kill'), 'The selected Main already stopped.')
    with os.fdopen(io.open_existing(name + '.md'), 'rb') as stream:
        info = os.fstat(stream.fileno())
        body = state.read_fd(stream.fileno(), name, 4096)
        lines = body.decode('utf-8').splitlines()
        need(len(lines) == 4 and lines[:3] == ['Main: session', '', 'session: ' + sid]
             and lines[3].startswith('host: ') and lines[3][6:].strip() and lines[3][6:].isprintable(),
             'The selected Main has changed.')
        need(info.st_ino and os.path.samestat(info, io.path(name + '.md').stat()), 'The selected Main has changed.')
        birth = creation_time(stream.fileno(), info)
        identity = [info.st_dev, info.st_ino, birth, hashlib.sha256(body).hexdigest()]
        if birth is None:
            # Unlink/create changes the containing directory, even if the file system recycles the file number.
            # Renewing a file in place leaves its directory alone. An unrelated membership change requires a new preview.
            folder = io.path('_Axis/Agents', kind='directory').stat()
            identity.append([folder.st_dev, folder.st_ino, folder.st_ctime_ns, folder.st_mtime_ns])
    return identity, lines[3][6:], max(0, int((time.time() - info.st_mtime) // 60))


def open_task(io, sid):
    path = '_Axis/Tracking/' + sid + '.md'
    try:
        stream = os.fdopen(io.open_existing(path), 'r', encoding='utf-8', errors='replace')
    except FileNotFoundError:
        return 'no open task'
    latest = {}
    with stream:
        for sequence, line in enumerate(stream):
            match = re.fullmatch(r'(\S+) - ' + re.escape(sid) + r' - (INTENT|STATUS|DONE) \[([^\]]+)\] (.+)', line.rstrip())
            if not match:
                continue
            stamp, kind, scope, task = match.groups()
            if kind == 'STATUS' and not task.lower().startswith('stopped'):
                continue
            if scope not in latest or stamp >= latest[scope][0]:
                text = ''.join(c if c.isprintable() else ' ' for c in task) if kind == 'INTENT' else None
                latest[scope] = (stamp, sequence, text)
    return max((row for row in latest.values() if row[2]), default=('', 0, 'no open task'))[2]


def code_digest(code, salt):
    return hashlib.pbkdf2_hmac('sha256', code.encode(), bytes.fromhex(salt), 100000).hex()


def prepare_prompt(args, state, io):
    need(not args.unexpected, 'Use only the preparation command.')
    io.merge_access()
    _, channel = prompt_caller(state, io, args.caller, args.session, args.channel)
    candidates = live_mains(io.root, include_idle=True, exclude=args.caller)
    need(candidates, 'There is no Main to retire.')
    need(args.session or len(candidates) == 1,
         'Choose one Main by typing ^retire followed by its Session ID (' + ', '.join(m['session'] for m in candidates) + ').')
    sid = args.session or candidates[0]['session']
    need(sid != args.caller, 'Main uses ^shutdown to end its own session.')
    ident, host, idle = target_record(state, io, sid)
    task = open_task(io, sid)
    code = ''.join(secrets.choice(ALPHABET) for _ in range(4))
    salt = secrets.token_hex(16)
    pending = {'target': sid, 'identity': ident, 'caller': args.caller, 'expires': time.time() + 300,
               'channel': channel, 'salt': salt, 'digest': code_digest(code, salt)}
    path = io.path(PENDING, missing=True)
    fd, stage = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(pending, stream)
        os.replace(stage, path)
    finally:
        Path(stage).unlink(missing_ok=True)
    started = state.parse_stamp(sid).strftime('%Y-%m-%d %H:%M:%S')
    return (f'Main on {host} (started {started} UTC, idle {idle} minutes, {task}) will stop at its next turn; '
            f'saved records stay. Reply "RETIRE {code}" to confirm.')


def take_code(io):
    path = io.path(PENDING, missing=True)
    claimed = path.with_name('retire-' + secrets.token_hex(16) + '.used')
    try:
        os.rename(path, claimed)
    except FileNotFoundError:
        raise RoleActionError('There is no unused code.') from None
    try:
        return json.loads(io.read(claimed.relative_to(io.root).as_posix(), limit=2048))
    finally:
        claimed.unlink()


def confirm_prompt(args, state, io):
    pending = take_code(io)
    need(not args.unexpected and args.from_prompt and args.challenge is not None and not any(
        (args.yes, args.confirm_from_stdin, args.from_root, args.session_of_caller, args.instruction,
         args.session, args.reason)), 'Use only the prompt confirmation.')
    need(pending['caller'] == args.caller, 'Another session prepared this code.')
    need(time.time() < pending['expires'], 'The code expired.')
    need(len(args.challenge) == 4 and secrets.compare_digest(code_digest(args.challenge, pending['salt']), pending['digest']),
         'The code did not match.')
    io.merge_access()
    sid = pending['target']
    role, channel = prompt_caller(state, io, args.caller, sid, args.channel)
    need(channel == pending.get('channel', 'desk' if role != 'Assistant' else None),
         'Confirm on the channel where the owner asked to retire this Main.')
    try:
        io.path('_Axis/Logs', kind='directory')
    except state.Fault:
        raise RoleActionError('The project cannot log the retirement.') from None
    write = log_writer(io.root)
    ident, host, _ = target_record(state, io, sid)

    def match_identity(current, stopped=False):
        need(current[:4] == pending['identity'][:4], 'The selected Main has changed.')
        # Our own stop creation changes the directory. Its original file number is pinned through this last check.
        need(stopped or current[4:] == pending['identity'][4:], 'The project’s sessions changed during confirmation.')

    def verify_marker(stopped=False):
        try:
            current, _, _ = target_record(state, io, sid, check_stop=not stopped)
        except (state.Fault, OSError, ValueError):
            raise RoleActionError('The selected Main has changed.') from None
        match_identity(current, stopped)
        if stopped:
            held.close()  # Release the optional handle before unlink, including on Windows.
        else:
            need(time.time() < pending['expires'], 'The code expired.')

    match_identity(ident)
    try:
        with ExitStack() as held:
            if ident[2] is None:
                pin = held.enter_context(os.fdopen(io.open_existing('_Axis/Agents/' + sid + '.md'), 'rb'))
                info = os.fstat(pin.fileno())
                need([info.st_dev, info.st_ino] == ident[:2], 'The selected Main has changed.')
            result = tombstone(io.root, sid, args.caller, 'retired by User (^retire)',
                               verify_marker=verify_marker, exclude=args.caller)
    except (OSError, RoleActionError):
        if os.path.lexists(io.root / '_Axis/Agents' / (sid + '.kill')):
            raise RoleActionError('The stop may already be in effect. Check the selected Main first.') from None
        raise
    notices = []
    try:
        write('Main retired by User (^retire)',
              f'caller: {args.caller}\ntarget: {sid}\nhost: {host}\nconfirmation: RETIRE {args.challenge}\n'
              f'owner word: not verified by program\ncaller role: {role}\nchannel: {channel} (declared by the caller)\n' +
              ('Retirement is the displaced session’s one permitted write.\n' if role == 'displaced Main' else ''))
    except Exception:
        notices.append('The Main stopped, but its retirement could not be logged. Tell the owner.')
    if not result['marker_removed'] or result.get('flag_error') or result.get('warning'):
        notices.append('The Main stopped. Ask the owner to check the unfinished session cleanup before restarting.')
    try:
        remaining = live_mains(io.root, include_idle=True, exclude=args.caller)
    except OSError:
        return ' '.join(notices + ['The Main stopped. Check whether another Main remains before starting a session.'])
    if role == 'Assistant':
        return ' '.join(notices + ['Keep your Assistant role.', 'Another Main remains.' if remaining else
                                   'The project has no Main until a session is opened at the desk.'])
    return ' '.join(notices + ['Another Main remains.' if remaining else 'The project has no Main.',
                               'Close this session’s own record as ^shutdown does for its role. In this same reply, '
                               'start Axis as at a first message, through full admission with a new Session ID. '
                               'This window becomes Main when eligible.'])


def prompt_action(args):
    try:
        state = module('startup-state')
    except (RoleActionError, OSError, ImportError):
        print('Use the file-tool retirement procedure.', AGAIN)
        return 2
    try:
        io = state.ProjectFiles(project(args.project))
        message = prepare_prompt(args, state, io) if args.action == 'retire-prepare' else confirm_prompt(args, state, io)
    except RoleActionError as exc:
        print(str(exc), AGAIN)
        return 2
    except (state.Fault, OSError, ValueError, KeyError, TypeError):
        print('The project or selected session could not be verified.', AGAIN)
        return 2
    print(message)
    return 0


def retire(args):
    shell = agent_shell()
    if args.from_root or args.session_of_caller or args.instruction or shell:
        need(args.from_root and args.session_of_caller, 'agent mode requires --from (your project root), --session-of-caller (your Session ID) and --instruction')
        parent = project(args.from_root)
        child = project(args.project)
        rel = agent_target(parent, child)
        own_lease(parent, args.session_of_caller)
        ref = instruction(parent, args.session_of_caller, args.instruction, 'retire', rel)
        target = target_main(child, args.session)
        merge_ready(child)
        result = tombstone(child, target['session'], args.session_of_caller, args.reason or 'supervisor stop requested by User')
        return {'status': 'retired', 'mode': 'agent', 'agent_shell': shell, 'target': rel, 'session': target['session'], 'instruction': ref, **result}
    root = project(args.project)
    target = target_main(root, args.session)
    tail = tracking_tail(root, target['session'])
    print(describe_main(target), file=sys.stderr)
    for line in tail or ['(no Tracking lines)']:
        print('  ' + line, file=sys.stderr)
    if not args.yes:
        need(sys.stdin.isatty() or args.confirm_from_stdin, 'type RETIRE at a terminal, or pass --yes from your own script')
        print('Type RETIRE to end this session (its records stay; it stops at its next turn): ', end='', file=sys.stderr, flush=True)
        need(sys.stdin.readline().strip() == 'RETIRE', 'not confirmed; nothing changed')
    reason = args.reason or 'retired by User (axis retire)'
    write = log_writer(root)
    result = tombstone(root, target['session'], 'user (axis retire)', reason)
    try:
        log = write('Main retired by User (axis retire)',
                    f"session: {target['session']}\nhost: {target['host']}\nreason: {reason}\n\n"
                    'The User ended this Main session from a terminal with `axis retire`. It stops at its next turn check, where it also stops what it started; '
                    'its records are unchanged. The next new session becomes Main by the normal rule.')
    except Exception as exc:
        # The fence already holds: report the retirement truthfully and name the missing record.
        return {'status': 'retired', 'mode': 'user', 'session': target['session'], 'log': None, 'log_error': f'{type(exc).__name__}: {exc}', 'tracking_tail': tail, **result}
    return {'status': 'retired', 'mode': 'user', 'session': target['session'], 'log': log, 'tracking_tail': tail, **result}


def start(args, launch):
    root = project(args.project)
    mains = live_mains(root)
    future = next((main for main in mains if main['idle_minutes'] is None), None)
    if future:
        raise RoleActionError(describe_main(future) + ' End it with `axis retire` first, or open the project to join as Auxiliary.')
    need(not mains, f"{root} has a live Main {mains[0]['session'] if mains else ''}; end it with `axis retire` first, or open the project to join as Auxiliary "
                    "(if that Main reported low effort or a held merge, opening the project in a new window makes it Main without asking)")
    return launch(root, args)


def parser():
    p = argparse.ArgumentParser(prog='axis', description='Axis role actions: retire a live Main, or start a fresh session.')
    sub = p.add_subparsers(dest='action', required=True)
    r = sub.add_parser('retire', help='end a live Main session from a terminal')
    r.add_argument('project', nargs='?', default='.')
    r.add_argument('--session', help='the exact Main Session ID to retire when more than one is live')
    r.add_argument('--reason')
    r.add_argument('--yes', action='store_true', help='skip the typed confirmation (for the User\'s own scripts)')
    r.add_argument('--confirm-from-stdin', action='store_true', help=argparse.SUPPRESS)
    r.add_argument('--from', dest='from_root', help='agent mode: the calling (parent) project root')
    r.add_argument('--session-of-caller', help='agent mode: your own Main Session ID')
    r.add_argument('--instruction', help='agent mode: the Log or Supervision record naming this action and child')
    r.add_argument('--from-prompt', action='store_true')
    r.add_argument('--challenge', nargs='?', const='')
    r.add_argument('--caller', nargs='?', const='')
    prepare = sub.add_parser('retire-prepare', help='preview a Main retirement for the owner')
    prepare.add_argument('project', nargs='?', default='.')
    prepare.add_argument('--caller', required=True)
    prepare.add_argument('--session')
    for command in (r, prepare):
        command.add_argument('--channel', action='append', nargs='?', const='')
    return p


def main(argv=None):
    cli = parser()
    args, unexpected = cli.parse_known_args(argv)
    if args.action == 'retire-prepare' or args.from_prompt or args.challenge is not None or args.caller is not None:
        args.unexpected = unexpected
        return prompt_action(args)
    if args.channel is not None:
        print('Use the channel only with the two-turn ^retire command.')
        return 2
    if unexpected:
        cli.error('unrecognized arguments: ' + ' '.join(unexpected))
    try:
        result = retire(args)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except RoleActionError as exc:
        print(json.dumps({'status': 'refused', 'reason': str(exc)}, sort_keys=True))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
