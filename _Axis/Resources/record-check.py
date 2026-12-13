#!/usr/bin/env python3
"""Pre-commit record checks for ^save. Python3 standard library and Git; no network or model calls.
Reads names, Git metadata and the status lines of Tasks, Follow-Ups and Reminders; never prints record contents.

Run from the project root:
  python3 _Axis/Resources/record-check.py names [--since {Session ID}]
      Record filenames in the record folders, in the project and in each archive folder inside the project that Git
      does not ignore, and in the older-layout Archive folders until the migration empties them; on disk and as
      staged. A name that is not exactly yyyy.mm.dd.hh.mm.ss.xxxZ.md refuses the commit (^fix refresh repairs it); a
      .000Z name new since the last commit (or, without Git, at or after --since) is reported. A folder whose whole
      tree holds no file other than .gitkeep and .DS_Store and no link is a note ("empty folder"), not a refusal. So
      is an entry on disk that Git ignores (a host or editor file, a temporary file a stopped writer left), which no
      commit can take, and a Team's or Message's support folder whose record is at the same path in the archive
      folder (a record moved before its folder); a staged file is judged as before.
  python3 _Axis/Resources/record-check.py write-once
      Staged changes against HEAD. A modified write-once file refuses the commit, also when it moves with changes;
      moving one unchanged (to any place) and deleting one pass. A file in an archive folder inside the project is
      judged by its project path: the default _Archive and the top-level folder of every folder inside the project the
      Archive Location names in the working tree, the index, HEAD or one of the last 200 commits on HEAD's history that
      changed the Settings, compared as Git compares paths. An edit passes
      when update evidence or a Fault Tolerance repair receipt added in the same commit binds it to the exact staged
      bytes.
  python3 _Axis/Resources/record-check.py links [--scope {folder or file} ...] [--staged]
      Report of broken relative Markdown links in the record folders, the index and Plan files and _Memos/ (or the
      named paths), in the project and in the archive folder. Each target is looked up through the shared lookup of
      archive.py ([Practices > References] > Finding a file), never in Git history. Bare record names and times are
      not checked. Prints BROKEN-LINK {path}:{line}: {target} per finding and {N} broken link(s) last; never refuses.
      --staged reads only the staged Markdown files in scope.
  python3 _Axis/Resources/record-check.py repair-links [--all] [--scope {folder or file} ...]
      links --staged after repairing what it can, as the gate does; a subcommand of its own, so the helper guards,
      which let helpers run names, links and write-once, never let a helper run it. In a staged file it may edit (an
      index or Plan file, an open Task, Follow-Up or Reminder, a Note, an Idea or a Memo; never a write-once record, an
      archived file, a protected (_U or _X) file, a block quote or the Guidance), a broken link whose target
      is found in exactly one place (the older archive layout, a record by its identifier, a move Git recorded) gets
      that destination, the file is staged again and read back, and REPAIRED-LINK {path}:{line}: {old} -> {new} is
      printed; NOT-REPAIRED {path}:{line}: {target}: {why} names a target found but not used. No repair while
      Permissions is Restricted, an alternate index is in use or the commit carries transaction evidence. Writes and
      stages only those repairs.
      --all (for ^fix repair) applies the same repair to every tracked Markdown file in scope, staged or not, then
      counts the broken links left in the whole scope as links does; a file whose working copy differs from its staged
      bytes is left as it is, so take the checkpoint first.
  python3 _Axis/Resources/record-check.py gate [--session {Session ID}]
      The pre-commit gate for ^save, ^git, Auto Send and update checkpoints: names and write-once, which can refuse,
      and links --staged, which only counts. When names and write-once pass it repairs links as repair-links
      does and undoes the repairs if either check would then fail; it writes and stages nothing else, and --session
      changes nothing. The last line is always the verdict, GATE OK or GATE REFUSED: {checks}, so a pipe cannot hide a
      refusal.
Exit 0 prints OK (after any warning lines); 1 prints REFUSED; 2 means this check cannot run: use the manual steps.
links exits 0 whether or not links are broken, and 2 only when it cannot run."""
import argparse,bisect,datetime as dt,hashlib,importlib.util,json,os,posixpath,re,subprocess,sys,tempfile,unicodedata
from pathlib import Path,PurePosixPath
from urllib.parse import quote,unquote

# BEGIN GENERATED: role-table
# Compiled from _Axis/Roles/ at release; edit the role files, never this region.
ROLE_TABLE=(
    {'name': 'Main', 'cls': 'session', 'subject': 'Main: session', 'match': 'exact', 'shape': 'exact4', 'created_by': 'claim', 'exclusive': True, 'version_bound': True, 'reply_frame': True, 'blocks_save': False, 'survey': None, 'survey_key': None, 'notice': None, 'issuer': 'main', 'proposal_owner': False, 'proposal_issuer': None, 'submit_schema': None, 'guard': None, 'reference_word': 'Main', 'log_by': 'Main Agent', 'title': 'Main Agent', 'plural': 'Main Agents', 'short': 'Main', 'article': 'the', 'serves': 'User', 'file': 'Main', 'families': 'all', 'recovery': ('@core', '@role', '_Instructions/GUIDANCE.md', '_Instructions/MINDSET.md', '_Instructions/DIRECTIVES.md', '@overlay', '@state')},
    {'name': 'Auxiliary', 'cls': 'session', 'subject': 'Auxiliary: ', 'match': 'prefix', 'shape': 'single-session-line', 'created_by': 'helper', 'exclusive': False, 'version_bound': True, 'reply_frame': True, 'blocks_save': False, 'survey': 'list', 'survey_key': 'fresh_auxiliary', 'notice': 'An Auxiliary Agent is serving this project ({id}).', 'issuer': 'worker', 'proposal_owner': True, 'proposal_issuer': 'auxiliary', 'submit_schema': 'axis.external-submission/v1', 'guard': {'config_key': 'externalAgents', 'flag': '--external', 'block_spawn': True, 'new_files': ('subfolders', '_Axis/Submissions/', '_Temp/')}, 'reference_word': 'Auxiliary', 'log_by': 'Auxiliary Agent', 'title': 'Auxiliary Agent', 'plural': 'Auxiliary Agents', 'short': 'Auxiliary', 'article': 'an', 'serves': 'User', 'file': 'Auxiliary', 'families': ('Ideas', 'Logs', 'Notes'), 'recovery': ('@core', '@role', '_Axis/Practices/Agents.md > Auxiliary Agent', '@state')},
    {'name': 'Assistant', 'cls': 'session', 'subject': 'Assistant: ', 'match': 'prefix', 'shape': 'single-session-line', 'created_by': 'helper', 'exclusive': False, 'version_bound': True, 'reply_frame': True, 'blocks_save': False, 'survey': 'list', 'survey_key': 'fresh_assistant', 'notice': 'An Assistant is serving this project ({id}).', 'issuer': 'worker', 'proposal_owner': False, 'proposal_issuer': None, 'submit_schema': 'axis.external-submission/v1', 'guard': {'config_key': 'assistantAgents', 'flag': None, 'block_spawn': False, 'new_files': ('subfolders', '_Axis/Submissions/', '_Temp/')}, 'reference_word': 'Assistant', 'log_by': 'Assistant', 'title': 'Assistant', 'plural': 'Assistants', 'short': 'Assistant', 'article': 'an', 'serves': 'User', 'file': 'Assistant', 'families': ('Ideas', 'Logs', 'Notes'), 'recovery': ('@core', '@role', '@state')},
    {'name': 'GroupAgent', 'cls': 'session', 'subject': 'Group Agent: ', 'match': 'prefix', 'shape': 'single-session-line', 'created_by': 'helper', 'exclusive': False, 'version_bound': True, 'reply_frame': True, 'blocks_save': False, 'survey': 'list', 'survey_key': 'fresh_groupagent', 'notice': 'An Assistant on a shared channel is serving this project ({id}).', 'issuer': 'worker', 'proposal_owner': False, 'proposal_issuer': None, 'submit_schema': 'axis.external-submission/v1', 'guard': {'config_key': 'groupAgents', 'flag': None, 'block_spawn': True, 'new_files': ('subfolders', '_Axis/Submissions/', '_Temp/')}, 'reference_word': 'GroupAgent', 'log_by': 'Assistant', 'title': 'Assistant on a shared channel', 'plural': 'Assistants on shared channels', 'short': 'Assistant', 'article': 'an', 'serves': 'User and named participants', 'file': 'Assistant', 'families': ('Ideas', 'Logs', 'Notes'), 'recovery': ('@core', '@role', '@state')},
    {'name': 'Observer', 'cls': 'session', 'subject': 'Observer: ', 'match': 'prefix', 'shape': 'single-session-line', 'created_by': 'none', 'exclusive': False, 'version_bound': False, 'reply_frame': True, 'blocks_save': False, 'survey': None, 'survey_key': None, 'notice': None, 'issuer': 'worker', 'proposal_owner': False, 'proposal_issuer': None, 'submit_schema': None, 'guard': {'config_key': 'observerAgents', 'flag': None, 'block_spawn': True, 'new_files': ()}, 'reference_word': 'Observer', 'log_by': None, 'title': 'Observer', 'plural': 'Observers', 'short': 'Observer', 'article': 'an', 'serves': 'anyone on the surface', 'file': 'Observer', 'families': (), 'recovery': ('@core', '@role')},
    {'name': 'Subagent', 'cls': 'session', 'subject': 'Subagent: ', 'match': 'prefix', 'shape': 'free', 'created_by': 'spawner', 'exclusive': False, 'version_bound': False, 'reply_frame': False, 'blocks_save': True, 'survey': 'count', 'survey_key': 'orphan_subagents', 'notice': '{count} orphaned Subagent record(s) from a crashed spawn; ^fix refresh can clear them', 'issuer': 'worker', 'proposal_owner': False, 'proposal_issuer': None, 'submit_schema': None, 'guard': None, 'reference_word': 'Subagent', 'log_by': None, 'title': 'Subagent', 'plural': 'Subagents', 'short': 'Subagent', 'article': 'a', 'serves': 'spawner', 'file': 'Subagent', 'families': 'delegated', 'recovery': None},
    {'name': 'CX', 'cls': 'delegated', 'token': 'CX', 'carries_blocks': True, 'agent_type': 'axis-cx', 'write_scope': (('_Axis/CX/', True), ('_Temp/', False)), 'deny': None, 'file': 'CX'},
    {'name': 'Wiki', 'cls': 'delegated', 'token': 'WIKI', 'carries_blocks': True, 'agent_type': 'axis-wiki', 'write_scope': (('_Wiki/', False), ('_Axis/Wiki/', False), ('_Temp/', False)), 'deny': None, 'file': 'Wiki'},
    {'name': 'Local', 'cls': 'delegated', 'token': 'LOCAL', 'carries_blocks': False, 'agent_type': None, 'write_scope': None, 'deny': None, 'file': 'Local'},
    {'name': 'Worker', 'cls': 'delegated', 'token': 'GENERAL', 'carries_blocks': True, 'agent_type': 'axis-general', 'write_scope': None, 'deny': ('_Axis/Agents/', '_Axis/Flags/', '_Axis/Secrets/', '_Axis/Submissions/', '_Axis/Messages/', '_Axis/Teams/', '_Axis/Jobs/', '_Axis/Schedules/', '_Axis/Updates/', '.git/', '.claude/', '.codex/', '.gemini/'), 'file': 'Worker'},
    {'name': 'Lookup', 'cls': 'delegated', 'token': 'GENERAL', 'carries_blocks': True, 'agent_type': 'axis-lookup', 'write_scope': (), 'deny': None, 'file': 'Lookup'},
    {'name': 'TeamMember', 'cls': 'delegated', 'token': 'GENERAL', 'carries_blocks': True, 'agent_type': None, 'write_scope': None, 'deny': None, 'file': 'TeamMember'},
    {'name': 'TeamLeader', 'cls': 'delegated', 'token': 'GENERAL', 'carries_blocks': True, 'agent_type': None, 'write_scope': None, 'deny': None, 'file': 'TeamLeader'},
)
ROLE_LEDGER={'issuers': ('auxiliary', 'external', 'main', 'worker'), 'submission_schemas': ('axis.external-submission/v1', 'axis.external-submission/v2'), 'proposal_member_subject': 'Subagent: External proposal Team', 'survey_keys': ('fresh_assistant', 'fresh_auxiliary', 'fresh_external', 'fresh_groupagent', 'orphan_subagents'), 'proposal_owners': (('External:', 'external'), ('Auxiliary:', 'auxiliary')), 'log_by': ('Assistant', 'Auxiliary Agent', 'External Agent', 'Group Agent', 'Main Agent'), 'role_aliases': {'axel': 'Assistant', 'external': 'Auxiliary', 'general': 'Worker'}}
# END GENERATED: role-table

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

