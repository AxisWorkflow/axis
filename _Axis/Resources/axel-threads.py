#!/usr/bin/env python3
"""File-based Axel exchanges. Main writes Messages; Axel queues bounded capture proposals."""
import argparse
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import uuid
from urllib.parse import quote

sys.dont_write_bytecode = True


def sibling(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


transport = sibling('coordination-submissions')
core = transport.core
view = sibling('axel-threads-view')
SCHEMA = 'axis.axel-exchange/v1'
CAPTURE = 'Axis conversation capture v1\n'
TOKEN = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}\Z')
HEX = re.compile(r'[a-f0-9]{64}\Z')
GROUP_CONTEXT = {'container', 'effective_audience', 'audience_version', 'audience_proof', 'reader_digest'}
KINDS = {'open': 'request', 'delegate': 'assignment', 'question': 'question',
         'answer': 'answer', 'revise': 'request', 'result': 'result', 'validate': 'validation',
         'notify': 'receipt', 'conflict': 'question', 'resolve': 'decision', 'reroute': 'decision'}
STATES = {'prepared', 'provider-accepted', 'uncertain', 'delivered', 'acknowledged'}
FAILURES = (ValueError, OSError, core.CoordinationError, core._START.Fault)


def check(value, message):
    if not value:
        raise ValueError(message)


def string(value, field, limit):
    check(isinstance(value, str) and value.strip() and len(value.encode()) <= limit
          and '\x00' not in value, 'invalid or oversized ' + field)
    return value


def token(value, field):
    check(isinstance(value, str) and TOKEN.fullmatch(value), 'invalid ' + field)
    return value


def project(value):
    check(isinstance(value, str) and str(uuid.UUID(value)) == value, 'invalid project UUID')
    return value


def fields(data, required, optional):
    check(isinstance(data, dict) and required <= data.keys() <= required | optional,
          'missing or unexpected fields (required: ' + ', '.join(sorted(required)) + ')')


def observation_time(value):
    string(value, 'observed time', 64)
    if core._START.ID.fullmatch(value):
        core.timestamp(value)
    else:
        instant = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
        check(instant.utcoffset() is not None, 'observed time must include a timezone')


def route_fields(data):
    if 'audience' in data:
        check(data['audience'] in ('private', 'group', 'open'), 'invalid audience')
    if 'return_pin' in data:
        check(isinstance(data['return_pin'], str) and HEX.fullmatch(data['return_pin']), 'invalid route pin')
    if GROUP_CONTEXT.intersection(data):
        check(GROUP_CONTEXT <= data.keys() and data.get('audience') == data.get('container') == 'group'
              and data.get('effective_audience') in ('owner-only', 'shared') and data.get('return_pin'),
              'incomplete group audience record')
        check(type(data['audience_version']) is int and data['audience_version'] > 0
              and isinstance(data['reader_digest'], str) and HEX.fullmatch(data['reader_digest']),
              'invalid group audience version')
        string(data['audience_proof'], 'group proof reference', 1024)


def capture_fields(data):
    fields(data, {'body', 'speaker', 'recipient', 'subject', 'route'},
           GROUP_CONTEXT | {'predecessor', 'observed', 'event_digest', 'reply_digest', 'speaker_digest', 'omission', 'attachments', 'audience', 'return_pin', 'clarification', 'clarification_answer',
                  'authority', 'facts'})
    route_fields(data)
    check(data['speaker'] in ('owner', 'participant', 'axel', 'outside'), 'invalid speaker')
    # Open mail is data from outside: never the owner's words, never threaded into an owner exchange.
    check((data['speaker'] == 'outside') == (data.get('audience') == 'open'), 'outside mail must be open data')
    if data['speaker'] == 'outside':
        check(data.get('authority') == 'data' and isinstance(data.get('facts'), dict)
              and not ({'predecessor', 'reply_digest', 'clarification', 'clarification_answer', 'attachments'} & data.keys()),
              'outside mail is data only')
        sibling('axel-routing-contract').mail_facts(data['facts'])
    if 'authority' in data:
        check(data['authority'] == 'data' or (isinstance(data['authority'], str)
              and data['authority'].startswith('owner-except:') and len(data['authority']) <= 128), 'invalid authority')
    token(data['recipient'], 'recipient')
    token(data['route'], 'route')
    string(data['subject'], 'subject', 160)
    string(data['body'], 'body', core.MAX_BODY)
    if data['body'].lstrip().startswith('AXEL') and data['speaker'] != 'outside':
        check(sibling('axel-routing-contract').filing_command(data['body']) is None,
              'file-only instructions require project-local filing')
    if 'observed' in data:
        observation_time(data['observed'])
    if 'predecessor' in data:
        core.identity(data['predecessor'])
    for field in ('event_digest', 'reply_digest', 'speaker_digest', 'clarification_answer'):
        if field in data:
            check(isinstance(data[field], str) and HEX.fullmatch(data[field]), 'invalid ' + field)
    if 'omission' in data:
        string(data['omission'], 'omission', 512)
    if 'clarification_answer' in data:
        check('predecessor' in data and data.get('audience') == 'private' and data['speaker'] == 'owner',
              'clarification answer must be a private reply')
    if 'clarification' in data:
        string(data['clarification'], 'clarification question', 2048)
        check((data.get('audience') == 'private' or data.get('effective_audience') == 'owner-only') and data['speaker'] == 'owner'
              and 'event_digest' in data and 'predecessor' not in data, 'clarification must remain unassigned')
    refs = data.get('attachments', [])
    check(isinstance(refs, list) and len(refs) <= 16, 'invalid attachments')
    for item in refs:
        fields(item, {'path', 'size', 'sha256'}, set())
        path = core.relative(item['path'])
        check(all(not part.startswith('.') and not transport.protected_part(part)
                  for part in path.split('/')), 'protected attachment reference')
        check(type(item['size']) is int and 0 <= item['size'] <= core.MAX_ATTACHMENT
              and isinstance(item['sha256'], str) and HEX.fullmatch(item['sha256']), 'invalid attachment reference')


