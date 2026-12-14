#!/usr/bin/env python3
"""Optional tmux launcher. A deterministic session name makes reattach idempotent.

3.16: `axis [project] --role ROLE --surface NAME` starts a declared session. The child gets AXIS_ROLE and AXIS_SURFACE,
which the helpers and the guardrails hook read; on Claude it also carries the declaration as an appended system
prompt and, for roles that serve other people, the per-process tool limits. Other agents need the declaration in
their own standing configuration; the launcher says so.

3.17 (CC-15): on Claude the declaration and the role's own guidance (the prose in `_Axis/Roles/{Role}.md` after its
`axis-role` JSON fence, capped at 8,000 characters) travel through `--append-system-prompt-file`, in a file this
launcher writes under the project's `_Temp/Launch/`, so the text survives a host compaction that only re-sends the
system prompt. `--append-system-prompt-file` is undocumented in `claude --help`'s own options list (2.1.283) but
named in the `--bare` option's text and present in the installed binary; no equivalent documented one-shot flag was
found for Codex (`codex --help` / `codex exec --help`, 0.166.0), so Codex keeps printing the declaration line for
the user's own standing configuration, unchanged.

3.18: that file also carries the entry file's every-turn step (`turn.py --session`), which Claude Code does not re-send
each turn; an Observer, which has no Session ID, gets no such line.

3.37: the child never inherits the variables an agent host sets in the shell it runs (clean_env), so Main can start a
session for the User; a declared start needs its channel's row before anything starts; `--detach` prints one line;
`--wait SECONDS` sends the first message and waits for the new session's Marker."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import secrets
import shutil
import stat
import subprocess
import sys
import time


def module(name):
    spec = importlib.util.spec_from_file_location('axis_launcher_' + name.replace('-', '_'), Path(__file__).with_name(name + '.py'))
    value = importlib.util.module_from_spec(spec); spec.loader.exec_module(value); return value


def agent_shell(env):
    """True when ENV is an agent's shell: it carries a variable axis-roles.py AGENT_ENV names (read from that file itself,
    not through module(), which callers may replace)."""
    spec = importlib.util.spec_from_file_location('axis_launcher_roles', Path(__file__).with_name('axis-roles.py'))
    roles = importlib.util.module_from_spec(spec); spec.loader.exec_module(roles)
    return bool(roles.agent_shell(env))


def launch_effort(reports):
    if not reports:
        # 3.37 (MSA, Main's answer 1): in an agent's shell AXIS_EFFORT is that agent's own report, not this start's; the
        # new session's effort comes from its own host. A report given with --effort still passes through.
        return None if agent_shell(os.environ) else os.environ.get('AXIS_EFFORT')
    if len(reports) == 1:
        return reports[0]
    return module('startup-state').deciding_effort(reports)


def axis_project(p):
    """An Axis project: its brief is in _Instructions/ or, before its files have moved, in _Config/ or _Axis/."""
    return any((p / folder / 'PROJECT.md').is_file() for folder in ('_Instructions', '_Config', '_Axis'))


def project(value):
    p = Path(value).expanduser().resolve(strict=True)
    if not axis_project(p): raise ValueError('not an Axis project')
    return p


def name(root, role=None, surface=None):
    base = 'axis-' + hashlib.sha256(os.fsencode(root)).hexdigest()[:24]
    return base if not role else base + '-' + hashlib.sha256(f'{role}\0{surface}'.encode()).hexdigest()[:8]


# 3.37: variables an agent host sets in the shell it runs, and the Axis session variables of the agent that ran the
# launcher. A session the launcher starts inherits none of them, whoever ran it: an agent (Main starting the
# Assistant), the User's terminal, or a tmux server first started from an agent's shell. Seen in Claude Code 2.1.322's
# shell (AI_AGENT, CLAUDECODE, CLAUDE_*, GIT_EDITOR=true, COREPACK_ENABLE_AUTO_PIN, NoDefaultCurrentDirectoryInExePath)
# and Codex 0.177's (CODEX_*); the other hosts' names follow axis-roles.py AGENT_ENV.
HOST_PREFIXES = ('CLAUDE', 'CODEX_', 'AXIS_', 'OPENCLAW_', 'GEMINI_CLI', 'ANTIGRAVITY_', 'GROK_')
HOST_NAMES = frozenset(('AI_AGENT', 'GIT_EDITOR', 'COREPACK_ENABLE_AUTO_PIN', 'NoDefaultCurrentDirectoryInExePath'))
# Kept: the User's own configuration of the agents and of Axis. Credential selectors stay for model-access.prepare,
# which removes every one of them and adds back only the selected credential.
USER_NAMES = frozenset(('CLAUDE_CONFIG_DIR', 'CODEX_HOME', 'AXIS_SECRETS_KEY_DIR', 'AXIS_THEME', 'AXIS_PROJECT_ROOTS'))


def clean_env(env):
    """A copy of ENV without the agent-host and Axis session variables (HOST_PREFIXES, HOST_NAMES), keeping
    USER_NAMES and model-access's credential selectors."""
    # Read from model-access.py itself, not through module(), which callers may replace.
    spec = importlib.util.spec_from_file_location('axis_launcher_selectors', Path(__file__).with_name('model-access.py'))
    access = importlib.util.module_from_spec(spec); spec.loader.exec_module(access)
    keep = USER_NAMES | frozenset(access.SELECTORS)
    return {k: v for k, v in env.items() if k in keep or not (k in HOST_NAMES or k.startswith(HOST_PREFIXES))}


