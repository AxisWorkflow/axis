"""Read-only reduction of explicit Axel exchanges into separate, sourced branch obligations."""
from collections import defaultdict
import heapq
import html
import re


def causal(events):
    """Parents before successors even when project clocks differ. Ties use the source identity."""
    nodes = {event['source']: event for event in events}
    degree = {}
    children = defaultdict(list)
    for ref, event in nodes.items():
        deps = {event.get('predecessor'), event.get('basis'), *event.get('resolves', [])} & nodes.keys()
        degree[ref] = len(deps)
        for parent in deps:
            children[parent].append(ref)
    ready = [(nodes[ref]['observed_at'], ref) for ref, count in degree.items() if not count]
    heapq.heapify(ready)
    ordered = []
    while ready:
        _, ref = heapq.heappop(ready)
        ordered.append(nodes[ref])
        for child in children[ref]:
            degree[child] -= 1
            if degree[child] == 0:
                heapq.heappush(ready, (nodes[child]['observed_at'], child))
    if len(ordered) != len(nodes):
        raise ValueError('cyclic thread references')
    return ordered


def claim(event):
    return {k: event[k] for k in ('source', 'local_id', 'body', 'link', 'observed_project')}


def covers_result(notification, confirmed, by_source):
    """A receipt for a question or an earlier answer cannot discharge a later result."""
    ref = notification['predecessor']
    while ref in by_source:
        step = by_source[ref]
        if step['event'] in ('question', 'open', 'delegate', 'revise', 'resolve'):
            break
        if ref in confirmed:
            return True
        ref = step.get('predecessor')
    return False


def summarize(project, events):
    branches = defaultdict(list)
    for event in causal(events):
        branches[event['branch']].append(event)
    resolved = {(e["clarification_answer"], e["route"], e.get("return_pin")): e
                for e in events if e.get("clarification_answer")}
    result = []
    for branch, steps in branches.items():
        first, last = steps[0], steps[-1]
        assigning = branch.split('/')[0]
        revisions = {}
        superseded = set()
        conflicts = set()
        results = {}
        validated = {}
        notifications = []
        questions = {}
        answered = set()
        for step in steps:
            ref, kind = step['source'], step['event']
            if kind in ('open', 'delegate', 'revise', 'resolve'):
                revisions[ref] = step
                superseded.add(step.get('basis'))
            if kind == 'conflict':
                conflicts.add(ref)
            if kind == 'resolve':
                superseded.update(step['resolves'])
                conflicts.difference_update(step['resolves'])
            if kind == 'result':
                results[ref] = step
            if kind == 'validate':
                validated[step['predecessor']] = step
            if kind == 'notify':
                notifications.append(step)
            if kind == 'question':
                questions[ref] = step
            if kind == 'answer':
                answered.add(step['predecessor'])
        heads = [v for k, v in revisions.items() if k not in superseded]
        applicable = heads[0] if len(heads) == 1 and not conflicts else None
        basis = applicable['source'] if applicable else None
        reported = [v for v in results.values() if v['basis'] == basis]
        confirmations = [v for v in reported if v['source'] in validated]
        unanswered = [v for k, v in questions.items() if k not in answered]
        notices = [v for v in notifications if v['basis'] == basis]
        if confirmations:
            confirmed = {e['source'] for e in confirmations}
            by_source = {e['source']: e for e in steps}
            notices = [n for n in notices if covers_result(n, confirmed, by_source)]
        notification = notices[-1] if notices else None
        dispositions = [dict(obs, message=v['source']) for v in steps for obs in v.get('observations', [])
                        if obs['status'] != 'queued']
        queued = [obs for v in steps for obs in v.get('observations', []) if obs['status'] == 'queued']
        resolution = resolved.get((first.get("event_digest"), first["route"], first.get("return_pin"))) if first.get("clarification") else None
        if resolution:
            state, actor = "clarification answered", None
            unanswered = []
        elif conflicts or len(heads) > 1:
            state, actor = 'conflicting instructions', 'owner clarification'
        elif unanswered:
            state, actor = 'unanswered question', unanswered[-1]['recipient']
        elif first.get('clarification') and not questions:
            state, actor = 'awaiting clarification request', 'axel'
        elif confirmations:
            state, actor = 'validated', None
        elif reported:
            state, actor = 'awaiting validation', assigning
        elif project is None and any(c['transport'] for c in first.get('copies', [])):
            state, actor = 'received by project', first['owner']
        elif branch != first['thread'] and project in (assigning, None):
            state, actor = ('queued' if queued else 'handoff recorded'), first['owner']
        else:
            state, actor = 'awaiting action', first['owner']
        if branch == first['thread'] and confirmations:
            if not notification or notification['state'] not in ('acknowledged', 'delivered'):
                state, actor = 'awaiting owner notification', first['owner']
        disposition = dispositions[-1] if dispositions else None
        if disposition and disposition['message'] == first['source'] and state in ('awaiting action', 'received by project'):
            outcome = disposition['status']
            if outcome in ('closed', 'declined', 'referred', 'admitted'):
                state = outcome
                actor = None if outcome in ('declined', 'closed') else disposition.get('reference') or first['owner']
        route_event = next((s for s in reversed(steps) if s['event'] == 'reroute'), first)
        result.append({'thread': first['thread'], 'branch': branch, 'subject': first['subject'],
                       'origin': first['thread'].split('/')[0], 'owner': first['owner'],
                       'state': state, 'next_actor': actor, 'route': route_event['route'],
                       'audience': route_event.get('audience'), 'return_pin': route_event.get('return_pin'),
                       **{k: route_event[k] for k in ('container', 'effective_audience', 'audience_version',
                                                      'audience_proof', 'reader_digest') if k in route_event},
                       'last_observed': max(e['observed_at'] for e in steps), 'source': claim(first),
                       'latest_instruction': claim(applicable) if applicable else None,
                       'instruction_heads': [claim(v) for v in heads], 'open_conflicts': sorted(conflicts),
                       'unanswered': [claim(v) for v in unanswered], 'constraints': first.get('constraints'),
                       'expected': first.get('expected'), 'parent_branch': first.get('parent_branch'),
                       'last_result': claim(reported[-1]) if reported else None,
                       'last_confirmed_result': claim(confirmations[-1]) if confirmations else None,
                       'validation': claim(validated[confirmations[-1]['source']]) if confirmations else None,
                       'earlier_results': [dict(claim(v), basis=v['basis']) for v in results.values()
                                           if v['basis'] != basis],
                       'notification': dict(claim(notification), state=notification['state'],
                                            evidence=notification['evidence']) if notification else None,
                       'delivery': queued[-1] if queued else None, 'disposition': disposition,
                       'clarification_answer': claim(resolution) if resolution else None, 'last_exchange': claim(last)})
    return sorted(result, key=lambda row: (row['last_observed'], row['branch']), reverse=True)


