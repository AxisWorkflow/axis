#!/usr/bin/env python3
"""The update step of release 3.37 for existing projects: Git becomes push-only.

From 3.37 no Axis command fetches into a project and nothing checks a remote at start-up. The installed files already
stop every receive; this step does the rest, at the start that adopts an update from a release before 3.37 (and, with
`--from 3.36`, at a later start while a writable Settings file still reads `on` or `auto`):

  python3 -B _Axis/Resources/push-only-migrate.py --root . migrate --from {the version the update came from}

1. The Remote Freshness Setting becomes inert: a value `on` or `auto` is rewritten to `off`, in place, and nothing
   else in the Settings file changes. A missing Setting, or `off`, is left alone; so is a read-only Settings file
   (`read-only`, named in the notice).
2. A configured remote stays as it is, as the target of pushes. Its names are read from the local Git configuration;
   nothing contacts it, and no URL is read or printed.
3. It prints one JSON line. `notice` is the one line to give the owner, or null when there is nothing to tell.

An update from 3.37 or later is `not-applicable` and changes nothing. A repeated run changes nothing more (the value is
already `off`), so an interrupted start can run it again. It never fails a start: an unreadable Settings file or an
unusable Git is reported in the result, exit 0. Exit 2 means a usage error only."""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
FIRST = (3, 37)
HEADING = '### Remote Freshness'

# BEGIN GENERATED: project-files
PROJECT_FILES=('PROJECT.md','PLAN.md','INITIATIVES.md','TASKS.md','GUIDANCE.md','SETTINGS.md','MINDSET.md','DIRECTIVES.md')
def project_file(root,name):
    """Path of project file NAME: in _Instructions/ once moved; before, in _Config/ or _Axis/, where GUIDANCE.md was
    INSTRUCTIONS.md. Newest place first; two differing copies are an error, never a choice."""
    import pathlib
    if name not in PROJECT_FILES:raise ValueError('not a project file: '+str(name))
    old='INSTRUCTIONS.md' if name=='GUIDANCE.md' else name;base=pathlib.Path(root)
    places=[base/'_Instructions'/name,base/'_Config'/old,base/'_Axis'/old];found=[p for p in places if p.is_file()]
    for p in found[1:]:
        if p.read_bytes()!=found[0].read_bytes():raise ValueError('project file differs between '+found[0].relative_to(base).as_posix()+' and '+p.relative_to(base).as_posix()+': '+name)
    return found[0] if found else places[0]
def project_name(root,name):
    """Project-relative name of project file NAME, by the same rule: `_Instructions/NAME`, else its earlier place."""
    import pathlib
    return project_file(root,name).relative_to(pathlib.Path(root)).as_posix()
# END GENERATED: project-files
VALUE = re.compile(r'^\*\*Value:\*\*[ \t]*(\S+)[ \t]*$')


def version(text):
    """(major, minor) for MAJOR.MINOR; date-style versions (YY.MM.DD[-N]) sort before 1.00; None when malformed."""
    m = re.fullmatch(r'(\d+)\.(\d{2})', text or '')
    if m: return (int(m[1]), int(m[2]))
    if re.fullmatch(r'\d{2}\.\d{2}\.\d{2}(-\d+)?', text or ''): return (0, 0)
    return None


