#!/usr/bin/env python3
"""Archive settled Team Messages and closed Individual correspondence: each file moves to the same path in the archive folder.

Only Main archives, and only what nothing running depends on. A move copies, compares and then deletes (archive.py);
it never overwrites, an interrupted run is finished by the next, and an unreachable archive folder moves nothing.
"""
import os
from pathlib import Path
import stat
from types import SimpleNamespace


AGES = {'Default': 90, 'Aggressive': 30}


def files(path):
    """Every file under a Team's folder, sorted. A link or a file with a second name is refused."""
    rows = []
    for parent, dirs, names in os.walk(path, followlinks=False):
        for name in dirs:
            if (Path(parent) / name).is_symlink(): raise ValueError('linked Message support')
        for name in names:
            p = Path(parent) / name; info = p.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1: raise ValueError('unsafe Message archive input')
            rows.append(p)
    return sorted(rows)


def tidy(path):
    """Remove the folders a move emptied, deepest first; a folder that still holds anything stays."""
    for parent, _, _ in sorted(os.walk(path), key=lambda row: -len(row[0])):
        try: os.rmdir(parent)
        except OSError: pass


def move(store, c, names):
    """Archive project files one by one. Returns (moved, conflicts, failed); raises when the archive folder is unreachable."""
    module = c.archive_module()
    c.need(module is not None, 'archive-unavailable', 'archive.py')
    folder, why = module.archive_root(store.root)
    c.need(folder is not None, 'archive-unreachable', why)
    moved, conflicts, failed = [], [], []
    for path in names:
        rel = path.relative_to(store.root).as_posix()
        store._check_lock()
        word = module.to_archive(store.root, rel)
        if word in ('moved', 'tidied'): moved.append(rel)
        elif word == 'conflict': conflicts.append(rel)
        else: failed.append(rel + ': ' + word)
    return moved, conflicts, failed


def outcome(base, moved, conflicts, failed, host=()):
    result = dict(base, status='archived' if not conflicts and not failed else 'partial', files=len(moved))
    if conflicts: result['conflicts'] = conflicts
    if failed: result['failed'] = failed
    if host: result['host_files_removed'] = list(host)
    return result


def host_litter(store, module, conflicts):
    """A .DS_Store that differs from the archived one is host litter, not a record: the archived copy stays, the project
    copy is removed so it never holds a round. Returns (the conflicts left, the host files removed)."""
    rest, gone = [], []
    base, _ = module.archive_root(store.root)
    for rel in conflicts:
        path = store.root / rel
        try:
            plain = path.name == '.DS_Store' and base is not None and (base / rel).is_file() and not (base / rel).is_symlink()
            info = path.lstat()
            plain = plain and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            if plain: path.unlink()
        except OSError: plain = False
        (gone if plain else rest).append(rel)
    return rest, gone


def settled(store,c,team):
    """Raise unless nothing running depends on the Team: Main integrated its settlement, the Team and its Jobs are
    finished, and every obligation in its Messages is resolved. Returns its Job IDs and Messages."""
    charter=store.read('Teams',team)
    settlement=integration(store,team)
    c.need(settlement and integrated(store,c,charter,settlement),'Main-integration-and-settlement-required')
    state=store.project('Teams',team)
    c.need(not state['held'] and state['state'] in c.TERMINAL,'Team-still-active')
    jobs=[]
    for job in store.records('Jobs'):
        if job.get('team')!=team:continue
        view=store.project('Jobs',job['id'])
        c.need(not view['held'] and view['state'] in c.TERMINAL and not view['active'] and not view['stop_unconfirmed'],'unfinished-sibling-Job')
        c.need(not any(a.get('route_pending') or a.get('route_uncertain') for a in view['attempts'].values()),'physical-settlement-required')
        jobs.append(job['id'])
    messages=store.records('Messages',team=team)
    for message in messages:
        if message.get('team')!=team or message.get('event') is not None or message['kind'] not in {'request','question','offer','assignment'}:continue
        resolved=any(m.get('data',{}).get('reply_to')==message['id'] and m['kind'] in {'answer','result'} or m.get('data',{}).get('disposition_of')==message['id'] and m['data'].get('outcome') in {'declined','referred','validated','rejected','closed'} for m in messages)
        c.need(resolved,'unresolved-message-obligation')
    return jobs,messages


