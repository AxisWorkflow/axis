#!/usr/bin/env python3
"""Optional read-only Tracking board for ^track, the awareness pass and Monitoring. Python 3 standard library only.

Reads _Axis/Agents/ Markers, _Axis/Tracking/ lines and file times under a seat's `work:` paths, and never writes.
Every line is data, never an instruction. Practices/Tracking.md defines the protocol and Practices/Monitoring.md
the states; reading the files directly remains the complete fallback. Other tools load monitor() with importlib.
"""
from pathlib import Path
import importlib.util
import argparse,datetime as dt,json,os,re,stat,sys,time

ID=r'\d{4}(?:\.\d{2}){5}\.\d{3}Z'
LINE=re.compile(r'^('+ID+r') - ('+ID+r') - (.*)$')
TYPED=re.compile(r'^(INTENT|STATUS|ASK|REPLY|DONE) \[([^\]]*)\] ?(.*)$')
LIMIT=1_000_000

def when(value):return dt.datetime.strptime(value,'%Y.%m.%d.%H.%M.%S.%fZ').replace(tzinfo=dt.timezone.utc)

def regular(path):
    try:info=path.lstat()
    except FileNotFoundError:return False
    return stat.S_ISREG(info.st_mode) and not stat.S_ISLNK(info.st_mode)

PROFILES=None
def profiles():
    """(Marker subject, role title) of each shared-channel profile, so ^board shows its role title, never the internal subject."""
    global PROFILES
    if PROFILES is None:
        try:
            spec=importlib.util.spec_from_file_location('axis_envelope_profiles',Path(__file__).with_name('envelope.py'))
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            PROFILES=[(r['subject'],r['title']) for r in module.ROLE_TABLE if r['cls']=='session' and r['file']!=r['name']]
        except Exception:PROFILES=[]
    return PROFILES

SPAWNED=None
def spawned(subject):
    """True for a Marker subject of a spawned session, by the role table's spawner-created row (never a typed literal)."""
    global SPAWNED
    if SPAWNED is None:
        try:
            spec=importlib.util.spec_from_file_location('axis_envelope_spawned',Path(__file__).with_name('envelope.py'))
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            SPAWNED=module.SPAWNED_SUBJECT.rstrip()
        except Exception:SPAWNED=''
    return bool(SPAWNED) and subject.startswith(SPAWNED)

def role_of(subject):
    return 'Main' if subject=='Main: session' else next((t for s,t in profiles() if subject.startswith(s)),None) or (subject.split(':',1)[0] if ':' in subject else 'unknown')

def markers(root,now=None):
    out={};now=time.time() if now is None else now;folder=root/'_Axis/Agents'
    if not folder.is_dir():return out
    for path in sorted(folder.glob('*.md')):
        if not re.fullmatch(ID,path.stem) or not regular(path):continue
        subject=(path.read_text(errors='replace').splitlines() or [''])[0].strip()
        state='stopped' if (folder/(path.stem+'.kill')).exists() else 'stale' if now-path.stat().st_mtime>=3600 else 'live'
        out[path.stem]={'session':path.stem,'subject':subject,'role':role_of(subject),'state':state}
    return out

def lines(root):
    out=[];folder=root/'_Axis/Tracking'
    if not folder.is_dir():return out
    for path in sorted(folder.glob('*.md')):
        if not re.fullmatch(ID,path.stem) or not regular(path) or path.stat().st_size>LIMIT:continue
        for raw in path.read_text(errors='replace').splitlines():
            m=LINE.match(raw.strip())
            if not m or m.group(2)!=path.stem:continue
            entry={'id':m.group(1)+' '+m.group(2),'time':m.group(1),'session':m.group(2),'type':'NOTE','scope':'','text':m.group(3)}
            t=TYPED.match(m.group(3))
            if t:entry.update(type=t.group(1),scope=t.group(2).strip(),text=t.group(3).strip())
            out.append(entry)
    out.sort(key=lambda e:(e['time'],e['session']))
    return out

