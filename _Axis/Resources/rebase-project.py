#!/usr/bin/env python3
"""Preview a local history cutoff, apply an approved preview, or recover an interrupted install."""
import argparse
import base64
import datetime as dt
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile


def load(name):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'))
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod


records=load('rebase-records')
graph=load('rebase-git')
PENDING='_Axis/Flags/rebase-pending'
SUSPEND='_Axis/Flags/rebase-sync-suspended'
RECEIPT='_Axis/Rebase/last.json'
digest=lambda b:hashlib.sha256(b).hexdigest()
encode=lambda v:(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()


def need(value,message):
    if not value:raise ValueError(message)


def ordinary(path, root, absent=False):
    path=Path(path)
    need(path != root and '..' not in path.parts and path.is_relative_to(root) and not any(p.is_symlink() for p in (path,*path.parents)), 'linked or outside path: '+str(path))
    if path.exists():need(path.is_file() and path.stat().st_nlink==1,'expected ordinary file: '+str(path))
    else:need(absent,'missing file: '+str(path))
    return path


def syncdir(folder):
    fd=os.open(folder,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)


def rename_exclusive(source,destination):
    """Atomically publish complete bytes without replacing an intervening writer."""
    if os.name=='nt':
        os.rename(source,destination)
        return
    libc=ctypes.CDLL(None,use_errno=True)
    if sys.platform=='darwin' and hasattr(libc,'renamex_np'):
        status=libc.renamex_np(os.fsencode(source),os.fsencode(destination),4)
    elif sys.platform.startswith('linux') and hasattr(libc,'renameat2'):
        status=libc.renameat2(-100,os.fsencode(source),-100,os.fsencode(destination),1)
    else:
        raise ValueError('atomic exclusive rename unavailable; use manual recovery procedures')
    if status:
        code=ctypes.get_errno()
        raise OSError(code,os.strerror(code),str(destination))


def write(path,data,mode=0o600,exclusive=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            os.fchmod(stream.fileno(),mode)
            stream.write(data);stream.flush();os.fsync(stream.fileno())
        if exclusive:
            rename_exclusive(tmp,path)
        else:
            os.replace(tmp,path)
        syncdir(path.parent)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)


def size(folder):
    return sum(p.stat().st_size for p in folder.rglob('*') if not p.is_symlink() and p.is_file())


def git_config(root):
    gd=root/'.git'
    need(gd.is_dir() and not gd.is_symlink() and (gd/'HEAD').is_file(),'unsupported Git layout')
    for rel in ('shallow','objects/info/alternates','worktrees','modules','lfs','rebase-apply','rebase-merge','MERGE_HEAD','CHERRY_PICK_HEAD','BISECT_START','index.lock','info/grafts'):
        need(not os.path.lexists(gd/rel),'resolve Git state before apply: '+rel)
    need(not any(gd.rglob('*.promisor')),'partial clone requires separate handling')
    need(not any(p.is_symlink() for p in gd.rglob('*')),'linked Git metadata requires separate handling')
    local=graph.git(root,'config','--local','--name-only','--list').decode().lower().splitlines()
    for k in local:
        need(not k.startswith(('extensions.','include','filter.','lfs.','core.worktree','core.hookspath','core.sparsecheckout','core.splitindex','core.fsmonitor')),'unsupported repository-local setting: '+k)
    # A non-default hook or auxiliary repository data must be explicitly handled before an install.
    need(not any(p.is_file() and not p.name.endswith('.sample') for p in (gd/'hooks').glob('*')),'custom Git hooks require separate handling')
    allowed={'HEAD','objects','refs','logs','info','hooks','branches','config','description','index','packed-refs','COMMIT_EDITMSG','ORIG_HEAD','FETCH_HEAD'}
    need(not(set(os.listdir(gd))-allowed),'unreviewed repository-local support')
    need(not any(p.name not in ('exclude','refs') for p in (gd/'info').glob('*')),'unreviewed Git info files')
    need(not graph.git(root,'status','--porcelain','--untracked-files=no'),'checkpoint staged or tracked changes first')
    tips=graph.refs(root)
    need(all(k.startswith(('refs/heads/','refs/tags/')) for k in tips),'resolve stash, remote-tracking refs, notes or replacement refs before preview')
    # Reflog-only commits can be unique work. Never sweep them as a side effect.
    visible=set(graph.git(root,'rev-list','--all').split())
    reflog=set(graph.git(root,'rev-list','--all','--reflog').split())
    need(not reflog-visible,'reflog-only commits need an explicit retention decision')
    for name in ('ORIG_HEAD','FETCH_HEAD'):
        if (gd/name).is_file():
            for oid in re.findall(rb'(?m)^([0-9a-f]{40,64})\b',(gd/name).read_bytes()):
                need(oid in visible,'unreviewed Git recovery tip in '+name)
    return tips


def git_plan(root,cutoff,held_ids):
    tips=git_config(root); need(tips,'unborn repository; use the manual Git inventory')
    threshold=graph.cutoff(cutoff);history={}
    for row in graph.git(root,'rev-list','--timestamp','--parents','--topo-order','--all').decode().splitlines():
        time,oid,*parents=row.split();history[oid]=(int(time),parents)
    keep={k for k,(t,_) in history.items() if t>=threshold}
    edges={p for k in keep for p in history[k][1] if p not in keep}
    edges.update(graph.git(root,'rev-parse',ref+'^{commit}').decode().strip() for ref in tips)
    for k,(t,parents) in history.items():
        need(not any(t<threshold<=history[p][0] for p in parents),'non-monotone boundary at '+k)
    cache={}; revisions={}; persisted=set(held_ids);pins=set()
    # Any revision's retained reader pins the record across the whole graph.
    for oid in sorted(keep|edges):
        listing=graph.tree(root,oid);docs={}
        nested=[p[:-len('_Axis/MANIFEST.md')] for p in listing if p.endswith('/_Axis/MANIFEST.md')
                and p[:-len('_Axis/MANIFEST.md')]+'AGENTS.md' in listing]
        for p,(mode,typ,blob) in listing.items():
            if mode not in (b'100644',b'100755') or any(p.startswith(prefix) for prefix in nested):continue
            if typ!=b'blob' or not records.safe_name(p):continue
            if blob not in cache:cache[blob]=graph.git(root,'cat-file','blob',blob)
            if b'\0' not in cache[blob]:docs[p]=cache[blob]
        revisions[oid]=(listing,docs)
    while True:
        initial=set(persisted); plans={}
        for oid,(listing,docs) in revisions.items():
            holdpaths=[p for p in docs if records.identity(p) in persisted]
            local_holds=json.loads(docs.get('_Axis/Archive-Holds.json',b'{"holds":[]}'))['holds']
            holdpaths.extend(h['path'] for h in local_holds)
            edits,_=records.project(docs,cutoff,holdpaths)
            for p,data in docs.items():
                if records.family(p) and records.identity(p) and p not in edits:persisted.add(records.identity(p))
                after=edits.get(p,data)
                if after is not None:
                    pins.update(re.findall(rb'(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])',after))
            plans[oid]={p:{'before_oid':listing[p][2].decode(),'after_hex':None if v is None else v.hex()} for p,v in edits.items()}
        if persisted==initial:break
    dirty={oid for oid,(when,_) in history.items() if when<threshold}
    dirty.update(oid for oid,edits in plans.items() if edits)
    for oid in reversed(list(history)):
        if any(p in dirty for p in history[oid][1]):dirty.add(oid)
    need(not any(x.decode() in dirty for x in pins),'retained content pins a Git commit that would change')
    result={'cutoff':cutoff,'refs':tips,'trees':plans,'head':graph.git(root,'symbolic-ref','HEAD').decode().strip(),
            'remotes':graph.git(root,'remote').decode().splitlines(),
            'config_sha256':digest((root/'.git/config').read_bytes()),'will_change':bool(dirty)}
    return result,persisted


def backup_scope(root, choice, files, git):
    if choice is None:
        return {'choice': 'no permanent backup'}
    backup = Path(choice)
    need(backup.is_absolute() and backup == backup.resolve() and backup.is_dir()
         and not backup.is_relative_to(root) and not root.is_relative_to(backup),
         'choose a separate ordinary backup directory')
    for name, row in files.items():
        need(digest(ordinary(backup/name, backup).read_bytes()) == row['sha256'],
             'backup does not cover ' + name)
    if git:
        need((backup/'.git').is_dir() and not (backup/'.git').is_symlink(),
             'backup missing Git metadata')
        need(graph.refs(backup) == git['refs'], 'backup Git refs differ')
        graph.git(backup,'fsck','--full','--strict')
        for name in ('config','index','HEAD','info/exclude','description'):
            a = ordinary(root/'.git'/name, root, True)
            b = ordinary(backup/'.git'/name, backup, True)
            need(existing(a) == existing(b), 'backup differs at Git ' + name)
    return {'choice': 'verified external project copy', 'location': str(backup)}


def make_plan(root,cutoff,backup=None):
    records.date(cutoff)
    files=records.read_files(root)
    holds=json.loads(files.get('_Axis/Archive-Holds.json',b'{"schema":1,"holds":[]}'))
    need(holds['schema']==1 and isinstance(holds['holds'],list),'invalid holds')
    held=[h['path'] for h in holds['holds']]
    need(all(isinstance(h,str) and records.safe_name(h) for h in held),'invalid hold path')
    edits,reasons=records.project(files,cutoff,held)
    pinned={records.identity(p) for p in files if records.family(p) and p not in edits}
    gp=None
    if os.path.lexists(root/'.git'):
        gp,pinned=git_plan(root,cutoff,pinned)
        if gp['will_change']:
            # Resolve signatures, tag types, old-only tips and every per-commit tree before consent.
            with tempfile.TemporaryDirectory(prefix='axis-preview-git-') as directory:
                scratch=Path(directory).resolve()
                need(not scratch.is_relative_to(root),'temporary Git preview must be outside the project')
                projected=graph.project(root,gp,scratch/'verified.git')
                gp['expected_refs']=projected['refs']
                gp['expected_commits']=projected['commits']
                old_objects=set(graph.git(root,'rev-list','--objects','--all','--no-object-names').split())
                new_objects=set(graph.git(scratch/'verified.git','rev-list','--objects','--all','--no-object-names').split())
                lost_objects=old_objects-new_objects
        held.extend(p for p in files if records.identity(p) in pinned and records.identity(p))
        edits,reasons=records.project(files,cutoff,held)
        if gp['will_change']:
            for name,data in files.items():
                retained=edits.get(name,data)
                if retained is None:continue
                pins={oid.lower() for oid in re.findall(rb'(?i)(?<![a-f0-9])(?:[a-f0-9]{64}|[a-f0-9]{40})(?![a-f0-9])',retained)}
                conflicts=pins & lost_objects
                need(not conflicts,'retained Git object pin in '+name+': '+', '.join(sorted(x.decode() for x in conflicts)))
    rows={}
    for p,v in sorted(edits.items()):
        f=ordinary(root/p,root);rows[p]={'family':records.family(p) or 'index','identity':records.identity(p),'sha256':digest(files[p]),'bytes':len(files[p]),'mode':stat.S_IMODE(f.stat().st_mode),'after_hex':None if v is None else v.hex()}
    project=next((root/p for p in ('_Instructions/PROJECT.md','_Config/PROJECT.md','_Axis/PROJECT.md') if (root/p).is_file()),None)
    need(project and (root/'_Axis').is_dir(),'not an Axis project')
    totals={}
    for name,row in rows.items():
        family=row['family']
        section=totals.setdefault(family,{'files':0,'bytes_before':0,'bytes_after':0})
        section['files']+=1
        section['bytes_before']+=row['bytes']
        section['bytes_after']+=len(bytes.fromhex(row['after_hex'])) if row['after_hex'] is not None else 0
        if family!='index':
            original=files[name].decode()
            event=records.effective(family,row['identity'],original)
            row['effective_utc']=event.isoformat() if event else 'per-line tracking'
        else:
            # The original and replacement text are reviewable even if the live index later changes.
            row['before_hex']=files[name].hex()
    return {'schema':1,'counts_by_family':totals,'project':digest(ordinary(project,root).read_bytes()),'root':str(root),'cutoff':cutoff,'files':rows,
            'prior_receipt':existing(ordinary(root/RECEIPT,root,True)),
            'prior_receipt_mode':stat.S_IMODE((root/RECEIPT).stat().st_mode) if (root/RECEIPT).exists() else None,
            'holds':reasons,'hold_state':digest(encode(holds)),'git':gp,
            'backup':backup_scope(root,backup,rows,gp)}


def require_main_owner(root, session):
    need(re.fullmatch(records.ID, session or ''), 'current Main session required')
    marker = ordinary(root/'_Axis/Agents'/(session+'.md'), root)
    lines = marker.read_text().splitlines()
    need(len(lines) == 4 and lines[:3] == ['Main: session', '', 'session: '+session]
         and lines[3].startswith('host: ') and lines[3][6:].strip(),
         'current Main marker required')
    need(not os.path.lexists(marker.with_suffix('.kill')), 'Main session stopped')
    flag = ordinary(root/'_Axis/Flags/session-id', root)
    need(flag.read_text().splitlines()[:1] == [session], 'Main session displaced')
    return marker


def lease(root,session):
    require_main_owner(root, session)
    z=subprocess.run([sys.executable,'-B',str(root/'_Axis/Resources/turn.py'),'--session',session,'--gate'],cwd=root,capture_output=True)
    need(z.returncode==0 and z.stdout.startswith(b'OK:'),'Main lease unavailable')
    require_main_owner(root, session)
    for p in (root/'_Axis/Agents').glob('*.md'):
        if p.name!=session+'.md' and dt.datetime.now().timestamp()-p.stat().st_mtime<3600 and not p.with_suffix('.kill').exists():
            raise ValueError('quiesce other sessions before apply')
    for name in ('merge-pending','update-pending','starting','starting.lock'):
        f=root/'_Axis/Flags'/name
        if os.path.lexists(f):need(f.is_file() and not f.is_symlink() and f.read_text().splitlines()[:1] in ([],['cleared']),'active recovery or lock: '+name)


def context(root,workspace):
    need(not workspace.is_relative_to(root) and not root.is_relative_to(workspace),'recovery must be outside the project')
    need(not any(p.is_symlink() for p in (workspace,*workspace.parents)) and workspace.is_dir()
         and workspace.stat().st_uid==os.getuid() and not workspace.stat().st_mode&0o077,'choose a private owner-only workspace')
    need(root.stat().st_dev==workspace.stat().st_dev,'recovery workspace must support same-filesystem rename')


def existing(path):
    try:
        fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    except FileNotFoundError:
        return None
    with os.fdopen(fd,'rb') as stream:
        info=os.fstat(stream.fileno())
        need(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and not path.is_symlink(),
             'linked or special file: '+str(path))
        checksum=hashlib.sha256()
        for block in iter(lambda:stream.read(1024*1024),b''):
            checksum.update(block)
        return checksum.hexdigest()


def exchange_file(path, expected, data, mode, workspace):
    """Keep the displaced inode and install only into an empty name, including rollback."""
    path.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix='file-step-',dir=workspace))
    proposed=staging/'proposed'
    if data is not None:
        write(proposed,data,mode,exclusive=True)
    displaced=staging/'displaced'
    write(staging/'intent.json',encode({'path':str(path),'before':expected,'mode':mode,
          'after':digest(data) if data is not None else None}),exclusive=True)
    syncdir(workspace)
    if expected is not None:
        need(existing(path)==expected and stat.S_IMODE(path.stat().st_mode)==mode,
             'intervening edit: '+str(path))
        path.rename(displaced)
        syncdir(staging);syncdir(path.parent)
        if existing(displaced)!=expected or stat.S_IMODE(displaced.stat().st_mode)!=mode:
            try:
                rename_exclusive(displaced,path)
            except FileExistsError:
                pass
            raise ValueError('intervening edit preserved at '+str(displaced))
    if data is not None:
        try:
            rename_exclusive(proposed,path)
        except FileExistsError:
            raise ValueError('intervening edit: '+str(path)) from None
    syncdir(path.parent)


