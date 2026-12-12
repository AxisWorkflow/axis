#!/usr/bin/env python3
"""Host-side effort: the reasoning effort the host's own settings give this session, read without a model call.

boot.py uses it beside the effort the agent reports: an observed effort below the floor refuses the start as a reported
one would when the report is not below the floor; Claude Code's own statement also stands in for an unknown report;
anything else changes nothing, and every banner keeps a known reported effort. Every failure (no host seen, a file that cannot be read or parsed, an
effective value that cannot be settled) returns None, which also changes nothing. It never writes, never starts a
process and never reads credentials, session transcripts, history or state databases.

Codex is the only host read (checked against codex-cli 0.174.0). The session counts as Codex when the nearest
agent-host process above this one is `codex`; when no host process can be seen, when CODEX_THREAD_ID or CODEX_SANDBOX
is set or the agent reported harness codex. The effective `model_reasoning_effort` comes from the first layer
that sets it:
  1. /etc/codex/managed_config.toml
  2. the codex process's own command line: the last `-c`/`--config model_reasoning_effort=...`
  3. the profile `-p`/`--profile NAME` on that command line: $CODEX_HOME/NAME.config.toml
  4. a trusted project's `.codex/config.toml`, from the working folder up to its Git root, nearest first
     (trusted: `[projects."<folder>"] trust_level = "trusted"` in the user file, or `--trust` on the command line)
  5. $CODEX_HOME/config.toml (default ~/.codex; skipped with --ignore-user-config): `[profiles.P]` named by its
     legacy `profile = "P"`, then its top level
  6. /etc/codex/config.toml
A project file that sets the effort while its trust cannot be settled returns None.
Not seen: the command line when the process table hides it (Codex's macOS sandbox shows a command only processes
inside the same sandbox), an effort changed during the session (the TUI's /model or effort keys, an IDE or app
setting), MDM-managed preferences and cloud-managed configuration.

Claude Code gives the commands it runs the session's live effort in CLAUDE_EFFORT; it is read when the agent reported
harness claude-code and the nearest agent-host process is `claude`, or the process table is hidden, CLAUDECODE is 1
and no sign of Codex is set.

The effort scale: axis_level(), effort_class() and model_level() read Effort-Scale.md beside this file (the table of
host values, the Axis level of each and the floor); without a readable table they keep the 3.34 names."""
import os
import re
import sys
from pathlib import Path

LEVELS = ('none', 'minimal', 'low', 'medium', 'high', 'xhigh', 'max', 'ultra')
SCALE = ('none', 'minimal', 'low', 'medium', 'high', 'xhigh', 'max')
TABLE = Path(__file__).with_name('Effort-Scale.md')
# Without a readable table: the 3.34 classes, unchanged (startup-state.py effort_class).
FALLBACK = {'none': 'none', 'minimal': 'minimal', 'off': 'none', 'fast': 'low', 'low': 'low', 'medium': 'medium',
            'standard': 'medium', 'default': 'medium', 'high': 'high', 'xhigh': 'xhigh', 'max': 'max'}
FALLBACK_FLOOR = 'medium'
OTHER_HOSTS = ('claude', 'gemini', 'copilot', 'cursor-agent', 'opencode', 'openclaw', 'devin')
RUNTIMES = ('node', 'bun', 'deno')
SYSTEM = Path('/etc/codex')
DEPTH = 32
KEY = 'model_reasoning_effort'


class Unsettled(Exception):
    """The effective value cannot be settled from what is visible."""


# --- the process table -------------------------------------------------------------------------------------------

def _linux_process(pid):
    try:
        argv = Path(f'/proc/{pid}/cmdline').read_bytes().split(b'\0')
        stat = Path(f'/proc/{pid}/stat').read_text()
        ppid = int(stat[stat.rindex(')') + 2:].split()[1])
    except (OSError, ValueError, IndexError):
        return None
    return [os.fsdecode(a) for a in argv if a], ppid


