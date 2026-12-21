#!/usr/bin/env python3
"""One bounded tree order. Call only from the responsible project's own Main.

This is a file protocol, not a launcher, a substitute for a trusted owner
surface or a second updater. Each invocation writes in its own root only.
The caller verifies owner and transport independently before using them.
Uses the standard library. Git is optional, for local checkpoint verification only.
"""
import argparse
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import time
import uuid

sys.dont_write_bytecode = True


def resource(name):
    spec = importlib.util.spec_from_file_location('tree_' + name, Path(__file__).with_name(name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


C = resource('coordination')
T = resource('supervision-tree')
digest = C.digest
ID = C._START.ID
PLACEMENT = '_Axis/Flags/coordination-placement.json'
PREFIX = 'tree-administration: '
HOLD = (OSError, ValueError, TypeError, KeyError, IndexError, C.CoordinationError, C._START.Fault)
VERSION = re.compile(r'[1-9][0-9]*\.[0-9]{2}')
HASH = re.compile('[0-9a-f]{64}')
FINISHED = ('verified', 'up to date', 'no repair needed')
RECOVERY = 'child Main must inspect the installed update handoff before ordinary work'


class Held(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Held(reason)


def reason(error):
    if isinstance(error, Held):
        return str(error)
    return 'cannot verify ' + getattr(error, 'code', type(error).__name__) + ' - child Main must inspect locally'


def read_json(raw):
    return json.loads(raw, object_pairs_hook=C._unique_pairs)


def stamp_id(value):
    C.timestamp(value)
    return value


def canonical(root):
    path = Path(root).absolute()
    require(path == path.resolve(strict=True) and path.is_dir(), 'exact physical root required')
    return path


def config(store, name):
    # Reject ambiguity and linked fallback paths before opening any brief.
    paths = []
    for brief in T.BRIEFS:
        directory = Path(brief).parent.as_posix()
        folder = store.path(directory, kind='directory', missing=True)
        if folder.exists():
            path = store.path(directory + '/' + name, missing=True)
            if path.exists():
                paths.append(directory + '/' + name)
    require(len(paths) == 1, 'missing or ambiguous ' + name + ' - reconcile project files locally')
    return paths[0]


def placement(store):
    return {'root_sha256': digest(str(store.root)), 'physical': store._physical_placement()}


def identity(store):
    brief = config(store, 'PROJECT.md')
    text = store.io.read(brief)
    lines = [line for line in text.splitlines() if re.match(r'^\s*project[-_ ]?id\b', line, re.I)]
    if not lines:
        require(not store.io.exists(PLACEMENT), 'missing ID with prior placement - recover identity locally')
        return None, brief, digest(text)
    require(len(lines) == 1 and re.fullmatch('project-id: [0-9a-f-]{36}', lines[0]),
            'malformed or repeated ID - recover identity locally')
    value = store.project_id()
    require(uuid.UUID(value).int != 0, 'nil project ID - recover identity locally')
    if store.io.exists(PLACEMENT):
        p = store._read_placement()
        require(p['project'] == value and p['root'] == str(store.root)
                and p['physical'] == store._physical_placement() and p['host_hint'] == store._host_hint(),
                'moved or copied placement - child owner must reconcile')
    return value, brief, digest(text)


def policy(store):
    path = config(store, 'SETTINGS.md')
    text = store.io.read(path)
    parent = store.io.setting('Parent Authority')
    if parent is None and not re.search(r'(?i)parent\s+authority', text):
        parent = 'direct'  # documented default only when the section is absent
    require(parent == 'direct', 'advise or invalid Parent Authority - refer to the child owner')
    require(store.io.setting('Storage Policy') == 'auto', 'serialized storage - child owner review required')
    cloud = next((name for name in ('Library/CloudStorage', 'Mobile Documents', 'com~apple~CloudDocs',
                  'Dropbox', 'OneDrive', 'Google Drive') if name.lower() in str(store.root).lower()), None)
    require(not cloud, 'cloud storage path - inspect ' + str(cloud))
    require(not any(os.path.lexists(p / n) for p in (store.root, *store.root.parents)
                    for n in ('.dropbox', '.dropbox.cache')), 'cloud storage marker - inspect storage locally')
    return digest(text)


def writers(store):
    active = []
    for q in store.path('_Axis/Agents', kind='directory').iterdir():
        if not q.name.endswith('.md'):
            continue
        name = '_Axis/Agents/' + q.name
        marker = store.path(name)
        if store.io.exists('_Axis/Agents/' + q.stem + '.kill'):
            continue
        age = time.time() - marker.stat().st_mtime
        main = store.io.read(name).splitlines()[:1] == ['Main: session']
        if main or age < 3600:
            require(0 <= age < 3600 and ID.fullmatch(q.stem),
                    'uncertain prior writer - owner must resolve that session')
            active.append((q.stem, main))
    require(len(active) <= 1 and all(is_main for _, is_main in active),
            'another writer - wait for the child or obtain a separate stop decision')
    if active:
        session = active[0][0]
        require(store.io.read('_Axis/Flags/session-id').splitlines()[:1] == [session],
                'session owner mismatch - inspect child admission')
        C.Store(store.root, session).require_main()
        return session


def admitted(store, *, missing=False, foreign=False):
    store.require_main()
    config(store, 'PROJECT.md')
    require(writers(store) == store.session, 'a single admitted Main is required')
    require((store.io.read('_Axis/Flags/starting', optional=True) or 'cleared').splitlines()[:1] == ['cleared']
            and not any(os.path.lexists(store.root / '_Axis/Flags' / name) for name in (
        'starting.lock', 'rebase-pending', 'merge-pending', 'coordination-maintenance')),
        'finish interrupted startup or recovery first')
    config(store, 'SETTINGS.md')
    require(store.storage_profile() == 'atomic', 'fresh atomic placement required')
    if not foreign:
        store.require_history()
    if not missing:
        value = store.placement_status() if foreign else {'placement': store.require_placement(), 'status': 'active'}
        require(value['status'] == 'active', 'verify placement in the responsible Main')
        return value['placement']['activation']


def update_state(store):
    # A foreign tree is untrusted. Never import its updater or follow a path
    # supplied by a foreign journal. Only inspect fixed, bounded receipts.
    folder = store.path('_Axis/Updates', missing=True, kind='directory')
    pending, closed = [], {}
    if not folder.exists():
        return pending, closed
    for item in sorted(folder.iterdir()):
        if item.name in ('.gitkeep', 'operation.lck', '.DS_Store'):
            store.path('_Axis/Updates/' + item.name)
            continue
        require(ID.fullmatch(item.name), RECOVERY)
        base = '_Axis/Updates/' + item.name
        store.path(base, kind='directory')
        def receipt(name):
            raw = store.io.read(base + '/' + name + '.json', optional=True)
            if raw is not None:
                obj = read_json(raw)
                require(isinstance(obj, dict), RECOVERY)
                return obj
        recovery = receipt('recovery')
        done = receipt('completed')
        if done is not None:
            require(done.get('schema') == 2 and done.get('transaction') == item.name
                    and HASH.fullmatch(done.get('plan_sha256', '')) and ID.fullmatch(done.get('session', ''))
                    and re.fullmatch('[0-9a-f]{40,64}', done.get('target_commit', ''))
                    and done.get('outcome') in ('consumed', 'rolled-back'), RECOVERY)
            closed[item.name] = done
            continue
        if recovery is not None:
            base = '_Temp/Update-' + item.name
            require(recovery == {'schema': 2, 'transaction': item.name, 'path': base}, RECOVERY)
            store.path(base, kind='directory')
        released = receipt('released')
        if released is not None:
            require(HASH.fullmatch(released.get('plan_sha256', '')) and released.get('outcome') == 'admission released', RECOVERY)
        if released and receipt('rollback'):
            require(released['plan_sha256'] == receipt('rollback')['plan_sha256'], RECOVERY)
            closed[item.name] = {'outcome': 'rolled-back'}
            continue
        consumed = receipt('consumed')
        if consumed:
            ready = receipt('ready')
            require(ready and released and consumed['transaction'] == item.name
                    and consumed['plan_sha256'] == ready['plan_sha256'] == released['plan_sha256']
                    and consumed['target_commit'] == ready['target_commit'], RECOVERY)
            closed[item.name] = dict(consumed, outcome='consumed')
            continue
        if released:
            ready, complete = receipt('ready'), receipt('complete')
            require(ready and complete and ready.get('shutdown_required') is True
                    and ready['plan_sha256'] == complete['plan_sha256'] == released['plan_sha256']
                    and ready['target_commit'] == complete['target_commit']
                    and re.fullmatch('[0-9a-f]{40,64}', ready['target_commit']), RECOVERY)
        phase = ('ready' if released and receipt('ready') else 'rolled-back' if receipt('rollback')
                 else 'applied' if receipt('complete') else 'interrupted')
        pending.append({'transaction': item.name, 'phase': phase})
    return pending, closed


def updates_clear(store):
    require(not update_state(store)[0], RECOVERY)
    installed = resource('update-transaction')
    require(installed.inspect(store.root)['state'] == 'none', RECOVERY)


def installed(store):
    text = store.io.read('_Axis/CHANGELOG.md', limit=4 * 1024 * 1024)
    fields = re.findall(r'^current-version: (\S+)\s*$', text, re.M)
    require(len(fields) == 1 and VERSION.fullmatch(fields[0])
            and re.search(r'^changelog-format: 1\s*$', text, re.M)
            and re.search(r'^self-update-baseline: (?!pending)\S+\s*$', text, re.M),
            'unsupported installed changelog - child must check the release baseline')
    return fields[0], digest(text)


def plugins(store):
    module = resource('plugins')
    raw = store.io.read('_Axis/PLUGINS.md', optional=True, limit=module.LIST_LIMIT)
    registry = module.read_list(store.root, '_Axis/PLUGINS.md')
    require(not registry['error'] and not registry['unknown'] and registry['text'] == raw,
            'ambiguous plugin registry - child must verify the list')
    enabled = []
    for name, section in registry['sections'].items():
        value = (module.get(section, 'Enabled') or '').lower()
        require(value in ('yes', 'no'), 'unknown plugin status - child must verify the list')
        if value == 'yes':
            enabled.append(name)
    require(len(re.findall(r'(?im)^\s*[-*]\s*(?:\*\*)?enabled\s*:', raw or '')) == len(registry['sections']),
            'malformed plugin registry - child must verify the list')
    return sorted(enabled), digest(raw or '')


def repository(root, ancestor):
    for path in (root, *root.parents):
        q = path / '.git'
        if os.path.lexists(q):
            info = q.lstat()
            require(stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode),
                    'linked or ambiguous repository - child must verify ownership')
            return list(C._START.identity(info))
        if path == ancestor:
            break
    return None


def observe(root, row, operation, target):
    child = C.Store(root / row['path'])
    require(T.recognized(child.root), 'incomplete setup - inspect anchors locally')
    row['location'] = placement(child)
    row['settings'] = policy(child)
    pending, closed = update_state(child)
    row['pending'] = pending
    row['history'] = digest(closed)
    row['project'], row['brief'], row['brief_hash'] = identity(child)
    row['repository'] = repository(child.root, root)
    row['version'], row['release'] = installed(child)
    row['session'] = writers(child)
    require((child.io.read('_Axis/Flags/starting', optional=True) or 'cleared').splitlines()[:1] == ['cleared']
            and not any(os.path.lexists(child.root / '_Axis/Flags' / n)
                    for n in ('starting.lock', 'rebase-pending', 'merge-pending')),
            'child Main must reconcile interrupted startup')
    if pending:
        require(len(pending) == 1 and pending[0]['phase'] == 'ready' and not row['session'], RECOVERY)
        row['next'] = 'recover'
        return
    if not row['project']:
        row['next'] = 'initialize'
        return
    row['placed'] = child.io.exists(PLACEMENT)
    if operation == 'repair':
        name = config(child, 'TASKS.md')
        row.update(index=digest(child.io.read(name)), next='repair')
        return
    version, goal = (tuple(map(int, v.split('.'))) for v in (row['version'], target))
    require(version <= goal, 'downgrade unsupported - review target with owner')
    row['next'] = 'up to date' if version == goal else 'update'
    if version < (3, 36) <= goal:
        row['plugins'], row['registry'] = plugins(child)
        row['next'] = 'awaiting decision' if row['plugins'] else 'owner handoff'


def inventory(root, operation, target=None):
    root = canonical(root)
    require(operation in ('repair', 'update') and (operation == 'repair' and target is None
            or operation == 'update' and VERSION.fullmatch(target or '')), 'specify repair or update with exact release')
    source = C.Store(root)
    report = T.discover(root, administration=True)
    config(source, 'PROJECT.md')
    seen = {source.project_id(): ['.']}
    unavailable = set()
    for row in report['projects']:
        name = row['path']
        try:
            require(row['parent'] not in unavailable, 'nearest parent unavailable')
            require(not row['read_only'], 'protected branch - leave unchanged')
            require(not any(ord(c) < 32 or c == '\\' for c in name), 'unsafe child name')
            observe(root, row, operation, target)
        except HOLD as error:
            row.update(next='held', reason=reason(error))
            unavailable.add(name)
            # A copied placement must also fence the original with that UUID.
            try:
                other = C.Store(root / name)
                config(other, 'PROJECT.md')
                row['project'] = other.project_id()
            except HOLD:
                pass
        if row.get('project'):
            seen.setdefault(row['project'], []).append(name)
    for row in report['projects']:
        if row.get('project') and len(seen[row['project']]) > 1:
            row.update(next='held', reason='duplicate ID - child owners must reconcile before starting')
    blocked = set()
    for row in report['projects']:
        if row['parent'] in blocked:
            row.update(next='held', reason='nearest parent is held - resolve its ownership or availability')
        if row['next'] == 'held':
            blocked.add(row['path'])
    return report


def body(value):
    action = 'update' if value['operation'] == 'update' else 'do'
    scope = value.get('path', 'all')
    suffix = ' ' + value['key'] if value['kind'] == 'revision' else ''
    return (f"Supervision: {action} - tree {value['kind']}{suffix}\n\n"
            f"action: {action}\nscope: {scope}\nby: {value['by']}\nat: {value['id']}\n"
            f"outcome: {value.get('outcome', 'degraded')}\nrequest: none\nhost-action: not attempted\n\n"
            + PREFIX + C.canonical(value).decode() + '\n')


def record(store, value):
    def render(ident):
        return body(dict(value, id=ident, by=store.session, schema=1))
    ident, name = store.io.record('Supervision', render)
    require(store.io.read(name) == render(ident), 'supervision readback failed')
    return ident


def parse_record(raw, ident):
    lines = [line[len(PREFIX):] for line in raw.splitlines() if line.startswith(PREFIX)]
    require(len(lines) == 1, 'missing or ambiguous supervision evidence')
    value = read_json(lines[0])
    require(value['schema'] == 1 and value['id'] == ident and body(value) == raw,
            'invalid supervision evidence')
    return value


def load(store, ident):
    return parse_record(store.io.read('_Axis/Supervision/' + stamp_id(ident) + '.md'), ident)


def earlier(store, kind, key, *, remote=False):
    store.require_history()
    live = store.path('_Axis/Supervision', kind='directory')
    files = {p.stem: [p] for p in live.iterdir() if p.suffix == '.md' and ID.fullmatch(p.stem)}
    for path, _ in store._archive_paths('Supervision'):
        files.setdefault(path.stem, []).append(path)
    suffix = ' ' + key if kind == 'revision' else ''
    heads = ['Supervision: ' + action + ' - tree ' + kind + suffix for action in ('do', 'update')]
    for ident in sorted(files, reverse=True):
        # A moved revocation is binding. Read only the subject of unrelated records.
        matches = []
        for path in files[ident]:
            active = path.parent == live
            fd = (store.io.open_existing('_Axis/Supervision/' + path.name) if active else
                  os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)))
            with os.fdopen(fd, 'rb', buffering=0) as stream:
                info = os.fstat(fd)
                require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'unsafe supervision file')
                subject = stream.readline(100)
                if subject.decode('utf-8', 'replace').strip() not in heads:
                    continue
                require(info.st_size <= 65536, 'oversized history - inspect the record locally')
                matches.append((subject + stream.read(65537)).decode('utf-8'))
        if not matches:
            continue
        require(len(matches) == len(files[ident]) and len(set(matches)) == 1,
                'history collision')
        raw = matches.pop()
        value = parse_record(raw, ident)
        if key is None or value['key'] == key:
            return value