def capture(store, log, data, *, recheck_group=None):
    store.guard()
    lines = store.io.marker_body().splitlines()
    marker = lines[0]
    check(any(marker.startswith(prefix) for prefix in ('Assistant: ', 'Axel: ', 'Group Agent: ')),
          'Axel capture requires the project assistant or bound group session')
    capture_fields(data)
    versioned = 'audience_version' in data
    group_pins = [line for line in lines if line.startswith('axel-group-pin:')]
    expected_pins = ['axel-group-pin: ' + data['return_pin']] if versioned else []
    check(group_pins == expected_pins, 'group session requires its original audience pin')
    if versioned:
        check(callable(recheck_group), 'verified group capture required')
        recheck_group()
    if marker.startswith('Group Agent: '):
        check(data.get('audience') == 'group' and (data.get('effective_audience') == 'shared'
              if versioned else data['speaker'] != 'owner'), 'shared group capture required')
        if data.get('attachments'):
            lines = store.io.marker_body().splitlines()
            names = [line[9:] for line in lines if line.startswith('surface: ')]
            check(len(names) == 1 and 'session: ' + store.session in lines, 'group attachment scope unavailable')
            bound = core._START.Admission(store.root).surfaces().get(names[0])
            check(bound and bound[0]['name'] == 'GroupAgent' and bound[1]
                  and all(ref['path'].split('/')[0] in bound[1] for ref in data['attachments']),
                  'attachment outside admitted group surface')
    else:
        check(data.get('audience', 'private') == 'private' or
              (data.get('audience') == 'open' and data['speaker'] == 'outside') or
              (versioned and data['effective_audience'] == 'owner-only' and data['speaker'] == 'owner'),
              'private owner capture required')
    body = CAPTURE + core.canonical(data).decode()
    check(len(body.encode()) <= core.MAX_BODY, 'capture exceeds record limit; retain a scoped reference and explicit omission')
    if versioned:
        recheck_group()
    return transport.submit_proposal(store, log, body)


def retained_envelope(store, name):
    check(isinstance(name, str) and re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z\.md', name),
          'invalid import handle')
    raw = transport.read_bytes(store.path('_Axis/Submissions/_received/' + name))
    envelope = transport.decode(raw)
    check(envelope['submission'] + '.md' == name and envelope['destination'] == store.project_id(),
          'retained envelope destination or name mismatch')
    return envelope


def retained_source(store, record, mapping):
    name = mapping['submission']
    envelope = retained_envelope(store, name)
    check(core.digest(envelope) == mapping['submission_digest']
          and envelope['destination'] == store.project_id()
          and envelope['submission'] + '.md' == name
          and envelope['route'] == [mapping['origin_project'], store.project_id()], 'import mapping mismatch')
    source = envelope['record']
    check(source['project'] == mapping['origin_project'] == envelope['origin_project']
          and source['id'] == mapping['origin_message'] == envelope['origin_message']
          and core.digest(source) == mapping['digest'] == envelope['digest']
          and source['kind'] == record['kind'] and source['body'] == record['body'],
          'import source differs from local mapping')
    core.accepted(source)
    return source


