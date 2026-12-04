#!/usr/bin/env python3
"""Optional archive accelerator. Records stay authoritative; no provider or Git-history mutations."""
import secrets, threading, time
import argparse, datetime as dt, hashlib, importlib.util, json, os, re, shutil, stat, subprocess, sys
from pathlib import Path
ID = re.compile(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z')
FAMILIES = ('Tasks','Ideas','Notes','Logs','Snapshots','CX','Audit','Reviews','Status','Supervision','Followups','Reminders','Messages','Teams','Jobs','Schedules')
LEVELS = {'never':'Never','default':'Default','aggressive':'Aggressive','agressive':'Aggressive'}
LIMIT = 1024 * 1024 * 1024
INSTRUCTIONS = '_Instructions'
COORDINATION = ('Messages','Teams','Jobs','Schedules')
SCAN_LIMIT = 64 * 1024 * 1024
SKIP_DIRS = ('Secrets','.git','__pycache__','node_modules')

class Held(ValueError): pass

def need(value, why):
    if not value: raise Held(why)

def relative(value):
    need(isinstance(value,str) and value and not value.startswith('/') and '\\' not in value and all(c not in ('','.','..') for c in value.split('/')) and not any(ord(c)<32 for c in value),'unsafe relative path')
    return value

def local(root,value,missing=False):
    relative(value);return safe(Path(root)/value,missing)

def sha(data): return hashlib.sha256(data).hexdigest()
def encode(value): return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def safe(path, missing=False):
    path=Path(os.path.abspath(path)); parent=Path(path.anchor)
    for part in path.parts[1:]:
        need(part not in ('.','..') and '\\' not in part,'unsafe path')
        if parent.exists(): need(not any(p.name.casefold()==part.casefold() and p.name!=part for p in parent.iterdir()),'case collision')
        parent/=part
        if not parent.exists(): need(missing and not parent.is_symlink(),'missing path'); continue
        info=parent.lstat(); need(not stat.S_ISLNK(info.st_mode) and (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode) and info.st_nlink==1),'unsafe filesystem object')
    return path

def read(path, limit=LIMIT):
    p=safe(path); need(p.is_file() and p.stat().st_size<=limit,'file size/type limit');return p.read_bytes()

def once(path,data):
    p=safe(path,True);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    need(read(p)==data,'copy readback mismatch')

def setting(root,name):
    text=read(Path(root)/INSTRUCTIONS/'SETTINGS.md').decode()
    sections=re.findall(r'^### '+re.escape(name)+r'\s*\n(.*?)(?=^### |^## |\Z)',text,re.M|re.S)
    need(len(sections)<=1,'ambiguous setting')
    values=re.findall(r'^\*\*Value:\*\* ([^\n]*)$',sections[0],re.M) if sections else []
    need(len(values)<=1,'ambiguous setting value');return values[0].strip() if values else None

def policy(root,override=None):
    value=override if override is not None else setting(root,'Archiving') or 'Default'
    need(value.lower() in LEVELS,'unknown Archiving level');return LEVELS[value.lower()]

def legacy_root(root):
    value=setting(root,'Archive Location') or '_Axis/Archive/'
    p=Path(value).expanduser();p=p if p.is_absolute() else Path(root)/p
    if not p.exists():return None
    return safe(p)

def family_roots(root,family):
    """Read all generations, but new writes always use the family-local Archive."""
    need(family in FAMILIES,'unknown record family');root=Path(root)
    roots=[root/'_Axis'/family,root/'_Axis'/family/'Archive',root/'_Axis/Archive'/family]
    old=legacy_root(root)
    if old is not None:roots.append(old/family)
    return list(dict.fromkeys(p for p in roots if p.is_dir() and safe(p)))

def locator(p):
    """Parse and check one cold card; its subjects list is readable text outside the checked manifest."""
    need(ID.fullmatch(p.stem),'invalid cold locator name');text=read(p).decode()
    blocks=re.findall(r'```axis-cold-storage\n(.*?)\n```',text,re.S)
    need(len(blocks)==1,'invalid cold locator');v=json.loads(blocks[0]);need(v.get('schema')==1 and v.get('id')==p.stem,'invalid cold identity')
    need(re.fullmatch('[A-Za-z0-9_-]+',v.get('location','')),'invalid cold destination')
    need(v.get('relative_path')=='AxisCold/'+p.stem and v.get('layout','bundle')=='bundle' or v.get('layout')=='legacy' and v.get('relative_path')=='.' and isinstance(v.get('existing_paths'),dict),'invalid cold layout')
    manifest=v.get('files');need(isinstance(manifest,list) and sha(encode(manifest))==v.get('manifest_sha256'),'cold manifest mismatch')
    names=set()
    for f in manifest:
        need(set(f)=={'source','sha256','bytes','mode','record_id'} and type(f['mode']) is int and 0<=f['mode']<=0o777 and (f['record_id'] is None or ID.fullmatch(f['record_id'])),'invalid cold member fields')
        n=relative(f['source']);need(isinstance(n,str) and not n.startswith('/') and all(c not in ('','.','..') for c in n.split('/')) and '\\' not in n,'unsafe cold source');need(n not in names,'duplicate cold member');names.add(n)
        need(re.fullmatch('[0-9a-f]{64}',f['sha256']) and type(f['bytes']) is int and f['bytes']>=0,'invalid cold member')
    if v.get('layout')=='legacy':
        need(set(v['existing_paths'])==names,'legacy mapping coverage');need(len(set(v['existing_paths'].values()))==len(names),'legacy path collision')
        for name in v['existing_paths'].values():relative(name)
    return v,{m[0]:m[1] for m in re.findall(r'^- `([^`\n]+)`: ([^\n]*)$',text.split('```axis-cold-storage',1)[0],re.M) if m[0] in names}

def locators(root):
    folder=Path(root)/'_Axis/ColdStorage'
    if not folder.exists():return []
    safe(folder)
    return [(p,locator(p)[0]) for p in sorted(folder.glob('*.md'))]

def cold_entries(root):
    return [(p,v,f) for p,v in locators(root) for f in v['files']]

def cold_lookup(root,identity):
    matches=[(p,v,f) for p,v,f in cold_entries(root) if f.get('record_id')==identity or f['source']==identity]
    need(len(matches)<=1,'ambiguous cold identity');return matches[0] if matches else None

def protected_temporary(root):
    """Protect exact owned recovery and still-needed staging, including legacy pending transactions."""
    root=Path(root);out=set()
    for family in ('Updates','Merges'):
        base=root/'_Axis'/family
        if not base.exists():continue
        safe(base)
        for directory in base.iterdir():
            if directory.name in ('.gitkeep','.DS_Store','operation.lck','retired.json'):continue
            need(ID.fullmatch(directory.name) and safe(directory).is_dir(),'invalid recovery directory')
            view=directory;pointer=directory/'recovery.json'
            if pointer.exists():
                value=json.loads(read(pointer,65536));name=value.get('path');need(name=='_Temp/'+('Update-' if family=='Updates' else 'Merge-')+directory.name,'invalid recovery pointer')
                view=local(root,name,True)
                if view.exists():out.add(name)
                else:
                    need((directory/('completed.json' if family=='Updates' else 'validated.json')).is_file(),'missing protected recovery')
                    continue
            start=view/'start.json'
            if not start.exists():continue
            value=json.loads(read(start));need(value.get('transaction')==directory.name,'invalid recovery identity')
            if family=='Merges':
                recovery=value.get('recovery')
                if recovery:
                    need(recovery=='_Temp/MergeRecovery-'+directory.name,'invalid merge quarantine')
                    if local(root,recovery,True).exists():out.add(recovery)
            elif not ((view/'consumed.json').exists() or (view/'rollback.json').exists() and (view/'released.json').exists()):
                plan=value['plan'];inputs=list(plan['source_checks'])+[c['staged'] for c in plan['changes'] if c.get('staged')]
                for name in inputs:
                    relative(name)
                    if name.startswith('_Temp/'):
                        # The first owned staging component may be a file or a bundle directory.
                        out.add('/'.join(name.split('/')[:2]))
    return sorted(out)