def owner_log(store, ident, purpose, pin, issuer=None):
    text = store.io.read('_Axis/Logs/' + stamp_id(ident) + '.md')
    lines = text.splitlines()
    require(lines[:4] == ['User instruction: tree ' + purpose, '', 'by: Main Agent',
                          'session: ' + (issuer or store.session)] and lines[4:] == [
        'requested-by: owner', 'source: verified private owner', 'scope-sha256: ' + pin],
        'record the verified private owner instruction for this exact scope')
    require(C.timestamp(ident) <= store.now(), 'future authority')
    return digest(text)


def capacity(store):
    value = store.io.setting('Max Concurrent Sessions')
    if value is None:
        return 10
    require(re.fullmatch(r'[0-9]{1,3}', value) and 1 <= int(value) <= 100, 'check session capacity locally')
    return int(value)


def proposal(root, operation, target, expires, starts, concurrency=1, exclude=()):
    root = canonical(root)
    source = C.Store(root)
    require(source.now() < C.timestamp(expires), 'order expired')
    config(source, 'SETTINGS.md')
    require(type(starts) is int and starts >= 0 and type(concurrency) is int and 1 <= concurrency <= capacity(source),
            'explicit aggregate limits required')
    report = inventory(root, operation, target)
    rows = {row['path']: row for row in report['projects']}
    require(set(exclude) <= set(rows), 'unknown exclusion')
    for path, row in rows.items():
        if any(path == name or path.startswith(name + '/') for name in exclude):
            row.update(next='excluded', reason='excluded by owner')
    return dict(operation=operation, target=target, expires=expires, starts=starts, concurrency=concurrency,
                spend_minor=0, source=placement(source), project=source.project_id(),
                exclude=sorted(set(exclude)), rows=rows, held=report['held'], retired=report['retired'])


