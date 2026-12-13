#!/usr/bin/env python3
"""Enforce a reviewed update plan with durable evidence and bounded recovery.

Python 3/POSIX is optional update acceleration, not an Axis core dependency.
Official-release verification and literal User authority are caller attestations.
This tool never fetches or infers consent. Full adoption may run only the exact
verified, plan-bound harmonizer frozen alongside this engine. Check-Update-Handoff.md owns the equivalent file-only contract.
"""
from pathlib import Path
from contextlib import contextmanager
import argparse,datetime,hashlib,json,os,re,secrets,stat,sys,tempfile,time,subprocess,importlib.util
try:
    import fcntl
except ImportError:
    print("Update accelerator unavailable: POSIX locking is absent; use the verified file-only procedure.",file=sys.stderr)
    raise SystemExit(2)
ID=r'\d{4}(?:\.\d{2}){5}\.\d{3}Z'
ENTRIES=('AGENTS.md','CLAUDE.md','GEMINI.md')
# Project files at each of their places: _Instructions/, and before the move _Config/ (3.22 to 3.26) or _Axis/.
PROJECT=('_Axis/PROJECT.md','_Axis/SETTINGS.md','_Axis/MINDSET.md','_Axis/DIRECTIVES.md','_Axis/ENVIRONMENT.md','_Config/PROJECT.md','_Config/SETTINGS.md','_Config/MINDSET.md','_Config/DIRECTIVES.md',
         '_Instructions/PROJECT.md','_Instructions/SETTINGS.md','_Instructions/MINDSET.md','_Instructions/DIRECTIVES.md')
MUTABLE=('_Axis/PLAN.md','_Axis/INITIATIVES.md','_Axis/TASKS.md','_Axis/SNAPSHOTS.md','_Config/PLAN.md','_Config/INITIATIVES.md','_Config/TASKS.md',
         '_Instructions/PLAN.md','_Instructions/INITIATIVES.md','_Instructions/TASKS.md',*PROJECT)
TOP=('.gitattributes','.gitignore','README.md','LICENSE',*ENTRIES)
MANAGED=('_Axis/CHANGELOG.md','_Axis/CLA.md','_Axis/CONTRIBUTING.md','_Axis/LICENSE','_Axis/README.md','_Axis/USERMANUAL.md','_Axis/SPECIFICATION.md','_Axis/HELPINDEX.md','_Axis/GLOSSARY.md','_Axis/MANIFEST.md','_Axis/PRACTICES.md','_Axis/PRINCIPLES.md','_Axis/RULES.md')
PREFIX=('_Axis/Commands/','_Axis/Practices/','_Axis/Rules/','_Axis/Resources/','_Axis/Dashboard/','_Axis/Branding/','_Axis/Roles/')
DECLARABLE=r'_Axis/[A-Z][A-Z0-9_-]*(?:\.md)?'
# 2.01: a release may also declare a new Workflow machinery folder (for example `_Axis/Branding/`), so updaters
# install it the same day instead of one release later. Project-state folders can never be declared.
DECLARABLE_DIR=r'_Axis/[A-Z][A-Za-z0-9_-]*/'
# 2.01 two-step update: step one installs only these updater files (installed engine), so step two can be planned and
# applied by the new release's updater in the same ^update. Step one changes no project state and no boot doctrine.
# 3.36: `_Axis/Customizations/` stays a project-state folder, but a release may declare it for its shipped Customizations:
# only files named axis-{name}.md directly in it then join the managed set, under the ordinary three-way rules.
SHIPPED_CUSTOMS='_Axis/Customizations/'
def shipped_entry(folder,n):
    """Whether N may change under the declared folder FOLDER: the axis- folders of _Axis/Plugins/, the axis- files of _Axis/Customizations/."""
    if folder=='_Axis/Plugins/':return n.count('/')>=3 and n.split('/')[2].startswith('axis-')
    if folder==SHIPPED_CUSTOMS:return n.count('/')==2 and re.fullmatch(r'axis-[a-z0-9][a-z0-9-]{0,34}[a-z0-9]\.md',n.split('/')[2]) is not None
    return True
UPDATER_FILES=('_Axis/Resources/update-transaction.py','_Axis/Commands/update.md','_Axis/Resources/Check-Update-Handoff.md','_Axis/Resources/record-check.py')
STATE_DIRS=('Agents','Archive','Audit','CX','Customizations','Flags','Followups','Ideas','Logs','Notes','Reminders','Requests','Teams','Messages','Jobs','Schedules','Submissions','Reviews','Secrets','Snapshots','Status','Supervision','Tasks','Tracking','Updates','Merges','Splits','Repairs','ColdStorage','Imports','Wiki')
# The .gitignore lines of the older archive layouts: the first start's archive migration removes them, never an update.
OLDER_IGNORE=re.compile(r'!?/?(?:_Axis/Archive(?:/.*)?|_Axis/\*\*/Archive(?:/.*)?|(?:_Axis/[^/\s]+|_Memos)/Archive(?:/.*)?|_Axis/ColdStorage(?:/.*)?|_Axis/Flags/cold-storage-location|_Axis/archive-moves-\S*|_Axis/Archive-Holds\.json|_Axis/Archive-Operation\.lock/?)')
def older_ignore(line):
    """An ignore line of an older archive layout: a folder named Archive, cold storage, its binding, the old machinery."""
    line=line.strip()
    if not line or line.startswith('#'):return False
    if OLDER_IGNORE.fullmatch(line):return True
    while line.endswith(('/**','/*','/')):line=line[:line.rfind('/')]
    return line.lstrip('!').rsplit('/',1)[-1]=='Archive'
# BEGIN GENERATED: project-files
PROJECT_FILES=('PROJECT.md','PLAN.md','INITIATIVES.md','TASKS.md','GUIDANCE.md','SETTINGS.md','MINDSET.md','DIRECTIVES.md')
def project_file(root,name):
    """Path of project file NAME: in _Instructions/ once moved; before, in _Config/ or _Axis/, where GUIDANCE.md was
    INSTRUCTIONS.md. Newest place first; two differing copies are an error, never a choice."""
    import pathlib
    if name not in PROJECT_FILES:raise ValueError('not a project file: '+str(name))
    old='INSTRUCTIONS.md' if name=='GUIDANCE.md' else name;base=pathlib.Path(root)
    places=[base/'_Instructions'/name,base/'_Config'/old,base/'_Axis'/old];found=[p for p in places if p.is_file()]
    for p in found[1:]:
        if p.read_bytes()!=found[0].read_bytes():raise ValueError('project file differs between '+found[0].relative_to(base).as_posix()+' and '+p.relative_to(base).as_posix()+': '+name)
    return found[0] if found else places[0]
def project_name(root,name):
    """Project-relative name of project file NAME, by the same rule: `_Instructions/NAME`, else its earlier place."""
    import pathlib
    return project_file(root,name).relative_to(pathlib.Path(root)).as_posix()
# END GENERATED: project-files
# The three places of each project file, newest first (GUIDANCE.md was INSTRUCTIONS.md in _Config/ and _Axis/).
PLACES=tuple(('_Instructions/'+n,'_Config/'+('INSTRUCTIONS.md' if n=='GUIDANCE.md' else n),'_Axis/'+('INSTRUCTIONS.md' if n=='GUIDANCE.md' else n)) for n in PROJECT_FILES)
# config-look:begin
# The same text in boot.py and update-transaction.py; change both together.
CONFIG_HOME='_Instructions'
# The earlier places of the project files, newest first: _Config/ (releases 3.22 to 3.26) and _Axis/ (before 3.22).
CONFIG_EARLIER=('_Config','_Axis')
CONFIG_TEMP='.axis-config-move'
def config_old(name):
    """The name project file NAME had in _Config/ and _Axis/: GUIDANCE.md was INSTRUCTIONS.md."""
    return 'INSTRUCTIONS.md' if name=='GUIDANCE.md' else name
def config_target(rel):
    """Where a path under _Config/ arrives: the same place in _Instructions/, INSTRUCTIONS.md arriving as GUIDANCE.md."""
    parts=rel.split('/')[1:]
    return '/'.join([CONFIG_HOME]+(['GUIDANCE.md'] if parts==['INSTRUCTIONS.md'] else parts))