def _darwin_process(pid):
    try:
        import ctypes
        libc = ctypes.CDLL('/usr/lib/libSystem.B.dylib', use_errno=True)
        info = ctypes.create_string_buffer(136)  # struct proc_bsdinfo; pbi_ppid is the fifth uint32
        if libc.proc_pidinfo(ctypes.c_int(pid), ctypes.c_int(3), ctypes.c_uint64(0), info, ctypes.c_int(136)) != 136:
            return None
        ppid = int.from_bytes(info.raw[16:20], sys.byteorder)
        mib = (ctypes.c_int * 3)(1, 49, pid)  # CTL_KERN, KERN_PROCARGS2
        size = ctypes.c_size_t(0)
        if libc.sysctl(mib, 3, None, ctypes.byref(size), None, ctypes.c_size_t(0)) != 0 or not size.value:
            return None
        buf = ctypes.create_string_buffer(size.value)
        if libc.sysctl(mib, 3, buf, ctypes.byref(size), None, ctypes.c_size_t(0)) != 0:
            return None
    except Exception:  # ctypes itself can be refused inside a sandbox
        return None
    raw = buf.raw[:size.value]
    argc = int.from_bytes(raw[:4], sys.byteorder)
    rest = raw[4:]
    end = rest.find(b'\0')
    if argc <= 0 or end < 0:
        return None
    rest = rest[end:].lstrip(b'\0')  # past the executable path and its padding
    argv = [os.fsdecode(a) for a in rest.split(b'\0')[:argc]]
    return (argv, ppid) if len(argv) == argc else None


def read_process(pid):
    """(argv, parent pid) of PID, or None when the process table does not show it."""
    if sys.platform.startswith('linux'):
        return _linux_process(pid)
    if sys.platform == 'darwin':
        return _darwin_process(pid)
    return None


def _program(argv):
    names = [re.sub(r'\.(exe|js|mjs|cjs)$', '', os.path.basename(a).lower()) for a in argv[:2]]
    if names and names[0] in RUNTIMES and len(names) > 1:
        return names[1]
    return names[0] if names else ''


def host_process(read=read_process, start=None):
    """('codex', argv), ('other', name), or (None, why) where why is 'hidden' or 'none'."""
    pid = os.getppid() if start is None else start
    for _ in range(DEPTH):
        if pid is None or pid <= 1:
            return None, 'none'
        seen = read(pid)
        if seen is None:
            return None, 'hidden'
        argv, parent = seen
        name = _program(argv)
        if name == 'codex':
            return 'codex', list(argv)
        if name in OTHER_HOSTS:
            return 'other', name
        if parent == pid:
            return None, 'none'
        pid = parent
    return None, 'none'


# --- values ------------------------------------------------------------------------------------------------------

def level(value):
    """A recognized Codex effort in lower case, else None."""
    if not isinstance(value, str):
        return None
    value = value.strip().lower()
    return value if value in LEVELS else None


def cli_scalar(raw):
    """A `-c` value is TOML when it parses, else the raw string."""
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in '"\'':
        return raw[1:-1]
    return raw


def parse_command(argv):
    """The effort, profile, --trust and --ignore-user-config that a codex command line sets."""
    found = {'effort': None, 'effort_set': False, 'profile': None, 'trust': False, 'ignore_user': False}
    words = list(argv[1:])
    i = 0
    while i < len(words):
        word = words[i]
        value = None
        if word == '--':
            break
        if word in ('-c', '--config'):
            value = words[i + 1] if i + 1 < len(words) else ''
            i += 2
        elif word.startswith('--config='):
            value = word[len('--config='):]
            i += 1
        elif word.startswith('-c') and not word.startswith('--'):
            value = word[2:]
            i += 1
        elif word in ('-p', '--profile'):
            found['profile'] = words[i + 1] if i + 1 < len(words) else None
            i += 2
            continue
        elif word.startswith('--profile='):
            found['profile'] = word[len('--profile='):]
            i += 1
            continue
        elif word.startswith('-p') and not word.startswith('--') and len(word) > 2:
            found['profile'] = word[2:]
            i += 1
            continue
        else:
            if word == '--trust':
                found['trust'] = True
            elif word == '--ignore-user-config':
                found['ignore_user'] = True
            i += 1
            continue
        key, equals, raw = value.partition('=')
        if equals and key.strip() == KEY:
            found['effort'] = cli_scalar(raw)
            found['effort_set'] = True
    return found


