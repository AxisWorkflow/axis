#!/usr/bin/env python3
"""Conservative record projection for live files or a historical Git tree. No project writes.

The archive folder ([Settings > Archive Location]) is outside this projection: it is never read,
selected or changed. Git history can still hold the Archive/ folders of earlier releases; a record
there counts as its family's record.
"""
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re

ID = r'[0-9]{4}(?:\.[0-9]{2}){5}\.[0-9]{3}Z'
IDENT = re.compile(r'(?<![\d.])'+ID+r'(?![\d.])')
TEXT = {'.md','.txt','.json','.jsonl','.yaml','.yml','.toml','.csv','.tsv','.sh','.py','.js','.ts','.html','.pl','.xml','.ini','.conf'}
INDEXES = {'_Instructions/TASKS.md':'Tasks','_Config/TASKS.md':'Tasks','_Axis/TASKS.md':'Tasks','_Axis/SNAPSHOTS.md':'Snapshots'}
POINT = {'Logs','Snapshots','Audit','CX'}
FAMILIES = POINT|{'Tasks','Followups','Reminders','Ideas','Notes','Messages','Teams','Jobs','Schedules','Submissions','Supervision','Tracking','Memos','Reviews','Status'}
SKIP = {'Secrets','.git','_Temp','_Trash','node_modules','__pycache__'}


def safe_name(path):
    parts=PurePosixPath(path).parts
    return bool(parts) and not path.startswith('/') and '\\' not in path and all(
        p not in SKIP|{'.','..'} and not p.endswith(('_U','_X')) and not PurePosixPath(p).stem.endswith(('_U','_X')) for p in parts)


def utc(value):
    if not re.fullmatch(ID,value or ''):return None
    try:return dt.datetime.strptime(value,'%Y.%m.%d.%H.%M.%S.%fZ').replace(tzinfo=dt.timezone.utc)
    except ValueError:return None


def date(value):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',value):raise ValueError('expected YYYY-MM-DD')
    day=dt.date.fromisoformat(value)
    if day>dt.datetime.now(dt.timezone.utc).date():raise ValueError('future cutoff')
    return dt.datetime.combine(day,dt.time.min,dt.timezone.utc)


def family(path):
    p=PurePosixPath(path);parts=list(p.parts)
    if parts[0]=='_Memos':return 'Memos'
    if parts[0]!='_Axis' or len(parts)<3:return None
    if parts[1]=='Archive':parts.pop(1)  # earlier releases, in Git history
    return parts[1] if len(parts)>=3 and parts[1] in FAMILIES else None


def identity(path):
    name=PurePosixPath(path).name
    if family(path)=='Memos':
        match=re.fullmatch('('+ID+r') - [^/]+[.]md',name)
    else:
        match=re.fullmatch('('+ID+r')[.]md',name)
    return match[1] if match else None


def fields(text):
    # Only the owner's first contiguous metadata block describes its lifecycle.
    result={}
    for line in text.splitlines():
        match=re.fullmatch(r'([a-zA-Z_-]+):[ \t]*(.*)',line)
        if not match:
            if result:break
            continue
        key=match[1].lower()
        if key in result:return {}
        result[key]=match[2].strip()
    return result


def effective(kind, ident, text):
    f=fields(text);state=f.get('status','').casefold()
    if kind in POINT|{'Reviews','Status'}:return utc(ident)
    if kind=='Tasks' and state in ('completed','cancelled') and f.get('created')==ident:
        closed=utc(f.get(state))
        other='cancelled' if state=='completed' else 'completed'
        if closed and closed>=utc(ident) and f.get(other,'N/A')=='N/A':
            return closed
    if kind=='Reminders' and f.get('outcome') in ('acknowledged','completed','cancelled'):return utc(f.get('resolved') or f.get('updated'))
    if kind=='Memos':
        status=re.search(r'^- [*][*]Status:[*][*] (done|superseded)$',text,re.M)
        stamp=re.search(r'^- [*][*]Updated:[*][*] (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) \(UTC([+-]\d{2}:\d{2})\)$',text,re.M)
        if status and stamp:
            return dt.datetime.fromisoformat(stamp[1]+stamp[2]).astimezone(dt.timezone.utc)
    if kind=='Followups' and f.get('outcome','').lower() not in ('','open','pending','n/a'):return utc(f.get('resolved'))
    if kind in ('Ideas','Notes','Supervision','Memos') and state in ('done','superseded','closed','retired','resolved'):
        return utc(f.get('completed') or f.get('resolved') or f.get('updated'))
    return None


