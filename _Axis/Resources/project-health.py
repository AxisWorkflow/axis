#!/usr/bin/env python3
"""Measure an Axis project's weight and upkeep for ^fix and ^audit, read-only.

python3 _Axis/Resources/project-health.py --root . [--format text|json] [--top N]
    [--large-bytes N] [--time-limit SECONDS] [--now yyyy.mm.dd.hh.mm.ss.xxxZ]

Standard library only. It opens files for reading and never writes, renames or deletes. It never
enters _Axis/Secrets/, a Subproject or a name ending _X, never follows a symbolic link, never reads
inside .git (it only adds up sizes) and never prints a path outside the project. Archived records are
counted from the archive folder ([Settings > Archive Location]) through the shared lookup, archive.py;
when that folder is not reachable it says so once and counts the project alone. A file or folder it
does not understand is reported and skipped; a section cut short by the time limit is marked partial.
Exit status 0 means it ran; findings never change it. Exit status 2 means bad arguments.
"""
import argparse
import datetime as dt
import importlib.util
import json
import os
import re
import stat
import sys
import time

SCHEMA = 1
TS = r'\d{4}\.\d{2}\.\d{2}\.\d{2}\.\d{2}\.\d{2}\.\d{3}Z'
TS_RE = re.compile(TS)
RECORD_RE = re.compile(r'^(' + TS + r')\.md$')
TS_NAME_RE = re.compile(r'^' + TS + r'$')
KILL_RE = re.compile(r'^(' + TS + r')\.kill$')
MEMO_RE = re.compile(r'^(' + TS + r') - .+\.md$')
LEGACY_MEMO_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})[ _-].*\.md$')
TRASH_RE = re.compile(r'^(\d{4}-\d{2}-\d{2})--')
DATED_NAME_RE = re.compile(r'^\d{4}[.\-_]\d{2}[.\-_]\d{2}')
ISO_DATE_RE = re.compile(r'\b(?:19|20)\d{2}-\d{2}-\d{2}\b')
MONTHS = 'January|February|March|April|May|June|July|August|September|October|November|December'
LONG_DATE_RE = re.compile(r'\b(?:\d{1,2} (?:' + MONTHS + r')(?: (?:19|20)\d{2})?|(?:' + MONTHS + r') \d{1,2}, (?:19|20)\d{2})\b')
OS_METADATA = {'.DS_Store', 'Thumbs.db', 'desktop.ini', 'Desktop.ini', 'Icon\r', '.localized', '.directory'}
FAMILIES = ['Logs', 'Tasks', 'Snapshots', 'Notes', 'Ideas', 'Followups', 'Reminders', 'CX', 'Audit',
            'Reviews', 'Supervision', 'Teams', 'Messages', 'Jobs', 'Schedules']
COMPANION_FAMILIES = {'Teams', 'Jobs', 'Messages'}
PRODUCT_FILES = ['PROJECT.md', 'PLAN.md', 'INITIATIVES.md', 'TASKS.md', 'GUIDANCE.md', 'SETTINGS.md',
                 'MINDSET.md', 'DIRECTIVES.md']
START_INSTRUCTIONS = ['GUIDANCE', 'PROJECT.md', 'MINDSET.md', 'DIRECTIVES.md', 'PLAN.md', 'TASKS.md']
START_AXIS = ['AGENTS.md', '_Axis/Resources/Load-Starting-Context.md', '_Axis/Resources/Starting-Context.md',
              '_Axis/Roles/Main.md']
CORE_SOURCES = ['_Axis/PRACTICES.md', '_Axis/Practices/References.md', '_Axis/Practices/Markers.md',
                '_Axis/PRINCIPLES.md', '_Axis/RULES.md', '_Axis/Practices/Flags.md']
START_WORDS = re.compile(r'session start|at start|start-up|startup|when you start|every session|'
                         r'immediately after reading', re.I)
MD_PATH_RE = re.compile(r'`([^`\s]+\.md)`')
# The rough lines the diagnosis uses. They guide the owner's decision; none is a limit.
LINES = {
    'instructions_bytes': 100 * 1024,      # Instructions over about 100 KB: a Team may be warranted
    'instruction_file_bytes': 30 * 1024,   # one Instructions file over 30 KB reads as long
    'instruction_record_ids': 50,          # record identifiers in the Instructions: history to clean
    'owner_start_bytes': 100 * 1024,       # what the project adds to an agent's start reading
    'open_tasks': 50,                      # more than about 50 open Tasks
    'active_stale_days': 7,
    'blocked_stale_days': 14,
    'finished_days': 30,                   # finished work older than this waits to be put away
    'live_record_days': 90,                # live Logs and other settled records older than this
    'snapshot_entries': 10,
    'supervision_live': 30,
    'tracking_days': 7,
    'marker_hours': 24,
    'kill_hours': 1,
    'lock_hours': 1,
    'trash_days': 2,
    'temp_bytes': 1024 ** 3,
    'temp_files': 10000,
}


class Clock:
    def __init__(self, limit):
        self.deadline = time.monotonic() + limit if limit and limit > 0 else None

    def out(self):
        return self.deadline is not None and time.monotonic() > self.deadline


def parse_ts(value):
    try:
        return dt.datetime.strptime(value[:23], '%Y.%m.%d.%H.%M.%S.%f').replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def parse_date(value):
    try:
        return dt.datetime.strptime(value, '%Y-%m-%d').replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def days(now, when):
    return None if when is None else (now - when).total_seconds() / 86400.0


def fmt_bytes(n):
    if n is None:
        return 'not measured'
    if n < 1024:
        return '%d bytes' % n
    if n < 1024 ** 2:
        return '%d KB' % round(n / 1024.0)
    if n < 1024 ** 3:
        return '%.1f MB' % (n / 1024.0 ** 2)
    return '%.1f GB' % (n / 1024.0 ** 3)