def config_look(root):
    """Read-only look before the move of the project files into _Instructions/ from _Config/ or _Axis/: the state of
    each of the eight (absent, move, done, redundant, conflict) with where it comes from, every other file of _Config/,
    the entries the move leaves where they are (strays), every conflict with its path and what to do, and the sign of
    an unfinished move. It writes nothing."""
    import os,stat,subprocess
    root=str(root);files={};places={};others=[];folders=[];strays=[];conflicts=[];different=[]
    def status(rel):
        try:return os.lstat(os.path.join(root,*rel.split('/')))
        except (FileNotFoundError,NotADirectoryError):return None
    def data(rel):
        with open(os.path.join(root,*rel.split('/')),'rb') as stream:return stream.read()
    def same(a,b):return os.path.getsize(os.path.join(root,a))==os.path.getsize(os.path.join(root,b)) and data(a)==data(b)
    names=os.listdir(root);usable={'_Axis':True}
    for folder in (CONFIG_HOME,'_Config'):
        usable[folder]=False
        if folder in names:
            info=status(folder);usable[folder]=stat.S_ISDIR(info.st_mode)
            if not usable[folder]:
                what='a link' if stat.S_ISLNK(info.st_mode) else 'not a plain folder'
                role='keeps the project files in' if folder==CONFIG_HOME else 'moves the project files out of'
                conflicts.append({'kind':'folder','path':folder,'advice':f'`{folder}` is {what}, and Axis {role} a folder of that name: rename or remove it'})
        else:
            other=sorted(n for n in names if n.casefold()==folder.casefold())
            role='to hold the project files' if folder==CONFIG_HOME else 'so that its files move into _Instructions/'
            if other:conflicts.append({'kind':'letter-case','path':other[0],'advice':f'`{other[0]}` differs from `{folder}` only in letter case: rename it to `{folder}` {role}, or to another name'})
    # The eight, at their three places, newest first.
    for name in PROJECT_FILES:
        where=[CONFIG_HOME+'/'+name]+[f+'/'+config_old(name) for f in CONFIG_EARLIER];present=[];plain=True
        for rel in where:
            info=status(rel) if usable[rel.split('/')[0]] else None
            if info is None:continue
            real=[n for n in os.listdir(os.path.join(root,rel.split('/')[0])) if n.casefold()==rel.split('/')[1].casefold()]
            if rel.split('/')[1] not in real:
                plain=False;conflicts.append({'kind':'letter-case','path':rel.split('/')[0]+'/'+real[0],'advice':f"`{rel.split('/')[0]}/{real[0]}` differs from `{rel}` only in letter case and is not that file: rename it"});continue
            if stat.S_ISREG(info.st_mode):present.append(rel);continue
            plain=False;what='a link' if stat.S_ISLNK(info.st_mode) else 'not a plain file'
            conflicts.append({'kind':'not-plain','path':rel,'advice':f'`{rel}` is {what}: replace it with a plain file that holds the content'})
        place={'source':None,'old':[],'rule':None};places[name]=place
        if not plain:files[name]='conflict';continue
        if not present:files[name]='absent';continue
        newest=present[0];twins=[rel for rel in present[1:] if same(newest,rel)];differ=[rel for rel in present[1:] if rel not in twins]
        if differ:files[name]='conflict';different.append((newest,differ));continue
        place['old']=twins
        # The link rule of the place the content was written for: an identical copy in _Axis/ was never rebased.
        place['rule']='_Axis' if any(r.startswith('_Axis/') for r in present) else '_Config' if any(r.startswith('_Config/') for r in present) else None
        if newest.startswith(CONFIG_HOME+'/'):files[name]='redundant' if twins else 'done'
        else:files[name]='move';place['source']=newest
    # Every other file of _Config/ moves too; an entry Axis cannot move safely stays where it is and is reported.
    if usable['_Config']:
        eight={config_old(n) for n in PROJECT_FILES}
        def plain_name(rel):
            parts=rel.split('/')
            return (len(rel)<=1000 and not any(c in rel for c in '\\*?[]\x00\r\n') and not any(p in ('','.','..','.git','Secrets') or p.endswith(('_X','_U')) or os.path.splitext(p)[0].endswith(('_X','_U')) for p in parts))
        def walk(rel):
            try:entries=sorted(os.listdir(os.path.join(root,*rel.split('/'))))
            except OSError:
                strays.append({'path':rel,'why':'unreadable folder'})
                if rel in folders:folders.remove(rel)
                return
            if rel!='_Config' and any(n in ('AGENTS.md','_Axis') for n in entries):strays.append({'path':rel,'why':'another project'});folders.remove(rel);return
            for n in entries:
                path=rel+'/'+n
                if rel=='_Config' and n in eight:continue
                info=status(path)
                if info is None:continue
                if n.startswith('.'):
                    if not (n.endswith(CONFIG_TEMP) and stat.S_ISREG(info.st_mode)):strays.append({'path':path,'why':'hidden entry'})
                    continue
                if stat.S_ISLNK(info.st_mode):strays.append({'path':path,'why':'a link'});continue
                if not plain_name(path):strays.append({'path':path,'why':'a name Axis does not move'});continue
                if stat.S_ISDIR(info.st_mode):
                    there=status(config_target(path)) if usable[CONFIG_HOME] else None
                    if there is not None and not stat.S_ISDIR(there.st_mode):
                        conflicts.append({'kind':'not-plain','path':config_target(path),'advice':f'`{config_target(path)}` is a link or not a plain folder, and the folder `{path}` moves there: replace it with a plain folder, or rename it'})
                    folders.append(path);walk(path);continue
                if not stat.S_ISREG(info.st_mode):strays.append({'path':path,'why':'a special file'});continue
                if not os.access(os.path.join(root,*path.split('/')),os.R_OK):strays.append({'path':path,'why':'unreadable'});continue
                target=config_target(path);entry={'source':path,'target':target,'state':'move'}
                if target.casefold()==(CONFIG_HOME+'/GUIDANCE.md').casefold() and files['GUIDANCE.md']=='move':
                    entry['state']='conflict'
                    conflicts.append({'kind':'collision','path':path,'other':places['GUIDANCE.md']['source'],'advice':f"`{path}` and `{places['GUIDANCE.md']['source']}` would both arrive as `{target}`: rename `{path}`"})
                    others.append(entry);continue
                # The destination and each folder on its way: absent, or plain.
                blocked=None;arrived=False;parts=target.split('/')
                for i in range(2,len(parts)+1) if usable[CONFIG_HOME] else ():
                    step='/'.join(parts[:i]);info=status(step)
                    if info is None:break
                    if not (stat.S_ISREG(info.st_mode) if i==len(parts) else stat.S_ISDIR(info.st_mode)):blocked=step;break
                    arrived=i==len(parts)
                if blocked:
                    entry['state']='conflict';what='file' if blocked==target else 'folder'
                    conflicts.append({'kind':'not-plain','path':blocked,'advice':f'`{blocked}` is a link or not a plain {what}, and `{path}` moves there: replace it with a plain {what}, or rename it'})
                elif arrived:
                    if same(path,target):entry['state']='redundant'
                    else:entry['state']='conflict';different.append((target,[path]))
                others.append(entry)
        walk('_Config')
    for newest,differ in different:
        for rel in differ:
            conflicts.append({'kind':'different','path':rel,'other':newest,'advice':f'`{rel}` and `{newest}` both exist and differ: keep one copy, and remove or rename the other'})
    git='none'
    if os.path.lexists(os.path.join(root,'.git')):
        git='not-asked'
        if any(v in ('move','redundant') for v in files.values()) or any(x['state'] in ('move','redundant') for x in others):
            # Asked only while a file is still to move: an ignored destination would checkpoint as deletions alone.
            mine=[x for x in others if x['state'] in ('move','redundant')]
            if mine:
                # A user file Git already ignores where it is now: an ignored destination records nothing less.
                try:there=subprocess.run(['git','-C',root,'check-ignore','--',*[x['source'] for x in mine]],capture_output=True,timeout=30)
                except (OSError,subprocess.SubprocessError):there=None
                quiet=set(there.stdout.decode('utf-8','replace').splitlines()) if there is not None and there.returncode==0 else set()
                mine=[x for x in mine if x['source'] not in quiet]
            asked_paths=[CONFIG_HOME+'/'+n for n in PROJECT_FILES]+[x['target'] for x in mine]
            try:asked=subprocess.run(['git','-C',root,'check-ignore','--',*asked_paths],capture_output=True,timeout=30)
            except (OSError,subprocess.SubprocessError):asked=None
            git='unavailable' if asked is None or asked.returncode not in (0,1) else 'ignored' if asked.returncode==0 else 'not-ignored'
            if git=='ignored':
                paths=[p for p in asked.stdout.decode('utf-8','replace').splitlines() if p]
                conflicts.append({'kind':'ignored','path':CONFIG_HOME+'/','paths':paths,'advice':'Git ignores '+', '.join('`'+p+'`' for p in paths)+', so a checkpoint would record the old files as deleted and add nothing: remove that ignore rule'})
    try:
        with open(os.path.join(root,'_Axis','Flags','config-move'),encoding='utf-8',errors='replace') as stream:unfinished=stream.readline().strip()=='moving'
    except OSError:unfinished=False
    return {'files':files,'places':places,'others':others,'folders':folders,'strays':strays,'conflicts':conflicts,'unfinished':unfinished,'git':git}
# config-look:end

def require(v,m):
    if not v:raise ValueError(m)
def reconcilable(n):
    # One rule for plans, receipts and the commit check: indexes or a live top-level Task or Follow-Up record.
    return n in MUTABLE or isinstance(n,str) and n.count('/')==2 and n.startswith(('_Axis/Tasks/','_Axis/Followups/')) and bool(re.fullmatch(ID+r'\.md',n.split('/')[2]))
def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def parse(b):
    def unique(items):
        out={}
        for k,v in items:require(k not in out,'duplicate JSON field');out[k]=v
        return out
    return json.loads(b,object_pairs_hook=unique)
def finder(p):
    # macOS Finder writes .DS_Store into any folder it shows; it is never update evidence (2.03).
    return p.name=='.DS_Store' and not p.is_symlink() and p.is_file()
def safe(root,name):
    require(isinstance(name,str) and name and not name.startswith('/') and '\\' not in name and all(x not in ('','.','..') for x in name.split('/')),'unsafe path')
    p=root
    for part in name.split('/'):
        if p.exists():
            require(p.is_dir(),'non-directory parent');names=[q.name for q in p.iterdir()]
            require(not (p/part).exists() or part in names,'filesystem alias')
            require(not any(n.casefold()==part.casefold() and n!=part for n in names),'case collision')
        p/=part;require(not p.is_symlink(),'symbolic path')
        if p.exists():
            s=p.stat();require(stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode) and s.st_nlink==1,'unsafe object')
    return p

def read(p):require(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1,'missing or unsafe file');return p.read_bytes()
def identity(p):
    if not p.exists():return None
    b=read(p);return {'sha256':digest(b),'bytes':len(b),'mode':stat.S_IMODE(p.stat().st_mode)}