def store_id(path):
    if not path.exists():return None
    need(path.is_dir() and not path.is_symlink(),'unexpected Git store')
    s=path.stat();return [s.st_dev,s.st_ino]


def store_fingerprint(folder):
    entries = hashlib.sha256()
    for path in sorted(folder.rglob('*')):
        if path.is_dir() and not path.is_symlink():
            continue
        need(path.is_file() and not path.is_symlink(), 'unsupported Git metadata')
        h = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda:stream.read(1024*1024), b''):
                h.update(block)
        entries.update(os.fsencode(path.relative_to(folder)) + b'\0' +
                       str(stat.S_IMODE(path.stat().st_mode)).encode() + b'\0' + h.digest())
    return entries.hexdigest()


def binding(workspace,state):
    fixed = {k:v for k,v in state.items() if k != 'phase'}
    return {'workspace':str(workspace),'digest':state['digest'],
            'journal_sha256':digest(encode(fixed))}


def recovery_owner(root,session,state):
    need(session == state['session'] and re.fullmatch(records.ID,session or ''),
         'original Main session required for recovery')
    marker = require_main_owner(root, session)
    for other in marker.parent.glob('*.md'):
        need(other==marker or other.with_suffix('.kill').exists() or
             dt.datetime.now().timestamp()-other.stat().st_mtime>=3600, 'another writer is active')