def event_record(store, record, local, link=None):
    """Only explicit thread metadata establishes membership. Legacy correlations never do."""
    data = record.get('data', {})
    source = record
    capture_data = None
    mapping = data.get('transport')
    if isinstance(mapping, dict):
        if 'axel' not in mapping.get('source_data', {}):
            return None
        source = retained_source(store, record, mapping)
    elif 'proposal' in data and record['body'].startswith(CAPTURE):
        proposal = data['proposal']
        envelope = retained_envelope(store, proposal['submission'])
        check(core.digest(envelope) == proposal['digest'] and envelope['body'] == record['body']
              and envelope['origin_session'] == proposal['origin_session']
              and envelope['origin_log'] == proposal['origin_log'], 'capture source differs from imported proposal')
        capture_data = json.loads(record['body'][len(CAPTURE):], object_pairs_hook=core._unique_pairs)
        capture_fields(capture_data)
    if capture_data is None and 'axel' not in source['data']:
        return None
    core.accepted(record)
    ref = source['project'] + '/' + source['id']
    if capture_data is None:
        meta = dict(source['data']['axel'])
        check(meta.pop('schema') == SCHEMA, 'unsupported Axel exchange schema')
        check(meta['event'] in KINDS, 'unsupported Axel event')
        project(meta['owner'])
        route_fields({k: v for k, v in meta.items() if v is not None})
        token(meta['route'], 'recorded route')
        string(meta['subject'], 'recorded subject', 160)
        if meta['event'] == 'open':
            check(meta['owner'] == source['project'] and not mapping, 'invalid opening owner')
        else:
            for key in ('thread', 'branch', 'predecessor', 'basis'):
                reference(meta[key])
            check(isinstance(meta.get('predecessor_digest'), str) and HEX.fullmatch(meta['predecessor_digest']),
                  'missing predecessor digest')
            if meta['event'] == 'delegate':
                check(meta['owner'] == meta['destination'] != source['project'], 'invalid branch assignment')
            else:
                assigning = meta['branch'].split('/')[0]
                check(source['project'] in (assigning, meta['owner']), 'source outside recorded branch')
                if mapping:
                    check({assigning, meta['owner']} == {source['project'], record['project']},
                          'return bypasses the assigning or responsible project')
        check(source['kind'] == KINDS[meta['event']], 'event kind mismatch')
        if mapping:
            check(meta.get('destination') == record['project'], 'message addressed to a different project')
        body = source['body']
        speaker = meta['speaker']
        recorder = source['issuer']['session']
        attachments = source['attachments']
    else:
        parent = local.get(capture_data.get('predecessor'))
        if 'predecessor' in capture_data:
            check(parent is not None, 'capture predecessor unavailable')
            if capture_data.get('return_pin') and parent.get('return_pin'):
                check(capture_data['return_pin'] == parent['return_pin'], 'captured reply return binding mismatch')
            if capture_data.get('audience') == 'group':
                check(capture_data['route'] == parent['route'] and parent.get('audience') == 'group',
                      'captured group reply is outside its original audience')
        body = capture_data['body']
        speaker = capture_data['speaker']
        meta = {'event': 'answer' if parent else 'open', 'subject': capture_data['subject'],
                'thread': parent['thread'] if parent else None, 'branch': parent['branch'] if parent else None,
                'owner': parent['owner'] if parent else record['project'],
                'route': parent['route'] if parent else capture_data['route'],
                'predecessor': parent['source'] if parent else None,
                'basis': parent['instruction'] if parent else None, 'speaker': speaker,
                'channel': capture_data['route'], 'recipient': capture_data['recipient'],
                'proposal': dict(proposal, log_digest=envelope['log_digest']), 'capture_evidence': 'recorded-only',
                'return_pin': parent.get('return_pin') if parent else capture_data.get('return_pin'),
                'audience': parent.get('audience') if parent else capture_data.get('audience'),
                **{k: v for k, v in capture_data.items() if k in GROUP_CONTEXT or k in ('observed', 'event_digest', 'reply_digest', 'speaker_digest', 'omission', 'clarification', 'clarification_answer')}}
        recorder = data['proposal']['origin_session']
        attachments = capture_data.get('attachments', [])
    event = meta['event']
    thread = ref if event == 'open' else meta['thread']
    branch = ref if event in ('open', 'delegate') else meta['branch']
    instruction = ref if event in ('open', 'delegate', 'revise', 'resolve') else meta['basis']
    return dict(meta, thread=thread, branch=branch, instruction=instruction, source=ref,
                observed_project=record['project'],
                source_digest=core.digest(source), local_id=record['id'], body=body,
                recorder=recorder, speaker=speaker, recorded_at=source['created'],
                observed_at=record['created'], attachments=attachments,
                recipient=meta.get('recipient', source['recipient']),
                transport=mapping and {'submission': mapping['submission'], 'digest': mapping['digest']},
                link=link or store.record_link('Messages', record['id']))