def open_order(store, grant, log, *, verified_owner=False):
    require(verified_owner, 'private owner verification required')
    with store.locked():
        activation = admitted(store)
        updates_clear(store)
        old = earlier(store, 'order', log)
        if old:
            require(old['grant'] == grant, 'order already exists - resume ' + old['id'] + ' with its original scope and budget')
            return old['id']
        require(grant == proposal(store.root, *(grant[k] for k in (
            'operation', 'target', 'expires', 'starts', 'concurrency', 'exclude'))), 'preview changed')
        authority = owner_log(store, log, 'order', digest(grant))
        return record(store, dict(kind='order', key=log, operation=grant['operation'], grant=grant,
                                  authority=authority, issuer=store.session, activation=activation, used=0, progress={}, history=[]))


def latest(store, order, *, remote=False):
    item = earlier(store, 'revision', stamp_id(order), remote=remote)
    if item is None:
        item = load(store, order)
        require(item['kind'] == 'order', 'unknown order')
    else:
        item['revision'] = item['id']
        item['id'] = order
        item['key'] = item['log']
    return item


def current(store, order, *, remote=False, resume=False):
    data = latest(store, order, remote=remote)
    require(data.get('outcome') is None, 'order closed or invalid')
    grant = data['grant']
    require(placement(store) == grant['source'] and store.project_id() == grant['project'], 'source changed')
    require(store.now() < C.timestamp(grant['expires']), 'order expired - new owner scope required')
    activation = admitted(store, foreign=remote)
    require(resume or store.session == data['by'] and activation == data['activation'],
            'source Main or placement changed - verify and resume in Oversight')
    require(owner_log(store, data['key'], 'order', digest(grant), data['issuer']) == data['authority'],
            'order authority changed')
    require(not update_state(store)[0], RECOVERY)
    return data


def save(store, previous, data):
    # Never overwrite a Supervision record, including an earlier checkpoint.
    require(latest(store, previous['id']) == previous, 'competing order revision')
    data = dict(data, kind='revision', key=previous['id'], log=previous['key'],
                previous=previous.get('revision', previous['id']))
    data.pop('revision', None)
    require(C.stamp() >= data['previous'], 'clock moved backwards - inspect the latest revision')
    return record(store, data)


def control(store, order, action, path=None):
    with store.locked():
        previous = current(store, order, resume=action == 'resume')
        data = read_json(C.canonical(previous))
        if action == 'resume':
            data['activation'] = admitted(store)
        elif action == 'revoke':
            require(path in data['grant']['rows'], 'unknown branch')
            for name in data['grant']['rows']:
                if name == path or name.startswith(path + '/'):
                    earlier_step = data['progress'].get(name, {})
                    data['progress'][name] = dict(state='revoked', reason='reconcile any earlier effects locally',
                                                  unresolved=bool(earlier_step.get('ticket') or earlier_step.get('unresolved')),
                                                  repository=earlier_step.get('repository'))
        else:
            require(action == 'close' and not any(v.get('ticket') for v in data['progress'].values()),
                    'reconcile outstanding tickets before closing')
            report = status(store, order)
            verified = not report['held'] and all(x['state'] in FINISHED for x in report['projects'])
            data['outcome'] = 'complete' if verified else 'degraded'
        data['history'].append(dict(action=action, path=path, by=store.session))
        ident = save(store, previous, data)
        if action == 'resume':
            pending = [dict(path=name, ticket=v['ticket'], action=v['action'], may_launch=False)
                       for name, v in data['progress'].items() if v.get('ticket')]
            return dict(revision=ident, order=order, remaining=data['grant']['starts'] - data['used'], pending=pending)
        return ident


def ancestors(rows, path):
    result = []
    while path != '.':
        require(path in rows and path not in result, 'path outside the frozen order')
        result.append(path)
        path = rows[path]['parent']
    return list(reversed(result))


def facts(row):
    return {k: v for k, v in row.items() if k != 'session'}


def refreshed(root, order):
    grant = order['grant']
    return {row['path']: row for row in inventory(root, grant['operation'], grant['target'])['projects']}


def decision_pin(order, row, plan):
    return digest(dict(order=order['id'], grant=digest(order['grant']), observed=row, plan=plan))