def install_store(root,workspace,plan):
    dest=workspace/'replacement.git'
    result=graph.project(root,plan,dest)
    need(result['refs']==plan['expected_refs'] and result['commits']==plan['expected_commits'],
         'staged Git projection differs from approved preview')
    gd=root/'.git'
    for name in ('config','description','info/exclude'):
        if (gd/name).is_file():
            (dest/name).parent.mkdir(exist_ok=True);shutil.copy2(gd/name,dest/name)
    graph.git(dest,'--git-dir=.','config','core.bare','false')
    graph.git(dest,'--git-dir=.','read-tree',result['refs'][plan['head']])
    return result


def check_displaced(workspace):
    """Refuse success or disposal if another process can still change a displaced version."""
    files=[]
    for step in workspace.glob('file-step-*'):
        displaced=ordinary(step/'displaced',workspace,True)
        if not displaced.exists():continue
        intent=json.loads(ordinary(step/'intent.json',workspace).read_bytes())
        need(existing(displaced)==intent['before'] and stat.S_IMODE(displaced.stat().st_mode)==intent['mode'],
             'concurrent edit preserved at '+str(displaced)+' for '+intent['path'])
        files.append(displaced)
    if not files:return
    if sys.platform.startswith('linux') and Path('/proc/self/fd').is_dir():
        inodes={(f.stat().st_dev,f.stat().st_ino):f for f in files}
        for process in Path('/proc').iterdir():
            if not process.name.isdigit():continue
            try:
                if process.stat().st_uid!=os.getuid():continue
                for fd in (process/'fd').iterdir():
                    try:
                        info=fd.stat();name=inodes.get((info.st_dev,info.st_ino))
                        if not name:continue
                        flags=re.search(r'^flags:\s*([0-7]+)$',(process/'fdinfo'/fd.name).read_text(),re.M)
                        need(flags and (int(flags[1],8)&os.O_ACCMODE)==os.O_RDONLY,
                             'writable descriptor on displaced file: '+str(name))
                    except (FileNotFoundError,ProcessLookupError):continue
            except (FileNotFoundError,ProcessLookupError):continue
        return
    lsof=shutil.which('lsof')
    need(lsof,'cannot verify displaced writers on this host')
    for index in range(0,len(files),100):
        probe=subprocess.run([lsof,'-nP','-Ffa','--',*map(str,files[index:index+100])],capture_output=True)
        need(probe.returncode in (0,1) and not probe.stderr.strip(),'cannot verify displaced file handles')
        need(not any(line in (b'au',b'aw') for line in probe.stdout.splitlines()),'writable descriptor on displaced file')