def recover_readable_messages(store, legacy_rows, warnings):
    """Inventory verified readable siblings for inspection only. Writers keep the normal strict check."""
    locations = {}
    try:
        for path in store._message_paths():
            locations[path] = False
        for path, shared_legacy_folder in store._archive_paths('Messages'):
            locations.setdefault(path, shared_legacy_folder)
    except FAILURES as exc:
        warnings.append('Message inventory incomplete: ' + str(exc))
    found = {}
    ambiguous = set()
    project_id = store.project_id()
    for path, mixed in locations.items():
        try:
            record = core.read_record(path)
            if mixed and (record['family'] != 'Messages' or record['project'] != project_id):
                continue
            check(record['id'] == path.stem and record['family'] == 'Messages'
                  and record['project'] == project_id, 'Message identity mismatch')
        except FAILURES as exc:
            if not mixed:
                link = quote(os.path.relpath(path, store.root / '_Axis').replace(os.sep, '/'), safe='/')
                legacy_rows.append({'id': path.stem, 'subject': 'Unverified historical record', 'link': link})
                warnings.append(path.stem + ': ' + str(exc))
                ambiguous.add(path.stem)
            continue
        if path.stem in found:
            ambiguous.add(path.stem)
            warnings.append(path.stem + ': ambiguous Message location')
        found[path.stem] = record
    return [found[ident] for ident in sorted(found) if ident not in ambiguous]


class _History:
    def __init__(self, store, strict=False):
        self.local = {}
        self.legacy = []
        self.warnings = []
        self.project = store.project_id()
        self.observed_at = core.stamp(store.now())
        try:
            store.require_history()
        except FAILURES as exc:
            self.warnings.append(str(exc))
        try:
            self.records = store.records('Messages')
        except FAILURES as exc:
            if strict:
                raise
            self.warnings.append('Incomplete Message history: ' + str(exc))
            self.records = recover_readable_messages(store, self.legacy, self.warnings)
        self.evidence = {}
        # Resolve typical live and archived Individual/Team links once per inventory.
        # The core resolver still covers general and external archives on demand.
        links = {}
        try:
            for path in store._message_paths():
                links[path.stem] = quote(path.relative_to(store.root / '_Axis').as_posix(), safe='/')
        except FAILURES as exc:
            self.warnings.append(str(exc))
        for rec in self.records:
            data = rec.get('data', {})
            link = links.get(rec['id']) or store.record_link('Messages', rec['id'])
            if rec['issuer']['role'] == 'main' and ('axel_queue' in data or 'disposition_of' in data):
                target = data.get('disposition_of') or data['axel_queue']['local_id']
                core.accepted(rec)
                self.evidence.setdefault(target, []).append({
                    'id': rec['id'], 'project': self.project, 'status': data.get('outcome', 'queued'),
                    'reference': data.get('reference') or data.get('axel_queue'),
                    'link': link})
                continue
            try:
                event = event_record(store, rec, self.local, link)
            except FAILURES + (KeyError, TypeError, AttributeError) as exc:
                self.warnings.append(rec['id'] + ': ' + str(exc))
                event = None
            if event:
                self.local[rec['id']] = event
            else:
                self.legacy.append({'id': rec['id'], 'subject': rec['subject'],
                                    'link': link})
        # Verify what this project actually has, without depending on a remote project
        # or on the order in which concurrent submissions were received.
        sources = {e['source']: e for e in self.local.values()}
        for ident, event in list(self.local.items()):
            anchor = sources.get(event['branch'])
            parent = sources.get(event['predecessor'])
            problem = None
            if anchor and (anchor['owner'], anchor['thread']) != (event['owner'], event['thread']):
                problem = 'branch ownership differs from its anchor'
            elif parent and event.get('predecessor_digest') and parent['source_digest'] != event['predecessor_digest']:
                problem = 'predecessor digest differs from local evidence'
            elif parent and (parent['thread'] != event['thread'] or
                             (event['event'] != 'delegate' and parent['branch'] != event['branch'])):
                problem = 'predecessor belongs to another thread or branch'
            if problem:
                self.warnings.append(ident + ': ' + problem)
                self.legacy.append({'id': ident, 'subject': event['subject'], 'link': event['link']})
                del self.local[ident]
        for event in self.local.values():
            event['observations'] = self.evidence.get(event['local_id'], [])

    def summary(self):
        return view.summarize(self.project, self.local.values())


class History(_History):
    """Private, local history for an admitted reader. The portfolio validates each separate root."""

    def __init__(self, store):
        private_reader(store)
        super().__init__(store)