def fields(path):
    text=read(path).decode();values={}
    for key,value in re.findall(r'^([a-z][a-z-]*):[ \t]*(.*)$',text,re.M):values.setdefault(key,value.strip())
    for key,value in re.findall(r'^- \*\*(Status|Updated|Created):\*\* (.*)$',text,re.M):values[key.lower()]=value.strip()
    return text,values

def date(value):
    if not value or value in ('N/A','Unknown'):return None
    try:
        if ID.fullmatch(value):return dt.datetime.strptime(value,'%Y.%m.%d.%H.%M.%S.%fZ').replace(tzinfo=dt.timezone.utc)
        # Memo headers include an explicit UTC offset.
        match=re.fullmatch(r'(\d{4}-\d\d-\d\d \d\d:\d\d) \(UTC([+-]\d\d:\d\d)\)',value)
        if match:return dt.datetime.fromisoformat(match[1]+match[2]).astimezone(dt.timezone.utc)
        v=dt.datetime.fromisoformat(value.replace('Z','+00:00'));need(v.tzinfo is not None,'untrusted archive time');return v.astimezone(dt.timezone.utc)
    except (ValueError,Held):return None

def dependency_holds(root):
    """Explicit local dependencies, never ordinary historical citations."""
    p=Path(root)/'_Axis/Archive-Holds.json'
    if not p.exists():v={'schema':1,'holds':[]}
    else:v=json.loads(read(p))
    need(v.get('schema')==1 and isinstance(v.get('holds'),list),'invalid archive holds')
    for h in v['holds']:
        need(set(h)=={'path','consumer','reason'} and all(isinstance(x,str) and x for x in h.values()),'invalid hold');relative(h['path'])
    holds=list(v['holds'])
    for family in ('Updates','Merges'):
        for receipt in (Path(root)/'_Axis'/family).glob('*/*.json'):
            value=json.loads(read(receipt))
            auth=value.get('authorization',{});record=auth.get('record') if isinstance(auth,dict) else None
            if record:holds.append({'path':relative(record),'consumer':str(receipt.relative_to(root)),'reason':'transaction authority'})
            if receipt.name=='recovery.json':holds.append({'path':'_Axis/Logs/'+receipt.parent.name+'.md','consumer':str(receipt.relative_to(root)),'reason':'recovery authority'})
    return holds

def held(name,holds):return any(name==h['path'] or name.startswith(h['path'].rstrip('/')+'/') or h['path'].startswith(name.rstrip('/')+'/') for h in holds)

def terminal(family,v):
    state=v.get('status',v.get('state','')).lower()
    if family=='Tasks':return state in ('completed','cancelled')
    if family in ('Memos','Ideas'):return state in ('done','superseded','closed','completed','cancelled')
    if family=='Followups':return date(v.get('resolved')) is not None and v.get('updated')==v.get('resolved') and v.get('outcome') in ('answered','completed','withdrawn','converted') and (v.get('outcome')=='withdrawn' or v.get('resolution-ref') not in (None,'','N/A'))
    if family=='Reminders':return v.get('outcome') in ('acknowledged','completed','cancelled') and date(v.get('updated')) is not None and date(v.get('created')) is not None and date(v['updated'])>=date(v['created'])
    if family in ('Messages','Teams','Jobs','Schedules'):return False # canonical consumer must prove settlement; no guessed status from prose
    if family=='Notes':return False # importance/overflow review belongs to Main
    return True

def rule_terms(root,before=None,families=None,unnamed=False,keep_named_in=None):
    """One owner-approved round: closed before a date, chosen families, and records the keep sources do not name."""
    rule={}
    if before is not None:
        when=date(before) if ID.fullmatch(before) else None
        if when is None and re.fullmatch(r'\d{4}-\d\d-\d\d',before):
            try:when=dt.datetime.fromisoformat(before).replace(tzinfo=dt.timezone.utc)
            except ValueError:when=None
        need(when is not None,'rule date must be yyyy-mm-dd or an Axis timestamp');rule['before']=when
    if families:
        need(len(set(families))==len(families),'duplicate rule term')
        for family in families:need(family in FAMILIES or family=='Memos','unknown record family')
        rule['families']=sorted(families)
    sources=([INSTRUCTIONS] if unnamed else [])+[s.rstrip('/') for s in keep_named_in or []]
    if sources:
        need(len(set(sources))==len(sources),'duplicate rule term')
        rule['keep_named_in']=sources;rule['named']=named_sources(root,sources)
    return rule or None

def named_sources(root,sources):
    """Record identities and file names that the keep sources mention; an index's own Details links do not count."""
    root=Path(root);named={};texts=[];total=0
    for source in sources:
        need(not any(part.casefold() in ('secrets','.git') or part.endswith(('_X','_U')) for part in source.split('/')),'keep source refused: private or protected path')
        start=local(root,source);walk=[]
        if start.is_file():walk=[start]
        else:
            for dirpath,dirs,names in os.walk(start):
                dirs[:]=sorted(d for d in dirs if d.casefold() not in {s.casefold() for s in SKIP_DIRS} and not d.endswith(('_X','_U')) and not (Path(dirpath)/d).is_symlink())
                walk+=[Path(dirpath)/n for n in sorted(names)]
        for q in walk:
            if q.is_symlink() or not q.is_file():continue
            rel=q.relative_to(root).as_posix();size=q.stat().st_size;need(size<=SCAN_LIMIT,'keep source too large to scan: '+rel)
            total+=size;need(total<=4*SCAN_LIMIT,'keep sources too large to scan; name narrower folders')
            text=q.read_bytes().decode('utf-8','replace')
            if q.name in ('TASKS.md','SNAPSHOTS.md'):text=re.sub(r'\[Details\.\.\.\]\([^)\n]*\)','',text)
            texts.append((rel,text))
            for ident in set(ID.findall(text)):named.setdefault(ident,[]).append(rel)
    return {'ids':named,'texts':texts}

def named_by(rule,name):
    """The first keep source, other than the record itself, that names this record."""
    if not rule or 'named' not in rule:return None
    stem=Path(name).stem;ident=stem.split(' - ')[0]
    if ID.fullmatch(ident):return next((s for s in rule['named']['ids'].get(ident,[]) if s!=name and not s.startswith(name[:-3]+'/')),None)
    return next((s for s,text in rule['named']['texts'] if s!=name and Path(name).name in text),None)

def rule_text(rule):
    if not rule:return None
    parts=[]
    if 'before' in rule:parts.append('closed before '+rule['before'].isoformat())
    if 'families' in rule:parts.append('families '+', '.join(rule['families']))
    if 'keep_named_in' in rule:parts.append('not named by '+', '.join(rule['keep_named_in']))
    return '; '.join(parts)

def summarize(items,blocked):
    families={};reasons={}
    for item in items:
        row=families.setdefault(item['family'],{'items':0,'bytes':0});row['items']+=1;row['bytes']+=item['bytes']
    for hold in blocked:
        reason='named by a keep source' if hold['reason'].startswith('named by ') else hold['reason'];reasons[reason]=reasons.get(reason,0)+1
    # The digest binds an owner's approval to these exact files and bytes.
    return {'items':len(items),'bytes':sum(i['bytes'] for i in items),'receipts':len(items),'by_family':families,'held_by_reason':reasons,
            'digest':sha(encode(sorted([i['source'],i['sha256']] for i in items)))}