def board(root,since=None,me=None,recent=10,now=None):
    agents=markers(root,now);entries=lines(root)
    now=dt.datetime.now(dt.timezone.utc) if now is None else dt.datetime.fromtimestamp(now,dt.timezone.utc)
    intents={};status={};asks={};done=[]
    for e in entries:
        key=(e['session'],e['scope'])
        if e['type']=='INTENT':intents[key]=e
        elif e['type']=='STATUS':
            status[e['session']]=e
            if e['text'].lower().startswith('stopped'):intents.pop(key,None)
        elif e['type']=='DONE':intents.pop(key,None);done.append(e)
        elif e['type']=='ASK':asks[e['id']]=e
        elif e['type']=='REPLY' and e['scope'].startswith('re:'):asks.pop(e['scope'][3:].strip(),None)
    def state(session):return agents.get(session,{}).get('state','no-marker')
    report={'agents':[],'open_asks':[],'overlaps':[],'recent_done':[{k:e[k] for k in ('id','scope','text')} for e in done[-recent:]]}
    for session in sorted(set(agents)|{s for s,_ in intents}):
        report['agents'].append({**agents.get(session,{'session':session,'subject':'','role':'unknown','state':'no-marker'}),
            'open_intents':[{'id':e['id'],'scope':e['scope'],'text':e['text']} for (s,_),e in sorted(intents.items(),key=lambda kv:kv[1]['time']) if s==session],
            'latest_status':({k:status[session][k] for k in ('id','scope','text')} if session in status else None)})
    for e in asks.values():
        target=e['scope'][3:].strip() if e['scope'].startswith('to:') else e['scope']
        report['open_asks'].append({'id':e['id'],'from':e['session'],'to':target,'text':e['text'],'age_minutes':int((now-when(e['time'])).total_seconds()//60),'orphan':state(e['session'])!='live'})
    owners={}
    for (session,scope),e in intents.items():
        if state(session)!='live':continue
        for item in {i.strip() for i in scope.split(',') if i.strip()}:owners.setdefault(item,set()).add(session)
    report['overlaps']=[{'scope':item,'sessions':sorted(s)} for item,s in sorted(owners.items()) if len(s)>1]
    if since:
        when(since);report['new_lines']=[e for e in entries if e['time']>since]
    if me:
        role=agents.get(me,{}).get('role')
        report['for']={'session':me,'open_asks':[a for a in report['open_asks'] if a['from']!=me and a['to'] in (me,role,'any')],
            'overlaps':[o for o in report['overlaps'] if me in o['sessions']]}
    try:
        spec=importlib.util.spec_from_file_location('coordination_view',Path(__file__).with_name('coordination-view.py'))
        helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        report['coordination']=helper.summary(root)
    except (OSError,ValueError,ImportError):
        report['coordination']={'verification':'unavailable'}
    return report

# --- Monitoring (Practices/Monitoring.md): states of the seats a spawner started, from records alone ---

REGISTER=('spawned-by','label','team','work','forecast-until','bound','quiet-minutes','tracking','continues')
QUIET=30            # minutes without a sign of life before quiet, unless `quiet-minutes:` says otherwise
STARTING=10         # minutes after the spawn: starting, then quiet without an INTENT
ANSWER=15           # minutes for an answer to an ASK or a status request
WAIT_GRACE=10       # minutes after a declared `waiting until` time
GAP=300             # seconds between the caller's passes that make quiet seats unknown
ASK_DAYS=7          # older ASKs are no longer open
ORPHAN_HOURS=24     # an ASK whose author has no Marker is an orphan unless a tombstone is younger than this
SCAN=2000           # work-folder entries read per seat
MAX_WORK=5
MAX_CLAIMS=20       # claimed paths read per other seat when a stopped seat's work path changed
WAITING=re.compile(r'^waiting until ('+ID+r')(?:\s|$)')
REISSUED=re.compile(r'^re-issued as ('+ID+r')(?:\s|$)')
EXTENDED=re.compile(r'^('+ID+r') until ('+ID+r')(?:\s|$)')  # the spawner's `STATUS [bound] {seat} until {time}` (agent-monitor.py --extend)
INTERIM=re.compile(r'^interim\b',re.I)  # a DONE whose text starts with "interim" hands work back, it does not finish
ENDED_STATES=('stopped','ended','finished')

def epoch(value):
    try:return when(value).timestamp()
    except (TypeError,ValueError):return None

def stamp(value):
    if value is None:return None
    ms=int(round(value*1000));return dt.datetime.fromtimestamp(ms//1000,dt.timezone.utc).strftime('%Y.%m.%d.%H.%M.%S.')+'%03dZ'%(ms%1000)

def register(text):
    out={}
    for raw in text.splitlines()[1:]:
        key,sep,value=raw.partition(':')
        key=key.strip().lower()
        if sep and key in REGISTER and key not in out:out[key]=value.strip()
    return out

def relative(item):
    """A project path as posix text without a trailing slash, or None for an absolute path, `..` or nothing."""
    item=item.strip().rstrip('/')
    if not item or Path(item).is_absolute() or '..' in Path(item).parts:return None
    return Path(item).as_posix()

def work_paths(value):
    """The at most five paths of a `work:` line."""
    return [p for p in (relative(i) for i in (value or '').split(',')[:MAX_WORK]) if p]

def claim_paths(text):
    """The project paths an INTENT scope or a `STATUS [claims]` line names: words with a slash, quotes and brackets dropped."""
    out=[]
    for word in re.split(r'[\s,;]+',text or ''):
        word=word.strip('`\'"()[]{}<>:')
        if '/' in word and '://' not in word:
            p=relative(word)
            if p and p!='.' and p not in out:out.append(p)
    return out

def tracking_files(root):
    """Per session: its own lines in file order (never re-sorted by time) and the file's modification time."""
    out={};skipped=[];folder=root/'_Axis/Tracking'
    if not folder.is_dir():return out,skipped
    for path in sorted(folder.iterdir()):
        if path.suffix!='.md' or not re.fullmatch(ID,path.stem) or not regular(path) or path.stat().st_size>LIMIT:
            if not path.name.startswith('.'):skipped.append('_Axis/Tracking/'+path.name)
            continue
        own=[]
        for raw in path.read_text(errors='replace').splitlines():
            m=LINE.match(raw.strip())
            if not m or m.group(2)!=path.stem:continue
            entry={'id':m.group(1)+' '+m.group(2),'time':m.group(1),'epoch':epoch(m.group(1)),'session':m.group(2),'type':'NOTE','scope':'','text':m.group(3)}
            t=TYPED.match(m.group(3))
            if t:entry.update(type=t.group(1),scope=t.group(2).strip(),text=t.group(3).strip())
            if entry['epoch'] is not None:own.append(entry)
        out[path.stem]={'lines':own,'mtime':path.stat().st_mtime}
    return out,skipped

def scan_work(root,value,now,held=()):
    """Newest modification time under at most five `work:` paths, reading at most SCAN entries; never follows links. A change
    under a path of `held` ((project path, since, until) triples: the paths another seat of the same spawner holds, until
    None while it runs) made after `since` and not after `until` is that seat's and is not counted; so is the own time of
    a folder that holds such a path deeper down, which that seat's writes change."""
    notes=[];newest=None;where=None;count=0
    paths=[p.strip() for p in (value or '').split(',') if p.strip()]
    if len(paths)>MAX_WORK:notes.append('work: more than five paths, extra ignored');paths=paths[:MAX_WORK]
    base=root.resolve()
    for item in paths:
        rel=Path(item)
        if rel.is_absolute() or '..' in rel.parts:notes.append('work path refused: '+item);continue
        target=root/rel
        try:info=target.lstat()
        except OSError:notes.append('work path missing: '+item);continue
        if stat.S_ISLNK(info.st_mode):notes.append('work path is a link, skipped: '+item);continue
        stack=[(target,info)]
        while stack:
            path,info=stack.pop();count+=1
            if count>SCAN:return None,None,False,notes+['activity not checked (over %d entries)'%SCAN]
            moment=min(info.st_mtime,now)
            if held:
                rel_path=path.relative_to(root).as_posix() if path.is_relative_to(root) else ''
                folder=stat.S_ISDIR(info.st_mode)
                if any((rel_path==h or rel_path.startswith(h+'/') or (folder and h.startswith(rel_path+'/'))) and moment>since and (until is None or moment<=until)
                       for h,since,until in held):moment=None
            if moment is not None and (newest is None or moment>newest):newest,where=moment,path
            if stat.S_ISDIR(info.st_mode):
                try:
                    with os.scandir(path) as it:
                        for entry in it:
                            if entry.name=='.DS_Store':continue
                            try:stack.append((Path(entry.path),entry.stat(follow_symlinks=False)))
                            except OSError:continue
                except OSError:notes.append('work path unreadable: '+item)
    rel=None
    if where is not None:
        try:rel=str(where.resolve().relative_to(base))
        except ValueError:rel=str(where)
    return newest,rel,True,notes

class Context:
    """One read of the records, shared by every view of a pass."""
    def __init__(self,root,now=None,last_pass=None):
        self.root=Path(root).absolute();self.now=time.time() if now is None else float(now);self.last_pass=last_pass
        folder=self.root/'_Axis/Agents';self.seats={};self.raw=[];self.kills={};self.skipped=[]
        if folder.is_dir():
            for path in sorted(folder.iterdir()):
                name=path.name
                if name.startswith('.'):continue
                if name.endswith('.kill') and re.fullmatch(ID,name[:-5]):
                    try:self.kills[name[:-5]]=path.lstat().st_mtime
                    except OSError:pass
                    continue
                if path.suffix!='.md':self.skipped.append('_Axis/Agents/'+name);continue
                try:info=path.lstat()
                except OSError:continue
                if not stat.S_ISREG(info.st_mode) or info.st_size>LIMIT:self.skipped.append('_Axis/Agents/'+name);continue
                text=path.read_text(errors='replace');subject=(text.splitlines() or [''])[0].strip();reg=register(text)
                self.raw.append((path.stem,subject,reg))
                if not re.fullmatch(ID,path.stem):self.skipped.append('_Axis/Agents/'+name);continue
                self.seats[path.stem]={'subject':subject,'role':role_of(subject),'register':reg,'mtime':info.st_mtime}
        self.tracking,skipped=tracking_files(self.root);self.skipped+=skipped
        mains=[(s['mtime'],sid) for sid,s in self.seats.items() if s['subject']=='Main: session' and sid not in self.kills]
        self.main=max(mains)[1] if mains else None
        self.spawns={};self.returns={};self.spawn_tokens=[];self.extensions={}
        for session,data in self.tracking.items():
            for e in data['lines']:
                if e['type']!='STATUS':continue
                scope,text=e['scope'],e['text']
                # A line written after a work scope (`STATUS [{scope}] [return] ...`, as the Tracking helper writes it
                # when given one) counts as well, as turn.py's stop check reads `[started]` lines.
                lead=re.match(r'\[(spawn|return|bound)\] (.*)$',text) if scope not in ('spawn','return','bound') else None
                if lead:scope,text=lead.group(1),lead.group(2)
                if scope not in ('spawn','return','bound'):continue
                words=text.split()
                if not words:continue
                if scope=='bound':
                    # A later line of the same writer replaces an earlier one; delegate() takes only the seat's spawner's.
                    m=EXTENDED.match(' '.join(words))
                    if m and epoch(m.group(2)) is not None:self.extensions.setdefault(m.group(1),{})[session]=(epoch(m.group(2)),m.group(2))
                    continue
                if scope=='spawn':
                    self.spawn_tokens.append((session,words[0]))
                    if not re.fullmatch(ID,words[0]) or words[0] in self.spawns:continue
                    label=words[1] if len(words)>1 and words[1]!='bound' else None
                    bound=words[words.index('bound')+1] if 'bound' in words[:-1] else None
                    self.spawns[words[0]]={'spawner':session,'label':label,'bound':epoch(bound),'epoch':e['epoch']}
                elif re.fullmatch(ID,words[0]):
                    rest=' '.join(words[1:]);kind=(words[1] if len(words)>1 else '').lower()
                    m=REISSUED.match(rest)
                    self.returns[words[0]]={'spawner':session,'kind':'re-issued' if m else kind,'new':m.group(1) if m else None,'epoch':e['epoch']}
        self.retired={}
        for sid,s in self.seats.items():
            old=s['register'].get('continues','')
            if re.fullmatch(ID,old):self.retired[old]=(sid,epoch(sid))
        for old,r in self.returns.items():
            if r['new']:
                at=min(x for x in (r['epoch'],epoch(r['new'])) if x is not None)
                self.retired[old]=(r['new'],min(at,self.retired.get(old,(None,at))[1]))
        self.asks,self.redundant=self.questions()
        self.open=[a for a in self.asks.values() if not a['closed'] and self.now-a['epoch']<ASK_DAYS*86400]
        self.delegates=self.build()

    def orphan(self,sid):
        """True when `sid` has no Marker and no tombstone younger than ORPHAN_HOURS (Practices/Tracking.md, Typed Statements)."""
        if sid in self.seats:return False
        kill=self.kills.get(sid)
        return kill is None or self.now-kill>ORPHAN_HOURS*3600

    def heirs(self,sid):
        """(work path, since, None) for each live seat that continues `sid` (its `continues:` line or the spawner's re-issue
        line): its Marker present, no tombstone. Changes under those paths after the heir's Session ID time are the heir's."""
        out=[];names={s for s,x in self.seats.items() if x['register'].get('continues')==sid}
        if sid in self.retired:names.add(self.retired[sid][0])
        for heir in sorted(names):
            if heir not in self.seats or heir in self.kills or epoch(heir) is None:continue
            out+=[(p,epoch(heir),None) for p in work_paths(self.seats[heir]['register'].get('work'))]
        return out

    def holders(self,sid,spawner):
        """(path, since, until) that another seat of the same spawner holds while `sid` is stopped: its heirs (above), and
        each other seat of `spawner` that is live (Marker present, no tombstone, no return line; until None) or was closed by
        a return line other than `stopped` or a re-issue (until that line). It holds its `work:` paths from its Session ID
        time and the paths its own INTENT scopes and `STATUS [claims]` lines name from each line's time. A stopped,
        re-issued or ended seat holds nothing."""
        out=self.heirs(sid);seats=dict(self.spawner_of)
        for other,r in self.returns.items():seats.setdefault(other,r['spawner'])  # a returned seat's Marker is gone
        for other,sp in sorted(seats.items()):
            start=epoch(other)
            if other==sid or sp!=spawner or other in self.kills or start is None:continue
            r=self.returns.get(other);until=None
            if r:
                if r['kind']=='stopped' or r['new'] or r['epoch'] is None:continue
                until=r['epoch']
            elif other not in self.seats:continue
            reg=self.seats.get(other,{}).get('register',{})
            out+=[(p,start,until) for p in work_paths(reg.get('work'))]
            claims=[]
            for e in self.tracking.get(other,{'lines':[]})['lines']:
                if until is not None and e['epoch']>until:continue
                if e['type']=='INTENT':claims+=[(p,e['epoch']) for p in claim_paths(e['scope'])]
                elif e['type']=='STATUS' and e['scope']=='claims':claims+=[(p,e['epoch']) for p in claim_paths(e['text'])]
            out+=[(p,since,until) for p,since in claims[:MAX_CLAIMS]]
        return out

    def spawner_role(self,sid):
        return self.seats[sid]['role'] if sid in self.seats else None

    def questions(self):
        asks={};replies={}
        for session,data in self.tracking.items():
            for e in data['lines']:
                if e['type']=='ASK':asks[e['id']]=e
                elif e['type']=='REPLY' and e['scope'].startswith('re:'):replies.setdefault(e['scope'][3:].strip(),[]).append(e)
        redundant=[]
        for ask_id,found in replies.items():
            found.sort(key=lambda e:(e['epoch'],e['session']));ask=asks.get(ask_id)
            if ask is None:continue
            ask['closed']=True
            withdrawn=found[0]['session']==ask['session'];to_any=ask['scope']=='to:any'
            for e in found[1:]:
                if to_any or withdrawn:
                    redundant.append({'kind':'redundant-reply','time':e['time'],'from':e['session'],'ask':ask_id,'ask_from':ask['session'],
                        'text':'REPLY to a %s ASK'%('withdrawn' if withdrawn else 'to:any, already answered,')})
        for ask in asks.values():
            ask.setdefault('closed',False);ask['to']=ask['scope'][3:].strip() if ask['scope'].startswith('to:') else ask['scope']
        return asks,redundant

    def build(self):
        names={}
        for sid,s in self.seats.items():
            reg=s['register']
            if reg.get('spawned-by'):names[sid]=(reg['spawned-by'],False)
            elif spawned(s['subject']):names[sid]=(self.spawns[sid]['spawner'] if sid in self.spawns else self.main,True)
        for sid,sp in self.spawns.items():
            r=self.returns.get(sid)
            if sid not in names and (r is None or r['kind']=='stopped'):names[sid]=(sp['spawner'],sid in self.seats)
        out={};self.spawner_of={sid:spawner for sid,(spawner,_) in names.items()}
        for sid,(spawner,missing) in names.items():out[sid]=self.delegate(sid,spawner,missing)
        for a in self.open:
            target=out.get(a['to'])
            if target and target['state'] in ENDED_STATES and a['session'] in out and 'undeliverable' not in out[a['session']]['flags']:
                out[a['session']]['flags'].append('undeliverable')
        for sid,d in out.items():d['flags'].sort(key=FLAGS.index)
        return out

    def delegate(self,sid,spawner,missing):
        now=self.now;seat=self.seats.get(sid);reg=seat['register'] if seat else {};spawn=self.spawns.get(sid,{});ret=self.returns.get(sid)
        flags=['register-missing'] if missing else [];evidence=[]
        label=reg.get('label') or spawn.get('label')
        quiet=QUIET;declared=False
        if reg.get('quiet-minutes'):
            try:
                quiet=int(reg['quiet-minutes']);declared=quiet>0
                if not declared:raise ValueError
            except ValueError:quiet=QUIET;evidence.append('quiet-minutes unreadable, default used')
        bound=epoch(reg.get('bound')) if reg.get('bound') else spawn.get('bound')
        extended=self.extensions.get(sid,{}).get(spawner)
        if extended:bound=extended[0];evidence.append('bound extended by its spawner to '+extended[1])
        forecast=epoch(reg.get('forecast-until')) if reg.get('forecast-until') else None
        spawned=spawn.get('epoch') or epoch(sid)
        retired=self.retired.get(sid)
        # Own lines; lines written after this identity was replaced are nobody's sign of life.
        data=self.tracking.get(sid,{'lines':[],'mtime':None})
        own=data['lines']
        if retired:
            late=[e for e in own if e['epoch']>retired[1]]
            if late:flags.append('retired-identity');evidence.append('%d line(s) after re-issue as %s'%(len(late),retired[0]))
            own=[e for e in own if e['epoch']<=retired[1]]
        late_old=[(old,e) for old,(new,at) in self.retired.items() if new==sid for e in self.tracking.get(old,{'lines':[]})['lines'] if e['epoch']>at]
        if late_old:
            if 'retired-identity' not in flags:flags.append('retired-identity')
            evidence.append('%d line(s) from retired identity %s'%(len(late_old),late_old[0][0]))
        signs=[]
        if own:
            seen=min(data['mtime'],now) if data['mtime'] is not None else own[-1]['epoch']
            if retired:seen=min(seen,retired[1])
            signs.append((seen,'tracking'))
        newest,where,checked,notes=scan_work(self.root,reg.get('work'),now)
        evidence+=notes
        if checked and newest is not None:signs.append((newest,'work'))
        if spawned is not None:signs.append((spawned,'spawn'))
        life=max(signs) if signs else (None,None)
        # Open INTENTs in file order: a DONE or STATUS stopped closes its scope.
        intents={};has_intent=False;has_done=False;status=None;interim=False
        for e in own:
            if e['type']=='INTENT':intents[e['scope']]=e;has_intent=True
            elif e['type']=='DONE':intents.pop(e['scope'],None);has_done=True;interim=INTERIM.match(e['text']) is not None
            elif e['type']=='STATUS' and e['scope']=='bound':continue  # its own seats' bounds, not its own status
            elif e['type']=='STATUS':
                status=e
                if e['text'].lower().startswith('stopped'):intents.pop(e['scope'],None)
        done=has_done and not intents
        wait=None
        if status:
            m=WAITING.match(status['text'])
            if m:wait=epoch(m.group(1))
        stop_at=[t for t in (self.kills.get(sid),ret['epoch'] if ret and ret['kind']=='stopped' else None) if t is not None]
        open_asks=self.open
        role=self.spawner_role(spawner)
        to_spawner=[a for a in open_asks if a['session']==sid and (a['to'] in (spawner,'any') or (role and a['to']==role))]
        to_me=[a for a in open_asks if a['to']==sid]
        def minutes(t):return max(0,int((now-t)//60))
        status_asks=[a for a in to_me if a['session']==spawner and a['text'].lower().startswith('status') and now-a['epoch']>=ANSWER*60]
        quiet_from=max(x for x in (life[0],wait) if x is not None) if life[0] is not None or wait is not None else None
        # State, first rule that applies.
        if stop_at:
            state='stopped';stopped=min(stop_at)
            evidence.append('tombstone' if sid in self.kills else 'return line: stopped')
            after,place=(newest,where) if checked else (None,None)
            held=self.holders(sid,spawner) if after is not None and after>stopped else []
            if held:after,place,checked_again,_=scan_work(self.root,reg.get('work'),now,held);after=after if checked_again else None
            if after is not None and after>stopped:flags.append('write-after-stop');evidence.append('write after stop: '+(place or '?'))
        elif ret:
            state='finished' if done else 'ended';evidence.append('return line: '+ret['kind']+('' if done else ', no DONE'))
        elif done and interim:state='waiting';evidence.append('interim DONE on disk: it waits for its spawner, not finished')
        elif done:state='finishing';evidence.append('DONE on disk')
        elif reg.get('tracking','').lower()=='none':
            if seat is None:state='ended';evidence.append('no Marker, no return')
            elif bound is not None and now>bound:state='quiet';evidence.append('observed by spawner only; past its bound')
            else:state='observed';evidence.append('observed by spawner only')
        elif seat is None and not (wait is not None and now<wait+WAIT_GRACE*60):state='ended';evidence.append('no Marker, no DONE, no tombstone')
        elif to_spawner:state='asking';evidence.append('open ASK to spawner since '+to_spawner[0]['time'])
        elif wait is not None and now<wait+WAIT_GRACE*60:state='waiting';evidence.append('waiting until '+stamp(wait))
        elif not own and now-(spawned or now)<STARTING*60:state='starting'
        elif not has_intent and now-(spawned or now)>=STARTING*60:state='quiet';evidence.append('no INTENT %d min after spawn'%minutes(spawned or now))
        elif [a for a in status_asks if not (life[0] is not None and int(life[0])>int(a['epoch']))]:
            state='silent';evidence.append('status request %s unanswered'%status_asks[0]['time'])
        elif quiet_from is not None and now-quiet_from<quiet*60:state='working'
        else:state='quiet'
        if state in ('quiet','silent') and self.last_pass is not None and now-self.last_pass>=GAP:
            evidence.append('%s held: monitor gap of %d min'%(state,max(0,int((now-self.last_pass)//60))));state='unknown'
        if state not in ENDED_STATES+('finishing',) and not (done and interim):
            if forecast is not None and now>forecast:flags.append('overdue')
            if bound is not None and now>bound:flags.append('past-bound')
        team=reg.get('team') or None
        for a in open_asks:
            if a['session']!=sid or now-a['epoch']<ANSWER*60:continue
            peer=self.seats.get(a['to'],{}).get('register',{}).get('team')
            if team and peer==team and a['to']!=sid:
                if 'peer-waiting' not in flags:flags.append('peer-waiting')
        if state not in ENDED_STATES and [a for a in to_me if now-a['epoch']>=ANSWER*60 and life[0] is not None and int(life[0])>int(a['epoch'])]:flags.append('not-reading')
        if life[0] is not None:evidence.insert(0,'last sign of life %d min ago (%s)'%(minutes(life[0]),life[1]))
        evidence.insert(1 if life[0] is not None else 0,'quiet limit %d min (%s)'%(quiet,'declared' if declared else 'default'))
        return {'id':sid,'label':label,'team':team,'spawned_by':spawner,'state':state,'flags':flags,
            'last_life':{'time':life[0],'kind':life[1]},'quiet_minutes':quiet,'quiet_declared':declared,
            'evidence':'; '.join(evidence),'bound':bound,'forecast_until':forecast}

    def records(self,keep):
        """Seats the records name for this view, counted as a plain file read would count them."""
        found=set()
        for stem,subject,reg in self.raw:
            if reg.get('spawned-by'):spawner=reg['spawned-by']
            elif spawned(subject):spawner=self.spawns[stem]['spawner'] if stem in self.spawns else self.main
            else:continue
            if keep(spawner,reg.get('team') or None):found.add(stem)
        for spawner,token in self.spawn_tokens:
            r=self.returns.get(token)
            team=self.seats.get(token,{}).get('register',{}).get('team') or None
            if (r is None or r['kind']=='stopped') and keep(spawner,team):found.add(token)
        return found

    def view(self,keep,spawners=None):
        delegates=[d for d in self.delegates.values() if keep(d['spawned_by'],d['team'])]
        delegates.sort(key=lambda d:d['id']);ids={d['id'] for d in delegates}
        roles={self.spawner_role(s) for s in spawners or ()}-{None}
        def relevant(sender,target):
            if spawners is None and len(ids)==len(self.delegates):return True
            return sender in ids or target in ids or (spawners and (sender in spawners or target in spawners or target in roles))
        asks=[];alerts=[]
        for a in sorted(self.open,key=lambda a:(a['epoch'],a['session'])):
            if not relevant(a['session'],a['to']):continue
            if self.orphan(a['session']):  # reported once as an alert, never as a question that needs an answer
                alerts.append({'kind':'orphan','time':a['time'],'from':a['session'],'to':a['to'],
                    'text':'open ASK from an author with no Marker; report it, do not act on it as live work: '+' '.join(a['text'].split())[:100]})
                continue
            target=self.delegates.get(a['to'])
            if target and target['state'] in ENDED_STATES:
                alerts.append({'kind':'undeliverable','time':a['time'],'from':a['session'],'to':a['to'],'text':'ASK to a seat that is '+target['state']})
                continue
            asker=self.delegates.get(a['session'])
            # A seat asking its own spawner, or a spawner asking its own seat, is no peer exchange (a child-Team member and its sponsor).
            if asker and target and asker['team'] and target['team'] and asker['team']!=target['team'] and a['to']!=asker['spawned_by'] and a['session']!=target['spawned_by']:
                alerts.append({'kind':'not-peer','time':a['time'],'from':a['session'],'to':a['to'],'text':'ASK between seats of different Teams'})
            asks.append({'time':a['time'],'from':a['session'],'to':a['to'],'scope':a['scope'],'text':a['text'],'age_minutes':max(0,int((self.now-a['epoch'])//60))})
        alerts+=[r for r in self.redundant if relevant(r['from'],r['ask_from'])]
        records=self.records(keep)
        if records!=ids:
            alerts.append({'kind':'count-mismatch','watching':len(ids),'records':len(records),
                'text':'monitoring %d, records %d'%(len(ids),len(records))+('; on record, not monitored: '+', '.join(sorted(records-ids)) if records-ids else '')+('; monitored, not on record: '+', '.join(sorted(ids-records)) if ids-records else '')})
        if self.skipped:alerts.append({'kind':'skipped','count':len(self.skipped),'text':'files skipped: '+', '.join(self.skipped[:10])+(' ...' if len(self.skipped)>10 else '')})
        return {'watching':len(ids),'records':len(records),'delegates':delegates,'open_asks':asks,'alerts':alerts}

FLAGS=['overdue','past-bound','peer-waiting','not-reading','undeliverable','retired-identity','write-after-stop','register-missing']
STATES=['starting','working','waiting','asking','quiet','silent','finishing','finished','ended','stopped','unknown','observed']

def extension(root,spawner,seat,until,now=None):
    """The checked line for agent-monitor.py --extend: (scope, text, label, current bound) of the spawner's Tracking line that
    gives its running seat the later bound `until` (an identifier time). Raises ValueError with the reason otherwise."""
    ctx=Context(root,now);d=ctx.delegates.get(seat);target=epoch(until)
    if d is None or d['spawned_by']!=spawner:raise ValueError(f'{seat} is not a seat of {spawner}')
    if d['state'] in ENDED_STATES+('finishing',):raise ValueError(f"{seat} is {d['state']}; only a running seat gets a later bound")
    if target is None or target<=ctx.now:raise ValueError('the new bound is not in the future')
    if d['bound'] is not None and target<=d['bound']:raise ValueError('the new bound is not later than the current one ('+stamp(d['bound'])+')')
    return 'bound',seat+' until '+until,d['label'],d['bound']

def monitor(root,spawner=None,team=None,now=None,last_pass=None):
    """States, flags and open questions of the seats `spawner` started (all seats when None), optionally of one Team."""
    ctx=Context(root,now,last_pass)
    return ctx.view(lambda s,t:(spawner is None or s==spawner) and (team is None or t==team),None if spawner is None else {spawner})

def tree(root,spawner=None,team=None,now=None,last_pass=None):
    """(monitor dict, nested nodes) for the seats under `spawner`, or under every spawner; a seat's children are the seats it spawned."""
    ctx=Context(root,now,last_pass);inteam=lambda t:team is None or t==team
    children={}
    for d in sorted(ctx.delegates.values(),key=lambda d:d['id']):
        if inteam(d['team']):children.setdefault(d['spawned_by'],[]).append(d)
    def node(sid,d,seen):
        kids=[] if sid in seen else [node(c['id'],c,seen|{sid}) for c in children.get(sid,[])]
        return {'id':sid,'label':d['label'] if d else None,'state':d['state'] if d else None,'children':kids}
    if spawner is not None:tops=[spawner]
    else:tops=sorted((s for s in children if s not in ctx.delegates or not inteam(ctx.delegates[s]['team'])),key=lambda s:(s is None,s or ''))
    nodes=[node(s,ctx.delegates.get(s) if spawner is not None else None,frozenset()) for s in tops]
    under=set()
    def collect(n):
        for c in n['children']:under.add(c['id']);collect(c)
    for n in nodes:collect(n)
    spawners=set(tops)|under
    return ctx.view(lambda s,t:s in spawners and inteam(t),spawners),nodes

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--since');p.add_argument('--for',dest='me');p.add_argument('--recent',type=int,default=10)
    p.add_argument('--spawner');p.add_argument('--team');p.add_argument('--tree',action='store_true');p.add_argument('--now')
    a=p.parse_args()
    try:
        root=Path(a.root).absolute()
        if not (root/'_Axis').is_dir():raise ValueError('not an Axis project root')
        if a.since is not None and not re.fullmatch(ID,a.since):raise ValueError('invalid --since timestamp')
        if a.me is not None and not re.fullmatch(ID,a.me):raise ValueError('invalid --for Session ID')
        if a.spawner is not None and not re.fullmatch(ID,a.spawner):raise ValueError('invalid --spawner Session ID')
        if a.team is not None and not re.fullmatch(ID,a.team):raise ValueError('invalid --team ID')
        if a.now is not None and not re.fullmatch(ID,a.now):raise ValueError('invalid --now timestamp')
        now=epoch(a.now) if a.now is not None else None
        report=board(root,a.since,a.me,max(0,min(a.recent,100)),now)
        if a.tree:report['monitor'],report['tree']=tree(root,a.spawner,a.team,now)
        elif a.spawner is not None or a.team is not None:report['monitor']=monitor(root,a.spawner,a.team,now)
        print(json.dumps(report,sort_keys=True));return 0
    except (OSError,ValueError,UnicodeError) as e:
        print(json.dumps({'status':'error','reason':str(e)}));return 2

if __name__=='__main__':raise SystemExit(main())