def send_fields(data):
    fields(data, {'event', 'operation', 'body'}, GROUP_CONTEXT | {'subject', 'route', 'speaker', 'recipient',
           'predecessor', 'destination', 'constraints', 'expected', 'evidence', 'state', 'links',
           'resolves', 'attachments', 'observed', 'channel', 'expires', 'related', 'return_pin', 'audience', 'send_key'})
    route_fields(data)
    check(isinstance(data['event'], str) and data['event'] in KINDS, 'unknown event')
    string(data['operation'], 'operation', 160)
    string(data['body'], 'body', core.MAX_BODY)
    if data['body'].lstrip().startswith('AXEL'):
        check(sibling('axel-routing-contract').filing_command(data['body']) is None,
              'file-only instructions require project-local filing')
    for field, limit in [('subject', 160), ('constraints', 2048), ('expected', 1024), ('evidence', 1024)]:
        if field in data:
            string(data[field], field, limit)
    for key in ('speaker', 'recipient', 'route', 'channel'):
        if key in data:
            token(data[key], key)
    if 'destination' in data:
        project(data['destination'])
    if 'expires' in data:
        core.timestamp(data['expires'])
    if 'observed' in data:
        observation_time(data['observed'])
    if 'related' in data:
        reference(data['related'])
    for item in data.get('attachments', []):
        path = core.relative(item['path'])
        check(all(not part.startswith('.') and not transport.protected_part(part) for part in path.split('/')),
              'protected attachment reference')
    links = data.get('links', [])
    check(isinstance(links, list) and len(links) <= 16, 'invalid work links')
    for link in links:
        check(isinstance(link, str) and re.fullmatch(r'(Tasks|Teams|Jobs|Logs|Messages)/[^/]+', link),
              'invalid work record reference')
        core.identity(link.split('/')[1])
    if 'resolves' in data:
        check(data['event'] == 'resolve' and isinstance(data['resolves'], list)
              and 1 <= len(data['resolves']) <= 16, 'invalid conflict resolution references')
        for ref in data['resolves']:
            reference(ref)


def reference(ref):
    check(isinstance(ref, str) and ref.count('/') == 1, 'invalid exchange reference')
    pid, ident = ref.split('/')
    project(pid)
    core.identity(ident)
    return ref


def work_bytes(store, ref):
    family, ident = ref.split('/')
    if family in ('Teams', 'Jobs', 'Messages'):
        # These families have nested storage and legacy locations. Digest the same canonical
        # payload that cross-project transport verifies, independent of its physical layout.
        return core.canonical(store.read(family, ident))
    return store._authority_bytes('_Axis/' + ref + '.md')


def work_sources(store, links):
    evidence = []
    for ref in links:
        raw = work_bytes(store, ref)
        item = {'ref': ref, 'project': store.project_id(), 'sha256': core.digest(raw), 'bytes': len(raw)}
        evidence.append(item)
    return evidence


def metadata(store, history, data):
    event = data['event']
    pid = history.project
    meta = {key: val for key, val in data.items() if key not in ('body', 'operation', 'attachments', 'expires')}
    meta.update(schema=SCHEMA, operation=data['operation'], input_digest=core.digest(data))
    meta.setdefault('speaker', 'main')
    if data.get('links'):
        meta['work_sources'] = work_sources(store, data['links'])
    if event == 'open':
        check('predecessor' not in data and 'destination' not in data and
              all(k in data for k in ('subject', 'route', 'speaker')), 'open requires a local subject, speaker and route')
        meta.update(thread=None, branch=None, predecessor=None, basis=None, owner=pid)
    else:
        prev = history.local.get(core.identity(data.get('predecessor')))
        check(prev is not None, 'predecessor missing or unthreaded')
        check(event == 'reroute' or 'route' not in data or data['route'] == prev['route'],
              'return route differs from predecessor')
        if event in ('result', 'validate', 'delegate', 'notify', 'resolve'):
            row = next(r for r in history.summary() if r['branch'] == prev['branch'])
            pending = set(row['open_conflicts'])
            if len(row['instruction_heads']) > 1:
                pending.update(h['source'] for h in row['instruction_heads'])
            check(not pending or event == 'resolve' and pending <= set(data.get('resolves', [])),
                  'conflicting brief requires explicit resolution before dependent work')

        meta.update(thread=prev['thread'], branch=prev['branch'], subject=data.get('subject', prev['subject']),
                    predecessor=prev['source'], predecessor_digest=prev['source_digest'],
                    basis=prev['instruction'], owner=prev['owner'], route=prev['route'])
        for field in ('return_pin', 'audience', *sorted(GROUP_CONTEXT)):
            check(event == 'reroute' or field not in data or data[field] == prev.get(field),
                  'return binding differs from predecessor')
            if field in prev:
                meta[field] = prev[field]
        if event == 'reroute':
            check(all(data.get(k) for k in ('route', 'audience', 'return_pin', 'evidence'))
                  and data.get('speaker') == 'owner' and 'destination' not in data,
                  'explicit owner words, evidence and a pinned local return route required')
            meta.update({k: data[k] for k in ('route', 'audience', 'return_pin')})
            for key in GROUP_CONTEXT:
                meta.pop(key, None)
            meta.update({key: data[key] for key in GROUP_CONTEXT if key in data})
        target = data.get('destination')
        if event == 'delegate':
            check(target and target != pid and 'constraints' in data and 'expected' in data,
                  'delegation requires another project, constraints and expected answer')
            meta.update(owner=target, parent_branch=prev['branch'])
        else:
            assigning = prev['branch'].split('/')[0]
            if target:
                check(target != pid and {target, pid} == {assigning, prev['owner']},
                      'return and revision must use the immediate branch handoff')
            check(pid in (assigning, prev['owner']), 'project does not own this handoff')
        if event == 'result':
            check(pid == prev['owner'], 'only assigned project records the result')
        if event == 'validate':
            check(prev['event'] == 'result' and data.get('evidence'), 'validation requires its result and evidence')
        if event == 'notify':
            string(data.get('send_key'), 'intended send key', 160)
            previous = [e for e in history.local.values() if e['event'] == 'notify'
                        and e.get('send_key') == data['send_key']]
            check(all(e['predecessor'] == prev['source'] for e in previous),
                  'notification retry must use the same intended reply')
            ranks = {'prepared': 0, 'uncertain': 1, 'provider-accepted': 2, 'delivered': 3, 'acknowledged': 4}
            check(not previous or all(ranks[e['state']] <= ranks.get(data.get('state'), -1) for e in previous),
                  'notification state regressed; reconcile the intended send')
            check(data.get('state') in STATES and data.get('evidence') and not target,
                  'notification requires a state, evidence and local route')
        if event == 'resolve':
            check(data.get('resolves'), 'resolution must identify conflicting instructions')
            known = {e['source'] for e in history.local.values() if e['branch'] == prev['branch']}
            check(set(data['resolves']) <= known, 'unknown or unrelated resolution target')
    return meta