NAME=re.compile(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z\.md')
IDENT=re.compile(r'\d{4}\.\d{2}\.\d{2}\.\d{2}\.\d{2}\.\d{2}\.\d{3}Z')
FAMILIES=('Audit','CX','Followups','Ideas','Logs','Notes','Reminders','Reviews','Snapshots','Status','Supervision','Tasks','Teams','Messages','Jobs','Schedules')
IGNORED=('.gitkeep','.DS_Store')
WORM={'Logs':'Logs','Snapshots':'Snapshots','CX':'CX reports','Audit':'Audit reports','Reviews':'Review reports',
      'Status':'Status reports','Supervision':'Supervision records','Teams':'Team charters',
      'Messages':'Messages','Jobs':'Job mandates'}
LIMIT=50
DEFAULT_ARCHIVE='_Archive'

def valid(name):
    if not NAME.fullmatch(name):return False
    try:dt.datetime.strptime(name[:-3],'%Y.%m.%d.%H.%M.%S.%fZ');return True
    except ValueError:return False

def git(root,*args):
    try:r=subprocess.run(['git','-C',str(root),*args],capture_output=True,timeout=30)
    except (OSError,subprocess.TimeoutExpired):return None
    return r.stdout if r.returncode==0 else None

def exact_repo(root):
    top=git(root,'rev-parse','--show-toplevel')
    return top is not None and os.path.realpath(top.decode().strip())==os.path.realpath(root)

def has_head(root):return git(root,'rev-parse','--verify','-q','HEAD^{commit}') is not None

_ARCHIVE=[]
def archive_module():
    """The shared lookup (archive.py beside this file), or None when it cannot load: then the project alone is read.
    Loading it writes no bytecode cache: the gate writes nothing."""
    if not _ARCHIVE:
        cache=sys.dont_write_bytecode
        try:
            sys.dont_write_bytecode=True
            spec=importlib.util.spec_from_file_location('axis_archive',Path(__file__).with_name('archive.py'))
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);_ARCHIVE.append(module)
        except Exception:_ARCHIVE.append(None)
        finally:sys.dont_write_bytecode=cache
    return _ARCHIVE[0]

def _setting_values(data):
    """Every **Value:** of the Archive Location Setting in one copy of the Settings, with any line ends."""
    out=set();text=data.decode('utf-8','replace').replace('\r\n','\n').replace('\r','\n')
    for section in re.findall(r'^### Archive Location[ \t]*\n(.*?)(?=^### |^## |\Z)',text,re.M|re.S):
        for value in re.findall(r'^\*\*Value:\*\*[ \t]*([^\r\n]*)$',section,re.M):
            value=value.strip().strip('`').strip()
            if value:out.add(value)
    return out

def _fold(part,ignorecase):
    part=unicodedata.normalize('NFC',part)
    return part.casefold() if ignorecase else part

def _in_project(root,path):
    """path's project-relative path ('' for the project folder) when the folder it names is the project folder or inside
    it, else None; archive.py's in_project, kept here so the check runs without it. Judged on the folders themselves:
    links followed, then the nearest existing folder and each parent compared with the project folder by identity;
    parts spelled as on disk where the disk ignores letter case or Unicode form, a part not on disk in NFC."""
    try:top=os.stat(root);cur=os.path.realpath(os.path.abspath(path))
    except (OSError,TypeError,ValueError):return None
    below=[]
    while not os.path.exists(cur):
        parent=os.path.dirname(cur)
        if parent==cur:return None
        below.insert(0,os.path.basename(cur));cur=parent
    while True:
        try:info=os.stat(cur)
        except OSError:return None
        if (info.st_dev,info.st_ino)==(top.st_dev,top.st_ino):break
        parent=os.path.dirname(cur)
        if parent==cur:return None
        below.insert(0,os.path.basename(cur));cur=parent
    out=[];here=str(root)
    for part in below:
        name=unicodedata.normalize('NFC',part)
        if os.path.lexists(os.path.join(here,part)):
            try:entries=os.listdir(here)
            except OSError:entries=[]
            if part in entries:name=part
            else:
                same=[e for e in entries if _fold(e,True)==_fold(part,True) and _same(os.path.join(here,e),os.path.join(here,part))]
                if len(same)==1:name=same[0]
        out.append(name);here=os.path.join(here,name)
    return '/'.join(out)

def _same(a,b):
    try:return os.path.samefile(a,b)
    except OSError:return False

_PREFIXES={}
def _archive_info(root):
    """(ignorecase, folded prefixes longest first, prefixes as written) of the archive folders inside the project a commit
    may hold files of: the default _Archive and each folder inside the project the Archive Location names in the working
    tree, the index or HEAD, in any place the Settings may be, with its top-level folder. An archive folder inside the
    project is one folder directly in the project folder; archive.py reports a nested value as unusable, and both the
    nested folder and its top-level folder stay protected. A value counts as written and as the folder it names, judged
    on the folders themselves (_in_project), so another spelling of an in-project folder is that folder. Read without
    archive.py; a malformed value or a folder outside the project adds nothing."""
    key=os.path.abspath(str(root))
    if key not in _PREFIXES:
        values={DEFAULT_ARCHIVE};places=CONFIG_PLACES['SETTINGS.md']
        copies=list(blobs(root,[view+rel for rel in places for view in (':','HEAD:')]).values())+_history_settings(root,places) if exact_repo(root) else []
        for rel in places:
            try:copies.append((Path(key)/rel).read_bytes() if (Path(key)/rel).is_file() else None)
            except OSError:pass
        for data in copies:
            if data:values|=_setting_values(data)
        written=[]
        for value in sorted(values):
            if '\\' in value or '\0' in value or '..' in value.split('/'):continue
            path=os.path.expanduser(value) if value=='~' or value.startswith('~/') else value
            found=[_in_project(key,os.path.join(key,path))]
            if not os.path.isabs(path):found.append(unicodedata.normalize('NFC',posixpath.normpath(path)))
            for rel in found:
                if rel in (None,'','.') or rel.startswith(('../','/')) or rel.split('/')[0]=='.git':continue
                for folder in (rel,rel.split('/')[0]):
                    if folder not in written:written.append(folder)
        ignorecase=(git(root,'config','--bool','core.ignorecase') or b'').strip()==b'true'
        folded=sorted({tuple(_fold(p,ignorecase) for p in rel.split('/')) for rel in written},key=len,reverse=True)
        _PREFIXES[key]=(ignorecase,folded,written)
    return _PREFIXES[key]

HISTORY=200

def _history_settings(root,places):
    """Each copy of the Settings in the last HISTORY commits on HEAD's history that changed them: an archive folder inside
    the project that only an older commit's Setting named stays protected after the Setting moves on. Read in one git
    log and one git cat-file call; nothing without history."""
    raw=git(root,'log','--format=%H','-n',str(HISTORY),'HEAD','--',*places)
    commits=raw.decode('ascii','replace').split() if raw else []
    return [data for data in blobs(root,[c+':'+rel for c in commits for rel in places]).values() if data]

def _fresh(root):
    """Forget the archive folders read for root: each check reads the Settings as they are when it starts."""
    _PREFIXES.pop(os.path.abspath(str(root)),None)

def archive_rests(root,path):
    """The rest of path after each in-project archive folder that holds it, longest folder first."""
    ignorecase,prefixes,_=_archive_info(root);parts=path.split('/');folded=[_fold(p,ignorecase) for p in parts]
    return ['/'.join(parts[len(prefix):]) for prefix in prefixes if len(parts)>len(prefix) and tuple(folded[:len(prefix)])==prefix]

def in_archive(root,path,want=lambda rest:rest.startswith('_Axis/')):
    """The rest of path after the in-project archive folder that holds it: the first, longest folder first, whose rest
    want accepts (a project path under _Axis/ by default), so a nested folder never hides its top-level folder; else
    None."""
    return next((rest for rest in archive_rests(root,path) if want(rest)),None)

def project_path(root,path):
    """The path a write-once rule judges: a file in an archive folder inside the project by its project path."""
    rest=in_archive(root,path)
    return rest if rest is not None else path

def archive_folders(root):
    """The in-project archive folders that exist, as spelled on disk, each once."""
    out=[];seen=set()
    for rel in _archive_info(root)[2]:
        path=root/rel
        try:
            if path.is_symlink() or not path.is_dir():continue
            ident=(path.stat().st_dev,path.stat().st_ino)
        except OSError:continue
        if ident in seen:continue
        seen.add(ident);spelled=root
        for part in rel.split('/'):
            try:entries=[e.name for e in spelled.iterdir()]
            except OSError:entries=[]
            same=[n for n in entries if _fold(n,True)==_fold(part,True)]
            spelled=spelled/(part if part in entries or len(same)!=1 else same[0])
        out.append(spelled.relative_to(root).as_posix())
    return out