# The standing list of absent Manifest paths (owner's approval, 7 December 2026): a literal path the Manifest of a
# release names but the release does not ship passes only when this list names it and its accepted sentence still
# stands word for word in that Manifest. Any other absent path stops the update preparation, as before.
# MANIFEST_LITERAL is the exact path set `^update` item 7 names. A list entry stays inside the set of 3.34, the first
# release with the list, whose engine refuses any other entry; an absent `_Instructions/` path is worded as no path.
MANIFEST_LITERAL=r'(?:_Axis|_Inbox|_Instructions|_Memos|_Temp|_Trash|_Wiki)/[A-Za-z0-9_./-]+|AGENTS\.md|CLAUDE\.md|GEMINI\.md'
ABSENT_LISTABLE=r'(?:_Axis|_Inbox|_Memos|_Temp|_Trash|_Wiki)/[A-Za-z0-9_./-]+|AGENTS\.md|CLAUDE\.md|GEMINI\.md'
ABSENT_LIST='_Axis/Resources/manifest-absent.json'
def manifest_presence(tree):
    """Read-only check of a release tree: every literal path in its `_Axis/MANIFEST.md` exists, or is on the tree's
    standing list of absent paths with its sentence unchanged. Returns the report; `stop` is empty when it passes.
    A tree without the list file has an empty list. A malformed list raises ValueError.
    Presence follows no link: a path without a trailing `/` counts only as a regular file with one link, a path with `/`
    only as a real folder, each part named in that letter case; a link at the tree or any part makes the path absent.
    The Manifest and the list are read only from regular files inside the tree reached the same way."""
    tree=Path(tree)
    def lookup(rel):
        # lstat of `rel` inside `tree`: None when a part is missing, differs in letter case or has a non-folder parent;
        # 'link' when the tree or any part on the way is a link.
        p=tree;parts=rel.rstrip('/').split('/');s=None
        if any(x in ('','.','..') for x in parts):return None
        if p.is_symlink():return 'link'
        if not p.is_dir():return None
        try:
            for part in parts:
                if s is not None and not stat.S_ISDIR(s.st_mode):return None
                if part not in os.listdir(p):return None
                p=p/part;s=p.lstat()
                if stat.S_ISLNK(s.st_mode):return 'link'
        except FileNotFoundError:return None
        return s
    def regular(s):return isinstance(s,os.stat_result) and stat.S_ISREG(s.st_mode) and s.st_nlink==1
    def load(rel):
        s=lookup(rel)
        if s is None:return None
        require(regular(s),'linked or unsafe file in the tree: '+rel);return read(tree/rel)
    man=load('_Axis/MANIFEST.md');require(man is not None,'missing or unsafe file');man=man.decode()
    literal=sorted(set(n for n in re.findall('`('+MANIFEST_LITERAL+')`',man) if '{' not in n))
    def present(rel):
        s=lookup(rel)
        return (isinstance(s,os.stat_result) and stat.S_ISDIR(s.st_mode)) if rel.endswith('/') else regular(s)
    listed={};raw=load(ABSENT_LIST)
    if raw is not None:
        doc=parse(raw)
        require(isinstance(doc,dict) and type(doc.get('schema')) is int and doc['schema']==1 and isinstance(doc.get('absent'),list),'invalid list of absent Manifest paths')
        for v in doc['absent']:
            require(isinstance(v,dict) and set(v)=={'path','sentence'} and isinstance(v['path'],str) and isinstance(v['sentence'],str),'invalid entry in the list of absent Manifest paths')
            require(re.fullmatch(ABSENT_LISTABLE,v['path']) and '{' not in v['path'] and not any(x in ('','.','..') for x in (v['path'][:-1] if v['path'].endswith('/') else v['path']).split('/')),'invalid path in the list of absent Manifest paths: '+repr(v['path']))
            require('`'+v['path']+'`' in v['sentence'],'the accepted sentence does not name its path: '+v['path'])
            require(re.search('[A-Za-z0-9]',v['sentence'].replace('`'+v['path']+'`','')),'the accepted sentence holds nothing beyond its path: '+v['path'])
            require(v['path'] not in listed,'path listed twice in the list of absent Manifest paths: '+v['path']);listed[v['path']]=v['sentence']
    absent=[n for n in literal if not present(n)];accepted=[];stop=[]
    for n in absent:
        if n not in listed:stop.append({'path':n,'reason':'absent and not on the list of absent Manifest paths'})
        elif listed[n] not in man:stop.append({'path':n,'reason':'absent, and its accepted sentence no longer stands word for word in the Manifest'})
        else:accepted.append({'path':n,'sentence':listed[n]})
    unused=sorted(n for n in listed if n not in absent)
    return {'checked':len(literal),'absent':absent,'accepted':accepted,'stop':stop,'unused':unused}
def valid_identity(v):
    require(v is None or isinstance(v,dict) and set(v)=={'sha256','bytes','mode'} and re.fullmatch('[0-9a-f]{64}',str(v['sha256'])) and type(v['bytes']) is int and v['bytes']>=0 and type(v['mode']) is int and 0<=v['mode']<=0o777,'invalid file identity')