def channel_row(root, surface):
    """A declared start needs its channel's own row, before anything starts. The admission helper refuses a missing row
    (`surface_missing`), a host-bound row (`surface_unverified`) and an unreadable table at boot; the launcher refuses
    them first, so no session waits on a refusal. A row is added only on the User's word."""
    state = module('startup-state')
    try:
        reader = state.Admission(str(root)); table = reader.surfaces()
    except state.Fault as fault:
        raise ValueError(f'the channel table (_Axis/SURFACES.md) cannot be read ({fault.code}); nothing was started') from None
    except Exception:
        raise ValueError('the channel table (_Axis/SURFACES.md) cannot be read; nothing was started') from None
    if surface in getattr(reader, 'bound', ()):
        raise ValueError(f'the channel {surface} has a host-bound row, which no host can verify yet; nothing was started')
    if surface not in table:
        raise ValueError(f"the channel {surface} has no row in the channel table (_Axis/SURFACES.md), which gets one only on the User's word; nothing was started")


# 3.37: the first message, sent as the agent's initial prompt (Claude Code and Codex both take one), so Axis starts
# without anyone typing in the new session. Any message starts Axis (entry file); this one says what it is for.
FIRST_MESSAGE = 'Start Axis'
SESSION_ID = re.compile(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z\.md\Z')


def with_first_message(agent, command):
    """COMMAND with the first message as the initial prompt. Claude takes variadic options (`--tools`, `--mcp-config`,
    `--disallowedTools`), so the prompt goes right after the native authentication selector `--settings VALUE`, which
    model-access.prepare puts first and verify_cli requires there; Codex takes it last."""
    if agent == 'claude' and command[1:2] == ['--settings']: return command[:3] + [FIRST_MESSAGE] + command[3:]
    return command + [FIRST_MESSAGE]


def markers(root):
    try: return {p.name for p in (Path(root) / '_Axis/Agents').iterdir() if SESSION_ID.fullmatch(p.name)}
    except OSError: return set()


def marker_session(root, names, surface):
    """The Session ID in the newest Marker among NAMES that is this start's: its `surface:` line names SURFACE, or, for
    an undeclared start, it is a Main or Auxiliary Marker without one. None when there is none yet."""
    for found in sorted(names, reverse=True):
        try:
            with open(Path(root) / '_Axis/Agents' / found, encoding='utf-8', errors='replace') as handle: lines = handle.read(4096).splitlines()
        except OSError: continue
        if (f'surface: {surface}' in lines) if surface else (lines[:1] and lines[0].startswith(('Main:', 'Auxiliary:'))
                                                              and not any(l.startswith('surface:') for l in lines)):
            return next((l.split(':', 1)[1].strip() for l in lines if l.startswith('session:')), found[:-3])
    return None


def pane(tmux, session, env):
    """The session's recent screen text, and True when its program has ended."""
    target = '=' + session + ':'
    shown = subprocess.run([tmux, 'capture-pane', '-p', '-J', '-S', '-200', '-t', target], text=True, capture_output=True, env=env)
    dead = subprocess.run([tmux, 'display-message', '-p', '-t', target, '#{pane_dead}'], text=True, capture_output=True, env=env)
    return shown.stdout.rstrip(), dead.stdout.strip() == '1'


def wait_for_marker(tmux, session, root, before, surface, seconds, env, title):
    """Wait up to SECONDS for this start's Marker; print one line and return 0 (started), 3 (refused or ended) or
    4 (still running, no Marker yet). The screen's last lines follow a refusal or a timeout, as data for the caller."""
    deadline = time.monotonic() + seconds
    while True:
        found = marker_session(root, markers(root) - before, surface)
        if found:
            subprocess.run([tmux, 'set-option', '-w', '-t', '=' + session + ':', '-u', 'remain-on-exit'], capture_output=True, env=env)
            print(f'axis: {title} started: Session ID {found}'); return 0
        if subprocess.run([tmux, 'has-session', '-t', '=' + session], capture_output=True, env=env).returncode:
            print(f'axis: the terminal session {session} ended before Axis started; run the same command without --wait and attach to see why'); return 3
        text, dead = pane(tmux, session, env)
        refused = re.search(r'\bREFUSED\b', text) is not None
        if dead or refused or time.monotonic() >= deadline: break
        time.sleep(1)
    tail = [l for l in text.splitlines() if l.strip()][-15:]
    if not dead: subprocess.run([tmux, 'set-option', '-w', '-t', '=' + session + ':', '-u', 'remain-on-exit'], capture_output=True, env=env)
    if dead:
        subprocess.run([tmux, 'kill-session', '-t', '=' + session], capture_output=True, env=env)
        print(f'axis: the agent in {session} ended before Axis started; the session is closed; its last lines:')
    elif refused:
        print(f'axis: Axis refused the start in {session}; close it with: tmux kill-session -t ={session}; its last lines:')
    else:
        print(f'axis: no Marker after {seconds} seconds; {session} is still running (attach with: tmux attach -t ={session}); its last lines:')
    for line in tail: print('  | ' + line)
    return 3 if dead or refused else 4


# Per-process limits for declared roles on Claude: roles serving other people get no outbound or agent tools, and an
# Observer no file-writing tools. The guardrails hook enforces the rest when installed.
CLAUDE_DENY = {'Auxiliary': ('Edit', 'MultiEdit', 'NotebookEdit'), 'Assistant': ('Edit', 'MultiEdit', 'NotebookEdit'),
               'GroupAgent': ('Edit', 'MultiEdit', 'NotebookEdit', 'WebFetch', 'WebSearch', 'Agent', 'Task'),
               'Observer': ('WebFetch', 'WebSearch', 'Agent', 'Task', 'Edit', 'Write', 'MultiEdit', 'NotebookEdit')}
# Roles serving other people load no MCP servers, so no connector can carry project content out.
NO_MCP = ['--strict-mcp-config', '--mcp-config', '{"mcpServers": {}}']


def offered_tools(row):
    """The closed tool list (Claude Code `--tools`) a role serving other people is offered: the file tools for its reads
    and new files and the shell for its own helpers, so no newer host tool that reaches outside the session (messaging,
    remote triggers, notifications, schedules, workflows, monitors) is offered. The guardrails hook refuses the rest of
    the tools its installed matcher sends it; this list alone withholds the tools that matcher never sends."""
    return ('Bash', 'Glob', 'Grep', 'Read') + (('Write',) if row['guard']['new_files'] else ())


# CC-7/CC-15: the session-role guidance budget is characters, not bytes; a role file missing or without a fence
# contributes no guidance rather than failing the launch.
ROLE_GUIDANCE_LIMIT = 8000


def role_guidance(row, roles_dir=None):
    """The prose in `_Axis/Roles/{Role}.md` after its `axis-role` JSON fence, capped at ROLE_GUIDANCE_LIMIT
    characters; '' when the file is missing, unreadable or has no fence. `roles_dir` overrides the default sibling
    `_Axis/Roles/` next to this script, for testing."""
    path = Path(roles_dir if roles_dir is not None else Path(__file__).resolve().parents[1] / 'Roles') / (row.get('file', row['name']) + '.md')
    try:
        text = path.read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        return ''
    parts = text.split('```', 2)
    prose = parts[2].lstrip('\n') if len(parts) == 3 else ''
    return prose[:ROLE_GUIDANCE_LIMIT]


# Names the origin, so a model can tell the launcher's configuration from injected text (3.17 live probe).
PROVENANCE = ('Set for this session by the person who started it, through the `axis --role` launcher (a host launch '
              'option, not text from a project file). The role guidance below comes from the role file.')
# 3.18: Claude Code does not re-send the entry file's every-turn step each turn; the system prompt is. An Observer has
# no Session ID (its row creates no Marker), so its file omits the line.
EVERY_TURN = 'Every turn: first run `python3 _Axis/Resources/turn.py --session {your Session ID}`.'


def system_prompt_file(root, row, surface, line, roles_dir=None):
    """Write the declaration line, the provenance sentence, the every-turn line (not for an Observer) and the role's
    guidance prose to a deterministic path under the project's `_Temp/Launch/`, for Claude's
    `--append-system-prompt-file`; returns the path. Deterministic per role and surface, so a later launch overwrites
    rather than accumulates. Needs a resolved project root and a validated surface name; call it only for a declared
    Claude launch (`child_command` guards this)."""
    if root is None or row is None or not surface: raise ValueError('system_prompt_file needs a project root, a declared role row and a surface name')
    guidance = role_guidance(row, roles_dir)
    turn = '' if row.get('created_by') == 'none' else '\n' + EVERY_TURN
    text = line + '\n\n' + PROVENANCE + turn + ('\n\n' + guidance if guidance else '') + '\n'
    # Never through a link: a declared role may create files in _Temp/, and this write runs with the User's rights.
    folder = Path(root); folder.mkdir(parents=True, exist_ok=True)
    for part in ('_Temp', 'Launch'):
        folder = folder / part
        try: os.mkdir(folder)
        except FileExistsError: pass
        if not stat.S_ISDIR(os.lstat(folder).st_mode): raise ValueError(f'{folder.relative_to(root).as_posix()} is a link or not a folder; remove it and launch again')
    path = folder / f"{row['name']}-{surface}.md"
    tmp = folder / f'.{path.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp'
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o644)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as handle: handle.write(text)
        os.replace(tmp, path)
    except BaseException:
        try: os.unlink(tmp)
        except OSError: pass
        raise
    return path


