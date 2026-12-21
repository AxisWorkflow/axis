#!/usr/bin/env python3
"""The project's archive folder: one folder with the project's layout.

A file at X in the project is archived at {Archive Location}/X. This module is the one shared
lookup every Axis program uses when a file is not where it was expected, and the small archive
program behind ^archive and ^retrieve. Optional accelerator: [Practices > Archiving] gives the
same steps by hand. It never stops the caller: a missing file or an unreachable folder is a
one-line note, never an exception.

Shared API (import with importlib from this file; signatures are stable):
    location(root) -> str                 the Setting's value, or DEFAULT
    archive_root(root) -> (Path|None, str) usable folder, or None and a one-line reason
    archive_inside(root) -> str|None      project-relative path when the folder is inside the project
    in_project(root, path) -> str|None    a folder's project path when it is inside the project, judged on the folders
    head_tracks(root, rel) -> str|None    the path Git HEAD tracks for rel, matched as in_project matches folders
    resolve(root, rel, git=False) -> Found|None
    exists(root, rel) -> bool
    iter_files(root, rel_dir, pattern='*', recursive=False) -> iterator of Found (project first)
    places(root) -> list of (where, base Path) that are readable now
    move_file(src, dst) -> str            copy, compare, delete; never overwrites

Subcommands (python3 _Axis/Resources/archive.py --root . {subcommand}): state, setup, plan, run, move,
find, retrieve, where, note-retire, note-restore, protected. plan(root) and state(root) are importable.
"""
import argparse
import datetime as dt
import errno
import fnmatch
import hashlib
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import unicodedata
from pathlib import Path