def decide(store, order, path, plan, log, *, verified_owner=False):
    require(verified_owner and HASH.fullmatch(plan or ''), 'verified private owner answer and exact plan required')
    with store.locked():
        previous = current(store, order)
        data = read_json(C.canonical(previous))
        row = refreshed(store.root, data)[path]
        require(data['grant']['rows'][path]['next'] not in ('held', 'excluded')
                and row['next'] == 'awaiting decision' and not data['progress'].get(path, {}).get('ticket'),
                'no pending pause decision')
        pin = decision_pin(data, row, plan)
        authority = owner_log(store, log, 'pause', pin)
        data['history'].append(dict(path=path, decision=pin, ref=log, authority=authority, plan=plan))
        save(store, previous, data)
        return 'pause recorded - owner must still use the installed updater’s accepted invocation'


def status(store, order):
    data = latest(store, order)
    grant = data['grant']
    report = inventory(store.root, grant['operation'], grant['target'])
    held = grant['held'] + [e for e in report['held'] if e not in grant['held']]
    observed = {row['path']: row for row in report['projects']}
    result = []
    for path, frozen in grant['rows'].items():
        row = observed.get(path)
        progress = data['progress'].get(path, {})
        last = progress.get('state', frozen['next'])
        item = dict(path=path, parent=frozen['parent'], state=last)
        if frozen.get('reason'):
            item['reason'] = frozen['reason']
        if not row:
            item.update(state='held', reason='missing or no longer recognized - inspect the original directory')
        elif row.get('location') != frozen.get('location') or row['parent'] != frozen['parent']:
            item.update(state='held', reason='location changed - owner must verify placement')
        elif last in ('excluded', 'revoked'):
            item['reason'] = progress.get('reason', 'excluded by owner')
        elif row.get('pending'):
            item.update(state=row['pending'][0]['phase'], reason=RECOVERY, dispatch='held')
            if row.get('reason'):
                item['hold'] = row['reason']
        elif row['next'] == 'held':
            item.update(state='held', reason=row['reason'])
        elif last == 'issued':
            if progress['action'] == 'update' and progress['transaction'] in update_state(C.Store(store.root / path))[1]:
                item.update(state='adopted' if row['version'] == grant['target'] else 'unresolved',
                            reason='child Main must verify the transaction and complete its checkpoint')
                result.append(item)
                continue
            item.update(state='started' if row['session'] else 'unresolved',
                        reason='responsible Main must reconcile the reserved action before retry')
        elif last in (*FINISHED, 'adopted') and digest(facts(row)) != progress.get('after', digest(facts(frozen))):
            item.update(state='held', reason='changed since verification - child Main must recheck')
        elif row['next'] in ('awaiting decision', 'owner handoff'):
            answer = next((e for e in reversed(data['history']) if e['path'] == path and 'decision' in e), None)
            approved = bool(answer and decision_pin(data, row, answer['plan']) == answer['decision']
                            and digest(store.io.read('_Axis/Logs/' + stamp_id(answer['ref']) + '.md')) == answer['authority'])
            item.update(state='owner handoff' if approved else row['next'], plugins=row['plugins'],
                        reason='owner must invoke ^update v' + grant['target'] +
                               ' directly in this child - installed delegation cannot accept review')
            if row['plugins']:
                item['impact'] = 'plugins pause until separately enabled on each computer'
                item['pause_recorded'] = approved
        elif progress.get('reason'):
            item['reason'] = progress['reason']
        result.append(item)
    counts = {}
    for item in result:
        state = item['state']
        counts[state] = counts.get(state, 0) + 1
        if state not in (*FINISHED, 'excluded'):
            item['actor'] = 'owner' if state in ('owner handoff', 'awaiting decision') else 'responsible Main'
            item.setdefault('reason', 'continue ' + state + ' from the current order')
    return dict(order=order, expires=grant['expires'], closed=bool(data.get('outcome')), counts=counts,
                remaining=grant['starts'] - data['used'], projects=result, held=held,
                retired=grant['retired'], outside_order=sorted(set(observed) - set(grant['rows'])))


def issue(store, order, path, *, plan=None, commit=None, transaction=None):
    with store.locked():
        previous = current(store, order)
        data = read_json(C.canonical(previous))
        grant = data['grant']
        rows = grant['rows']
        chain = ancestors(rows, path)
        require(chain and all(rows[p]['next'] not in ('held', 'excluded') for p in chain),
                'branch held or excluded at preview')
        live = refreshed(store.root, data)
        active = [v for v in data['progress'].values() if v.get('ticket')]
        existing = data['progress'].get(path, {})
        require(not existing.get('ticket'), 'reserved already - reconcile the original ticket without relaunching')
        require(existing.get('state') not in (*FINISHED, 'revoked', 'adopted', 'rolled back'), 'already verified or revoked')
        require(len(active) < min(grant['concurrency'], capacity(store)), 'aggregate concurrency reserved')
        for name in chain:
            observed = live.get(name)
            require(observed and observed['next'] != 'held' and rows[name]['location'] == observed.get('location')
                    and observed['parent'] == rows[name]['parent']
                    and data['progress'].get(name, {}).get('settings', rows[name]['settings']) == observed['settings'],
                    'branch moved, held or authority changed - recheck the affected project')
            progress = data['progress'].get(name, {})
            require(digest(facts(observed)) == progress.get('after', digest(facts(rows[name]))),
                    'project or plan changed - obtain a new scoped decision')
            if name != path:
                require(progress.get('state', rows[name]['next']) in FINISHED and observed['session'],
                        'finish and reconnect the nearest intermediate Main first')
        row = live[path]
        action = row['next']
        if row.get('project') and action not in ('recover', 'awaiting decision', 'owner handoff'):
            require(row.get('placed'), 'existing ID requires verified local placement - child owner must reconcile')
        if (action in ('up to date', 'update') and not row['session']) or (
                action == 'update' and not plan and existing.get('state') != 'started'):
            action = 'wake'
        require(action in ('initialize', 'recover', 'update', 'repair', 'wake'),
                'no routine action - inspect the branch decision or owner handoff')
        for item in data['progress'].values():
            if not item.get('ticket') and not item.get('unresolved'):
                continue
            require(row['repository'] is None or item['repository'] != row['repository'],
                    'shared repository already reserved')
        if action == 'update':
            require(HASH.fullmatch(plan or '') and re.fullmatch('[0-9a-f]{40}', commit or '')
                    and stamp_id(transaction), 'exact updater plan, commit and scoped authorization required')
        else:
            require(plan is None and commit is None and transaction is None, 'unexpected update authority')
        starts = int(not row['session']) + int(action == 'update')
        require(data['used'] + starts <= grant['starts'], 'aggregate start budget exhausted')
        data['used'] += starts
        ticket = secrets.token_hex(16)
        data['progress'][path] = dict(state='issued', ticket=ticket, action=action, expected=row, starts=starts,
                                      repository=row['repository'], plan=plan, commit=commit, transaction=transaction,
                                      chain=[dict(path=n, session=live[n]['session'], project=live[n]['project'],
                                                  settings=live[n]['settings']) for n in chain])
        save(store, previous, data)
        return dict(order=order, path=path, ticket=ticket, action=action, starts=starts,
                    route=chain, session=row['session'], remaining=grant['starts'] - data['used'])