_KEY = r'(?:"(?:[^"\\]|\\.)*"|\'[^\']*\'|[A-Za-z0-9_-]+)'
_BARE = r'(?:true|false|[+-]?(?:inf|nan)|[+-]?[0-9][0-9A-Za-z_.:+-]*)'
_ESCAPES = {'b': '\b', 't': '\t', 'n': '\n', 'f': '\f', 'r': '\r', '"': '"', '\\': '\\'}


class Scalar:
    """A bare TOML value other than a boolean (a number or a date): never a string, so never an effort."""

    def __init__(self, raw):
        self.raw = raw


def _escape(match):
    code = match.group(1)
    if code[0] in 'uU' and len(code) > 1:
        number = int(code[1:], 16)
        if 0xD800 <= number <= 0xDFFF:
            raise ValueError('surrogate escape')
        return chr(number)  # ValueError above U+10FFFF
    if code not in _ESCAPES:
        raise ValueError('unknown escape')
    return _ESCAPES[code]


def _string(raw):
    """A quoted key or value without its quotes; a basic string's escapes decoded."""
    if raw[0] == "'":
        return raw[1:-1]
    return re.sub(r'\\(u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|.)', _escape, raw[1:-1])


def _minimal_toml(text):
    """Top-level and table values, for Pythons without tomllib. Reads comments, table headers and single-line
    `key = value` pairs whose value is a string, a boolean, a number or a date; any other line (an array, an inline
    table, a multi-line string, a dotted key, an unquoted word), a repeated key or a repeated table raises ValueError,
    so the whole file counts as unreadable."""
    data = {}
    table = data
    defined = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        header = re.fullmatch(rf'\[\s*({_KEY}(?:\s*\.\s*{_KEY})*)\s*\]\s*(?:#.*)?', line)
        if header:
            names = tuple(_string(k) if k[0] in '"\'' else k for k in re.findall(_KEY, header.group(1)))
            if names in defined:
                raise ValueError('table defined twice')
            defined.add(names)
            table = data
            for name in names:
                table = table.setdefault(name, {})
                if not isinstance(table, dict):
                    raise ValueError('table redefines a value')
            continue
        pair = re.fullmatch(rf'({_KEY})\s*=\s*("(?:[^"\\]|\\.)*"|\'[^\']*\'|{_BARE})\s*(?:#.*)?', line)
        if not pair:
            raise ValueError('line the minimal parser cannot read')
        key, raw = pair.group(1), pair.group(2)
        key = _string(key) if key[0] in '"\'' else key
        if key in table:
            raise ValueError('key defined twice')
        if raw[0] in '"\'':
            table[key] = _string(raw)
        else:
            table[key] = raw == 'true' if raw in ('true', 'false') else Scalar(raw)
    return data


def read_toml(path):
    """The parsed file, {} when it does not exist; Unsettled when it exists and cannot be read or parsed."""
    try:
        if not path.is_file():
            if path.exists() or path.is_symlink():
                raise Unsettled(str(path))
            return {}
        text = path.read_text(encoding='utf-8')
    except (OSError, UnicodeError) as error:
        raise Unsettled(str(path)) from error
    try:
        import tomllib
    except ImportError:
        tomllib = None
    try:
        data = tomllib.loads(text) if tomllib else _minimal_toml(text)
    except (ValueError, StopIteration) as error:
        raise Unsettled(str(path)) from error
    return data if isinstance(data, dict) else {}


def _set(table):
    """(True, value) when TABLE sets the effort key."""
    if isinstance(table, dict) and KEY in table:
        return True, table[KEY]
    return False, None


# --- Codex layers ------------------------------------------------------------------------------------------------