SETTING = 'Archive Location'
DEFAULT = '_Archive'
SETTINGS = '_Instructions/SETTINGS.md'
# The either-place rule of startup-state.py's project_file: the newest place first.
SETTINGS_PLACES = (SETTINGS, '_Config/SETTINGS.md', '_Axis/SETTINGS.md')
ID = re.compile(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z')
RECORD_NAME = re.compile(r'(\d{4}(?:\.\d{2}){5}\.\d{3}Z)(?:\.md| - [^/]*\.md)\Z')
# Record families under _Axis/, plus Memos in _Memos/. Older releases kept archives in
# {family}/Archive/ and _Axis/Archive/{Family}/; the lookup still reads links written then.
FAMILIES = ('Tasks', 'Ideas', 'Notes', 'Logs', 'Snapshots', 'CX', 'Audit', 'Reviews', 'Status', 'Supervision',
            'Followups', 'Reminders', 'Messages', 'Teams', 'Jobs', 'Schedules')
SKIP = {'.git', 'Secrets', '__pycache__', 'node_modules', '.DS_Store'}
GIT_TIMEOUT = 10


def family_dir(family):
    """Project-relative folder of a record family."""
    return '_Memos' if family == 'Memos' else '_Axis/' + family


class Found:
    """Where a file was found. where: project, archive, legacy-project, legacy-archive or git."""
    __slots__ = ('where', 'rel', 'path', 'commit', '_root')

    def __init__(self, where, rel, path=None, commit=None, root=None):
        self.where, self.rel, self.path, self.commit, self._root = where, rel, path, commit, root

    def read_bytes(self):
        if self.path is not None:
            return Path(self.path).read_bytes()
        out = _git(self._root, 'show', self.commit + ':' + self.rel)
        if out is None:
            raise FileNotFoundError(self.rel)
        return out

    def read_text(self, encoding='utf-8', errors='replace'):
        return self.read_bytes().decode(encoding, errors)

    def __repr__(self):
        return 'Found(%r, %r)' % (self.where, self.rel)


def _safe_rel(rel):
    """A project-relative path with '/' separators, no '..', no absolute root; else None."""
    if not isinstance(rel, str) or not rel or '\\' in rel or '\0' in rel:
        return None
    rel = rel.strip()
    while rel.startswith('./'):
        rel = rel[2:]
    rel = rel.rstrip('/')
    if not rel or rel.startswith('/') or re.match(r'[A-Za-z]:', rel):
        return None
    parts = rel.split('/')
    if any(p in ('', '.', '..') for p in parts):
        return None
    return rel


def _settings_file(root):
    """The Settings file: the first of SETTINGS_PLACES that exists, else the newest place."""
    for name in SETTINGS_PLACES:
        if (Path(root) / name).is_file():
            return Path(root) / name
    return Path(root) / SETTINGS


def setting(root, name=SETTING):
    """The **Value:** of one Setting in SETTINGS.md, or None when absent or unreadable."""
    try:
        text = _settings_file(root).read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None
    sections = re.findall(r'^### ' + re.escape(name) + r'[ \t]*\n(.*?)(?=^### |^## |\Z)', text, re.M | re.S)
    if len(sections) != 1:
        return None
    values = re.findall(r'^\*\*Value:\*\*[ \t]*([^\n]*)$', sections[0], re.M)
    if len(values) != 1:
        return None
    value = values[0].strip().strip('`').strip()
    return value or None


def location(root):
    """The Setting's value; DEFAULT when the Setting is absent or empty."""
    return setting(root) or DEFAULT


def _expand(root, value):
    value = value.strip()
    if value.startswith('~/') or value == '~':
        return Path(os.path.expanduser(value))
    p = Path(value)
    return p if p.is_absolute() else Path(root) / value


def _malformed(value):
    """A Setting value no program follows: a backslash or a '..' segment (startup-state.py refuses the same)."""
    return '\\' in value or '..' in value.strip().split('/')


def _fold(text):
    return unicodedata.normalize('NFC', text).casefold()


def _spelled(base, parts):
    """parts below the folder base, each spelled as base's listing spells the same entry (another letter case or Unicode
    form on a disk that ignores them); a part that does not exist yet keeps its typed spelling, in NFC."""
    out, cur = [], Path(base)
    for part in parts:
        name = unicodedata.normalize('NFC', part)
        if os.path.lexists(cur / part):
            try:
                entries = os.listdir(cur)
            except OSError:
                entries = []
            if part in entries:
                name = part
            else:
                same = [e for e in entries if _fold(e) == _fold(part) and _same(cur / e, cur / part)]
                name = same[0] if len(same) == 1 else name
        out.append(name)
        cur = cur / name
    return out


def _same(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def in_project(root, path):
    """path's project-relative path ('' for the project folder itself) when the folder it names is the project folder or
    lies inside it, else None. Judged on the folders themselves, never on path strings: links are followed (realpath),
    then the nearest existing folder and each of its parents is compared with the project folder by identity
    (os.path.samefile), so another letter case, another Unicode form or another mount path of the same folder is inside.
    Parts are spelled as on disk; parts that do not exist yet keep their typed spelling, in NFC."""
    try:
        top = os.stat(root)
        cur = os.path.realpath(os.path.abspath(os.fspath(path)))
    except (OSError, TypeError, ValueError):
        return None
    below = []
    while not os.path.exists(cur):  # the nearest existing folder
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        below.insert(0, os.path.basename(cur))
        cur = parent
    while True:
        try:
            info = os.stat(cur)
        except OSError:
            return None
        if (info.st_dev, info.st_ino) == (top.st_dev, top.st_ino):
            return '/'.join(_spelled(root, below))
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        below.insert(0, os.path.basename(cur))
        cur = parent


def _inside(root, p):
    """p's project-relative path when the folder p names is inside the project (in_project), else None."""
    rel = in_project(root, p)
    return rel if rel else None


def _protected(rel):
    """An in-project folder that holds live records or protected files ([Practices > Archiving]), in any letter case or
    Unicode form."""
    return _fold(rel.split('/')[0]) in (_fold('_Axis'), _fold('_Memos')) or _never_moved(rel)


def _project_rel(root, rel):
    """(rel as the disk spells it, '') when rel names a place inside the project reached through no symbolic link, else
    (None, why). Every hold is judged on this path, so no letter case, Unicode form or link reaches a held place."""
    root = Path(os.path.abspath(root))
    real = in_project(root, root / rel)
    if not real:
        return None, 'not a path inside the project'
    if _fold(real) != _fold('/'.join(_spelled(root, rel.split('/')))):
        return None, 'reached through a symbolic link; name the real path'
    return real, ''


def _linked(path):
    """The first part of an absolute path that is a symbolic link, or ''."""
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current = current / part
        try:
            if stat.S_ISLNK(current.lstat().st_mode):
                return str(current)
        except OSError:
            return ''
    return ''


def _within(a, b):
    """Whether folder a is folder b or lies inside it, as written, through symbolic links or (where both exist on
    disk) as the same folder spelled another way, such as in other letter case."""
    a, b = Path(os.path.abspath(a)), Path(os.path.abspath(b))
    if a.is_relative_to(b) or Path(os.path.realpath(a)).is_relative_to(os.path.realpath(b)):
        return True
    try:
        return b.exists() and any(p.exists() and os.path.samefile(p, b) for p in (a,) + tuple(a.parents))
    except OSError:
        return False


def archive_inside(root):
    """Project-relative path of the archive folder when it is inside the project, else None."""
    root = Path(os.path.abspath(root))
    if _malformed(location(root)):
        return None
    try:
        return _inside(root, Path(os.path.abspath(_expand(root, location(root)))))
    except (OSError, ValueError):
        return None


def head_tracks(root, rel, timeout=30):
    """The path under which Git HEAD tracks something at the project path rel, or None: each part matched as in_project
    matches a folder on a disk that ignores letter case and Unicode form (NFC, casefold), its exact spelling first, from
    the project's own place in its repository (HEAD:./), so a project nested in a larger repository is judged at its own
    path. None without a commit or a match; OSError without Git; subprocess.TimeoutExpired when Git does not answer."""
    rel = _safe_rel(rel)
    if rel is None:
        return None
    found = ['']
    for part in rel.split('/'):
        below = []
        for tree in found:
            r = subprocess.run(['git', '-C', str(root), 'ls-tree', '--full-tree', '--name-only', '-z', 'HEAD:./' + tree],
                               capture_output=True, timeout=timeout)
            names = [os.fsdecode(n) for n in r.stdout.split(b'\0') if n] if r.returncode == 0 else []
            below += [tree + n + '/' for n in sorted(names, key=lambda n: n != part) if _fold(n) == _fold(part)]
        if not below:
            return None
        found = below
    return found[0].rstrip('/')


def archive_root(root):
    """(folder, '') when the archive folder can be used now, else (None, one-line reason).

    A folder inside the project is usable even before it exists: it is created on first use. A folder outside the
    project must already exist; Axis never creates it. Inside or outside is judged on the folders themselves
    (in_project). A folder nested inside another folder of the project is read, but nothing moves there (_nested).
    """
    root = Path(os.path.abspath(root))
    value = location(root)
    if _malformed(value):
        return None, 'Archive Location ' + value + ' is not a usable path (no .. or backslash)'
    p = Path(os.path.abspath(_expand(root, value)))
    if _within(root, p):
        return None, 'Archive Location names the project folder or a folder that contains it'
    if archive_inside(root) is not None:
        if p.exists() and not p.is_dir():
            return None, 'archive folder ' + value + ' is not a folder'
        return p, ''
    if p.is_dir():
        return p, ''
    return None, 'archive folder not reachable on this computer: ' + value


def _nested(root):
    """Why an in-project archive folder nested inside another folder of the project cannot take files, or ''. A record
    or protected folder (such as the older layout's _Axis/Archive) keeps its own reason in _usable."""
    inside = archive_inside(root)
    if inside is None or '/' not in inside or _protected(inside):
        return ''
    return ('Archive Location ' + location(root) + ' is not usable: an archive folder inside the project is one folder '
            'directly in the project folder, such as _Archive')


def ensure_archive(root):
    """Create the in-project archive folder on first use. Never creates a folder outside the project."""
    p, why = archive_root(root)
    if p is None:
        return None, why
    why = _nested(root)
    if why:
        return None, why
    if not p.exists():
        if archive_inside(root) is None:
            return None, 'archive folder not reachable on this computer: ' + location(root)
        p.mkdir(parents=True, exist_ok=True)
    return p, ''


def places(root):
    """Readable places, in lookup order: [('project', root), ('archive', folder)]; the archive only when reachable."""
    root = Path(os.path.abspath(root))
    out = [('project', root)]
    p, _ = archive_root(root)
    if p is not None and p.is_dir():
        out.append(('archive', p))
    return out


def _is_file(p):
    try:
        return p.is_file()
    except OSError:
        return False


def _legacy_candidates(rel):
    """Paths a link written before the one archive folder may now mean, without its Archive/ folder."""
    parts = rel.split('/')
    out = []
    # _Axis/Archive/{Family}/rest -> {family dir}/rest
    if len(parts) >= 4 and parts[0] == '_Axis' and parts[1] == 'Archive':
        out.append(family_dir(parts[2]) + '/' + '/'.join(parts[3:]))
    # any single Archive/ component dropped: _Axis/Logs/Archive/X.md -> _Axis/Logs/X.md
    for i, part in enumerate(parts[:-1]):
        if part == 'Archive' and i > 0:
            out.append('/'.join(parts[:i] + parts[i + 1:]))
    return list(dict.fromkeys(c for c in out if c != rel))


def _by_name(rel):
    """For a record file name, the family folders that may hold it."""
    name = rel.rsplit('/', 1)[-1]
    if not RECORD_NAME.fullmatch(name):
        return []
    if ' - ' in name:
        return ['_Memos/' + name, '_Memos/Archive/' + name]
    # A file an interrupted migration left in an older Archive/ folder is still found.
    return [family_dir(f) + sub + name for sub in ('/', '/Archive/') for f in FAMILIES]


def _git(root, *args):
    try:
        r = subprocess.run(['git', '-C', str(root)] + list(args), capture_output=True, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _from_git(root, rel):
    """The newest committed version of rel, read-only. None without Git or history."""
    out = _git(root, 'log', '--all', '-1', '--format=%H', '--diff-filter=AMR', '--', rel)
    commit = out.decode().strip() if out else ''
    if not re.fullmatch(r'[0-9a-f]{40,64}', commit):
        return None
    if _git(root, 'cat-file', '-e', commit + ':' + rel) is None:
        return None
    return Found('git', rel, None, commit, Path(root))


def _private_history(rel):
    """Private channel units require the authorized reader, even through a mirror or Git."""
    parts = _fold(rel).split('/')
    return any(parts[i] == '_axis' and parts[i + 1] in ('channels', 'historyreceipts')
               for i in range(len(parts) - 1))


def resolve(root, rel, git=False):
    """Find a file by its project-relative path. Lookup order:

    1. the path in the project; 2. the same path in the archive folder;
    3. for links written before this release: the path without its Archive/ folder, and a record by
       its name in its family's folder, in either place;
    4. with git=True only (single lookups, never whole-project scans): the newest committed version;
    5. None: the caller says "not found" in one line and carries on.
    """
    root = Path(os.path.abspath(root))
    rel = _safe_rel(rel)
    if rel is None:
        return None
    if _private_history(rel):
        return None
    where = places(root)
    for name, base in where:
        if _is_file(base / rel):
            return Found(name, rel, base / rel, None, root)
    for cand in _legacy_candidates(rel) + _by_name(rel):
        if _private_history(cand):
            continue
        for name, base in where:
            if _is_file(base / cand):
                return Found('legacy-' + name, cand, base / cand, None, root)
    if git:
        for cand in [rel] + _legacy_candidates(rel):
            if _private_history(cand):
                continue
            hit = _from_git(root, cand)
            if hit is not None:
                return hit
    return None


def exists(root, rel):
    return resolve(root, rel) is not None


def iter_files(root, rel_dir, pattern='*', recursive=False):
    """Files under rel_dir in the project, then in the archive folder; a path present in both is listed once (project).

    Whole-history readers (^audit, the counts of ^status and ^fix, the search of ^retrieve) use this.
    The in-project archive folder is never walked as part of the project.
    """
    root = Path(os.path.abspath(root))
    rel_dir = _safe_rel(rel_dir) if rel_dir not in ('', '.') else ''
    if rel_dir is None or _private_history(rel_dir):
        return
    inside = archive_inside(root)
    seen = set()
    for where, base in places(root):
        top = base / rel_dir if rel_dir else base
        if not top.is_dir():
            continue
        walker = os.walk(top) if recursive else [(str(top), [], [e.name for e in _scandir(top) if e.is_file()])]
        for folder, dirs, files in walker:
            fdir = Path(folder)
            dirs[:] = sorted(d for d in dirs if d not in SKIP
                             and not _private_history((fdir / d).relative_to(base).as_posix()))
            for f in sorted(files):
                if f in SKIP or not fnmatch.fnmatch(f, pattern):
                    continue
                rel = (fdir / f).relative_to(base).as_posix()
                if where == 'project' and inside and (rel == inside or rel.startswith(inside + '/')):
                    continue
                if rel in seen:
                    continue
                seen.add(rel)
                yield Found(where, rel, fdir / f, None, root)


def _scandir(p):
    try:
        return sorted(os.scandir(p), key=lambda e: e.name)
    except OSError:
        return []


def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def move_file(src, dst):
    """Move one file: copy, compare the bytes, then delete the source. Never overwrites.

    Returns 'moved', 'tidied' (the same bytes already sat at dst, as after an interrupted move;
    the source was removed), 'conflict' (a different file sits at dst; both stay), 'missing'
    (no source) or 'failed: reason'. Never raises.
    """
    src, dst = Path(src), Path(dst)
    try:
        if not src.is_file() or src.is_symlink():
            return 'missing'
        if dst.exists() or dst.is_symlink():
            # One file reached by two spellings (a link, letter case) is not a copy: deleting src would lose it.
            if dst.exists() and os.path.samefile(src, dst):
                return 'failed: source and destination are the same file'
            if dst.is_file() and _sha(dst) == _sha(src):
                src.unlink()
                return 'tidied'
            return 'conflict'
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            # Same volume: one atomic rename; the file never has two names.
            os.rename(src, dst)
            return 'moved'
        except OSError as error:
            if error.errno != errno.EXDEV:
                raise
        # Another volume: copy to a part file, compare, put it in place only while dst is still absent.
        part = dst.with_name('.' + dst.name + '.axis-part')
        if os.path.lexists(part):
            # A link at the part name would carry the copy elsewhere: never write through it.
            if _plain(part) is None:
                return 'failed: ' + part.name + ' is in the way (a link or not an ordinary file); remove it by hand'
            part.unlink()
        _copy_new(src, part)
        if _sha(part) != _sha(src):
            part.unlink()
            return 'failed: copy differs from source'
        if dst.exists():
            part.unlink()
            return 'conflict'
        os.replace(part, dst)
        if _sha(dst) != _sha(src):
            return 'failed: destination differs after copy'
        src.unlink()
        return 'moved'
    except OSError as error:
        return 'failed: ' + (error.strerror or type(error).__name__)


def _copy_new(src, dst):
    """Copy src to a new file dst, created exclusively and never through a link, with src's times and mode."""
    fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        with open(src, 'rb') as source, os.fdopen(fd, 'wb') as target:
            fd = None
            shutil.copyfileobj(source, target, 1024 * 1024)
    finally:
        if fd is not None:
            os.close(fd)
    shutil.copystat(src, dst)


def to_archive(root, rel, host=False):
    """Move one project file to the same path in the archive folder. Returns move_file's word or a reason.

    host: a record's support folder that holds only .DS_Store files and empty folders is removed with the record, as
    the round and `move` do after their holds; a caller that moves files one by one leaves such a folder as it is."""
    root = Path(os.path.abspath(root))
    rel = _safe_rel(rel)
    if rel is None:
        return 'failed: unsafe path'
    inside = archive_inside(root)
    if inside and (rel == inside or rel.startswith(inside + '/')):
        return 'failed: already in the archive folder'
    real = in_project(root, root / rel)
    if _never_moved(rel) or real and _never_moved(real):
        return 'failed: never archived'
    base, why = ensure_archive(root)
    if base is None:
        return 'failed: ' + why
    word = move_file(root / rel, base / rel)
    if word in ('moved', 'tidied'):
        _prune(root, rel)
        if host and rel.endswith('.md'):
            _clear_host(root / rel[:-3])
    return word


def _has_support(path):
    """True when a support folder of that name exists and holds more than empty folders and .DS_Store files."""
    try:
        if not os.path.lexists(path):
            return False
        if os.path.islink(path) or not os.path.isdir(path):
            return True
        for _, dirs, files in os.walk(path, onerror=_raise):
            if any(f != '.DS_Store' for f in files) or any(os.path.islink(os.path.join(_, d)) for d in dirs):
                return True
        return False
    except OSError:
        return True


def _clear_host(path):
    """Remove a record's support folder when it holds only empty folders and .DS_Store files (host litter), so it
    never stops the round that moved the record. Anything else stays. Never raises."""
    try:
        if not os.path.isdir(path) or os.path.islink(path) or _has_support(path):
            return
        for folder, _, files in os.walk(path, topdown=False):
            for f in files:
                os.unlink(os.path.join(folder, f))
            os.rmdir(folder)
    except OSError:
        return


def from_archive(root, rel):
    """Move one archived file back to the same path in the project. Returns move_file's word or a reason."""
    root = Path(os.path.abspath(root))
    rel = _safe_rel(rel)
    if rel is None:
        return 'failed: unsafe path'
    base, why = archive_root(root)
    if base is None:
        return 'failed: ' + why
    word = move_file(base / rel, root / rel)
    if word in ('moved', 'tidied') and archive_inside(root):
        _prune(base, rel)
    return word


def _prune(top, rel):
    """After rel left top: remove each folder above it that now holds no file (only empty folders), deepest first, up
    to but never including its family folder (_Axis/{Family}, _Memos; for Messages its Teams and Individual folders).
    A folder that holds any file, .DS_Store included, or a link stays, and so do all above it. Never raises."""
    parts = rel.split('/')[:-1]
    f = [_fold(p) for p in parts]
    if f[:1] == [_fold('_Memos')]:
        keep = 1
    elif len(f) >= 2 and f[0] == _fold('_Axis') and f[1] in [_fold(x) for x in FAMILIES]:
        keep = 3 if f[1] == _fold('Messages') and len(f) >= 3 and f[2] in (_fold('Teams'), _fold('Individual')) else 2
    else:
        return
    for depth in range(len(parts), keep, -1):
        folder = os.path.join(top, *parts[:depth])
        try:
            if not os.path.lexists(folder):
                continue
            if os.path.islink(folder) or not os.path.isdir(folder):
                return
            empty = []
            for path, dirs, files in os.walk(folder, onerror=_raise):
                if files or any(os.path.islink(os.path.join(path, d)) for d in dirs):
                    return
                empty.append(path)
            for path in reversed(empty):
                os.rmdir(path)
        except OSError:
            return


def _raise(error):
    raise error


# ---- Ages and holds ([Practices > Archiving]) -------------------------------------------------

LEVELS = {'never': 'Never', 'default': 'Default', 'aggressive': 'Aggressive', 'agressive': 'Aggressive'}
# Days after closing for finished work (and Snapshots), days for settled events, Snapshots kept.
AGES = {'Default': (30, 90, 10), 'Aggressive': (7, 30, 3)}
WORK = ('Tasks', 'Ideas', 'Memos', 'Snapshots')
EVENTS = ('Logs', 'CX', 'Audit', 'Reviews', 'Status')
SUPERVISION_KEEP = 30
# Team, Job, Schedule and Message records move through the coordination program once settled.
COORDINATION = ('Messages', 'Teams', 'Jobs', 'Schedules')
NEVER_MOVED = ('_Instructions', '_Config', '_Temp', '_Trash', '.git', '_Axis/Agents', '_Axis/Flags', '_Axis/Secrets',
               '_Axis/Updates', '_Axis/Merges', '_Axis/Channels', '_Axis/HistoryReceipts', '_Axis/Submissions')
# Entry files of the project folder: never archived by name.
ENTRY_FILES = ('AGENTS.md', 'CLAUDE.md', 'GEMINI.md')
# Git's files of the project folder (.gitignore keeps Secrets, Markers and Tracking out of Git) and the host settings
# folders: never archived by name.
GIT_FILES = ('.gitignore', '.gitattributes', '.gitmodules')
HOST_FOLDERS = ('.claude', '.codex', '.gemini', '.openclaw')
INDEXES = (('_Instructions/TASKS.md', '../_Axis/Tasks/', 'Tasks'), ('_Axis/SNAPSHOTS.md', 'Snapshots/', 'Snapshots'))
INDEX_FAMILIES = ('Tasks', 'Snapshots')
OBSOLETE = b'OBSOLETE - '
UTC = dt.timezone.utc
SECTION = ('### Archive Location\n\n**Description:** The archive folder: where `^archive` moves finished records, at the '
           'same path as in the project. A full path, a path beginning `~/`, or a folder directly inside the project folder. Axis never '
           'creates a folder outside the project; when it is not reachable on this computer, nothing moves and readers '
           'use the project alone. `^archive` sets it up.\n\n**Range:** `_Archive` or an existing folder path\n\n'
           '**Value:** {value}\n')


def archiving_level(root, override=None):
    """Never, Default or Aggressive; None for any other value."""
    value = override if override is not None else (setting(root, 'Archiving') or 'Default')
    return LEVELS.get(value.strip().lower())


def _head(path, size=65536):
    with open(path, 'rb') as f:
        return f.read(size)


FIELD = re.compile(r'[a-z][a-z-]*:|- \*\*[A-Za-z][^*\n]*:\*\*')


def _header(text):
    """A record's header block: its field lines after the title line, up to the next blank line. Lifecycle fields are
    read from here only, never from body text that quotes one."""
    lines = text.split('\n')
    start = 0 if lines and FIELD.match(lines[0]) else 1
    while start < len(lines) and not lines[start].strip():
        start += 1
    end = start
    while end < len(lines) and lines[end].strip():
        end += 1
    return '\n'.join(lines[start:end])


def _fields(text):
    """Lifecycle fields: `key: value` lines, and a Memo's `- **Status:**` header lines (give it _header(text))."""
    values = {}
    for key, value in re.findall(r'^([a-z][a-z-]*):[ \t]*(.*)$', text, re.M):
        values.setdefault(key, value.strip())
    for key, value in re.findall(r'^- \*\*(Status|Updated|Created):\*\*[ \t]*(.*)$', text, re.M):
        values[key.lower()] = value.strip()
    return values


def _when(value):
    """A recorded time as UTC: a record timestamp, an ISO time with zone, or a Memo's '{date} {time} (UTC+hh:mm)'."""
    value = (value or '').strip().strip('`')
    try:
        if ID.fullmatch(value):
            return dt.datetime.strptime(value, '%Y.%m.%d.%H.%M.%S.%fZ').replace(tzinfo=UTC)
        memo = re.fullmatch(r'(\d{4}-\d\d-\d\d \d\d:\d\d) \(UTC([+-]\d\d:\d\d)\)', value)
        if memo:
            return dt.datetime.fromisoformat(memo[1] + memo[2]).astimezone(UTC)
        when = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
        return when.astimezone(UTC) if when.tzinfo else None
    except ValueError:
        return None


def _ident(name):
    """The timestamp of a record file name ('X.md' or 'X - Subject.md'), else None."""
    stem = name[:-3] if name.endswith('.md') else name
    stem = stem.split(' - ')[0]
    return stem if ID.fullmatch(stem) else None


def _closed(family, v):
    """Whether a record is finished; open and malformed closures stay."""
    word = re.match(r'[a-z]*', (v.get('status') or v.get('state') or '').strip().lower())[0]
    if family == 'Tasks':
        return word in ('completed', 'cancelled')
    if family in ('Memos', 'Ideas'):
        return word in ('done', 'superseded', 'closed', 'completed', 'cancelled')
    if family == 'Followups':
        outcome = v.get('outcome')
        return (_when(v.get('resolved')) is not None and v.get('updated') == v.get('resolved')
                and outcome in ('answered', 'completed', 'withdrawn', 'converted')
                and (outcome == 'withdrawn' or v.get('resolution-ref') not in (None, '', 'N/A')))
    if family == 'Reminders':
        created, updated = _when(v.get('created')), _when(v.get('updated'))
        return (v.get('outcome') in ('acknowledged', 'completed', 'cancelled') and created is not None
                and updated is not None and updated >= created)
    return family not in COORDINATION and family != 'Notes'


def _closed_on(v, name, family=None):
    """A settled event (a Log, CX, Audit, Review or Status record) is dated by its name; other records by the closure
    or last update recorded in their header, else their name."""
    if family in EVENTS:
        return _when(_ident(name))
    for key in ('completed', 'cancelled', 'closed', 'resolved', 'updated', 'created'):
        when = _when(v.get(key))
        if when is not None:
            return when
    return _when(_ident(name))


def _transaction_holds(root):
    """{path: reason} for records a pending update or merge names. Raises ValueError when a receipt cannot be read:
    what it names is unknown, so nothing moves."""
    held = {}
    for family in ('Updates', 'Merges'):
        base = Path(root) / '_Axis' / family
        for record in sorted(base.glob('*/*.json')) if base.is_dir() else []:
            consumer = record.relative_to(root).as_posix()
            try:
                value = json.loads(record.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                raise ValueError('an update or merge receipt cannot be read: ' + consumer + '; nothing moves') from None
            if not isinstance(value, dict):
                raise ValueError('an update or merge receipt is not a JSON object: ' + consumer + '; nothing moves')
            auth = value.get('authorization')
            named = auth.get('record') if isinstance(auth, dict) else None
            if named:
                if _safe_rel(named) is None:
                    raise ValueError('an update or merge receipt names an unusable path: ' + consumer + '; nothing moves')
                held[_safe_rel(named)] = 'named by ' + consumer
            if record.name == 'recovery.json':
                held['_Axis/Logs/' + record.parent.name + '.md'] = 'recovery Log of ' + consumer
    return held


def _held(holds, rel):
    """The reason a pending update or merge holds rel (that path, a folder above it or a file below it, in any letter
    case or Unicode form), or None."""
    want = _fold(rel)
    for path, reason in holds.items():
        hold = _fold(path).rstrip('/')
        if want == hold or want.startswith(hold + '/') or hold.startswith(want + '/'):
            return reason
    return None


def _memo_exists(root, ident):
    return any(any((base / '_Memos').glob(ident + ' - *.md')) for _, base in places(root))


def _reference_found(root, ref):
    ref = (ref or '').strip().strip('`')
    if ref in ('', 'N/A') or exists(root, ref.split('#')[0]):
        return True
    ident = ID.search(ref)
    return bool(ident) and (exists(root, '_Axis/Logs/' + ident[0] + '.md') or _memo_exists(root, ident[0]))


def _max_notes(root):
    value = (setting(root, 'Max Notes') or '5000').replace(',', '')
    return int(value) if value.isdigit() else None


def _stamped(path):
    try:
        return _head(path, len(OBSOLETE)) == OBSOLETE
    except OSError:
        return False


def _named_in(root, folder):
    """{record timestamp: the first file under folder that names it}. An index row naming its own record does not count."""
    named = {}
    for path in sorted((Path(root) / folder).rglob('*')):
        if path.name in SKIP or path.is_symlink() or not path.is_file():
            continue
        try:
            text = _head(path, 16 << 20).decode('utf-8', 'replace')
        except OSError:
            continue
        if path.name in ('TASKS.md', 'SNAPSHOTS.md'):
            rows = re.split(r'(?m)(?=^## )', text)
            for i, row in enumerate(rows):
                for own in re.findall(r'\[Details\.\.\.\]\([^)\n]*?(' + ID.pattern + r')\.md\)', row):
                    rows[i] = rows[i].replace(own, '')
            text = ''.join(rows)
        for ident in ID.findall(text):
            named.setdefault(ident, path.relative_to(root).as_posix())
    return named


def rule_text(before=None, families=None, unnamed=False):
    """One approved rule round in words, or ''."""
    parts = (['closed before ' + before] if before else []) + (['families ' + ', '.join(sorted(set(families)))] if families else [])
    return '; '.join(parts + (['not named by _Instructions/'] if unnamed else []))


def plan(root, level=None, now=None, before=None, families=None, unnamed=False):
    """What would move by the ages, and what is held. Changes nothing.

    A rule round (before, families, unnamed) replaces the ages with a closing date, limits the families, and holds
    records the Instructions name; every other hold and floor still applies. A bad date raises ValueError.
    Returns {'level', 'items': [(path, family, reason)], 'held': [(path, reason)], 'stop': reason or ''}.
    """
    root = Path(os.path.abspath(root))
    now = now or dt.datetime.now(UTC)
    cutoff = _bound(before, False)
    named = _named_in(root, '_Instructions') if unnamed else {}
    lv = archiving_level(root, level)
    out = {'level': lv, 'items': [], 'held': [], 'stop': ''}
    if lv is None:
        out['stop'] = 'Archiving level ' + (level or setting(root, 'Archiving') or '') + ' is not Never, Default or Aggressive; nothing moves'
        return out
    if lv == 'Never':
        out['stop'] = 'Archiving is Never: nothing moves by age'
        return out
    work, events, floor = AGES[lv]
    indexes = {}
    try:
        holds = _transaction_holds(root)
    except ValueError as error:
        out['stop'] = str(error)
        return out
    for family in FAMILIES + ('Memos',):
        if family in COORDINATION or (families and family not in families):
            continue
        base = root / family_dir(family)
        entries = [e for e in _scandir(base) if e.is_file() and e.name.endswith('.md')]
        names = [e.name for e in entries]
        names = [n for n in names if (RECORD_NAME.fullmatch(n) if family == 'Memos' else ID.fullmatch(n[:-3]))]
        # A family folder or record reached through a symbolic link may be another place (Secrets): never selected.
        linked = {e.name for e in entries if e.is_symlink()}
        if names and _fold(_project_rel(root, family_dir(family))[0] or '') != _fold(family_dir(family)):
            linked = set(names)

        def held(rel, name):
            why = _held(holds, rel) or ('reached through a symbolic link' if name in linked else '')
            if not why and family in INDEX_FAMILIES:
                why = _index_hold(root, rel, indexes)
            if why:
                out['held'].append((rel, why))
            return bool(why)
        if family == 'Notes':
            live = [n for n in names if not _stamped(base / n)]
            maximum = _max_notes(root)
            excess = live[:max(0, len(live) - maximum)] if maximum is not None else []
            for name in excess:
                rel = family_dir(family) + '/' + name
                if not held(rel, name):
                    out['items'].append((rel, family, 'beyond Max Notes ' + str(maximum)))
            continue
        keep = set(names[-floor:]) if family == 'Snapshots' else set(names[-SUPERVISION_KEEP:]) if family == 'Supervision' else set()
        for name in names:
            rel = family_dir(family) + '/' + name
            if name in keep:
                continue
            try:
                v = _fields(_header(_head(base / name).decode('utf-8', 'replace')))
            except OSError:
                out['held'].append((rel, 'unreadable'))
                continue
            if not _closed(family, v):
                continue
            when = _closed_on(v, name, family)
            if _held(holds, rel):
                out['held'].append((rel, _held(holds, rel)))
                continue
            if when is None:
                out['held'].append((rel, 'no closing date recorded'))
                continue
            days = work if family in WORK else events if family in EVENTS else 0
            if when >= cutoff if cutoff else (now - when).total_seconds() < days * 86400:
                continue
            if _has_support(base / name[:-3]):
                out['held'].append((rel, 'has a support folder of the same name; move both by hand'))
                continue
            if family == 'Followups' and not _reference_found(root, v.get('resolution-ref')):
                out['held'].append((rel, 'its resolution reference is not found'))
                continue
            if _ident(name) in named:
                out['held'].append((rel, 'named by ' + named[_ident(name)]))
                continue
            if held(rel, name):
                continue
            date = when.date().isoformat()
            reason = ('older than the newest %d, dated %s' % (floor, date) if family == 'Snapshots'
                      else 'older than the newest %d' % SUPERVISION_KEEP if family == 'Supervision'
                      else 'dated ' + date if family in EVENTS else 'closed ' + date)
            out['items'].append((rel, family, reason))
    return out


def _counts(items):
    counts = {}
    for _, family, *_ in items:
        counts[family] = counts.get(family, 0) + 1
    return ', '.join('%s %d' % (f, n) for f, n in sorted(counts.items()))


def _migration_pending(root):
    """The migration's one-line reason while an older layout remains; None when done or unknown."""
    try:
        spec = importlib.util.spec_from_file_location('axis_archive_migrate', Path(__file__).with_name('archive-migrate.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.pending(str(root))
    except Exception:
        return None


def _usable(root):
    """(archive folder, '') when files can move there now, else (None, one-line reason)."""
    base, why = archive_root(root)
    inside = archive_inside(root)
    if base is not None and inside and _protected(inside):
        return None, 'Archive Location ' + location(root) + ' is inside a record or protected folder; run the archive migration'
    if base is not None and _nested(root):
        return None, _nested(root)
    return base, why


def _never_moved(rel):
    """Whether rel lies in a place that is never archived, in any letter case or Unicode form."""
    rel = _fold(rel)
    return any(rel == p or rel.startswith(p + '/') for p in map(_fold, NEVER_MOVED))


def _lock(rel):
    """Whether rel is or lies in a lock."""
    return any(_fold(p).endswith('.lock') or _fold(p) == 'operation.lck' for p in rel.split('/'))


# Files the User keeps in the project folder under these names are the User's: a named request does not archive them.
USER_FILES = ('readme', 'license', 'licence', 'copying', 'notice')


def _git_host_hold(root, rel):
    """Why rel is never archived or brought back because of Git or the host, or None: Git's files of the project folder
    (.gitignore, .gitattributes, .gitmodules), the same names in a subfolder, and a host settings folder (.claude, .codex,
    .gemini, .openclaw), each in any letter case or Unicode form, including a path that lies inside the real folder a
    host settings folder links to within the project. rel is a project path as the disk spells it."""
    parts = [_fold(part) for part in rel.split('/')]
    git = [_fold(name) for name in GIT_FILES]
    if len(parts) == 1 and parts[0] in git:
        return 'a Git file of the project folder is never archived'
    if parts[0] in map(_fold, HOST_FOLDERS):
        return 'a host settings folder is never archived'
    if parts[-1] in git:
        return 'a Git file is never archived'
    try:
        here = os.path.realpath(Path(root) / rel)
        base = os.path.realpath(root)
        for name in HOST_FOLDERS:
            folder = Path(root) / name
            if folder.is_symlink():
                target = os.path.realpath(folder)
                if (Path(target).is_relative_to(base) and target != base and Path(here).is_relative_to(target)):
                    return 'a host settings folder is never archived'
    except (OSError, ValueError):
        pass
    return None


# ---- Files ---------------------------------------------------------------------------------------

def _plain(path):
    """os.lstat of path when it is an ordinary file with one name (no link, no second name of another file), else None."""
    try:
        info = os.lstat(path)
    except OSError:
        return None
    return info if stat.S_ISREG(info.st_mode) and info.st_nlink == 1 else None


def _replace(path, old, new):
    """Write new (bytes) over path when it still holds old; atomic, mode kept, read back. path must be an ordinary file;
    the part file beside it is created exclusively (never written through an existing name or link). Raises OSError
    with a one-line reason otherwise; nothing is written then."""
    path = Path(path)
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode):
        raise OSError(errno.EPERM, path.name + ' is a symbolic link or not an ordinary file; nothing written')
    if path.read_bytes() != old:
        return False
    part = path.with_name('.' + path.name + '.axis-part')
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0)
    try:
        fd = os.open(part, flags, 0o600)
    except FileExistsError:
        # A part file an interrupted write left: removed only when it is an ordinary file with one name.
        if _plain(part) is None:
            raise OSError(errno.EEXIST, part.name + ' is in the way (a link or not an ordinary file); remove it by hand; '
                          'nothing written') from None
        os.unlink(part)
        fd = os.open(part, flags, 0o600)
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(new)
        os.chmod(part, stat.S_IMODE(info.st_mode))
        if not stat.S_ISREG(os.lstat(path).st_mode):
            raise OSError(errno.EPERM, path.name + ' became a symbolic link or not an ordinary file; nothing written')
        os.replace(part, path)
    except BaseException:
        if _plain(part) is not None:
            os.unlink(part)
        raise
    return _plain(path) is not None and path.read_bytes() == new


def _index_entry(rel):
    """(index, link prefix, record timestamp) when rel is a Task or Snapshot record, else None."""
    for index, prefix, family in INDEXES:
        folder = family_dir(family) + '/'
        name = rel[len(folder):]
        if rel.startswith(folder) and '/' not in name and name.endswith('.md') and ID.fullmatch(name[:-3]):
            return index, prefix, name[:-3]
    return None


def _index_sections(text, prefix):
    """The index split at its '## ' headings, and for each section after the first the record timestamps of its own
    [Details...] links."""
    parts = re.split(r'(?m)(?=^## )', text)
    own = re.compile(r'\[Details\.\.\.\]\(' + re.escape(prefix) + r'(' + ID.pattern + r')\.md\)')
    return parts, [own.findall(section) for section in parts[1:]]


def _index_hold(root, rel, cache=None):
    """Why the index row of a Task or Snapshot could not be removed safely once it moves, or ''. Its row is the one
    section whose own [Details...] link names it. cache (a dict) keeps each index read once per round."""
    entry = _index_entry(rel)
    if entry is None:
        return ''
    index, prefix, ident = entry
    cache = {} if cache is None else cache
    if index not in cache:
        path = Path(root) / index
        try:
            if not os.path.lexists(path):
                cache[index] = ('', {})
            elif path.is_symlink():
                cache[index] = (index + ' is a symbolic link, so its row could not be removed', {})
            else:
                rows = {}
                for names in _index_sections(path.read_bytes().decode('utf-8'), prefix)[1]:
                    for name in names:
                        rows.setdefault(name, []).append(len(names))
                cache[index] = ('', rows)
        except (OSError, UnicodeError):
            cache[index] = (index + ' cannot be read, so its row could not be removed', {})
    why, rows = cache[index]
    rows = rows.get(ident, [])
    if why or len(rows) > 1:
        return why or 'two sections of ' + index + ' name it; keep one and archive again'
    if rows and rows[0] > 1:
        return 'its section of ' + index + ' names another record too; split the section and archive again'
    return ''


def _drop_index_rows(root, moved):
    """Remove the index section of each Task or Snapshot in moved that is now only in the archive folder: the one
    section whose own [Details...] link names it alone. Nothing else changes. Returns (sections removed, problems)."""
    root = Path(root)
    base, _ = archive_root(root)
    want = {}
    for rel in moved:
        entry = _index_entry(rel)
        if entry and base is not None and not _is_file(root / rel) and _is_file(base / rel):
            want.setdefault(entry[:2], set()).add(entry[2])
    dropped, problems = 0, []
    for (index, prefix), idents in sorted(want.items()):
        path = root / index
        if not os.path.lexists(path):
            continue
        try:
            old = path.read_bytes()
            parts, own = _index_sections(old.decode('utf-8'), prefix)
            kept = parts[:1] + [s for s, names in zip(parts[1:], own) if not (len(names) == 1 and names[0] in idents)]
            if len(kept) < len(parts) and not _replace(path, old, ''.join(kept).encode('utf-8')):
                raise OSError('changed while archiving')
        except (OSError, UnicodeError) as error:
            problems.append('index not updated: %s (%s); remove the rows of the moved records by hand'
                            % (index, getattr(error, 'strerror', None) or error))
            continue
        dropped += len(parts) - len(kept)
    return dropped, problems


def _moved_by_hand(root):
    """Task and Snapshot records whose own index section is the only one naming them, that are no longer in the project
    and lie at the same path in the archive folder: moved there by hand ([Practices > Archiving] > User's own moves). A
    Task counts only when its archived copy is Completed or Cancelled; an open one keeps its row."""
    root = Path(root)
    base, _ = archive_root(root)
    if base is None or not base.is_dir():
        return []
    out = []
    for index, prefix, family in INDEXES:
        path = root / index
        try:
            if path.is_symlink() or not path.is_file():
                continue
            own = _index_sections(path.read_bytes().decode('utf-8'), prefix)[1]
        except (OSError, UnicodeError):
            continue
        counts = {}
        for names in own:
            for name in names:
                counts[name] = counts.get(name, 0) + 1
        for names in own:
            if len(names) != 1 or counts[names[0]] != 1:
                continue
            rel = family_dir(family) + '/' + names[0] + '.md'
            if _is_file(root / rel) or os.path.lexists(root / rel) or _plain(base / rel) is None:
                continue
            if family == 'Tasks':
                status = (_fields(_header(_head(base / rel).decode('utf-8', 'replace'))).get('status') or '').casefold()
                if status not in ('completed', 'cancelled'):
                    continue
            out.append(rel)
    return out


def _add_index_row(root, rel):
    """Give a Task or Snapshot brought back its index row again. Returns the index path or ''."""
    root = Path(root)
    for index, prefix, family in INDEXES:
        folder = family_dir(family) + '/'
        name = rel[len(folder):]
        if not rel.startswith(folder) or '/' in name or not ID.fullmatch(name[:-3]):
            continue
        path = root / index
        try:
            old = path.read_bytes()
            text = old.decode('utf-8')
            detail = _head(root / rel).decode('utf-8', 'replace')
        except (OSError, UnicodeError):
            return ''
        link = '[Details...](' + prefix + name + ')'
        if '](' + prefix + name + ')' in text:
            return ''
        first = detail.split('\n', 1)[0].lstrip('#').strip()
        if family == 'Tasks':
            v = _fields(_header(detail))
            title = re.sub(r'^Task:\s*', '', first) or name[:-3]
            rows = ['## ' + title, '']
            for key, default in (('label', title), ('status', 'Unknown'), ('created', name[:-3]), ('updated', 'Unknown'),
                                 ('completed', 'N/A'), ('cancelled', 'N/A'), ('delivers', 'N/A'), ('initiative', None)):
                if v.get(key) or default:
                    rows.append(key + ': ' + (v.get(key) or default))
            row = '\n'.join(rows + ['', v.get('label') or title, link]) + '\n'
            new = text.rstrip('\n') + '\n\n' + row
        else:
            row = '## ' + name[:-3] + '\n\n' + (first or 'Snapshot') + '\n\n' + link + '\n\n'
            later = [m.start() for m in re.finditer(r'(?m)^## (' + ID.pattern + r')[ \t]*$', text) if m[1] > name[:-3]]
            new = text[:later[0]] + row + text[later[0]:] if later else text.rstrip('\n') + '\n\n' + row.rstrip('\n') + '\n'
        return index if _replace(path, old, new.encode('utf-8')) else ''
    return ''


def _count_files(base, seconds=3):
    """'N files', or 'over N files' when a slow folder (a cloud drive) takes longer than seconds."""
    total, deadline = 0, dt.datetime.now().timestamp() + seconds
    for folder, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in SKIP
                   and not _private_history((Path(folder) / d).relative_to(base).as_posix())]
        total += sum(1 for f in files if f not in SKIP)
        if dt.datetime.now().timestamp() > deadline:
            return 'over %d files' % total
    return '%d files' % total


def _main_session(root, session):
    """'' when session is a live Main session, else why not."""
    if not isinstance(session, str) or not ID.fullmatch(session):
        return 'give a Main Session ID'
    agents = Path(root) / '_Axis/Agents'
    if (agents / (session + '.kill')).exists():
        return 'session ' + session + ' has been stopped'
    try:
        first = (agents / (session + '.md')).read_text(encoding='utf-8').split('\n', 1)[0].strip()
    except OSError:
        return 'no Marker for session ' + session
    return '' if first == 'Main: session' else 'session ' + session + ' is not Main'


def _log(root, session, body):
    """Write one ordinary Log through startup-state.py record. Returns (path, '') or (None, reason)."""
    helper = Path(__file__).with_name('startup-state.py')
    try:
        r = subprocess.run([sys.executable, '-B', str(helper), '--root', str(root), 'record', '--session', session,
                            '--key-file', '_Axis/Secrets/session-keys/' + session + '.key', '--family', 'Logs'], input=body.encode('utf-8'), capture_output=True, timeout=120)
        out = json.loads(r.stdout.decode('utf-8', 'replace').strip().splitlines()[-1])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None, 'the Log helper could not run'
    if r.returncode == 0 and out.get('status') == 'created':
        return out['path'], ''
    return None, 'Log not written (' + str(out.get('code') or 'error') + ')'


# ---- Subcommands -----------------------------------------------------------------------------------

def state(root):
    """The ^status line and, when relevant, one line per finding."""
    root = Path(os.path.abspath(root))
    value = location(root)
    base, why = _usable(root)
    if base is None:
        lines = ['Archive: ' + value + ' - ' + ('not reachable on this computer' if 'not reachable' in why else why)]
    else:
        lines = ['Archive: %s - reachable - %s' % (value, _count_files(base) if base.is_dir() else '0 files')]
    pending = _migration_pending(root)
    if pending:
        lines.append('Old archive layout waiting for the migration: ' + pending)
    p = plan(root)
    if p['items']:
        lines.append('Waiting to move by age (%s): %s' % (p['level'], _counts(p['items'])))
    left = _left_behind(root, base)
    if left:
        lines.append('Files left in %s, which is not the archive folder: %d; compare them with the archive folder and '
                     'move them by hand.' % (DEFAULT, left))
    return lines


def _left_behind(root, base):
    """Files in the default in-project _Archive while the archive folder is elsewhere, as a setup that met a different
    file leaves them; 0 when _Archive is the archive folder or holds nothing."""
    folder = Path(root) / DEFAULT
    if folder.is_symlink() or not folder.is_dir():
        return 0
    if archive_inside(root) == DEFAULT or base is not None and base.exists() and _within(folder, base) and _within(base, folder):
        return 0
    total, deadline = 0, dt.datetime.now().timestamp() + 3
    for path, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP]
        total += sum(1 for f in files if f not in SKIP and f != '.gitkeep')
        if dt.datetime.now().timestamp() > deadline:
            break
    return total


def setup(root, value):
    """Set the archive folder; move the previous folder's files there. Returns (exit code, lines)."""
    root = Path(os.path.abspath(root))
    value = (value or '').strip()
    if value not in ('/', '~/'):
        value = value.rstrip('/')
    if not value or value in ('.', '~') or '\\' in value or '\0' in value or '..' in value.split('/'):
        return 1, ['Name the archive folder as a full path, a path beginning ~/ or one folder directly inside the project folder.']
    new = Path(os.path.abspath(_expand(root, value)))
    # Inside or outside is decided on the folders themselves (in_project): another spelling of a folder inside the
    # project (a link, letter case, Unicode form, another mount path) is that folder, named by its project path.
    rel = _inside(root, new)
    if _within(root, new):
        return 1, ['The archive folder cannot be the project folder or a folder that contains it.']
    if rel is not None:
        if _protected(rel):
            return 1, [rel + ' holds live records or protected files; choose another folder, such as _Archive.']
        if '/' in rel:
            return 1, [rel + ' is inside another folder: an archive folder inside the project is one folder directly in '
                       'the project folder, such as _Archive.']
        if new.exists() and not new.is_dir():
            return 1, [rel + ' is a file, not a folder.']
        # The Setting names the folder as the disk spells it, so Git, which matches letter case, finds the same folder.
        value = rel
        new = root / rel
    elif not new.is_dir():
        return 1, ['Folder not found on this computer: ' + value + '. Axis never creates a folder outside the project.']
    elif _linked(new):
        # Record writes refuse an archive folder reached through a link (startup-state.py), so setup never names one.
        return 1, [value + ' is reached through a symbolic link (' + _linked(new) + '); name the real folder: '
                   + os.path.realpath(new) + '. Nothing changed.']
    old_value = location(root)
    old, why = _usable(root)  # None for an unusable value: nothing to move from it
    if old is None and ('not reachable' in why or 'migration' in why):
        return 1, [why + '; connect it or run the migration first so its files can move. Nothing changed.']
    # The same folder spelled another way (a link, letter case) moves nothing: only the Setting changes.
    same = old is not None and old.exists() and new.exists() and _within(old, new) and _within(new, old)
    moving = old is not None and not same and old != new and old.is_dir()
    if moving and any(os.path.lexists(old / p) for p in ("_Axis/Channels", "_Axis/Submissions/_received")):
        return 1, ["Private channel history needs a separately approved and verified destination. Nothing changed."]
    if moving and (_within(old, new) or _within(new, old)):
        return 1, ['The new archive folder cannot be inside the current one, or the current one inside it.']
    why = _write_setting(root, value, check_only=True)
    if why:
        return 1, [why]
    tally = {'moved': 0, 'tidied': 0}
    left, history = [], []
    # Update and merge history in an archive folder inside the project stays where Git tracks it: the commit check
    # keeps transaction history (a move out of the project is a deletion it refuses), and archive.py never moves it.
    inside_old = moving and _inside(root, old) is not None
    if moving:
        for folder, dirs, files in os.walk(old):
            dirs[:] = sorted(d for d in dirs if d != '.git')
            for f in sorted(files):
                if f == '.DS_Store':
                    continue
                src = Path(folder) / f
                if inside_old and _transaction_history(src.relative_to(old).as_posix()):
                    history.append(src.relative_to(old).as_posix())
                    continue
                word = move_file(src, new / src.relative_to(old))
                if word in tally:
                    tally[word] += 1
                else:
                    left.append(word + ': ' + src.relative_to(old).as_posix())
    why = _write_setting(root, value)
    if why:
        lines = ['Moved %d file(s), but the Setting was not written: %s' % (tally['moved'], why)]
    else:
        lines = ['Archive Location: ' + value + '.']
        if moving:
            if not left and old.is_relative_to(root):
                _remove_empty(old)
            lines.append('Moved %d file(s) from %s; %d were already there.' % (tally['moved'], old_value, tally['tidied']))
    if history:
        lines.append('%d file(s) of update or merge history stay in %s, where Git keeps them: %s.'
                     % (len(history), old_value, ', '.join(history[:5]) + (' and %d more' % (len(history) - 5) if len(history) > 5 else '')))
    if left:
        # A file left behind is never silent: each is named, and the previous folder keeps it.
        lines.append('%d file(s) stay in %s (both kept):' % (len(left), old_value))
        lines += ['  ' + line for line in left[:50]] + (['  ... %d more' % (len(left) - 50)] if len(left) > 50 else [])
        if not why:
            lines.append('They stay in %s, which is no longer the archive folder: compare each with the file at the same '
                         'path in the new archive folder, keep one, and move or delete the other by hand.' % old)
    return (1 if left or why else 0), lines


def _transaction_history(rel):
    """True for a path under _Axis/Updates/ or _Axis/Merges/, in any letter case or Unicode form."""
    rel = _fold(rel)
    return any(rel.startswith(_fold(p) + '/') for p in ('_Axis/Updates', '_Axis/Merges'))


def _remove_empty(folder):
    for path, dirs, files in os.walk(folder, topdown=False):
        for f in files:
            if f == '.DS_Store':
                os.unlink(os.path.join(path, f))
        try:
            os.rmdir(path)
        except OSError:
            pass


def _linux_locked(path):
    """True when Linux reports path immutable or append-only (chattr +i or +a, which only root can set; os.stat does
    not show it). False elsewhere, and whenever the file system cannot say."""
    if not sys.platform.startswith('linux'):
        return False
    try:
        import fcntl
        fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
        try:
            size = 8 if sys.maxsize > 2 ** 32 else 4  # FS_IOC_GETFLAGS is _IOR('f', 1, long)
            flags = int.from_bytes(fcntl.ioctl(fd, 0x80006601 | size << 16, bytes(size))[:4], sys.byteorder)
        finally:
            os.close(fd)
        return bool(flags & 0x30)  # FS_IMMUTABLE_FL | FS_APPEND_FL
    except (OSError, ImportError, ValueError):
        return False


def _write_setting(root, value, check_only=False, name=SETTING):
    """Write one Setting's **Value:** in the Settings file; create the Archive Location section (the template's shape)
    after ### Archiving, or at the end, when absent. Returns '' or why not."""
    path = _settings_file(root)
    try:
        old = path.read_bytes()
        text = old.decode('utf-8')
    except (OSError, UnicodeError):
        return 'cannot read ' + path.relative_to(root).as_posix()
    part = path.with_name('.' + path.name + '.axis-part')
    if path.is_symlink():
        return path.relative_to(root).as_posix() + ' is a symbolic link; nothing written. Make it an ordinary file first.'
    if os.path.lexists(part) and _plain(part) is None:
        return (part.relative_to(root).as_posix() + ' is in the way (a link or not an ordinary file); remove it by hand. '
                'Nothing written.')
    if not os.access(path.parent, os.W_OK | os.X_OK):
        return path.parent.relative_to(root).as_posix() + '/ is not writable; nothing written.'
    # A locked Settings file (macOS and BSD flags, or the Windows read-only attribute) refuses the replace that writes
    # it, so setup would move every file and then fail to name the new folder: refuse before anything moves.
    locked = sum(getattr(stat, flag, 0) for flag in ('UF_IMMUTABLE', 'SF_IMMUTABLE', 'UF_APPEND', 'SF_APPEND'))
    if (getattr(os.stat(path), 'st_flags', 0) & locked or (os.name == 'nt' and not os.access(path, os.W_OK))
            or _linux_locked(path)):
        return path.relative_to(root).as_posix() + ' is locked; nothing written.'
    nl = '\r\n' if '\r\n' in text else '\n'
    found = list(re.finditer(r'^### ' + re.escape(name) + r'[ \t]*\r?\n.*?(?=^### |^## |\Z)', text, re.M | re.S))
    values = list(re.finditer(r'^\*\*Value:\*\*[^\r\n]*', found[0][0], re.M)) if len(found) == 1 else []
    if found and len(values) != 1:
        return 'the ' + name + ' Setting has no single Value line; fix it by hand'
    if found:
        new = text[:found[0].start() + values[0].start()] + '**Value:** ' + value + text[found[0].start() + values[0].end():]
    elif name != SETTING:
        return 'Settings has no ' + name + ' section'
    else:
        block = SECTION.format(value=value).replace('\n', nl)
        after = re.search(r'^### Archiving[ \t]*\r?\n.*?(?=^### |^## |\Z)', text, re.M | re.S)
        new = (text[:after.end()] + block + nl + text[after.end():] if after and after.end() < len(text)
               else text.rstrip('\r\n') + nl + nl + block)
    if check_only or new == text:
        return ''
    try:
        if not _replace(path, old, new.encode('utf-8')) or setting(root, name) != value:
            return 'Settings changed while writing; try again'
    except OSError as error:
        return path.relative_to(root).as_posix() + ' not written: ' + (error.strerror or type(error).__name__)
    return ''


def run(root, level=None, session=None, dry_run=False, **rule):
    """Move what plan lists; update the Task and Snapshot indexes; with a session, one Log. (exit code, lines)."""
    root = Path(os.path.abspath(root))
    if dry_run or (level is not None and archiving_level(root, level) is None):
        return plan_lines(root, level, **rule)
    try:
        _bound(rule.get('before'), False)
    except ValueError as error:
        return 2, [str(error) + '; nothing moved.']
    if session:
        why = _main_session(root, session)
        if why:
            return 2, [why + '; nothing moved.']
    lines = []
    if level is not None:
        why = _write_setting(root, archiving_level(root, level), name='Archiving')
        lines.append(why or 'Archiving level saved: ' + archiving_level(root, level) + '.')
    p = plan(root, level, **rule)
    base, why = _usable(root)
    pending = _migration_pending(root)
    stop = p['stop'] or (why and why + '; nothing moved') or (pending and 'Run the archive migration first (' + pending + '); nothing moved')
    if stop:
        return 0, lines + [stop + ('.' if not stop.endswith('.') else '')]
    done, problems = [], []
    for rel, family, _ in p['items']:
        word = to_archive(root, rel, host=True)
        (done if word in ('moved', 'tidied') else problems).append((rel, family, word))
    rows, index_problems = _drop_index_rows(root, [rel for rel, _, _ in done])
    # The rows of finished Tasks and of Snapshots that User moved to the archive folder by hand go in the same round.
    hand, hand_problems = _drop_index_rows(root, _moved_by_hand(root))
    index_problems += hand_problems
    summary = 'Moved %d file(s) to the archive folder%s.' % (len(done), ': ' + _counts(done) if done else '')
    if p['held']:
        summary += ' Held: %d.' % len(p['held'])
    lines += [word + ': ' + rel for rel, _, word in problems] + index_problems + [summary]
    if rows:
        lines.append('Index rows removed: %d.' % rows)
    if hand:
        lines.append('Index rows of records moved by hand removed: %d.' % hand)
    # Teams, their Jobs and Messages move through the coordination program, once per round, at the same level.
    ages = (not rule.get('before') and not rule.get('unnamed')
            and (not rule.get('families') or set(rule['families']) & set(COORDINATION)))
    moved, team_lines, team_problems = _coordination(root, session, p['level']) if ages else (0, [], [])
    lines += team_lines + team_problems
    if session and (done or problems or moved or team_problems or hand or hand_problems):
        body = ['Archive round: %d file(s) moved to the archive folder' % (len(done) + moved), '', 'by: Main Agent',
                'session: ' + session, '', 'Level: ' + p['level'] + '.'] + (
                ['Rule: ' + rule_text(**rule) + '.'] if rule_text(**rule) else []) + [summary] + (
                ['Index rows of records moved by hand removed: %d.' % hand] if hand else []) + team_lines
        body += ['- ' + word + ': ' + rel for rel, _, word in problems[:50]] + ['- ' + line for line in index_problems + team_problems[:50]]
        log, why = _log(root, session, '\n'.join(body) + '\n')
        lines.append('Log: ' + log if log else why)
    return (1 if problems or index_problems or team_problems else 0), lines


COORDINATION_TIMEOUT = 600


def _coordination_waiting(root):
    """Whether any Team, Job or Message file sits in the project for the coordination round to consider."""
    for rel in ('_Axis/Teams', '_Axis/Jobs', '_Axis/Messages'):
        for folder, dirs, files in os.walk(Path(root) / rel):
            if any(f not in ('.gitkeep', '.DS_Store') for f in files):
                return True
    return False


def _coordination(root, session, level):
    """Main's coordination round, `coordination.py archive-settled` at the round's level: settled Teams with their
    Jobs, finished Jobs without a Team, their Messages and closed Individual correspondence. Returns (files moved,
    report lines, conflict and failure lines). Nothing to consider runs nothing; a round that cannot run is one line
    and moves nothing."""
    if not _coordination_waiting(root):
        return 0, [], []
    if not session:
        return 0, ['Teams, Jobs and Messages: not moved; a round with --session (Main) moves them.'], []
    helper = Path(__file__).with_name('coordination.py')
    try:
        r = subprocess.run([sys.executable, '-B', str(helper), '--root', str(root), '--session', session,
                            '--key-file', '_Axis/Secrets/session-keys/' + session + '.key', 'archive-settled',
                            '--level', level], capture_output=True, timeout=COORDINATION_TIMEOUT)
        result = json.loads(r.stdout.decode('utf-8', 'replace').strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        return 0, ['Teams, Jobs and Messages: the coordination round did not finish within %d s; the next round goes on.'
                   % COORDINATION_TIMEOUT], []
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return 0, ['Teams, Jobs and Messages: the coordination round could not run; nothing moved.'], []
    if not isinstance(result, dict) or result.get('status') == 'error':
        code = result.get('code') if isinstance(result, dict) else None
        return 0, ['Teams, Jobs and Messages: not moved (%s).' % (code or 'coordination error')], []
    messages = result.get('messages') if isinstance(result.get('messages'), dict) else {}
    records = result.get('records') if isinstance(result.get('records'), dict) else {}
    individual = messages.get('individual') if isinstance(messages.get('individual'), dict) else {}
    counts, held, problems, notes = {'Messages': 0, 'Teams and Jobs': 0}, set(), [], []
    for family, rows in (('Messages', messages.get('teams')), ('Teams and Jobs', records.get('teams')),
                         ('Teams and Jobs', records.get('jobs'))):
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict):
                continue
            counts[family] += row['files'] if isinstance(row.get('files'), int) else 0
            if row.get('status') == 'held':
                held.add(str(row.get('team') or row.get('job')))
            problems += _problems(row)
    counts['Messages'] += len(individual.get('moved') or [])
    problems += _problems(individual)
    for part in (individual, records):
        if part.get('status') == 'held' and part.get('reason'):
            notes.append('Teams, Jobs and Messages held: ' + str(part['reason']) + '.')
    moved = sum(counts.values())
    found = ', '.join('%s %d' % (f, n) for f, n in sorted(counts.items()) if n)
    line = 'Teams, Jobs and Messages: moved %d file(s)%s.' % (moved, ': ' + found if found else '')
    if isinstance(result.get('placement_reactivated'), str):
        notes.append(result['placement_reactivated'])  # a re-activated coordination placement is reported, never hidden
    return moved, notes + [line + (' Held: %d.' % len(held) if held else '')], problems


def _problems(row):
    return ['conflict: ' + str(c) for c in row.get('conflicts') or []] + ['failed: ' + str(f) for f in row.get('failed') or []]


def plan_lines(root, level=None, **rule):
    root = Path(os.path.abspath(root))
    if level is not None and archiving_level(root, level) is None:
        return 2, ['Unknown level ' + level + '; use Never, Default or Aggressive.']
    try:
        p = plan(root, level, **rule)
    except ValueError as error:
        return 2, [str(error) + '.']
    base, why = _usable(root)
    lines = ['Level: %s. Archive: %s - %s.' % (p['level'], location(root), 'reachable' if base else why)]
    if rule_text(**rule):
        lines.append('Rule: ' + rule_text(**rule) + '.')
    if p['stop']:
        return 0, lines + [p['stop'] + '.']
    lines += ['move: %s (%s, %s)' % item for item in p['items']]
    lines += ['held: %s (%s)' % item for item in p['held']]
    lines.append('Would move %d file(s)%s. Held: %d.' % (len(p['items']), ': ' + _counts(p['items']) if p['items'] else '',
                                                        len(p['held'])))
    hand = _moved_by_hand(root) if base else []
    if hand:
        lines.append('Would remove the index rows of %d record(s) moved by hand: %s.' % (len(hand), ', '.join(hand[:5]) + (' and %d more' % (len(hand) - 5) if len(hand) > 5 else '')))
    pending = _migration_pending(root)
    if pending:
        lines.append('Run the archive migration first: ' + pending + '.')
    return 0, lines


OPEN = {'Ideas': 'an open Idea stays live', 'Memos': 'an open Memo stays live',
        'Followups': 'an open Follow-Up stays live (its terminal fields are not complete)',
        'Reminders': 'an open Reminder stays live (its terminal fields are not complete)'}


def _move_hold(root, rel, holds):
    """Why a named file stays in the project, or None: the holds of an archive round ([Practices > Archiving]), judged on
    rel as the disk spells it (_project_rel)."""
    if _never_moved(rel) or _lock(rel):
        return 'never archived'
    parts = [_fold(part) for part in rel.split('/')]
    if len(parts) == 1 and parts[0] in map(_fold, ENTRY_FILES):
        return 'an entry file is never archived'
    if len(parts) == 1 and parts[0].split('.')[0] in USER_FILES:
        return 'a top-level file of the User is never archived'
    held = _git_host_hold(root, rel)
    if held:
        return held
    if parts[0] == _fold('_Axis') and (len(parts) < 3 or parts[1] not in map(_fold, FAMILIES)):
        return 'only files in the record folders of _Axis/ are archived'
    if _held(holds, rel):
        return _held(holds, rel)
    if any((root / '/'.join(rel.split('/')[:i]) / n).exists() for i in range(1, rel.count('/') + 1)
           for n in ('AGENTS.md', '_Instructions/PROJECT.md')):
        return 'inside a nested Subproject'
    family = _family_of(rel)
    if family not in FAMILIES + ('Memos',):
        return None
    if family in COORDINATION:
        return 'Team, Job, Schedule and Message records move with their settled Team in an archive round'
    folder = family_dir(family) + '/'
    name = rel[len(folder):]
    if not rel.startswith(folder) or '/' in name or not _is_file(root / rel):
        return None
    if not (RECORD_NAME.fullmatch(name) if family == 'Memos' else name.endswith('.md') and ID.fullmatch(name[:-3])):
        return None
    try:
        v = _fields(_header(_head(root / rel).decode('utf-8', 'replace')))
    except OSError:
        return 'unreadable'
    word = re.match(r'[a-z]*', (v.get('status') or '').strip().lower())[0]
    if family == 'Tasks' and word in ('active', 'blocked'):
        return 'a ' + word.capitalize() + ' Task stays live'
    if family in OPEN and not _closed(family, v):
        return OPEN[family]
    if family == 'Followups' and not _reference_found(root, v.get('resolution-ref')):
        return 'its resolution reference is not found'
    if _has_support(root / folder / name[:-3]):
        return 'has a support folder of the same name; move both by hand'
    return _index_hold(root, rel) or None


def move(root, paths):
    """Archive named files now, with the holds of an archive round. One line per path; exit 1 when any did not move."""
    root = Path(os.path.abspath(root))
    base, why = _usable(root)
    if base is None:
        return 1, [why + '; nothing moved.']
    try:
        holds = _transaction_holds(root)
    except ValueError as error:
        return 1, [str(error) + '.']
    lines, failed, done = [], 0, []
    for raw in paths:
        rel = _safe_rel(raw)
        reason = None if rel else 'not a path inside the project'
        if rel:
            rel, reason = _project_rel(root, rel)
        reason = reason or _move_hold(root, rel, holds)
        if reason:
            lines.append('held: %s (%s)' % (raw, reason))
            failed += 1
            continue
        if not _is_file(root / rel) and _is_file(base / rel):
            lines.append('already archived: ' + rel)
            continue
        word = to_archive(root, rel, host=True)
        if word in ('moved', 'tidied'):
            done.append(rel)
        else:
            failed += 1
        lines.append(word + ': ' + rel)
    problems = _drop_index_rows(root, done)[1] if done else []
    return (1 if failed or problems else 0), lines + problems


def retrieve(root, path):
    """Bring one archived file back to its path in the project; never overwrites. (exit code, lines)."""
    root = Path(os.path.abspath(root))
    rel = _safe_rel(path)
    if rel is None:
        return 2, ['Give a path inside the project.']
    inside = archive_inside(root)
    if inside and rel.startswith(inside + '/'):
        rel = rel[len(inside) + 1:]
    if _is_file(root / rel):
        return 0, ['already in the project: ' + rel]
    hit = resolve(root, rel)
    if hit is None:
        return 1, ['not found: ' + rel + ' (where --path ' + rel + ' --git looks in Git history)']
    # An older layout's Archive/ folder is not part of the live path.
    dest = (_legacy_candidates(hit.rel) or [hit.rel])[0] if hit.where.startswith('legacy') else hit.rel
    if _is_file(root / dest):
        return 0, ['already in the project: ' + dest]
    # A file is brought back only to a place files are archived from, judged as the disk spells it.
    real, why = _project_rel(root, dest)
    if not why and (_never_moved(real) or _lock(real)):
        why = 'never archived'
    if not why:
        why = _git_host_hold(root, real) or ''
    if why:
        return 1, ['held: %s (%s)' % (dest, why)]
    dest = real
    family = dest.split('/')[1] if dest.startswith('_Axis/') else None
    if family is not None and _fold(family) in [_fold(x) for x in COORDINATION]:
        # Teams, Jobs, Schedules and Messages are read where they lie, never put back beside live work.
        try:
            data = hit.read_bytes()
        except OSError:
            data = b''
        return 0, ['shown, not brought back (' + family + ' stay in the archive folder): ' + hit.where + ': ' + hit.rel, '',
                   data[:65536].decode('utf-8', 'replace')]
    if family in ('Followups', 'Reminders'):
        try:
            data = hit.read_bytes()
        except OSError:
            data = b''
        if _closed(family, _fields(_header(data[:65536].decode('utf-8', 'replace')))):
            return 0, ['shown, not brought back (a closed record stays closed): ' + hit.where + ': ' + hit.rel, '',
                       data[:65536].decode('utf-8', 'replace')]
    word = move_file(hit.path, root / dest)
    lines = [word + ': ' + dest + ' (from ' + hit.where + ': ' + hit.rel + ')']
    if word in ('moved', 'tidied') and hit.where == 'archive' and archive_inside(root):
        _prune(archive_root(root)[0], hit.rel)
    if word == 'moved':
        try:
            index = _add_index_row(root, dest)
        except OSError as error:
            index = ''
            lines.append('Index row not added: ' + (error.strerror or type(error).__name__) + '.')
        if index:
            lines.append('Index row added to ' + index + '.')
        if dest.startswith('_Axis/Notes/') and _stamped(root / dest):
            lines.append('This Note is retired; note-restore brings back its subject.')
    return (0 if word in ('moved', 'tidied') else 1), lines


def _bound(value, end):
    if value is None:
        return None
    if ID.fullmatch(value):
        return _when(value)
    try:
        day = dt.datetime.strptime(value, '%Y-%m-%d').replace(tzinfo=UTC)
    except ValueError:
        raise ValueError('dates are yyyy-mm-dd or a record timestamp') from None
    return day + dt.timedelta(days=1) if end else day


def _family_of(rel):
    parts = rel.split('/')
    if parts[0] == '_Memos':
        return 'Memos'
    if parts[0] == '_Axis' and len(parts) > 2:
        return parts[2] if parts[1] == 'Archive' and len(parts) > 3 else parts[1]
    return None


def find(root, text='', since=None, until=None, family=None, body=False, history=False):
    """Search names and first lines in the archive folder (and the older in-project layout, and Notes retired in place).

    Returns (matches [(date, where, path, subject)] newest first, obsolete Notes left out, notes)."""
    root = Path(os.path.abspath(root))
    low, high = _bound(since, False), _bound(until, True)
    words = [w.casefold() for w in (text or '').split()]
    sources, notes = [], []
    base, why = archive_root(root)
    if base is not None and base.is_dir():
        sources.append(('archive', base, ''))
    elif base is None:
        notes.append(why + '; searched the project only.')
    for f in FAMILIES + ('Memos',):
        sources.append(('project', root / family_dir(f) / 'Archive', family_dir(f) + '/Archive'))
    sources.append(('project', root / '_Axis/Archive', '_Axis/Archive'))
    found, skipped = [], 0

    def files():
        for where, top, prefix in sources:
            sub = family_dir(family) if family and not prefix else ''
            start = top / sub if sub else top
            for folder, dirs, names in os.walk(start):
                dirs[:] = sorted(d for d in dirs if d not in SKIP
                                 and not _private_history((Path(folder) / d).relative_to(top).as_posix()))
                for n in sorted(names):
                    if n not in SKIP:
                        p = Path(folder) / n
                        yield where, p, '/'.join(x for x in (prefix, p.relative_to(top).as_posix()) if x)
        for p in sorted((root / '_Axis/Notes').glob('*.md')):
            if _stamped(p):
                yield 'project', p, p.relative_to(root).as_posix()

    for where, path, rel in files():
        if _private_history(rel):
            continue
        fam = _family_of(rel)
        if family and fam != family:
            continue
        ident = _ident(rel.rsplit('/', 1)[-1])
        when = _when(ident) if ident else None
        if (low or high) and (when is None or (low and when < low) or (high and when >= high)):
            continue
        try:
            head = _head(path, 4096)
            content = _head(path, 1 << 20).decode('utf-8', 'replace').casefold() if body and words else ''
        except OSError:
            continue
        first = next((ln.strip().lstrip('#').strip() for ln in head.decode('utf-8', 'replace').splitlines() if ln.strip()), '')
        hay = (rel + ' ' + first).casefold()
        if words and not all(w in hay for w in words) and not (content and all(w in content for w in words)):
            continue
        if fam == 'Notes' and head.startswith(OBSOLETE) and not history:
            skipped += 1
            continue
        found.append((when.date().isoformat() if when else '', where, rel, first[:120]))
    found.sort(key=lambda m: (m[0], m[2]), reverse=True)
    return found, skipped, notes


def find_lines(root, **terms):
    try:
        found, skipped, notes = find(root, **terms)
    except ValueError as error:
        return 2, [str(error)]
    lines = notes + ['%s: %s - %s' % (where, rel, subject) for _, where, rel, subject in found[:100]]
    tail = '%d found' % len(found) + (', newest 100 shown' if len(found) > 100 else '')
    if skipped:
        tail += '; %d obsolete Note(s) left out (--history includes them)' % skipped
    return 0, lines + [tail + '.']


def protected(root):
    """Recovery paths under _Temp/ that a Temp or Trash sweep must keep. Raises ValueError when unsure."""
    root = Path(os.path.abspath(root))
    out = set()

    def read(path):
        try:
            value = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            raise ValueError('unreadable recovery file ' + path.relative_to(root).as_posix())
        if not isinstance(value, dict):
            raise ValueError('invalid recovery file ' + path.relative_to(root).as_posix())
        return value

    for family, prefix, finished in (('Updates', 'Update-', 'completed.json'), ('Merges', 'Merge-', 'validated.json')):
        base = root / '_Axis' / family
        for directory in sorted(base.iterdir()) if base.is_dir() else []:
            if directory.name in ('.gitkeep', '.DS_Store', 'operation.lck', 'retired.json'):
                continue
            name = directory.relative_to(root).as_posix()
            if not ID.fullmatch(directory.name) or directory.is_symlink() or not directory.is_dir():
                raise ValueError('invalid recovery directory ' + name)
            view = directory
            if (directory / 'recovery.json').exists():
                pointer = read(directory / 'recovery.json').get('path')
                if pointer != '_Temp/' + prefix + directory.name:
                    raise ValueError('invalid recovery pointer in ' + name)
                view = root / pointer
                if view.exists():
                    out.add(pointer)
                elif (directory / finished).is_file():
                    continue
                else:
                    raise ValueError('missing protected recovery ' + pointer)
            if not (view / 'start.json').exists():
                continue
            value = read(view / 'start.json')
            if value.get('transaction') != directory.name:
                raise ValueError('invalid recovery identity in ' + name)
            if family == 'Merges':
                recovery = value.get('recovery')
                if recovery and recovery != '_Temp/MergeRecovery-' + directory.name:
                    raise ValueError('invalid merge recovery in ' + name)
                if recovery and (root / recovery).exists():
                    out.add(recovery)
            elif not ((view / 'consumed.json').exists() or ((view / 'rollback.json').exists() and (view / 'released.json').exists())):
                try:
                    inputs = list(value['plan']['source_checks']) + [c['staged'] for c in value['plan']['changes'] if c.get('staged')]
                except (KeyError, TypeError, AttributeError):
                    raise ValueError('unreadable update plan in ' + name)
                for item in inputs:
                    if not _safe_rel(item):
                        raise ValueError('unsafe staging path in ' + name)
                    if item.startswith('_Temp/'):
                        out.add('/'.join(item.split('/')[:2]))
    return sorted(out)


# ---- Notes: retire and restore ([Practices > Notes]) ---------------------------------------------

def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _lf(data):
    return data.replace(b'\r\n', b'\n')


def _stamp(original, subject, detail, width=80):
    header = re.match(rb'([^\r\n]+)(\r?\n)(\r?\n)', original)
    title = ('OBSOLETE - ' + subject)[:width].encode()
    return title + header[2] + header[3] + detail.encode() + header[3] * 2 + original[header.end():]


def _unstamp(stamped, meta):
    """The original bytes, or None when the stamp differs from its retirement Log."""
    data = stamped
    for link in reversed(meta.get('links') or []):
        for end in (b')', b' '):
            data = data.replace(b'](../' + link.encode() + end, b'](' + link.encode() + end)
    header = re.match(rb'([^\r\n]+)(\r?\n)(\r?\n)([^\r\n]+)\3\3', data)
    title = ('OBSOLETE - ' + meta['subject'])[:meta.get('width', 80)].encode()
    if not header or header[1] != title or header[4] != meta['detail'].encode():
        return None
    return meta['subject'].encode() + header[2] + header[3] + data[header.end():]


def _retirements(root, ident):
    """The recorded retirements of one Note (the JSON line of its Logs), in the project and the archive folder."""
    found = []
    for folder in ('_Axis/Logs', '_Axis/Logs/Archive'):
        for hit in iter_files(root, folder, '*.md'):
            try:
                first = _head(hit.path, 256).split(b'\n', 1)[0]
                if not first.startswith((b'Note retirement receipt: ', b'Note retired: ')) or ident.encode() not in first:
                    continue
                text = _head(hit.path).decode('utf-8', 'replace')
                value = json.loads(text.split('\nreceipt: ', 1)[1].split('\n', 1)[0])
            except (OSError, IndexError, ValueError):
                continue
            if isinstance(value, dict) and isinstance(value.get('subject'), str) and isinstance(value.get('detail'), str):
                found.append(value)
    return found


def _check(data, meta, key):
    """'exact', 'line endings' or '' for data against a retirement's {key}_sha256 (and its LF form)."""
    if _digest(data) == meta.get(key + '_sha256'):
        return 'exact'
    return 'line endings' if _digest(_lf(data)) in (meta.get(key + '_sha256'), meta.get(key + '_lf_sha256')) else ''


def note_retire(root, session, ident, reason, replacement=None, today=None):
    """Stamp a Note OBSOLETE and archive it (in place at Never or with no reachable folder). (exit code, line)."""
    root = Path(os.path.abspath(root))
    why = _main_session(root, session)
    if why:
        return 2, why + '; nothing changed.'
    if not ID.fullmatch(ident or ''):
        return 2, 'Give one Note identifier; nothing changed.'
    reason = (reason or '').strip()
    if not reason or any(ord(c) < 32 for c in reason):
        return 2, 'Give the retirement reason on one line; nothing changed.'
    rel = '_Axis/Notes/' + ident + '.md'
    live = root / rel
    if replacement is not None:
        other = root / ('_Axis/Notes/' + replacement + '.md')
        if not ID.fullmatch(replacement) or replacement == ident or not _is_file(other) or _stamped(other):
            return 1, 'The replacement must be another live Note; nothing changed.'
    if not _is_file(live):
        return 1, 'No live Note ' + ident + '; nothing changed.'
    if live.is_symlink():
        return 1, 'Note ' + ident + ' is a symbolic link; nothing changed.'
    try:
        holds = _transaction_holds(root)
    except ValueError as error:
        return 1, str(error).replace('nothing moves', 'nothing changed') + '.'
    if _held(holds, rel):
        return 1, 'Note ' + ident + ' is ' + _held(holds, rel) + '; nothing changed.'
    base, why = _usable(root)
    moving = archiving_level(root) != 'Never' and base is not None
    original = live.read_bytes()
    if original.startswith(OBSOLETE):
        if not moving:
            return 0, 'Note ' + ident + ' is already retired.'
        word = to_archive(root, rel)
        return (0 if word in ('moved', 'tidied') else 1), 'Note ' + ident + ' is already retired; archive: ' + word + '.'
    if moving and (base / rel).exists():
        return 1, 'The archive folder already holds ' + rel + '; nothing changed.'
    header = re.match(rb'([^\r\n]+)(\r?\n)(\r?\n)', original)
    try:
        subject = header[1].decode('utf-8') if header else None
    except UnicodeError:
        subject = None
    if subject is None:
        return 1, 'Note ' + ident + ' has no subject line followed by a blank line; nothing changed.'
    detail = 'obsolete: ' + (today or dt.datetime.now(UTC).date().isoformat()) + '; ' + reason
    if replacement:
        detail += '; replaced by Note ' + replacement
    stamped = _stamp(original, subject, detail)
    meta = {'subject': subject, 'detail': detail, 'links': [], 'moved': moving, 'width': 80,
            'original_sha256': _digest(original), 'original_lf_sha256': _digest(_lf(original)),
            'retired_sha256': _digest(stamped), 'retired_lf_sha256': _digest(_lf(stamped))}
    place = 'the archive folder' if moving else 'in place (' + ('Archiving is Never' if base is not None else why) + ')'
    body = ['Note retired: ' + ident, '', 'by: Main Agent', 'session: ' + session, '',
            'reason: ' + reason] + (['replacement: Note ' + replacement] if replacement else []) + [
            'place: ' + place, 'receipt: ' + json.dumps(meta, sort_keys=True).replace('](', r']\u0028')]
    log, failure = _log(root, session, '\n'.join(body) + '\n')
    if not log:
        return 2, failure + '; nothing changed.'
    try:
        stamped_now = _replace(live, original, stamped)
    except OSError:
        stamped_now = False
    if not stamped_now:
        return 1, 'Note ' + ident + ' changed while retiring; nothing changed, and ' + log + ' records no retirement.'
    line = 'Retired Note ' + ident + ': ' + reason
    if moving:
        word = to_archive(root, rel)
        if word not in ('moved', 'tidied'):
            return 1, line + '; stamped in place, archive: ' + word + '.'
    elif base is None:
        line += '; kept in place: ' + why
    return 0, line


def note_restore(root, session, ident):
    """Bring a retired Note back to the live folder with its original subject, verified by its retirement Log."""
    root = Path(os.path.abspath(root))
    why = _main_session(root, session)
    if why:
        return 2, why + '; nothing changed.'
    if not ID.fullmatch(ident or ''):
        return 2, 'Give one Note identifier; nothing changed.'
    rel = '_Axis/Notes/' + ident + '.md'
    hit = resolve(root, rel)
    if hit is None:
        return 1, 'Note ' + ident + ' not found.'
    stamped = hit.read_bytes()
    if not stamped.startswith(OBSOLETE):
        return 1, 'Note ' + ident + ' is not retired.'
    results = {}
    for exact in (True, False):
        for meta in _retirements(root, ident):
            match = _check(stamped, meta, 'retired')
            original = _unstamp(stamped, meta) if match and (match == 'exact') == exact else None
            check = _check(original, meta, 'original') if original is not None else ''
            if check:
                results[original] = check
        if results:
            break
    if len(results) != 1:
        return 1, 'No retirement Log matches Note ' + ident + ', or two disagree; nothing changed.'
    (original, check), = results.items()
    if hit.where != 'project':
        if _is_file(root / rel):
            return 1, rel + ' is occupied; nothing changed.'
        word = move_file(hit.path, root / rel)
        if word != 'moved':
            return 1, 'Bringing back Note ' + ident + ': ' + word + '.'
    try:
        restored = _replace(root / rel, stamped, original)
    except OSError as error:
        return 1, 'Note ' + ident + ' not restored: ' + (error.strerror or type(error).__name__) + '; it stays stamped at ' + rel + '.'
    if not restored:
        return 1, 'Note ' + ident + ' changed while restoring; it stays stamped at ' + rel + '.'
    verified = 'the restored bytes match the original' + (' apart from line endings' if check == 'line endings' else '')
    body = ['Note restored: ' + ident, '', 'by: Main Agent', 'session: ' + session, '',
            'from: ' + ('the live folder' if hit.where == 'project' else hit.where + ' ' + hit.rel), 'check: ' + verified]
    log, why = _log(root, session, '\n'.join(body) + '\n')
    return 0, 'Restored Note ' + ident + '.' + ('' if log else ' ' + why + '.')


# ---- Command line ------------------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(description='Axis archive folder: lookup, move by age, search, move back')
    p.add_argument('--root', default='.')
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('state', help='one line: where the archive is, whether reachable, how many files')
    s = sub.add_parser('setup', help='set the archive folder and move the previous one\'s files there')
    s.add_argument('--path', required=True)
    for name in ('plan', 'run'):
        c = sub.add_parser(name, help='what would move by age' if name == 'plan' else 'move by age')
        c.add_argument('--level')
        c.add_argument('--before', help='a rule round: closed before yyyy-mm-dd or a record timestamp')
        c.add_argument('--family', action='append', choices=FAMILIES + ('Memos',))
        c.add_argument('--unnamed', action='store_true', help='hold records the Instructions name')
        if name == 'run':
            c.add_argument('--session')
            c.add_argument('--dry-run', action='store_true')
    m = sub.add_parser('move', help='archive named files now')
    m.add_argument('--path', action='append', required=True)
    f = sub.add_parser('find', help='search names and first lines in the archive folder')
    f.add_argument('--text', action='append', default=[])
    f.add_argument('--since')
    f.add_argument('--until')
    f.add_argument('--family', choices=FAMILIES + ('Memos',))
    f.add_argument('--body', action='store_true')
    f.add_argument('--history', action='store_true')
    r = sub.add_parser('retrieve', help='bring one archived file back')
    r.add_argument('--path', required=True)
    w = sub.add_parser('where', help='say where a file is: project, archive, legacy, git or not found')
    w.add_argument('--path', required=True)
    w.add_argument('--git', action='store_true')
    for name in ('note-retire', 'note-restore'):
        n = sub.add_parser(name)
        n.add_argument('--session', required=True)
        n.add_argument('--id', required=True)
        if name == 'note-retire':
            n.add_argument('--reason', required=True)
            n.add_argument('--replacement')
    sub.add_parser('protected', help='recovery under _Temp/ that a sweep must keep')
    a = p.parse_args(argv)
    root = Path(os.path.abspath(a.root))
    code, lines = 0, []
    if a.cmd == 'where':
        hit = resolve(root, a.path, git=a.git)
        lines = ['not found: ' + a.path] if hit is None else [
            hit.where + ': ' + hit.rel + (' (commit ' + hit.commit[:12] + ')' if hit.commit else '')]
    elif a.cmd == 'state':
        lines = state(root)
    elif a.cmd == 'setup':
        code, lines = setup(root, a.path)
    elif a.cmd in ('plan', 'run'):
        rule = {'before': a.before, 'families': a.family, 'unnamed': a.unnamed}
        code, lines = plan_lines(root, a.level, **rule) if a.cmd == 'plan' else run(root, a.level, a.session, a.dry_run, **rule)
    elif a.cmd == 'move':
        code, lines = move(root, a.path)
    elif a.cmd == 'find':
        if not (a.text or a.since or a.until):
            code, lines = 2, ['Give words (--text), a date (--since, --until) or both.']
        else:
            code, lines = find_lines(root, text=' '.join(a.text), since=a.since, until=a.until, family=a.family,
                                     body=a.body, history=a.history)
    elif a.cmd == 'retrieve':
        code, lines = retrieve(root, a.path)
    elif a.cmd == 'note-retire':
        code, line = note_retire(root, a.session, a.id, a.reason, a.replacement)
        lines = [line]
    elif a.cmd == 'note-restore':
        code, line = note_restore(root, a.session, a.id)
        lines = [line]
    elif a.cmd == 'protected':
        try:
            found = protected(root)
            lines = ['protected: ' + x for x in found] + ['%d protected path(s).' % len(found)]
        except (ValueError, OSError) as error:
            code, lines = 2, ['Cannot list protected recovery: ' + str(error) + '. Sweep nothing under _Temp/.']
    print('\n'.join(lines))
    return code


if __name__ == '__main__':
    sys.exit(main())