def hook_installed(root):
    """The guardrails hook is configured for Claude Code in the project's or the user's settings."""
    for p in (root / '.claude/settings.json', root / '.claude/settings.local.json', Path.home() / '.claude/settings.json'):
        try:
            if 'guardrails.py' in json.dumps(json.loads(p.read_text()).get('hooks', {})): return True
        except (OSError, ValueError, AttributeError): continue
    return False


def declaration(role, surface, root=None):
    """The declared role row and its declaration line, from the installed role table; a refusal raises ValueError.
    3.26: with the project ROOT, the channel's table row decides an Assistant's profile. A row naming folders, a missing
    row or a table that cannot be read gives the shared-channel profile; only a row giving the whole project gives the
    private one, and a declaration of the shared profile (the older Group Agent) is refused there. Without ROOT (a
    caller that wants the declaration line only) the row is the one the declared words name."""
    state = module('startup-state')
    row = state.role_named(role)
    if row is None or row['name'] not in state.DECLARABLE: raise ValueError('--role names no declarable Axis role (Auxiliary, Assistant or Observer)')
    if not surface or not state.SURFACE_NAME.fullmatch(surface): raise ValueError('--surface needs a channel name (letters, digits, . _ -)')
    named = row; base = next(r for r in state.ROLE_TABLE if r['name'] == row['file'])
    shared = next((r for r in state.ROLE_TABLE if r['cls'] == 'session' and r['file'] == base['name'] and r is not base), None)
    if shared is not None and root is not None:
        try: found = state.Admission(str(root)).surfaces().get(surface)
        except Exception: found = None
        private = found is not None and found[1] is None
        if private and named is shared: raise ValueError(f'--role {role} names an Assistant on a shared channel, but the row for {surface} gives the whole project')
        row = base if private else shared
    # The documented form (Practices/Channels.md); the older Group Agent word stays as the User wrote it.
    word = 'Auxiliary' if row['name'] == 'Auxiliary' else 'Group Agent' if named is shared else base['title']
    return row, f"Axis role: {word}; surface: {surface}"