def load_module(name, filename):
    """An Axis helper beside this file (archive.py, archive-migrate.py), or None when it is absent or cannot load."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    if not os.path.isfile(path):
        return None
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except Exception:
        return None


class Health:
    def __init__(self, root, now, top, large, clock):
        self.root = os.path.abspath(root)
        self.now = now
        self.top = top
        self.large = large
        self.clock = clock
        self.skipped = []
        self.strays = []
        self.findings = []
        self.protected_skipped = 0
        self.symlinks = 0
        self.live_notes = None
        self.lookup = load_module('axis_archive', 'archive.py')
        self.archive_base, self.archive_reason = None, 'archive.py could not load'
        if self.lookup is not None:
            try:
                self.archive_base, self.archive_reason = self.lookup.archive_root(self.root)
            except Exception as e:
                self.archive_base, self.archive_reason = None, 'archive.py failed (%s)' % e.__class__.__name__

    # -- paths ------------------------------------------------------------------------------
    def p(self, rel):
        return os.path.join(self.root, *rel.split('/')) if rel else self.root

    def lstat(self, rel):
        try:
            return os.lstat(self.p(rel))
        except OSError:
            return None

    def is_file(self, rel):
        s = self.lstat(rel)
        return bool(s and stat.S_ISREG(s.st_mode))

    def is_dir(self, rel):
        s = self.lstat(rel)
        return bool(s and stat.S_ISDIR(s.st_mode))

    def size(self, rel):
        s = self.lstat(rel)
        return s.st_size if s and stat.S_ISREG(s.st_mode) else None

    def listdir(self, rel):
        try:
            return sorted(os.listdir(self.p(rel)))
        except FileNotFoundError:
            return None
        except OSError as e:
            self.skip(rel, 'unreadable folder (%s)' % e.__class__.__name__)
            return None

    def plain(self, rel):
        """True when rel is a plain file reached through plain folders: no component is a link, none is _Axis/Secrets."""
        parts = rel.split('/')
        if [x.casefold() for x in parts[:2]] == ['_axis', 'secrets']:
            return False
        cur, s = self.root, None
        for i, x in enumerate(parts):
            cur = os.path.join(cur, x)
            try:
                s = os.lstat(cur)
            except OSError:
                return False
            if stat.S_ISLNK(s.st_mode) or (i < len(parts) - 1 and not stat.S_ISDIR(s.st_mode)):
                return False
        return bool(s and stat.S_ISREG(s.st_mode))

    def read_archived(self, rel, limit):
        """The start of a file in the archive folder (rel is its project-relative path), read through the shared
        lookup; None when unreadable."""
        try:
            path = os.path.join(str(self.archive_base), *rel.split('/'))
            return self.lookup.Found('archive', rel, path).read_bytes()[:limit * 4].decode('utf-8', 'replace')[:limit]
        except Exception:
            return None

    def read(self, rel, limit=None):
        if not self.plain(rel):
            self.skip(rel, 'not a plain file inside the project, not read')
            return None
        try:
            with open(self.p(rel), 'r', encoding='utf-8', errors='replace') as f:
                return f.read(limit) if limit else f.read()
        except OSError as e:
            self.skip(rel, 'unreadable file (%s)' % e.__class__.__name__)
            return None

    def skip(self, rel, reason):
        # One entry per path: an unreadable folder met by several sections is named once, with the first reason.
        if any(item['path'] == rel for item in self.skipped):
            return
        self.skipped.append({'path': rel, 'reason': reason})

    def stray(self, rel, kind):
        self.strays.append({'path': rel, 'kind': kind})

    def find(self, key, level, says, treatment, measure=None):
        self.findings.append({'key': key, 'level': level, 'says': says, 'treatment': treatment,
                              'measure': measure})

    @staticmethod
    def protected(name):
        return name.endswith('_X') or os.path.splitext(name)[0].endswith('_X')

    @staticmethod
    def owner_file(rel):
        """False for Axis's own shipped files under _Axis/, which the owner does not maintain."""
        parts = rel.split('/')
        return parts[0] != '_Axis' or len(parts) < 3 or parts[1] in FAMILIES

    def is_subproject(self, rel):
        return bool(rel) and self.is_file(rel + '/AGENTS.md') and self.is_dir(rel + '/_Axis')

    # -- the archive folder (the project's layout; read through the shared lookup) -------------
    def archived(self, rel_dir, pattern='*.md'):
        """Files below rel_dir in the archive folder, as (project-relative path, bytes); [] when it is not reachable."""
        if self.lookup is None or self.archive_base is None:
            return []
        out = []
        try:
            for f in self.lookup.iter_files(self.root, rel_dir, pattern, recursive=True):
                if f.where != 'archive' or self.protected(f.rel.rsplit('/', 1)[-1]):
                    continue
                try:
                    s = os.lstat(f.path)
                except OSError:
                    continue
                if stat.S_ISREG(s.st_mode):
                    out.append((f.rel, s.st_size))
        except Exception as e:
            self.skip(rel_dir, 'archive folder unreadable (%s)' % e.__class__.__name__)
        return out

    def find_detail(self, rel):
        """Where a linked file is: 'project', 'archive' (the lookup's legacy step included), 'unverified' when it is not
        in the project and the archive folder is not reachable, or None when it is not found."""
        if self.is_file(rel):
            return 'project'
        hit = None
        if self.lookup is not None:
            try:
                hit = self.lookup.resolve(self.root, rel)
            except Exception:
                hit = None
        if hit is not None:
            return 'project' if hit.where in ('project', 'legacy-project') else 'archive'
        return 'unverified' if self.archive_base is None else None

    # -- settings and layout ----------------------------------------------------------------
    def layout(self):
        places = [f for f in ('_Instructions', '_Config') if self.is_dir(f)]
        if self.is_file('_Axis/PROJECT.md') or self.is_file('_Axis/TASKS.md'):
            places.append('_Axis')
        folder = places[0] if places else None
        guidance = None
        if folder:
            for name in ('GUIDANCE.md', 'INSTRUCTIONS.md'):
                if self.is_file(folder + '/' + name):
                    guidance = name
                    break
        self.folder, self.guidance = folder, guidance
        # An earlier place counts only while it holds one of the eight files under its old name: a _Config/ that the
        # move left holding only a .DS_Store has nothing the next start would move.
        places = [f for f in places if f == '_Instructions' or any(
            self.is_file(f + '/' + ('INSTRUCTIONS.md' if n == 'GUIDANCE.md' else n)) for n in PRODUCT_FILES)]
        out = {'instructions_folder': folder, 'guidance_file': guidance, 'places': places,
               'axis_project': self.is_dir('_Axis')}
        if not out['axis_project']:
            self.skip('_Axis', 'no _Axis folder: this does not look like an Axis project')
        if len(places) > 1:
            self.find('instructions-two-places', 'act',
                      'Project files exist in more than one place: ' + ', '.join(p + '/' for p in places),
                      'the next start moves them; ^fix repair reports what is left', places)
        return out

    def settings(self):
        values = {}
        if not self.folder or not self.is_file(self.folder + '/SETTINGS.md'):
            return values
        text = self.read(self.folder + '/SETTINGS.md') or ''
        for m in re.finditer(r'^### +(.+?)\s*$(.*?)(?=^### |\Z)', text, re.M | re.S):
            v = re.search(r'^\*\*Value:\*\*\s*(.*?)\s*$', m.group(2), re.M)
            if v:
                values[m.group(1).strip()] = v.group(1).strip()
        # Ambiguous Note settings use the same fallback as the startup survey.
        for name in ('Max Notes', 'Startup Note Subjects'):
            sections = re.findall(r'^### ' + name + r'[ \t]*\n(.*?)(?=^##+ |\Z)', text, re.M | re.S)
            fields = re.findall(r'^\*\*Value:\*\*[ \t]*([^\n]*)$', sections[0], re.M) if len(sections) == 1 else []
            values[name] = fields[0].strip() if len(fields) == 1 else ''
        return values

    # -- text measures ----------------------------------------------------------------------
    def text_measure(self, rel):
        n = self.size(rel)
        if n is None:
            return None
        text = self.read(rel) or ''
        return {'path': rel, 'bytes': n, 'lines': text.count('\n') + (1 if text and not text.endswith('\n') else 0),
                'record_ids': len(TS_RE.findall(text)),
                'dates': len(ISO_DATE_RE.findall(text)) + len(LONG_DATE_RE.findall(text))}

    def instructions(self):
        out = {'folder': self.folder, 'files': [], 'other': [], 'total_bytes': 0, 'record_ids': 0}
        if not self.folder:
            self.skip('_Instructions', 'no Instructions folder found (_Instructions/, _Config/ or _Axis/)')
            return out
        if self.folder == '_Axis':
            names = [n for n in PRODUCT_FILES + ['INSTRUCTIONS.md', 'PRIORITIES.md'] if self.is_file('_Axis/' + n)]
        else:
            names = self.listdir(self.folder) or []
        for name in names:
            rel = self.folder + '/' + name
            if self.protected(name):
                self.protected_skipped += 1
                continue
            s = self.lstat(rel)
            if s is None:
                continue
            if stat.S_ISLNK(s.st_mode):
                self.symlinks += 1
                self.skip(rel, 'symbolic link not followed')
                continue
            if name == '.gitkeep':
                continue
            if name in OS_METADATA or name.startswith('._'):
                self.stray(rel, 'system file')
                continue
            if stat.S_ISDIR(s.st_mode):
                out['other'].append(rel + '/')
                self.skip(rel + '/', 'folder inside the Instructions, not measured')
                continue
            if not name.endswith('.md'):
                out['other'].append(rel)
                self.skip(rel, 'not a Markdown file, not measured')
                continue
            m = self.text_measure(rel)
            if m is None:
                continue
            m['shipped'] = name in PRODUCT_FILES or name == 'INSTRUCTIONS.md'
            out['files'].append(m)
            out['total_bytes'] += m['bytes']
            out['record_ids'] += m['record_ids']
        out['files'].sort(key=lambda m: -m['bytes'])
        if out['total_bytes'] > LINES['instructions_bytes']:
            self.find('instructions-heavy', 'act', 'The Instructions total %s, over the rough line of about 100 KB'
                      % fmt_bytes(out['total_bytes']), '^fix clean, ^fix validate or ^renew', out['total_bytes'])
        long_files = [m for m in out['files'] if m['bytes'] > LINES['instruction_file_bytes']]
        if long_files:
            self.find('instruction-files-long', 'consider', 'Long Instructions files: ' + ', '.join(
                '%s %s' % (m['path'].split('/')[-1], fmt_bytes(m['bytes'])) for m in long_files),
                '^fix clean', [m['path'] for m in long_files])
        if out['record_ids'] > LINES['instruction_record_ids']:
            self.find('instruction-history', 'consider', 'The Instructions carry %d record identifiers, a sign of '
                      'history kept in rules' % out['record_ids'], '^fix clean', out['record_ids'])
        return out

    # -- start reading ----------------------------------------------------------------------
    def overlay_path(self):
        if not self.folder or not self.is_file(self.folder + '/PROJECT.md'):
            return None
        text = self.read(self.folder + '/PROJECT.md') or ''
        m = re.search(r'<!-- axis:project-overlay:begin -->(.*?)<!-- axis:project-overlay:end -->', text, re.S)
        if not m:
            return None
        v = re.search(r'^project-overlay-path:\s*(\S+)\s*$', m.group(1), re.M)
        return v.group(1) if v else None

    def inside(self, rel):
        if not rel or rel.startswith('/') or '\\' in rel or re.match(r'^[A-Za-z]:', rel):
            return None
        parts = [x for x in rel.split('/') if x not in ('', '.')]
        if not parts or '..' in parts:
            return None
        if any(self.protected(x) for x in parts):
            return None
        rel = '/'.join(parts)
        return rel if self.plain(rel) else None

    def note_files(self, folder):
        if not self.is_dir('_Axis') or not self.is_dir('_Axis/Notes') or not self.is_dir(folder):
            return []
        return [n for n in self.listdir(folder) or [] if RECORD_RE.fullmatch(n) and self.is_file(folder + '/' + n)]

    def notes_in_live_folder(self):
        if self.live_notes is None:
            names, obsolete = [], 0
            for name in self.note_files('_Axis/Notes'):
                prefix = self.read('_Axis/Notes/' + name, 11)
                if prefix == 'OBSOLETE - ':
                    obsolete += 1
                elif prefix is not None:
                    names.append(name)
            self.live_notes = names, obsolete
        return self.live_notes

    @staticmethod
    def note_number(settings, name, default=None):
        value = settings.get(name, '')
        if re.fullmatch(r'[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+', value):
            digits = value.replace(',', '').lstrip('0') or '0'
            number = int(digits) if len(digits) <= 6 else 100001
            if name == 'Startup Note Subjects' or number <= 100000:
                return number
        return default

    def start_read(self, settings):
        groups = {'axis': [], 'instructions': [], 'records': [], 'named': []}
        seen = set()

        def add(group, rel, note=None, measure=None):
            if rel in seen:
                return
            m = measure or self.text_measure(rel)
            if m is None:
                return
            seen.add(rel)
            item = {'path': rel, 'bytes': m['bytes'], 'record_ids': m.get('record_ids', 0)}
            if note:
                item['note'] = note
            groups[group].append(item)

        for rel in START_AXIS:
            if rel.endswith('Starting-Context.md') and not rel.endswith('Load-Starting-Context.md') \
                    and not self.is_file(rel):
                for src in CORE_SOURCES:
                    add('axis', src, 'read directly because the compiled start file is missing')
                continue
            add('axis', rel)
        if self.folder:
            for name in START_INSTRUCTIONS:
                name = self.guidance if name == 'GUIDANCE' else name
                if name and self.is_file(self.folder + '/' + name):
                    add('instructions', self.folder + '/' + name)
        if self.is_file('_Axis/SNAPSHOTS.md'):
            add('records', '_Axis/SNAPSHOTS.md', 'the whole index; startup reads its newest entries')
        notes, _ = self.notes_in_live_folder()
        if notes:
            total = 0
            maximum = self.note_number(settings, 'Max Notes')
            limit = self.note_number(settings, 'Startup Note Subjects', 250)
            limit = min(limit, maximum if maximum is not None else 5000)
            newest = sorted(notes, reverse=True)[:limit]
            for n in newest:
                first = (self.read('_Axis/Notes/' + n, 200) or '').split('\n', 1)[0]
                if not first.startswith('OBSOLETE - '):
                    total += len(first.encode('utf-8')) + 1
            add('records', '_Axis/Notes/', 'newest %d of %d live Notes' % (len(newest), len(notes)),
                {'path': '_Axis/Notes/', 'bytes': total, 'record_ids': 0})
        sources = []
        overlay = self.overlay_path()
        if overlay:
            rel = self.inside(overlay)
            if rel:
                add('named', rel, 'project overlay declared in PROJECT.md')
                sources.append(rel)
            else:
                self.skip(self.folder + '/PROJECT.md', 'the declared project overlay is not a file inside the project')
        if self.folder and self.guidance:
            sources.insert(0, self.folder + '/' + self.guidance)
        for src in sources:
            for line in (self.read(src) or '').splitlines():
                if not (re.search(r'\bread\b', line, re.I) and START_WORDS.search(line)):
                    continue
                for path in MD_PATH_RE.findall(line):
                    rel = self.inside(path[2:] if path.startswith('./') else path)
                    if rel:
                        add('named', rel, 'named for reading at start in ' + src)
        out = {k: v for k, v in groups.items()}
        out['bytes'] = {k: sum(i['bytes'] for i in v) for k, v in groups.items()}
        out['total_bytes'] = sum(out['bytes'].values())
        out['owner_bytes'] = out['total_bytes'] - out['bytes']['axis']
        if out['owner_bytes'] > LINES['owner_start_bytes']:
            heavy = sorted([i for k in ('instructions', 'records', 'named') for i in groups[k]],
                           key=lambda i: -i['bytes'])[:3]
            self.find('start-heavy', 'act', 'An agent reads %s at start, %s of it from this project (largest: %s)'
                      % (fmt_bytes(out['total_bytes']), fmt_bytes(out['owner_bytes']),
                         ', '.join('%s %s' % (i['path'], fmt_bytes(i['bytes'])) for i in heavy)),
                      '^fix clean, ^archive or ^renew', out['owner_bytes'])
        return out

    # -- records ----------------------------------------------------------------------------
    def count_records(self, rel, exclude=()):
        """Recursive count and bytes of timestamp-named .md files below rel; skips excluded names."""
        n = b = 0
        stack = [rel]
        while stack:
            cur = stack.pop()
            for name in self.listdir(cur) or []:
                if name in exclude and cur == rel:
                    continue
                sub = cur + '/' + name
                if self.protected(name):
                    self.protected_skipped += 1
                    continue
                s = self.lstat(sub)
                if s is None:
                    continue
                if stat.S_ISLNK(s.st_mode):
                    self.symlinks += 1
                elif stat.S_ISDIR(s.st_mode):
                    stack.append(sub)
                elif stat.S_ISREG(s.st_mode) and RECORD_RE.match(name):
                    n += 1
                    b += s.st_size
        return n, b

    def check_folder(self, rel, allow_file, allow_dir, deep_system=False):
        """Report entries of one folder that do not belong there; never descends except for system files."""
        for name in self.listdir(rel) or []:
            sub = rel + '/' + name
            if self.protected(name):
                self.protected_skipped += 1
                continue
            s = self.lstat(sub)
            if s is None:
                continue
            if name in OS_METADATA or name.startswith('._'):
                self.stray(sub, 'system file')
            elif stat.S_ISLNK(s.st_mode):
                self.symlinks += 1
                self.stray(sub, 'symbolic link')
            elif stat.S_ISDIR(s.st_mode):
                if not allow_dir(name):
                    self.stray(sub + '/', 'unknown folder')
                elif deep_system:
                    self.system_files_below(sub)
            elif not allow_file(name):
                self.stray(sub, 'record with a malformed name' if DATED_NAME_RE.match(name) else 'unknown file')

    def system_files_below(self, rel, depth=3):
        if depth <= 0:
            return
        for name in self.listdir(rel) or []:
            sub = rel + '/' + name
            if name in OS_METADATA or name.startswith('._'):
                self.stray(sub, 'system file')
            elif not self.protected(name) and self.is_dir(sub):
                self.system_files_below(sub, depth - 1)

    def records(self, settings):
        fams = []
        for fam in FAMILIES:
            rel = '_Axis/' + fam
            if not self.is_dir(rel):
                continue
            live, live_bytes, ages, oldest = 0, 0, {'under_30_days': 0, '30_to_90_days': 0,
                                                     '90_to_365_days': 0, 'over_365_days': 0}, None
            if fam == 'Messages':
                live, live_bytes = self.count_records(rel, exclude=('Archive',))
                names = []
            elif fam == 'Notes':
                names, _ = self.notes_in_live_folder()
            else:
                names = [n for n in (self.listdir(rel) or []) if RECORD_RE.match(n) and self.is_file(rel + '/' + n)]
            for n in names:
                live += 1
                live_bytes += self.size(rel + '/' + n) or 0
                age = days(self.now, parse_ts(n))
                if age is None:
                    continue
                oldest = n[:-3] if oldest is None or n[:-3] < oldest else oldest
                key = ('under_30_days' if age < 30 else '30_to_90_days' if age < 90 else
                       '90_to_365_days' if age < 365 else 'over_365_days')
                ages[key] += 1
            arch = [(r, b) for r, b in self.archived(rel) if RECORD_RE.match(r.rsplit('/', 1)[-1])]
            item = {'family': fam, 'live': live, 'live_bytes': live_bytes, 'archived': len(arch),
                    'archived_bytes': sum(b for _, b in arch)}
            if fam != 'Messages':
                item['live_by_age'] = ages
                item['oldest_live'] = oldest
            fams.append(item)
            companion = fam in COMPANION_FAMILIES
            # A timestamp-named folder is a companion or support folder when its family keeps them or its record exists.
            # An older Archive/ folder waits for the archive migration, which the archive finding reports.
            self.check_folder(rel, lambda n: bool(RECORD_RE.match(n)) or n == '.gitkeep',
                              lambda n, c=companion, f=fam, r=rel: n == 'Archive' or (bool(TS_NAME_RE.match(n)) and (
                                  c or self.is_file(r + '/' + n + '.md'))) or (f == 'Messages' and n in ('Teams', 'Individual')),
                              deep_system=True)
        memos = self.memos()
        old = [f for f in fams if f['family'] in ('Logs', 'CX', 'Audit', 'Jobs', 'Teams', 'Supervision')
               and f.get('live_by_age') and (f['live_by_age']['90_to_365_days'] + f['live_by_age']['over_365_days'])]
        if old:
            self.find('records-old-live', 'consider', 'Settled records over 90 days old still live: ' + ', '.join(
                '%s %d' % (f['family'], f['live_by_age']['90_to_365_days'] + f['live_by_age']['over_365_days'])
                for f in old), '^archive', {f['family']: f['live_by_age'] for f in old})
        return {'families': fams, 'memos': memos,
                'totals': {'live': sum(f['live'] for f in fams), 'archived': sum(f['archived'] for f in fams)}}

    def memos(self):
        out = {'live': 0, 'archived': 0, 'by_status': {}, 'finished_live': 0, 'finished_live_over_window': 0}
        if not self.is_dir('_Memos'):
            return out
        for name in self.listdir('_Memos') or []:
            rel = '_Memos/' + name
            m = MEMO_RE.match(name) or LEGACY_MEMO_RE.match(name)
            if not m or not self.is_file(rel):
                continue
            out['live'] += 1
            head = self.read(rel, 2000) or ''
            st = re.search(r'^- \*\*Status:\*\*\s*(.+?)\s*$', head, re.M)
            status = st.group(1).lower() if st else 'unknown'
            status = next((x for x in ('waiting on you', 'superseded', 'done', 'open', 'record') if status.startswith(x)),
                          status)
            out['by_status'][status] = out['by_status'].get(status, 0) + 1
            if status.startswith('done') or status.startswith('superseded'):
                out['finished_live'] += 1
                up = re.search(r'^- \*\*Updated:\*\*\s*(\d{4}-\d{2}-\d{2})', head, re.M)
                when = parse_date(up.group(1)) if up else (parse_ts(m.group(1)) or parse_date(m.group(1)))
                age = days(self.now, when)
                if age is not None and age > LINES['finished_days']:
                    out['finished_live_over_window'] += 1
        out['archived'] = len([r for r, _ in self.archived('_Memos') if r.count('/') == 1
                               and (MEMO_RE.match(r[7:]) or LEGACY_MEMO_RE.match(r[7:]))])
        self.check_folder('_Memos', lambda n: bool(MEMO_RE.match(n) or LEGACY_MEMO_RE.match(n)) or n == '.gitkeep',
                          lambda n: n == 'Archive')
        return out

    def initiatives(self):
        out = {'file': None, 'sections': 0, 'by_status': {}}
        if not self.folder or not self.is_file(self.folder + '/INITIATIVES.md'):
            return out
        out['file'] = self.folder + '/INITIATIVES.md'
        for block in re.split(r'^## ', self.read(out['file']) or '', flags=re.M)[1:]:
            if '{{' in block:
                continue
            st = re.search(r'^status:[ \t]*(\S+)', block, re.M)
            status = st.group(1).lower() if st else 'not understood'
            out['sections'] += 1
            out['by_status'][status] = out['by_status'].get(status, 0) + 1
        done = out['by_status'].get('completed', 0) + out['by_status'].get('cancelled', 0)
        if done:
            self.find('initiatives-finished', 'consider', '%d of %d Initiatives are finished but still in the '
                      'Instructions' % (done, out['sections']), '^fix validate or ^fix clean', done)
        return out

    # -- Tasks ------------------------------------------------------------------------------
    def tasks(self):
        out = {'index': None, 'entries': 0, 'by_status': {}, 'open': 0, 'open_by_age': {
            'under_7_days': 0, '7_to_30_days': 0, '30_to_90_days': 0, 'over_90_days': 0},
            'active_not_updated_7_days': 0, 'blocked_not_updated_14_days': 0, 'updated_unknown': 0,
            'finished_in_index': 0, 'finished_in_index_over_window': 0, 'finished_details_live': 0,
            'index_links_missing': 0, 'details_without_entry': 0, 'not_understood': 0,
            'details_archived': 0, 'details_unverified': 0}
        if not self.folder or not self.is_file(self.folder + '/TASKS.md'):
            return out
        rel_index = self.folder + '/TASKS.md'
        out['index'] = rel_index
        text = self.read(rel_index) or ''
        linked = set()
        for block in re.split(r'^## ', text, flags=re.M)[1:]:
            if '{{' in block:
                continue
            fields = dict((k, v.strip()) for k, v in re.findall(
                r'^(label|status|created|updated|completed|cancelled|delivers|initiative):[ \t]*(.*)$', block, re.M))
            status = fields.get('status', '').strip('* ').lower()
            if not status:
                out['not_understood'] += 1
                continue
            out['entries'] += 1
            out['by_status'][status] = out['by_status'].get(status, 0) + 1
            link = re.search(r'\[Details\.\.\.\]\(([^)\s]+)\)', block)
            target = where = None
            if link:
                target = os.path.normpath(os.path.join(self.folder, link.group(1))).replace(os.sep, '/')
                where = None if target.startswith('..') else self.find_detail(target)
                if where == 'project' and self.is_file(target):
                    linked.add(target)
                elif where == 'archive':
                    out['details_archived'] += 1
                elif where == 'unverified':
                    out['details_unverified'] += 1
                    target = None
                elif where is None:
                    out['index_links_missing'] += 1
                    target = None
            else:
                out['index_links_missing'] += 1
            created, updated = parse_ts(fields.get('created', '')), parse_ts(fields.get('updated', ''))
            if status in ('active', 'blocked'):
                out['open'] += 1
                age = days(self.now, created)
                if age is not None:
                    key = ('under_7_days' if age < 7 else '7_to_30_days' if age < 30 else
                           '30_to_90_days' if age < 90 else 'over_90_days')
                    out['open_by_age'][key] += 1
                if updated is None:
                    out['updated_unknown'] += 1
                elif status == 'active' and days(self.now, updated) > LINES['active_stale_days']:
                    out['active_not_updated_7_days'] += 1
                elif status == 'blocked' and days(self.now, updated) > LINES['blocked_stale_days']:
                    out['blocked_not_updated_14_days'] += 1
            elif status in ('completed', 'cancelled'):
                out['finished_in_index'] += 1
                when = parse_ts(fields.get(status, '')) or updated
                age = days(self.now, when)
                if age is not None and age > LINES['finished_days']:
                    out['finished_in_index_over_window'] += 1
                if target and where == 'project':
                    out['finished_details_live'] += 1
            else:
                out['not_understood'] += 1
        for name in self.listdir('_Axis/Tasks') or []:
            if RECORD_RE.match(name) and ('_Axis/Tasks/' + name) not in linked:
                out['details_without_entry'] += 1
        if out['open'] > LINES['open_tasks']:
            self.find('open-tasks-many', 'act', '%d open Tasks, over the rough line of about 50' % out['open'],
                      '^fix validate', out['open'])
        stale = out['active_not_updated_7_days'] + out['blocked_not_updated_14_days']
        if stale:
            self.find('tasks-stale', 'consider', '%d open Tasks not updated recently (Active over 7 days, Blocked '
                      'over 14)' % stale, '^fix validate', stale)
        if out['finished_in_index_over_window']:
            self.find('tasks-finished-in-index', 'act', '%d finished Tasks still in the Task list after 30 days'
                      % out['finished_in_index_over_window'], '^archive', out['finished_in_index_over_window'])
        if out['index_links_missing'] or out['details_without_entry']:
            self.find('tasks-index-mismatch', 'act', 'Task list and Task details disagree: %d entries without a '
                      'detail file, %d detail files without an entry' % (out['index_links_missing'],
                                                                         out['details_without_entry']),
                      '^fix repair', [out['index_links_missing'], out['details_without_entry']])
        return out

    # -- finished work not put away ----------------------------------------------------------
    def fields(self, rel):
        head = self.read(rel, 4000) or ''
        return dict(re.findall(r'^([a-z-]+):[ \t]*(.*?)[ \t]*$', head, re.M))

    def put_away(self, settings):
        out = {'followups_finished_live': [], 'reminders_finished_live': [], 'ideas_closed_live': 0,
               'notes_live': 0, 'notes_max': None, 'supervision_live': 0, 'snapshot_index_entries': 0,
               'snapshot_index_entries_archived': 0}
        for fam, key, test in (('Followups', 'followups_finished_live',
                                lambda f: f.get('resolved', 'N/A') != 'N/A' or f.get('outcome', 'N/A') != 'N/A'),
                               ('Reminders', 'reminders_finished_live', lambda f: f.get('outcome', 'N/A') != 'N/A')):
            for name in self.listdir('_Axis/' + fam) or []:
                if RECORD_RE.match(name) and self.is_file('_Axis/%s/%s' % (fam, name)):
                    if test(self.fields('_Axis/%s/%s' % (fam, name))):
                        out[key].append(name[:-3])
        for name in self.listdir('_Axis/Ideas') or []:
            if RECORD_RE.match(name) and self.fields('_Axis/Ideas/' + name).get('status', '').lower() == 'closed':
                out['ideas_closed_live'] += 1
        names, out['notes_obsolete_in_live'] = self.notes_in_live_folder()
        out['notes_live'] = len(names)
        out['notes_max'] = self.note_number(settings, 'Max Notes')
        archived = [r for r, _ in self.archived('_Axis/Notes') if r.count('/') == 2 and RECORD_RE.fullmatch(r[12:])]
        out['notes_archived'] = len(archived)
        out['notes_obsolete'] = sum(self.read_archived(r, 11) == 'OBSOLETE - ' for r in archived)
        out['supervision_live'] = len([n for n in self.listdir('_Axis/Supervision') or [] if RECORD_RE.match(n)])
        if self.is_file('_Axis/SNAPSHOTS.md'):
            text = self.read('_Axis/SNAPSHOTS.md') or ''
            for block in re.split(r'^## ', text, flags=re.M)[1:]:
                if not TS_RE.match(block):
                    continue
                out['snapshot_index_entries'] += 1
                link = re.search(r'\[Details\.\.\.\]\(([^)\s]+)\)', block)
                rel = os.path.normpath(os.path.join('_Axis', link.group(1))).replace(os.sep, '/') if link else '..'
                if not rel.startswith('..') and self.find_detail(rel) == 'archive':
                    out['snapshot_index_entries_archived'] += 1
        n = len(out['followups_finished_live']) + len(out['reminders_finished_live'])
        if n:
            self.find('finished-followups-reminders-live', 'act', '%d finished Follow-Ups or Reminders still in '
                      'their live folders' % n, '^fix repair', n)
        if out['ideas_closed_live']:
            self.find('ideas-closed-live', 'consider', '%d closed Ideas still live' % out['ideas_closed_live'],
                      '^archive', out['ideas_closed_live'])
        if out['notes_max'] is not None and out['notes_live'] > out['notes_max']:
            self.find('notes-over-max', 'act', '%d Notes, over the Max Notes Setting of %d'
                      % (out['notes_live'], out['notes_max']), '^archive', out['notes_live'])
        if out['supervision_live'] > LINES['supervision_live']:
            self.find('supervision-over-30', 'act', '%d Supervision records live, over 30' % out['supervision_live'],
                      '^archive', out['supervision_live'])
        if out['snapshot_index_entries'] > LINES['snapshot_entries']:
            self.find('snapshot-index-long', 'consider', 'The Snapshot index lists %d Snapshots (%d already archived);'
                      ' the newest 10 are enough' % (out['snapshot_index_entries'],
                                                    out['snapshot_index_entries_archived']),
                      '^archive', out['snapshot_index_entries'])
        return out

    # -- disk -------------------------------------------------------------------------------
    def walk(self, rel, skip_top=(), large=None, top_level=False):
        """Sizes below rel, counting each hard-linked file once. Never follows links."""
        seen, files, total, big, partial = set(), 0, 0, [], False
        parts, parts2 = {}, {}
        stack = [(rel, None)]
        steps = 0
        while stack:
            cur, head = stack.pop()
            steps += 1
            if steps % 200 == 0 and self.clock.out():
                partial = True
                break
            try:
                it = os.scandir(self.p(cur))
            except OSError as e:
                if cur != rel:
                    self.skip(cur, 'unreadable folder (%s)' % e.__class__.__name__)
                continue
            with it:
                for e in it:
                    name = e.name
                    sub = (cur + '/' + name) if cur else name
                    if cur == rel and name in skip_top or sub == '_Axis/Secrets':
                        continue
                    if self.protected(name):
                        self.protected_skipped += 1
                        continue
                    try:
                        s = e.stat(follow_symlinks=False)
                    except OSError:
                        self.skip(sub, 'unreadable')
                        continue
                    h = (name,) if head is None else head if len(head) == 2 else head + (name,)
                    if stat.S_ISLNK(s.st_mode):
                        self.symlinks += 1
                        continue
                    if stat.S_ISDIR(s.st_mode):
                        if large is not None and self.is_subproject(sub):
                            self.skip(sub + '/', 'Subproject, not entered')
                            continue
                        stack.append((sub, h))
                        continue
                    if not stat.S_ISREG(s.st_mode):
                        continue
                    key = (s.st_dev, s.st_ino)
                    if s.st_nlink > 1:
                        if key in seen:
                            continue
                        seen.add(key)
                    files += 1
                    total += s.st_size
                    if top_level:
                        pf = parts.setdefault(h[0], [0, 0])
                        pf[0] += 1
                        pf[1] += s.st_size
                        if len(h) == 2:
                            pf = parts2.setdefault(h, [0, 0])
                            pf[0] += 1
                            pf[1] += s.st_size
                    if large is not None and s.st_size >= large and self.owner_file(sub):
                        big.append({'path': sub, 'bytes': s.st_size})
        res = {'files': files, 'bytes': total, 'partial': partial}
        if top_level:
            res['top'] = [{'path': k + ('/' if self.is_dir((rel + '/' + k) if rel else k) else ''),
                           'files': v[0], 'bytes': v[1]} for k, v in sorted(parts.items(), key=lambda kv: -kv[1][1])
                          if k != '.gitkeep']
            res['second'] = [{'path': '/'.join(k) + ('/' if self.is_dir('/'.join((rel,) + k if rel else k)) else ''),
                              'files': v[0], 'bytes': v[1]} for k, v in sorted(parts2.items(), key=lambda kv: -kv[1][1])]
        if large is not None:
            big.sort(key=lambda b: -b['bytes'])
            res['large'] = big
        return res

    def disk(self):
        out = {}
        content = self.walk('', skip_top=('.git', '_Temp', '_Trash'), large=self.large, top_level=True)
        big = content.pop('large')
        out['project'] = {'files': content['files'], 'bytes': content['bytes'], 'partial': content['partial'],
                          'by_folder': content['top'][:max(self.top, 10)],
                          'by_subfolder': content['second'][:max(self.top, 10)]}
        out['large_files'] = {'threshold_bytes': self.large, 'count': len(big), 'bytes': sum(b['bytes'] for b in big),
                              'largest': big[:self.top]}
        s = self.lstat('.git')
        if s is None:
            out['git'] = {'present': False}
        elif stat.S_ISDIR(s.st_mode):
            g = self.walk('.git')
            out['git'] = {'present': True, 'bytes': g['bytes'], 'files': g['files'], 'partial': g['partial']}
        else:
            out['git'] = {'present': True, 'pointer': True}
        out['temp'] = self.scratch('_Temp')
        out['trash'] = self.scratch('_Trash')
        if big:
            self.find('large-files', 'consider', '%d file%s over %s in the project, %s together (largest: %s)'
                      % (len(big), '' if len(big) == 1 else 's', fmt_bytes(self.large), fmt_bytes(out['large_files']['bytes']),
                         ', '.join('%s %s' % (b['path'], fmt_bytes(b['bytes'])) for b in big[:3])),
                      'the owner decides; ^archive for closed bulky evidence', len(big))
        t = out['temp']
        if t.get('present') and (t['bytes'] > LINES['temp_bytes'] or t['files'] > LINES['temp_files']):
            self.find('scratch-heavy', 'act', 'The scratch folder holds %s in %d files%s' % (
                fmt_bytes(t['bytes']), t['files'], ' (count cut short)' if t['partial'] else ''),
                '^fix refresh (scratch sweep)', t['bytes'])
        tr = out['trash']
        if tr.get('present') and tr.get('due'):
            self.find('trash-due', 'consider', '%d items in the trash are past their two days, %s'
                      % (tr['due'], fmt_bytes(tr['due_bytes'])), '^trash or ^fix refresh', tr['due'])
        return out

    def scratch(self, rel):
        s = self.lstat(rel)
        if s is None or not stat.S_ISDIR(s.st_mode):
            return {'present': False}
        w = self.walk(rel, top_level=True)
        out = {'present': True, 'files': w['files'], 'bytes': w['bytes'], 'partial': w['partial'],
               'largest': [dict(i, path=rel + '/' + i['path']) for i in w['top'][:self.top]],
               'entries': len(w['top'])}
        names = self.listdir(rel) or []
        if rel == '_Temp':
            protected = []
            for fam in ('Updates', 'Merges'):
                for name in self.listdir('_Axis/' + fam) or []:
                    owned = '_Temp/%s-%s' % (fam[:-1], name)
                    if self.is_file('_Axis/%s/%s/recovery.json' % (fam, name)) and self.is_dir(owned):
                        protected.append(owned + '/')
            out['protected_recovery'] = protected
            out['claims'] = len([n for n in names if n.endswith('.tsclaim')])
            locks = []
            for n in names:
                if n.endswith('.lock') and self.is_dir(rel + '/' + n):
                    age = (time.time() - (self.lstat(rel + '/' + n).st_mtime)) / 3600.0
                    if age > LINES['lock_hours']:
                        locks.append(rel + '/' + n + '/')
            out['old_locks'] = locks
        else:
            due = undated = due_bytes = 0
            sizes = {i['path'].rstrip('/'): i['bytes'] for i in w['top']}
            for n in names:
                if n == '.gitkeep':
                    continue
                m = TRASH_RE.match(n)
                when = parse_date(m.group(1)) if m else None
                if when is None:
                    undated += 1
                elif days(self.now, when) >= LINES['trash_days']:
                    due += 1
                    due_bytes += sizes.get(n, 0)
            out['due'], out['due_bytes'], out['undated'] = due, due_bytes, undated
        return out

    # -- the archive folder -------------------------------------------------------------------
    def archive(self, settings):
        """The archive folder: inside or outside the project (an outside path is never printed), reachable or not, how
        many files it holds, and an older layout waiting for the archive migration."""
        out = {'archiving': settings.get('Archiving'), 'location': None, 'reachable': False, 'files': None,
               'files_complete': False, 'migration': None}
        if self.lookup is None:
            self.skip('_Axis/Resources/archive.py', 'the shared lookup could not load; archived records are not counted')
        else:
            try:
                inside = self.lookup.archive_inside(self.root)
            except Exception:
                inside = None
            out['location'] = {'kind': 'inside the project', 'path': inside + '/'} if inside else {'kind': 'outside the project'}
            out['reachable'] = self.archive_base is not None
            if self.archive_base is None:
                self.find('archive-not-reachable', 'consider', 'The archive folder is not reachable on this computer, so '
                          'archived records are not counted and nothing can be archived', '^archive once it is reachable', None)
            else:
                out['files'], out['files_complete'] = self.count_archive()
        migrate = load_module('axis_archive_migrate', 'archive-migrate.py')
        try:
            reason = migrate.pending(self.root) if migrate is not None else None
        except Exception:
            reason = None
        if isinstance(reason, str) and reason.strip():
            # A reason naming a folder outside the project is not printed.
            shown = reason.strip() if not re.search(r'(?:^|[\s(\'"`])(?:/|~)', reason) else 'see archive-migrate.py status'
            out['migration'] = shown
            self.find('archive-migration-pending', 'act', 'An older archive layout waits for the archive migration: ' + shown,
                      'the next start runs it; ^fix and ^archive run it too', None)
        return out

    def count_archive(self):
        """Files in the archive folder, the archive.py skip list left out; (count, complete) under the time limit."""
        n, steps = 0, 0
        skip = getattr(self.lookup, 'SKIP', set())
        for folder, dirs, names in os.walk(str(self.archive_base)):
            dirs[:] = [d for d in dirs if d not in skip and not self.protected(d)]
            n += len([x for x in names if x not in skip and not self.protected(x)])
            steps += 1
            if steps % 200 == 0 and self.clock.out():
                return n, False
        return n, True

    # -- hygiene ----------------------------------------------------------------------------
    def hygiene(self):
        out = {'markers_over_24_hours': 0, 'kill_over_1_hour': 0, 'tracking_files': 0, 'tracking_over_7_days': 0}
        now = time.time()
        for name in self.listdir('_Axis/Agents') or []:
            s = self.lstat('_Axis/Agents/' + name)
            if s is None:
                continue
            age = (now - s.st_mtime) / 3600.0
            if RECORD_RE.match(name) and age > LINES['marker_hours']:
                out['markers_over_24_hours'] += 1
            elif KILL_RE.match(name) and age > LINES['kill_hours']:
                out['kill_over_1_hour'] += 1
        self.check_folder('_Axis/Agents', lambda n: bool(RECORD_RE.match(n) or KILL_RE.match(n)) or n == '.gitkeep',
                          lambda n: False)
        for name in self.listdir('_Axis/Tracking') or []:
            if RECORD_RE.match(name):
                out['tracking_files'] += 1
                s = self.lstat('_Axis/Tracking/' + name)
                if s and (now - s.st_mtime) / 86400.0 > LINES['tracking_days']:
                    out['tracking_over_7_days'] += 1
        self.check_folder('_Axis/Tracking', lambda n: bool(RECORD_RE.match(n)) or n == '.gitkeep', lambda n: False)
        if self.is_dir('_Axis/Flags'):
            for name in self.listdir('_Axis/Flags') or []:
                if name in OS_METADATA or name.startswith('._'):
                    self.stray('_Axis/Flags/' + name, 'system file')
        if out['markers_over_24_hours'] or out['kill_over_1_hour'] or out['tracking_over_7_days']:
            self.find('hygiene', 'consider', '%d old session markers, %d old stop marks, %d activity files over 7 days'
                      % (out['markers_over_24_hours'], out['kill_over_1_hour'], out['tracking_over_7_days']),
                      '^fix refresh', out)
        return out