def rollback(root,workspace,state):
    # An interrupted replacement can leave the live name empty after moving its old inode.
    # Only the recorded displacement proves this was our removal.
    check_displaced(workspace)
    checks=[(root/p,entry) for p,entry in state['changes'].items()]
    midway=set()
    for path,row in checks:
        ordinary(path,root,True)
        current=existing(path)
        if current is None and row['before'] is not None and row['after'] is not None:
            expected={'path':str(path),'before':row['before'],'after':row['after'],'mode':row['mode']}
            for step in workspace.glob('file-step-*'):
                intent=ordinary(step/'intent.json',workspace,True)
                displaced=ordinary(step/'displaced',workspace,True)
                if (intent.exists() and json.loads(intent.read_bytes())==expected and
                    existing(displaced)==row['before'] and stat.S_IMODE(displaced.stat().st_mode)==row['mode'] and
                    existing(ordinary(step/'proposed',workspace,True))==row['after']):
                    midway.add(path)
                    break
        need(current in (row['before'],row['after']) or path in midway,'intervening edit: '+str(path))
        if path.exists():need(stat.S_IMODE(path.stat().st_mode)==row['mode'],'intervening chmod: '+str(path))
        if row['before'] is not None:need(digest(ordinary(workspace/'originals'/row['before'],workspace).read_bytes())==row['before'],'damaged recovery copy')
    if state['git_old'] is not None:
        live=root/'.git'; old=workspace/'original.git'; new=workspace/'replacement.git'
        orig=state['git_old']; replacement=state['git_new']
        need(store_id(live) in (None,orig,replacement),'intervening Git replacement')
        if store_id(live)==replacement:
            need(store_fingerprint(live)==state['new_fingerprint'],'installed Git metadata changed')
        original_path=live if store_id(live)==orig else old
        need(store_id(original_path)==orig and store_fingerprint(original_path)==state['old_fingerprint'],
             'original Git metadata changed')
        if store_id(live)!=orig:
            need(store_id(old)==orig,'original Git store unavailable')
            if store_id(live)==replacement:
                need(not new.exists(),'replacement recovery path occupied')
                live.rename(new)
            old.rename(live);syncdir(root)
    for path,row in checks:
        if existing(path)==row['before']:continue
        content=None if row['before'] is None else ordinary(workspace/'originals'/row['before'],workspace).read_bytes()
        exchange_file(path,None if path in midway else row['after'],content,row['mode'],workspace)
    for path,row in checks:
        need(existing(ordinary(path,root,True))==row['before'],'rollback verification failed: '+str(path))
    finish(root,workspace,state,'rolled-back')