def inventory(root,level=None,now=None,rule=None):
    root=safe(root);level=policy(root,level);now=now or dt.datetime.now(dt.timezone.utc);need(now.tzinfo is not None,'untrusted time');items=[];blocked=[]
    if level=='Never':return {'level':level,'items':[],'held':[],'protected_temporary':protected_temporary(root),'rule':rule_text(rule),'summary':summarize([],[])}
    holds=dependency_holds(root)
    days=7 if level=='Aggressive' else 30;events=30 if level=='Aggressive' else 90;floor=3 if level=='Aggressive' else 10
    supervision=sorted((p.stem for p in (root/'_Axis/Supervision').glob('*.md') if ID.fullmatch(p.stem)),reverse=True)[:30]
    snaps=sorted((p.stem for p in (root/'_Axis/Snapshots').glob('*.md') if ID.fullmatch(p.stem)),reverse=True)[:floor]
    for family in (*FAMILIES,'Memos'):
        if rule and 'families' in rule and family not in rule['families']:continue
        base=root/('_Memos' if family=='Memos' else '_Axis/'+family)
        if not base.exists():continue
        safe(base)
        for p in sorted(base.glob('*.md')):
            name=p.relative_to(root).as_posix()
            if family!='Memos' and not ID.fullmatch(p.stem):continue
            text,v=fields(p)
            if held(name,holds):blocked.append({'path':name,'reason':'explicit local dependency'});continue
            if not terminal(family,v):continue
            if family=='Snapshots' and p.stem in snaps:continue
            if family=='Supervision' and p.stem in supervision:continue
            if family=='Followups' and v.get('resolution-ref')!='N/A':
                ref=v.get('resolution-ref','')
                found=cold_lookup(root,ref) is not None
                if ID.fullmatch(ref):found=found or any((base/(ref+'.md')).is_file() for f in FAMILIES for base in family_roots(root,f))
                else:
                    try:found=found or local(root,ref,True).exists()
                    except Held:found=False
                if not found:blocked.append({'path':name,'reason':'terminal resolution reference unavailable'});continue
            when=date(v.get('completed')) or date(v.get('cancelled')) or date(v.get('closed')) or date(v.get('resolved')) or date(v.get('updated')) or date(v.get('created')) or date(p.stem)
            minimum=0 if family in ('Followups','Reminders','Supervision') else days if family in ('Tasks','Ideas','Memos','Snapshots') else events
            if when is None:blocked.append({'path':name,'reason':'no trustworthy lifecycle date'});continue
            # An approved rule date replaces the level's age; every other hold still applies.
            if rule and 'before' in rule:
                if when>=rule['before']:continue
            elif (now-when).total_seconds()<minimum*86400:continue
            # Relative Markdown references need reviewed destination-only rebasing, never a blind rename.
            if re.search(r'\]\((?![a-zA-Z][a-zA-Z0-9+.-]*:|/|#)[^)]+\)',text):blocked.append({'path':name,'reason':'relative links require reviewed rebasing under LinkMaintenance'});continue
            support=p.with_suffix('')
            if support.exists():blocked.append({'path':name,'reason':'owning support requires dependency-consistent batch'});continue
            source=named_by(rule,name)
            if source:blocked.append({'path':name,'reason':'named by '+source});continue
            dest=base/'Archive'/p.name
            items.append({'source':name,'destination':dest.relative_to(root).as_posix(),'sha256':sha(read(p)),'bytes':p.stat().st_size,'family':family})
    return {'level':level,'items':items,'held':blocked,'protected_temporary':protected_temporary(root),'rule':rule_text(rule),'summary':summarize(items,blocked)}