def _home(env):
    value = env.get('CODEX_HOME')
    if value:
        return Path(value).expanduser()
    home = env.get('HOME')
    return (Path(home) if home else Path.home()) / '.codex'


def _git_chain(cwd):
    """The working folder and its parents up to the nearest folder holding .git; the working folder alone without."""
    chain = []
    for folder in [cwd, *cwd.parents]:
        chain.append(folder)
        if (folder / '.git').exists():
            return chain
    return [cwd]


def _trust(user, folders, command_trust):
    """'trusted', 'untrusted' or None for the project made of FOLDERS (nearest first)."""
    if command_trust:
        return 'trusted'
    projects = user.get('projects') if isinstance(user, dict) else None
    if not isinstance(projects, dict):
        return None
    entries = {}
    for key, entry in projects.items():  # Codex may record /tmp/x where this process sees /private/tmp/x
        if isinstance(key, str) and key.strip():
            entries.setdefault(key, entry)
            entries.setdefault(os.path.realpath(os.path.expanduser(key)), entry)
    verdict = None
    for folder in folders:
        entry = entries.get(str(folder))
        if isinstance(entry, dict) and isinstance(entry.get('trust_level'), str):
            value = entry['trust_level'].strip().lower()
            if value == 'untrusted':
                return 'untrusted'
            if value == 'trusted':
                verdict = 'trusted'
    return verdict


def codex_effort(env, cwd, argv=None, system=SYSTEM):
    """{'effort', 'source'} of the effective Codex effort, or None when no layer sets a recognized one.
    Raises Unsettled when a layer that matters cannot be read or settled."""
    home = _home(env)
    command = parse_command(argv) if argv else parse_command([])
    managed = read_toml(system / 'managed_config.toml')
    present, value = _set(managed)
    if present:
        return _result(value, system / 'managed_config.toml', env)
    if command['effort_set']:
        return _result(command['effort'], None, env)
    user_path = home / 'config.toml'
    user = {} if command['ignore_user'] else read_toml(user_path)
    profile = command['profile']
    if profile:
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', profile) or profile.startswith('.'):
            raise Unsettled('profile name')
        path = home / (profile + '.config.toml')
        present, value = _set(read_toml(path))
        if present:
            return _result(value, path, env)
    folders = _git_chain(cwd)
    try:
        home_resolved = home.resolve()
    except OSError:
        home_resolved = home
    project_values = []
    for folder in folders:
        candidate = folder / '.codex'
        try:
            if candidate.resolve() == home_resolved:
                continue
        except OSError:
            raise Unsettled(str(candidate))
        present, value = _set(read_toml(candidate / 'config.toml'))
        if present:
            project_values.append((value, candidate / 'config.toml'))
    if project_values:
        trust = _trust(user, folders, command['trust'])
        if trust is None:
            raise Unsettled('project trust')
        if trust == 'trusted':
            value, path = project_values[0]
            return _result(value, path, env)
    if not command['ignore_user']:
        legacy = user.get('profile')
        if isinstance(legacy, str) and not profile:
            present, value = _set((user.get('profiles') or {}).get(legacy))
            if present:
                return _result(value, user_path, env)
        present, value = _set(user)
        if present:
            return _result(value, user_path, env)
    present, value = _set(read_toml(system / 'config.toml'))
    if present:
        return _result(value, system / 'config.toml', env)
    return None


# --- the effort scale (Effort-Scale.md) ---------------------------------------------------------------------------

def _key(value):
    """A value as the table compares it: without letter case, spaces, hyphens or underscores."""
    return re.sub(r'[\s_-]+', '', value).lower()