def rewrite_setting(root):
    """(result, previous value, Settings path): result is 'rewritten', 'off' (any other value, kept),
    'read-only' (on or auto in a file not writable, kept), 'absent' or 'unreadable'. The Settings file is found by the project-files rule; two differing copies are unreadable."""
    try: p = project_file(root, 'SETTINGS.md')
    except (ValueError, OSError): return 'unreadable', None, None
    name = p.relative_to(root).as_posix()
    if not os.path.lexists(p): return 'absent', None, None
    if p.is_symlink() or not p.is_file(): return 'unreadable', None, name
    try:
        raw = p.read_bytes(); text = raw.decode('utf-8')
    except (OSError, UnicodeError):
        return 'unreadable', None, name
    lines = text.splitlines(keepends=True)
    start = next((i for i, l in enumerate(lines) if l.rstrip('\r\n').rstrip() == HEADING), None)
    if start is None: return 'absent', None, name
    for i in range(start + 1, len(lines)):
        bare = lines[i].rstrip('\r\n')
        if bare.startswith('### ') or bare.startswith('## ') or bare.startswith('# '): break
        m = VALUE.match(bare)
        if not m: continue
        if m[1] not in ('on', 'auto'): return 'off', m[1], name
        # A Settings file the owner made read-only is left alone and reported (Main's decision on CHKUPD 2).
        if not os.access(p, os.W_OK): return 'read-only', m[1], name
        ending = lines[i][len(bare):]
        lines[i] = '**Value:** off' + ending
        data = ''.join(lines).encode('utf-8')
        try:
            mode = p.stat().st_mode & 0o7777
            fd, tmp = tempfile.mkstemp(prefix='.SETTINGS.', suffix='.tmp', dir=str(p.parent))
            try:
                with os.fdopen(fd, 'wb') as f:
                    f.write(data); f.flush(); os.fsync(f.fileno())
                os.chmod(tmp, mode)
                if p.read_bytes() != raw: raise OSError('Settings changed while being rewritten')
                os.replace(tmp, p)
            finally:
                if os.path.exists(tmp): os.unlink(tmp)
            if p.read_bytes() != data: raise OSError('Settings read back differs')
        except OSError:
            return 'unreadable', None, name
        return 'rewritten', m[1], name
    return 'absent', None, name


def remotes(root):
    """Names of the configured remotes of the project's own repository, from local configuration only; None when Git
    or the repository cannot be read. Never a URL, never a network call."""
    git = shutil.which('git')
    if not git or not os.path.lexists(root / '.git'): return [] if git else None
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0')
    try:
        top = subprocess.run([git, '-C', str(root), 'rev-parse', '--show-toplevel'], env=env, capture_output=True, text=True, timeout=10)
        if top.returncode or Path(top.stdout.strip()).resolve() != root.resolve(): return []
        r = subprocess.run([git, '-C', str(root), 'remote'], env=env, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode: return None
    return sorted({n.strip() for n in r.stdout.splitlines() if n.strip()})


def notice(setting, previous, names):
    move = 'To move this project to another computer, run ^shutdown and copy its folder.'
    kept = (f'Your Settings file is read-only, so its Remote Freshness setting ({previous}) was left as it is; '
            'it has no effect, and you can set it to off yourself.')
    if names:
        named = ', '.join(names)
        text = (f'Axis no longer takes in work from your Git remote ({named}); it still pushes your saved history there, one way. '
                f'{move} If another copy of this project pushes there too, Axis now stops and asks which copy is the live one.')
        if setting == 'rewritten': text += f' Your Remote Freshness setting ({previous}) is now off and has no effect.'
        if setting == 'read-only': text += ' ' + kept
        return text
    if setting == 'rewritten':
        return f'Axis no longer checks a Git remote at start-up: your Remote Freshness setting ({previous}) is now off and has no effect. {move}'
    if setting == 'read-only':
        return f'Axis no longer checks a Git remote at start-up. {kept} {move}'
    return None


def migrate(root, from_version):
    v = version(from_version)
    if v is None: raise SystemExit(f'push-only-migrate: not a version: {from_version}')
    if v >= FIRST:
        return {'status': 'not-applicable', 'from': from_version, 'setting': None, 'previous': None, 'settings': None,
                'remotes': None, 'notice': None}
    setting, previous, name = rewrite_setting(root)
    names = remotes(root)
    return {'status': 'migrated', 'from': from_version, 'setting': setting, 'previous': previous, 'settings': name,
            'remotes': names, 'notice': notice(setting, previous, names or [])}


def main(argv=None):
    ap = argparse.ArgumentParser(description='Release 3.37 update step: Git becomes push-only.', allow_abbrev=False)
    ap.add_argument('--root', required=True)
    sub = ap.add_subparsers(dest='action', required=True)
    m = sub.add_parser('migrate', allow_abbrev=False); m.add_argument('--from', dest='from_version', required=True)
    a = ap.parse_args(argv)
    if version(a.from_version) is None: ap.error(f'not a version: {a.from_version}')
    root = Path(a.root).resolve()
    if not root.is_dir(): raise SystemExit('push-only-migrate: no such project folder')
    print(json.dumps(migrate(root, a.from_version), sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
