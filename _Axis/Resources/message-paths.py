#!/usr/bin/env python3
"""Physical Message locations, in the project and then in the archive folder. Placement is never evidence of record authority."""
import importlib.util
import os
from pathlib import Path
import re
import stat
ID = re.compile(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z\Z')
MESSAGES = '_Axis/Messages'
_ARCHIVE = []
# A file or folder in a Messages folder that is neither a record nor a Message folder (a .DS_Store, a stray note, a
# non-empty .gitkeep) is ignored by these scans and listed here for the caller to report (owner's direction of 29
# November 2026: tools ignore and report stray files, never fail on them; 3.36). A record-shaped name keeps every check.
IGNORED = []


def _ignore(path):
    if path not in IGNORED: IGNORED.append(path)


def archive_module():
    """The shared lookup (archive.py), or None: Messages are then read from the project alone."""
    if not _ARCHIVE:
        try:
            spec = importlib.util.spec_from_file_location('axis_archive', Path(__file__).with_name('archive.py'))
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        except Exception:
            module = None
        _ARCHIVE.append(module)
    return _ARCHIVE[0]


def bases(root, archived=True):
    """The Messages folder of the project, then its copy in the archive folder when that folder is reachable."""
    out = [Path(root) / MESSAGES]
    module = archive_module() if archived else None
    if module is not None:
        try: out += [base / MESSAGES for where, base in module.places(root) if where == 'archive']
        except Exception: pass
    return out


def directory(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode): raise ValueError('unsafe Message directory')
    return path


def folders(root, team=None, archived=True):
    for base in bases(root, archived):
        if not os.path.lexists(base): continue
        directory(base)
        yield base  # flat records: an older layout, and records left by adoption
        individual = base / 'Individual'
        if individual.exists(): yield directory(individual)
        teams = base / 'Teams'
        if teams.exists():
            directory(teams)
            for path in ([teams / team] if team else sorted(teams.iterdir())):
                if not path.exists(): continue
                if not ID.fullmatch(path.name):
                    if team: raise ValueError('invalid Message Team directory')
                    if path.name != '.gitkeep': _ignore(path)
                    continue
                yield directory(path)


def same_file(project, archived):
    """An archived copy that repeats a project file byte for byte, as an interrupted move leaves it."""
    try:
        return archived.stat().st_size == project.stat().st_size and archived.read_bytes() == project.read_bytes()
    except OSError:
        return False


def paths(root, team=None, archived=True):
    seen = set(); twins = mirror(root, archived)
    for folder in folders(root, team, archived):
        for path in sorted(folder.iterdir()):
            if path.name=='.gitkeep':
                info=path.lstat()
                if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size!=0:_ignore(path)
                continue
            if not path.name.endswith('.md'):continue
            if not ID.fullmatch(path.stem):
                _ignore(path);continue
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1: raise ValueError('unsafe Message record')
            if path in seen: continue
            seen.add(path)
            twin = twins(path)
            # Cloud placeholders in the archive folder are made local explicitly, never hydrated by a scan.
            if twin is not None and getattr(info, 'st_flags', 0) & getattr(stat, 'SF_DATALESS', 0x40000000): raise ValueError('history-unavailable')
            if twin is not None and twin in seen:
                if not same_file(twin, path): raise ValueError('record-collision')
                continue
            yield path


def mirror(root, archived=True):
    """A function giving the project path an archived Message file mirrors, or None for a project file."""
    local = Path(root) / MESSAGES; archive = bases(root, archived)[1:]
    def twin(path):
        for base in archive:
            try: return local / path.relative_to(base)
            except ValueError: continue
        return None
    return twin


def resolve(root, ident):
    if not ID.fullmatch(ident): raise ValueError('invalid Message identity')
    matches = []; twins = mirror(root)
    for folder in folders(root):
        path = folder / (ident + '.md')
        if not os.path.lexists(path): continue
        twin = twins(path)
        if twin is not None and twin in matches:
            if not same_file(twin, path): raise ValueError('Message missing or duplicate')
            continue
        matches.append(path)
    if len(matches) != 1: raise ValueError('Message missing or duplicate')
    path = matches[0]; info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1: raise ValueError('unsafe Message record')
    return path


def archived_team(root, team):
    """True when a Team's Messages have left the project for the archive folder."""
    if os.path.lexists(Path(root) / MESSAGES / 'Teams' / team): return False
    return any(os.path.isdir(base / 'Teams' / team) for base in bases(root)[1:])


def destination(root, team=None):
    base = Path(root) / MESSAGES
    directory(base)
    if team is not None and not ID.fullmatch(team): raise ValueError('invalid Message Team identity')
    # Late retained results go to Main's Individual queue without reopening the Team.
    if team and archived_team(root, team): team = None
    parts = ['Teams', team] if team else ['Individual']
    path = base
    for part in parts:
        path = path / part
        try: path.mkdir()
        except FileExistsError: pass
        directory(path)
    return path.relative_to(root).as_posix()


def alias(root,name):
    """Resolve former record/support addresses by the unchanged globally unique ID."""
    parts=name.split('/')
    if parts[:2]!=['_Axis','Messages']:return None
    for index,part in enumerate(parts[2:],2):
        ident=part[:-3] if part.endswith('.md') else part
        if not ID.fullmatch(ident):continue
        # Teams/{id} is the routing container, not the record's support identity.
        if index>0 and parts[index-1]=='Teams':continue
        try: record=resolve(root,ident)
        except ValueError: return None
        target=record if part.endswith('.md') else record.with_suffix('')
        if index+1<len(parts):target=target.joinpath(*parts[index+1:])
        try: return target.relative_to(root).as_posix()
        except ValueError: return None  # archived outside the project: not a project path
    return None