def label(value, size=76):
    value = ' '.join(str(value).split())
    if len(value) > size:
        value = value[:size - 1] + '…'
    return re.sub(r'([\\\[\]|*_\x60])', r'\\\1', html.escape(value))


def linked(item, text=None):
    return '[' + label(text or item['body']) + '](' + item['link'] + ')'


def markdown(rows, history):
    lines = ['# Threads', '', 'Project ' + history.project + ' · observed ' + history.observed_at,
             '', '| Subject and origin | Responsible project | Applicable instruction | Next actor | Confirmed result | Owner notification |',
             '| --- | --- | --- | --- | --- | --- |']
    used = len(('\n'.join(lines) + '\n').encode())
    shown = 0
    for row in rows:
        base = row['source']
        applicable = row['latest_instruction']
        result = row['last_confirmed_result']
        notice = row['notification']
        actor_evidence = row['clarification_answer'] or (row['unanswered'][-1] if row['unanswered'] else row['last_exchange'])
        values = [linked(base, row['subject']) + ' · ' + row['origin'], linked(base, row['owner']),
                  linked(applicable) if applicable else linked(base, row['state']),
                  linked(actor_evidence, row['state'] + (' · ' + str(row['next_actor']) if row['next_actor'] else '')),
                  linked(row['validation'], result['body']) if result else 'None recorded',
                  linked(notice, notice['state']) if notice else 'None recorded']
        line = '| ' + ' | '.join(values) + ' |'
        used += len((line + '\n').encode())
        if shown >= 100 or used > 59000:
            break
        lines.append(line)
        shown += 1
    lines.extend(['', f'Showing {shown} of {len(rows)} branches. Use inspect --offset for further pages.',
                  f'{len(history.legacy)} unthreaded Messages are available with inspect --legacy.'])
    if history.warnings:
        lines.append('Partial coverage. Use inspect for the unavailable sources.')
    return '\n'.join(lines) + '\n'
