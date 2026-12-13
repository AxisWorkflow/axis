#!/usr/bin/env python3
"""Move older archive layouts into the one archive folder ([Settings > Archive Location]).

Runs at the first start after an update and whenever an older layout remains: boot.py lists it as a pending item,
and ^fix and ^archive run it too. It asks nothing and never stops the start or the update. It can run again at any
time: a file that cannot move stays where it is and is reported, and the next run continues.

    pending(root) -> str | None    one-line reason while an older layout remains (stat checks only)
    older_copy(root, name) -> bool  whether a file of that name may sit in an older layout (identity checks)
    python3 _Axis/Resources/archive-migrate.py --root . run [--session {Session ID}]
    python3 _Axis/Resources/archive-migrate.py --root . status

Older layouts: each family's Archive/ folder and _Memos/Archive/; _Axis/Archive/{Family}/; the files of cold-storage
cards (_Axis/ColdStorage/); an older external Archive Location in its old layout ({folder}/{Family}/x); and the
leftovers of the old machinery (the exceptions file, round lists, keep-list, lock, binding Flag, catalogues, the
old Settings and their .gitignore lines).
"""
import argparse
import datetime as dt
import errno
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

ID = re.compile(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z')
RECORD_NAME = re.compile(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z(?:\.md| - [^/]*\.md)\Z')
# The record families of archive.py.
FAMILIES = ('Tasks', 'Ideas', 'Notes', 'Logs', 'Snapshots', 'CX', 'Audit', 'Reviews', 'Status', 'Supervision',
            'Followups', 'Reminders', 'Messages', 'Teams', 'Jobs', 'Schedules')
OLD_FOLDERS = tuple('_Axis/' + f for f in FAMILIES) + ('_Memos',)
SETTINGS_PLACES = ('_Instructions/SETTINGS.md', '_Config/SETTINGS.md', '_Axis/SETTINGS.md')
OLD_SETTINGS = ('Cold Storage Location', 'Archive in Git')
DEFAULT = '_Archive'
BINDING = '_Axis/Flags/cold-storage-location'
LOCK = '_Axis/Archive-Operation.lock'
LEFTOVERS = ('_Axis/EXCEPTIONS.md', '_Axis/Archive-Holds.json')
JUNK = ('.gitkeep', '.DS_Store')
LOCK_LIVE_SECONDS = 60
SECTION = ('### Archive Location\n\n'
           '**Description:** The archive folder: where `^archive` moves finished records, at the same path as in the '
           'project. A full path, a path beginning `~/`, or a folder directly inside the project folder. Axis never creates a folder '
           'outside the project; when it is not reachable on this computer, nothing moves and readers use the project '
           'alone. `^archive` sets it up.\n\n'
           '**Range:** `_Archive` or an existing folder path\n\n'
           '**Value:** {value}\n\n')
ARCHIVING_FIRST = 'How soon finished records move to the archive folder ([Settings > Archive Location]).'
IGNORED_FOLDER = re.compile(r'/?(?:_Axis/Archive|_Axis/\*\*/Archive|(?:_Axis/[^/\s]+|_Memos)/Archive)(?:/.*)?')
IGNORE_COMMENT = '# The archive folder inside the project stays out of Git, as the older archive folders did.'
IGNORE_LINE = re.compile(r'!?/?(?:_Axis/Archive(?:/.*)?|_Axis/\*\*/Archive(?:/.*)?|(?:_Axis/[^/\s]+|_Memos)/Archive(?:/.*)?'
                         r'|_Axis/ColdStorage(?:/.*)?|_Axis/Flags/cold-storage-location|_Axis/archive-moves-\S*'
                         r'|_Axis/Archive-Holds\.json|_Axis/Archive-Operation\.lock/?)')


# ---- Reading ---------------------------------------------------------------------------------------

def _entries(folder):
    try:
        with os.scandir(folder) as it:
            return [e.name for e in it]
    except OSError:
        return []


def _holds_file(folder):
    return any(n not in JUNK for n in _entries(folder))


def _lf(text):
    """Universal newlines: CRLF and CR read as LF, as archive.py and startup-state.py read Settings."""
    return text.replace('\r\n', '\n').replace('\r', '\n')


def _read(path, limit=1 << 20):
    try:
        with open(path, 'rb') as f:
            return _lf(f.read(limit).decode('utf-8', 'replace'))
    except OSError:
        return None


def _fold(text):
    return unicodedata.normalize('NFC', text).casefold()


def _settings_path(root):
    """The SETTINGS.md in use: _Instructions/ once the project files moved, before that _Config/ or _Axis/."""
    found = [Path(root) / p for p in SETTINGS_PLACES if (Path(root) / p).is_file()]
    return found[0] if found else None


def _sections(text, name):
    return list(re.finditer(r'^### ' + re.escape(name) + r'[ \t]*\n.*?(?=^### |^## |\Z)', text, re.M | re.S))


def _section(text, name):
    found = _sections(text, name)
    return found[0] if found else None


def _setting(text, name):
    """(value, ambiguous) of one Setting: value '' when empty and None when absent; ambiguous when the Setting is written
    more than once or has several Value lines, which archive.py and startup-state.py never read as a value."""
    found = _sections(text or '', name)
    if not found:
        return None, False
    values = re.findall(r'^\*\*Value:\*\*[ \t]*([^\n]*)$', found[0].group(0), re.M)
    if len(found) > 1 or len(values) > 1:
        return None, True
    return (values[0].strip().strip('`').strip() if values else ''), False


def _value(text, name):
    return _setting(text, name)[0]


def _old_default(root, value):
    """True when an Archive Location value names the older in-project folder _Axis/Archive/ in any spelling: another
    letter case or Unicode form, or another path to the same folder."""
    v = value.strip()
    while v.startswith('./'):
        v = v[2:]
    if '\\' in v or '..' in v.split('/'):
        return False
    if _fold(v.rstrip('/')) == _fold('_Axis/Archive'):
        return True
    try:
        p, old = _expand(root, v), Path(os.path.abspath(root)) / '_Axis/Archive'
        if os.path.exists(p) and os.path.exists(old) and not os.path.islink(old):
            return os.path.samefile(p, old)
        return _fold(str(p).rstrip('/')) == _fold(str(old))
    except (OSError, ValueError):
        return False


def _ignore_lines(text):
    """Indexes of the archive lines of .gitignore: each archive pattern and the comment lines directly above it."""
    lines = text.split('\n')
    drop = set()
    for i, line in enumerate(lines):
        if line.strip() and not line.lstrip().startswith('#') and IGNORE_LINE.fullmatch(line.strip()):
            drop.add(i)
            j = i - 1
            while j >= 0 and (j in drop or lines[j].lstrip().startswith('#')):
                if j not in drop and not re.search(r'archive|cold', lines[j], re.I):
                    break
                drop.add(j)
                j -= 1
    return drop


def _archive_pattern(line):
    """Whether one .gitignore line ignores a folder named Archive: an older archive folder, or a generic line such as
    **/Archive/ or Archive/."""
    line = line.strip()
    if not line or line.startswith(('#', '!')):
        return False
    if IGNORED_FOLDER.fullmatch(line):
        return True
    while line.endswith(('/**', '/*', '/')):
        line = line[:-3] if line.endswith('/**') else line[:-2] if line.endswith('/*') else line[:-1]
    return line.rsplit('/', 1)[-1] == 'Archive'


def _git_ignored(root, rels):
    """True when the project's own Git ignore rules (global excludes left out) ignore any of rels, False when they ignore
    none, None without Git or outside a Git work tree. Read-only."""
    if not rels:
        return False
    try:
        q = subprocess.run(['git', '-c', 'core.excludesFile=' + os.devnull, '-C', str(root), 'check-ignore', '-q', '--no-index',
                            '--', *rels], capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return {0: True, 1: False}.get(q.returncode)


def _older_folders(root):
    """The older archive folders that exist, as project paths."""
    root = Path(root)
    return [rel for rel in ['_Axis/Archive'] + [top + '/Archive' for top in OLD_FOLDERS] if os.path.lexists(root / rel)]


def _kept_out(root, text, gitignore):
    """True when the project kept its archives out of Git: Archive in Git is false, .gitignore has a line ignoring a
    folder named Archive, or Git ignores an older archive folder that still exists."""
    for m in _sections(text or '', 'Archive in Git'):
        if any(v.strip().strip('`').strip().lower() == 'false' for v in re.findall(r'^\*\*Value:\*\*[ \t]*([^\n]*)$', m.group(0), re.M)):
            return True
    if any(_archive_pattern(line) for line in (gitignore or '').split('\n')):
        return True
    return bool(_git_ignored(root, [rel + '/' for rel in _older_folders(root)]))


def pending(root):
    """One-line reason while an older archive layout remains, else None. Stat checks only; never raises."""
    try:
        root = Path(root)
        axis = root / '_Axis'
        if _holds_file(axis / 'Archive'):
            return 'files remain in _Axis/Archive/'
        for folder in OLD_FOLDERS:
            if _holds_file(root / folder / 'Archive'):
                return 'files remain in ' + folder + '/Archive/'
        for rel, why in (('_Axis/ColdStorage', 'cold-storage cards remain'), (BINDING, 'the cold-storage binding remains'),
                         ('_Axis/EXCEPTIONS.md', 'the exceptions file remains'), ('_Axis/Archive-Holds.json', 'the keep-list remains'),
                         (LOCK, 'the old archive lock remains')):
            if os.path.lexists(root / rel):
                return why
        if any(n.startswith('archive-moves-') and n.endswith('.json') for n in _entries(axis)):
            return 'archive round lists remain'
        path = _settings_path(root)
        text = _read(path) if path else None
        if text:
            for name in OLD_SETTINGS:
                if _section(text, name):
                    return 'the Setting ' + name + ' remains'
            value = _value(text, 'Archive Location')
            if value and _old_default(root, value):
                return 'Archive Location still names _Axis/Archive/'
        text = _read(root / '.gitignore')
        if text and _ignore_lines(text):
            return '.gitignore still has archive lines'
    except Exception:
        return None
    return None


def older_copy(root, name):
    """True when a file called NAME may sit in an older archive layout: an Archive/ folder, _Axis/Archive/, a
    cold-storage card, or an older external Archive Location (also True when that folder is not reachable)."""
    root = Path(root)
    try:
        if any(os.path.lexists(root / top / 'Archive' / name) for top in OLD_FOLDERS):
            return True
        old = root / '_Axis/Archive'
        if old.is_dir() and any(os.path.lexists(d / name) for d in old.iterdir() if d.is_dir() and not d.is_symlink()):
            return True
        stem = name[:-3] if name.endswith('.md') else name
        cards = root / '_Axis/ColdStorage'
        if cards.is_dir() and any(stem in (_read(c) or '') for c in cards.glob('*.md')):
            return True
        path = _settings_path(root)
        text = (_read(path) if path else '') or ''
        if any(_section(text, n) for n in OLD_SETTINGS):
            c = choose(root, text, _archive_module())
            folder = c['folder']
            if c['source'] == 'setting' and (folder is None or not folder.is_dir() or any(os.path.lexists(folder / f / name) for f in FAMILIES)):
                return True
        return False
    except Exception:
        return True


# ---- Waiting ---------------------------------------------------------------------------------------

def _update_waiting(root):
    """True while _Axis/Updates/ holds a transaction that is not closed (the rule of startup-state.py)."""
    folder = Path(root) / '_Axis/Updates'
    if not os.path.lexists(folder):
        return False
    try:
        entries = list(folder.iterdir())
    except OSError:
        return True
    for entry in entries:
        if entry.name in ('.gitkeep', 'operation.lck', '.DS_Store') and entry.is_file() and not entry.is_symlink():
            continue
        if entry.is_symlink() or not entry.is_dir():
            return True
        if (entry / 'completed.json').exists():
            continue
        view = Path(root) / '_Temp' / ('Update-' + entry.name) if (entry / 'recovery.json').exists() else entry
        names = set(_entries(view))
        if 'consumed.json' in names or {'rollback.json', 'released.json'} <= names:
            continue
        return True
    return False


def waiting(root):
    """A one-line reason to leave everything as it is for now, else None."""
    root = Path(root)
    if _update_waiting(root):
        return 'an update is not finished'
    if os.path.lexists(root / '_Axis/Flags/merge-pending'):
        return 'a merge is not finished'
    if os.path.lexists(root / '_Axis/Flags/rebase-pending'):
        return 'a rebase is not finished'
    flag = _read(root / '_Axis/Flags/config-move', 4096)
    if flag and flag.split('\n', 1)[0].strip() == 'moving':
        return 'the move of the project files is not finished'
    lock = root / LOCK
    try:
        if lock.is_dir() and time.time() - lock.stat().st_mtime < LOCK_LIVE_SECONDS:
            return 'an archive operation is running'
    except OSError:
        pass
    try:
        places = [root / p for p in SETTINGS_PLACES if (root / p).is_file()]
        if len({p.read_bytes() for p in places}) > 1:
            return 'SETTINGS.md differs between its places'
    except OSError:
        return 'SETTINGS.md cannot be read'
    try:
        # A binding that exists but cannot be read is not "no binding": the owner's bound folder would be lost to a
        # passing permission problem. One that can be read and is not valid stays "not valid" (see _binding).
        if os.path.isfile(root / BINDING):
            with open(root / BINDING, 'rb') as f:
                f.read(1)
    except PermissionError:
        return 'the cold-storage binding cannot be read'
    except OSError:
        pass
    return None


# ---- The archive folder ----------------------------------------------------------------------------

def _binding(root):
    """The bound cold-storage folder (Path), or None when there is no valid binding."""
    text = _read(Path(root) / BINDING, 65536)
    try:
        value = json.loads(text) if text else None
    except ValueError:
        return None
    path = value.get('path') if isinstance(value, dict) else None
    return Path(os.path.expanduser(path)) if isinstance(path, str) and path.strip() else None


def _display(path):
    """A folder as written into the Setting: ~/... when under the home folder."""
    home = Path(os.path.expanduser('~'))
    try:
        rel = Path(path).relative_to(home)
        return '~/' + rel.as_posix() if str(home) not in ('', '/') else str(path)
    except ValueError:
        return str(path)


def _expand(root, value):
    value = value.strip()
    if value.startswith('~'):
        return Path(os.path.abspath(os.path.expanduser(value)))
    p = Path(value)
    return Path(os.path.abspath(p if p.is_absolute() else Path(root) / value))


def _verdict(archive, root, value):
    """archive.py's own rules for VALUE as the Archive Location, judged as archive.py will judge it once it is the
    Setting: (folder, '', True) when files can move there now; (folder, reason, True) for a folder outside the project
    that is not reachable on this computer; (None, reason, False) when archive.py refuses the value (a .. or backslash,
    the project folder or a folder holding it, a record or protected folder, a folder nested inside another folder of
    the project, a file). The migration never moves a file where the lookup would not read it."""
    root = Path(os.path.abspath(root))
    saved = archive.location
    archive.location = lambda _root: value  # this private copy of archive.py judges VALUE as the Setting
    try:
        inside = archive.archive_inside(root)
        if inside is not None and archive._protected(inside):
            return None, 'Archive Location ' + value + ' is inside a record or protected folder', False
        base, why = archive._usable(root)
        if base is not None:
            return base, '', True
        p = Path(os.path.abspath(archive._expand(root, value)))
        if archive._malformed(value) or inside is not None or archive._within(root, p):
            return None, why, False
        return p, 'not reachable on this computer', True
    finally:
        archive.location = saved


def choose(root, text, archive):
    """The folder the migration moves into: a dict with value (the Setting to write), folder (Path, or None when
    refused), source (setting, binding or default), ok (files can move now), why (why not), refused (archive.py refuses
    the value: nothing moves and the Settings stay as they are) and note.

    (a) an Archive Location Setting naming another folder than _Axis/Archive/; (b) else the folder of a valid
    cold-storage binding; (c) else _Archive inside the project. Each is judged by archive.py's rules (_verdict); a
    binding archive.py refuses falls to _Archive.
    """
    value, ambiguous = _setting(text, 'Archive Location')
    if ambiguous:
        return {'value': '', 'folder': None, 'source': 'setting', 'ok': False, 'refused': True, 'note': '',
                'why': 'the Archive Location Setting is written more than once or has several Value lines; fix it by hand'}
    if value and not _old_default(root, value):
        folder, why, valid = _verdict(archive, root, value)
        return {'value': value, 'folder': folder, 'source': 'setting', 'ok': valid and not why, 'why': why, 'refused': not valid, 'note': ''}
    note = ''
    bound = _binding(root)
    if bound is not None:
        shown = _display(bound)
        folder, why, valid = _verdict(archive, root, shown)
        if valid:
            return {'value': shown, 'folder': folder, 'source': 'binding', 'ok': not why, 'why': why, 'refused': False, 'note': ''}
        note = 'The cold-storage folder ' + shown + ' cannot be the archive folder (' + why + '); ' + DEFAULT + ' is used.'
    folder, why, valid = _verdict(archive, root, DEFAULT)
    return {'value': DEFAULT, 'folder': folder, 'source': 'default', 'ok': valid and not why, 'why': why, 'refused': not valid, 'note': note}


def _linked_below(folder, rel):
    """True when a folder on the way from the archive folder to rel is a symbolic link (a move there could land anywhere)."""
    cur = Path(folder)
    for part in rel.split('/')[:-1]:
        cur = cur / part
        if cur.is_symlink():
            return True
        if not cur.exists():
            return False
    return False


# ---- What moves --------------------------------------------------------------------------------------

def _walk(base):
    """Files under base, without following links: (path, relative path, is a link)."""
    out = []
    for folder, dirs, files in os.walk(base):
        here = Path(folder)
        for d in list(dirs):
            if (here / d).is_symlink():
                dirs.remove(d)
                out.append((here / d, (here / d).relative_to(base).as_posix(), True))
        dirs.sort()
        for f in sorted(files):
            p = here / f
            out.append((p, p.relative_to(base).as_posix(), p.is_symlink()))
    return out


def strip_archive(rel):
    """The project path of an older archive path: _Axis/Archive/{Family}/x -> {family folder}/x; an older merge import
    _Axis/Archive/Imports/{transaction}/{Family}/x -> {family folder}/x (no Imports folder; a shorter import path keeps
    its own path); else without its Archive/ folder."""
    parts = rel.split('/')
    if len(parts) >= 4 and parts[0] == '_Axis' and parts[1] == 'Archive' and parts[2] == 'Imports':
        if len(parts) >= 6:
            return ('_Memos' if parts[4] == 'Memos' else '_Axis/' + parts[4]) + '/' + '/'.join(parts[5:])
        return rel
    if len(parts) >= 4 and parts[0] == '_Axis' and parts[1] == 'Archive':
        return ('_Memos' if parts[2] == 'Memos' else '_Axis/' + parts[2]) + '/' + '/'.join(parts[3:])
    for i, part in enumerate(parts[:-1]):
        if part == 'Archive' and i > 0:
            return '/'.join(parts[:i] + parts[i + 1:])
    return rel


def _cards(root):
    """Cold-storage cards: (card path, id, original paths, layout, existing paths); original paths None when unreadable."""
    out = []
    folder = Path(root) / '_Axis/ColdStorage'
    for card in sorted(folder.glob('*.md')) if folder.is_dir() else []:
        text = _read(card) or ''
        blocks = re.findall(r'```axis-cold-storage\n(.*?)\n```', text, re.S)
        try:
            v = json.loads(blocks[0]) if len(blocks) == 1 else None
        except ValueError:
            v = None
        files = v.get('files') if isinstance(v, dict) else None
        if not ID.fullmatch(card.stem) or not isinstance(files, list) or not all(isinstance(f, dict) and _safe(f.get('source')) for f in files):
            out.append((card, card.stem, None, None, None))
            continue
        layout = v.get('layout', 'bundle')
        paths = v.get('existing_paths') if layout == 'legacy' else None
        if layout == 'legacy' and not (isinstance(paths, dict) and all(_safe(paths.get(f['source'])) for f in files)):
            out.append((card, card.stem, None, None, None))
            continue
        out.append((card, card.stem, [f['source'] for f in files], layout, paths))
    return out


def _safe(rel):
    return isinstance(rel, str) and rel and not rel.startswith('/') and '\\' not in rel and '\0' not in rel \
        and all(p not in ('', '.', '..') for p in rel.split('/'))


def _gitignore(root):
    """The text of .gitignore: '' when there is none, None when it cannot be read."""
    path = Path(root) / '.gitignore'
    return '' if not os.path.lexists(path) else _read(path)


def plan(root, archive):
    """Everything this run would do, as data. Reads only. archive: the loaded archive.py, whose rules choose the folder."""
    root = Path(os.path.abspath(root))
    spath = _settings_path(root)
    text = (_read(spath) if spath else '') or ''
    c = choose(root, text, archive)
    value, folder, source, reachable, why = c['value'], c['folder'], c['source'], c['ok'], c['why']
    old_meaning = any(_section(text, n) for n in OLD_SETTINGS)
    moves, left, seen = [], [], set()

    def add(src, dst_rel, kind):
        # One source moves once (a legacy card's folder may also be the older external layout).
        key = os.path.abspath(src)
        if key not in seen:
            seen.add(key)
            moves.append({'src': src, 'dst': dst_rel, 'kind': kind})

    # 1. In-project older archives: {family}/Archive/ and _Memos/Archive/, then _Axis/Archive/.
    for top in OLD_FOLDERS:
        base = root / top / 'Archive'
        if base.is_symlink():
            left.append((top + '/Archive', 'a link; left in place'))
            continue
        if not base.is_dir():
            continue
        for p, rel, link in _walk(base):
            if p.name in JUNK or (rel == 'COLD.md'):
                continue
            if link:
                left.append((top + '/Archive/' + rel, 'a link; left in place'))
                continue
            add(p, top + '/' + rel, 'project')
    base = root / '_Axis/Archive'
    if base.is_symlink():
        left.append(('_Axis/Archive', 'a link; left in place'))
    elif base.is_dir():
        for p, rel, link in _walk(base):
            if p.name in JUNK:
                continue
            if link:
                left.append(('_Axis/Archive/' + rel, 'a link; left in place'))
                continue
            add(p, strip_archive('_Axis/Archive/' + rel) if '/' in rel else '_Axis/Archive/' + rel, 'project')
    # 2. Cold-storage cards: from where the card says to their path in the archive folder.
    bound = _binding(root)
    cold_ok = bound is not None and bound.is_dir()
    cards, cold_waiting = [], 0
    for card, ident, sources, layout, paths in _cards(root):
        if sources is None:
            left.append((card.relative_to(root).as_posix(), 'card unreadable; kept'))
            continue
        items = []
        for s in sources:
            if layout == 'legacy':
                src = bound / paths[s] if bound is not None else None
            else:
                src = bound / 'AxisCold' / ident / s if bound is not None else None
            items.append({'src': src, 'dst': strip_archive(s), 'source': s})
        cards.append({'card': card, 'id': ident, 'items': items, 'layout': layout})
        for item in items:
            if not cold_ok:
                cold_waiting += 0 if folder is not None and (folder / item['dst']).is_file() else 1
            elif item['src'].is_file() or item['src'].is_symlink():
                add(item['src'], item['dst'], 'cold')
    # 3. An older external Archive Location in its old layout: {folder}/{Family}/x -> {folder}/_Axis/{Family}/x.
    old_layout = source == 'setting' and old_meaning and not c['refused']
    if old_layout and reachable and folder.is_dir():
        for family in FAMILIES:
            base = folder / family
            if not base.is_dir() or base.is_symlink():
                continue
            for p, rel, link in _walk(base):
                parts = rel.split('/')
                if link or not (RECORD_NAME.fullmatch(p.name) or any(ID.fullmatch(x) for x in parts[:-1])):
                    continue
                add(p, '_Axis/' + family + '/' + rel, 'old-layout')
    # The owner's choice to keep archives out of Git holds for the in-project _Archive (any spelling of that folder).
    # While .gitignore cannot be read that choice is unknown: nothing moves there and the Settings wait (hold_git).
    inside = archive.in_project(root, folder) if folder is not None else None
    default = bool(inside) and _fold(inside) == _fold(DEFAULT)
    gitignore = _gitignore(root)
    kept_out, hold_git = False, False
    if default and gitignore is None:
        hold_git = True
        if reachable:
            reachable, why = False, '.gitignore cannot be read; held so that archives kept out of Git stay out'
    elif default:
        kept_out = _kept_out(root, text, gitignore)
    return {'root': root, 'settings': spath, 'text': text, 'value': value, 'folder': folder, 'source': source, 'kept_out': kept_out,
            'inside': inside, 'hold_git': hold_git, 'refused': c['refused'], 'notes': [c['note']] if c['note'] else [],
            'reachable': reachable, 'why': why, 'old_layout': old_layout, 'moves': moves, 'left': left, 'cards': cards,
            'bound': bound, 'cold_ok': cold_ok, 'cold_waiting': cold_waiting}


# ---- Doing -------------------------------------------------------------------------------------------

def _archive_module():
    spec = importlib.util.spec_from_file_location('axis_archive', Path(__file__).with_name('archive.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _same(a, b):
    try:
        if a.stat().st_size != b.stat().st_size:
            return False
        with open(a, 'rb') as x, open(b, 'rb') as y:
            while True:
                p, q = x.read(1 << 20), y.read(1 << 20)
                if p != q:
                    return False
                if not p:
                    return True
    except OSError:
        return False


class Trash:
    """Deletes go to _Trash/{date}--Archive-migration/{their project path}: the project's reversible delete."""

    def __init__(self, root):
        self.root, self.base, self.count = Path(root), None, 0

    def put(self, rel):
        src = self.root / rel
        if not os.path.lexists(src):
            return True
        if self.base is None:
            trash = self.root / '_Trash'
            trash.mkdir(exist_ok=True)
            if not os.path.lexists(trash / '.gitkeep'):
                # Created new and never through a link: a dangling link at that name is left as it is.
                try:
                    os.close(os.open(trash / '.gitkeep', os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o644))
                except OSError:
                    pass
            stem = dt.datetime.now(dt.timezone.utc).date().isoformat() + '--Archive-migration'
            name, n = stem, 1
            while os.path.lexists(trash / name):
                n += 1
                name = stem + '-' + str(n)
            self.base = trash / name
        dst = self.base / rel
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.rename(src, dst)
        except OSError:
            return False
        self.count += 1
        return True


def _prune(folder, stop):
    """Remove each folder under and including folder that holds only .gitkeep or .DS_Store, then emptied parents up to stop."""
    folder = Path(folder)
    if not folder.is_dir() or folder.is_symlink():
        return
    for here, _, _ in os.walk(folder, topdown=False):
        _prune_one(Path(here))
    parent = folder.parent
    while parent != stop and parent.is_dir() and stop in parent.parents:
        if not _prune_one(parent):
            break
        parent = parent.parent


def _prune_one(folder):
    names = _entries(folder)
    if any(n not in JUNK for n in names):
        return False
    try:
        for n in names:
            (folder / n).unlink()
        folder.rmdir()
        return True
    except OSError:
        return False


def _write_settings(p, value, drop_old):
    """Write the Archive Location Setting in the template's shape; drop the old Settings when drop_old. Returns changed."""
    try:
        path, new = _settings_edit(p, value, drop_old)
    except UnicodeError:
        raise OSError(errno.EILSEQ, 'SETTINGS.md is not UTF-8') from None
    return False if new is None else _replace_text(path, new)


def _settings_hold(p):
    """Why the Settings this run writes cannot be written, or ''. Checked before anything moves or is deleted: once files
    sit in the chosen folder and the cold-storage binding and cards are gone, only the Setting names that folder. The
    test archive.py makes before setup moves files, plus the folder's permission: the Settings file readable and an
    ordinary file (no link), the name of its part file free or an ordinary file, and its folder writable."""
    if p['refused'] or p['hold_git']:
        return ''  # the Settings stay as they are, and nothing moves
    path = p['settings']
    if path is None:
        # Without a Settings file archive.py reads _Archive; any other folder would be named nowhere.
        return '' if p['source'] == 'default' else 'there is no SETTINGS.md to name ' + p['value']
    try:
        if all(_settings_edit(p, p['value'], drop)[1] is None for drop in (False, True)):
            return ''
        info = os.lstat(path)
    except (OSError, UnicodeError):
        return _name(path) + ' cannot be read'
    if not stat.S_ISREG(info.st_mode):
        return _name(path) + ' is a symbolic link or not an ordinary file; make it an ordinary file'
    part = path.with_name('.' + path.name + '.axis-part')
    if os.path.lexists(part) and _plain(part) is None:
        return _name(part) + ' is in the way (a link or not an ordinary file); remove it by hand'
    if not os.access(path.parent, os.W_OK | os.X_OK):
        return _name(path.parent) + '/ is not writable'
    return ''


def _settings_edit(p, value, drop_old):
    """(Settings file, the text to write in its own line ends) for _write_settings; the text is None when there is nothing
    to write. Raises OSError or UnicodeError when the file cannot be read."""
    path = p['settings']
    if path is None:
        return None, None
    text = path.read_bytes().decode('utf-8')
    # Edit with LF and write the file back in its own line ends; never a second Archive Location section.
    nl = '\r\n' if '\r\n' in text else '\n'
    text = _lf(text)
    new = text
    block = SECTION.format(value=value)
    found = _sections(new, 'Archive Location')
    if len(found) > 1:
        return path, None
    m = found[0] if found else None
    if m:
        new = new[:m.start()] + block + new[m.end():]
    else:
        anchor = _section(new, 'Archiving') or _section(new, 'Cold Storage Location')
        app = re.search(r'^## Application Settings[ \t]*\n.*?(?=^## |\Z)', new, re.M | re.S)
        at = anchor.end() if anchor else app.end() if app else len(new)
        head = new[:at].rstrip('\n')
        new = (head + '\n\n' if head else '') + block + new[at:]
    if drop_old:
        for name in OLD_SETTINGS:
            m = _section(new, name)
            if m:
                new = new[:m.start()] + new[m.end():]
    m = _section(new, 'Archiving')
    if m:
        d = re.search(r'^\*\*Description:\*\*[ \t]*(.*)$', m.group(0), re.M)
        if d:
            first, _, rest = d.group(1).partition('. ')
            if first + '.' != ARCHIVING_FIRST and first != ARCHIVING_FIRST and re.search(r'cold|Archive/|family|Archive\b', first):
                line = '**Description:** ' + ARCHIVING_FIRST + (' ' + rest if rest else '')
                start = m.start() + d.start()
                new = new[:start] + line + new[m.start() + d.end():]
    new = re.sub(r'\n{3,}(?=### |## )', '\n\n', new)
    if new == text or len(_sections(new, 'Archive Location')) != 1:
        return path, None
    return path, new.replace('\n', nl)


def _plain(path):
    """os.lstat of path when it is an ordinary file with one name (no link, no second name of another file), else None."""
    try:
        info = os.lstat(path)
    except OSError:
        return None
    return info if stat.S_ISREG(info.st_mode) and info.st_nlink == 1 else None


def _replace_text(path, new):
    """Write new over path (an ordinary file, or none yet) through a part file created exclusively, never written through
    an existing name or link; mode kept. True when it reads back the same. Raises OSError with a one-line reason when
    path or the part name is a link or not an ordinary file; nothing is written then."""
    path, data = Path(path), new.encode('utf-8')
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        info = None
    if info is not None and not stat.S_ISREG(info.st_mode):
        raise OSError(errno.EPERM, _name(path) + ' is a symbolic link or not an ordinary file; not written')
    part = path.with_name('.' + path.name + '.axis-part')
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0)
    mode = 0o600 if info is not None else 0o666  # a new file gets the umask's mode, as before
    try:
        fd = os.open(part, flags, mode)
    except FileExistsError:
        # A part file an interrupted run left: removed only when it is an ordinary file with one name.
        if _plain(part) is None:
            raise OSError(errno.EEXIST, _name(part) + ' is in the way (a link or not an ordinary file); remove it by hand; '
                          + _name(path) + ' not written') from None
        os.unlink(part)
        fd = os.open(part, flags, mode)
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(data)
        if info is not None:
            os.chmod(part, stat.S_IMODE(info.st_mode))
        now = os.lstat(path) if os.path.lexists(path) else None
        if (now is None) != (info is None) or now is not None and not stat.S_ISREG(now.st_mode):
            raise OSError(errno.EPERM, _name(path) + ' changed while writing; not written')
        os.replace(part, path)
    except BaseException:
        if _plain(part) is not None:
            os.unlink(part)
        raise
    return _plain(path) is not None and path.read_bytes() == data


def _name(path):
    """A file's name for a one-line reason: its project path under _Instructions/ or at the top, else its name."""
    path = Path(path)
    return (path.parent.name + '/' if path.parent.name in ('_Instructions', '_Config', '_Axis') else '') + path.name


def _own_line(line, inside):
    line = line.strip()
    return not line.startswith(('#', '!')) and line.lstrip('/') in (inside, inside + '/', inside + '/*', inside + '/**')


def _ignore_archive(root, inside=DEFAULT, why=None):
    """Keep the in-project archive folder out of Git before anything moves there. False when .gitignore cannot be read
    or written (the reason is appended to why, a list), or when Git (where the project has it) still does not ignore the
    folder."""
    path = Path(root) / '.gitignore'
    try:
        text = path.read_bytes().decode('utf-8') if os.path.lexists(path) else ''
    except (OSError, UnicodeError):
        return False
    nl = '\r\n' if '\r\n' in text else '\n'
    text = _lf(text)
    if not any(_own_line(line, inside) for line in text.split('\n')):
        new = text + ('' if not text or text.endswith('\n') else '\n') + ('\n' if text.strip() else '') + IGNORE_COMMENT + '\n' + inside + '/\n'
        try:
            if not _replace_text(path, new.replace('\n', nl)):
                return False
        except OSError as error:
            if why is not None:
                why.append(error.strerror or type(error).__name__)
            return False
    return _git_ignored(root, [inside + '/x']) is not False


def _clean_gitignore(root):
    path = Path(root) / '.gitignore'
    try:
        raw = path.read_bytes().decode('utf-8')
    except (OSError, UnicodeError):
        return False
    nl = '\r\n' if '\r\n' in raw else '\n'
    text = _lf(raw)
    drop = _ignore_lines(text)
    if not drop:
        return False
    lines = text.split('\n')
    kept = []
    for i, line in enumerate(lines):
        if i in drop:
            continue
        if not line.strip() and kept and not kept[-1].strip() and (i - 1) in drop:
            continue
        kept.append(line)
    return _replace_text(path, '\n'.join(kept).replace('\n', nl)) or True


def run(root, session=None):
    """Do the migration once. Returns (report line, details dict). Never raises for a file it cannot move."""
    root = Path(os.path.abspath(root))
    why = waiting(root)
    if why:
        return 'Archive migration waits: ' + why + '; nothing moved.', {'changed': False}
    try:
        archive = _archive_module()
    except Exception as error:
        return 'Archive migration waits: archive.py could not be loaded (' + type(error).__name__ + '); nothing moved.', {'changed': False}
    p = plan(root, archive)
    # The Setting is what names the folder files move into: nothing moves or is deleted until it can be written.
    why = _settings_hold(p)
    if why:
        return ('Archive migration waits: the Settings cannot be written, so nothing moved. Settings not written: ' + why
                + '.'), {'changed': False}
    gitignore_changed = False
    if p['kept_out'] and p['reachable']:
        # The owner kept archives out of Git: _Archive stays out too, before the first file arrives.
        before, why = _read(root / '.gitignore'), []
        if not _ignore_archive(root, p['inside'], why):
            p['reachable'], p['why'], p['hold_git'] = False, '.gitignore could not keep ' + p['inside'] + ' out of Git' + (
                ': ' + why[0] if why else ''), True
        gitignore_changed = _read(root / '.gitignore') != before
    # The Setting names the chosen folder before the first file moves there: a refused write moves nothing, and a stop
    # at any later point leaves the Setting naming the folder that holds the moved files.
    settings_changed = False
    if not p['refused'] and not p['hold_git'] and p['source'] != 'setting' and p['settings'] is not None:
        try:
            settings_changed = _write_settings(p, p['value'], False)
            now = _value(_read(p['settings']) or '', 'Archive Location')
            why = '' if now == p['value'] else 'the Archive Location does not read back as ' + p['value']
        except OSError as error:
            why = error.strerror or type(error).__name__
        if why:
            return ('Archive migration waits: the Settings cannot be written, so nothing moved. Settings not written: ' + why
                    + '.'), {'changed': gitignore_changed}
    counts = {'moved': 0, 'already': 0, 'conflict': 0, 'waiting': p['cold_waiting'], 'left': len(p['left'])}
    conflicts, left = [], list(p['left'])
    trash = Trash(root)
    folder = p['folder']
    for m in p['moves']:
        if not p['reachable']:
            counts['waiting'] += 1
            continue
        if _linked_below(folder, m['dst']):
            counts['left'] += 1
            left.append((_shown(root, m['src']), 'a link inside the archive folder; left in place'))
            continue
        result = archive.move_file(m['src'], folder / m['dst'])
        if result in ('moved', 'tidied'):
            # A partial copy an interrupted cross-volume move left beside the file.
            part = (folder / m['dst']).with_name('.' + Path(m['dst']).name + '.axis-part')
            if part.is_file() and not part.is_symlink():
                part.unlink()
        if result == 'moved':
            counts['moved'] += 1
        elif result == 'tidied':
            counts['already'] += 1
        elif result == 'conflict':
            counts['conflict'] += 1
            conflicts.append(m['dst'])
        elif result == 'missing' and (folder / m['dst']).is_file():
            counts['already'] += 1
        else:
            counts['left'] += 1
            left.append((_shown(root, m['src']), result))
    # Cold-storage cards: delete a card, its support folder and the bundle's manifest once all its files have moved.
    cards_left = 0
    for c in p['cards']:
        done = p['reachable'] and all(_cold_done(root, folder, item) for item in c['items'])
        if not done:
            cards_left += 1
            if p['reachable'] and p['cold_ok']:
                for item in c['items']:
                    if not _cold_done(root, folder, item) and not os.path.lexists(item['src']):
                        counts['left'] += 1
                        left.append((item['source'], 'not found in cold storage or the archive folder; card kept'))
            continue
        trash.put(c['card'].relative_to(root).as_posix())
        trash.put('_Axis/ColdStorage/' + c['id'])
        if p['bound'] is not None and p['cold_ok'] and c['layout'] != 'legacy':
            bundle = p['bound'] / 'AxisCold' / c['id']
            try:
                (bundle / 'manifest.json').unlink()
            except OSError:
                pass
            _prune(bundle, p['bound'])
    cards_left += sum(1 for item in p['left'] if item[1].startswith('card unreadable'))
    drop_binding = False
    if cards_left == 0:
        for rel in ['_Axis/' + f + '/Archive/COLD.md' for f in FAMILIES] + ['_Memos/Archive/COLD.md', '_Dev/Evidence/COLD.md']:
            trash.put(rel)
        _prune(root / '_Axis/ColdStorage', root)
        drop_binding = not (root / '_Axis/ColdStorage').exists()
    # Leftovers of the old machinery.
    for rel in LEFTOVERS:
        trash.put(rel)
    for name in sorted(_entries(root / '_Axis')):
        if name.startswith('archive-moves-') and name.endswith('.json'):
            trash.put('_Axis/' + name)
    trash.put(LOCK)
    # Empty older archive folders, _Axis/Archive/ with its .gitkeep.
    for top in OLD_FOLDERS:
        _prune(root / top / 'Archive', root / top)
    _prune(root / '_Axis/Archive', root / '_Axis')
    if p['old_layout'] and p['reachable']:
        for family in FAMILIES:
            _prune(folder / family, folder)
    # Settings: the new Archive Location now; the old Settings once an older external layout has nothing waiting.
    # A value archive.py refuses is the owner's to fix, and while the Git choice is unknown the Settings wait too.
    old_waiting = p['old_layout'] and (not p['reachable'] or any(m['kind'] == 'old-layout' and m['src'].exists() for m in p['moves']))
    refused = []
    if not p['refused'] and not p['hold_git']:
        try:
            settings_changed = _write_settings(p, p['value'], not old_waiting) or settings_changed
        except OSError as error:
            refused.append('Settings not written: ' + (error.strerror or type(error).__name__) + '.')
    # The binding names the folder until the Setting does: it goes once the Settings name the chosen folder.
    if drop_binding and (settings_changed or p['source'] != 'binding' and not p['refused']):
        trash.put(BINDING)
    if not _old_remains(root):
        try:
            gitignore_changed = _clean_gitignore(root) or gitignore_changed
        except OSError as error:
            refused.append('.gitignore not cleaned: ' + (error.strerror or type(error).__name__) + '.')
    changed = bool(counts['moved'] or counts['already'] or trash.count or settings_changed or gitignore_changed)
    line = _summary(p, counts)
    details = {'changed': changed, 'counts': counts, 'conflicts': conflicts, 'left': left, 'removed': trash.count,
               'settings': settings_changed, 'gitignore': gitignore_changed, 'value': p['value'], 'notes': p['notes'] + refused,
               'refused': refused}
    if session and changed:
        details['log'] = _log(root, session, line, details)
    return line, details


def _cold_done(root, folder, item):
    """A card's file is done when the copy the card points to is gone and the archive folder holds the file."""
    if item['src'] is None or os.path.lexists(item['src']):
        return False
    return (folder / item['dst']).is_file()


def _old_remains(root):
    root = Path(root)
    return (any(os.path.lexists(root / t / 'Archive') for t in OLD_FOLDERS) or os.path.lexists(root / '_Axis/Archive')
            or os.path.lexists(root / '_Axis/ColdStorage') or os.path.lexists(root / BINDING))


def _shown(root, path):
    try:
        return Path(path).relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _preview(p):
    counts = {'moved': 0, 'already': 0, 'conflict': 0, 'waiting': p['cold_waiting'], 'left': len(p['left'])}
    p['conflicts'] = []
    for m in p['moves']:
        if not p['reachable']:
            counts['waiting'] += 1
            continue
        dst = p['folder'] / m['dst']
        if os.path.lexists(dst):
            if _same(m['src'], dst):
                counts['already'] += 1
            else:
                counts['conflict'] += 1
                p['conflicts'].append(m['dst'])
        else:
            counts['moved'] += 1
    return counts


def _summary(p, counts):
    where = ('not chosen (' + p['why'] + ')' if p['refused'] and not p['value'] else
             p['value'] + ('' if p['reachable'] else ' (' + p['why'] + ')'))
    return ('Archive migration: {moved} moved, {already} already there, {conflict} conflicts (both copies kept), '
            '{waiting} unreachable, {left} left in place; archive folder {where}.').format(where=where, **counts)


def _log(root, session, line, d):
    """One ordinary Log through startup-state.py record. Returns the record's path, or a reason it was not written."""
    c = d['counts']
    subject = 'Archive migration: %d moved, %d conflicts' % (c['moved'], c['conflict'])
    body = [subject, '', 'by: Main Agent', 'session: ' + session, '', line, '']
    body.append('Archive Location: ' + (d['value'] or 'not chosen') + ('; Settings updated.' if d['settings'] else '.'))
    body += d.get('notes', [])
    if d['removed']:
        body.append('%d leftover file(s) of the old archive machinery moved to _Trash/.' % d['removed'])
    if d['gitignore']:
        body.append('.gitignore updated.')
    if d['conflicts']:
        body += ['', 'Conflicts (a different file already sits at the path in the archive folder; both kept):']
        body += ['- `' + x + '`' for x in d['conflicts'][:50]]
    if d['left']:
        body += ['', 'Left in place:'] + ['- `%s`: %s' % (x, why) for x, why in d['left'][:50]]
    helper = Path(__file__).with_name('startup-state.py')
    try:
        q = subprocess.run([sys.executable, str(helper), '--root', str(root), 'record', '--session', session,
                            '--key-file', '_Axis/Secrets/session-keys/' + session + '.key', '--family', 'Logs'],
                           input='\n'.join(body) + '\n', capture_output=True, text=True, timeout=60)
        try:
            value = json.loads(q.stdout)
        except ValueError:
            value = None
        if q.returncode == 0 and isinstance(value, dict) and value.get('path'):
            return value['path']
        if isinstance(value, dict) and value.get('code'):
            return 'not written: ' + str(value['code']) + (' ' + str(value['path']) if value.get('path') else '')
        return 'not written: ' + ((q.stderr or q.stdout).strip()[-200:] or 'record helper failed')
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return 'not written: ' + type(error).__name__


def status(root):
    """Read-only: the reason the migration is pending, the folder, and what a run would do."""
    reason = pending(root)
    why = waiting(root)
    try:
        archive = _archive_module()
    except Exception as error:
        return ('Archive migration: ' + ('pending, ' + reason if reason else 'nothing to do') + '.\nWaits: archive.py could not be '
                'loaded (' + type(error).__name__ + ').')
    p = plan(root, archive)
    counts = _preview(p)
    hold = '' if why else _settings_hold(p)
    lines = ['Archive migration: ' + ('pending, ' + reason if reason else 'nothing to do') + '.',
             ('Waits: ' + why + '.') if why else ('Waits: the Settings cannot be written (' + hold + ').') if hold else
             _summary(p, counts).replace('Archive migration:', 'A run would do:')] + p['notes']
    for x in p['conflicts'][:20]:
        lines.append('conflict: ' + x)
    for x, w in p['left'][:20]:
        lines.append('left: ' + x + ' (' + w + ')')
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Move older archive layouts into the one archive folder')
    ap.add_argument('--root', default='.')
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run', help='move what an older layout holds; idempotent and resumable')
    r.add_argument('--session')
    sub.add_parser('status', help='say what is pending and what a run would do; changes nothing')
    a = ap.parse_args(argv)
    try:
        if a.cmd == 'status':
            print(status(a.root))
            return 0
        if a.session is not None and not ID.fullmatch(a.session):
            print('Archive migration: --session needs a Session ID; nothing moved.')
            return 0
        line, details = run(a.root, a.session)
        print('\n'.join([line] + details.get('refused', [])))
        if details.get('log', '').startswith('not written'):
            print('Log ' + details['log'] + '.')
        return 0
    except Exception as error:
        # The start and the update never stop on the migration.
        print('Archive migration stopped early: ' + type(error).__name__ + ': ' + str(error)[:200] + '; run it again later.')
        return 0


if __name__ == '__main__':
    sys.exit(main())