class Route:
    """Re-read the enclosing grant and every nearer Main's relay before a local effect."""
    def __init__(self, store, source, order, path, ticket, relays=(), *, verified_route=False):
        require(verified_route, 'verify the session transport or authorized directive first')
        self.store, self.source, self.order = store, canonical(source), order
        require(self.source in store.root.parents, 'order must come from an ancestor')
        self.path, self.ticket, self.relays = path, ticket, list(relays)
        self.local = store.root.relative_to(self.source).as_posix()
        self.check()

    def check(self):
        root = C.Store(self.source)
        origin = latest(root, self.order, remote=True)
        root = C.Store(self.source, origin['by'])
        data = current(root, self.order, remote=True)
        grant, item = data['grant'], data['progress'][self.path]
        require(sum(bool(p.get('ticket')) for p in data['progress'].values()) <= capacity(root),
                'capacity reduced - review outstanding work')
        require(item.get('ticket') == self.ticket and item['state'] == 'issued', 'ticket expired, consumed or revoked')
        chain = ancestors(grant['rows'], self.path)
        require(chain and self.local in chain and [v['path'] for v in item['chain']] == chain,
                'wrong route or recipient')
        require(len(self.relays) == chain.index(self.local), 'nearest-parent relay required at every hop')
        self.grant, self.item = grant, item
        self.key = digest([self.order, digest(grant), self.path, self.ticket])
        last = self.source
        for i, member in enumerate(item['chain'][:len(self.relays) + 1]):
            name = member['path']
            frozen = grant['rows'][name]
            component = self.source / name
            child = C.Store(component, member['session'])
            config(child, 'PROJECT.md')
            require(component == canonical(component) and T.recognized(component) and T.retirement(component) is None
                    and not frozen['read_only'] and frozen['next'] not in ('held', 'excluded')
                    and next((p for p in component.parents if T.recognized(p)), None) == last
                    and not any(os.path.lexists(p / '_Axis') for p in component.parents
                                if last in p.parents), 'nearest parent or project boundaries changed')
            settings = policy(child)
            require(placement(child) == frozen['location'], 'authority or placement changed')
            if settings != member['settings']:
                require(name == self.path and item['action'] == 'update', 'authority changed')
                completed = update_state(child)[1].get(item['transaction'])
                intent = earlier(child, 'updating', self.key, remote=True)
                require(completed and completed['outcome'] == 'consumed' and completed['plan_sha256'] == item['plan']
                        and intent and intent['plan'] == item['plan'] and intent['settings_after'] == settings,
                        'unplanned settings change')
            if name == self.local:
                require(component == self.store.root, 'wrong session root')
                break
            activation = admitted(child, foreign=True)
            require(not update_state(child)[0], RECOVERY)
            relay = load(child, self.relays[i])
            require(relay['kind'] == 'relay' and relay['key'] == self.key and relay['activation'] == activation
                    and relay['by'] == child.session and relay['path'] == self.path
                    and relay['via'] == self.relays[:i] and relay['project'] == child.project_id() == member['project'],
                    'unverified or stale intermediate relay')
            last = component
        require(self.store.now() < C.timestamp(grant['expires']), 'expired route')
        return self

    def receipt(self, kind, **fields):
        self.check()
        return record(self.store, dict(kind=kind, operation=self.grant['operation'], key=self.key,
                                      order=self.order, path=self.path, via=self.relays, **fields))

    def relay(self):
        with self.store.locked():
            self.check()
            require(self.local != self.path and self.store.session == self.item['chain'][len(self.relays)]['session'],
                    'relay requires the named intermediate Main')
            updates_clear(self.store)
            activation = admitted(self.store)
            return self.receipt('relay', project=self.store.project_id(), activation=activation)

    def local_row(self):
        row = {k: self.item['expected'][k] for k in ('path', 'depth', 'parent', 'read_only')}
        observe(self.source, row, self.grant['operation'], self.grant['target'])
        return row

    def guard(self, *, change=()):
        self.check()
        require(self.local == self.path, 'only the designated recipient may act')
        actual = self.local_row()
        expected = self.item['expected']
        require(actual['session'] == self.store.session and (expected['session'] is None
                or actual['session'] == expected['session'] or self.item['action'] in ('recover', 'update') and change),
                'wrong Main for the reserved action')
        select = lambda row: {k: v for k, v in facts(row).items() if k not in change}
        require(select(actual) == select(expected), 'local state changed - obtain an updated decision')
        updates_clear(self.store)
        admitted(self.store, missing=self.item['action'] in ('initialize', 'recover'))
        return actual

    def finish(self, state, **fields):
        row = self.local_row()
        activation = admitted(self.store, missing=not row['project'])
        return self.receipt('result', state=state, after=digest(facts(row)), project=row['project'],
                            activation=activation, outcome='complete', **fields)


def dispatch(parent, source, order, path, ticket, host, via=(), *, verified_route=False):
    """Optional trusted host integration. No adapter code or argv comes from a project.

    The integration independently enforces the normal host, usage and session
    gates, including the actual continuation. Its inspection must establish
    exact runtime identity, generation and safe delivery to the same session.
    The parent writes only its own dispatch reservation. No auto retries.
    """
    require(verified_route, 'verified owner route and trusted host required')
    source = canonical(source)
    relays = list(via)
    intermediate = parent.root != source
    if intermediate:
        route = Route(parent, source, order, path, ticket, relays, verified_route=True)
        relays.append(route.relay())
    elif relays:
        raise Held('unexpected relay')
    def inspect_order():
        admitted(parent)
        updates_clear(parent)
        if intermediate:
            route.check()
            grant, item = route.grant, route.item
        else:
            active = current(parent, order)
            grant, item = active['grant'], active['progress'][path]
        require(item.get('ticket') == ticket and item['state'] == 'issued' and
                item['expected']['parent'] == parent.root.relative_to(source).as_posix() and
                len(relays) == len(item['chain']) - 1, 'dispatch only to the direct recipient')
        return grant, item
    grant, item = inspect_order()
    expected = item['expected']
    destination = source / path
    key = digest([order, digest(grant), path, ticket])
    request = dict(order=order, path=path, ticket=ticket, source=str(source), via=relays, key=key,
                   placement=dict(expected['location'], root=str(destination)), project=expected['project'], session=expected['session'],
                   action=item['action'], starts=item['starts'], expires=grant['expires'], spend_minor=0)
    binding = digest(request)

    def check_child(booted=False):
        require(inspect_order() == (grant, item), 'authority changed before delivery')
        scan = inventory(parent.root, grant['operation'], grant['target'])
        row = next((r for r in scan['projects'] if parent.root / r['path'] == destination), None)
        require(row and row['parent'] == '.' and row['next'] != 'held', 'inspect the direct recipient')
        row.update(path=path, parent=expected['parent'], depth=expected['depth'])
        if booted and item['action'] == 'recover':
            require(not row['pending'] and row['location'] == expected['location']
                    and row['project'] == expected['project'], RECOVERY)
        else:
            require(facts(row) == facts(expected), 'recipient changed')
        if not booted or expected['session']:
            require(row['session'] == expected['session'], 'possible competing session')
        return row
    with parent.locked():
        require(not earlier(parent, 'dispatching', key), 'launch or delivery unresolved - reconcile it first')
        check_child()
        review = host.review(read_json(C.canonical(request)))
        require(review == dict(binding=binding, included_access=True, admission=True, continuation=True,
                               independent_original=True, host_limits=True, owner_verified=True),
                'host cannot verify admission, authority, original location, capacity and continuation')
        check_child()
        record(parent, dict(kind='dispatching', operation=grant['operation'], order=order,
                            path=path, key=key, binding=binding))
    check_child()
    handle = host.reconnect(request) if expected['session'] else host.boot(request, 'Start Axis')
    observed = host.inspect(handle)
    row = check_child(booted=True)
    require(row['session'] and observed.get('binding') == binding and observed.get('generation')
            and observed.get('handle') == handle and observed.get('runtime') == 'ready'
            and observed.get('root') == str(destination) and observed.get('session') == row['session']
            and observed.get('safe_delivery') is True, 'unverified session - do not deliver or relaunch')
    require(host.inspect(handle) == observed, 'runtime changed before continuation')
    require(check_child(booted=True)['session'] == row['session'], 'target session changed before continuation')
    return host.continue_session(handle, dict(source=str(source), order=order, path=path,
                                              ticket=ticket, via=relays, session=row['session']))