def lease(root,session):
    spec=importlib.util.spec_from_file_location('axis_archive_state',Path(__file__).with_name('startup-state.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    io=m.Session(root,session);io.guard();need(io.lease[2],'Main required')
    # This one operation lock covers every Main archive writer, including the manual equivalent.
    # It is never reclaimed automatically. On non-atomic storage, require the sole-writer lane.
    flag=Path(root)/'_Axis/Flags/host-storage'
    lines=read(flag).decode().splitlines() if flag.exists() else []
    atomic=False
    if setting(root,'Storage Policy')=='auto' and len(lines)==2 and lines[0]=='atomic':
        try:
            observed=m.parse_stamp(lines[1])
            atomic=m.parse_stamp(session)<=observed<=dt.datetime.now(dt.timezone.utc)
        except m.Fault:
            pass
    if not atomic:
        others=[p for p in (Path(root)/'_Axis/Agents').glob('*.md') if p.stem!=session]
        need(not others,'serialize all writers before archiving on degraded storage')
        return io
    lock=local(root,'_Axis/Archive-Operation.lock',True);lock.mkdir()
    owner=secrets.token_hex(24)+'\n'+session+'\n';once(lock/'OWNER',owner.encode());once(lock/'BATCH',b'archiving\n');identity=(lock.stat().st_dev,lock.stat().st_ino)
    old_guard,old_close=io.guard,io.close;stopped=threading.Event();errors=[]
    def owned():
        info=safe(lock).stat();need((info.st_dev,info.st_ino)==identity and read(lock/'OWNER').decode()==owner,'archive ownership changed')
        need(time.time()-info.st_mtime<10,'archive heartbeat expired')
    def guarded(*args,**kwargs):
        need(not errors,'archive heartbeat failed');old_guard(*args,**kwargs);owned()
    def beat():
        while not stopped.wait(3):
            try:old_guard();owned();os.utime(lock,None)
            except Exception as exc:errors.append(str(exc));return
    io.guard=guarded;thread=threading.Thread(target=beat,daemon=True);thread.start()
    def close():
        stopped.set();thread.join(timeout=5)
        try:
            owned();(lock/'BATCH').unlink();(lock/'OWNER').unlink();lock.rmdir()
        finally:io.guard=old_guard;old_close()
    io.close=close;return io

def persist_level(root,io,level):
    p=Path(root)/INSTRUCTIONS/'SETTINGS.md';text=read(p).decode();value=policy(root,level)
    section=re.search(r'(^### Archiving\s*\n.*?)(?=^### |^## |\Z)',text,re.M|re.S)
    if section:
        need(len(re.findall(r'^\*\*Value:\*\*',section[1],re.M))==1,'Archiving setting malformed')
        replacement=re.sub(r'^\*\*Value:\*\*.*$', '**Value:** '+value,section[1],flags=re.M);text=text[:section.start()]+replacement+text[section.end():]
    else:text+='\n### Archiving\n\n**Description:** Policy for family-local history and external cold storage; temporary operational cleanup is independent.\n\n**Range:** Never, Default, Aggressive\n\n**Value:** '+value+'\n'
    io.guard(starting=False);p.write_text(text);need(read(p).decode()==text,'setting readback')

def apply_local(root,io,plan):
    need(plan['level']!='Never' or not plan['items'],'disabled archive');moves=[]
    # Preflight the whole selection before writing.
    for item in plan['items']:
        src=safe(Path(root)/item['source']);dst=safe(Path(root)/item['destination'],True)
        need(sha(read(src))==item['sha256'] and not dst.exists(),'changed source or occupied archive destination')
    for item in plan['items']:
        io.guard(starting=False);src=safe(Path(root)/item['source']);dst=safe(Path(root)/item['destination'],True);need(sha(read(src))==item['sha256'] and not dst.exists(),'archive changed')
        # The established move receipt makes historical references resolvable.
        tool=Path(__file__).with_name('record-check.py')
        reason='Archiving '+plan['level']+' lifecycle policy' if not plan.get('rule') else 'Archiving '+plan['level']+' approved rule: '+plan['rule']
        subprocess.run([sys.executable,str(tool),'--root',str(root),'record-move','--session',io.sid,'--path',item['source'],'--to',item['destination'],'--reason',reason],check=True,capture_output=True)
        dst.parent.mkdir(exist_ok=True);os.rename(src,dst);need(sha(read(dst))==item['sha256'] and not src.exists(),'archive move readback');moves.append(item)
        for index,prefix in ((INSTRUCTIONS+'/TASKS.md','../_Axis/'),('_Axis/SNAPSHOTS.md','')):
            p=Path(root)/index
            if not p.exists():continue
            old=read(p).decode();parts=re.split(r'(?m)(?=^## )',old);needle=']('+prefix+item['source'].removeprefix('_Axis/')+')'
            removed=[part for part in parts[1:] if needle in part]
            if removed:
                need(len(removed)==1,'ambiguous active index entry');new=''.join(part for part in parts if part not in removed)
                pointer='Archived history: ['+item['family']+'/Archive]('+prefix+item['family']+'/Archive/). Cold bundles are indexed there when present.\n\n'
                if pointer not in new:
                    at=new.find('\n## ');at=at if at>=0 else len(new);new=new[:at]+'\n'+pointer+new[at:]
                io.guard();p.write_text(new)
        initiative=Path(root)/INSTRUCTIONS/'INITIATIVES.md'
        if initiative.exists():
            old=read(initiative).decode();new=old.replace('](../'+item['source']+')','](../'+item['destination']+')')
            if new!=old:io.guard();initiative.write_text(new)
    return moves

def destination(root):
    name=setting(root,'Cold Storage Location') or 'default'
    need(re.fullmatch('[A-Za-z0-9_-]+',name),'cold location must be a logical name')
    binding=Path(root)/'_Axis/Flags/cold-storage-location'
    need(binding.exists(),'cold destination unavailable; bind an approved existing external folder')
    v=json.loads(read(binding,65536));need(v.get('schema')==1 and v.get('name')==name and v.get('durability') in ('verified-local','verified-remote'),'invalid cold binding')
    p=safe(Path(v['path']).expanduser());need(p.is_dir() and not p.is_relative_to(Path(root)) and not Path(root).is_relative_to(p),'cold destination must be outside the project')
    need(not v.get('require_remote',False) or v['durability']=='verified-remote','remote upload not verified');return name,p,v['durability']

def catalogs(files):
    return sorted(set('_Memos/Archive/COLD.md' if f['source'].startswith('_Memos/') else '_Dev/Evidence/COLD.md' if f['source'].startswith('_Dev/Evidence/') else '_Axis/'+(Path(f['source']).parts[2] if f['source'].startswith('_Axis/Archive/') else Path(f['source']).parts[1])+'/Archive/COLD.md' for f in files))

def eligibility(root,rel,review,level):
    relative(rel);need(level!='Never','Archiving Never disables cold offload')
    need(not any(x in ('Secrets','.git','_X','_U') or x.endswith('_X') for x in Path(rel).parts),'private/protected path')
    p=local(root,rel);need(p.is_file(),'select exact files')
    for parent in p.parents:
        if parent==Path(root):break
        need(not (parent/'AGENTS.md').exists() and not (parent/INSTRUCTIONS/'PROJECT.md').exists() and not (parent/'_Config/PROJECT.md').exists() and not (parent/'_Axis/PROJECT.md').exists(),'nested project boundary')
    now=dt.datetime.now(dt.timezone.utc)
    if rel.startswith('_Dev/Evidence/'):
        need(review.get('schema')==1 and review.get('session') and isinstance(review.get('files'),dict),'diagnostic dependency review required')
        item=review['files'].get(rel,{})
        need(item.get('sha256')==sha(read(p)) and item.get('closed') is True and item.get('local_dependencies')==[] and item.get('reconstruction') in ('unique','unavailable') and isinstance(item.get('retrieval_references'),list),'unclassified, reproducible, active or locally required evidence')
        when=date(item.get('closed_at'));need(when is not None,'diagnostic closure time required')
        need(p.stat().st_size>1024*1024 or item.get('bundle_bytes',0)>10*1024*1024,'keep small result summaries local')
        days=7 if level=='Aggressive' else 30
    else:
        need((rel.startswith('_Axis/') and '/Archive/' in rel) or rel.startswith('_Memos/Archive/'),'only archived records can become cold')
        family='Memos' if rel.startswith('_Memos/') else Path(rel).parts[1]
        need(family in FAMILIES or family=='Memos','unknown family')
        text,v=fields(p);need(terminal(family,v),'active or replay-critical record')
        when=date(v.get('completed')) or date(v.get('resolved')) or date(v.get('updated')) or date(v.get('created')) or date(p.stem.split(' - ')[0])
        days=90 if level=='Aggressive' else 365
    need(when is not None and (now-when).total_seconds()>=days*86400,'cold retention age not reached')

def subject(data):
    """First non-empty line, as one plain line of at most 120 characters, for the catalogue."""
    for line in data[:4096].decode('utf-8','replace').splitlines():
        line=' '.join(line.strip().lstrip('#').replace('`',"'").split())
        line=''.join(c for c in line if ord(c)>=32)
        if line:return line[:120]
    return ''

def listing(files,subjects):
    rows=['- `'+f['source']+'`: '+subjects[f['source']] for f in files if subjects.get(f['source'])]
    return 'Files:\n'+'\n'.join(rows)+'\n\n' if rows else ''

def export(root,io,paths,ident=None,review=None):
    name,base,durability=destination(root);hold=dependency_holds(root);files=[];review=review or {};level=policy(root);subjects={}
    if ident:
        found=[(p,v) for p,v in locators(root) if v['id']==ident];need(len(found)==1,'unknown resumed cold bundle');locator,box=found[0];locator=locator.relative_to(root).as_posix();files=box['files']
        if retirement_done(root,ident,box['manifest_sha256']):return {'status':'retired','id':ident,'already_complete':True}
        need(name==box['location'] and durability==box['durability'],'cold binding changed');need(not paths or set(paths)=={f['source'] for f in files},'resume selection differs')
    else:
        need(paths and len(paths)<=100,'select 1–100 exact files per bundle')
        for rel in sorted(set(paths)):
            eligibility(root,rel,review,level);need(not held(rel,hold),'local dependency holds payload');p=local(root,rel);data=read(p)
            need(cold_lookup(root,rel) is None,'already catalogued; resume existing bundle')
            record_id=p.stem.split(' - ')[0];files.append({'source':rel,'sha256':sha(data),'bytes':len(data),'mode':stat.S_IMODE(p.stat().st_mode),'record_id':record_id if ID.fullmatch(record_id) else None});subjects[rel]=subject(data)
        box={}
        def body(identity):
            value={'schema':1,'id':identity,'location':name,'relative_path':'AxisCold/'+identity,'durability':durability,'files':files,'manifest_sha256':sha(encode(files)),'created':dt.datetime.now(dt.timezone.utc).isoformat()};box.update(value)
            return 'Cold storage: '+str(len(files))+' historical files\n\nRetrieval: use archive-storage.py retrieve --id with an original identity or path.\nThe copied receipt proves completion; absent receipt means pending, sources retained.\n\n'+listing(files,subjects)+'```axis-cold-storage\n'+json.dumps(value,sort_keys=True,indent=2)+'\n```\n'
        folder=local(root,'_Axis/ColdStorage',True);folder.mkdir(exist_ok=True)
        ident,locator=io.record('ColdStorage',body,renew_lease=True)
    target=safe(base/box['relative_path'],True);target.mkdir(parents=True,exist_ok=True)
    expected={n for f in files for n in (f['source'],f['source']+'.axis-copy-part')}|{'manifest.json'}
    need(not any(f['source'].endswith('.axis-copy-part') for f in files),'reserved copy suffix')
    for p in target.rglob('*'):
        safe(p);need(p.is_dir() or p.relative_to(target).as_posix() in expected,'unexpected cold destination file')
    for item in files:
        io.guard();need(not held(item['source'],dependency_holds(root)),'new dependency hold');data=read(local(root,item['source']));need(len(data)==item['bytes'] and sha(data)==item['sha256'] and stat.S_IMODE(local(root,item['source']).stat().st_mode)==item['mode'],'source changed during cold copy');dest=local(target,item['source'],True)
        if dest.exists():need(read(dest)==data,'cold destination collision')
        else:
            part=local(target,item['source']+'.axis-copy-part',True);part.parent.mkdir(parents=True,exist_ok=True)
            if part.exists():
                partial=read(part);need(len(partial)<=len(data) and data.startswith(partial),'changed partial cold copy')
                with part.open('ab') as stream:stream.write(data[len(partial):]);stream.flush();os.fsync(stream.fileno())
            else:once(part,data)
            need(read(part)==data and not dest.exists(),'copy readback or collision');os.chmod(part,item['mode']);os.rename(part,dest)
    if (target/'manifest.json').exists():need(read(target/'manifest.json')==encode(files),'manifest collision')
    else:once(target/'manifest.json',encode(files))
    for f in files:need(matches(local(target,f['source']),f),'cold readback mismatch')
    receipt=local(root,'_Axis/ColdStorage/'+ident+'/copied.json',True);proof=encode({'schema':1,'id':ident,'manifest_sha256':box['manifest_sha256']})
    if receipt.exists():need(read(receipt)==proof,'copy receipt mismatch')
    else:once(receipt,proof)
    for cat in catalogs(files):
        p=local(root,cat,True);p.parent.mkdir(parents=True,exist_ok=True);old=read(p).decode() if p.exists() else '# Cold history\n\n| Bundle | Files | Bytes | Retrieval detail |\n| --- | ---: | ---: | --- |\n';link=os.path.relpath(Path(root)/locator,p.parent)
        row='| '+ident+' | '+str(len(files))+' | '+str(sum(f['bytes'] for f in files))+' | [Details]('+link+') |\n'
        if row not in old:io.guard();p.write_text(old+row)
    return {'status':'copied','id':ident,'locator':locator,'next':'checkpoint locator, copied receipt and catalogs, then retire-cold; sources remain intact'}

def catalog_legacy(root,io,paths,ident=None):
    name,base,durability=destination(root);old=legacy_root(root)
    need(old is not None and old==base and not old.is_relative_to(root),'binding must name the existing external legacy archive')
    if ident:
        found=[(p,v) for p,v in locators(root) if v['id']==ident];need(len(found)==1,'unknown legacy locator');locator,value=found[0]
        need(value.get('layout')=='legacy' and value['location']==name,'wrong legacy binding');files=value['files'];mapping=value['existing_paths'];locator=locator.relative_to(root).as_posix()
        need(not paths or set(paths)==set(mapping),'resume selection changed')
    else:
        need(paths and len(paths)<=100,'select 1–100 legacy files');files=[];mapping={};subjects={}
        for rel in sorted(set(paths)):
            relative(rel);need(rel.startswith('_Axis/Archive/'),'legacy logical path required');physical=rel.removeprefix('_Axis/Archive/');relative(physical)
            parts=Path(physical).parts;need(len(parts)==2 and parts[0] in FAMILIES and ID.fullmatch(Path(physical).stem),'select one canonical legacy record')
            need(cold_lookup(root,rel) is None and cold_lookup(root,Path(physical).stem) is None,'legacy identity already catalogued')
            p=local(base,physical);data=read(p);files.append({'source':rel,'record_id':p.stem,'sha256':sha(data),'bytes':len(data),'mode':stat.S_IMODE(p.stat().st_mode)});mapping[rel]=physical;subjects[rel]=subject(data)
    box={}
    def body(ident):
        box.update({'schema':1,'id':ident,'layout':'legacy','location':name,'relative_path':'.','existing_paths':mapping,'durability':durability,'files':files,'manifest_sha256':sha(encode(files)),'created':dt.datetime.now(dt.timezone.utc).isoformat()})
        return 'Cold storage: verified existing legacy history\n\nNo payload moved or copied. Legacy replay/accounting consumers still require this history.\n\n'+listing(files,subjects)+'```axis-cold-storage\n'+json.dumps(box,sort_keys=True,indent=2)+'\n```\n'
    if ident:box.update(value)
    else:
        local(root,'_Axis/ColdStorage',True).mkdir(exist_ok=True);ident,locator=io.record('ColdStorage',body)
    for f in files:need(sha(read(local(base,mapping[f['source']])))==f['sha256'],'legacy source changed during cataloguing')
    receipt=local(root,'_Axis/ColdStorage/'+ident+'/copied.json',True);proof=encode({'schema':1,'id':ident,'manifest_sha256':box['manifest_sha256']})
    if receipt.exists():need(read(receipt)==proof,'legacy copy proof differs')
    else:once(receipt,proof)
    for cat in catalogs(files):
        p=local(root,cat,True);p.parent.mkdir(parents=True,exist_ok=True);oldtext=read(p).decode() if p.exists() else '# Cold history\n\n'
        row='- '+ident+': '+str(len(files))+' legacy records, '+str(sum(f['bytes'] for f in files))+' bytes; [retrieval detail]('+os.path.relpath(Path(root)/locator,p.parent)+').\n'
        if row not in oldtext:io.guard();p.write_text(oldtext+row)
    return {'status':'catalogued-in-place','id':ident,'files':len(files),'payload_bytes_copied':0}

def verified_cold_target(root,v):
    name,base,_=destination(root);need(name==v['location'],'cold destination unavailable')
    if v.get('layout')=='legacy':return base
    target=local(base,v['relative_path']);need(json.loads(read(target/'manifest.json'))==v['files'],'manifest mismatch');return target


def matches(path,item):
    data=read(path)
    return sha(data)==item['sha256'] and len(data)==item['bytes'] and stat.S_IMODE(path.stat().st_mode)==item['mode']

def retirement_done(root,ident,manifest):
    path=local(root,'_Axis/ColdStorage/'+ident+'/retired.json',True)
    if not path.exists():return False
    need(read(path)==encode({'schema':1,'id':ident,'manifest_sha256':manifest}),'invalid completed retirement')
    return True

def retire(root,io,ident):
    found=[(p,v) for p,v in locators(root) if v['id']==ident];need(len(found)==1,'unknown cold bundle');p,v=found[0];need(v.get('layout','bundle')=='bundle','legacy payload is already external; no retirement');name,base,_=destination(root);need(name==v['location'],'different cold destination');target=safe(base/v['relative_path']);need(json.loads(read(target/'manifest.json'))==v['files'],'external manifest mismatch')
    if retirement_done(root,ident,v['manifest_sha256']):return {'status':'retired','id':ident,'already_complete':True,'trash':json.loads(read(local(root,'_Axis/ColdStorage/'+ident+'/retirement.json')))['trash']}
    copied=json.loads(read(Path(root)/'_Axis/ColdStorage'/ident/'copied.json'));need(copied.get('manifest_sha256')==v['manifest_sha256'],'copy incomplete')
    g=subprocess.run(['git','-C',str(root),'rev-parse','--show-toplevel'],capture_output=True)
    if g.returncode==0 and Path(g.stdout.decode().strip())==Path(root):
        for rel in [p.relative_to(root).as_posix(),'_Axis/ColdStorage/'+ident+'/copied.json',*catalogs(v['files'])]:
            q=subprocess.run(['git','-C',str(root),'show','HEAD:'+rel],capture_output=True);need(q.returncode==0 and q.stdout==read(local(root,rel)),'checkpoint locator, receipt and catalogs before retiring source')
    else:
        for rel in [p.relative_to(root).as_posix(),'_Axis/ColdStorage/'+ident+'/copied.json',*catalogs(v['files'])]:
            copy=local(target,'catalog/'+rel,True);data=read(local(root,rel))
            if copy.exists():need(read(copy)==data,'external catalog backup differs')
            else:once(copy,data)
    holds=dependency_holds(root);need(all(not held(f['source'],holds) for f in v['files']),'new local dependency holds bundle')
    retirement=local(root,'_Axis/ColdStorage/'+ident+'/retirement.json',True)
    if not retirement.exists():once(retirement,encode({'schema':1,'id':ident,'manifest_sha256':v['manifest_sha256'],'trash':'_Trash/'+dt.datetime.now(dt.timezone.utc).date().isoformat()+'--Cold-'+ident}))
    receipt=json.loads(read(retirement));need(receipt.get('schema')==1 and receipt.get('id')==ident and receipt.get('manifest_sha256')==v['manifest_sha256'] and re.fullmatch(r'_Trash/\d{4}-\d{2}-\d{2}--Cold-'+re.escape(ident),receipt.get('trash','')),'invalid cold retirement')
    trash=local(root,receipt['trash'],True)
    for f in v['files']:
        need(matches(local(target,f['source']),f),'cold content changed');src=safe(Path(root)/f['source'],True);dst=safe(trash/f['source'],True)
        if src.exists():need(matches(src,f) and not dst.exists(),'source changed or retirement collision')
        else:need(dst.exists() and matches(dst,f),'missing source without retirement proof')
    for f in v['files']:
        io.guard(starting=False);src=Path(root)/f['source'];dst=trash/f['source']
        if src.exists():
            need(matches(safe(src),f) and not dst.exists(),'source changed during retirement');dst.parent.mkdir(parents=True,exist_ok=True);os.rename(src,dst)
    io.guard(starting=False);once(local(root,'_Axis/ColdStorage/'+ident+'/retired.json',True),encode({'schema':1,'id':ident,'manifest_sha256':v['manifest_sha256']}))
    return {'status':'retired','id':ident,'files':len(v['files']),'bytes':sum(f['bytes'] for f in v['files']),'trash':str(trash.relative_to(root))}

def retrieve(root,io,identity):
    match=cold_lookup(root,identity);need(match is not None,'cold record not found');p,v,f=match;target=verified_cold_target(root,v);data=read(local(target,v.get('existing_paths',{}).get(f['source'],f['source'])));need(sha(data)==f['sha256'] and len(data)==f['bytes'],'retrieval hash mismatch')
    dest=Path(root)/'_Temp'/('ColdRead-'+v['id'])/f['source'];io.guard(starting=False)
    if dest.exists():need(read(dest)==data,'retrieval collision')
    else:once(dest,data);os.chmod(dest,f['mode'])
    need(matches(dest,f),'retrieved mode or content differs')
    return {'status':'retrieved','path':str(dest.relative_to(root)),'sha256':f['sha256'],'terminal_state_unchanged':True}

def family_of(source):
    parts=Path(source).parts
    if parts[0]=='_Memos':return 'Memos'
    if parts[:2]==('_Dev','Evidence'):return 'Evidence'
    if parts[:2]==('_Axis','Archive') and len(parts)>2:return parts[2]
    return parts[1] if len(parts)>1 else 'unknown'

def tree(root,base,ignored,skip=()):
    """Files and bytes under BASE, without following links; stray system files are reported, never counted."""
    files=size=0
    if not base.is_dir() or base.is_symlink():return {'files':0,'bytes':0}
    for dirpath,dirs,names in os.walk(base):
        here=Path(dirpath);kept=[]
        for d in dirs:
            if (here/d).is_symlink():ignored.append({'path':str((here/d).relative_to(root)) if (here/d).is_relative_to(root) else d,'reason':'link not followed'})
            elif here/d not in skip:kept.append(d)
        dirs[:]=kept
        for n in names:
            q=here/n
            if n=='.gitkeep' or n=='COLD.md' and here.name=='Archive':continue
            if n=='.DS_Store' or q.is_symlink() or not q.is_file():
                ignored.append({'path':str(q.relative_to(root)) if q.is_relative_to(root) else n,'reason':'not a record file; left as it is'});continue
            files+=1;size+=q.lstat().st_size
    return {'files':files,'bytes':size}

def state(root):
    """Read-only view of both places, the catalogue, the older places and whether the two older Settings can retire."""
    root=safe(root);ignored=[];settings={}
    for name in ('Archiving','Cold Storage Location','Archive Location','Archive in Git'):
        try:settings[name]=setting(root,name)
        except Held as e:settings[name]='unreadable: '+str(e)
    families={}
    for family in (*FAMILIES,'Memos'):
        base=root/('_Memos' if family=='Memos' else '_Axis/'+family)
        if not base.is_dir():continue
        families[family]={'live':tree(root,base,ignored,(base/'Archive',)),'archive':tree(root,base/'Archive',ignored),'cold':{'files':0,'bytes':0}}
    bundles={'total':0,'pending_copy':[],'copied_not_retired':[],'retired':0,'legacy_in_place':0,'invalid':[]};catalogued=set()
    folder=root/'_Axis/ColdStorage'
    for p in (sorted(folder.glob('*.md')) if folder.is_dir() else []):
        try:v,_=locator(p)
        except (Held,ValueError,KeyError) as e:bundles['invalid'].append({'path':p.relative_to(root).as_posix(),'reason':str(e)});continue
        bundles['total']+=1;copied=(p.with_suffix('')/'copied.json').is_file()
        if v.get('layout')=='legacy':
            bundles['legacy_in_place']+=1
            if copied:catalogued.update(v['existing_paths'].values())
        if not copied:bundles['pending_copy'].append(v['id'])
        elif (p.with_suffix('')/'retired.json').is_file():bundles['retired']+=1
        elif v.get('layout','bundle')=='bundle':bundles['copied_not_retired'].append(v['id'])
        for f in v['files']:
            row=families.setdefault(family_of(f['source']),{'live':{'files':0,'bytes':0},'archive':{'files':0,'bytes':0},'cold':{'files':0,'bytes':0}})['cold'];row['files']+=1;row['bytes']+=f['bytes']
    cold={'configured':settings.get('Cold Storage Location'),'bound':(root/'_Axis/Flags/cold-storage-location').exists(),'available':False,'reason':None,'durability':None}
    base=None
    try:_,base,cold['durability']=destination(root);cold['available']=True
    except (Held,OSError,ValueError,KeyError) as e:cold['reason']=str(e)
    inside=root/'_Axis/Archive';older={'in_project':dict(tree(root,inside,ignored),path='_Axis/Archive',families={}),'archive_location':{'external':False,'available':None},'archive_in_git':settings.get('Archive in Git')}
    if inside.is_dir():
        for d in sorted(q for q in inside.iterdir() if q.is_dir() and not q.is_symlink()):
            count=tree(root,d,ignored)
            if count['files']:older['in_project']['families'][d.name]=count
    value=(settings.get('Archive Location') or '_Axis/Archive/')
    external=None;location=older['archive_location']
    if not value.startswith('unreadable') and value.strip().rstrip('/')!='_Axis/Archive':
        location['external']=True
        try:external=legacy_root(root)
        except Held as e:location['reason']=str(e)
        location['available']=external is not None
        if external is not None:
            records=other=0;fams={};missing=0
            for dirpath,dirs,names in os.walk(external):
                here=Path(dirpath);dirs[:]=[d for d in dirs if not (here/d).is_symlink() and not (here==external and d=='AxisCold')]
                for n in names:
                    q=here/n;rel=q.relative_to(external).as_posix();parts=rel.split('/')
                    if n in ('.gitkeep','.DS_Store'):continue
                    if len(parts)==2 and parts[0] in FAMILIES and n.endswith('.md') and ID.fullmatch(n[:-3]):
                        records+=1;fams[parts[0]]=fams.get(parts[0],0)+1
                        if rel not in catalogued:missing+=1
                    else:other+=1
            location.update(records=records,catalogued=records-missing,not_catalogued=missing,other_files=other,families=fams,cold_storage_is_this_folder=base is not None and base==external)
    reasons=[]
    if older['in_project']['files']:
        reasons.append(str(older['in_project']['files'])+' files remain in _Axis/Archive/; move them into their family Archive folders')
        if (settings.get('Archive in Git') or '').lower()=='false':reasons.append('Archive in Git is false: that old payload goes to cold storage, or the owner approves committing it')
    if location['external']:
        if not location['available']:reasons.append('the Archive Location folder is not available on this computer')
        else:
            if location['not_catalogued']:reasons.append(str(location['not_catalogued'])+' records in the Archive Location folder are not catalogued')
            if location['other_files']:reasons.append(str(location['other_files'])+' files in the Archive Location folder are not single records and cannot be catalogued by this helper')
            if not location['cold_storage_is_this_folder']:reasons.append('cold storage is not bound to the Archive Location folder')
    coordination=[f for f in COORDINATION if f in older['in_project']['families'] or f in location.get('families',{})]
    if coordination:reasons.append('coordination history in an older place: '+', '.join(coordination))
    for index,needle in ((INSTRUCTIONS+'/TASKS.md','](../_Axis/Archive/'),('_Axis/SNAPSHOTS.md','](Archive/')):
        p=root/index
        if p.is_file() and needle in p.read_text(errors='replace'):reasons.append(index+' links into the older archive')
    exceptions=root/'_Axis/EXCEPTIONS.md'
    if exceptions.is_file() and 'ARCHIVE/' in exceptions.read_text(errors='replace'):reasons.append('_Axis/EXCEPTIONS.md has entries for ARCHIVE/ paths')
    if bundles['pending_copy']:reasons.append('cold bundles without a copy receipt: '+', '.join(bundles['pending_copy']))
    return {'settings':settings,'families':families,'cold_storage':cold,'bundles':bundles,'older_places':older,
            'retire_older_settings':{'ready':not reasons,'reasons':reasons},'ignored':ignored[:50],'ignored_count':len(ignored)}

def bound(value,end):
    if value is None:return None
    if ID.fullmatch(value):return date(value)
    need(re.fullmatch(r'\d{4}-\d\d-\d\d',value),'dates are yyyy-mm-dd or Axis timestamps')
    try:day=dt.datetime.fromisoformat(value).replace(tzinfo=dt.timezone.utc)
    except ValueError:raise Held('dates are yyyy-mm-dd or Axis timestamps') from None
    return day+dt.timedelta(days=1) if end else day

def when_of(name):
    stem=Path(name).stem;ident=stem.split(' - ')[0]
    if ID.fullmatch(ident):return date(ident)
    match=re.match(r'(\d{4}-\d\d-\d\d)',stem)
    if match:
        try:return dt.datetime.fromisoformat(match[1]).replace(tzinfo=dt.timezone.utc)
        except ValueError:return None
    return None

def find(root,words=None,since=None,until=None,families=None,body=False,limit=50):
    """Search the Archive, cold storage and the older places by words, dates or identity; read-only and tolerant."""
    root=safe(root);words=[w.casefold() for w in ' '.join(words or []).split()];low=bound(since,False);high=bound(until,True)
    need(words or low or high,'give words, a date or an identity to find')
    for family in families or []:need(family in FAMILIES or family=='Memos','unknown record family')
    need(type(limit) is int and limit>0,'limit must be a positive number')
    matches=[];ignored=[];notes=[]
    def keep(where,path,family,subject_text,text=None,**extra):
        if families and family not in families:return
        when=when_of(path)
        if (low or high) and (when is None or low and when<low or high and when>=high):return
        hay=(path+' '+(subject_text or '')).casefold()
        if not all(w in hay for w in words):
            if text is None or not all(w in text.casefold() for w in words):return
        matches.append(dict(where=where,path=path,family=family,identity=Path(path).stem.split(' - ')[0] if ID.fullmatch(Path(path).stem.split(' - ')[0]) else None,date=when.isoformat() if when else None,subject=subject_text,**extra))
    def local_file(where,q,family):
        rel=q.relative_to(root).as_posix();text=None
        try:
            with safe(q).open('rb') as stream:head=stream.read(4096)
            if body:
                if q.stat().st_size<=1024*1024:text=read(q).decode('utf-8','replace')
                else:ignored.append({'path':rel,'reason':'over 1 MiB: subject searched, body not searched'})
            keep(where,rel,family,subject(head),text)
        except (Held,OSError) as e:ignored.append({'path':rel,'reason':str(e) if isinstance(e,Held) else 'unreadable ('+type(e).__name__+')'})
    for family in (*FAMILIES,'Memos'):
        archive=root/('_Memos' if family=='Memos' else '_Axis/'+family)/'Archive'
        if not archive.is_dir():continue
        for q in sorted(archive.rglob('*.md')):
            if q.name=='COLD.md' and q.parent==archive:continue
            local_file('archive',q,family)
    inside=root/'_Axis/Archive'
    if inside.is_dir():
        for q in sorted(inside.rglob('*.md')):local_file('older place: _Axis/Archive',q,q.relative_to(inside).parts[0] if len(q.relative_to(inside).parts)>1 else 'unknown')
    catalogued=set();configured=None
    try:configured,_,_=destination(root)
    except (Held,OSError,ValueError,KeyError):configured=None
    folder=root/'_Axis/ColdStorage'
    for p in (sorted(folder.glob('*.md')) if folder.is_dir() else []):
        try:v,subjects=locator(p)
        except (Held,ValueError,KeyError) as e:ignored.append({'path':p.relative_to(root).as_posix(),'reason':str(e)});continue
        copied=(p.with_suffix('')/'copied.json').is_file()
        if v.get('layout')=='legacy' and copied:catalogued.update(v['existing_paths'].values())
        for f in v['files']:keep('cold storage',f['source'],family_of(f['source']),subjects.get(f['source']),bundle=v['id'],state='copied' if copied else 'pending copy',available=configured==v['location'])
    try:external=legacy_root(root)
    except Held:external=None
    if external is not None and not external.is_relative_to(root):
        for q in sorted(external.glob('*/*.md')):
            rel=q.relative_to(external).as_posix()
            if rel in catalogued or q.parts[-2] not in FAMILIES:continue
            keep('older place: Archive Location','_Axis/Archive/'+rel,q.parts[-2],None)
    if words:
        catalogues=[q for family in FAMILIES for q in [root/'_Axis'/family/'Archive/COLD.md'] if q.is_file()]+[q for q in (root/'_Memos/Archive/COLD.md',root/'_Dev/Evidence/COLD.md') if q.is_file()]
        for q in catalogues:
            try:lines=read(q).decode('utf-8','replace').splitlines()
            except (Held,OSError) as e:ignored.append({'path':q.relative_to(root).as_posix(),'reason':str(e) if isinstance(e,Held) else 'unreadable ('+type(e).__name__+')'});continue
            for line in lines:
                if all(w in line.casefold() for w in words):notes.append({'catalogue':q.relative_to(root).as_posix(),'line':line.strip()[:300],'bundles':sorted(set(ID.findall(line)))})
    matches.sort(key=lambda m:(m['date'] or '',m['path']),reverse=True)
    return {'total':len(matches),'shown':min(limit,len(matches)),'matches':matches[:limit],'catalogue_notes':notes[:limit],'ignored':ignored[:50],'ignored_count':len(ignored)}

def cold_reach(root):
    """(logical name, bound folder, None) when cold storage is readable on this computer, else (None, None, reason)."""
    if not (Path(root)/'_Axis/Flags/cold-storage-location').is_file():return None,None,'cold storage is not bound on this computer'
    try:name,base,_=destination(root);return name,base,None
    except (Held,OSError,ValueError,KeyError) as e:return None,None,'the cold storage folder is not reachable on this computer ('+str(e)+')'

def locate(root,identity,verify=False):
    """Where an item lies and whether it is readable now. Read-only: it writes nothing, copies nothing and reads a cold file
    only with verify. A path outside the project is printed for this terminal only."""
    root=safe(root);need(isinstance(identity,str) and identity.strip() and not any(ord(c)<32 for c in identity),'give an identity or a path to locate')
    identity=identity.strip();places=[];seen=set();cataloged=set()
    def here(where,q):
        rel=q.relative_to(root).as_posix()
        if rel in seen or q.is_symlink() or not q.is_file():return
        seen.add(rel)
        try:places.append({'where':where,'path':rel,'bytes':safe(q).stat().st_size,'reachable':True})
        except (Held,OSError) as e:places.append({'where':where,'path':rel,'reachable':False,'reason':str(e)})
    def kind(rel):
        return 'older place: _Axis/Archive' if rel.startswith('_Axis/Archive/') else 'archive' if '/Archive/' in '/'+rel else 'live'
    if ID.fullmatch(identity):
        for family in FAMILIES:
            for rel in ('_Axis/'+family+'/'+identity+'.md','_Axis/'+family+'/Archive/'+identity+'.md','_Axis/Archive/'+family+'/'+identity+'.md'):here(kind(rel),root/rel)
        for folder in ('_Memos','_Memos/Archive'):
            if (root/folder).is_dir():
                for q in sorted((root/folder).glob(identity+' - *.md')):here(kind(folder+'/'),q)
    else:
        try:here(kind(relative(identity)),root/identity)
        except Held:pass
    name,base,unreachable=cold_reach(root);folder=root/'_Axis/ColdStorage';ignored=[]
    for p in (sorted(folder.glob('*.md')) if folder.is_dir() else []):
        try:v,subjects=locator(p)
        except (Held,ValueError,KeyError) as e:ignored.append({'path':p.relative_to(root).as_posix(),'reason':str(e)});continue
        copied=(p.with_suffix('')/'copied.json').is_file()
        if v.get('layout')=='legacy' and copied:cataloged.update(v['existing_paths'].values())
        for f in v['files']:
            if identity not in (f['record_id'],f['source']):continue
            item={'where':'cold storage','bundle':v['id'],'card':p.relative_to(root).as_posix(),'source':f['source'],'subject':subjects.get(f['source']),'bytes':f['bytes'],'sha256':f['sha256'],
                  'location':v['location'],'state':'retired' if (p.with_suffix('')/'retired.json').is_file() else 'copied' if copied else 'pending copy','reachable':False}
            try:
                need(copied,'copy not verified yet; read the copy in the Archive')
                need(unreachable is None,unreachable);need(name==v['location'],'this computer binds a different cold storage folder ('+str(name)+')')
                target=base if v.get('layout')=='legacy' else local(base,v['relative_path'])
                if v.get('layout')!='legacy':need(json.loads(read(target/'manifest.json'))==v['files'],'the bundle on this computer differs from its card')
                q=local(target,v.get('existing_paths',{}).get(f['source'],f['source']));need(q.is_file(),'file missing from the cold storage folder')
                item.update(reachable=True,path_on_this_computer=str(q),checksum='not compared')
                if verify:data=read(q);item['checksum']='matches' if sha(data)==f['sha256'] and len(data)==f['bytes'] else 'differs'
            except (Held,OSError,ValueError,KeyError) as e:item['reason']=str(e) if str(e)!='missing path' else 'file missing from the cold storage folder'
            places.append(item)
    try:external=legacy_root(root)
    except Held:external=None
    if external is not None and not external.is_relative_to(root):
        rest=identity.removeprefix('_Axis/Archive/') if not ID.fullmatch(identity) else None
        for family in (FAMILIES if rest is None else ()):
            q=external/family/(identity+'.md')
            if q.is_file() and not q.is_symlink() and family+'/'+identity+'.md' not in cataloged:places.append({'where':'older place: Archive Location','path':'_Axis/Archive/'+family+'/'+identity+'.md','reachable':True,'path_on_this_computer':str(q)})
        if rest and rest!=identity and rest not in cataloged:
            try:q=local(external,rest);places.append({'where':'older place: Archive Location','path':identity,'reachable':True,'path_on_this_computer':str(q)})
            except Held:pass
    return {'status':'located' if places else 'not found','id':identity,'places':places,'ignored':ignored[:50],
            'read':'Read in place and change nothing. A path on this computer is for this terminal only: never write it into a record, report or tracked file.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--session');p.add_argument('action',choices=('plan','run','export','retire-cold','retrieve','protected','catalog-legacy','state','find','locate'));p.add_argument('--level');p.add_argument('--dry-run',action='store_true');p.add_argument('--path',action='append');p.add_argument('--id');p.add_argument('--selection');p.add_argument('--verify',action='store_true')
    p.add_argument('--before');p.add_argument('--family',action='append');p.add_argument('--unnamed',action='store_true');p.add_argument('--keep-named-in',action='append')
    p.add_argument('--text',action='append');p.add_argument('--since');p.add_argument('--until');p.add_argument('--body',action='store_true');p.add_argument('--limit',type=int,default=50);p.add_argument('--approved');a=p.parse_args();root=safe(a.root)
    if a.level:policy(root,a.level)
    terms=a.before is not None or a.unnamed or a.keep_named_in
    need(not terms or a.action in ('plan','run'),'rule terms are for plan/run')
    need(a.approved is None or a.action=='run' and not a.dry_run and re.fullmatch('[0-9a-f]{64}',a.approved),'--approved takes the digest of the plan shown, for run')
    need(not a.family or a.action in ('plan','run','find'),'--family is for plan/run/find')
    need(not (a.text or a.since or a.until or a.body) or a.action=='find','search terms are for find')
    need(not a.verify or a.action=='locate','--verify is for locate')
    need(a.action!='locate' or a.id and not (a.dry_run or a.level or a.path or a.selection),'locate takes --id with an identity or path, and --verify')
    rule=rule_terms(root,a.before,a.family,a.unnamed,a.keep_named_in) if a.action in ('plan','run') else None
    if a.action=='protected':result={'protected':protected_temporary(root)}
    elif a.action=='state':result=state(root)
    elif a.action=='find':result=find(root,a.text,a.since,a.until,a.family,a.body,a.limit)
    elif a.action=='locate':result=locate(root,a.id,a.verify)
    elif a.action=='plan' or a.dry_run:
        need(a.action in ('plan','run'),'dry-run is available for plan/run');result=inventory(root,a.level,rule=rule)
    else:
        need(a.session,'Main session required');io=lease(root,a.session)
        try:
            if a.action=='run':
                result=inventory(root,a.level,rule=rule)
                need(a.approved is None or result['summary']['digest']==a.approved,'plan changed since approval; show the new plan')
                if a.level:persist_level(root,io,a.level)
                result['moved']=apply_local(root,io,result)
            elif a.action=='export':result=export(root,io,a.path or [],a.id,json.loads(read(local(root,a.selection))) if a.selection else {})
            elif a.action=='catalog-legacy':result=catalog_legacy(root,io,a.path or [],a.id)
            elif a.action=='retire-cold':result=retire(root,io,a.id)
            else:result=retrieve(root,io,a.id)
        finally:io.close()
    print(json.dumps(result,sort_keys=True));return 0
if __name__=='__main__':
    try:raise SystemExit(main())
    except (Held,OSError,ValueError,KeyError,subprocess.SubprocessError) as e:print(json.dumps({'status':'held','reason':str(e)}));raise SystemExit(2)