def _verdict(own,name,kind,companion):
    """What names does with one entry of the record folder whose project path is own: 'skip', 'archive' (a family's
    older-layout Archive folder, read as a folder of its own until the archive migration empties it), 'individual',
    'teams', 'record' or 'malformed'. kind is 'file', 'dir', 'link' or 'other'; companion(strict) says whether the file
    {name}.md beside the entry is a regular file (strict: not a link and with one name)."""
    if name in IGNORED and kind!='link':return 'skip'
    if own in ('_Axis/Messages','_Axis/Messages/Archive') and name in ('Individual','Teams') and kind=='dir':return name.lower()
    if own.startswith('_Axis/Messages/') and kind=='dir' and valid(name+'.md') and companion(False):return 'skip'
    if name=='Archive' and own.count('/')==1 and kind=='dir':return 'archive'
    if name=='COLD.md' and own.endswith('/Archive') and kind=='file':return 'skip'
    if own.endswith(('/Teams','/Messages')) and kind=='dir' and valid(name+'.md') and companion(True):return 'skip'
    return 'record' if kind=='file' and valid(name) else 'malformed'

def _kind(path):
    try:return 'link' if path.is_symlink() else 'dir' if path.is_dir() else 'file' if path.is_file() else 'other'
    except OSError:return 'other'

def _empty_tree(path):
    """True when the folder path holds no file other than .gitkeep and .DS_Store and no link, at any depth: Git keeps
    nothing of such a tree. Any other entry, a folder named .gitkeep or .DS_Store (any case), or a folder that cannot be
    read, is False."""
    try:
        for entry in os.scandir(path):
            if entry.is_symlink():return False
            if entry.is_dir(follow_symlinks=False):
                if entry.name.lower() in ('.gitkeep','.ds_store') or not _empty_tree(entry.path):return False
            elif not(entry.name in IGNORED and entry.is_file(follow_symlinks=False)):return False
        return True
    except OSError:return False

def _companion(path,strict):
    try:return path.is_file() and (not strict or not path.is_symlink() and path.stat().st_nlink==1)
    except OSError:return False

IMPORT_FAMILIES=('Snapshots','Teams','Messages','Jobs','Schedules')

def _central(root,folders,malformed):
    """The older central layout _Axis/Archive/: each folder in it, and the folders of merge imports, are read."""
    central=root/'_Axis/Archive'
    if not central.is_dir() or central.is_symlink():return
    for entry in sorted(central.iterdir()):
        if entry.name in IGNORED:continue
        if entry.name=='Imports' and entry.is_dir() and not entry.is_symlink():
            for transaction in sorted(entry.iterdir()):
                if not transaction.is_dir() or transaction.is_symlink() or not valid(transaction.name+'.md'):
                    malformed.append(transaction.relative_to(root).as_posix());continue
                for family in sorted(transaction.iterdir()):
                    relative=family.relative_to(root).as_posix()
                    if family.name not in IMPORT_FAMILIES or not family.is_dir() or family.is_symlink():malformed.append(relative)
                    else:folders.append((relative,relative))
        elif entry.is_dir() and not entry.is_symlink():folders.append(('_Axis/Archive/'+entry.name,)*2)
        else:malformed.append('_Axis/Archive/'+entry.name)

def staged_additions(root):
    """(path, Git mode) of each file the commit adds, or None when Git cannot list them."""
    raw=git(root,'-c','core.quotePath=false','diff','--cached','--no-ext-diff','--raw','-z','--no-renames','--diff-filter=A',*(['HEAD'] if has_head(root) else []))
    if raw is None:return None
    tokens=raw.decode('utf-8','surrogateescape').split('\0');out=[]
    for i in range(0,len(tokens)-1,2):
        meta=tokens[i].split()
        if len(meta)>=2 and tokens[i+1]:out.append((tokens[i+1],meta[1]))
    return out

def _staged_malformed(root,path,mode,indexed):
    """The malformed record path a staged addition makes, by the same folder rules as the walk on disk, or None."""
    rest=in_archive(root,path)
    base=path[:len(path)-len(rest)] if rest is not None else ''
    parts=(path[len(base):]).split('/')
    if len(parts)<3 or parts[0]!='_Axis':return None
    if parts[1]=='Archive':
        if base:return None
        if len(parts)==3:return None if parts[2] in IGNORED else path
        if parts[2]=='Imports':
            if len(parts)==4 or not valid(parts[3]+'.md'):return '/'.join(parts[:4])
            if len(parts)==5 or parts[4] not in IMPORT_FAMILIES:return '/'.join(parts[:5])
            own,todo='/'.join(parts[:5]),parts[5:]
        else:own,todo='/'.join(parts[:3]),parts[3:]
    elif parts[1] in FAMILIES:own,todo='/'.join(parts[:2]),parts[2:]
    else:return None
    while todo:
        name=todo[0];last=len(todo)==1
        kind=('link' if mode=='120000' else 'file' if mode in ('100644','100755') else 'other') if last else 'dir'
        def companion(strict,rel=base+own+'/'+name+'.md'):return _companion(root/rel,strict) or rel in indexed() or not base and _archived_record(root,rel)
        verdict=_verdict(own,name,kind,companion)
        if verdict in ('individual','archive'):own+='/'+name;todo=todo[1:];continue
        if verdict=='teams':
            team=todo[1]
            if len(todo)==2 and team in IGNORED:return None
            if len(todo)==2 or not valid(team+'.md'):return base+own+'/Teams/'+team
            own+='/Teams/'+team;todo=todo[2:];continue
        return base+own+'/'+name if verdict=='malformed' else None
    return None

def _older(own):
    """True for a folder of the older Archive layouts (_Axis/Archive/... or a path with an Archive segment): an empty
    folder there is refused as before, never noted."""
    parts=own.split('/');return own.startswith('_Axis/Archive/') or 'Archive' in parts[1:]

_ARCHIVED={}

def _archived_record(root,rel):
    """True when the record rel (a project path) is a regular file at the same path in the archive folder, as when a
    Team's record moved before its support folder. False when archive.py cannot load or the folder is not reachable."""
    key=os.path.abspath(str(root))
    if key not in _ARCHIVED:
        module=archive_module();bases=[]
        if module is not None:
            try:bases=[base for where,base in module.places(key) if where=='archive']
            except Exception:bases=[]
        _ARCHIVED[key]=bases
    for base in _ARCHIVED[key]:
        try:
            path=Path(base)/rel
            if path.is_file() and not path.is_symlink():return True
        except OSError:continue
    return False

def _support_folder(own,entry):
    """True for a folder that may be a record's support folder: in Teams, or in a Messages folder, named as a record."""
    return (own.endswith(('/Teams','/Messages')) or own.startswith('_Axis/Messages/')) and valid(entry.name+'.md') and entry.is_dir() and not entry.is_symlink()

def _ignored(root,entries):
    """The (path, is folder) entries Git ignores, read in one git check-ignore call. A tracked or staged path is never
    ignored; nothing is when Git cannot say. A .gitignore never is: it decides what Git takes from its folder, so one in a
    record folder that ignores itself would keep later records out of every commit; it stays refused."""
    entries=[(p,folder) for p,folder in entries if p.rsplit('/',1)[-1]!='.gitignore']
    if not entries:return set()
    asked=[p+('/' if folder else '') for p,folder in entries]
    try:r=subprocess.run(['git','-C',str(root),'check-ignore','--stdin','-z'],input=''.join(p+'\0' for p in asked).encode('utf-8','surrogateescape'),capture_output=True,timeout=60)
    except (OSError,subprocess.TimeoutExpired):return set()
    if r.returncode not in (0,1):return set()
    said={p.rstrip('/') for p in r.stdout.decode('utf-8','surrogateescape').split('\0') if p}
    return {p for p,_ in entries if p in said}

def names(root,since):
    """Record filenames in every record folder: in the project, in each in-project archive folder Git does not ignore
    and in the older-layout Archive folders, on disk; and in every staged addition. The archive folder may hold anything
    else the User keeps there: a file in it that is not a record name is a note, and refuses only when staged as new.
    In the project's own record folders, an entry Git ignores and a support folder whose record is in the archive folder
    are notes: no commit takes the first, and the second holds the record's own files."""
    _fresh(root);_ARCHIVED.pop(os.path.abspath(str(root)),None);malformed=[];zero=[];found=[];bases=[''];kept=[];empty=[];loose=[];support=[]
    for prefix in archive_folders(root):
        if git(root,'check-ignore','-q','--',prefix+'/') is None:bases.append(prefix+'/')
    folders=[(base+'_Axis/'+f,'_Axis/'+f,bool(base)) for base in bases for f in FAMILIES]
    _central(root,folders,malformed)
    for item in folders:
        folder,own=item[:2];archived=len(item)>2 and item[2];bad=kept if archived else malformed
        base=root/folder
        if not base.is_dir() or base.is_symlink():continue
        for entry in sorted(base.iterdir()):
            relative=folder+'/'+entry.name
            verdict=_verdict(own,entry.name,_kind(entry),lambda strict,e=entry:_companion(e.with_name(e.name+'.md'),strict))
            if verdict in ('individual','archive'):folders.append((relative,own+'/'+entry.name,archived))
            elif verdict=='teams':
                for team in sorted(entry.iterdir()):
                    if team.name in IGNORED:continue
                    if team.is_dir() and not team.is_symlink() and valid(team.name+'.md'):folders.append((relative+'/'+team.name,own+'/Teams/'+team.name,archived))
                    elif not archived and not _older(own) and team.is_dir() and not team.is_symlink() and _empty_tree(team):empty.append(relative+'/'+team.name)
                    else:
                        bad.append(relative+'/'+team.name)
                        if not archived and not _older(own):loose.append((relative+'/'+team.name,_kind(team)=='dir'))
            elif verdict=='malformed':
                if not archived and not _older(own) and entry.is_dir() and not entry.is_symlink() and _empty_tree(entry):empty.append(relative)
                elif not archived and not _older(own) and _support_folder(own,entry) and _archived_record(root,relative+'.md'):support.append(relative)
                else:
                    bad.append(relative)
                    if not archived and not _older(own):loose.append((relative,_kind(entry)=='dir'))
            elif verdict=='record':found.append(relative)
    # An entry of the project's own record folders that Git ignores never reaches a commit: a note, never a refusal.
    ignored=_ignored(root,loose) if loose and exact_repo(root) else set()
    malformed=[p for p in malformed if p not in ignored];ignored=[p for p,_ in loose if p in ignored]
    known=None
    if exact_repo(root):
        staged=staged_additions(root)
        if staged is None:return 2,['UNAVAILABLE: git diff --cached failed']
        index=[]
        def indexed():
            if not index:index.append({p for p in (git(root,'ls-files','-z') or b'').decode('utf-8','surrogateescape').split('\0') if p})
            return index[0]
        ignorecase=_archive_info(root)[0];seen={_fold(p,ignorecase) for p in malformed}
        for path,mode in staged:
            bad=_staged_malformed(root,path,mode,indexed)
            if bad and _fold(bad,ignorecase) not in seen:malformed.append(bad);seen.add(_fold(bad,ignorecase))
        if has_head(root):
            listing=git(root,'ls-tree','-r','-z','--name-only','HEAD','--','_Axis',*[b[:-1] for b in bases[1:]])
            if listing is None:return 2,['UNAVAILABLE: git ls-tree failed']
            known={p.rsplit('/',1)[-1] for p in listing.decode('utf-8','surrogateescape').split('\0') if p}
        else:known=set()
    lines=[]
    for relative in found:
        name=relative.rsplit('/',1)[-1]
        if not name.endswith('.000Z.md'):continue
        if known is not None and name not in known:zero.append(relative)
        elif known is None and since and name[:-3]>=since:zero.append(relative)
    if known is None and not since:lines.append('NOTE: no Git repository at this root and no --since; zero-millisecond check skipped')
    kept=[p for p in kept if p not in malformed]
    # A folder refused for a staged file inside it is reported once, as refused, never also noted (CHK-B1 D4).
    empty=[p for p in empty if not any(m==p or m.startswith(p+'/') for m in malformed)]
    support=[p for p in support if not any(m==p or m.startswith(p+'/') for m in malformed)]
    lines+=['NOTE: not a record name, kept in the archive folder: '+p for p in kept[:LIMIT]]+(['NOTE: ... '+str(len(kept)-LIMIT)+' more'] if len(kept)>LIMIT else [])
    lines+=['NOTE: empty folder (it holds no file but .gitkeep or .DS_Store): '+p+'; remove it' for p in empty[:LIMIT]]+(['NOTE: ... '+str(len(empty)-LIMIT)+' more empty folder(s)'] if len(empty)>LIMIT else [])
    lines+=['NOTE: ignored by Git, not a record (no commit takes it): '+p for p in ignored[:LIMIT]]+(['NOTE: ... '+str(len(ignored)-LIMIT)+' more ignored'] if len(ignored)>LIMIT else [])
    lines+=['NOTE: support folder of a record in the archive folder: '+p+'; move it to the same path there' for p in support[:LIMIT]]+(['NOTE: ... '+str(len(support)-LIMIT)+' more support folder(s)'] if len(support)>LIMIT else [])
    lines+=['MALFORMED '+p for p in malformed[:LIMIT]]+(['MALFORMED ... '+str(len(malformed)-LIMIT)+' more'] if len(malformed)>LIMIT else [])
    lines+=['ZERO-MS '+p for p in zero[:LIMIT]]+(['ZERO-MS ... '+str(len(zero)-LIMIT)+' more'] if len(zero)>LIMIT else [])
    if malformed:return 1,lines+[f'REFUSED: {len(malformed)} malformed record name(s); do not commit; ^fix refresh repairs record names']
    if zero:lines.append(f'WARNING: {len(zero)} new record name(s) end in .000Z (zeroed milliseconds); ^audit and ^fix refresh review them')
    return 0,lines+['OK']