def prior_evidence(store, key):
    require(not store.io.exists(PLACEMENT), 'prior placement exists - recover identity')
    previous = earlier(store, 'initializing', None)
    require(previous is None or previous['key'] == key, 'prior UUID intent - reconcile the original order')
    require(not any(p.name.startswith('coordination-placement') for p in (store.root / '_Axis/Flags').iterdir()),
            'interrupted prior placement - reconcile UUID locally')
    for family in ('Jobs', 'Messages', 'Teams', 'Schedules', 'Submissions'):
        path = store.path('_Axis/' + family, kind='directory', missing=True)
        if path.exists():
            for base, dirs, files in os.walk(path, onerror=lambda error: require(False, 'unreadable history')):
                require(not any((Path(base) / d).is_symlink() for d in dirs) and
                        all(n in ('.gitkeep', '.DS_Store') for n in files),
                        'prior coordination evidence - recover identity')
        archive = store._archive_family(family)
        require(archive is None or not any(p.name not in ('.gitkeep', '.DS_Store') for p in archive.iterdir()),
                'prior archived activity - recover identity')


class Initializer(C.Store):
    """Use the installed initializer; journal its chosen UUID before its first ID write."""
    def _replace(self, name, text, expected_digest=None, limit=65536):
        route = self.route
        row = route.guard()
        prior_evidence(self, route.key)
        require(name == row['brief'] and expected_digest == row['brief_hash'], 'unexpected initialization write')
        project = text.splitlines()[-1].removeprefix('project-id: ')
        require(str(uuid.UUID(project)) == project, 'unverified UUID allocation')
        route.receipt('initializing', before=expected_digest, after=digest(text), project=project)
        route.guard()
        super()._replace(name, text, expected_digest, limit)


def initialize(route, *, original=False):
    require(original, 'verify independent original placement and no prior identity before initialization')
    store = route.store
    require(route.item['action'] == 'initialize', 'wrong initialization ticket')
    previous = earlier(store, 'initializing', route.key)
    if not previous:
        route.guard()
        prior_evidence(store, route.key)
        writer = Initializer(store.root, store.session, proof=store._proof)
        writer.route = route
        writer.initialize()
    else:
        with store.locked():
            row = route.guard(change=('project', 'brief_hash', 'index', 'next', 'plugins', 'registry', 'placed'))
            require(previous['by'] == store.session and previous['before'] == route.item['expected']['brief_hash'],
                    'unverified initialization origin')
            if not row['project']:
                # No ID was written. Resume the recorded choice, never mint a second one.
                prior_evidence(store, route.key)
                text = store.io.read(row['brief'])
                text += ('' if text.endswith('\n') else '\n') + '\nproject-id: ' + previous['project'] + '\n'
                require(digest(text) == previous['after'], 'brief changed during initialization')
                route.check()
                store._replace(row['brief'], text, previous['before'])
            require(identity(store)[0] == previous['project']
                    and digest(store.io.read(row['brief'])) == previous['after'], 'conflicting ID - recover locally')
            if not store.io.exists(PLACEMENT):
                prior_evidence(store, route.key)
                route.check()
                store._write_placement(active=True, expires=C.stamp(C.placement_clock()[1] + dt.timedelta(hours=24)),
                                       declaration='first placement of newly minted project UUID')
    with store.locked():
        intent = earlier(store, 'initializing', route.key)
        require(intent and identity(store)[0] == intent['project'], 'unverified UUID choice')
        return route.finish('initialized', intent=intent['id'])


def checkpoint_copy(store, key, data):
    """A reversible private local copy for a project with no repository."""
    folder = store.path('_Trash', kind='directory')
    name = '_Trash/' + store.now().date().isoformat() + '--Tree-' + key
    target = store.path(name, missing=True, kind='directory')
    if not target.exists():
        target.mkdir(mode=0o700)
    require(target.parent == folder, 'unexpected checkpoint location')
    name += '/TASKS.md'
    dest = store.path(name, missing=True)
    if not dest.exists():
        fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            C._START.write_fd(fd, data.encode())
            os.fsync(fd)
        finally:
            os.close(fd)
    require(store.io.read(name) == data, 'local checkpoint readback failed')
    return name


def repair_plan(store, name, text):
    links = resource('record-check')
    require(store.io.setting('Permissions') in ('Default', 'Autonomous') and not links.repair_hold(store.root, name, text),
            'repair needs child permissions or review')
    rows = text.splitlines(keepends=True)
    changes = []
    for line, col, old, _ in links.link_sites(name, text):
        match = re.fullmatch(r'\.\./_Axis/Task/([0-9.Z]+\.md)', old)
        if not match:
            continue
        detail = match[1]
        require(ID.fullmatch(detail[:-3]) and not links.QUOTE_LINE.match(rows[line - 1])
                and rows[line - 1].strip() == '[Details...](' + old + ')', 'ambiguous or quoted link')
        old_dir = store.path('_Axis/Task', missing=True, kind='directory')
        require(not old_dir.exists(), 'old destination may still exist')
        dest = '_Axis/Tasks/' + detail
        store.path(dest)
        require(not any(path.name == detail for path, _ in store._archive_paths('Tasks')),
                'ambiguous archived task')
        require(rows[line - 1][col:col + len(old)] == old, 'link site changed')
        new = '../' + dest
        rows[line - 1] = rows[line - 1][:col] + new + rows[line - 1][col + len(old):]
        changes.append(dict(line=line, old=old, new=new))
    require(len(changes) <= 1, 'multiple repairs - review locally')
    return ''.join(rows), changes


def repair(route, checkpoint=None):
    store = route.store
    with store.locked():
        saved = earlier(store, 'repairing', route.key)
        row = route.guard(change=('index',) if saved else ())
        name = config(store, 'TASKS.md')
        text = store.io.read(name)
        if not saved or digest(text) == saved['before']:
            fixed, changes = repair_plan(store, name, text)
            if not changes:
                require(not saved, 'repair target changed')
                return route.finish('no repair needed')
            if not saved:
                if row['repository']:
                    require(checkpoint and re.fullmatch('[0-9a-f]{40,64}', checkpoint),
                            'child Main must take and verify a local Git checkpoint first')
                    git_checkpoint(store, checkpoint, name, text)
                else:
                    checkpoint = checkpoint_copy(store, route.key, text)
                ident = route.receipt('repairing', before=digest(text), after=digest(fixed),
                                      changes=changes, checkpoint=checkpoint)
                saved = load(store, ident)
            require(saved['after'] == digest(fixed) and saved['changes'] == changes, 'repair plan changed')
            route.guard()
            store._replace(name, fixed, saved['before'])
        route.guard(change=('index',))
        require(digest(store.io.read(name)) == saved['after'], 'repair drift - inspect the local checkpoint')
        link = saved['changes'][0]['new']
        require(re.fullmatch(r'\.\./_Axis/Tasks/[0-9.Z]+\.md', link), 'changed repair evidence')
        store.path(link[3:])
        return route.finish('verified', before=saved['before'], repaired=saved['after'],
                            changes=saved['changes'], checkpoint=saved['checkpoint'])