def append_message(store, kind, body, recipient, correlation, data, attachments=None, expires=None):
    # Caller holds the Main lock across replay lookup and publication.
    title = (body.splitlines() or [kind])[0].strip()[:66].rstrip() or kind
    payload = {'kind': kind, 'subject': kind.capitalize() + ': ' + (title or recipient),
               'body': body, 'recipient': recipient, 'correlation': correlation, 'epoch': 0,
               'job': None, 'team': None, 'attachments': store.validate_attachments(attachments or []),
               'data': data}
    if expires:
        payload['expires'] = expires
    return store._record('Messages', payload)['record']


def send(store, data, destination=None):
    store.require_main()
    store.require_placement()
    send_fields(data)
    if destination is not None:
        _, path = transport.neighbour(store.root, Path(destination))
        check(core.Store(path).project_id() == data.get('destination'), 'destination UUID mismatch')
    with store.locked():
        store.require_history()
        history = _History(store, strict=True)
        prior = [r for r in history.records if r['project'] == history.project and core_role(r)
                 and r['data'].get('axel', {}).get('operation') == data['operation']]
        if prior:
            check(len(prior) == 1 and prior[0]['data']['axel']['input_digest'] == core.digest(data),
                  'operation already bound to different content')
            record = prior[0]
            status = 'reused'
        else:
            meta = metadata(store, history, data)
            record = append_message(store, KINDS[data['event']], data['body'],
                                    data.get('recipient', 'main'), data['operation'], {'axel': meta},
                                    data.get('attachments'), data.get('expires'))
            status = 'recorded'
        event = event_record(store, record, history.local)
    result = {k: event[k] for k in ('source', 'thread', 'branch', 'route')}
    result.update(id=record['id'], status=status)
    if destination is not None:
        try:
            queued = transport.export_message(store, destination, record['id'])
        except FAILURES as exc:
            return refresh(store, dict(result, status='delivery-held', reason=str(exc),
                                       delivery={'status': 'unconfirmed'}))
        # A crash after transport publication reuses the same queue handle and records this receipt.
        evidence = {'local_id': record['id'], 'destination': data['destination'], 'submission': queued['submission']}
        with store.locked():
            store.require_history()
            prior = [r for r in store.records('Messages') if core_role(r) and r['data'].get('axel_queue') == evidence]
            if not prior:
                append_message(store, 'receipt', 'Queued for receiving Main.', 'main', data['operation'],
                               {'axel_queue': evidence})
        result['delivery'] = queued
    return refresh(store, result)


def refresh(store, result):
    # The Message or Submission outcome survives a cache failure and can be retried independently.
    try:
        index = rebuild(store)
        result['index'] = {'status': index['status'], 'coverage': 'partial' if index['warnings'] else 'complete'}
    except FAILURES as exc:
        result['index'] = {'status': 'rebuild-required', 'reason': str(exc)}
    return result


def core_role(record):
    if record['issuer']['role'] != 'main':
        return False
    core.accepted(record)
    return True