def field(text,key):
    for line in text.splitlines():
        m=re.fullmatch(key+r':[ \t]*(.*)',line.strip())
        if m:return m[1].strip().strip('*').strip()
    return None

def rule(root,path):
    """The write-once rule that covers path as committed at HEAD, or None. A file in an archive folder inside the
    project is judged by its project path, the path without the archive folder."""
    if path.split('/')[-1] in IGNORED:return None
    parts=project_path(root,path).split('/')
    if len(parts)<3 or parts[0]!='_Axis':return None
    family=parts[1]
    # An archive folder of the older layout keeps its rule until the archive migration moves its files out.
    if family=='Archive' or len(parts)>3 and parts[2]=='Archive':return 'archived history is write-once'
    if family=='Updates':return None if parts[-1]=='operation.lck' else 'update evidence is write-once'
    if family in ('Merges','Splits','Repairs'):return 'transaction history is write-once and retained'
    if family in WORM and (family not in ('Teams','Jobs') or len(parts)==3):return WORM[family]+' are write-once'
    if family in ('Tasks','Followups','Reminders') and len(parts)==3:
        data=git(root,'show','HEAD:'+path)
        if data is None:return None
        text=data.decode('utf-8','replace')
        if family=='Tasks':
            if (field(text,'status') or '').casefold() in ('completed','cancelled'):return 'a Completed or Cancelled Task is write-once'
        elif (field(text,'outcome') or 'N/A') not in ('N/A',''):
            return ('a resolved Follow-Up' if family=='Followups' else 'a terminal Reminder')+' is write-once'
    return None

def rule_kind(rel):
    parts=rel.split('/')
    if len(parts)<3 or parts[0]!='_Axis' or parts[-1] in IGNORED:return None
    if parts[1]=='Archive' or parts[1] in WORM or parts[1] in ('Tasks','Followups','Reminders'):return parts[1]
    return None

def _safe_relative(value):
    return (isinstance(value,str) and bool(value) and len(value)<=1024 and
            not any(c in value for c in '\\*?[]\x00\r\n') and not value.startswith('/') and
            str(PurePosixPath(value))==value and
            not any(p in ('..','.git','Secrets') or p.endswith('_X') or Path(p).stem.endswith('_X') for p in value.split('/')) and value!='.')

def _json_unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('duplicate JSON key: '+key)
        result[key]=value
    return result

def compaction_exempt(root,added):
    """A receipt accounts for exact deletions only; it never waives a retained-file modification."""
    removed=set()
    for path in added:
        if not re.fullmatch(r'_Axis/Updates/'+IDENT.pattern+r'/compacted\.json',path):continue
        prefix=path.rsplit('/',1)[0]+'/'
        try:
            value=json.loads(git(root,'show',':'+path).decode(),object_pairs_hook=_json_unique)
            items=value['removed'];canonical=(json.dumps(items,sort_keys=True,indent=2)+'\n').encode()
            if value['schema']!=1 or value['transaction']!=path.split('/')[2] or hashlib.sha256(canonical).hexdigest()!=value['removed_sha256']:continue
            kept=value['kept']
            if not isinstance(kept,list) or not isinstance(items,list):continue
            accounted=set()
            for item in items:
                if set(item)!={'name','sha256','bytes'} or not _safe_relative(item['name']) or '/' in item['name'] or item['name'] in kept:break
                old=git(root,'show','HEAD:'+prefix+item['name']);new=git(root,'show',':'+prefix+item['name'])
                if old is not None and new is None and len(old)==item['bytes'] and hashlib.sha256(old).hexdigest()==item['sha256']:accounted.add(prefix+item['name'])
            else:removed.update(accounted)
        except (ValueError,KeyError,TypeError,AttributeError):continue
    return removed

def harmonization_exempt(root,added):
    """Exact staged repairs covered by a newly completed, scope-bound adoption."""
    allowed=set()
    for receipt_path in added:
        if not re.fullmatch(r'_Axis/Updates/'+IDENT.pattern+r'/completed\.json',receipt_path):continue
        tx=receipt_path.split('/')[2];prefix=receipt_path.rsplit('/',1)[0]+'/'
        try:
            receipt=json.loads(git(root,'show',':'+receipt_path).decode(),object_pairs_hook=_json_unique)
            raw=git(root,'show',':'+prefix+'harmonization.json')
            if not raw or hashlib.sha256(raw).hexdigest()!=receipt.get('harmonization_sha256'):continue
            report=json.loads(raw.decode(),object_pairs_hook=_json_unique)
            if receipt.get('schema')!=2 or receipt.get('outcome')!='consumed' or receipt.get('transaction')!=tx:continue
            if report.get('status')!='best-effort-complete' or report.get('outcome') in ('skipped','restored'):continue
            if any(report.get(k)!=receipt.get(k) for k in ('transaction','target_commit','plan_sha256','engine_sha256')):continue
            if report.get('target_version')!=receipt.get('to_version') or report.get('conventions')!='axis-layout/v3.08':continue
            authority=receipt['authorization']
            if authority['record']!='_Axis/Logs/'+tx+'.md':continue
            auth=git(root,'show',':'+authority['record'])
            if not auth or hashlib.sha256(auth).hexdigest()!=authority['sha256']:continue
            lines=auth.decode().splitlines()
            if [v for v in lines if v.startswith('plan_scope_sha256:')]!=['plan_scope_sha256: '+report['plan_scope_sha256']]:continue
            if [v for v in lines if v.startswith('engine_sha256:')]!=['engine_sha256: '+receipt['engine_sha256']]:continue
            accepted=set()
            for change in report['dispositions']:
                old,new=change['source'],change['target']
                if not all(_safe_relative(n) and (n.split('/')[0] in ('_Axis','_Memos','_Wiki','_Dev') or n in CONFIG_SOURCE) and not any(p in {'Secrets','Agents','Flags','Tracking','.git','.codex','.claude','.gemini','Updates','Resources','Rules','Practices','Commands'} or p.endswith(('_U','_X')) for p in n.split('/')) for n in (old,new)):raise ValueError('repair outside content scope')
                before=git(root,'show','HEAD:'+old);after=git(root,'show',':'+new)
                if before is None or after is None:continue
                if any(len(data)!=change[side]['bytes'] or hashlib.sha256(data).hexdigest()!=change[side]['sha256'] for data,side in ((before,'before'),(after,'after'))):continue
                if old!=new and git(root,'show',':'+old) is not None:continue
                accepted.update((old,new))
            allowed.update(accepted)
        except (ValueError,KeyError,TypeError,AttributeError,UnicodeError):continue
    return allowed

RECONCILABLE=('_Axis/PLAN.md','_Axis/INITIATIVES.md','_Axis/TASKS.md','_Axis/SNAPSHOTS.md','_Axis/PROJECT.md','_Axis/SETTINGS.md','_Axis/MINDSET.md','_Axis/DIRECTIVES.md','_Axis/ENVIRONMENT.md',
              '_Config/PLAN.md','_Config/INITIATIVES.md','_Config/TASKS.md','_Config/PROJECT.md','_Config/SETTINGS.md','_Config/MINDSET.md','_Config/DIRECTIVES.md',
              '_Instructions/PLAN.md','_Instructions/INITIATIVES.md','_Instructions/TASKS.md','_Instructions/PROJECT.md','_Instructions/SETTINGS.md','_Instructions/MINDSET.md','_Instructions/DIRECTIVES.md')
# The places of the eight project files, newest first: _Instructions/, then _Config/ (3.22 to 3.26) and _Axis/ (before
# 3.22), where GUIDANCE.md was INSTRUCTIONS.md. A fixed table, never a record a project can write.
CONFIG_PLACES={n:('_Instructions/'+n,)+tuple(f+'/'+('INSTRUCTIONS.md' if n=='GUIDANCE.md' else n) for f in ('_Config','_Axis')) for n in PROJECT_FILES}
# An earlier place and the later places its file may have moved to, newest first.
CONFIG_ALIAS={places[i]:places[:i] for places in CONFIG_PLACES.values() for i in (1,2)}
# A later place and the earlier places its file may have come from, newest first.
CONFIG_SOURCE={places[i]:places[i+1:] for places in CONFIG_PLACES.values() for i in (0,1)}