def child_command(agent, command, row, line, root=None, surface=None):
    """The agent command line for a declared child: Claude carries the declaration and the role's guidance through a
    system-prompt file, plus its tool limits. No change for an undeclared session (row is None) or a non-Claude
    agent: Codex has no documented one-shot equivalent to `--append-system-prompt-file` (checked in `codex --help`
    and `codex exec --help`, 0.166.0), so it keeps the standing-configuration route below, unchanged. Without a
    project root and surface (a caller that still wants the declaration line only, not a launched session) this
    keeps the plain `--append-system-prompt` form."""
    if row is None or agent != 'claude': return command
    if root is None or surface is None: extra = ['--append-system-prompt', line]
    else: extra = ['--append-system-prompt-file', str(system_prompt_file(root, row, surface, line))]
    deny = CLAUDE_DENY.get(row['name'])
    if deny: extra += ['--disallowedTools', ','.join(deny)]
    if row['serves'] != 'User': extra += ['--tools', ','.join(offered_tools(row))] + NO_MCP
    return command + extra  # after the native authentication selector the launcher verifies


def child_env(env, root, row, surface):
    """The declared child's environment: AXIS_ROLE and AXIS_SURFACE for the helpers and the hook, and for a role serving
    other people (an Assistant on a shared channel or an Observer) AXIS_READ_SCOPE, the read scope its surface row names at launch ('' when
    the table has no such row). The admission helper refuses a pin that differs from the row, and the hook allows a read
    only inside both the pin and the live row, so a widened row waits for the next launch and a narrowed one applies at
    once. The pin stays in the session's environment, never in a file another role can read. A role serving the User
    carries no pin."""
    env['AXIS_ROLE'], env['AXIS_SURFACE'] = row['name'], surface
    env.pop('AXIS_READ_SCOPE', None)
    if row['serves'] != 'User':
        try: found = module('startup-state').Admission(str(root)).surfaces().get(surface)
        except Exception: found = None
        env['AXIS_READ_SCOPE'] = ', '.join(found[1]) if found and found[0]['name'] == row['name'] and found[1] else ''
    return env