def finish(root,workspace,state,outcome):
    check_displaced(workspace)
    barrier=ordinary(root/PENDING,root)
    need(json.loads(barrier.read_bytes())==binding(workspace,state),'barrier mismatch')
    state['phase']=outcome;write(workspace/'transaction.json',encode(state))
    barrier.unlink();syncdir(barrier.parent)


def apply(root,workspace,plan,approved,session):
    need(digest(encode(plan))==approved,'exact approved plan digest required')
    need(plan['root']==str(root),'preview belongs to another project')
    if not plan['files'] and not (plan['git'] or {}).get('will_change'):
        need(make_plan(root,plan['cutoff'],plan['backup'].get('location'))==plan,'scope drift; preview again')
        return 'no-op'
    lease(root,session)
    need(make_plan(root,plan['cutoff'],plan['backup'].get('location'))==plan,'scope drift; preview again')
    need(not (workspace/'transaction.json').exists(),'workspace has an earlier transaction')
    files=dict(plan['files']);old_git=new_git=None;result=None; old_bytes=new_bytes=None
    need(shutil.disk_usage(workspace).free > (size(root/'.git')*3 if plan['git'] else 0) +
         sum(v['bytes'] for v in files.values())*2,'insufficient space for build and recovery')
    if plan['git'] and plan['git']['will_change']:
        old_git=store_id(root/'.git');result=install_store(root,workspace,plan['git']);new_git=store_id(workspace/'replacement.git')
        old_bytes=store_fingerprint(root/'.git');new_bytes=store_fingerprint(workspace/'replacement.git')
        if plan['git']['remotes']:
            need(not (root/SUSPEND).exists(),'existing synchronization suspension requires review')
            files[SUSPEND]={'sha256':None,'mode':0o600,'after_hex':encode({'cutoff':plan['cutoff'],'remotes':plan['git']['remotes'],'approval':approved}).hex()}
    name=root/RECEIPT;ordinary(name,root,True)
    before=size(root/'.git') if old_git else 0
    receipt={'cutoff':plan['cutoff'],'plan':approved,'files':len(plan['files']),'held':len(plan['holds']),
             'backup':plan['backup'],'record_bytes_before':sum(x['bytes'] for x in plan['files'].values()),
             'record_bytes_after':sum(len(bytes.fromhex(x['after_hex'])) for x in plan['files'].values() if x['after_hex'] is not None),
             'git_bytes_before':before,'git_bytes_after':size(workspace/'replacement.git') if new_git else before,
             'recovery':'operator-selected workspace','sync_suspended':SUSPEND in files}
    files[RECEIPT]={'sha256':plan['prior_receipt'],'mode':plan['prior_receipt_mode'] if plan['prior_receipt_mode'] is not None else 0o644,'after_hex':encode(receipt).hex()}
    changes={}; originals=workspace/'originals';originals.mkdir(mode=0o700)
    for p,row in files.items():
        path=ordinary(root/p,root,True)
        need(existing(path)==row['sha256'],'working file changed: '+p)
        if row['sha256']:
            target=ordinary(originals/row['sha256'],workspace,True)
            if not target.exists():write(target,path.read_bytes(),exclusive=True)
        changes[p]={'before':row['sha256'],'after':None if row['after_hex'] is None else digest(bytes.fromhex(row['after_hex'])),'mode':row['mode']}
    state={'digest':approved,'phase':'prepared','changes':changes,'git_old':old_git,'git_new':new_git,'old_fingerprint':old_bytes,'new_fingerprint':new_bytes,'session':session}
    write(workspace/'transaction.json',encode(state),exclusive=True)
    lease(root,session)
    barrier=ordinary(root/PENDING,root,True)
    write(barrier,encode(binding(workspace,state)),exclusive=True)
    try:
        recovery_owner(root, session, state)
        need(make_plan(root,plan['cutoff'],plan['backup'].get('location'))==plan,'changed while acquiring barrier')
        if old_git:
            need(store_id(root/'.git')==old_git and store_fingerprint(root/'.git')==old_bytes,'original Git state changed')
            require_main_owner(root, session)
            (root/'.git').rename(workspace/'original.git');syncdir(root);syncdir(workspace)
            (workspace/'replacement.git').rename(root/'.git');syncdir(root)
        for p,row in files.items():
            require_main_owner(root, session)
            path=ordinary(root/p,root,True);need(existing(path)==row['sha256'],'intervening edit: '+p)
            if row['sha256'] is not None:need(stat.S_IMODE(path.stat().st_mode)==row['mode'],'file mode changed: '+p)
            content=None if row['after_hex'] is None else bytes.fromhex(row['after_hex'])
            exchange_file(path,row['sha256'],content,row['mode'],workspace)
        for p,row in changes.items():
            target=ordinary(root/p,root,True)
            need(existing(target)==row['after'] and (not target.exists() or stat.S_IMODE(target.stat().st_mode)==row['mode']),'installed file mismatch: '+p)
        if result:
            need(graph.refs(root)==result['refs'],'installed refs differ');graph.git(root,'fsck','--strict','--full')
            need(not graph.git(root,'diff','--name-only','HEAD','--',*[p for p in plan['files']]) if plan['files'] else True,'installed tree differs from approved history')
        require_main_owner(root, session)
        finish(root,workspace,state,'verified')
    except BaseException:
        if barrier.exists():
            need(json.loads(ordinary(barrier,root).read_bytes())==binding(workspace,state),'barrier changed; inspect externally')
            recovery_owner(root, session, state)
            rollback(root,workspace,state)
        raise
    return receipt


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--workspace',type=Path,required=True);sub=parser.add_subparsers(dest='action',required=True)
    p=sub.add_parser('preview');p.add_argument('cutoff')
    backup=p.add_mutually_exclusive_group(required=True);backup.add_argument('--backup',type=Path);backup.add_argument('--no-permanent-backup',action='store_true')
    p=sub.add_parser('apply');p.add_argument('--approved-digest',required=True);p.add_argument('--session',required=True)
    sub.add_parser('recover').add_argument('--session',required=True)
    args=parser.parse_args();root=args.root.absolute();workspace=args.workspace.absolute()
    need(root==root.resolve() and workspace==workspace.resolve() and not any(p.is_symlink() for p in (root,*root.parents)),'linked project path');context(root,workspace)
    planfile=ordinary(workspace/'plan.json',workspace,True)
    if args.action=='recover':
        barrier=json.loads(ordinary(root/PENDING,root).read_bytes());state=json.loads(ordinary(workspace/'transaction.json',workspace).read_bytes())
        need(barrier==binding(workspace,state) and digest(planfile.read_bytes())==state['digest']
             and json.loads(planfile.read_bytes())['root']==str(root),'recovery binding mismatch')
        recovery_owner(root,args.session,state)
        # A present barrier always means the installation did not complete. Even matching
        # postimages can be the result of an installation that just failed its Git verification.
        rollback(root,workspace,state)
        return 'recovered'
    need(not os.path.lexists(root/PENDING),'rebase pending; recover first')
    if args.action=='preview':
        need(not any(workspace.iterdir()),'preview requires an empty workspace')
        plan=make_plan(root,args.cutoff,args.backup);write(planfile,encode(plan),exclusive=True)
        return {'plan':str(planfile),'sha256':digest(encode(plan)),'files':len(plan['files']),'families':plan['counts_by_family'],'holds':plan['holds'],'git_changes':bool((plan['git'] or {}).get('will_change'))}
    return apply(root,workspace,json.loads(planfile.read_bytes()),args.approved_digest,args.session)


if __name__=='__main__':
    try:print(json.dumps(main(),sort_keys=True))
    except (ValueError,KeyError,OSError,subprocess.CalledProcessError) as exc:sys.exit('Rebase held: '+str(exc))