def reconcilable(path):
    parts=path.split('/') if isinstance(path,str) else []
    return path in RECONCILABLE or len(parts)==3 and parts[:2] in (['_Axis','Tasks'],['_Axis','Followups']) and bool(NAME.fullmatch(parts[2]))

RECEIPT_KEYS={'schema','transaction','session','from_version','to_version','target_commit','plan_sha256','authorization','engine_sha256','git_checkpoints','unrelated_changes','outcome','completed','trash'}

def ever_committed(root,path):
    """A receipt or plan already in history grants nothing again, even after a deletion."""
    return bool((git(root,'log','-1','--format=%H','--all','--',path) or b'').strip())

def staged_matches(root,path,binding):
    """The staged blob equals the bound bytes, or the working file does and Git normalizes it to that blob."""
    staged=git(root,'show',':'+path)
    if staged is not None and len(staged)==binding['bytes'] and hashlib.sha256(staged).hexdigest()==binding['sha256']:return True
    f=root/path
    if staged is None or f.is_symlink() or not f.is_file():return False
    data=f.read_bytes()
    if len(data)!=binding['bytes'] or hashlib.sha256(data).hexdigest()!=binding['sha256']:return False
    normalized=(git(root,'hash-object','--path='+path,'--',path) or b'').strip();index=(git(root,'rev-parse',':'+path) or b'').strip()
    return bool(normalized) and normalized==index

def completion_receipt(root,receipt_path,tx):
    """The staged receipt has the engine's full shape and names its own committed or staged authorization Log."""
    r=json.loads(git(root,'show',':'+receipt_path).decode(),object_pairs_hook=_json_unique)
    def need(ok):
        if not ok:raise ValueError('invalid completion receipt')
    need(set(r)-{'harmonization_sha256','reconciled'}==RECEIPT_KEYS and r['schema']==2 and r['transaction']==tx and r['outcome']=='consumed' and IDENT.fullmatch(r['session']))
    need(all(isinstance(r[k],str) and re.fullmatch('[0-9a-f]{64}',r[k]) for k in ('plan_sha256','engine_sha256')) and re.fullmatch('[0-9a-f]{40,64}',str(r['target_commit'])))
    need(isinstance(r['git_checkpoints'],list) and all(re.fullmatch('[0-9a-f]{40,64}',str(v)) for v in r['git_checkpoints']) and isinstance(r['unrelated_changes'],list))
    need(all(re.fullmatch(r'(?:[0-9]+\.[0-9]{2}|[0-9]{2}\.[0-9]{2}\.[0-9]{2}(?:-[1-9][0-9]*)?)',str(r[k])) for k in ('from_version','to_version')) and re.fullmatch(r'_Trash/\d{4}-\d{2}-\d{2}--Update-'+re.escape(tx),str(r['trash'])))
    authority=r['authorization'];need(isinstance(authority,dict) and set(authority)=={'record','sha256'} and authority['record']=='_Axis/Logs/'+tx+'.md')
    auth=git(root,'show',':'+authority['record']);head=git(root,'show','HEAD:'+authority['record'])
    need(auth is not None and hashlib.sha256(auth).hexdigest()==authority['sha256'] and (head is None or head==auth))
    lines=auth.decode().splitlines()
    need([v for v in lines if v.startswith('engine_sha256:')]==['engine_sha256: '+r['engine_sha256']] and len([v for v in lines if re.fullmatch(r'plan_scope_sha256: [0-9a-f]{64}',v)])==1)
    if 'harmonization_sha256' in r:
        raw=git(root,'show',':'+receipt_path.rsplit('/',1)[0]+'/harmonization.json');need(raw is not None and hashlib.sha256(raw).hexdigest()==r['harmonization_sha256'])
    return r

def reconciliation_exempt(root,added):
    """Exact reconciliation edits in place, bound by a newly added consumed completion receipt; the plan itself is gone by
    then. A binding whose path names another file grants nothing: an update moves no record."""
    allowed=set()
    for receipt_path in added:
        if not re.fullmatch(r'_Axis/Updates/'+IDENT.pattern+r'/completed\.json',receipt_path) or ever_committed(root,receipt_path):continue
        tx=receipt_path.split('/')[2]
        try:
            bound=completion_receipt(root,receipt_path,tx).get('reconciled',{})
            if not isinstance(bound,dict):continue
            for source,binding in bound.items():
                if not reconcilable(source) or not isinstance(binding,dict) or set(binding)-{'path'}!={'sha256','bytes'} or type(binding['bytes']) is not int:continue
                if binding.get('path',source)!=source:continue
                if staged_matches(root,source,binding):allowed.add(source)
        except (ValueError,KeyError,TypeError,AttributeError,UnicodeError):continue
    return allowed

def update_exempt(root,added):
    """Paths covered by update evidence this commit adds (apply, adoption or rollback)."""
    exempt=compaction_exempt(root,added)|harmonization_exempt(root,added)|reconciliation_exempt(root,added)
    # Legacy journals kept the plan beside their evidence; only a plan added in this commit names paths.
    for plan_path in sorted(p for p in added if re.fullmatch(r'_Axis/Updates/'+IDENT.pattern+r'/start\.json',p) and not ever_committed(root,p)):
        try:
            plan=json.loads(git(root,'show',':'+plan_path).decode())['plan']
            exempt|={c['path'] for c in plan['changes']}|set(plan.get('reconciliation',{}))|set(plan.get('migration_paths',[]))
            exempt|={r['archive_to'] for r in plan.get('reconciliation',{}).values() if 'archive_to' in r}
        except (AttributeError,ValueError,KeyError,TypeError):continue
    return exempt

def protected_coordination_detail(rel,data):
    return bool(re.match(r'^_Axis/(?:Archive/)?(?:Teams|Messages|Jobs|Schedules)/',rel) or re.search(rb'^checksum-sha256: [^\r\n]+\r?$',data,re.M))

def cosmetic_whitespace(data):
    """Only one redundant trailing ASCII space on unquoted ordinary prose."""
    text=data.decode('utf-8');out=[];fence=None;count=0
    if re.search(r'(?m)^ {0,3}(?:<|>)',text):
        raise ValueError('HTML blocks and quotations require separate review; no cosmetic exception')
    for line in text.splitlines(keepends=True):
        mark=re.match(r'^ {0,3}(`{3,}|~{3,})',line)
        if mark:
            token=mark[1]
            if fence is None:fence=token
            elif (token[0]==fence[0] and len(token)>=len(fence)
                  and re.fullmatch(r' {0,3}' + re.escape(token) + r'[ \t]*(?:\r?\n)?',line)):fence=None
        eligible=(not fence and not mark and not line.startswith((' ','\t'))
                  and not line.lstrip().startswith(('>','|'))
                  and not any(x in line for x in ('`','|','<','>','\\','$')))
        if eligible and re.search(r'[^ \t\r\n] (?:\r?\n|\Z)',line):
            line=re.sub(r' (?=\r?\n|\Z)','',line);count+=1
        out.append(line)
    if not count:raise ValueError('no eligible cosmetic prose whitespace')
    return ''.join(out).encode('utf-8'),count

class SettingsError(ValueError):
    """Two differing copies of the Settings in one place the check reads; it never chooses between them."""

def view_settings(reader):
    """The Settings of one Git view: at the newest of `_Instructions/`, `_Config/` and `_Axis/` that has them; None when it
    has neither. Two differing copies in one view refuse the check."""
    found=[(rel,data) for rel in CONFIG_PLACES['SETTINGS.md'] for data in [reader(rel)] if data is not None]
    for rel,data in found[1:]:
        if data!=found[0][1]:raise SettingsError(found[0][0]+' and '+rel+' differ in this view; keep one copy')
    return found[0][1] if found else None

def cosmetic_corrections(root,added):
    """Accept only staged exact cosmetic diffs with new bound intent/outcome/preimage."""
    ok=set()
    try:settings=view_settings(lambda rel:git(root,'show',':'+rel))
    except SettingsError:return ok
    if settings is None:return ok
    sections=re.findall(r'^### Fault Tolerance\s*\n(.*?)(?=^### |^## |\Z)',settings.decode('utf-8','replace'),re.M|re.S)
    if len(sections)!=1 or re.findall(r'^\*\*Value:\*\*\s*(\S+)\s*$',sections[0],re.M)!=['2']:return ok
    for receipt in added:
        if not re.fullmatch(r'_Axis/Logs/'+IDENT.pattern+r'\.md',receipt):continue
        raw=git(root,'show',':'+receipt)
        if raw is None:continue
        text=raw.decode('utf-8','replace')
        if not text.startswith('Fault tolerance repair: '):continue
        path=field(text,'repair-path');intent=field(text,'intent-log')
        if not path or not re.fullmatch(r'_Axis/(?:Logs|Tasks|Snapshots|CX|Audit|Supervision|Followups|Reminders)/'+IDENT.pattern+r'\.md',path):continue
        if not intent or not IDENT.fullmatch(intent):continue
        log='_Axis/Logs/'+intent+'.md';original='_Axis/Repairs/'+intent+'/original'
        if log not in added or original not in added:continue
        before=git(root,'show','HEAD:'+path);after=git(root,'show',':'+path);source=git(root,'show',':'+original);intent_data=git(root,'show',':'+log)
        if before is None or after is None or source!=before or intent_data is None:continue
        if protected_coordination_detail(path,before) or protected_coordination_detail(path,after):continue
        try:expected,count=cosmetic_whitespace(before)
        except (ValueError,UnicodeError):continue
        if expected!=after:continue
        intent_text=intent_data.decode('utf-8','replace')
        if not intent_text.startswith('Fault tolerance repair intent: '):continue
        sessions=[re.findall(r'^session: ([^\r\n]+)$',t,re.M) for t in (text,intent_text)]
        if sessions[0]!=sessions[1] or len(sessions[0])!=1 or not IDENT.fullmatch(sessions[0][0]):continue
        if any(re.findall(r'^by: ([^\r\n]+)$',t,re.M)!=['Main Agent'] for t in (text,intent_text)):continue
        binding={'repair-path':path,'repair-kind':'prose-trailing-space','fault-tolerance':'2','before-sha256':hashlib.sha256(before).hexdigest(),'after-sha256':hashlib.sha256(after).hexdigest(),'occurrences':str(count),'repair-original':original,'eligibility':'unsealed; no byte-bound dependents; unchanged meaning'}
        if not all(field(text,k)==v and field(intent_text,k)==v for k,v in binding.items()):continue
        if not all(field(t,k) for t in (text,intent_text) for k in ('session','reason','verification')):continue
        ok.add(path)
    return ok

def update_transaction(path):
    parts=PurePosixPath(path).parts
    return parts[2] if len(parts)>3 and parts[:2]==('_Axis','Updates') else None