def read_scale(path=None):
    """{'floor': level, 'values': {key: level or None}} from the table, or None when it is missing or malformed.
    Malformed: no single `Floor:` line naming a level of the scale, no table, a row that is not one backticked value,
    an Axis level outside the scale and `unknown`, a value listed twice, or a level of the scale that does not read as
    itself."""
    path = TABLE if path is None else Path(path)
    try:
        text = path.read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        return None
    floors = re.findall(r'(?m)^Floor: *([a-z]+) *$', text)
    if len(floors) != 1 or floors[0] not in SCALE:
        return None
    values = {}
    state = 'before'
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip()[1:-1].split('|')] if line.strip().startswith('|') else None
        if state == 'before':
            if cells and cells[:2] == ['Value', 'Axis level']:
                state = 'separator'
            continue
        if state == 'separator':
            if not cells or not all(re.fullmatch(r':?-{3,}:?', c) for c in cells):
                return None
            state = 'rows'
            continue
        if cells is None:
            break
        value = re.fullmatch(r'`([^`]+)`', cells[0]) if len(cells) == 4 else None
        level = cells[1].lower() if value else ''
        if not value or level not in SCALE + ('unknown',):
            return None
        key = _key(value.group(1))
        if not key or key in values:
            return None
        values[key] = None if level == 'unknown' else level
    if state != 'rows' or any(values.get(level) != level for level in SCALE):
        return None
    return {'floor': floors[0], 'values': values}


def axis_level(value, path=None):
    """The Axis level a reported or observed effort stands for, or None when it is unknown."""
    if not isinstance(value, str) or not value.strip():
        return None
    scale = read_scale(path)
    if scale is None:
        return FALLBACK.get(value.strip().lower())
    return scale['values'].get(_key(value))


def floor(path=None):
    """The level below which a role that writes does not run."""
    scale = read_scale(path)
    return scale['floor'] if scale else FALLBACK_FLOOR


def effort_class(value, path=None):
    """'below' the floor, 'eligible' at or above it, or 'unknown'."""
    level = axis_level(value, path)
    if level is None:
        return 'unknown'
    return 'below' if SCALE.index(level) < SCALE.index(floor(path)) else 'eligible'


def model_level(model, path=None):
    """The level a model name states in closing brackets, such as `Gemini 4 Neon (High)`; only a level of the scale
    counts, never an alias."""
    found = re.search(r'\(([^()]+)\)\s*$', model) if isinstance(model, str) else None
    if not found or _key(found.group(1)) not in SCALE:
        return None
    return axis_level(found.group(1), path)


def claude_effort(env):
    """The effort Claude Code gives the commands it runs, as an Axis level, or None."""
    level = axis_level(env.get('CLAUDE_EFFORT'))
    return {'effort': level, 'source': 'CLAUDE_EFFORT', 'host': 'claude-code'} if level else None


def _shown(path, env):
    if path is None:
        return 'the command line that started Codex'
    home = env.get('HOME')
    text = str(path)
    if home and text.startswith(home.rstrip('/') + '/'):
        text = '~/' + text[len(home.rstrip('/')) + 1:]
    return text


def _result(value, path, env):
    effort = level(value)
    if effort is None:
        return None
    return {'effort': effort, 'source': _shown(path, env), 'host': 'codex'}


def observe(harness=None, env=None, cwd=None, read=read_process, start=None, system=SYSTEM):
    """The host-side effort of this session, or None. Never raises.
    Claude Code's CLAUDE_EFFORT counts only when the agent reported harness claude-code."""
    env = os.environ if env is None else env
    try:
        cwd = Path(cwd or os.getcwd()).resolve()
        kind, detail = host_process(read, start)
        claude = (harness or '').strip().lower() == 'claude-code'
        if kind == 'other':
            return claude_effort(env) if claude and detail == 'claude' else None
        if kind == 'codex':
            return codex_effort(env, cwd, detail, system)
        if env.get('CODEX_THREAD_ID') or env.get('CODEX_SANDBOX') or (harness or '').strip().lower() == 'codex':
            return codex_effort(env, cwd, None, system)
        if claude and detail == 'hidden' and env.get('CLAUDECODE') == '1':
            return claude_effort(env)
        return None
    except Exception:  # Unsettled, or anything unforeseen: a source that cannot be read changes nothing
        return None


if __name__ == '__main__':
    import json
    print(json.dumps(observe(harness=sys.argv[1] if len(sys.argv) > 1 else None)))