def measure(root, now, top=15, large=1024 * 1024, time_limit=300):
    h = Health(root, now, top, large, Clock(time_limit))
    result = {'schema': SCHEMA, 'tool': 'project-health', 'read_only': True,
              'measured_at': now.strftime('%Y-%m-%d %H:%M UTC'), 'lines': LINES}
    result['layout'] = h.layout()
    settings = h.settings()
    result['instructions'] = h.instructions()
    result['start_read'] = h.start_read(settings)
    result['archive'] = h.archive(settings)
    result['records'] = h.records(settings)
    result['tasks'] = h.tasks()
    result['initiatives'] = h.initiatives()
    result['put_away'] = h.put_away(settings)
    result['hygiene'] = h.hygiene()
    result['disk'] = h.disk()
    if h.strays:
        kinds = {}
        for s in h.strays:
            kinds[s['kind']] = kinds.get(s['kind'], 0) + 1
        h.find('strays', 'consider', '%d stray files in record folders (%s)' % (len(h.strays), ', '.join(
            '%d %s' % (v, k) for k, v in sorted(kinds.items()))), '^fix repair (report only)', len(h.strays))
    result['strays'] = {'count': len(h.strays), 'items': h.strays[:200]}
    result['skipped'] = {'count': len(h.skipped), 'items': h.skipped[:200], 'protected_names': h.protected_skipped,
                         'symbolic_links': h.symlinks}
    order = {'act': 0, 'consider': 1, 'info': 2}
    result['findings'] = sorted(h.findings, key=lambda f: order.get(f['level'], 3))
    return result