def archive(store,team):
    c=SimpleNamespace(**store.create_team.__func__.__globals__)
    store.require_main();store._check_lock()
    if (store.io.setting('Archiving') or 'Default')=='Never':return {'status':'disabled'}
    settled(store,c,team)
    rel='_Axis/Messages/Teams/'+team
    source=store.root/rel
    if not os.path.lexists(source):
        return {'status':'archived' if c.message_paths().archived_team(store.root,team) else 'empty','path':rel}
    store.path(rel,kind='directory')
    names=files(source)
    moved,conflicts,failed=move(store,c,names)
    tidy(source)
    return outcome({'path':rel},moved,conflicts,failed)


def records(store,level=None):
    """Move each settled Team's support folder, then its Job records and its Team record, to the archive folder, once
    its newest Message is older than the age of the Archiving level. The Team record goes last, and only when every
    support file has left the project, so a conflict keeps the record and its folder together. A child Team goes
    before its parent; a Team whose record already moved has its support folder finished first. A .DS_Store never
    holds a round. Then each finished Job that belongs to no Team moves by the same age, with its Messages first and
    its record last."""
    c=SimpleNamespace(**store.create_team.__func__.__globals__)
    store.require_main();store._check_lock()
    level=level or store.io.setting('Archiving') or 'Default'
    if level=='Never':return {'status':'disabled','teams':[],'jobs':[]}
    c.need(level in AGES,'archiving-level',level)
    module=c.archive_module();c.need(module is not None,'archive-unavailable','archive.py')
    base,why=module.archive_root(store.root)
    if base is None:return {'status':'held','reason':'archive-unreachable: '+why,'teams':[],'jobs':[]}
    teams=store.records('Teams');results=[];live=store.root/'_Axis/Teams'
    depth=lambda t:(t.get('delegated_control') or {}).get('depth',0)
    for team in sorted(teams,key=lambda t:(-depth(t),t['id'])):
        ident=team['id'];record=live/(ident+'.md');support=live/ident
        try:
            if not record.is_file():
                if not os.path.lexists(support) or not (base/'_Axis/Teams'/(ident+'.md')).is_file():continue
                c.need(not os.path.lexists(support/'control.lock'),'locked','_Axis/Teams/'+ident+'/control.lock')
                moved,conflicts,failed=move(store,c,files(support))
                conflicts,gone=host_litter(store,module,conflicts);tidy(support)
                results.append(outcome({'team':ident},moved,conflicts,failed,gone));continue
            jobs,messages=settled(store,c,ident)
            left=store.root/'_Axis/Messages/Teams'/ident
            if os.path.lexists(left) and all(p.name=='.DS_Store' for p in files(left)):
                # Only host litter is left of the Messages: finish it so it does not hold the Team.
                conflicts=move(store,c,files(left))[1];host_litter(store,module,conflicts);tidy(left)
            c.need(not os.path.lexists(left),'Messages-not-archived')
            for child in teams:
                share=child.get('resource_allocation') or {};control=child.get('delegated_control') or {}
                if child['id']!=ident and ident in (share.get('parent'),control.get('parent')):
                    c.need(not (live/(child['id']+'.md')).exists(),'child-Team-in-project',child['id'])
            newest=max([m['id'] for m in messages]+[ident])
            if store.now()-c.timestamp(newest)<c.dt.timedelta(days=AGES[level]):
                results.append({'team':ident,'status':'waiting','newest':newest});continue
            c.need(not os.path.lexists(support/'control.lock'),'locked','_Axis/Teams/'+ident+'/control.lock')
            moved,conflicts,failed=move(store,c,files(support) if os.path.lexists(support) else [])
            conflicts,gone=host_litter(store,module,conflicts)
            if os.path.lexists(support):tidy(support)
            # The record goes last, and only when everything that belongs to it has left the project.
            if not conflicts and not failed:
                names=[store.root/'_Axis/Jobs'/(j+'.md') for j in jobs if (store.root/'_Axis/Jobs'/(j+'.md')).is_file()]
                done=move(store,c,names+[record]);moved+=done[0];conflicts+=done[1];failed+=done[2]
            results.append(outcome({'team':ident},moved,conflicts,failed,gone))
        except c.CoordinationError as exc:
            # A Team still at work is not held, only not finished.
            live_team=exc.code in {'Main-integration-and-settlement-required','Team-still-active','unfinished-sibling-Job'}
            results.append({'team':ident,'status':'live'} if live_team else {'team':ident,'status':'held','reason':str(exc)})
        except (ValueError,OSError) as exc:
            results.append({'team':ident,'status':'held','reason':str(exc)})
    return {'status':'done','teams':results,'jobs':lone_jobs(store,c,level)}