def rename_entries(entries):
    """Update evidence has transaction-local identity, even when Git guesses a rename."""
    out=[]
    for status,path,new in entries:
        if status.startswith('R') and update_transaction(path) and update_transaction(new) and update_transaction(path)!=update_transaction(new):
            out.extend([('D',path,None),('A',new,None)])
        else:out.append((status,path,new))
    return out

def identity_entries(entries,root=None):
    """A record's name is its identity: a rename Git guesses between two different file names is a deletion and an
    addition, so a similar new record is never judged an edit of a deleted one. Update and merge evidence keep Git's
    pairing, in the project and (with root) in an archive folder inside it."""
    out=[]
    for status,path,new in entries:
        if status.startswith('R') and Path(path).name!=Path(new).name and not (project_path(root,path) if root is not None else path).startswith(('_Axis/Updates/','_Axis/Merges/')):
            out.extend([('D',path,None),('A',new,None)])
        else:out.append((status,path,new))
    return out

def write_once(root):
    _fresh(root)
    if not exact_repo(root):return 2,['UNAVAILABLE: no Git repository at this root']
    if not has_head(root):return 0,['OK']
    raw=git(root,'-c','core.quotePath=false','diff','--cached','--no-ext-diff','--name-status','-z','-M','HEAD')
    if raw is None:return 2,['UNAVAILABLE: git diff --cached failed']
    tokens=raw.decode('utf-8','surrogateescape').split('\0');entries=[];i=0
    while i<len(tokens) and tokens[i]:
        status=tokens[i]
        if status[:1] in 'RC':entries.append((status,tokens[i+1],tokens[i+2]));i+=3
        else:entries.append((status,tokens[i+1],None));i+=2
    entries=identity_entries(rename_entries(entries),root)
    added=[p for s,p,_ in entries if s=='A']
    exempt=update_exempt(root,added)|cosmetic_corrections(root,added)
    # A move Git did not pair (heavy edit, rename limit) keeps its identity: pair a deletion and an addition by name.
    # An addition equal to one deleted copy of the name is that copy moved unchanged; else each deleted copy is judged
    # as moved with changes (an interrupted move leaves identical copies in two places).
    deleted={}
    for status,path,_ in entries:
        if status=='D':deleted.setdefault(Path(path).name,[]).append(path)
    for status,path,_ in list(entries):
        candidates=deleted.get(Path(path).name,[]) if status=='A' and not update_transaction(path) else []
        candidates=[old for old in candidates if not update_transaction(old) and (Path(old).parent==Path(path).parent or NAME.fullmatch(Path(path).name))]
        if not candidates:continue
        blob=git(root,'rev-parse',':'+path)
        if all(git(root,'rev-parse','HEAD:'+old)!=blob for old in candidates):entries+=[('R000',old,path) for old in candidates]
    refused=[]
    for status,path,new in entries:
        if project_path(root,path).startswith('_Axis/Merges/') and status[:1] in 'DR':why=rule(root,path);label=path+(' -> '+new if new else '')
        elif status[:1] in 'MT':why=rule(root,path);label=path
        elif status[:1]=='R' and status!='R100':why=rule(root,path);label=path+' -> '+new;why=why and why+' (renamed with changes)'
        else:continue
        if why and path not in exempt:refused.append('WRITE-ONCE '+label+': '+why)
    if refused:return 1,refused[:LIMIT]+[f'REFUSED: {len(refused)} write-once file(s) changed; do not commit; show User these paths and ask how to proceed']
    return 0,['OK']

SCOPE=['_Axis/Logs','_Axis/Snapshots','_Axis/Tasks','_Axis/Followups','_Axis/Reminders','_Axis/Notes','_Axis/Ideas','_Axis/CX','_Axis/Audit',
       '_Axis/Reviews','_Axis/Supervision','_Axis/Teams','_Axis/Messages','_Axis/Jobs','_Axis/Schedules','_Axis/TEAMS.md','_Axis/MESSAGES.md','_Axis/JOBS.md','_Axis/SCHEDULES.md','_Axis/TASKS.md','_Axis/SNAPSHOTS.md','_Axis/PLAN.md','_Axis/INITIATIVES.md',
       '_Axis/PROJECT.md','_Axis/INSTRUCTIONS.md','_Memos',
       '_Config/TASKS.md','_Config/PLAN.md','_Config/INITIATIVES.md','_Config/PROJECT.md','_Config/INSTRUCTIONS.md',
       '_Instructions/TASKS.md','_Instructions/PLAN.md','_Instructions/INITIATIVES.md','_Instructions/PROJECT.md','_Instructions/GUIDANCE.md']
LINK=re.compile(r'\[[^\]\n]*\]\(([^)\s]+)\)')
SKIP_DIRS=('Secrets','.git','node_modules')

def in_scope(rel,scopes=SCOPE):
    return rel.endswith('.md') and any(rel==s or rel.startswith(s.rstrip('/')+'/') for s in scopes)

TICKS=re.compile(r'`+')
DESTINATION=re.compile(r'[^)\s]+')

def code_spans(line):
    """Sorted (start, end) of the inline code on a line: a run of backticks closed by the next run of the same length.
    Time is linear in the line."""
    runs=[m.span() for m in TICKS.finditer(line)];by_length={};cursor={};spans=[];i=0
    for k,(a,b) in enumerate(runs):by_length.setdefault(b-a,[]).append(k)
    while i<len(runs):
        n=runs[i][1]-runs[i][0];same=by_length[n];k=cursor.get(n,0)
        while k<len(same) and same[k]<=i:k+=1
        cursor[n]=k
        if k<len(same):spans.append((runs[i][0],runs[same[k]][1]));i=same[k]+1
        else:i+=1
    return spans

def line_links(line):
    """(start, destination) of each match of LINK on a line, found in time linear in the line."""
    out=[];at=0;dead=-1
    while True:
        start=line.find('[',at)
        if start<0:break
        close=line.find(']',start+1)
        if close<0:break
        at=close+1
        if line[close+1:close+2]!='(' or close+2<=dead:continue
        m=DESTINATION.match(line,close+2)
        if m and line[m.end():m.end()+1]==')':out.append((start,m[0]));at=m.end()+1
        elif m:dead=m.end()
    return out

def link_targets(rel,text):
    """(line, destination, project-relative path) for each relative Markdown link outside code. A destination with a
    scheme, an anchor alone, an absolute path, a path leaving the project or a template placeholder is not checked."""
    return [(i,target,local) for i,_,target,local in link_sites(rel,text)]

def link_sites(rel,text):
    """link_targets with the column where each destination starts on its line (lines as str.splitlines counts them)."""
    out=[];fence=None
    for i,line in enumerate(text.splitlines(),1):
        mark=re.match(r'^ {0,3}(`{3,}|~{3,})',line)
        if mark:
            if fence is None:fence=mark[1]
            elif mark[1][0]==fence[0] and len(mark[1])>=len(fence) and not line.strip()[len(mark[1]):].strip():fence=None
            continue
        if fence:continue
        found=line_links(line)
        code=code_spans(line) if found else [];starts=[a for a,_ in code]
        for start,target in found:
            k=bisect.bisect_right(starts,start)-1
            if k>=0 and start<code[k][1]:continue
            dest=target[1:-1] if target.startswith('<') and target.endswith('>') else target
            if not dest or dest.startswith(('#','/')) or re.match(r'[A-Za-z][A-Za-z0-9+.-]*:',dest):continue
            if '{' in dest and '}' in dest:continue
            path=unquote(dest.split('#',1)[0].split('?',1)[0])
            if not path or '\0' in path:continue
            local=posixpath.normpath(posixpath.join(posixpath.dirname(rel),path))
            if local=='..' or local.startswith(('../','/')):continue
            out.append((i,line.find(']',start+1)+2,target,local))
    return out

class Lookup:
    """Whether a project-relative path exists: in the project, then the archive folder, then the older layout, through
    archive.py's resolve() without Git. Without archive.py, the project alone."""
    def __init__(self,root):
        self.root=root;self.module=archive_module();self.notes=[];self.bases=[root];self.known={}
        if self.module is None:self.notes.append('NOTE: archive lookup unavailable (archive.py could not load); the project alone was read')
        else:
            try:
                folder,why=self.module.archive_root(root)
                if folder is None:self.notes.append('NOTE: '+why+'; the project alone was read')
                elif folder.is_dir():self.bases.append(folder)
            except Exception as error:self.notes.append('NOTE: archive folder unreadable ('+type(error).__name__+'); the project alone was read')
    def exists(self,rel):
        if rel in ('','.'):return True
        if rel not in self.known:self.known[rel]=self._exists(rel)
        return self.known[rel]
    def _exists(self,rel):
        if any(os.path.lexists(base/rel) for base in self.bases):return True
        if self.module is None:return False
        try:return self.module.resolve(self.root,rel) is not None
        except Exception:return False

def broken(lookup,shown,rel,text):
    return [f'BROKEN-LINK {shown}:{i}: {target}' for i,target,local in link_targets(rel,text) if not lookup.exists(local)]

def _read(path):
    try:
        if path.is_symlink():return None
        return path.read_text(encoding='utf-8',errors='replace')
    except OSError:return None

def links(root,scopes=None):
    """Report broken relative Markdown links in scope, in the project and in the archive folder. Never refuses."""
    lookup=Lookup(root);module=lookup.module;rows=[];notes=list(lookup.notes)
    archive_name=None
    if module is not None:
        try:archive_name=module.archive_inside(root) or module.location(root).rstrip('/')
        except Exception:archive_name=None
    for scope in scopes or SCOPE:
        p=Path(scope)
        if p.is_absolute():
            try:scope=Path(os.path.abspath(p)).relative_to(root).as_posix()
            except ValueError:notes.append('NOTE: outside the project, not read: '+str(p));continue
        scope=posixpath.normpath(scope.replace(os.sep,'/'))
        if scope.startswith('../') or any(part in SKIP_DIRS for part in scope.split('/')):
            notes.append('NOTE: not read: '+scope);continue
        if scope!='.' and (root/scope).is_file():
            text=_read(root/scope)
            if text is not None:rows+=broken(lookup,scope,scope,text)
            continue
        if module is None:
            top=root if scope=='.' else root/scope
            for folder,dirs,files in os.walk(top):
                dirs[:]=sorted(d for d in dirs if d not in SKIP_DIRS)
                for name in sorted(files):
                    if not name.endswith('.md'):continue
                    f=Path(folder)/name;rel=f.relative_to(root).as_posix();text=_read(f)
                    if text is not None:rows+=broken(lookup,rel,rel,text)
            continue
        try:found=list(module.iter_files(root,'' if scope=='.' else scope,'*.md',recursive=True))
        except Exception as error:notes.append('NOTE: '+scope+' unreadable ('+type(error).__name__+')');continue
        for item in found:
            text=_read(Path(item.path))
            if text is None:continue
            shown=item.rel if item.where=='project' else (archive_name or 'archive')+'/'+item.rel
            rows+=broken(lookup,shown,item.rel,text)
    return 0,notes+rows+[f'{len(rows)} broken link(s)']