def text(r):
    out = []
    add = out.append
    lay, ins, sr = r['layout'], r['instructions'], r['start_read']
    add('Project health, measured %s (read-only)' % r['measured_at'])
    add('')
    add('What an agent reads at start: %s' % fmt_bytes(sr['total_bytes']))
    add("  Axis's own start files: %s" % fmt_bytes(sr['bytes']['axis']))
    for key, label in (('instructions', 'Instructions read at start'), ('records', 'Snapshot and Notes indexes'),
                       ('named', 'Named by the Guidance or overlay')):
        if sr[key]:
            add('  %s: %s (%s)' % (label, fmt_bytes(sr['bytes'][key]), ', '.join(
                '%s %s' % (i['path'], fmt_bytes(i['bytes'])) for i in sorted(sr[key], key=lambda i: -i['bytes']))))
    add('')
    if ins['folder']:
        add('The Instructions (%s/, %d files): %s, %d record identifiers' % (
            ins['folder'], len(ins['files']), fmt_bytes(ins['total_bytes']), ins['record_ids']))
        for m in ins['files']:
            add('  %-16s %8s  %5d lines  %5d record ids  %4d dates%s' % (
                m['path'].split('/')[-1], fmt_bytes(m['bytes']), m['lines'], m['record_ids'], m['dates'],
                '' if m['shipped'] else '  (this project\'s own file)'))
    else:
        add('The Instructions: not found')
    if len(lay['places']) > 1:
        add('  Project files exist in more than one place: ' + ', '.join(lay['places']))
    add('')
    rec = r['records']
    add('Records, live / archived%s:' % ('' if r['archive']['reachable'] else ' (archive folder not reachable: not counted)'))
    for f in rec['families']:
        ages = f.get('live_by_age')
        n_old = (ages['90_to_365_days'] + ages['over_365_days']) if ages else 0
        old = (', %d of them over 90 days old' % n_old) if n_old else ''
        add('  %-12s %6d / %-6d  %s live%s' % (f['family'], f['live'], f['archived'], fmt_bytes(f['live_bytes']), old))
    m = rec['memos']
    add('  %-12s %6d / %-6d  status: %s' % ('Memos', m['live'], m['archived'], ', '.join(
        '%s %d' % (k, v) for k, v in sorted(m['by_status'].items())) or 'none'))
    add('')
    ini = r['initiatives']
    if ini['file']:
        add('Initiatives (%s): %d, %s' % (ini['file'], ini['sections'], ', '.join(
            '%s %d' % (k, v) for k, v in sorted(ini['by_status'].items())) or 'none'))
    t, pa = r['tasks'], r['put_away']
    add('Tasks (%s): %d entries; %d open, by age %s; %d finished still listed (%d over 30 days)' % (
        t['index'] or 'no Task list', t['entries'], t['open'],
        ', '.join('%s %d' % (k.replace('_', ' '), v) for k, v in t['open_by_age'].items()),
        t['finished_in_index'], t['finished_in_index_over_window']))
    add('  Active not updated in 7 days: %d; Blocked not updated in 14 days: %d; no valid update time: %d' % (
        t['active_not_updated_7_days'], t['blocked_not_updated_14_days'], t['updated_unknown']))
    add('  Entries without a detail file: %d; detail files without an entry: %d; entries not understood: %d' % (
        t['index_links_missing'], t['details_without_entry'], t['not_understood']))
    if t['details_archived'] or t['details_unverified']:
        add('  Details found in the archive folder: %d; not checked because it is not reachable: %d' % (
            t['details_archived'], t['details_unverified']))
    add('')
    add('Finished but not put away: %d Follow-Ups and %d Reminders finished in their live folders; %d closed Ideas;'
        ' %d done or superseded Memos (%d over 30 days)' % (
            len(pa['followups_finished_live']), len(pa['reminders_finished_live']), pa['ideas_closed_live'],
            m['finished_live'], m['finished_live_over_window']))
    add('  %d live Notes (Max Notes %s), %d archived, %d obsolete' % (
        pa['notes_live'], pa['notes_max'] if pa['notes_max'] is not None else 'not set',
        pa['notes_archived'], pa['notes_obsolete']))
    add('  Supervision records live %d; Snapshot index entries %d (%d point into the archive)' % (
        pa['supervision_live'], pa['snapshot_index_entries'], pa['snapshot_index_entries_archived']))
    add('')
    d = r['disk']
    add('Disk: project content %s in %d files%s; Git history %s' % (
        fmt_bytes(d['project']['bytes']), d['project']['files'], ' (cut short)' if d['project']['partial'] else '',
        fmt_bytes(d['git'].get('bytes')) if d['git'].get('present') and not d['git'].get('pointer') else
        ('a pointer to another folder' if d['git'].get('pointer') else 'none')))
    add('  Largest folders: ' + ', '.join('%s %s' % (i['path'], fmt_bytes(i['bytes'])) for i in d['project']['by_folder'][:6]))
    add('  Largest subfolders: ' + ', '.join('%s %s' % (i['path'], fmt_bytes(i['bytes']))
                                              for i in d['project']['by_subfolder'][:8]))
    lf = d['large_files']
    add('  Files over %s: %d, %s together' % (fmt_bytes(lf['threshold_bytes']), lf['count'], fmt_bytes(lf['bytes'])))
    for b in lf['largest'][:10]:
        add('    %s %s' % (fmt_bytes(b['bytes']), b['path']))
    for key, label in (('temp', 'Scratch (_Temp/)'), ('trash', 'Trash (_Trash/)')):
        s = d[key]
        if not s.get('present'):
            add('  %s: absent' % label)
            continue
        extra = ''
        if key == 'temp':
            extra = '; %d protected recovery folders; %d old locks; %d timestamp claims' % (
                len(s['protected_recovery']), len(s['old_locks']), s['claims'])
        else:
            extra = '; %d past their two days (%s); %d without a date' % (s['due'], fmt_bytes(s['due_bytes']),
                                                                          s['undated'])
        add('  %s: %s in %d files, %d entries%s%s' % (label, fmt_bytes(s['bytes']), s['files'], s['entries'],
                                                    ' (cut short)' if s['partial'] else '', extra))
        if s['largest']:
            add('    largest: ' + ', '.join('%s %s' % (i['path'], fmt_bytes(i['bytes'])) for i in s['largest'][:5]))
    add('')
    a = r['archive']
    loc = a['location']
    add('Archive: policy %s; archive folder %s, %s%s' % (
        a['archiving'] or 'not set',
        'not known' if loc is None else loc['kind'] + (' (' + loc['path'] + ')' if loc.get('path') else ''),
        'reachable' if a['reachable'] else 'not reachable on this computer',
        '' if a['files'] is None else '; %s%d files' % ('' if a['files_complete'] else 'over ', a['files'])))
    if a['migration']:
        add('  An older archive layout waits for the archive migration: %s' % a['migration'])
    hy = r['hygiene']
    add('')
    add('Housekeeping: %d session markers over 24 hours, %d stop marks over 1 hour, %d of %d activity files over 7 days'
        % (hy['markers_over_24_hours'], hy['kill_over_1_hour'], hy['tracking_over_7_days'], hy['tracking_files']))
    st = r['strays']
    add('Stray files in record folders: %d' % st['count'])
    for s in st['items'][:20]:
        add('  %s (%s)' % (s['path'], s['kind']))
    if st['count'] > 20:
        add('  ... %d more in the JSON output' % (st['count'] - 20))
    sk = r['skipped']
    add('Skipped: %d items; %d protected names not read; %d symbolic links not followed' % (
        sk['count'], sk['protected_names'], sk['symbolic_links']))
    for s in sk['items'][:10]:
        add('  %s: %s' % (s['path'], s['reason']))
    add('')
    add('Findings (%d):' % len(r['findings']))
    for f in r['findings']:
        add('  [%s] %s -> %s' % (f['level'], f['says'], f['treatment']))
    return '\n'.join(out) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description='Read-only measure of an Axis project\'s weight and upkeep.')
    ap.add_argument('--root', default='.', help='project root (default: current folder)')
    ap.add_argument('--format', choices=('text', 'json'), default='text')
    ap.add_argument('--top', type=int, default=15, help='how many of the largest items to list')
    ap.add_argument('--large-bytes', type=int, default=1024 * 1024, help='size from which a file counts as large')
    ap.add_argument('--time-limit', type=float, default=300.0,
                    help='seconds before the size walks stop and are marked partial (0: no limit)')
    ap.add_argument('--now', help='measure ages from this UTC time (yyyy.mm.dd.hh.mm.ss.xxxZ) instead of the clock')
    a = ap.parse_args(argv)
    if not os.path.isdir(a.root):
        ap.error('root is not a folder')
    now = dt.datetime.now(dt.timezone.utc)
    if a.now:
        now = parse_ts(a.now)
        if now is None or not TS_RE.fullmatch(a.now):
            ap.error('--now must be yyyy.mm.dd.hh.mm.ss.xxxZ')
    r = measure(a.root, now, max(1, a.top), max(1, a.large_bytes), a.time_limit)
    if a.format == 'json':
        sys.stdout.write(json.dumps(r, indent=1, sort_keys=False) + '\n')
    else:
        sys.stdout.write(text(r))
    return 0


if __name__ == '__main__':
    sys.exit(main())