def git_checkpoint(store, commit, name, expected):
    """Local read-only verification. Never invoke Git on behalf of a foreign project."""
    import subprocess
    require(re.fullmatch('[0-9a-f]{40,64}', commit or '') and (store.root / '.git').is_dir()
            and not (store.root / '.git').is_symlink(), 'child must verify its exact-root repository')
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_ALLOW_PROTOCOL='', GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
               GIT_NO_REPLACE_OBJECTS='1', GIT_TERMINAL_PROMPT='0')
    def git(*args):
        try:
            result = subprocess.run(['git', '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=/dev/null', *args],
                                    cwd=store.root, env=env, capture_output=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            raise Held('local checkpoint verification unavailable') from None
        require(result.returncode == 0, 'child must verify its local checkpoint')
        return result.stdout
    require(git('rev-parse', '--show-toplevel').decode().strip() == str(store.root)
            and git('rev-parse', '--verify', 'HEAD').decode().strip() == commit
            and git('cat-file', 'blob', commit + ':' + name) == expected.encode(),
            'checkpoint does not contain the expected bytes')
    return git


def preflight_update(route, plan_file):
    store = route.store
    with store.locked():
        row = route.guard()
        item = route.item
        require(item['action'] == 'update' and item['expected']['session'] == store.session,
                'bind a reviewed update plan to an admitted child Main')
        require(not earlier(store, 'updating', route.key), 'apply reservation exists - inspect the installed journal')
        require(isinstance(plan_file, str) and plan_file.startswith('_Temp/Axis-Update-')
                and not any(p.endswith(('_X', '_U')) or p.casefold() == 'secrets' for p in plan_file.split('/')),
                'use the installed updater’s local staged plan')
        require(store.io.read('_Axis/Flags/host-shell').splitlines()[:1] == ['yes'], 'installed update requires shell access')
        engine = resource('update-transaction')
        plan = engine.parse(store.io.read(plan_file, limit=4 * 1024 * 1024))
        require(not plan.get('updater_only') and engine.digest(engine.encode(plan)) == item['plan']
                and plan['authorization']['record'] == '_Axis/Logs/' + item['transaction'] + '.md'
                and plan['from_version'] == row['version'] and plan['to_version'] == route.grant['target']
                and plan['source']['commit'] == item['commit'], 'different release, plan or transaction')
        require(engine.classification(plan)['classification'] == 'routine' and not plan['required_decisions'],
                'exception - only the installed updater’s verified owner route can decide')
        engine.merge_clear(store.root)
        engine.lease(store.root, store.session)
        engine.validate_plan(store.root, plan)
        require(engine.live(store.root, plan, 'before'), 'update inputs changed')
        route.guard()
        settings = config(store, 'SETTINGS.md')
        after = next((c['after']['sha256'] for c in plan['changes'] if c['path'] == settings), row['settings'])
        return route.receipt('updating', transaction=item['transaction'], plan=item['plan'], settings_after=after,
                             commit=item['commit'], state='reserved - use installed update gates once')


def adopted(store, route, checkpoint, checks_log):
    with store.locked():
        item = route.item
        row = route.guard(change=('version', 'release', 'next', 'pending', 'history', 'settings', 'brief_hash'))
        receipt = earlier(store, 'updating', route.key)
        require(receipt and receipt['transaction'] == item['transaction'] and receipt['plan'] == item['plan'],
                'missing prior phase or plan mismatch')
        tx = item['transaction']
        completed = update_state(store)[1][tx]
        if completed['outcome'] == 'rolled-back':
            require(row['release'] == item['expected']['release'] and completed['plan_sha256'] == item['plan'],
                    'check rollback postimages')
            return route.finish('rolled back', transaction=tx)
        require(receipt['by'] != store.session and completed['outcome'] == 'consumed' and completed['session'] == store.session
                and completed['plan_sha256'] == item['plan'] and completed['target_commit'] == item['commit']
                and completed['to_version'] == row['version'] == route.grant['target'], 'adoption receipt mismatch')
        if not row['repository']:
            return route.finish('adopted', transaction=tx, reason='checkpoint unavailable - no exact-root repository')
        require(checks_log, 'adopted - child must finish checks and local checkpoint')
        checks = store.io.read('_Axis/Logs/' + stamp_id(checks_log) + '.md')
        require(checks.splitlines() == ['Tree adoption checks passed', '', 'by: Main Agent',
                'session: ' + store.session, 'transaction: ' + tx, 'plan-sha256: ' + item['plan'],
                'version: ' + row['version'], 'commit: ' + str(checkpoint), 'standard checks and hooks: passed'],
                'missing exact child-side checks')
        git = git_checkpoint(store, checkpoint, '_Axis/CHANGELOG.md', store.io.read('_Axis/CHANGELOG.md', limit=4194304))
        name = '_Axis/Updates/' + tx + '/completed.json'
        require(git('cat-file', 'blob', checkpoint + ':' + name) == store.io.read(name).encode(),
                'adoption receipt is absent from checkpoint')
        git('diff', '--no-ext-diff', '--quiet', '--ignore-submodules', checkpoint, '--')
        require(not git('ls-files', '--others', '--exclude-standard', '--', '_Axis/Resources', '_Axis/Commands',
                        '_Axis/Practices', '_Axis/Rules', '_Axis/Updates', '_Instructions'),
                'eligible update changes remain uncommitted')
        return route.finish('verified', transaction=tx, checkpoint=checkpoint, checks=checks_log,
                            checks_sha256=digest(checks))


def execute(route, *, original=False, checkpoint=None, plan_file=None, checks_log=None, verify=False):
    store = route.store
    require(route.local == route.path, 'only the target Main executes')
    action = route.item['action']
    require(route.item['expected']['session'] in (None, store.session)
            or action == 'recover' or action == 'update' and verify, 'target session changed')
    admitted(store, missing=action in ('initialize', 'recover'))
    # A result exists even when receipt delivery or collection was interrupted.
    done = earlier(store, 'result', route.key)
    if done:
        require(done['after'] == digest(facts(route.local_row())), 'changed after result - reconcile locally')
        return done['id']
    if action == 'initialize':
        return initialize(route, original=original)
    if action == 'repair':
        return repair(route, checkpoint)
    if action == 'update':
        return (adopted(store, route, checkpoint, checks_log) if verify else preflight_update(route, plan_file))
    with store.locked():
        if action == 'recover':
            row = route.guard(change=('pending', 'history', 'next', 'index', 'plugins', 'registry', 'brief_hash', 'placed'))
            tx = route.item['expected']['pending'][0]['transaction']
            recovery = update_state(store)[1][tx]
            require(recovery['outcome'] == 'consumed' and recovery['session'] == row['session'],
                    'verify adoption in the freshly admitted child Main')
            return route.finish('recovered', transaction=tx)
        require(action == 'wake', 'unsupported operation')
        route.guard()
        return route.finish('up to date' if route.item['expected']['next'] == 'up to date' else 'started')


def repair_evidence(child, result, expected, row, key):
    """Independently reconstruct the old index without trusting a receipt's paths."""
    require(result['before'] == expected['index'] and result['repaired'] == row['index']
            and result['before'] != result['repaired'] and len(result['changes']) == 1, 'repair unverified')
    change = result['changes'][0]
    match = re.fullmatch(r'\.\./_Axis/Task/([0-9.Z]+)\.md', change['old'])
    require(match and ID.fullmatch(match[1]) and change['new'] == '../_Axis/Tasks/' + match[1] + '.md',
            'unexpected task destination')
    child.path('_Axis/Tasks/' + match[1] + '.md')
    text = child.io.read(config(child, 'TASKS.md'))
    lines = text.splitlines(keepends=True)
    number = change['line']
    require(type(number) is int and 1 <= number <= len(lines)
            and lines[number - 1].strip() == '[Details...](' + change['new'] + ')', 'unexpected repair site')
    lines[number - 1] = lines[number - 1].replace(change['new'], change['old'])
    require(digest(''.join(lines)) == result['before'], 'other index content changed')
    pattern = r'[0-9a-f]{40,64}' if row['repository'] else r'_Trash/\d{4}-\d\d-\d\d--Tree-' + key + '/TASKS.md'
    require(re.fullmatch(pattern, result['checkpoint']), 'invalid undo reference')


def collect(store, order, path, receipt, *, verified_route=False):
    """The original Main independently reads local results, placement and current target."""
    require(verified_route, 'verify the returning session and response chain')
    with store.locked():
        previous = current(store, order)
        data = read_json(C.canonical(previous))
        item = data['progress'][path]
        require(item['state'] == 'issued', 'no outstanding ticket')
        live = refreshed(store.root, data)
        row = live[path]
        require(row['next'] != 'held' and not row['pending'] and row['session'], 'reconcile child state')
        child = C.Store(store.root / path, row['session'])
        result = load(child, receipt)
        route = Route(child, store.root, order, path, item['ticket'], result['via'], verified_route=True)
        require(result['kind'] == 'result' and result['key'] == route.key and result['by'] == child.session
                and result['path'] == path and result['order'] == order and result['project'] == row['project']
                and result['activation'] == admitted(child, missing=not row['project'], foreign=True)
                and result['after'] == digest(facts(row)), 'result does not match the child')
        allowed = {'initialize': ('initialized',), 'recover': ('recovered',), 'wake': ('up to date', 'started'),
                   'repair': ('verified', 'no repair needed'), 'update': ('adopted', 'verified', 'rolled back')}
        state = result['state']
        require(state in allowed[item['action']], 'unexpected result')
        expected = item['expected']
        if item['action'] == 'initialize':
            intent = load(child, result['intent'])
            require(expected['project'] is None and row['project'] and row['brief'] == expected['brief']
                    and intent['kind'] == 'initializing' and intent['key'] == route.key
                    and intent['before'] == expected['brief_hash'] and intent['after'] == row['brief_hash']
                    and intent['project'] == row['project'] and intent['by'] == child.session,
                    'unverified initialization')
        else:
            require(row['project'] == expected['project'], 'project ID changed')
        if item['action'] == 'repair' and state == 'verified':
            repair_evidence(child, result, expected, row, route.key)
        if item['action'] == 'repair' and state == 'no repair needed':
            require(row['index'] == expected['index'], 'unexpected change during no-op')
        if item['action'] == 'recover':
            tx = expected['pending'][0]['transaction']
            done = update_state(child)[1][tx]
            require(result['transaction'] == tx and done['outcome'] == 'consumed' and done['session'] == child.session,
                    'unverified recovery')
        if item['action'] == 'update':
            completed = update_state(child)[1][item['transaction']]
            require(completed['plan_sha256'] == item['plan'] and completed['target_commit'] == item['commit'],
                    'unverified update')
            if state == 'rolled back':
                require(completed['outcome'] == 'rolled-back' and row['version'] == expected['version'],
                        'rollback unverified')
            else:
                require(completed['outcome'] == 'consumed' and completed['session'] == child.session
                        and completed['to_version'] == row['version'] == data['grant']['target']
                        and child.session != expected['session'], 'unverified adoption')
                if state == 'verified':
                    require(row['repository'] and re.fullmatch('[0-9a-f]{40,64}', result['checkpoint']) and
                            digest(child.io.read('_Axis/Logs/' + stamp_id(result['checks']) + '.md')) ==
                            result['checks_sha256'], 'unverified checkpoint or checks')
        if result.get('reason'):
            require(state == 'adopted' and result['reason'] == 'checkpoint unavailable - no exact-root repository',
                    'unexpected status detail')
        data['history'].append(dict(path=path, receipt=receipt, state=state, ticket=item['ticket']))
        data['progress'][path] = dict(state=state, after=result['after'], receipt=receipt, settings=row['settings'],
                                      reason=result.get('reason'))
        save(store, previous, data)
        return {k: result[k] for k in ('state', 'id', 'project', 'reason', 'transaction', 'changes', 'checkpoint')
                if k in result}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('inventory', 'preview', 'open', 'status', 'decision', 'decide',
                        'issue', 'relay', 'receive', 'collect', 'resume', 'revoke', 'close'))
    parser.add_argument('--root', default='.')
    parser.add_argument('--operation', choices=('repair', 'update'))
    parser.add_argument('--target')
    parser.add_argument('--expires')
    parser.add_argument('--starts', type=int)
    parser.add_argument('--concurrency', type=int, default=1)
    parser.add_argument('--exclude', action='append', default=[])
    for name in ('session', 'key-file', 'log', 'order', 'path', 'source', 'ticket', 'receipt', 'plan',
                 'plan-file', 'transaction', 'commit', 'checkpoint', 'checks-log'):
        parser.add_argument('--' + name)
    parser.add_argument('--via', action='append', default=[])
    for name in ('verified-owner', 'verified-route', 'original', 'verify'):
        parser.add_argument('--' + name, action='store_true')
    a = parser.parse_args(argv)
    try:
        command = a.command
        root = canonical(a.root)
        if command == 'inventory':
            value = inventory(root, a.operation, a.target)
        elif command == 'preview':
            grant = proposal(root, a.operation, a.target, a.expires, a.starts, a.concurrency, a.exclude)
            value = {'scope_sha256': digest(grant), 'grant': grant}
        else:
            require(a.session and a.key_file, 'responsible Main session and key-file proof required')
            store = C.Store(root, a.session, proof=a.key_file)
            store.require_main()
            if command == 'open':
                grant = proposal(root, a.operation, a.target, a.expires, a.starts, a.concurrency, a.exclude)
                value = open_order(store, grant, a.log, verified_owner=a.verified_owner)
            elif command == 'status':
                value = status(store, a.order)
            elif command == 'decision':
                data = current(store, a.order)
                row = refreshed(root, data)[a.path]
                require(row['next'] == 'awaiting decision' and HASH.fullmatch(a.plan or ''), 'exact pause plan required')
                value = dict(scope_sha256=decision_pin(data, row, a.plan), plugins=row['plugins'])
            elif command == 'decide':
                value = decide(store, a.order, a.path, a.plan, a.log, verified_owner=a.verified_owner)
            elif command == 'issue':
                value = issue(store, a.order, a.path, plan=a.plan, transaction=a.transaction, commit=a.commit)
            elif command in ('relay', 'receive'):
                route = Route(store, a.source, a.order, a.path, a.ticket, a.via, verified_route=a.verified_route)
                value = (route.relay() if command == 'relay' else
                         execute(route, original=a.original, checkpoint=a.checkpoint,
                                 plan_file=a.plan_file, checks_log=a.checks_log, verify=a.verify))
            elif command == 'collect':
                value = collect(store, a.order, a.path, a.receipt, verified_route=a.verified_route)
            else:
                value = control(store, a.order, command, a.path)
        print(json.dumps(value, sort_keys=True))
        return 0
    except HOLD as error:
        print(json.dumps({'status': 'held', 'reason': reason(error)}, sort_keys=True))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