def blobs(root,specs):
    """Bytes of each Git object name (':path' staged, 'HEAD:path' committed), read in one git cat-file call; None for a
    name Git does not return."""
    out={s:None for s in specs};batch=[s for s in specs if '\n' not in s and '\r' not in s]
    if batch:
        try:r=subprocess.run(['git','-C',str(root),'cat-file','--batch'],input=''.join(s+'\n' for s in batch).encode('utf-8','surrogateescape'),capture_output=True,timeout=120)
        except (OSError,subprocess.TimeoutExpired):r=None
        data=r.stdout if r is not None and r.returncode==0 else b'';at=0
        for s in batch:
            end=data.find(b'\n',at)
            if end<0:break
            head=data[at:end].split();at=end+1
            if len(head)==3 and head[1]==b'blob' and head[2].isdigit():
                size=int(head[2]);out[s]=data[at:at+size];at+=size+1
    for s in specs:
        if out[s] is None and s not in batch:out[s]=git(root,'show',s)
    return out

def staged_blobs(root,paths):
    """Staged bytes of each path, read in one git cat-file call; None for a path Git does not return."""
    found=blobs(root,[':'+p for p in paths])
    return {p:found[':'+p] for p in paths}

def links_staged(root,scopes=None):
    """Broken relative Markdown links in the staged Markdown files in scope, in the project or in an archive folder inside
    it. Never refuses: exit 0 with the count; 2 only when Git cannot list the staged files."""
    _fresh(root)
    if not exact_repo(root):return 2,['UNAVAILABLE: no Git repository at this root']
    raw=git(root,'-c','core.quotePath=false','diff','--cached','--no-renames','--name-only','-z','--diff-filter=AM')
    if raw is None:return 2,['UNAVAILABLE: git diff --cached failed']
    scopes=scopes or SCOPE;chosen={}
    for path in raw.decode('utf-8','surrogateescape').split('\0'):
        if not path:continue
        rest=in_archive(root,path,lambda rest:in_scope(rest,scopes));rel=rest if rest is not None else path
        if in_scope(rel,scopes) and not any(part in SKIP_DIRS for part in path.split('/')):chosen[path]=rel
    lookup=Lookup(root);rows=[]
    for path,data in staged_blobs(root,sorted(chosen)).items():
        if data is not None:rows+=broken(lookup,path,chosen[path],data.decode('utf-8','replace'))
    return 0,lookup.notes+rows+[f'{len(rows)} broken link(s)']

# Self-healing of links ([Practices > LinkMaintenance]): the gate repairs a broken link in a staged file it may edit
# when exactly one target is found, prints every repair and leaves the rest reported.
REPAIR_FILES={p for n in ('TASKS.md','PLAN.md','INITIATIVES.md') for p in CONFIG_PLACES[n]}|{'_Axis/SNAPSHOTS.md'}
REPAIR_FAMILIES=('Tasks','Followups','Reminders','Notes','Ideas')
TRANSACTION_DIRS=('_Axis/Updates/','_Axis/Merges/','_Axis/Splits/','_Axis/Repairs/')
NOT_TARGETS=('.git','Secrets','node_modules','_Trash','_Temp')
RECORD_FILE=re.compile(r'('+IDENT.pattern+r')(?:\.md| - [^/]*\.md)')
QUOTE_LINE=re.compile(r' {0,3}>')
MAX_MOVE_LOOKUPS=20

def protected(path,suffixes=('_U','_X')):
    """True when a folder on path, or the last name without its extension, ends in one of suffixes ([Practices >
    Protected]): Agents never edit a _U or _X file, and never point a link into _X content."""
    parts=path.split('/')
    return any(n.endswith(suffixes) for n in parts[:-1]+[posixpath.splitext(parts[-1])[0]])

def repair_hold(root,path,text):
    """Why the gate never repairs links in this staged file, or '' when it may: an index or Plan file, an open Task,
    Follow-Up or Reminder, a Note, an Idea or a Memo. Write-once records, archived files, the Guidance, the Project
    file and coordination history are never repaired."""
    if protected(path):return 'protected (_U or _X)'
    if archive_rests(root,path):return 'in an archive folder'
    parts=path.split('/')
    if 'Archive' in parts[1:]:return 'in an older archive folder'
    if rule(root,path):return 'write-once'
    if path in REPAIR_FILES:return ''
    if len(parts)==3 and parts[0]=='_Axis' and parts[1] in REPAIR_FAMILIES and NAME.fullmatch(parts[2]):
        if parts[1]=='Tasks' and (field(text,'status') or '').casefold() in ('completed','cancelled'):return 'write-once once committed'
        if parts[1] in ('Followups','Reminders') and (field(text,'outcome') or 'N/A') not in ('N/A',''):return 'write-once once committed'
        return ''
    if parts[0]=='_Memos' and len(parts)>=2:return ''
    return 'not a file the gate repairs'

def _older_layout(local):
    """Where a path written for the older archive layout now is: without its Archive/ folder, or
    _Axis/Archive/{Family}/rest in its family's folder. Record folders and _Memos/ only."""
    parts=local.split('/');out=[]
    if len(parts)>=4 and parts[:2]==['_Axis','Archive'] and parts[2] in FAMILIES+('Memos',):
        out.append(('_Memos' if parts[2]=='Memos' else '_Axis/'+parts[2])+'/'+'/'.join(parts[3:]))
    if parts[0]=='_Memos' or len(parts)>=3 and parts[0]=='_Axis' and parts[1] in FAMILIES:
        out+=['/'.join(parts[:i]+parts[i+1:]) for i,part in enumerate(parts) if part=='Archive' and i>0]
    return [c for c in dict.fromkeys(out) if c and c!=local]

def _same_record(old,new):
    """A record moves only to a file with its identifier; any other file may move to any name."""
    a=RECORD_FILE.fullmatch(old.rsplit('/',1)[-1]);b=RECORD_FILE.fullmatch(new.rsplit('/',1)[-1])
    return a is None or (b is not None and a[1]==b[1])

class Finder:
    """Possible new places of a link's target: the older archive layout, a record by its identifier in the record folders
    and _Memos/ of the project and the archive folder, and a move Git recorded (staged or committed). A place counts
    only when the lookup finds it now."""
    def __init__(self,root,lookup):
        self.root=root;self.lookup=lookup;self.ids=None;self.staged_moves=None;self.lookups=0;self.notes=[]
    def usable(self,rel):
        """rel is where a file or folder is now, in the project or the archive folder, outside Trash, Temp and Secrets."""
        return (bool(rel) and rel not in ('.','..') and not rel.startswith(('../','/')) and not any(p in NOT_TARGETS for p in rel.split('/')) and not protected(rel,('_X',))
                and any(os.path.lexists(base/rel) for base in self.lookup.bases))
    def _index(self):
        if self.ids is None:
            self.ids={}
            for base in self.lookup.bases:
                for top in ['_Axis/'+f for f in FAMILIES]+['_Memos']:
                    for folder,dirs,files in os.walk(base/top):
                        dirs[:]=sorted(d for d in dirs if d not in NOT_TARGETS and not d.startswith('.') and not d.endswith('_X'))
                        for name in files:
                            m=RECORD_FILE.fullmatch(name)
                            if m:self.ids.setdefault(m[1],set()).add((Path(folder)/name).relative_to(base).as_posix())
        return self.ids
    def _moves(self,path):
        """Where Git says path went: a staged rename, else the rename in the commit that removed it, each at 90 percent
        similarity or more and, for a record, to a file with the same identifier; followed a few steps."""
        if self.staged_moves is None:
            self.staged_moves={}
            raw=git(self.root,'-c','core.quotePath=false','diff','--cached','-M90%','--name-status','-z') or b''
            items=raw.decode('utf-8','surrogateescape').split('\0');i=0
            while i<len(items)-1:
                status=items[i]
                if status.startswith('R') and i+2<len(items):self.staged_moves.setdefault(items[i+1],set()).add(items[i+2]);i+=3
                else:i+=2
        out=set();seen={path};todo=[path]
        while todo and len(seen)<8:
            here=todo.pop();nxt=set(self.staged_moves.get(here,()))
            if not nxt and self.lookups<MAX_MOVE_LOOKUPS:
                self.lookups+=1
                commit=(git(self.root,'--literal-pathspecs','log','-1','--format=%H','--diff-filter=D','--',here) or b'').decode().strip()
                if re.fullmatch('[0-9a-f]{40,64}',commit):
                    raw=git(self.root,'-c','core.quotePath=false','diff-tree','-r','-M90%','--no-commit-id','--name-status','-z',commit) or b''
                    items=raw.decode('utf-8','surrogateescape').split('\0');i=0
                    while i<len(items)-1:
                        if items[i].startswith('R') and i+2<len(items):
                            if items[i+1]==here:nxt.add(items[i+2])
                            i+=3
                        else:i+=2
            elif not nxt and len(self.notes)==0:self.notes.append('NOTE: Git move history read for the first '+str(MAX_MOVE_LOOKUPS)+' missing targets only')
            for new in nxt:
                if new in seen or not _same_record(here,new):continue
                seen.add(new)
                if self.usable(new):out.add(new)
                else:todo.append(new)
        return out
    def places(self,local):
        found={c for c in _older_layout(local) if self.usable(c)}
        m=RECORD_FILE.fullmatch(local.rsplit('/',1)[-1])
        if m:found|={c for c in self._index().get(m[1],()) if self.usable(c)}
        found|=self._moves(local)
        return sorted(found)

def _encode(path):
    """A path written as a Markdown link destination: spaces, brackets, parentheses, %, # and ? percent-encoded."""
    return ''.join(quote(ch,safe='') if ch in ' ()<>[]%#?\\' or ch.isspace() or ord(ch)<32 else ch for ch in path)

def new_destination(rel,target,old):
    """old with its path replaced by target, relative to rel's folder; its <...>, #anchor, ?query and trailing / kept."""
    inner=old[1:-1] if old.startswith('<') and old.endswith('>') else old
    cut=min([i for i in (inner.find('#'),inner.find('?')) if i>=0],default=len(inner))
    path=posixpath.relpath(target,posixpath.dirname(rel) or '.')
    if inner[:cut].endswith('/') and not path.endswith('/'):path+='/'
    new=_encode(path)+inner[cut:]
    return '<'+new+'>' if inner is not old else new

def _permissions(root):
    """The Permissions Setting's value, '' when absent, None when the Settings cannot be read as one file."""
    try:
        f=project_file(root,'SETTINGS.md');text=f.read_text(encoding='utf-8',errors='replace') if f.is_file() else ''
    except (OSError,ValueError):return None
    sections=re.findall(r'^### Permissions[ \t]*\n(.*?)(?=^### |^## |\Z)',text,re.M|re.S)
    values=re.findall(r'^\*\*Value:\*\*[ \t]*([^\n]*)$',sections[0],re.M) if len(sections)==1 else []
    return values[0].strip().strip('`').strip() if len(values)==1 else ''