def work_details(store, events):
    remaining = 65536
    for event in events:
        work = []
        for item in event.get('work_sources', []):
            ref = item['ref']
            checked = dict(item, status='referenced in originating project')
            if item['project'] == store.project_id():
                try:
                    family, ident = ref.split('/')
                    check(family in ('Messages', 'Teams', 'Jobs', 'Tasks', 'Logs'), 'unsupported work reference')
                    core.identity(ident)
                    raw = work_bytes(store, ref)
                    check(core.digest(raw) == item['sha256'], 'work source changed since the exchange')
                    excerpt = raw[:min(4096, remaining)]
                    remaining -= len(excerpt)
                    checked.update(status='verified', excerpt=excerpt.decode('utf-8', errors='ignore'),
                                   omitted_bytes=len(raw) - len(excerpt))
                except FAILURES as exc:
                    checked.update(status='unavailable', reason=str(exc))
            work.append(checked)
        event['work'] = work


def local_report(store, history, thread, offset, limit, legacy=False):
    if thread:
        reference(thread)
        rows = view.causal([e for e in history.local.values() if e['thread'] == thread])
    else:
        rows = history.legacy if legacy else history.summary()
    page = rows[offset:offset + limit]
    if thread:
        work_details(store, page)
    return {'project': history.project, 'coverage': 'partial' if history.warnings else 'complete',
            'observed_at': history.observed_at, 'warnings': history.warnings, 'legacy_count': len(history.legacy),
            'rows': page, 'total': len(rows),
            'next_offset': offset + limit if offset + limit < len(rows) else None}


def private_reader(store):
    """Check the caller before opening a Message, including reads with no active writer."""
    denied = 'a live Main or admitted private Axel session is required'
    try:
        check(store is not None and store.session is not None, denied)
        store.guard()
        lines = store.io.marker_body().splitlines()
        check(not any(line.startswith('axel-group-pin:') for line in lines), denied)
        row = core._START.role_of_subject(lines[0])
        check(row and 'session: ' + store.session in lines, denied)
        launched = os.environ.get('AXIS_SURFACE', '').strip()
        if row['name'] == 'Main' and not launched:
            return
        check(row['name'] in ('Assistant', 'Axel'), denied)
        surfaces = [line[9:] for line in lines if line.startswith('surface: ')]
        check(len(surfaces) == 1 and (not launched or launched == surfaces[0]), denied)
        admission = core._START.Admission(store.root)
        allowed = admission.surfaces().get(surfaces[0])
        check(allowed and allowed[0]['name'] == row['name'] and allowed[0]['serves'] == 'User'
              and allowed[1] is None, denied)
    except FAILURES + (KeyError, TypeError, AttributeError):
        raise ValueError(denied) from None


def inspection_session(root, sid):
    try:
        check(sid, 'missing session')
        store = core.Store(root, sid)
        private_reader(store)
        return store
    except FAILURES + (KeyError, TypeError):
        raise ValueError('a live Main or admitted private Axel session is required') from None


def portfolio_scope(reader, root):
    private_reader(reader)
    target = Path(root)
    if not target.is_absolute():
        target = reader.root / target
    check('..' not in target.parts and target.is_relative_to(reader.root), 'outside authorized portfolio')
    if target == reader.root:
        return reader.root
    tree = sibling('supervision-tree')
    relative = target.relative_to(reader.root)
    check(all(not part.startswith('.') and part not in tree.OPAQUE and not transport.protected_part(part)
              for part in relative.parts), 'outside authorized portfolio')
    # No discovery sweep. Validate only this named descendant and its enclosing recognized projects.
    check(transport.anchored(reader.root), 'unrecognized portfolio home')
    current = reader.root
    seen = {reader.project_id()}
    for part in relative.parts:
        current /= part
        transport.safe(current, directory=True)
        if transport.anchored(current):
            check(tree.retirement(current) is None, 'retired portfolio project')
            ident = core.Store(current).project_id()
            check(ident not in seen, 'copied portfolio identity')
            seen.add(ident)
        else:
            check(current != target, 'unrecognized portfolio project')
    return target


def inspect(store, thread=None, offset=0, limit=50, legacy=False):
    private_reader(store)
    check(type(offset) is int and offset >= 0 and type(limit) is int and 1 <= limit <= 100, 'invalid page')
    report = local_report(store, _History(store), thread, offset, limit, legacy)
    private_reader(store)
    return report


def join_exchanges(histories):
    copies = {}
    warnings = []
    for pid, history in histories.items():
        for event in history.local.values():
            copies.setdefault(event['source'], []).append(event)
    events = []
    for ref, items in copies.items():
        if len({item['source_digest'] for item in items}) != 1:
            warnings.append('Conflicting source digests for ' + ref)
            continue
        authored = next((item for item in items if ref.split('/')[0] == item['observed_project']), items[0])
        joined = dict(authored)
        joined['observed_at'] = max(item['observed_at'] for item in items)
        joined['observations'] = [obs for item in items for obs in item['observations']]
        joined['copies'] = [{k: item[k] for k in ('observed_project', 'local_id', 'link', 'transport', 'observed_at')}
                            for item in items]
        events.append(joined)
    return events, warnings