def index_view(content,kind,selected):
    sections=re.split(r'(?m)(?=^## )',content)
    out=[]
    for block in sections:
        if kind=='Tasks': ids=re.findall(r'(?m)^created:[ \t]*('+ID+r')[ \t]*$',block)
        else:ids=re.findall(r'(?m)^## ('+ID+r')[ \t]*$',block)
        if len(ids)!=1 or (kind,ids[0]) not in selected:out.append(block)
    return ''.join(out)


def tracking_projection(text,session,boundary):
    lines=text.splitlines(keepends=True)
    rows=[]
    for line in lines:
        match=re.fullmatch('('+ID+') - ('+ID+') - (.+)',line.rstrip('\r\n'))
        if not match or match[2]!=session or not utc(match[1]):
            return text,'unrecognized tracking line'
        rows.append((utc(match[1]),match[3]))
    if not rows:
        return text,'empty tracking evidence'
    if not any(t>=boundary for t,_ in rows):
        if rows[-1][1] != 'DONE [shutdown] shutdown - stopping':
            return text,'session retirement unverified'
        return None,None
    # Keep session context and requests, and the opening intent of each retained scope.
    scopes={scope for t,msg in rows if t>=boundary for scope in re.findall(r'\[([^]]+)\]',msg)}
    kept=[line for line,(t,msg) in zip(lines,rows) if t>=boundary or 'session start' in msg.lower()
          or 'boot version' in msg.lower() or msg.startswith(('ASK ','REPLY '))
          or (msg.startswith('INTENT ') and any('['+scope+']' in msg for scope in scopes))]
    return ''.join(kept),None


def archive_folder(root):
    """Project-relative path of the archive folder when it is inside the project; None when outside or unknown."""
    try:
        spec=importlib.util.spec_from_file_location('axis_archive',Path(__file__).with_name('archive.py'))
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module.archive_inside(root)
    except Exception:
        return None


def in_folder(path,folder):
    return bool(folder) and (path==folder or path.startswith(folder+'/'))


def older_layout(root):
    """A one-line reason while archived records still sit in the older layout of earlier releases; else None.

    The archive migration moves them to the archive folder at the first start after the update."""
    families=('Tasks','Ideas','Notes','Logs','Snapshots','CX','Audit','Reviews','Status','Supervision',
              'Followups','Reminders','Messages','Teams','Jobs','Schedules','Tracking','Submissions')
    places=['_Axis/'+name+'/Archive' for name in families]+['_Memos/Archive','_Axis/Archive','_Axis/ColdStorage']
    for rel in places:
        folder=Path(root)/rel
        if not folder.is_dir():continue
        for _,_,names in os.walk(folder):
            if any(name not in ('.gitkeep','.DS_Store') for name in names):
                return rel+'/ holds records in the archive layout of an earlier release; finish the archive migration first (archive-migrate.py run)'
    return None