def syncdir(p):
    fd=os.open(p,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def once(p,v):
    data=v if isinstance(v,bytes) else encode(v);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    syncdir(p.parent);require(read(p)==data,'evidence readback failed')
def replace_shared(src, dst):
    """os.replace with a bounded retry. On shared network folders (SMB) a rename can fail briefly with EBUSY or
    EACCES while another computer reads the target (SMB lab, 2026-10-04: worst wait 1.05 s)."""
    import errno as _errno, time as _time
    deadline=_time.monotonic()+10
    while True:
        try:os.replace(src,dst);return
        except OSError as e:
            if e.errno not in (_errno.EBUSY,_errno.EACCES) or _time.monotonic()>deadline:raise
            _time.sleep(0.05)

def replace(p,data,mode):
    p.parent.mkdir(parents=True,exist_ok=True)
    if data is None:p.unlink();syncdir(p.parent);return
    fd,n=tempfile.mkstemp(prefix='.'+p.name+'.update-',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.chmod(n,mode);replace_shared(n,p);syncdir(p.parent)
    finally:
        if os.path.exists(n):os.unlink(n)
    require(read(p)==data and stat.S_IMODE(p.stat().st_mode)==mode,'write readback failed')
def version(s):
    require(isinstance(s,str) and re.fullmatch(r'(?:\d{2}\.\d{2}\.\d{2}(?:-[1-9]\d*)?|[1-9]\d*\.\d{2})',s),'invalid version')
    if s.count('.')==1:
        major,minor=map(int,s.split('.'));return 1,major,minor,0,0
    d,sep,n=s.partition('-');y,m,day=map(int,d.split('.'));datetime.date(2000+y,m,day);return 0,y,m,day,int(n) if sep else 1

def entry_contract(reader,p):
    """3.20 and earlier keep parity; later releases have one canonical entry and two exact sibling imports.
    An updater-only step leaves entries at from_version. The caller supplies safe, plan-bound byte reads;
    this validates the literal pointer without expanding arbitrary paths or executing entry instructions."""
    raw=[reader(n) for n in ENTRIES]
    installed=p['from_version'] if p.get('updater_only') else p['to_version']
    if version(installed)<=version('3.20'):return len(set(raw))==1
    canonical=raw[0]
    return (canonical.startswith(b'<!-- axis:begin -->\n') and canonical.endswith(b'<!-- axis:end -->\n')
            and canonical.count(b'<!-- axis:begin -->')==canonical.count(b'<!-- axis:end -->')==1
            and len(canonical)<18500 and raw[1:]==[b'@./AGENTS.md\n']*2)

def declared(changelog,origin,target):
    """Top-level _Axis/ files named literally under Structural Changes or Retired Paths of releases after origin through target."""
    lo,hi=version(origin),version(target);out=set();keep=False;sub=None
    for line in changelog.splitlines():
        if line.startswith('## '):
            try:keep=lo<version(line[3:].strip())<=hi
            except ValueError:keep=False
            sub=None
        elif line.startswith('### '):sub=line[4:].strip()
        elif keep and sub in ('Structural Changes','Retired Paths'):
            out.update(n for n in re.findall(r'`([^`]+)`',line) if re.fullmatch(DECLARABLE,n) or (re.fullmatch(DECLARABLE_DIR,n) and (n[6:-1] not in STATE_DIRS or n==SHIPPED_CUSTOMS)))
    # Project-owned files a release may name as retired never become managed: the first start's migration handles them.
    return out-set(MUTABLE)-{'_Axis/INSTRUCTIONS.md','_Axis/PLUGINS.md','_Axis/CUSTOMIZATIONS.md','_Axis/SURFACES.md','_Axis/THREADS.md','_Axis/EXCEPTIONS.md'}

def classification(p):
    try:
        require(p.get('schema')==1 and p.get('origin_supported') is True,'unsupported origin')
        origin,target=version(p['from_version']),version(p['to_version']);s=p['source'];a=p['authorization'];c=p['checks']
        require(s['repository']=='AxisWorkflow/axis' and s['tag']=='v'+p['to_version'] and s['official_verified'] is True and s['draft'] is False and s['prerelease'] is False,'unverified official source')
        require(all(re.fullmatch('[0-9a-f]{40}',str(s[k])) for k in ('commit','tree')) and re.fullmatch('[0-9a-f]{64}',str(s['archive_sha256'])),'inexact source identity')
        require(a['kind']=='user-update' and c.get('integrity') is True and c.get('exclusive') is True and c=={'integrity':True,'storage':'atomic','policy':'auto','exclusive':True},'authority or safety precondition failed')
        impacts=p['impacts'];require(isinstance(impacts,list) and impacts and all(x in ('automatic','review','manual') for x in impacts),'unknown migration impact')
        require(target>=origin,'downgrade');require('manual' not in impacts,'manual migration required')
        if target==origin:return {'classification':'noop','reason':'already current'}
        choices=p['required_decisions'];require(isinstance(choices,list) and len(set(choices))==len(choices) and all(isinstance(x,str) and x for x in choices),'invalid decisions')
        decisions=a['decisions'];require(isinstance(decisions,dict) and not set(decisions)-set(choices),'unbound decision')
        if any(not isinstance(decisions.get(k),str) or not decisions[k].strip() for k in choices):return {'classification':'review','reason':'specific decisions remain'}
        if 'review' in impacts:
            require(bool(choices),'review migration needs explicit decisions');return {'classification':'approved-exception','reason':'all exact-plan decisions resolved'}
        return {'classification':'routine','reason':'expected automatic update authorized by User invocation'}
    except (ValueError,KeyError,TypeError) as e:return {'classification':'blocked','reason':str(e)}

def lease(root,sid,boot=False):
    require(not os.path.lexists(root/'_Axis/Flags/rebase-pending'),'local history cutover pending')
    require(re.fullmatch(ID,sid),'invalid session');p=safe(root,f'_Axis/Agents/{sid}.md');lines=read(p).decode().splitlines()
    require(len(lines)==4 and lines[:3]==['Main: session','','session: '+sid] and lines[3].startswith('host: ') and lines[3][6:],'Main authority required')
    require(not safe(root,f'_Axis/Agents/{sid}.kill').exists() and 0<=time.time()-p.stat().st_mtime<3600,'Main lease inactive')
    if boot:
        s=safe(root,'_Axis/Flags/starting');require(s.exists() and read(s).decode().splitlines()[0]==sid,'consumption requires current admitted startup')
    else:require(read(safe(root,'_Axis/Flags/session-id')).decode().splitlines()[0]==sid,'wrong session')
    for q in safe(root,'_Axis/Agents').glob('*.md'):
        if q!=p and not safe(root,str(q.relative_to(root).with_suffix('.kill'))).exists():require(time.time()-q.stat().st_mtime>=3600,'another writer may be active')
    require(read(safe(root,'_Axis/Flags/host-storage')).decode().splitlines()[0]=='atomic','atomic storage required')
    require(re.search(r'### Storage Policy\n(?:(?!\n### ).)*?\*\*Value:\*\* auto(?:\n|$)',read(safe(root,project_name(root,'SETTINGS.md'))).decode(),re.S),'storage policy forbids transaction')
    return p

def plan_scope(p):
    scope=parse(encode(p));scope['authorization'].pop('sha256',None);return digest(encode(scope))

def authorization(root,p,frozen=None,engine=None):
    a=p['authorization'];require(re.fullmatch('_Axis/Logs/'+ID+r'\.md',a['record']),'invalid authorization record')
    data=read(safe(root,a['record'])) if frozen is None else frozen
    require(digest(data)==a['sha256'],'authorization changed')
    fields=[v for v in data.decode().splitlines() if v.startswith('plan_scope_sha256:')]
    require(fields==['plan_scope_sha256: '+plan_scope(p)],'plan differs from independently recorded scope')
    engine_fields=[v for v in data.decode().splitlines() if v.startswith('engine_sha256:')]
    expected=digest(Path(__file__).read_bytes()) if engine is None else engine
    require(engine_fields==['engine_sha256: '+expected],'engine differs from independent authorization')
    return data

CORE='_Axis/Resources/Starting-Context.md'

def core_matches_plan(root,p):
    """An unchanged bundle may be reinstalled only when its complete body matches the proposed local selections."""
    changes={v['path']:v for v in p['changes']}
    def proposed(name):
        v=changes.get(name)
        if v is None:return read(safe(root,name)).decode('utf-8')
        require(v['after'] is not None,'core input retired')
        return read(safe(root,v['staged'])).decode('utf-8')
    try:
        loader=proposed('_Axis/Resources/Load-Starting-Context.md')
        require(loader.count('## Source table\n')==1 and loader.count('## Steps\n')==1,'core table boundary')
        lines=[line for line in loader.split('## Source table\n',1)[1].split('## Steps\n',1)[0].splitlines() if line.startswith('|')]
        require(lines[:2]==['| Source | Selection |','| --- | --- |'],'core table header')
        rows=[]
        for line in lines[2:]:
            m=re.fullmatch(r'\| `(_Axis/(?:Practices/)?[A-Za-z-]+\.md)` \| (whole|Reading Flags) \|',line)
            require(m is not None,'core selector');rows.append((m[1],m[2]))
        require(rows and len(set(rows))==len(rows),'core table membership')
        bundle=proposed(CORE);head=bundle.split('\n',4)
        require(len(head)==5 and head[0]=='# Starting-Context' and head[1].startswith('> **Purpose:** ') and head[2]=='' and re.fullmatch(r'<!-- compiled: '+ID+' -->',head[3]),'core header')
        parts=head[:4]
        for name,section in rows:
            text=proposed(name).rstrip('\n');label=name
            if section!='whole':
                heading='## '+section+'\n';require(text.count(heading)==1,'core section')
                text=heading+text.split(heading,1)[1].split('\n## ',1)[0];label+=' > '+section
            parts.extend(['','<!-- BEGIN '+label+' -->',text,'<!-- END '+label+' -->'])
        parts.extend(['','<!-- axis:starting-context:end -->'])
        return bundle=='\n'.join(parts)+'\n'
    except (OSError,UnicodeError,ValueError,KeyError,TypeError):return False

def validate_plan(root,p):
    require(classification(p)['classification'] in ('routine','approved-exception'),'update requires resolved authority and preconditions')
    authorization(root,p)
    require(isinstance(p['changes'],list) and p['changes'],'empty plan');seen=set();migrations=p.get('migration_paths',[]);
    if p.get('updater_only'):require(p['updater_only'] is True and all(isinstance(v,dict) and v.get('path') in UPDATER_FILES and v.get('after') is not None for v in p['changes']) and not migrations and p.get('reconciliation')=={},'updater-only step may change only the updater files')
    require(isinstance(migrations,list) and all(n in PROJECT for n in migrations),'invalid semantic migration scope')
    for name in migrations:
        for other in next((places for places in PLACES if name in places),()):
            if other!=name:require(identity(safe(root,other)) is None,'semantic migration requires one project-file copy: '+name+'; resolve '+other+' before preparing the update')
    log=[v for v in p['changes'] if isinstance(v,dict) and v.get('path')=='_Axis/CHANGELOG.md' and isinstance(v.get('staged'),str) and v['staged'].startswith('_Temp/')]
    extra=declared(read(safe(root,log[0]['staged'])).decode(),p['from_version'],p['to_version']) if len(log)==1 else set()
    for v in p['changes']:
        require(set(v)=={'path','before','after','staged'},'invalid change fields');n=v['path'];safe(root,n);require(n in TOP or n in MANAGED or n.startswith(PREFIX) or n in extra or any(x.endswith('/') and n.startswith(x) and shipped_entry(x,n) for x in extra) or n in migrations or n=='.github/README.md' and v['after'] is None,'unmanaged or protected mutation target');require(n.casefold() not in seen,'duplicate target');seen.add(n.casefold());valid_identity(v['before']);valid_identity(v['after']);require(v['before']!=v['after'] or (n==CORE and v['after'] is not None and not p.get('updater_only') and core_matches_plan(root,p)),'no-op change (only an exact source-matching startup core may refresh)')
        if any(n in places for places in PLACES):
            require(v['before'] is not None or v['after'] is None,'update cannot add a project-file template: '+n)
        if v['after'] is None:require(v['staged'] is None,'deletion has payload')
        else:require(v['staged'].startswith('_Temp/'),'payload must be reviewed local staging');require(identity(safe(root,v['staged']))==v['after'],'staged bytes changed')
    for field in ('preserved','source_checks'):
        require(isinstance(p[field],dict),'invalid identity map')
        for n,v in p[field].items():
            require(not n.casefold().startswith(('_axis/secrets/','_x/','.git/')),'protected private path');valid_identity(v);require(identity(safe(root,n))==v,field+' changed')
    require(re.search(r'^current-version: '+re.escape(p['from_version'])+r'$',read(safe(root,'_Axis/CHANGELOG.md')).decode(),re.M),'origin version differs from plan')
    replacements={v['path']:v for v in p['changes']}
    def proposed(name):
        v=replacements.get(name)
        if v is None:return read(safe(root,name))
        require(v['after'] is not None,'required core file cannot retire');return read(safe(root,v['staged']))
    require(entry_contract(proposed,p),'planned entry mismatch')
    if not p.get('updater_only'):require(re.search(r'^current-version: '+re.escape(p['to_version'])+r'$',proposed('_Axis/CHANGELOG.md').decode(),re.M),'planned target version mismatch')
    for settings in next(places for places in PLACES if places[0]=='_Instructions/SETTINGS.md'):
        if settings in replacements:require(re.search(r'### Storage Policy\n(?:(?!\n### ).)*?\*\*Value:\*\* auto(?:\n|$)',proposed(settings).decode(),re.S),'storage-policy transition requires reviewed manual migration')
    if '.gitignore' in replacements:
        # Nothing an older archive line ignores (the per-computer binding, archives kept out of Git) becomes committable
        # between the update and the first start's archive migration, which removes those lines.
        v=replacements['.gitignore']
        older=[l.strip() for l in read(safe(root,'.gitignore')).decode('utf-8','replace').splitlines() if older_ignore(l)] if v['before'] is not None else []
        kept={l.strip() for l in proposed('.gitignore').decode('utf-8','replace').splitlines()} if v['after'] is not None else set()
        require(all(l in kept for l in older),'keep the older archive lines of .gitignore: the first start\'s archive migration removes them')
    require(bool(p['source_checks']),'source identity checks required')
    require(p['source']['archive_sha256'] in [v['sha256'] for v in p['source_checks'].values() if v],'archive not pinned')
    h=p.get('harmonization')
    if not p.get('updater_only') and version(p['to_version'])>=version('3.08'):require(h is not None,'target adoption requires best-effort harmonization')
    if h is not None:
        require(not p.get('updater_only') and isinstance(h,dict) and set(h)=={'schema','helper','sha256'} and h['schema']==1,'invalid harmonization contract')
        require(h['helper'].startswith('_Temp/') and h['helper'] in p['source_checks'] and p['source_checks'][h['helper']]['sha256']==h['sha256'],'harmonizer not bound to verified target source')
        require(digest(read(safe(root,h['helper'])))==h['sha256'],'harmonizer source changed')
    require(isinstance(p['reconciliation'],dict),'invalid reconciliation set')
    for n,rules in p['reconciliation'].items():
        require(reconcilable(n),'invalid reconciliation path')
        safe(root,n);require(not any(v['path']==n for v in p['changes']),'managed changes cannot also require reconciliation')
        require('archive_to' not in rules,'a reconciliation never moves a record: archive a terminal Follow-Up after consumption')
        require(set(rules)=={'contains','absent'} and all(isinstance(rules[k],list) and all(isinstance(x,str) and x for x in rules[k]) for k in ('contains','absent')),'invalid reconciliation conditions')

def ordered(p):return sorted(p['changes'],key=lambda v:(3 if v['path']=='_Axis/CHANGELOG.md' else 2 if v['path'] in ENTRIES else 1 if v['path']==CORE else 0,v['path']))
def live(root,p,which):return all(identity(safe(root,v['path']))==v[which] for v in p['changes'])
def preserved(root,p,reconciling=False):return all(identity(safe(root,n))==v for n,v in p['preserved'].items() if not (reconciling and n in p['reconciliation']))
def strict_path(n):
    # Axis-owned files and the project records an update can reformat or reconcile: any change blocks adoption.
    return n in TOP or n in MANAGED or n.startswith(PREFIX) or n in MUTABLE or n in ('_Axis/INSTRUCTIONS.md','_Config/INSTRUCTIONS.md','_Instructions/GUIDANCE.md') or n.startswith(('_Axis/Tasks/','_Axis/Followups/','_Axis/Wiki/')) or bool(re.fullmatch(DECLARABLE,n))
def adopted(root,p,reconciling=False):
    # After release (2.01): strict for Axis-owned state; other preserved project files are reported, not blocking.
    require(live(root,p,'after'),'applied state drift: a file this update wrote changed after apply; restore the update result to continue adoption')
    drift=[n for n,v in p['preserved'].items() if not (reconciling and n in p['reconciliation']) and identity(safe(root,n))!=v]
    strict=sorted(n for n in drift if strict_path(n))
    require(not strict,'preserved Axis state changed after apply: '+', '.join(strict[:5])+(' and more' if len(strict)>5 else '')+'; restore the recorded content to continue adoption')
    require(entry_contract(lambda n:read(safe(root,n)),p),'entry parity failed')
    require(p.get('updater_only') or re.search(r'^current-version: '+re.escape(p['to_version'])+r'$',read(safe(root,'_Axis/CHANGELOG.md')).decode(),re.M),'installed version mismatch')
    return sorted(n for n in drift if not strict_path(n))
def after(root,p,reconciling=False):
    require(live(root,p,'after') and preserved(root,p,reconciling),'applied or preserved state drift')
    require(entry_contract(lambda n:read(safe(root,n)),p),'entry parity failed')
    require(p.get('updater_only') or re.search(r'^current-version: '+re.escape(p['to_version'])+r'$',read(safe(root,'_Axis/CHANGELOG.md')).decode(),re.M),'installed version mismatch')

def recovery_directory(root,tx):
    U=safe(root,'_Axis/Updates/'+tx)
    pointer=U/'recovery.json'
    if not pointer.exists():return U
    r=parse(read(pointer));require(set(r)=={'schema','transaction','path'} and r['schema']==2 and r['transaction']==tx and r['path']=='_Temp/Update-'+tx,'invalid update recovery pointer')
    return safe(root,r['path'])

def git_before(root,p):
    """Use only an exact project checkpoint and exact blobs, never Git's working index."""
    try:
        top=subprocess.run(['git','-C',str(root),'rev-parse','--show-toplevel'],capture_output=True,timeout=10)
        if top.returncode or Path(top.stdout.decode().strip()).resolve()!=root.resolve():return {}
        head=subprocess.check_output(['git','-C',str(root),'rev-parse','--verify','HEAD^{commit}'],timeout=10).decode().strip()
        out={}
        for i,v in enumerate(ordered(p),1):
            if v['before'] is None:continue
            q=subprocess.run(['git','-C',str(root),'show',head+':'+v['path']],capture_output=True,timeout=10)
            if q.returncode==0 and digest(q.stdout)==v['before']['sha256'] and len(q.stdout)==v['before']['bytes']:out[str(i)]=head
        return out
    except (OSError,ValueError,subprocess.SubprocessError):return {}

def before_data(root,E,s,i,v):
    checkpoint=s.get('git_before',{}).get(str(i))
    if checkpoint:
        require(re.fullmatch('[0-9a-f]{40,64}',checkpoint),'invalid recovery checkpoint')
        q=subprocess.run(['git','-C',str(root),'show',checkpoint+':'+v['path']],capture_output=True,timeout=30)
        require(q.returncode==0,'Git recovery checkpoint unavailable; restore Git or backup before recovery')
        b=q.stdout
    else:b=read(E/f'before-{i:04d}.bin')
    require(digest(b)==v['before']['sha256'] and len(b)==v['before']['bytes'],'recovery preimage mismatch');return b

def completed_temporary(root,U):
    require(all(q.name in ('completed.json','recovery.json','harmonization.json') or finder(q) for q in U.iterdir()),'unknown transaction evidence')
    r=parse(read(safe(U,'completed.json')))
    require(set(r)-{'harmonization_sha256','reconciled'}=={'schema','transaction','session','from_version','to_version','target_commit','plan_sha256','authorization','engine_sha256','git_checkpoints','unrelated_changes','outcome','completed','trash'} and r['schema']==2 and r['transaction']==U.name and re.fullmatch(ID,r['session']) and r['outcome'] in ('consumed','rolled-back'),'invalid completed update receipt')
    if 'reconciled' in r:valid_reconciled(r['reconciled'],r['outcome'])
    require(isinstance(r['unrelated_changes'],list) and all(isinstance(v,str) and safe(root,v) for v in r['unrelated_changes']),'invalid unrelated-change summary')
    version(r['from_version']);version(r['to_version']);datetime.datetime.fromisoformat(r['completed'])
    require(re.fullmatch('[0-9a-f]{40,64}',r['target_commit']) and isinstance(r['git_checkpoints'],list) and all(re.fullmatch('[0-9a-f]{40,64}',v) for v in r['git_checkpoints']),'invalid checkpoint receipt')
    for k in ('plan_sha256','engine_sha256'):require(re.fullmatch('[0-9a-f]{64}',r[k]),'invalid receipt digest')
    a=r['authorization'];require(set(a)=={'record','sha256'} and a['record']=='_Axis/Logs/'+U.name+'.md','invalid receipt authority')
    auth=read(safe(root,a['record']));require(digest(auth)==a['sha256'],'completed update authority changed')
    require([line for line in auth.decode().splitlines() if line.startswith('engine_sha256:')]==['engine_sha256: '+r['engine_sha256']],'completed engine authority differs')
    require(re.fullmatch(r'_Trash/\d{4}-\d{2}-\d{2}--Update-'+re.escape(U.name),r['trash']),'invalid update Trash path')
    if 'harmonization_sha256' in r:require(digest(read(safe(U,'harmonization.json')))==r['harmonization_sha256'],'harmonization result changed')
    return r

def valid_reconciled(v,outcome):
    require(outcome=='consumed' and isinstance(v,dict) and v,'invalid reconciliation binding')
    for n,b in v.items():
        require(reconcilable(n),'invalid reconciliation binding')
        require(isinstance(b,dict) and set(b)-{'path'}=={'sha256','bytes'} and re.fullmatch('[0-9a-f]{64}',str(b['sha256'])) and type(b['bytes']) is int and b['bytes']>=0,'invalid reconciliation binding')
        # Only a receipt written before the one archive folder binds an archive move, to one of its two older places.
        if 'path' in b:require(n.startswith('_Axis/Followups/') and b['path'] in ('_Axis/Followups/Archive/'+Path(n).name,'_Axis/Archive/Followups/'+Path(n).name),'invalid reconciliation binding')

def reconciled(consumed):
    # Bind each reconciled record to its exact consumed bytes so the adoption checkpoint can commit it.
    out={}
    for n,value in consumed['reconciliation']['records'].items():
        if isinstance(value,dict) and set(value)=={'path','identity'}:out[n]={'path':value['path'],'sha256':value['identity']['sha256'],'bytes':value['identity']['bytes']}
        else:out[n]={'sha256':value['sha256'],'bytes':value['bytes']}
    return out

def retire_temporary(root,sid,tx):
    U=safe(root,'_Axis/Updates/'+tx)
    if not (U/'recovery.json').exists():return None
    E=recovery_directory(root,tx)
    if (U/'completed.json').exists():r=completed_temporary(root,U)
    else:
        E,s,p=load(root,tx);require(state(root,E,s,p)=='closed','unfinished update recovery is protected')
        r={'schema':2,'transaction':tx,'session':sid,'from_version':p['from_version'],'to_version':p['to_version'],'target_commit':p['source']['commit'],'plan_sha256':s['plan_sha256'],'authorization':{k:p['authorization'][k] for k in ('record','sha256')},'engine_sha256':s['engine_sha256'],'git_checkpoints':sorted(set(s.get('git_before',{}).values())),'unrelated_changes':parse(read(E/'consumed.json')).get('unrelated_changes',[]) if (E/'consumed.json').exists() else [],'outcome':'consumed' if (E/'consumed.json').exists() else 'rolled-back','completed':datetime.datetime.now(datetime.timezone.utc).isoformat(),'trash':'_Trash/'+datetime.datetime.now(datetime.timezone.utc).date().isoformat()+'--Update-'+tx}
        if (E/'harmonization.json').exists():
            raw=read(E/'harmonization.json');once(U/'harmonization.json',raw);r['harmonization_sha256']=digest(raw)
        # Never on an updater-only step: the still-installed older boot.py reads that receipt and rejects unknown keys.
        if (E/'consumed.json').exists() and not p.get('updater_only'):
            bound=reconciled(parse(read(E/'consumed.json')))
            if bound:valid_reconciled(bound,'consumed');r['reconciled']=bound
        once(U/'completed.json',r)
    dest=safe(root,r['trash'])
    if E.exists():
        E,start,plan=load(root,tx);require(state(root,E,start,plan)=='closed' and start['plan_sha256']==r['plan_sha256'],'recovery is unfinished or differs from completion receipt')
        require(not dest.exists(),'update retirement destination occupied');dest.parent.mkdir(exist_ok=True);os.rename(E,dest);syncdir(dest.parent)
    # A swept Trash directory is allowed only after the durable completion receipt.
    require(not E.exists(),'update recovery retirement incomplete');return {'transaction':tx,'trash':r['trash'],'outcome':r['outcome']}

def load(root,tx):
    require(re.fullmatch(ID,tx),'invalid transaction ID');E=recovery_directory(root,tx);s=parse(read(safe(E,'start.json')));p=s['plan'];require(s['schema']==1 and s['transaction']==tx and digest(encode(p))==s['plan_sha256'],'invalid transaction start');evidence(root,E,s,p);return E,s,p

def evidence(root,E,s,p):
    require(re.fullmatch(ID,s['session']) and re.fullmatch('[0-9a-f]{48}',s['token']),'invalid transaction owner')
    closed=(E/'consumed.json').exists() or (E/'rollback.json').exists() and (E/'released.json').exists()
    authorization(root,p,read(safe(E,'authorization.md')) if closed else None,s['engine_sha256'])
    require(digest(read(safe(E,'authorization.md')))==p['authorization']['sha256'],'frozen authorization changed')
    require(digest(read(safe(E,'engine.py')))==s['engine_sha256'],'frozen engine changed')
    allowed={'start.json','engine.py','authorization.md','prepared.json','barrier-intent.json','barrier-result.json','rollback-intent.json','rollback.json','complete.json','ready.json','release-intent.json','released.json','consumed.json','reconciliation-start.json','harmonizer.py','harmonization.json'}
    ready=(E/'prepared.json').exists()
    if ready:require(parse(read(safe(E,'prepared.json')))=={'plan_sha256':s['plan_sha256']},'prepared receipt changed')
    for i,v in enumerate(ordered(p),1):
        for side in ('before','after'):
            n=f'{side}-{i:04d}.bin';expected=v[side]
            if expected is not None:
                if side=='before' and str(i) in s.get('git_before',{}):
                    before_data(root,E,s,i,v);continue
                allowed.add(n);q=safe(E,n)
                if ready or q.exists():
                    data=read(q);require(digest(data)==expected['sha256'] and len(data)==expected['bytes'],'durable '+side+' evidence changed')
        allowed.update((f'{i:04d}-intent.json',f'{i:04d}-result.json'))
    if p.get('harmonization'):
        require(digest(read(safe(E,'harmonizer.py')))==p['harmonization']['sha256'],'frozen harmonizer changed')
    for q in E.iterdir():
        if q.name=='harmonization' and p.get('harmonization'):
            require(q.is_dir() and not q.is_symlink(),'unsafe harmonization journal')
            for child in q.iterdir():
                require(child.name in {'plan.json','result.json','scan.pending'} or re.fullmatch(r'scan-[0-9a-f]{64}\.json',child.name) or re.fullmatch(r'[0-9]+\.(before|after|pending|done|restore)',child.name),'unknown harmonization evidence')
                if child.name.endswith('.pending') and child.lstat().st_nlink==2:
                    unit=parse(read(q/'plan.json'));op=next((v for v in unit['operations'] if str(v['index'])+'.pending'==child.name),None)
                    require(op is not None and not child.is_symlink() and child.is_file(),'unsafe pending publication')
                    target=root/op['target'];require(not target.is_symlink() and target.is_file() and child.samefile(target) and digest(child.read_bytes())==op['after']['sha256'],'unowned pending publication link')
                else:read(child)
            continue
        require(finder(q) or q.name in allowed and safe(E,q.name).is_file(),'unknown transaction evidence')

def barrier(root,E,s,create=False):
    d=safe(root,'_Axis/Flags/starting.lock');flag=safe(root,'_Axis/Flags/starting');owner=encode({'kind':'update','transaction':s['transaction'],'session':s['session'],'token':s['token']})
    if create:
        require(not d.exists() and (not flag.exists() or not read(flag).strip() or read(flag).splitlines()[0]==b'cleared'),'startup admission occupied')
        once(E/'barrier-intent.json',{'owner_sha256':digest(owner),'session':s['session']});d.mkdir();once(d/'OWNER',owner)
        replace(flag,(s['session']+'\n').encode(),0o644);once(E/'barrier-result.json',{'outcome':'held','inode':d.stat().st_ino})
    else:
        require(d.is_dir() and read(safe(d,'OWNER'))==owner and read(flag).splitlines()[0].decode()==s['session'],'update admission ownership lost')
    return d,flag,owner

def release_barrier(root,E,s,fault):
    d=safe(root,'_Axis/Flags/starting.lock');flag=safe(root,'_Axis/Flags/starting')
    held=parse(read(safe(E,'barrier-result.json'))) if (E/'barrier-result.json').exists() else None
    owner=encode({'kind':'update','transaction':s['transaction'],'session':s['session'],'token':s['token']})
    intent={'plan_sha256':s['plan_sha256'],'owner_sha256':digest(owner),'inode':held['inode'] if held else None}
    if (E/'release-intent.json').exists():require(parse(read(safe(E,'release-intent.json')))==intent,'release intent changed')
    else:once(E/'release-intent.json',intent)
    fault('after-release-intent')
    cleared=not flag.exists() or not read(flag).strip() or read(flag).splitlines()[0]==b'cleared'
    if not d.exists():require(cleared,'foreign startup state');return
    require(held is not None and d.stat().st_ino==held['inode'],'replacement admission directory')
    own=safe(d,'OWNER')
    if own.exists():
        require(read(own)==owner and (cleared or read(flag).splitlines()[0].decode()==s['session']),'release ownership lost')
        if not cleared:replace(flag,b'cleared\n',0o644)
        fault('after-barrier-clear');require(read(own)==owner,'barrier owner changed');own.unlink();syncdir(d);fault('after-owner-remove')
    else:require(cleared and not list(d.iterdir()),'incomplete release ownership')
    d.rmdir();syncdir(d.parent);fault('after-barrier-remove')


def journal(E,s,p):
    for i,v in enumerate(ordered(p),1):
        intent=E/f'{i:04d}-intent.json';result=E/f'{i:04d}-result.json'
        if intent.exists():require(parse(read(intent))=={'index':i,'change':v,'plan_sha256':s['plan_sha256']},'changed write intent')
        if result.exists():require(intent.exists() and parse(read(result))=={'index':i,'path':v['path'],'identity':v['after']},'changed write result')


    def receipt(name,expected):
        q=E/(name+'.json')
        if q.exists():require(parse(read(q))==expected,name+' receipt changed')
        return q.exists()
    pin=s['plan_sha256'];owner=encode({'kind':'update','transaction':s['transaction'],'session':s['session'],'token':s['token']})
    receipt('barrier-intent',{'owner_sha256':digest(owner),'session':s['session']})
    held=None
    if (E/'barrier-result.json').exists():
        held=parse(read(E/'barrier-result.json'));require(set(held)=={'outcome','inode'} and held['outcome']=='held' and type(held['inode']) is int and held['inode']>0 and (E/'barrier-intent.json').exists(),'invalid barrier receipt')
    complete=receipt('complete',{'schema':1,'plan_sha256':pin,'target_commit':p['source']['commit'],'writes':len(p['changes'])})
    if complete:require((E/'prepared.json').exists() and held is not None and all((E/f'{i:04d}-result.json').exists() for i in range(1,len(p['changes'])+1)),'completion lacks full journal')
    receipt('rollback-intent',{'plan_sha256':pin})
    rolled=receipt('rollback',{'schema':1,'plan_sha256':pin,'outcome':'restored'})
    if rolled:require((E/'rollback-intent.json').exists(),'rollback lacks intent')
    ready=receipt('ready',{'plan_sha256':pin,'target_commit':p['source']['commit'],'shutdown_required':not p.get('updater_only')})
    if ready:require(complete and not rolled,'ready lacks successful completion')
    releasing=receipt('release-intent',{'plan_sha256':pin,'owner_sha256':digest(owner),'inode':held['inode'] if held else None})
    released=receipt('released',{'plan_sha256':pin,'outcome':'admission released'})
    if released:require(releasing and (ready or rolled),'release lacks terminal prerequisites')
    if (E/'reconciliation-start.json').exists():
        phase=parse(read(E/'reconciliation-start.json'));require(set(phase)=={'schema','transaction','session','plan_sha256','records'} and phase['schema']==1 and phase['transaction']==s['transaction'] and phase['plan_sha256']==pin and re.fullmatch(ID,phase['session']) and phase['session']!=s['session'] and ready and released and not rolled and set(phase['records'])==set(p['reconciliation']),'invalid reconciliation phase')
        for n,value in phase['records'].items():
            valid_identity(value);require(value is not None,'missing pre-reconciliation identity')
            if n in p['preserved']:require(value==p['preserved'][n],'preservation phase binding changed')
    if (E/'consumed.json').exists():
        r=parse(read(E/'consumed.json'));require(set(r)-{'unrelated_changes','updater_only','harmonization'}=={'schema','transaction','session','plan_sha256','target_commit','reconciliation','consumed'} and r.get('updater_only',False)==bool(p.get('updater_only')) and isinstance(r.get('unrelated_changes',[]),list) and r['schema']==1 and r['transaction']==s['transaction'] and r['plan_sha256']==pin and r['target_commit']==p['source']['commit'] and re.fullmatch(ID,r['session']) and (r['session']!=s['session'] or p.get('updater_only') is True) and ready and released and not rolled,'invalid consumption chain')
        datetime.datetime.fromisoformat(r['consumed']);rec=r['reconciliation'];require(set(rec)=={'schema','transaction','target_commit','records'} and rec['schema']==1 and rec['transaction']==s['transaction'] and rec['target_commit']==p['source']['commit'] and set(rec['records'])==set(p['reconciliation']),'invalid consumed reconciliation')
        for n,value in rec['records'].items():
            if 'archive_to' in p['reconciliation'][n]:
                # A plan written before the one archive folder: its consumed archive move is read as history.
                require(isinstance(value,dict) and set(value)=={'path','identity'} and value['path']==p['reconciliation'][n]['archive_to'],'invalid consumed archive identity');value=value['identity']
            valid_identity(value);require(value is not None,'missing consumed record identity')
        if set(p['preserved'])&set(p['reconciliation']) or any('archive_to' in r for r in p['reconciliation'].values()):require((E/'reconciliation-start.json').exists(),'consumption lacks preservation transition')

def harmonization_view(root,E,p):
    h=p.get('harmonization')
    if not h or not (E/'harmonization/result.json').exists():return p
    result=parse(read(E/'harmonization/result.json'))
    require(result.get('status')=='best-effort-complete','unfinished optional repair')
    if result.get('outcome') in ('skipped','restored'):return p
    unit=parse(read(E/'harmonization/plan.json'));effective=parse(encode(p))
    blocked={v['path'] for v in p['changes']}|set(p['reconciliation'])|{p['authorization']['record']}
    for op in unit['operations']:
        n=op['source'];target=op['target']
        require(n not in blocked and target not in blocked and all(v.split('/')[0] in ('_Axis','_Memos','_Wiki','_Dev') or any(v in places[:2] for places in PLACES) for v in (n,target)),'repair exceeds reconciliation scope')
        valid_identity(op['before']);valid_identity(op['after'])
        require((E/'harmonization'/(str(op['index'])+'.done')).is_file(),'repair lacks completion')
        require(identity(safe(root,target))==op['after'] and (n==target or not safe(root,n).exists()),'harmonized record changed')
        if n in effective['preserved']:effective['preserved'][n]=op['after'] if n==target else None
        if target in effective['preserved'] and target!=n:require(effective['preserved'][target] in (None,op.get('target_before')),'repair overwrote preserved destination')
    return effective

def harmonize_adoption(root,E,s,p,sid):
    if not p.get('harmonization'):return None
    require(digest(read(E/'harmonizer.py'))==p['harmonization']['sha256'],'frozen harmonizer changed')
    spec=importlib.util.spec_from_file_location('axis_frozen_adoption_harmonizer',E/'harmonizer.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    exclude={v['path'] for v in p['changes']}|set(p['reconciliation'])|{p['authorization']['record']}
    def guard():lease(root,sid,True)
    result=module.run(root,E/'harmonization',guard,exclude)
    result=dict(result,transaction=s['transaction'],target_version=p['to_version'],target_commit=p['source']['commit'],plan_sha256=s['plan_sha256'],plan_scope_sha256=plan_scope(p),engine_sha256=s['engine_sha256'],helper_sha256=p['harmonization']['sha256'])
    if not (E/'harmonization.json').exists():once(E/'harmonization.json',result)
    require(parse(read(E/'harmonization.json'))==result,'harmonization result changed')
    return result

def state(root,E,s,p):
    journal(E,s,p)
    if (E/'consumed.json').exists():
        r=parse(read(E/'consumed.json'));require(r['transaction']==s['transaction'] and r['plan_sha256']==s['plan_sha256'] and r['target_commit']==p['source']['commit'] and (E/'ready.json').exists(),'invalid consumption receipt');return 'closed'
    if (E/'rollback.json').exists():
        require(parse(read(E/'rollback.json'))['plan_sha256']==s['plan_sha256'],'invalid rollback receipt')
        if (E/'released.json').exists():return 'closed'
        require(live(root,p,'before') and preserved(root,p),'rolled-back state drift');return 'rolled-back'
    if (E/'complete.json').exists():
        require(parse(read(E/'complete.json'))=={'schema':1,'plan_sha256':s['plan_sha256'],'target_commit':p['source']['commit'],'writes':len(p['changes'])},'invalid completion')
        require(all((E/f'{i:04d}-result.json').is_file() for i in range(1,len(p['changes'])+1)),'incomplete journal')
        if (E/'released.json').exists():adopted(root,harmonization_view(root,E,p),(E/'reconciliation-start.json').exists())
        else:after(root,p,(E/'reconciliation-start.json').exists())
        return 'ready' if (E/'ready.json').exists() and (E/'released.json').exists() else 'complete'
    if (E/'barrier-intent.json').exists() or list(E.glob('*-intent.json')):return 'interrupted'
    return 'prepared' if (E/'prepared.json').exists() else 'preparing'

# Legacy accepted transactions retain only small receipts, including the newest release.
# New transactions retire their protected temporary payload after verified completion.
KEPT=('authorization.md','complete.json','ready.json','released.json','consumed.json','reconciliation-start.json')
def compacted(E):
    c=parse(read(safe(E,'compacted.json')))
    require(set(c)=={'schema','transaction','session','compacted','plan_sha256','from_version','to_version','target_commit','authorization_sha256','kept','removed','removed_sha256'} and c['schema']==1 and c['transaction']==E.name and re.fullmatch(ID,c['session']),'invalid compaction receipt')
    datetime.datetime.fromisoformat(c['compacted']);version(c['from_version']);version(c['to_version'])
    require(isinstance(c['removed'],list) and digest(encode(c['removed']))==c['removed_sha256'],'compaction manifest changed')
    removed={}
    for v in c['removed']:
        require(isinstance(v,dict) and set(v)=={'name','sha256','bytes'} and isinstance(v['name'],str) and '/' not in v['name'] and v['name'] not in KEPT+('compacted.json',) and re.fullmatch('[0-9a-f]{64}',str(v['sha256'])) and type(v['bytes']) is int,'invalid compaction manifest');removed[v['name']]=v
    require(isinstance(c['kept'],list) and set(c['kept'])<=set(KEPT) and {'authorization.md','ready.json','released.json','consumed.json'}<=set(c['kept']),'invalid kept receipts')
    for q in E.iterdir():
        if finder(q) or q.name=='compacted.json' or q.name in c['kept']:continue
        # A leftover of an interrupted compaction is allowed only with its recorded exact bytes; compact finishes it.
        v=removed.get(q.name);require(v is not None,'unknown transaction evidence');data=read(safe(E,q.name));require(digest(data)==v['sha256'] and len(data)==v['bytes'],'compacted evidence changed')
    for n in c['kept']:read(safe(E,n))
    r=parse(read(safe(E,'consumed.json')));require(r['transaction']==E.name and r['plan_sha256']==c['plan_sha256'] and r['target_commit']==c['target_commit'],'compacted consumption receipt differs')
    require(parse(read(safe(E,'ready.json')))['plan_sha256']==c['plan_sha256'] and parse(read(safe(E,'released.json')))=={'plan_sha256':c['plan_sha256'],'outcome':'admission released'},'compacted release receipts differ')
    require(digest(read(safe(E,'authorization.md')))==c['authorization_sha256'],'compacted authorization changed')
    return c

def history(root):
    """Consumed transactions as (ID, to_version, compacted), oldest first; other entries are left to inspect()."""
    out=[];U=safe(root,'_Axis/Updates')
    for E in sorted(U.iterdir()) if U.exists() else []:
        if not E.is_dir() or E.is_symlink() or not re.fullmatch(ID,E.name) or not (E/'consumed.json').exists():continue
        if (E/'compacted.json').exists():out.append((E.name,compacted(E)['to_version'],True))
        else:
            _,s,p=load(root,E.name);out.append((E.name,p['to_version'],False))
    return out

def compact(root,sid,tx):
    require(re.fullmatch(ID,tx),'invalid transaction ID');E=safe(root,'_Axis/Updates/'+tx);require(E.is_dir(),'unknown transaction')
    require(inspect(root)['state']=='none','an unconsumed update exists; compact only when every update is closed')
    done=history(root);require(done,'no consumed transaction');newest=done[-1][1]
    mine=[h for h in done if h[0]==tx];require(mine,'only a consumed transaction can be compacted')
    # User-approved 3.08: accepted updates no longer retain historical rollback payload.
    if (E/'compacted.json').exists():
        c=compacted(E);left=[v['name'] for v in c['removed'] if (E/v['name']).exists()]
        if not left:return None
    else:
        E,s,p=load(root,tx);require(state(root,E,s,p)=='closed' and (E/'consumed.json').exists(),'only a consumed transaction can be compacted')
        kept=sorted(n for n in KEPT if (E/n).exists())
        removed=[{'name':q.name,'sha256':digest(read(safe(E,q.name))),'bytes':len(read(safe(E,q.name)))} for q in sorted(E.iterdir()) if q.name not in kept and not finder(q)]
        c={'schema':1,'transaction':tx,'session':sid,'compacted':datetime.datetime.now(datetime.timezone.utc).isoformat(),'plan_sha256':s['plan_sha256'],'from_version':p['from_version'],'to_version':p['to_version'],'target_commit':p['source']['commit'],'authorization_sha256':digest(read(safe(E,'authorization.md'))),'kept':kept,'removed':removed,'removed_sha256':digest(encode(removed))}
        once(E/'compacted.json',c);left=[v['name'] for v in removed]
    for n in left:safe(E,n).unlink()
    syncdir(E);compacted(E);require(not any((E/v['name']).exists() for v in c['removed']),'compaction incomplete')
    return {'transaction':tx,'removed':len(c['removed']),'bytes':sum(v['bytes'] for v in c['removed'])}

def compact_older(root,sid):
    done=history(root);newest=done[-1][1] if done else None
    # Also finishes an interrupted compaction (receipt written, some recorded files still present).
    return [r for r in (compact(root,sid,tx) for tx,to,packed in done) if r]

def inspect(root):
    U=safe(root,'_Axis/Updates')
    if not U.exists():return {'state':'none','next_action':'ordinary startup'}
    pending=[]
    for E in sorted(U.iterdir()):
        if E.name in ('.gitkeep','operation.lck') or finder(E):continue
        require(E.is_dir() and re.fullmatch(ID,E.name),'unknown update evidence')
        if (E/'compacted.json').exists():compacted(E);continue
        if (E/'completed.json').exists():completed_temporary(root,E);continue
        tx=E.name;E,s,p=load(root,tx);value=state(root,E,s,p)
        if value!='closed':pending.append((tx,value))
    require(len(pending)<=1,'multiple unconsumed updates')
    if not pending:return {'state':'none','next_action':'ordinary startup'}
    tx,value=pending[0];actions={'preparing':'owner aborts before apply','prepared':'owner applies or rolls back','interrupted':'owner or quiescent recovery restores exact preimages','rolled-back':'owner releases admission','complete':'owner verifies and finishes shutdown','ready':'fresh admitted Main reconciles and consumes before ordinary context'}
    return {'transaction':tx,'state':value,'next_action':actions[value]}

@contextmanager
def operation(root):
    U=safe(root,'_Axis/Updates');U.mkdir(exist_ok=True);p=safe(U,'operation.lck');fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        require(os.fstat(fd).st_nlink==1 and stat.S_ISREG(os.fstat(fd).st_mode),'unsafe update lock')
        # flock contention reads as EACCES on macOS SMB mounts (SMB lab, 2026-10-04).
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except (BlockingIOError,PermissionError):require(False,'update operation in progress')
        yield
    finally:os.close(fd)

def merge_clear(root):
    # Inspect data only: updater-only bootstrap must not execute a target merge engine.
    for name in ('_Axis/Flags/merge-pending','_Axis/Merges/retired.json'):
        q=safe(root,name);require(not os.path.lexists(q),'finish the merge before updating; retired sources cannot update')
    folder=safe(root,'_Axis/Merges')
    if not folder.exists():return
    require(folder.is_dir(),'invalid merge journal folder');entries=list(folder.iterdir());require(len(entries)<=1000,'merge journal bound')
    for item in entries:
        if item.name=='.gitkeep':continue
        require(re.fullmatch(ID,item.name),'invalid merge journal identity');tx=safe(root,'_Axis/Merges/'+item.name);require(tx.is_dir(),'invalid merge journal')
        require(not (tx/'recovery.json').exists() or (tx/'validated.json').exists() or (tx/'aborted.json').exists(),'first combined startup must validate the merge before updating')
        terminal=0
        for name,field in (('aborted.json','restored'),('retired.json','source_preserved')):
            q=safe(root,'_Axis/Merges/'+item.name+'/'+name)
            if q.exists():
                require(q.stat().st_size<=4096,'oversized merge receipt');value=parse(read(q));require(value.get('schema')==1 and value.get('transaction')==item.name and value.get(field) is True,'invalid merge receipt');terminal+=1
        require(terminal==1,'finish incomplete or conflicting merge before updating')

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=('classify','prepare','apply','inspect','rollback','release','finish-updater','begin-reconcile','consume','compact','retire','manifest'));p.add_argument('--root',required=True);p.add_argument('--plan');p.add_argument('--session');p.add_argument('--transaction');p.add_argument('--token');p.add_argument('--fault');p.add_argument('--reconciliation');a=p.parse_args();root=Path(a.root).absolute();require(root==root.resolve() and root.is_dir(),'canonical root required')
    def localarg(name):
        q=Path(name).absolute();require(q.is_relative_to(root),'input outside project');return safe(root,q.relative_to(root).as_posix())
    if a.action in ('classify','prepare'):plan=parse(read(localarg(a.plan)))
    if a.action=='classify':print(json.dumps(classification(plan),sort_keys=True));return
    if a.action=='inspect':print(json.dumps(inspect(root),sort_keys=True));return
    if a.action=='manifest':
        # Read-only: --root names a staged release tree, never the live project.
        r=manifest_presence(root);print(json.dumps(r,sort_keys=True));require(not r['stop'],'absent Manifest path: '+'; '.join(v['path']+' ('+v['reason']+')' for v in r['stop']));return
    merge_clear(root);require(a.session and a.transaction,'session and transaction required')
    if a.action=='prepare':
        # The look, before the lease reads the Settings by the same rule and before anything is written.
        blocked=config_look(root)['conflicts'];require(not blocked,'the project files cannot move to _Instructions/: '+'; '.join(c['advice'] for c in blocked)+'. Nothing was written; prepare the update again afterwards')
    lease(root,a.session,a.action in ('begin-reconcile','consume','retire'))
    with operation(root):
        lease(root,a.session,a.action in ('begin-reconcile','consume','retire'))
        if a.action=='prepare':
            validate_plan(root,plan);require(live(root,plan,'before'),'local state changed');require(inspect(root)['state']=='none','unconsumed update exists');require(re.fullmatch(ID,a.transaction) and a.transaction==Path(plan['authorization']['record']).stem,'transaction must use scoped authorization Event identity');U=safe(root,'_Axis/Updates/'+a.transaction);require(not U.exists(),'transaction exists');U.mkdir();E=safe(root,'_Temp/Update-'+a.transaction);require(not E.exists(),'temporary recovery collision');once(U/'recovery.json',{'schema':2,'transaction':a.transaction,'path':'_Temp/Update-'+a.transaction});E.mkdir();token=secrets.token_hex(24);s={'schema':1,'git_before':git_before(root,plan),'transaction':a.transaction,'session':a.session,'token':token,'plan':plan,'plan_sha256':digest(encode(plan)),'engine_sha256':digest(Path(__file__).read_bytes()),'started':datetime.datetime.now(datetime.timezone.utc).isoformat()};once(E/'start.json',s);once(E/'engine.py',Path(__file__).read_bytes());once(E/'authorization.md',authorization(root,plan))
            if plan.get('harmonization'):once(E/'harmonizer.py',read(safe(root,plan['harmonization']['helper'])))
            for i,v in enumerate(ordered(plan),1):
                if v['before'] is not None and str(i) not in s['git_before']:once(E/f'before-{i:04d}.bin',read(safe(root,v['path'])))
                if v['after'] is not None:once(E/f'after-{i:04d}.bin',read(safe(root,v['staged'])))
            require(live(root,plan,'before') and preserved(root,plan),'state changed while preparing');once(E/'prepared.json',{'plan_sha256':s['plan_sha256']});print(json.dumps({'transaction':a.transaction,'token':token,'state':'prepared','engine':str(E/'engine.py')}));return
        if a.action=='compact':r=compact(root,a.session,a.transaction);print(json.dumps({'state':'compacted',**(r or {'already_compacted':True})}));return
        if a.action=='retire':
            result=retire_temporary(root,a.session,a.transaction);print(json.dumps({'state':'retired','result':result}));return
        U=safe(root,'_Axis/Updates/'+a.transaction)
        if (U/'completed.json').exists():
            r=completed_temporary(root,U);retire_temporary(root,a.session,a.transaction);require(a.action in ('consume','finish-updater','release'),'completed update has no recovery action');print(json.dumps({'state':r['outcome'],'already_consumed':r['outcome']=='consumed'}));return
        E,s,plan=load(root,a.transaction);journal(E,s,plan)
        if a.action in ('begin-reconcile','consume') and not (E/'consumed.json').exists():
            # Only a plan written before the one archive folder moves a record; its own frozen engine finishes it.
            require(not any('archive_to' in r for r in plan['reconciliation'].values()),'this plan moves an archived Follow-Up: reconcile it with its own frozen engine')
        if a.action not in ('begin-reconcile','consume'):
            require(s['session']==a.session and s['token']==a.token,'not the transaction owner');require(digest(Path(__file__).read_bytes())==s['engine_sha256'],'use the verified frozen transaction engine')
        def fault(point):
            if a.fault==point:
                require(a.action in ('apply','release','consume') and read(safe(root,'_Temp/disposable-update-fixture'))==b'disposable\n' and root.is_relative_to(Path(tempfile.gettempdir()).resolve()),'faults require disposable fixture');os._exit(73)
        if a.action=='apply':
            require(not (E/'rollback.json').exists() and not (E/'ready.json').exists(),'terminal update cannot apply')
            if (E/'complete.json').exists():after(root,plan);print(json.dumps({'state':'complete'}));return
            require((E/'prepared.json').exists() and not (E/'barrier-intent.json').exists(),'interrupted preparation/apply requires recovery');validate_plan(root,plan);require(live(root,plan,'before'),'local state changed');barrier(root,E,s,True)
            for i,v in enumerate(ordered(plan),1):
                lease(root,a.session);barrier(root,E,s);q=safe(root,v['path']);require(identity(q)==v['before'],'local state changed before write');data=read(E/f'after-{i:04d}.bin') if v['after'] is not None else None
                if data is not None:require(digest(data)==v['after']['sha256'] and len(data)==v['after']['bytes'],'durable payload drift')
                once(E/f'{i:04d}-intent.json',{'index':i,'change':v,'plan_sha256':s['plan_sha256']});fault(f'after-intent-{i}');replace(q,data,v['after']['mode'] if v['after'] else 0);fault(f'after-write-{i}');require(identity(q)==v['after'],'postimage mismatch');once(E/f'{i:04d}-result.json',{'index':i,'path':v['path'],'identity':v['after']});fault(f'after-result-{i}')
            after(root,plan);fault('before-complete');once(E/'complete.json',{'schema':1,'plan_sha256':s['plan_sha256'],'target_commit':plan['source']['commit'],'writes':len(plan['changes'])});fault('after-complete');print(json.dumps({'state':'complete'}));return
        if a.action=='rollback':
            require(not (E/'ready.json').exists() and not (E/'consumed.json').exists(),'released success cannot roll back');require(preserved(root,plan),'preserved state changed')
            for i,v in enumerate(ordered(plan),1):
                current=identity(safe(root,v['path']));require(current in (v['before'],v['after']),'third-value source; no recovery writes')
                if current!=v['before'] and v['before'] is not None:
                    b=before_data(root,E,s,i,v)
            if (E/'rollback.json').exists():require(live(root,plan,'before'),'recovered state drift');print(json.dumps({'state':'rolled-back'}));return
            if (E/'barrier-result.json').exists():barrier(root,E,s)
            if not (E/'rollback-intent.json').exists():once(E/'rollback-intent.json',{'plan_sha256':s['plan_sha256']})
            for i,v in reversed(list(enumerate(ordered(plan),1))):
                lease(root,a.session);q=safe(root,v['path']);current=identity(q);require(current in (v['before'],v['after']),'third-value during recovery')
                if current!=v['before']:replace(q,before_data(root,E,s,i,v) if v['before'] else None,v['before']['mode'] if v['before'] else 0)
            require(live(root,plan,'before') and preserved(root,plan),'rollback verification failed');once(E/'rollback.json',{'schema':1,'plan_sha256':s['plan_sha256'],'outcome':'restored'});print(json.dumps({'state':'rolled-back'}));return
        if a.action=='release':
            value=state(root,E,s,plan);require(value in ('complete','ready','rolled-back','closed'),'transaction not ready to release')
            if (E/'consumed.json').exists():raise ValueError('consumed transaction has no old-owner action')
            if (E/'rollback.json').exists():require(live(root,plan,'before'),'rollback changed before release')
            else:
                after(root,plan)
                if not (E/'ready.json').exists():once(E/'ready.json',{'plan_sha256':s['plan_sha256'],'target_commit':plan['source']['commit'],'shutdown_required':not plan.get('updater_only')})
            release_barrier(root,E,s,fault)
            if not (E/'released.json').exists():once(E/'released.json',{'plan_sha256':s['plan_sha256'],'outcome':'admission released'})
            rolled=(E/'rollback.json').exists()
            if rolled:retire_temporary(root,a.session,a.transaction)
            print(json.dumps({'state':'rolled-back' if rolled else 'ready','shutdown_required':not rolled}));return
        if a.action=='begin-reconcile':
            if (E/'harmonization').exists():harmonize_adoption(root,E,s,plan,a.session)
            require(a.session!=s['session'],'fresh Main required for reconciliation');value=state(root,E,s,plan);require(value=='ready','ready handoff required')
            if (E/'reconciliation-start.json').exists():print(json.dumps({'state':'reconciling','already_started':True}));return
            adopted(root,harmonization_view(root,E,plan));records={n:identity(safe(root,n)) for n in plan['reconciliation']};require(all(v is not None for v in records.values()),'missing pre-reconciliation record')
            once(E/'reconciliation-start.json',{'schema':1,'transaction':s['transaction'],'session':a.session,'plan_sha256':s['plan_sha256'],'records':records});print(json.dumps({'state':'reconciling','already_started':False}));return
        if a.action=='finish-updater':
            # The owner closes its own updater-only step: nothing was reconciled because no project record changed.
            require(plan.get('updater_only') is True,'finish-updater applies only to an updater-only step');value=state(root,E,s,plan)
            if (E/'consumed.json').exists():retire_temporary(root,a.session,a.transaction);print(json.dumps({'state':'consumed','already_consumed':True}));return
            require(value=='ready','released updater step required')
            once(E/'consumed.json',{'schema':1,'transaction':a.transaction,'session':a.session,'plan_sha256':s['plan_sha256'],'target_commit':plan['source']['commit'],'reconciliation':{'schema':1,'transaction':a.transaction,'target_commit':plan['source']['commit'],'records':{}},'updater_only':True,'consumed':datetime.datetime.now(datetime.timezone.utc).isoformat()})
            retire_temporary(root,a.session,a.transaction)
            print(json.dumps({'state':'consumed','already_consumed':False,'updater_only':True,'next':'plan the rest of the update with the updater now installed'}));return
        require(a.action=='consume','unknown action')
        if (E/'harmonization').exists() and not (E/'consumed.json').exists():harmonize_adoption(root,E,s,plan,a.session)
        value=state(root,E,s,plan)
        if (E/'consumed.json').exists():retire_temporary(root,a.session,a.transaction);print(json.dumps({'state':'consumed','already_consumed':True}));return
        require(value=='ready' and a.session!=s['session'],'fresh ready transaction required');rec=parse(read(localarg(a.reconciliation)));require(set(rec)=={'schema','transaction','target_commit','records'} and rec['schema']==1 and rec['transaction']==a.transaction and rec['target_commit']==plan['source']['commit'] and set(rec['records'])==set(plan['reconciliation']),'inexact reconciliation')
        for n,rules in plan['reconciliation'].items():
            q=safe(root,n);expected=rec['records'][n]
            require(identity(q)==expected,'reconciliation record changed');text=read(q).decode();require(all(v in text for v in rules['contains']) and not any(v in text for v in rules['absent']),'project reconciliation incomplete')
        if set(plan['preserved'])&set(plan['reconciliation']):require((E/'reconciliation-start.json').exists(),'begin reconciliation before changing preserved records')
        unrelated=adopted(root,harmonization_view(root,E,plan),(E/'reconciliation-start.json').exists())
        harmonization=harmonize_adoption(root,E,s,plan,a.session)
        adopted(root,harmonization_view(root,E,plan),(E/'reconciliation-start.json').exists())
        fault('before-consumed');once(E/'consumed.json',{'schema':1,'transaction':a.transaction,'session':a.session,'plan_sha256':s['plan_sha256'],'target_commit':plan['source']['commit'],'reconciliation':rec,'unrelated_changes':unrelated,'harmonization':harmonization,'consumed':datetime.datetime.now(datetime.timezone.utc).isoformat()});fault('after-consumed')
        try:packed={'temporary_recovery':retire_temporary(root,a.session,a.transaction),'compacted':compact_older(root,a.session)}
        except (ValueError,OSError,KeyError,TypeError) as e:packed={'compaction_error':str(e)}
        print(json.dumps({'state':'consumed','already_consumed':False,'unrelated_changes':unrelated,'harmonization':harmonization,**packed}))

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,TypeError,IndexError,UnicodeError) as e:print('Update stopped: '+str(e),file=sys.stderr);raise SystemExit(2)