def portfolio(projects, offset=0, limit=50, thread=None, *, reader=None):
    check(reader is not None and getattr(reader, 'session', None), 'a private portfolio session is required')
    reader = inspection_session(reader.root, reader.session)
    check(1 <= len(projects) <= 100, 'provide 1 to 100 explicit project roots')
    check(type(offset) is int and offset >= 0 and type(limit) is int and 1 <= limit <= 100, 'invalid page')
    result = []
    seen = {}
    available = {}
    if thread:
        reference(thread)
    for root in projects:
        try:
            target = portfolio_scope(reader, root)
            store = core.Store(target)
            history = _History(store)
            report = local_report(store, history, None, offset, limit)
            if report['project'] in seen:
                seen[report['project']].update(coverage='ambiguous', rows=[], warnings=['duplicate project identity'])
                report.update(coverage='ambiguous', rows=[], warnings=['duplicate project identity'])
                available.pop(report['project'], None)
            else:
                available[report['project']] = history
            seen[report['project']] = report
            report['location'] = str(target.relative_to(reader.root))
        except FAILURES:
            report = {'project': None, 'coverage': 'unavailable', 'warnings': ['Project unavailable in authorized portfolio scope.'],
                      'rows': [], 'total': None, 'observed_at': core.stamp()}
        result.append(report)
    events, warnings = join_exchanges(available)
    rows = view.causal([event for event in events if event['thread'] == thread]) if thread else view.summarize(None, events)
    private_reader(reader)
    return {'projects': result, 'rows': rows[offset:offset + limit], 'total': len(rows), 'warnings': warnings,
            'coverage': 'complete' if not warnings and all(p['coverage'] == 'complete' for p in result) else 'partial',
            'next_offset': offset + limit if offset + limit < len(rows) else None}


def rebuild(store):
    with store.locked():
        store.require_placement()
        history = _History(store)
        rows = history.summary()
        text = view.markdown(rows, history)
        name = '_Axis/THREADS.md'
        old = store.io.read(name, optional=True)
        store._replace(name, text, core.digest(old) if old is not None else None)
    return {'status': 'rebuilt', 'branches': len(rows), 'legacy': len(history.legacy),
            'warnings': history.warnings}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default='.')
    parser.add_argument('--session')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('capture', description='Queue a recorded-only capture from Axel. On stdin provide body, '
                        'speaker, recipient, subject and logical route. Use the same source Log on retry.').add_argument(
                            '--log', required=True, help='The existing source Log ID in this project.')
    commands.add_parser('send', description='Main records an exchange. On stdin provide event, operation and body. '
                        'Open adds subject, speaker and route. Other events require the locally recorded predecessor. '
                        'Delegate also requires destination UUID, constraints and expected answer.').add_argument(
                            '--destination', help='Optionally deliver to a recognized direct parent or child.')
    commands.add_parser('import').add_argument('submission')
    commands.add_parser('rebuild')
    inspection = commands.add_parser('inspect')
    scope = inspection.add_mutually_exclusive_group()
    scope.add_argument('--thread')
    scope.add_argument('--legacy', action='store_true')
    multi = commands.add_parser('portfolio', description='Inspect named descendants and the current project under '
                               'the private session of --root. Exchange copies are joined by identity and digest.')
    multi.add_argument('--project', action='append', required=True)
    multi.add_argument('--thread')
    for command in (inspection, multi):
        command.add_argument('--offset', type=int, default=0)
        command.add_argument('--limit', type=int, default=50)
    args = parser.parse_args(argv)
    try:
        reader = inspection_session(args.root, args.session) if args.command in ('inspect', 'portfolio') else None
        if args.command == 'portfolio':
            result = portfolio(args.project, args.offset, args.limit, args.thread,
                               reader=reader)
        else:
            store = reader or core.Store(args.root, args.session)
            if args.command in ('capture', 'send'):
                raw = sys.stdin.read(core.MAX_RECORD + 1)
                check(len(raw.encode()) <= core.MAX_RECORD, 'oversized input')
                data = json.loads(raw, object_pairs_hook=core._unique_pairs)
                if args.command == 'capture':
                    result = capture(store, args.log, data)
                else:
                    result = send(store, data, args.destination)
            elif args.command == 'import':
                result = refresh(store, transport.import_message(store, args.submission))
            elif args.command == 'rebuild':
                result = rebuild(store)
            else:
                result = inspect(store, args.thread, args.offset, args.limit, args.legacy)
        print(json.dumps(result, ensure_ascii=False))
        return 2 if result.get('status') == 'delivery-held' else 0
    except FAILURES + (TypeError, KeyError, AttributeError, RecursionError) as exc:
        print(json.dumps({'status': 'held', 'reason': str(exc)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