def project(contents,cutoff,explicit_holds=(),archive=None):
    """Return path->replacement bytes/None and holds; ambiguous or linked records survive.

    Paths inside the in-project archive folder are left out: never read, selected or changed."""
    contents={p:d for p,d in contents.items() if not in_folder(p,archive)}
    boundary=date(cutoff); holds={}; possible={}; ids={}; documents={}; by_id={}
    held_paths=set(explicit_holds)
    partial={}
    snapshots=sorted(p for p in contents if family(p)=='Snapshots' and identity(p) and '/Archive/' not in p)
    if snapshots:
        held_paths.add(snapshots[-1])
    for path,data in sorted(contents.items()):
        if not safe_name(path): continue
        try:text=data.decode('utf-8')
        except UnicodeError:continue
        documents[path]=text
        kind=family(path); ident=identity(path)
        if not kind or not ident:continue
        pieces=list(PurePosixPath(path).parts)
        if kind in POINT|{'Tasks','Tracking','Notes','Reminders','Followups','Ideas','Reviews','Status','Supervision'}:
            placement=[part for part in pieces[1:-1] if part!='Archive']
            if placement!=[kind] or pieces.count('Archive')>1:
                holds[path]='noncanonical support location'
                continue
        ids[path]=(kind,ident);by_id.setdefault((kind,ident),[]).append(path)
        if kind=='Tracking' and not any(path==h or path.startswith(h.rstrip('/')+'/') for h in held_paths):
            if '_Axis/Agents/'+ident+'.md' in contents:
                holds[path]='session marker present'
                continue
            updated,reason=tracking_projection(text,ident,boundary)
            if reason:holds[path]=reason
            elif updated is None:possible[path]=ident
            elif updated!=text:partial[path]=updated
            continue
        when=effective(kind,ident,text)
        if when is None:
            if utc(ident) and utc(ident)<boundary:holds[path]='open or terminal ownership/date unverified'
            continue
        if when>=boundary:continue
        if any(path==h or path.startswith(h.rstrip('/')+'/') for h in held_paths):
            holds[path]='explicit hold';continue
        possible[path]=ident
    for key,locations in by_id.items():
        if len(locations)>1:
            for path in locations:
                possible.pop(path,None);partial.pop(path,None);holds[path]='duplicate family identity'
    # Index rows can go only when they identify the same terminal record and closure.
    for path,kind in INDEXES.items():
        if path not in documents or kind!='Tasks':continue
        for section in re.split(r'(?m)(?=^## )',documents[path]):
            f=fields(section);key=f.get('created'); record=by_id.get((kind,key),[])
            for name in record:
                if name not in possible:continue
                if effective(kind,key,section)!=effective(kind,key,documents[name]) or f.get('status')!=fields(documents[name]).get('status'):
                    del possible[name];holds[name]='index and detail disagree'
    def indexes():
        chosen={ids[p] for p in possible}
        return {p:index_view(documents[p],kind,chosen) for p,kind in INDEXES.items() if p in documents}
    # References in a newly held record can keep further records. Recompute the surviving indexes each round.
    while True:
        versions={**partial,**indexes()}; retained={}
        for p,original in documents.items():
            if p in possible:continue
            for value in IDENT.findall(versions.get(p,original)):retained.setdefault(value,p)
        remove=[p for p,v in possible.items() if v in retained]
        if not remove:break
        for p in remove:holds[p]='retained reader '+retained[possible.pop(p)]
    # Old Tracking line IDs can be cited independently of the file's session ID.
    for path in list(partial):
        dropped=set(documents[path].splitlines())-set(partial[path].splitlines())
        times={line.split(' - ',1)[0] for line in dropped}
        readers=((n,t) for n,t in documents.items() if n!=path and n not in possible)
        if any(times.intersection(IDENT.findall(t)) for _,t in readers):
            del partial[path]
            holds[path]='retained reader of a Tracking line'
    edits={p:None for p in possible}
    for p,version in {**partial,**indexes()}.items():
        if version!=documents[p]:edits[p]=version.encode()
    return edits,holds


def read_files(root,archive=None):
    """Text files of the project; the in-project archive folder (archive) is not read."""
    contents={}
    for base,dirs,names in os.walk(root,followlinks=False):
        folder=Path(base)
        if folder!=root and ((folder/'.git').exists() or ((folder/'_Axis'/'MANIFEST.md').is_file() and (folder/'AGENTS.md').is_file())):
            dirs[:]=[];continue
        dirs[:]=[n for n in dirs if safe_name((folder/n).relative_to(root).as_posix()) and not (folder/n).is_symlink()
                 and not in_folder((folder/n).relative_to(root).as_posix(),archive)]
        for name in names:
            p=folder/name; rel=p.relative_to(root).as_posix()
            if safe_name(rel) and not p.is_symlink() and p.is_file():
                with p.open('rb') as stream:
                    first=stream.read(8192)
                    if b'\0' in first:continue
                    data=first+stream.read()
                if b'\0' not in data:contents[rel]=data
    return contents


def preview(root,cutoff):
    older=older_layout(root)
    if older:raise ValueError(older)
    archive=archive_folder(root);files=read_files(root,archive)
    edits,holds=project(files,cutoff,(),archive)
    return {'cutoff':cutoff,'holds':holds,'files':{p:{'sha256':hashlib.sha256(files[p]).hexdigest(),
            'bytes':len(files[p]),'after_hex':None if v is None else v.hex()} for p,v in sorted(edits.items())}}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('cutoff');parser.add_argument('--root',type=Path,default=Path.cwd())
    args=parser.parse_args()
    try:print(json.dumps(preview(args.root.resolve(),args.cutoff),indent=2,sort_keys=True))
    except (ValueError,KeyError,OSError,AssertionError) as error:parser.exit(1,'Rebase held: '+str(error)+'\n')