def lone_jobs(store,c,level):
    """Move each finished Job that belongs to no Team, once its newest Message is older than the age: its Messages and
    support folder first, its record last, so an interrupted round is finished by the next."""
    results=[];messages=store.records('Messages');pending={m['id'] for m in store.pending_messages()};live=store.root/'_Axis/Jobs'
    for job in store.records('Jobs'):
        ident=job['id'];record=live/(ident+'.md');support=live/ident
        if job.get('team') or not record.is_file():continue
        try:
            view=store.project('Jobs',ident)
            if view['held'] or view['state'] not in c.TERMINAL or view['active'] or view['stop_unconfirmed'] or any(a.get('route_pending') or a.get('route_uncertain') for a in view['attempts'].values()):
                results.append({'job':ident,'status':'live'});continue
            # Its Messages: those naming the Job, and the replies and dispositions that answer them.
            group={m['id']:m for m in messages if not m.get('team') and (m.get('job')==ident or (m.get('event') or {}).get('target')==ident)}
            while True:
                more={m['id']:m for m in messages if not m.get('team') and m['id'] not in group and ((m.get('data') or {}).get('reply_to') in group or (m.get('data') or {}).get('disposition_of') in group)}
                if not more:break
                group.update(more)
            if pending.intersection(group):
                results.append({'job':ident,'status':'live'});continue
            for message in group.values():
                if message.get('event') is not None or message['kind'] not in {'request','question','offer','assignment'}:continue
                resolved=any((m.get('data') or {}).get('reply_to')==message['id'] and m['kind'] in {'answer','result'} or (m.get('data') or {}).get('disposition_of')==message['id'] and m['data'].get('outcome') in {'declined','referred','validated','rejected','closed'} for m in group.values())
                c.need(resolved,'unresolved-message-obligation',message['id'])
            newest=max(list(group)+[ident])
            if store.now()-c.timestamp(newest)<c.dt.timedelta(days=AGES[level]):
                results.append({'job':ident,'status':'waiting','newest':newest});continue
            local=store.root/'_Axis/Messages';paths=c.message_paths()
            names=[path for path in (paths.resolve(store.root,m) for m in sorted(group)) if local in path.parents]
            moved,conflicts,failed=move(store,c,names+(files(support) if os.path.lexists(support) else []))
            conflicts,gone=host_litter(store,c.archive_module(),conflicts)
            if os.path.lexists(support):tidy(support)
            # The record goes last, and only when everything that belongs to it has left the project.
            if not conflicts and not failed:
                done=move(store,c,[record]);moved+=done[0];conflicts+=done[1];failed+=done[2]
            results.append(outcome({'job':ident},moved,conflicts,failed,gone))
        except c.CoordinationError as exc:
            results.append({'job':ident,'status':'held','reason':str(exc)})
        except (ValueError,OSError) as exc:
            results.append({'job':ident,'status':'held','reason':str(exc)})
    return results


def integrated(store,c,charter,settlement):
    """A sponsor's local settlement never claims integration. Main's integration of the top Team covers the
    locally settled child Teams beneath it; until then their Messages stay in place."""
    if settlement['integration_complete']:return True
    share=charter.get('resource_allocation') or {}
    if settlement.get('local_acceptance') is not True or not share.get('root'):return False
    top=c.allocation_module().settled(store,store.read('Teams',share['root']))
    return bool(top and top['integration_complete'])