def _staged_entry(root,path):
    """(mode, blob) of path's stage-0 index entry, or None."""
    raw=(git(root,'--literal-pathspecs','ls-files','-s','-z','--',path) or b'').decode('utf-8','surrogateescape').split('\0')[0]
    m=re.fullmatch(r'(\d{6}) ([0-9a-f]{40,64}) 0\t(.*)',raw,re.S)
    return (m[1],m[2]) if m and m[3]==path else None

def _write(f,data):
    """Replace f's bytes atomically, keeping its mode."""
    mode=f.stat().st_mode&0o7777;fd,tmp=tempfile.mkstemp(dir=f.parent,prefix='.'+f.name[:40]+'.',suffix='.axis-link')
    try:
        with os.fdopen(fd,'wb') as h:h.write(data)
        os.chmod(tmp,mode);os.replace(tmp,f)
    except BaseException:
        try:os.unlink(tmp)
        except OSError:pass
        raise

def _restore(root,path,data,entry):
    """Put back a file's bytes and its exact index entry."""
    try:_write(root/path,data)
    except OSError:pass
    git(root,'update-index','--cacheinfo',entry[0]+','+entry[1]+','+path)

def _repair_file(root,path,data,text,plan,lookup):
    """Apply one file's planned repairs: the destinations alone change; the file is staged again and read back. True
    when done; otherwise the file and its index entry are as they were."""
    rows=text.splitlines(keepends=True)
    for i,col,old,new,_ in sorted(plan,key=lambda x:(x[0],-x[1])):
        row=rows[i-1]
        if row[col:col+len(old)]!=old:return False
        rows[i-1]=row[:col]+new+row[col+len(old):]
    fixed=''.join(rows).encode('utf-8')
    again={(i,t):l for i,_,t,l in link_sites(path,fixed.decode('utf-8'))}
    if not all(again.get((i,new))==posixpath.normpath(place) and lookup.exists(place) for i,_,_,new,place in plan):return False
    f=root/path;entry=_staged_entry(root,path)
    try:
        if entry is None or f.is_symlink() or not f.is_file() or f.read_bytes()!=data:return False
    except OSError:return False
    try:
        _write(f,fixed)
        if git(root,'--literal-pathspecs','add','--',path) is not None and git(root,'show',':'+path)==fixed:return entry
    except OSError:pass
    _restore(root,path,data,entry);return False

def repair_staged(root,scopes=None,tracked=False):
    """Repair broken links in the staged Markdown files in scope that the gate may edit (repair_hold), when exactly one
    target is found and the working file equals its staged bytes. With tracked=True (repair-links --all, for ^fix repair)
    the same applies to every tracked Markdown file in scope, staged or not; a file whose working copy differs from its
    staged bytes is still left as it is. Returns (count, lines, undo): REPAIRED-LINK
    {path}:{line}: {old} -> {new} for each repair, NOT-REPAIRED {path}:{line}: {target}: {why} where a target was found
    but not used, and NOTE lines; undo puts every repaired file back. A link inside a block quote is quoted text and
    stays as written. Never refuses."""
    _fresh(root)
    if not exact_repo(root):return 0,[],[]
    raw=git(root,'-c','core.quotePath=false','diff','--cached','--no-renames','--name-only','-z')
    if raw is None:return 0,[],[]
    staged=[p for p in raw.decode('utf-8','surrogateescape').split('\0') if p]
    if any(p.startswith(TRANSACTION_DIRS) for p in staged):return 0,['NOTE: links not repaired: this commit carries update, merge, split or repair evidence'],[]
    added=git(root,'-c','core.quotePath=false','diff','--cached','--no-renames','--name-only','-z','--diff-filter=A','--','_Axis/Logs') or b''
    logs=[p for p in added.decode('utf-8','surrogateescape').split('\0') if p]
    if any(d is not None and d.startswith(b'Reference move\n') and b'```axis-record-receipt' in d for d in staged_blobs(root,logs).values()):
        return 0,['NOTE: links not repaired: this commit carries a move receipt; the move decides its links'],[]
    if os.environ.get('GIT_INDEX_FILE'):return 0,['NOTE: links not repaired: an alternate Git index is in use'],[]
    raw=(git(root,'-c','core.quotePath=false','ls-files','-z') if tracked else
         git(root,'-c','core.quotePath=false','diff','--cached','--no-renames','--name-only','-z','--diff-filter=AM'))
    scopes=scopes or SCOPE
    chosen=[p for p in (raw or b'').decode('utf-8','surrogateescape').split('\0') if p and in_scope(p,scopes) and not any(part in SKIP_DIRS for part in p.split('/'))]
    permissions=_permissions(root)
    held='' if permissions is not None and permissions.casefold()!='restricted' else ('Permissions is Restricted: confirm with User' if permissions else 'the Settings cannot be read: confirm with User')
    lookup=Lookup(root);finder=Finder(root,lookup);lines=[];undo=[];count=0
    for path,data in staged_blobs(root,sorted(chosen)).items():
        try:count+=_repair_one(root,path,data,lookup,finder,held,lines,undo)
        except Exception as error:lines.append(f'NOTE: links in {path} not repaired: {type(error).__name__} while repairing')
    return count,lookup.notes+finder.notes+lines,undo

def _repair_one(root,path,data,lookup,finder,held,lines,undo):
    """repair_staged for one staged file: appends its lines and undo entry; returns how many links it repaired."""
    if data is None:return 0
    try:text=data.decode('utf-8')
    except UnicodeDecodeError:return 0
    if repair_hold(root,path,text):return 0
    rows=text.splitlines();plan=[]
    for i,col,target,local in link_sites(path,text):
        if lookup.exists(local):continue
        places=finder.places(local)
        if not places:continue
        if QUOTE_LINE.match(rows[i-1]):lines.append(f'NOT-REPAIRED {path}:{i}: {target}: quoted text stays as written')
        elif len(places)>1:lines.append(f'NOT-REPAIRED {path}:{i}: {target}: {len(places)} possible targets: '+', '.join(places[:5]))
        else:plan.append((i,col,target,new_destination(path,places[0],target),places[0]))
    if not plan:return 0
    done=False if held else _repair_file(root,path,data,text,plan,lookup)
    if done:
        undo.append((path,data,done))
        lines+=[f'REPAIRED-LINK {path}:{i}: {old} -> {new}' for i,_,old,new,_ in plan];return len(plan)
    why=held or 'not repaired: the working file differs from its staged bytes, or the repair could not be verified; the file is as it was'
    lines+=[f'NOT-REPAIRED {path}:{i}: {old}: {why}' for i,_,old,_,_ in plan];return 0

def undo_repairs(root,undo):
    for path,data,entry in undo:_restore(root,path,data,entry)

def gate(root,session=None):
    """names and write-once (either refuses) and links --staged (a count only); a check that cannot run sends the
    caller to the manual steps. When names and write-once pass, it first repairs the broken links it can (repair_staged)
    and undoes those repairs if either check would then fail; it writes nothing else."""
    out=[];codes={}
    for name,run in (('names',lambda:names(root,None)),('write-once',lambda:write_once(root))):
        try:code,lines=run()
        except Exception as error:code,lines=2,['UNAVAILABLE: '+type(error).__name__+' while checking']
        codes[name]=code;out+=[name+': '+line for line in lines]
    if not any(codes.values()):
        try:
            count,lines,undo=repair_staged(root)
            if undo:
                _fresh(root);again=[]
                for n,run in (('names',lambda:names(root,None)),('write-once',lambda:write_once(root))):
                    try:
                        if run()[0]!=0:again.append(n)
                    except Exception:again.append(n)
                if again:
                    undo_repairs(root,undo);count=0
                    lines=[x for x in lines if not x.startswith('REPAIRED-LINK ')]+['NOTE: link repairs undone: '+', '.join(again)+' did not pass after them']
            out+=['links: '+x for x in lines]
            if count:out.append(f'links: {count} link(s) repaired in staged files')
        except Exception as error:out.append('links: not repaired: '+type(error).__name__+' while repairing')
    try:
        code,lines=links_staged(root)
        if code:out.append('links: not counted: '+(lines[-1] if lines else 'cannot run'))
        else:
            notes=[x for x in lines[:-1] if not x.startswith('BROKEN-LINK ')];rows=[x for x in lines[:-1] if x.startswith('BROKEN-LINK ')]
            out+=['links: '+x for x in notes+rows[:LIMIT] if 'links: '+x not in out]+([f'links: ... {len(rows)-LIMIT} more'] if len(rows)>LIMIT else [])
            out.append(f'links: {len(rows)} broken link(s) in staged files')
    except Exception as error:out.append('links: not counted: '+type(error).__name__+' while checking')
    refused=[n for n,c in codes.items() if c==1];unavailable=[n for n,c in codes.items() if c==2]
    if refused:return 1,out+['GATE REFUSED: '+', '.join(refused)]
    if unavailable:return 2,out+['GATE UNAVAILABLE: '+', '.join(unavailable)+'; use the manual steps for these checks']
    return 0,out+['GATE OK']

def main():
    p=argparse.ArgumentParser(description='Axis pre-commit record checks');p.add_argument('--root',default='.')
    sub=p.add_subparsers(dest='check',required=True);n=sub.add_parser('names');n.add_argument('--since');sub.add_parser('write-once')
    k=sub.add_parser('links');k.add_argument('--scope',action='append');k.add_argument('--staged',action='store_true')
    r=sub.add_parser('repair-links');r.add_argument('--scope',action='append');r.add_argument('--all',action='store_true')
    g=sub.add_parser('gate');g.add_argument('--session')
    a=p.parse_args();root=Path(os.path.abspath(a.root))
    if a.check=='names' and a.since is not None and not re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z',a.since):
        print('UNAVAILABLE: --since is not a Session ID');return 2
    if not (root/'_Axis').is_dir():print(('GATE ' if a.check=='gate' else '')+'UNAVAILABLE: run from the project root');return 2
    if a.check=='gate' and a.session is not None and not re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z',a.session):
        print('GATE UNAVAILABLE: --session is not a Session ID');return 2
    try:
        if a.check=='gate':code,lines=gate(root,a.session)
        elif a.check=='repair-links':
            count,lines,_=repair_staged(root,a.scope,a.all);code,rest=links(root,a.scope) if a.all else links_staged(root,a.scope)
            lines=lines+[x for x in rest[:-1] if x not in lines]+([f'{count} link(s) repaired'] if count else [])+rest[-1:]
        elif a.check=='links':code,lines=links_staged(root,a.scope) if a.staged else links(root,a.scope)
        elif a.check=='names':code,lines=names(root,a.since)
        else:code,lines=write_once(root)
    except Exception as error:
        code,lines=2,[('GATE ' if a.check=='gate' else '')+'UNAVAILABLE: '+type(error).__name__+' while checking']
    for line in lines:print(line)
    return code

if __name__=='__main__':sys.exit(main())