def discover(roots):
    found = set()
    for root in roots:
        p = Path(root).expanduser()
        if not p.is_dir() or p.is_symlink(): continue
        for child in [p, *sorted(p.iterdir())]:
            if child.is_dir() and not child.is_symlink() and axis_project(child): found.add(str(child.resolve()))
    return sorted(found)


SUPERVISION = ('--source-root', '--session', '--authority', '--execute', '--explicit-start', '--operation', '--access-evidence')
# One line per form a User may run. Printed for no arguments, `help`, `--help` or `-h`; printing it starts nothing.
HELP = """axis - optional terminal add-on for Axis Workflow. Python 3 is needed; the session forms also need tmux.

  axis . [--agent codex|claude|none]        open or reattach the terminal session of the current folder
  axis PROJECT [--agent codex|claude|none]  the same for the Axis project folder PROJECT
  axis PROJECT --detach                     create or keep that session without attaching to it
  axis PROJECT --role ROLE --surface NAME   start a session in a declared role, which is never Main
  axis start [PROJECT]                      open a fresh session; refused beside a live Main
  axis retire [PROJECT]                     end the live Main after you type RETIRE
  axis ls                                   list the open Axis terminal sessions
  axis projects [FOLDER ...]                list the Axis projects in those folders
  axis help                                 print this text; so do --help, -h and no arguments

`start` and `retire` use the current folder when PROJECT is omitted. --agent defaults to codex.
--effort VALUE passes the reported effort through to startup.
--access subscription|api-key|either and --allow-api choose the model access for one launch.
--wait SECONDS (with --detach) sends the first message, so Axis starts, and waits for the new session's ID.
ROLE is Auxiliary, Assistant or Observer; the channel needs its row, which makes an Assistant private or shared.
Without this utility, end a Main from its project folder: python3 _Axis/Resources/axis-roles.py retire
"""


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ('help', '--help', '-h'):
        print(HELP, end=''); return 0
    if argv and argv[0] == 'retire':
        return module('axis-roles').main(argv)
    if argv and argv[0] == 'start' and not any(a.split('=')[0] in SUPERVISION for a in argv[1:]):
        # User mode: a fresh session in a project without a live Main. Agents start children through ^^start.
        rest = argv[1:]
        if any(a in ('--help', '-h') for a in rest):
            print(HELP, end=''); return 0
        roles = module('axis-roles')
        if roles.agent_shell():
            print('axis: an agent starts a child project only through ^^start, which passes --source-root, --session and --authority', file=sys.stderr); return 2
        if any(a.split('=')[0] in ('--role', '--surface') for a in rest):
            print('axis: start opens a Main session; start a declared role with `axis [project] --role ROLE --surface NAME`', file=sys.stderr); return 2
        valued = {'--agent', '--access', '--effort'}
        target = next((x for i, x in enumerate(rest) if not x.startswith('-') and not (i and rest[i - 1] in valued)), '.')
        try: roles.start(argparse.Namespace(project=target), lambda root, args: None)
        except roles.RoleActionError as exc:
            print('axis: ' + str(exc), file=sys.stderr); return 2
        # A fresh session: never reattach a terminal session an earlier run left open for this project.
        tmux = shutil.which('tmux')
        if tmux and subprocess.run([tmux, 'has-session', '-t', '=' + name(project(target))], capture_output=True).returncode == 0:
            print('axis: a terminal session for this project is still open; attach with `axis ' + shlex.quote(target) + '`, or close it first, then run `axis start` again', file=sys.stderr); return 2
        return main(rest or ['.'])
    if argv and argv[0] in {'probe', 'status', 'start'}:
        # Supervised startup accepts the same report as an interactive launch. The adapter
        # inherits it through its host environment, including when invoked directly.
        report = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
        report.add_argument('--effort', action='append')
        provided, rest = report.parse_known_args(argv)
        # 3.37 (Main's decision on CHKADM 6): the supervised route gets the launcher's clean environment too, so the
        # session it starts inherits no agent-host or Axis session variable of whoever ran it.
        env = clean_env(os.environ)
        # The effort report: --effort, else AXIS_EFFORT from a terminal; in an agent's shell AXIS_EFFORT is that agent's
        # own report, not the started session's (Main's decision on B2 3), so the new session reports its own.
        effort = launch_effort(provided.effort)
        if effort is not None:
            env['AXIS_EFFORT'] = effort
        return subprocess.call([sys.executable, str(Path(__file__).with_name('session-adapters.py')), *rest], env=env)
    parser = argparse.ArgumentParser(prog='axis', add_help=False)
    parser.add_argument('-h', '--help', action='store_true')
    parser.add_argument('target', nargs='?', default='.')
    parser.add_argument('roots', nargs='*')
    parser.add_argument('--agent', default='codex', choices=('codex', 'claude', 'none'))
    parser.add_argument('--effort', action='append', help='effort reported by the host for this start')
    parser.add_argument('--access', choices=('subscription', 'api-key', 'either'))
    parser.add_argument('--allow-api', action='store_true', help='authorize paid API use for this interactive session; provider billing controls remain external')
    parser.add_argument('--detach', action='store_true')
    parser.add_argument('--wait', type=int, metavar='SECONDS', help='with --detach: send the first message and wait for the new session\'s Marker')
    parser.add_argument('--role', help='start a declared session in this role (Auxiliary, Assistant or Observer)')
    parser.add_argument('--surface', help='the channel name the role is declared for; it needs a row in the channel table')
    parser.add_argument('--run-child', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--first-message', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    args.effort = launch_effort(args.effort)
    if args.help:
        print(HELP, end=''); return 0
    try:
        if args.wait is not None and not (args.detach and 1 <= args.wait <= 3600):
            raise ValueError('--wait needs --detach and a number of seconds from 1 to 3600')
        if args.target == 'projects':
            print('\n'.join(discover(args.roots or os.environ.get('AXIS_PROJECT_ROOTS', str(Path.cwd())).split(os.pathsep))))
            return 0
        tmux = shutil.which('tmux')
        if args.target == 'ls':
            if not tmux: raise ValueError('tmux is unavailable; open the project in your agent normally')
            result = subprocess.run([tmux, 'list-sessions', '-F', '#{session_name}\t#{session_path}'], text=True, capture_output=True)
            print('\n'.join(line for line in result.stdout.splitlines() if line.startswith('axis-')))
            return 0
        if args.roots: raise ValueError('one project path is required')
        root = project(args.target)
        row = line = None
        if args.role or args.surface:
            row, line = declaration(args.role, args.surface, root)
            # The row first: without one the profile below is only the fail-closed shared one.
            if not args.run_child: channel_row(root, args.surface)
            article = row.get('article', 'a')
            if row['serves'] != 'User' and args.agent == 'claude' and not hook_installed(root):
                raise ValueError(f"{article} {row['title']} on Claude Code needs the guardrails hook to hold its read scope; run ^install guardrails in a Main session first")
            if row['serves'] != 'User' and args.agent != 'claude':
                print(f"axis: on {args.agent} {article} {row['title']}'s read scope and tool limits hold only through its role file", file=sys.stderr)
        if args.run_child:
            os.chdir(root)
            base = clean_env(os.environ)
            if args.agent == 'none': os.execve('/bin/sh', ['/bin/sh'], base)
            executable = shutil.which(args.agent)
            if not executable: raise ValueError('selected agent executable is unavailable')
            access = module('model-access')
            command, env, _ = access.prepare(root, args.agent, [executable], mode=args.access, paid_authorized=args.allow_api, environ=base)
            if args.effort is not None:
                env['AXIS_EFFORT'] = args.effort
            if row is not None:
                child_env(env, root, row, args.surface)
                command = child_command(args.agent, command, row, line, root, args.surface)
                if args.agent != 'claude': print(f'axis: put the line "{line}" in this agent\'s standing configuration; the launcher sets AXIS_ROLE for the helpers', file=sys.stderr)
            verified = access.verify_cli(args.agent,command,env,str(root),allow_interactive_choice=True)
            if verified == 'interactive-approval-required':
                env['AXIS_MODEL_ACCESS'] = 'unverified'
                print('axis: approve the API key in Claude before sending a prompt; Axis will report access as unverified until the choice is confirmed.',file=sys.stderr)
            if args.first_message: command = with_first_message(args.agent, command)
            os.execve(executable, command, env)
        if not tmux: raise ValueError('tmux is unavailable; open the project in your agent normally, or opt in through ^install axis')
        # Credentials are read by the fresh child, never placed in tmux arguments/server settings.
        child = [sys.executable, str(Path(__file__).resolve()), str(root), '--agent', args.agent, '--run-child']
        # tmux may already be running with a different environment. Carry this launch's report.
        child += ['--effort=' + (args.effort if args.effort is not None else 'unknown')]
        if row is not None: child += ['--role', row['name'], '--surface', args.surface]
        if args.access: child += ['--access', args.access]
        if args.allow_api: child += ['--allow-api']
        if args.wait is not None and args.agent != 'none': child += ['--first-message']
        session = name(root, row and row['name'], args.surface)
        if args.detach:
            # new-session -A attaches an existing session even with -d. A
            # detached reopen must never require a terminal or create a pane.
            # A tmux server this call starts inherits this environment, so it gets the clean one too.
            env = clean_env(os.environ)
            title = (row['title'] + ' on channel ' + args.surface) if row is not None else 'project session'
            attach = 'attach with: tmux attach -t =' + session
            exists = [tmux, 'has-session', '-t', '=' + session]
            if subprocess.run(exists, capture_output=True, env=env).returncode == 0:
                # Never type into a session that already runs: someone may be using it.
                print(f'axis: {title}: terminal session {session} is already running; {attach}; if Axis has not started there, it starts at the first message')
                if args.wait is None: return 0
                found = marker_session(root, markers(root), args.surface if row is not None else None)
                print(f'axis: {title}: ' + (f'newest Session ID {found}' if found else 'no Marker for it yet; nothing was sent'))
                return 0 if found else 4
            before = markers(root)
            # With --wait, the pane stays after its program ends until the wait has read why (remain-on-exit).
            hold = [';', 'set-option', '-w', '-t', '=' + session + ':', 'remain-on-exit', 'on'] if args.wait is not None else []
            created = subprocess.run([tmux, 'new-session', '-d', '-s', session, '-c', str(root), shlex.join(child), *hold], capture_output=True, env=env)
            if created.returncode != 0:
                # Another launcher may have created the same session concurrently.
                if subprocess.run(exists, capture_output=True, env=env).returncode == 0:
                    print(f'axis: {title}: terminal session {session} is already running; {attach}; if Axis has not started there, it starts at the first message')
                    return 0
                sys.stderr.buffer.write(created.stderr)
                return created.returncode
            if args.wait is None or args.agent == 'none':
                print(f'axis: {title}: created terminal session {session}; {attach}; Axis starts at the first message you send there')
                return 0
            print(f'axis: {title}: created terminal session {session}; {attach}; first message sent, Axis is starting')
            if row is not None and row['created_by'] == 'none':
                print(f'axis: an {row["title"]} writes no Marker; attach to see it'); return 0
            return wait_for_marker(tmux, session, root, before, args.surface if row is not None else None, args.wait, env, title)
        # A tmux server this call starts inherits this environment, so it gets the clean one too (CHKADM D5-3).
        return subprocess.call([tmux, 'new-session', '-A', '-s', session, '-c', str(root), shlex.join(child)], env=clean_env(os.environ))
    except (OSError, ValueError) as exc:
        print('axis: ' + str(exc), file=sys.stderr); return 2


if __name__ == '__main__': raise SystemExit(main())