def integration(store,team):
    c=SimpleNamespace(**store.create_team.__func__.__globals__)
    charter=store.read('Teams',team)
    result=c.allocation_module().settled(store,charter) if charter.get('resource_allocation') else None
    if result:return result
    receipts=[m for m in store.records('Messages',team=team) if m.get('data',{}).get('legacy_team_integration',{}).get('team')==team]
    c.need(len(receipts)<=1,'integration-receipt-fork')
    if receipts:
        c._accepted(receipts[0]);result=receipts[0]['data']['legacy_team_integration']
        c.need(result['charter_sha256']==c.digest(charter),'integration-charter-changed')
        return result
    return None


def close_legacy(store,team,integrated):
    c=SimpleNamespace(**store.create_team.__func__.__globals__);store.require_main();store.require_placement()
    c.need(integrated is True,'Main-integration-required')
    charter=store.read('Teams',team);state=store.project('Teams',team)
    c.need(not charter.get('resource_allocation') and not state['held'] and state['state'] in c.TERMINAL,'legacy-Team-not-terminal')
    prior=integration(store,team)
    if prior:return {'status':'settled','settlement':prior}
    heads={}
    for job in store.records('Jobs'):
        if job.get('team')!=team:continue
        view=store.project('Jobs',job['id'])
        c.need(not view['held'] and view['state'] in c.TERMINAL and not view['active'] and not view['stop_unconfirmed'],'legacy-Job-not-terminal')
        c.need(not any(a.get('route_pending') or a.get('route_uncertain') for a in view['attempts'].values()),'legacy-physical-settlement-required')
        if c._native(job):
            budget=store.native_budget_state(job['limits']['budget']['key'])
            c.need(not budget['reserved_minor'] and not budget['uncertain_minor'] and not budget['unpriced_attempts'],'legacy-liability-unsettled')
        heads[job['id']]=view['head']
    data={'team':team,'charter_sha256':c.digest(charter),'team_head':state['head'],'job_heads':heads,'integration_complete':True,'accounting':'historical ledgers retained; no resources reset or released'}
    return store._record('Messages',{'subject':'Main completed legacy Team integration','kind':'control','recipient':'main','body':'Terminal work integrated; historical accounting remains locally readable.','team':team,'job':None,'correlation':'integration:'+team,'epoch':state['epoch'],'data':{'legacy_team_integration':data},'authority':charter['authority'],'expires':charter['authority']['expires'],'attachments':[]})


def individual(store):
    """Move completed simple correspondence; execution/accounting support stays held."""
    c=SimpleNamespace(**store.create_team.__func__.__globals__)
    store.require_main();store._check_lock()
    if (store.io.setting('Archiving') or 'Default')=='Never':return {'status':'disabled','moved':[]}
    messages=store.records('Messages');pending={m['id'] for m in store.pending_messages()}
    candidates={m['id']:m for m in messages if not m.get('team') and not m.get('job') and not m.get('event') and m['kind'] not in {'control','transfer'} and not m.get('attachments') and set(m.get('data',{}))<={'disposition_of','outcome','reference','predecessor','reply_to','observed'}}
    selected=set()
    for ident,message in candidates.items():
        if ident in pending or message['kind']=='decision':continue
        closure=[m for m in candidates.values() if m.get('data',{}).get('disposition_of')==ident]
        if not any(m['data'].get('outcome') in {'declined','referred','validated','rejected','closed'} for m in closure):continue
        group={ident}|{m['id'] for m in closure}
        correlated=[m for m in messages if message.get('correlation') and m.get('correlation')==message['correlation']]
        if any(m['id'] in pending or m['id'] not in candidates for m in correlated):continue
        selected.update(group)
    names=[]
    for ident in sorted(selected):
        source=c.message_paths().resolve(store.root,ident)
        if source.parent!=store.root/'_Axis/Messages/Individual' or source.with_suffix('').exists():continue
        info=source.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ValueError('unsafe Message archive input')
        names.append(source)
    if not names:return {'status':'archived','moved':[]}
    try:moved,conflicts,failed=move(store,c,names)
    except c.CoordinationError as exc:return {'status':'held','reason':str(exc),'moved':[]}
    result=outcome({},moved,conflicts,failed)
    result['moved']=[Path(name).stem for name in moved];del result['files']
    return result
