#!/usr/bin/env python3
"""Optional pre-commit record checks for ^save. Python3 standard library and Git; no network or model calls.
Reads names, Git metadata and the status lines of Tasks, Follow-Ups and Reminders; never prints record contents.

Run from the project root:
  python3 _Axis/Resources/record-check.py names [--since {Session ID}]
      Record filenames in the twelve record folders and the in-project Archive. A name that is not exactly
      yyyy.mm.dd.hh.mm.ss.xxxZ.md refuses the commit (^fix refresh repairs it); a .000Z name new since the last
      commit (or, without Git, at or after --since) is reported.
  python3 _Axis/Resources/record-check.py write-once
      Staged changes against HEAD. A modified write-once file refuses the commit; renames (archive moves) and
      deletions pass. A reconciliation edit passes when a completion receipt added in the same commit binds its
      path to the exact staged bytes; so do an identifier correction whose Log the same commit adds (below) and
      the exact paths of a checkpoint override receipt. A terminal Task, Follow-Up or Reminder moved into its own
      family's Archive/ with its relative link destinations rebased passes when the same commit adds the Reference
      move receipt for its HEAD bytes and one --link Identifier correction Log per rebased destination at the new
      path, each prefixing its old destination with exactly ../, which in Log order reproduce the staged bytes from HEAD.
  python3 _Axis/Resources/record-check.py correct --path {path} --old {wrong identifier} --new {right identifier}
      The one edit a write-once record takes, under LinkMaintenance Permissions: replace a wrong record
      identifier (a timestamp ID, or a path or reference built on one) with the right one, and change nothing else.
      --link replaces exact simple Markdown destinations only. Prints the Log fields the same commit must add.
  python3 _Axis/Resources/record-check.py links [--scope {folder} ...] [--archive]
      Read-only consistency scan of the record folders, the index and Plan files and _Memos/ (or the named paths): malformed identifier
      timestamps (a missing or invented part, a wildcard), identifiers that name no record, session, update, Submission
      or Evidence folder, and relative links whose target is missing (or moved, when the same name exists elsewhere).
      Metadata fields such as created: are values, not references. An identifier followed by `(missing)` reports a
      record known to be missing and counts as acknowledged, not a finding; identifiers listed in
      _Dev/Evidence/DELETED.md (removed development Evidence) resolve. Prints locations, never contents; exit 1 on findings.
      Optional _Axis/EXCEPTIONS.md binds acknowledged historical quotations to exact source bytes and occurrences;
      acknowledged exceptions remain visible, stale entries never suppress findings, invalid registries refuse the check.
      --staged (^save): refuse only the problems staged records add beyond their HEAD version.
      --range {old}..{new} (^resume): scan the in-scope files a received range changed. Git checks use their index or
      destination-commit registry and source bytes, never uncommitted working-tree exceptions.
  python3 _Axis/Resources/record-check.py gate [--session {Session ID}]
      The pre-commit gate for ^save, ^git, Auto Send and update checkpoints: names, write-once and links --staged in
      one call with one exit status. With --session it records reference warnings in a Log, stages that Log and
      reruns the three checks. The last line is always the verdict, so a pipe cannot hide a refusal from a reader.
Exit 0 prints OK (after any warning lines); 1 prints REFUSED; 2 means this check cannot run: use the manual steps."""
import argparse,datetime as dt,hashlib,json,os,posixpath,re,subprocess,sys
from functools import lru_cache
from pathlib import Path,PurePosixPath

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
# A role word, `session` or `e.g.` just before an identifier marks it as a session identity, not a record citation.
# Words that mark a following identifier as a session, not a record: today's role words and titles, plus the retired
# role names the ledger keeps as proposal owners and Log signers, so a historical session cited under its old name
# (such as a Group Agent) stays a session.
SESSION_WORD=re.compile(r'(session|'+'|'.join(sorted({re.escape(w) for r in ROLE_TABLE if r['cls']=='session' for w in (r['reference_word'],r['title'])}|{re.escape(o.rstrip(':')) for o,_ in ROLE_LEDGER['proposal_owners']}|{re.escape(w) for w in ROLE_LEDGER['log_by']}))+r'|e\.g\.)\W{0,4}$',re.I)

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
FAMILIES=('Audit','CX','Followups','Ideas','Logs','Notes','Reminders','Reviews','Snapshots','Status','Supervision','Tasks','Teams','Messages','Jobs','Schedules','ColdStorage')
IGNORED=('.gitkeep','.DS_Store')
WORM={'Logs':'Logs','Snapshots':'Snapshots','CX':'CX reports','Audit':'Audit reports','Reviews':'Review reports',
      'Status':'Status reports','Supervision':'Supervision records','Teams':'Team charters',
      'Messages':'Messages','Jobs':'Job mandates','ColdStorage':'Cold storage locators'}
LIMIT=50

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

def names(root,since):
    malformed=[];zero=[];folders=['_Axis/'+f for f in FAMILIES]+['_Axis/'+f+'/Archive' for f in FAMILIES]
    archive=root/'_Axis/Archive'
    if archive.is_dir() and not archive.is_symlink():
        for entry in sorted(archive.iterdir()):
            if entry.name in IGNORED:continue
            if entry.name=='Imports' and entry.is_dir() and not entry.is_symlink():
                for transaction in sorted(entry.iterdir()):
                    if not transaction.is_dir() or transaction.is_symlink() or not valid(transaction.name+'.md'):
                        malformed.append(transaction.relative_to(root).as_posix());continue
                    for family in sorted(transaction.iterdir()):
                        relative=family.relative_to(root).as_posix()
                        if family.name not in ('Snapshots','Teams','Messages','Jobs','Schedules') or not family.is_dir() or family.is_symlink():
                            malformed.append(relative)
                        else:folders.append(relative)
            elif entry.is_dir() and not entry.is_symlink():folders.append('_Axis/Archive/'+entry.name)
            else:malformed.append('_Axis/Archive/'+entry.name)
    found=[]
    for folder in folders:
        base=root/folder
        if not base.is_dir() or base.is_symlink():continue
        for entry in sorted(base.iterdir()):
            relative=folder+'/'+entry.name
            if entry.name in IGNORED and not entry.is_symlink():continue
            if folder in ('_Axis/Messages','_Axis/Messages/Archive') and entry.name in ('Individual','Teams') and entry.is_dir() and not entry.is_symlink():
                if entry.name=='Individual':folders.append(relative)
                else:
                    for team in sorted(entry.iterdir()):
                        if team.name in IGNORED:continue
                        if team.is_dir() and not team.is_symlink() and valid(team.name+'.md'):folders.append(team.relative_to(root).as_posix())
                        else:malformed.append(team.relative_to(root).as_posix())
                continue
            if folder.startswith('_Axis/Messages/') and entry.is_dir() and not entry.is_symlink() and valid(entry.name+'.md') and (base/(entry.name+'.md')).is_file():continue
            if entry.name=='Archive' and folder.count('/')==1 and entry.is_dir() and not entry.is_symlink():continue
            if entry.name=='COLD.md' and folder.endswith('/Archive') and entry.is_file() and not entry.is_symlink():continue
            if folder=='_Axis/ColdStorage' and entry.is_dir() and not entry.is_symlink() and valid(entry.name+'.md') and (base/(entry.name+'.md')).is_file():continue
            if folder.endswith(('/Teams','/Messages')) and entry.is_dir() and not entry.is_symlink() and valid(entry.name+'.md') and (base/(entry.name+'.md')).is_file() and not (base/(entry.name+'.md')).is_symlink() and (base/(entry.name+'.md')).stat().st_nlink==1:continue
            if entry.is_symlink() or not entry.is_file() or not valid(entry.name):malformed.append(relative)
            else:found.append(relative)
    known=None
    if exact_repo(root):
        if has_head(root):
            listing=git(root,'ls-tree','-r','-z','--name-only','HEAD','--','_Axis')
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
    """The write-once rule that covers path as committed at HEAD, or None."""
    parts=path.split('/')
    if len(parts)<3 or parts[0]!='_Axis' or parts[-1] in IGNORED:return None
    family=parts[1]
    if parts[-1]=='COLD.md' and len(parts)>3 and parts[2]=='Archive':return None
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
    """Exact reconciliation edits bound by a newly added consumed completion receipt; the plan itself is gone by then."""
    allowed=set()
    for receipt_path in added:
        if not re.fullmatch(r'_Axis/Updates/'+IDENT.pattern+r'/completed\.json',receipt_path) or ever_committed(root,receipt_path):continue
        tx=receipt_path.split('/')[2]
        try:
            bound=completion_receipt(root,receipt_path,tx).get('reconciled',{})
            if not isinstance(bound,dict):continue
            for source,binding in bound.items():
                if not reconcilable(source) or not isinstance(binding,dict) or set(binding)-{'path'}!={'sha256','bytes'} or type(binding['bytes']) is not int:continue
                target=binding.get('path',source)
                if target!=source:
                    # An archive binding covers only a real move of a live record to its own family Archive.
                    if not source.startswith('_Axis/Followups/') or target not in ('_Axis/Followups/Archive/'+Path(source).name,'_Axis/Archive/Followups/'+Path(source).name):continue
                    if git(root,'show','HEAD:'+source) is None or git(root,'show','HEAD:'+target) is not None or git(root,'show',':'+source) is not None:continue
                if staged_matches(root,target,binding):allowed.update((source,target))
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

IDENT=re.compile(r'\d{4}\.\d{2}\.\d{2}\.\d{2}\.\d{2}\.\d{2}\.\d{3}Z')
REF=re.compile(r'[A-Za-z0-9_./*~-]{1,200}')

def replace_link(data,old,new):
    """Exact one-line Markdown destinations only, excluding code and block quotations."""
    if old==new or not all(isinstance(s,str) and 0<len(s)<=4096 and not re.search(r'[\s<>`\\()]',s) for s in (old,new)):
        raise ValueError('link destinations must be distinct nonempty single-line tokens')
    if re.match(r'(?i)^(javascript|data|vbscript):',new):raise ValueError('active link schemes are not repair destinations')
    text=data.decode('utf-8');out=[];count=0;fence=None
    for line in text.splitlines(keepends=True):
        mark=re.match(r'^ {0,3}(`{3,}|~{3,})',line)
        if mark:
            token=mark[1]
            if fence is None:fence=token
            elif token[0]==fence[0] and len(token)>=len(fence):fence=None
            out.append(line);continue
        if fence or line.startswith(('    ','\t')) or line.lstrip().startswith('>'):
            out.append(line);continue
        code=[m.span() for m in re.finditer(r'(`+).*?\1',line)]
        spans=[m.span(1) for m in LINK.finditer(line) if m[1]==old and not any(a<=m.start()<b for a,b in code)]
        for a,b in reversed(spans):line=line[:a]+new+line[b:]
        count+=len(spans);out.append(line)
    if not count:raise ValueError('no unquoted Markdown destination matches --old')
    return ''.join(out).encode('utf-8'),count

def protected_coordination_detail(rel,data):
    return bool(re.match(r'^_Axis/(?:Archive/)?(?:Teams|Messages|Jobs|Schedules)/',rel) or re.search(rb'^checksum-sha256: [^\r\n]+\r?$',data,re.M))

def round_log(path,data):
    return MOVE_LOG.fullmatch(path) and (receipt_data(data) or {}).get('kind')=='archive-round'


def correct(root,path,old,new,link=False):
    """Replace old with new in one write-once record and nothing else (Rules > RecordsAndWORM > Identifier correction)."""
    rel=path
    if not _safe_relative(rel) or rule_kind(rel) is None or (link and not rel.endswith('.md')):return 1,['REFUSED: not a write-once record path under _Axis/']
    if not link and (not (REF.fullmatch(old) and REF.fullmatch(new)) or old==new or not IDENT.search(new) or not re.search(r'\d{4}\.\d{2}\.\d{2}',old)):
        return 1,['REFUSED: --old and --new must be single record references: --old holding at least a timestamp date, --new a full identifier timestamp']
    f=root/rel
    if any(p.is_symlink() for p in (f,*f.parents)) or not f.is_file() or f.stat().st_nlink!=1:return 1,['REFUSED: no such ordinary record']
    data=f.read_bytes()
    if round_log(rel,data):return 1,['REFUSED: archive round receipts are immutable; append a correction']
    if protected_coordination_detail(rel,data):return 1,['REFUSED: checked Coordination history cannot be rewritten; append a correction record or exact exception']
    o,n=old.encode(),new.encode();count=data.count(o)
    if count==0:return 1,['REFUSED: the wrong identifier does not occur in the record']
    try:after,count=replace_link(data,old,new) if link else (data.replace(o,n),count)
    except (ValueError,UnicodeError) as error:return 1,['REFUSED: '+str(error)]
    import tempfile,stat
    fd,name=tempfile.mkstemp(prefix='.'+f.name+'.axis-correct-',dir=f.parent);tmp=Path(name)
    try:
        with os.fdopen(fd,'wb') as stream:
            os.fchmod(stream.fileno(),stat.S_IMODE(f.stat().st_mode));stream.write(after);stream.flush();os.fsync(stream.fileno())
        if f.read_bytes()!=data:return 1,['REFUSED: source changed before replacement']
        os.replace(tmp,f)
    finally:
        if tmp.exists():tmp.unlink()
    if f.read_bytes()!=after:return 1,['REFUSED: readback failed']
    import hashlib
    return 0,[f'correction-path: {rel}',f'correction-old: {old}',f'correction-new: {new}',f'correction-mode: {"link" if link else "identifier"}',f'occurrences: {count}',
              'before-sha256: '+hashlib.sha256(data).hexdigest(),'after-sha256: '+hashlib.sha256(after).hexdigest(),
              'OK: commit this with a Log whose Subject is "Identifier correction: {record}" and which carries these fields, target evidence, Permissions authorization and rollback']

def rule_kind(rel):
    parts=rel.split('/')
    if len(parts)<3 or parts[0]!='_Axis' or parts[-1] in IGNORED:return None
    if parts[1]=='Archive' or parts[1] in WORM or parts[1] in ('Tasks','Followups','Reminders'):return parts[1]
    return None

def corrections(root,added):
    """Write-once paths whose staged change is exactly an identifier correction named by a Log this commit adds."""
    ok=set()
    for p in added:
        if not (p.startswith('_Axis/Logs/') and p.endswith('.md')):continue
        data=git(root,'show',':'+p)
        if data is None:continue
        text=data.decode('utf-8','replace')
        if not text.startswith('Identifier correction: '):continue
        f={k:field(text,k) for k in ('correction-path','correction-old','correction-new')}
        if not all(f.values()) or not _safe_relative(f['correction-path']) or rule_kind(f['correction-path']) is None:continue
        head,staged=git(root,'show','HEAD:'+f['correction-path']),git(root,'show',':'+f['correction-path'])
        if head is None or staged is None:continue
        if protected_coordination_detail(f['correction-path'],head) or protected_coordination_detail(f['correction-path'],staged):continue
        mode=field(text,'correction-mode') or 'identifier'
        if mode=='link':
            if not f['correction-path'].endswith('.md'):continue
            try:expected,count=replace_link(head,f['correction-old'],f['correction-new'])
            except (ValueError,UnicodeError):continue
            if expected==staged and field(text,'before-sha256')==hashlib.sha256(head).hexdigest() and field(text,'after-sha256')==hashlib.sha256(staged).hexdigest() and field(text,'occurrences')==str(count):ok.add(f['correction-path'])
        elif mode=='identifier':
            old,new=f['correction-old'],f['correction-new']
            if REF.fullmatch(old) and REF.fullmatch(new) and old!=new and IDENT.search(new) and re.search(r'\d{4}\.\d{2}\.\d{2}',old) and head.count(old.encode()) and head.replace(old.encode(),new.encode())==staged:ok.add(f['correction-path'])
    return ok

TERMINAL=('Tasks','Followups','Reminders')

def same_target(old_rel,old_dest,new_dest):
    """The rebased destination is exactly '../' plus the old one, so from Archive/ it reaches what the old one reached from
    old_rel under lexical, URL and filesystem resolution alike, query and fragment included. The old destination must be a
    relative path without a scheme that stays inside the project, read as written and percent-decoded; decoded, it holds no
    backslash and starts with no drive (C:) or scheme, which Windows path or URL rules would read differently. Raw or decoded,
    its first segment is also no single character before a colon (C:, 1:) and no letter before a pipe (C|) followed by a
    slash, ?, # or the end (trailing spaces and controls removed first, as a drive letter in a file: URL reads), and, with tabs and
    newlines dropped and leading spaces and controls stripped as a URL reader does, it starts with no scheme. The outside and
    absolute test also runs on that stripped form, and a path whose raw text holds a control character or DEL is refused."""
    from urllib.parse import unquote
    path=re.match(r'[^?#]*',old_dest)[0]
    if new_dest!='../'+old_dest or not path or path.startswith('/') or re.match(r'[A-Za-z][A-Za-z0-9+.-]*:',path):return False
    if '\\' in unquote(path) or re.match(r'[A-Za-z][A-Za-z0-9+.-]*:',unquote(path)):return False
    for q in (path,unquote(path)):
        u=re.sub(r'^[\x00-\x20]+','',re.sub(r'[\t\n\r]','',q))
        if any(re.match(r'[^/]:|[A-Za-z]\|(?:[/?#]|$)',re.sub(r'[\x00-\x20]+$','',s)) for s in (q,u)) or re.match(r'[A-Za-z][A-Za-z0-9+.-]*:',u):return False
    if re.search(r'[\x00-\x1f\x7f]',path):return False
    for p in (path,unquote(path)):
        for r in (p,re.sub(r'^[\x00-\x20]+','',re.sub(r'[\t\n\r]','',p))):
            a=posixpath.normpath(posixpath.join(posixpath.dirname(old_rel),r))
            if a=='..' or a.startswith(('../','/')):return False
    return True

def link_occurs(data,dest):
    """dest is already an unquoted Markdown destination in data, by replace_link's own scan (swapped for a distinct
    token of the same length and characters, so the scan's limits apply to it exactly as to dest)."""
    try:replace_link(data,dest,dest[:-1]+('-' if dest.endswith('_') else '_'));return True
    except (ValueError,UnicodeError):return False

def archive_rebasing(root,entries,added):
    """(old, new) renames of a record terminal at HEAD into its own family's Archive/ whose only changes are receipted
    link rebasing: this commit adds the Reference move receipt, with a reason, binding old, new and the HEAD bytes, and
    Identifier correction Logs whose Subject names the new path that, applied in Log order from those bytes, are each an
    exact --link correction prefixing a destination with '../' (never one an earlier correction produced, never onto one
    the record holds) and together reproduce the staged bytes. On retrieval of a stamped Note, the same proof
    in reverse removes one '../' per destination in the move to its original live path."""
    ok=set();moves=None;chains=None
    for status,old,new in entries:
        if status[:1]!='R' or status=='R100' or not new:continue
        parts=old.split('/')
        restoring=(len(parts)==4 and parts[:3]==['_Axis','Notes','Archive'] and NAME.fullmatch(parts[3])
                   and new=='_Axis/Notes/'+parts[3])
        if not restoring:
            if len(parts)!=3 or parts[0]!='_Axis' or parts[1] not in TERMINAL or not NAME.fullmatch(parts[2]):continue
            if new!='_Axis/'+parts[1]+'/Archive/'+parts[2] or rule(root,old) is None:continue
        head,staged=git(root,'show','HEAD:'+old),git(root,'show',':'+new)
        if head is None or staged is None or git(root,'show',':'+old) is not None or git(root,'show','HEAD:'+new) is not None:continue
        if restoring and not re.match(rb'^OBSOLETE - [^\r\n]*\r?\n\r?\nobsolete: \d{4}-\d\d-\d\d; [^\r\n]+\r?\n\r?\n',head):continue
        if protected_coordination_detail(new,head) or protected_coordination_detail(new,staged):continue
        if moves is None:
            moves=set();retrievals=set();used={}
            for log,v in staged_receipts(root,'move'):
                if log not in used:used[log]=ever_committed(root,log)
                if used[log] or set(v)-{'source_commit'}!={'schema','kind','source','target','sha256','reason'}:continue
                if all(isinstance(v[k],str) for k in ('source','target','sha256','reason')) and v['reason'].strip():
                    key=(v['source'],v['target'],v['sha256'])
                    moves.add(key)
                    if v['reason']=='Retrieve retired Note':retrievals.add(key)
        if (old,new,hashlib.sha256(head).hexdigest()) not in (retrievals if restoring else moves):continue
        if chains is None:
            # Read each added Log once per check, not once per moved record, so a batch archive commit stays fast.
            chains={}
            for log in sorted(p for p in added if p.startswith('_Axis/Logs/') and p.endswith('.md')):
                data=git(root,'show',':'+log) or b'';text=data.decode('utf-8','replace')
                if text.startswith('Identifier correction: '):chains.setdefault(field(text,'correction-path'),[]).append((log,text))
        chain=chains.get(new,[])
        cur=head;made=set()
        for log,text in chain:
            if not re.fullmatch(r'_Axis/Logs/'+IDENT.pattern+r'\.md',log) or ever_committed(root,log) or field(text,'correction-mode')!='link':break
            if text.split('\n',1)[0].rstrip(' \t\r')!='Identifier correction: '+new:break
            o,n=field(text,'correction-old'),field(text,'correction-new')
            if not o or not n or o in made or link_occurs(cur,n) or not (same_target(new,n,o) if restoring else same_target(old,o,n)) or field(text,'before-sha256')!=hashlib.sha256(cur).hexdigest():break
            try:after,count=replace_link(cur,o,n)
            except (ValueError,UnicodeError):break
            if field(text,'occurrences')!=str(count) or field(text,'after-sha256')!=hashlib.sha256(after).hexdigest():break
            cur=after;made.add(n)
        else:
            if chain and cur==staged:ok.add((old,new))
    return ok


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
        if not path or not re.fullmatch(r'_Axis/(?:Archive/)?(?:Logs|Tasks|Snapshots|CX|Audit|Supervision|Followups|Reminders)/'+IDENT.pattern+r'\.md',path):continue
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

NEAR=re.compile(r'(?<![\w.])\d{4}\.\d{2}\.\d{2}\.\d{2}[0-9A-Za-z.:*?]*')
SCOPE=['_Axis/Logs','_Axis/Snapshots','_Axis/Tasks','_Axis/Followups','_Axis/Reminders','_Axis/Notes','_Axis/Ideas','_Axis/CX','_Axis/Audit',
       '_Axis/Reviews','_Axis/Supervision','_Axis/Teams','_Axis/Messages','_Axis/Jobs','_Axis/Schedules','_Axis/TEAMS.md','_Axis/MESSAGES.md','_Axis/JOBS.md','_Axis/SCHEDULES.md','_Axis/TASKS.md','_Axis/SNAPSHOTS.md','_Axis/PLAN.md','_Axis/INITIATIVES.md',
       '_Axis/PROJECT.md','_Axis/INSTRUCTIONS.md','_Memos',
       '_Config/TASKS.md','_Config/PLAN.md','_Config/INITIATIVES.md','_Config/PROJECT.md','_Config/INSTRUCTIONS.md',
       '_Instructions/TASKS.md','_Instructions/PLAN.md','_Instructions/INITIATIVES.md','_Instructions/PROJECT.md','_Instructions/GUIDANCE.md']
LINK=re.compile(r'\[[^\]\n]*\]\(([^)\s]+)\)')
VALUE=re.compile(r'^\s*(?:[-*]\s*)?(?:\*\*)?(created|updated|completed|cancelled|raised|resolved|reviewed|verified|released|compiled|due-at|started|generated|when|date|at|time)(?:\*\*)?:',re.I)

EXCEPTIONS_PATH='_Axis/EXCEPTIONS.md'
EXCEPTIONS_LIMIT=262144
EXCEPTIONS_COUNT=1000
EXCEPTION_KINDS={'MALFORMED','UNRESOLVED','BROKEN-LINK','MOVED-LINK'}
ACK_EXCEPTION='ACKNOWLEDGED-EXCEPTION'

class ExceptionsError(ValueError):
    """An exception registry cannot be trusted; callers must not silently ignore this error."""

def _safe_relative(value):
    return (isinstance(value,str) and bool(value) and len(value)<=1024 and
            not any(c in value for c in '\\*?[]\x00\r\n') and not value.startswith('/') and
            str(PurePosixPath(value))==value and
            not any(p in ('..','.git','Secrets') or p.endswith('_X') or Path(p).stem.endswith('_X') for p in value.split('/')) and value!='.')

def _json_unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ExceptionsError('duplicate JSON key: '+key)
        result[key]=value
    return result

def _working_source(root,rel,arch=None):
    """Read exact bytes without following source or parent symlinks. None means absent."""
    if not _safe_relative(rel):raise ExceptionsError('unsafe source path')
    if rel.startswith('ARCHIVE/'):
        if arch is None:return None
        base=arch;parts=rel.split('/')[1:]
    else:base=root;parts=rel.split('/')
    if base.is_symlink():raise ExceptionsError('symlinked source root: '+rel)
    path=base
    for part in parts:
        path=path/part
        if path.is_symlink():raise ExceptionsError('symlinked source: '+rel)
    try:
        with path.open('rb') as stream:
            if ROUND_LIST.fullmatch(rel):data=stream.read(ROUND_LIMIT+1)
            else:data=stream.read(EXCEPTIONS_LIMIT+1) if rel==EXCEPTIONS_PATH else stream.read()
    except FileNotFoundError:return None
    except OSError as e:raise ExceptionsError('unreadable source: '+rel+' ('+type(e).__name__+')') from e
    return data

def _git_entries(root,revision):
    raw=git(root,'ls-files','--stage','-z') if revision=='INDEX' else git(root,'ls-tree','-r','-z',revision)
    if raw is None:raise ExceptionsError('cannot read '+revision+' file inventory')
    entries={}
    for entry in raw.split(b'\0'):
        if not entry:continue
        meta,path=entry.split(b'\t',1);parts=meta.decode('ascii').split()
        rel=path.decode('utf-8','surrogateescape')
        if revision=='INDEX' and parts[2]!='0':raise ExceptionsError('unmerged index entry: '+rel)
        entries[rel]=(parts[0],parts[1] if revision=='INDEX' else parts[2])
    return entries

def _git_reader(root,revision,entries=None):
    entries=_git_entries(root,revision) if entries is None else entries;cache={}
    def read(rel):
        if rel in cache:return cache[rel]
        if rel not in entries:return None
        mode,oid=entries[rel]
        if mode not in ('100644','100755'):raise ExceptionsError('non-regular '+revision+' source: '+rel)
        if rel==EXCEPTIONS_PATH or ROUND_LIST.fullmatch(rel):
            limit=EXCEPTIONS_LIMIT if rel==EXCEPTIONS_PATH else ROUND_LIMIT
            size=git(root,'cat-file','-s',oid)
            if size is None:raise ExceptionsError('cannot read registry size from '+revision)
            if int(size)>limit:
                label='registry' if rel==EXCEPTIONS_PATH else rel
                raise ExceptionsError(label+' exceeds '+str(limit)+' bytes')
        data=git(root,'cat-file','blob',oid)
        if data is None:raise ExceptionsError('cannot read '+revision+' source: '+rel)
        cache[rel]=data;return data
    return read

def load_exceptions(root,revision=None,reader=None):
    """Read optional EXCEPTIONS.md. revision=None means disk, INDEX or a commit selects Git bytes.

    A single fenced axis-link-exceptions JSON object has schema=1 and exceptions=[...]. Each
    exact entry binds path, source_sha256, kind, line, detail, occurrence and reason. occurrence
    is 1-based among findings with the same kind/line/detail. Invalid registries raise
    ExceptionsError (including duplicates, unknown fields and symlinks); absence returns [].
    """
    if reader is None:reader=_git_reader(root,revision) if revision else lambda rel:_working_source(root,rel)
    data=reader(EXCEPTIONS_PATH)
    if data is None:return []
    if len(data)>EXCEPTIONS_LIMIT:raise ExceptionsError('registry exceeds '+str(EXCEPTIONS_LIMIT)+' bytes')
    try:text=data.decode('utf-8')
    except UnicodeError as e:raise ExceptionsError('registry is not UTF-8') from e
    fences=re.findall(r'^```axis-link-exceptions[ \t]*\r?\n(.*?)^```[ \t]*\r?$',text,re.M|re.S)
    openings=re.findall(r'^```axis-link-exceptions[^\n]*$',text,re.M)
    if len(fences)!=1 or len(openings)!=1:raise ExceptionsError('registry needs exactly one axis-link-exceptions fenced block')
    try:obj=json.loads(fences[0],object_pairs_hook=_json_unique)
    except (ValueError,RecursionError) as e:raise ExceptionsError('invalid registry JSON: '+str(e)[:160]) from e
    if not isinstance(obj,dict) or set(obj)!={'schema','exceptions'} or type(obj['schema']) is not int or obj['schema']!=1:
        raise ExceptionsError('registry must contain only schema: 1 and exceptions')
    entries=obj['exceptions']
    if not isinstance(entries,list) or len(entries)>EXCEPTIONS_COUNT:raise ExceptionsError('exceptions must be a list of at most '+str(EXCEPTIONS_COUNT)+' entries')
    keys={'path','source_sha256','kind','line','detail','occurrence','reason'};seen=set()
    for i,e in enumerate(entries,1):
        prefix='exception '+str(i)+': '
        if not isinstance(e,dict) or set(e)!=keys:raise ExceptionsError(prefix+'unknown or missing fields')
        if not _safe_relative(e['path']) or e['path']==EXCEPTIONS_PATH or e['path']=='ARCHIVE':raise ExceptionsError(prefix+'path must be an exact safe project-relative or ARCHIVE/ path')
        if not isinstance(e['source_sha256'],str) or not re.fullmatch('[0-9a-f]{64}',e['source_sha256']):raise ExceptionsError(prefix+'source_sha256 must be a lowercase SHA-256')
        if not isinstance(e['kind'],str) or e['kind'] not in EXCEPTION_KINDS:raise ExceptionsError(prefix+'unsupported finding kind')
        if any(type(e[k]) is not int or not 1<=e[k]<=10000000 for k in ('line','occurrence')):raise ExceptionsError(prefix+'line and occurrence must be positive integers')
        if not isinstance(e['detail'],str) or not 1<=len(e['detail'])<=4096 or any(c in e['detail'] for c in '\x00\r\n'):raise ExceptionsError(prefix+'detail must be a nonempty single-line exact scanner detail')
        if not isinstance(e['reason'],str) or not e['reason'].strip() or len(e['reason'])>4096:raise ExceptionsError(prefix+'reason must be nonempty and at most 4096 characters')
        key=tuple(e[k] for k in ('path','source_sha256','kind','line','detail','occurrence'))
        if key in seen:raise ExceptionsError(prefix+'duplicate exception identity')
        seen.add(key)
    return entries

def _finding_occurrences(findings):
    counts={}
    for item in findings:
        k,line,detail,_=item;key=(k,line,detail);counts[key]=counts.get(key,0)+1
        yield item,(*key,counts[key])

def apply_exceptions(entries,rel,source_bytes,findings):
    """Pure exact matching; raw scan() stays compatible and does not load working-tree authority."""
    digest=hashlib.sha256(source_bytes).hexdigest()
    allowed={(e['kind'],e['line'],e['detail'],e['occurrence']):i for i,e in enumerate(entries,1)
             if e['path']==rel and e['source_sha256']==digest}
    return [(ACK_EXCEPTION,x[1],x[0]+' '+x[2]+' [exception '+str(allowed[key])+']',x[3]) if key in allowed else x
            for x,key in _finding_occurrences(findings)]

def exception_diagnostics(entries,reader,raw_findings=None):
    """Stale entries are visible, never authority. Findings outside this scan are not guessed."""
    rows=[];sources={};raw_findings=raw_findings or {}
    for i,e in enumerate(entries,1):
        rel=e['path'];why=None
        if rel not in sources:
            try:sources[rel]=reader(rel)
            except ExceptionsError as error:sources[rel]=str(error)
        data=sources[rel]
        if isinstance(data,str):why=data
        elif data is None:why='source is absent from this view'
        elif hashlib.sha256(data).hexdigest()!=e['source_sha256']:why='source SHA-256 differs; review before rebinding'
        elif rel in raw_findings and (e['kind'],e['line'],e['detail'],e['occurrence']) not in {key for _,key in _finding_occurrences(raw_findings[rel])}:
            why='bound finding is not present in this scan'
        if why:rows.append(f'STALE-EXCEPTION {i} {rel}:{e["line"]}: {why}')
    return rows

ROUND_LIST = re.compile(r'_Axis/archive-moves-[a-f0-9]{32}\.json')
ROUND_LIMIT = 16 * 1024 * 1024
MOVE_LOG = re.compile(r'_Axis/(?:Archive/)?Logs/(?:Archive/)?'+IDENT.pattern+r'\.md')
RECEIPT_SUBJECTS={'archive-round':'Reference move','move':'Reference move','override':'Checkpoint override','warnings':'Reference warnings'}

def receipt_data(data):
    if not data:return None
    try:
        text=data.decode('utf-8');subject=text.splitlines()[0]
        matches=list(re.finditer(r'^```axis-record-receipt\n(.*?)\n```\s*$',text,re.M|re.S))
        if len(matches)!=1:return None
        value=json.loads(matches[0][1],object_pairs_hook=_json_unique)
        if value.get('schema')!=1 or RECEIPT_SUBJECTS.get(value.get('kind'))!=subject:return None
        return value
    except (ValueError,TypeError,AttributeError,IndexError):return None

def round_rows(value, reader):
    """Expand one bounded reference to data. A list can describe only family-local archive moves."""
    if (not isinstance(value,dict) or set(value) != {'schema','kind','reason','list','sha256'} or type(value['schema']) is not int
            or value['schema'] != 1 or value['kind'] != 'archive-round'
            or not isinstance(value['reason'],str) or not value['reason'].strip()
            or not isinstance(value['list'],str) or not ROUND_LIST.fullmatch(value['list'])
            or not isinstance(value['sha256'],str) or not re.fullmatch('[0-9a-f]{64}',value['sha256'])):
        raise ExceptionsError('invalid archive round receipt')
    raw=reader(value['list'])
    if raw is None or len(raw)>ROUND_LIMIT or hashlib.sha256(raw).hexdigest()!=value['sha256']:
        raise ExceptionsError('The receipt Log names a missing or changed archive move list at '+value['list']+'.')
    try:rows=json.loads(raw.decode('utf-8'))
    except (ValueError,RecursionError) as error:raise ExceptionsError('invalid archive move list JSON') from error
    if not isinstance(rows,list) or not rows:raise ExceptionsError('empty or invalid archive move list')
    seen=set()
    for row in rows:
        if not isinstance(row,list) or len(row)!=3:raise ExceptionsError('invalid archive move row')
        src,dst,digest=row
        if not (_safe_relative(src) and _safe_relative(dst) and isinstance(digest,str)
                and re.fullmatch('[0-9a-f]{64}',digest)):
            raise ExceptionsError('invalid archive move path or digest')
        parts=src.split('/')
        record=(len(parts)==3 and parts[0]=='_Axis' and parts[1] in FAMILIES
                and parts[1]!='ColdStorage' and NAME.fullmatch(parts[2]))
        memo=len(parts)==2 and parts[0]=='_Memos' and parts[1].endswith('.md')
        if (not (record or memo) or dst!='/'.join([*parts[:-1],'Archive',parts[-1]])
                or ':' in parts[-1] or any(ord(c)<32 for c in src) or src.casefold() in seen):
            raise ExceptionsError('invalid or duplicate archive move: '+src)
        seen.add(src.casefold())
    return rows


def working_logs(root):
    for folder in ('_Axis/Logs','_Axis/Logs/Archive','_Axis/Archive/Logs'):
        for path in (root/folder).glob('*.md'):
            rel=path.relative_to(root).as_posix()
            if MOVE_LOG.fullmatch(rel):yield rel


def session_writer(root,session):
    import importlib.util
    spec=importlib.util.spec_from_file_location('axis_receipt_session',Path(__file__).with_name('startup-state.py'))
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    writer=module.Session(root,session);writer.guard()
    marker=root/'_Axis/Agents'/(session+'.md')
    if marker.read_text().splitlines()[0]!='Main: session':raise ValueError('only Main records checkpoint receipts')
    return writer

def receipt_body(session,value):
    subject=RECEIPT_SUBJECTS[value['kind']]
    body=subject+'\n\nby: Main Agent\nsession: '+session+'\n\n```axis-record-receipt\n'+json.dumps(value,sort_keys=True,indent=2)+'\n```\n'
    if len(body.encode())>8192:raise ValueError('receipt exceeds 8 KiB; split the approved paths into smaller receipts')
    return body

def save_receipt(root,session,value):
    writer=session_writer(root,session)
    body=receipt_body(session,value)
    _,path=writer.record('Logs',lambda identifier:body)
    return str(path)

def move_receipt(root,session,source,target,reason,recover=False):
    """Write intent before the caller moves exact bytes; never overwrite or move a project boundary."""
    if not all(_safe_relative(p) for p in (source,target)) or source==target:raise ValueError('move requires distinct project-local paths')
    if foreign_link(root,root/'anchor',source) or foreign_link(root,root/'anchor',target):raise ValueError('move crosses a project boundary')
    data=_working_source(root,source);proof=None
    if recover:
        destination=_working_source(root,target)
        if data is not None or destination is None or not exact_repo(root):raise ValueError('recovery requires an absent source, existing destination and exact-root Git history')
        revisions=git(root,'log','--all','--format=%H','-256','--',source) or b''
        for revision in revisions.decode().splitlines():
            old=git(root,'show',revision+':'+source)
            if old==destination:proof=revision;data=old;break
        if proof is None:raise ValueError('no exact historical source bytes match this destination; retain the unresolved finding')
    elif data is None or _working_source(root,target) is not None or (root/target).exists():raise ValueError('source must be a plain file and destination must be absent')
    if not reason.strip():raise ValueError('move reason required')
    value={'schema':1,'kind':'move','source':source,'target':target,'sha256':hashlib.sha256(data).hexdigest(),'reason':reason}
    if proof is None and exact_repo(root) and git(root,'show','HEAD:'+source)==data:
        proof=(git(root,'rev-parse','HEAD') or b'').decode().strip()
    if proof:value['source_commit']=proof
    return save_receipt(root,session,value)

def reference_history(root,known,names,reader,paths,revision=None):
    history={};origins={};repo=None;round_logs=set();added_logs=None

    def origin(path,round_move):
        nonlocal repo
        if repo is None:repo=exact_repo(root)
        if not repo:return None
        # Each round is born at its minted live Log path. Two similar Logs
        # must never inherit one another's origin through Git rename guessing.
        log='_Axis/Logs/'+Path(path).name if round_move else path
        key=(log,round_move)
        if key not in origins:
            ref='HEAD' if revision in (None,'INDEX') else revision
            mode='--no-renames' if round_move else '--follow'
            raw=git(root,'log',mode,'--diff-filter=A','--format=%H','-1',ref,'--',log)
            commit=raw.decode().strip() if raw else ''
            origins[key]=commit if re.fullmatch(r'[a-f0-9]{40}|[a-f0-9]{64}',commit) else None
        return origins[key]

    def matches(data,digest):
        return data is not None and hashlib.sha256(data).hexdigest()==digest

    @lru_cache(maxsize=1)
    def committed_reader(commit):
        return _git_reader(root,commit)

    def round_evidence(path,raw,src,dst,digest,target):
        nonlocal added_logs,repo
        if matches(target,digest):return target
        if repo is None:repo=exact_repo(root)
        if not repo:return None
        # An ignored file has no index entry. Inspect it only for the current
        # checkout, never as a substitute for a tracked staged blob.
        ignored=target is None and git(root,'check-ignore','-q','--',dst) is not None
        if revision=='INDEX' and ignored:
            local=_working_source(root,dst)
            if local is not None:
                if matches(local,digest):return local
                raise ExceptionsError('archive move bytes differ: '+dst)
        if target is not None and revision in (None,'INDEX') and git(root,'show','HEAD:'+dst)!=target:
            head=git(root,'show','HEAD:'+src)
            if not matches(head,digest) or git(root,'show',':'+dst)!=target:return None
            if added_logs is None:
                added=git(root,'diff','--cached','--name-only','-z','--diff-filter=A') or b''
                added_logs=added.decode('utf-8','surrogateescape').split('\0')
            return head if (src,dst) in archive_rebasing(root,[('R000',src,dst)],added_logs) else None
        commit=origin(path,True)
        if not commit:return None
        read_commit=committed_reader(commit)
        if read_commit('_Axis/Logs/'+Path(path).name)!=raw:return None
        archived=read_commit(dst)
        if matches(archived,digest):return archived
        # A receipt-only commit still contains the source. Its parent cannot
        # prove a move. A deletion in the receipt commit can prove the original
        # bytes for an ignored destination or a committed link rebase.
        if read_commit(src) is None and (archived is not None or target is None and ignored):
            old=git(root,'show',commit+'^:'+src)
            if matches(old,digest):return old
        return None

    def evidence(path,src,dst,digest,proof=None):
        target=reader(dst)
        source=reader(src) if revision is None else None
        if matches(target,digest):return target
        if revision in (None,'INDEX'):
            old=source if revision is None else git(root,'show','HEAD:'+src)
            if matches(old,digest):return old
        if isinstance(proof,str) and re.fullmatch(r'[a-f0-9]{40}|[a-f0-9]{64}',proof):
            old=git(root,'show',proof+':'+src)
            if matches(old,digest):return old
        commit=origin(path,False)
        if commit:
            for name in (commit+':'+dst,commit+'^:'+src):
                old=git(root,'show',name)
                if matches(old,digest):return old
        return None

    # A later round may itself move an earlier receipt Log to an ignored
    # Archive. Read that Log from proven bytes, including on another checkout.
    pending=[(p,None) for p in paths if MOVE_LOG.fullmatch(p)]
    present={p for p,_ in pending};recovered=set()
    while pending:
        path,raw=pending.pop()
        try:
            if raw is None:raw=reader(path)
            value=receipt_data(raw)
        except ExceptionsError:continue
        if not value:continue
        if value['kind']=='archive-round':
            if len(raw)>8192:continue
            try:
                rows=round_rows(value,reader)
                earlier=[];verified=[];valid_intent=True
                for src,dst,digest in rows:
                    target=reader(dst)
                    source=reader(src) if revision is None else None
                    data=round_evidence(path,raw,src,dst,digest,target)
                    if data is None:
                        if revision is not None:source=reader(src)
                        if target is not None or source is not None and not matches(source,digest):break
                        if source is None:valid_intent=False
                        continue
                    verified.append((src,dst))
                    if (src.startswith('_Axis/Logs/') and dst not in present and
                            (src,digest) not in recovered and data.startswith(b'Reference move\n')):
                        earlier.append((src,digest,data))
                else:
                    if valid_intent:round_logs.add(path)
                    for src,dst in verified:history.setdefault(src,set()).add(dst)
                    for src,digest,data in earlier:
                        recovered.add((src,digest));pending.append((src,data))
            except ExceptionsError:continue
        elif value['kind']=='move' and set(value)-{'source_commit'}=={'schema','kind','source','target','sha256','reason'}:
            src,dst,digest=value['source'],value['target'],value['sha256']
            if not all(_safe_relative(p) for p in (src,dst)) or src==dst or not isinstance(digest,str) or not re.fullmatch('[a-f0-9]{64}',digest):continue
            if evidence(path,src,dst,digest,value.get('source_commit')) is not None:history.setdefault(src,set()).add(dst)
    names['__round_logs__']=round_logs
    names['__history__']={src:next(iter(dst)) for src,dst in history.items() if len(dst)==1}
    # An earlier place of a project file aliases only while its file is in this view at the receipt's target.
    names['__history__']={src:dst for src,dst in names['__history__'].items() if src not in CONFIG_ALIAS or reader(dst) is not None}
    for src in names['__history__']:known.update(IDENT.findall(Path(src).name))

def staged_receipts(root,kind):
    raw=git(root,'diff','--cached','--name-only','-z','--diff-filter=A') or b''
    added=set(raw.decode('utf-8','surrogateescape').split('\0'));fresh=added
    if kind=='move':
        raw=git(root,'diff','--cached','--no-renames','--name-only','-z','--diff-filter=A') or b''
        fresh=set(raw.decode('utf-8','surrogateescape').split('\0'))
    reader=None
    for path in sorted(fresh):
        if not re.fullmatch(r'_Axis/Logs/'+IDENT.pattern+r'\.md',path):continue
        body=git(root,'show',':'+path);value=receipt_data(body)
        if value and path in added and value.get('kind')==kind:yield path,value
        elif kind=='move' and value and value['kind']=='archive-round':
            list_path=value.get('list')
            if not isinstance(list_path,str) or list_path not in fresh or ever_committed(root,list_path):continue
            if reader is None:reader=_git_reader(root,'INDEX')
            try:rows=staged_round(root,path,value,reader)
            except ExceptionsError:continue
            for src,dst,digest in rows:
                yield path,dict(schema=1,kind='move',source=src,target=dst,sha256=digest,reason=value['reason'])

def blob_digest(root,revision,path):
    data=git(root,'show',revision+':'+path)
    return hashlib.sha256(data).hexdigest() if data is not None else None

def standing_authority(root,authority,user_words):
    """A standing User instruction cited by an override: a committed record where User instructions live, unchanged in
    this commit, quoting the words. It is review evidence, not proof that User wrote them."""
    if not isinstance(authority,dict) or set(authority)!={'record','sha256'} or not _safe_relative(authority['record']):return False
    if not (authority['record'] in ('_Axis/INSTRUCTIONS.md','_Config/INSTRUCTIONS.md','_Instructions/GUIDANCE.md') or re.fullmatch(r'_Axis/(?:Archive/)?(?:Logs|Notes)/(?:Archive/)?'+IDENT.pattern+r'\.md',authority['record'])):return False
    head=git(root,'show','HEAD:'+authority['record']);staged=git(root,'show',':'+authority['record'])
    if head is None or staged!=head or hashlib.sha256(head).hexdigest()!=authority['sha256']:return False
    words=' '.join(user_words.split())
    text=' '.join(re.sub(r'(?m)^[ \t]*(?:>[ \t]?)+','',head.decode('utf-8','replace')).split())
    return len(words)>=20 and words in text

def approved_paths(root,check):
    head=(git(root,'rev-parse','--verify','HEAD') or b'').decode().strip();approved=set()
    for log,value in staged_receipts(root,'override'):
        if set(value)-{'authority'}!={'schema','kind','head','check','paths','reason','user_words'} or value['head']!=head or value['check']!=check:continue
        if not all(isinstance(value[k],str) and value[k].strip() for k in ('reason','user_words')) or not isinstance(value['paths'],list) or not value['paths']:continue
        if 'authority' in value and not standing_authority(root,value['authority'],value['user_words']):continue
        good=set()
        for item in value['paths']:
            if not isinstance(item,dict) or set(item)!={'path','before_sha256','after_sha256'} or not _safe_relative(item['path']):break
            path=item['path']
            if path==log or item['before_sha256']!=blob_digest(root,'HEAD',path) or item['after_sha256']!=blob_digest(root,'',path):break
            # No blanket waiver for deletions, names, Secrets, leases, or files outside this exact commit.
            if item['before_sha256']==item['after_sha256']:break
            good.add(path)
        else:approved.update(good)
    return approved

def approval_receipt(root,session,check,paths,reason,user_words,authority=None):
    if check not in ('write-once','links') or not exact_repo(root):raise ValueError('override requires a project repository and named record check')
    if not reason.strip() or not user_words.strip() or not paths:raise ValueError('record the reason and actual User approval words')
    cited=None
    if authority is not None:
        data=git(root,'show','HEAD:'+authority) if _safe_relative(authority) else None
        cited={'record':authority,'sha256':hashlib.sha256(data).hexdigest() if data is not None else ''}
        if not standing_authority(root,cited,user_words):raise ValueError('the cited standing instruction must be committed, unchanged in this commit, and contain the quoted User words')
    bindings=[]
    for path in sorted(set(paths)):
        if not _safe_relative(path):raise ValueError('override path is not project-local')
        before,after=blob_digest(root,'HEAD',path),blob_digest(root,'',path)
        if before==after:raise ValueError('override requires an exact changed staged file: '+path)
        bindings.append({'path':path,'before_sha256':before,'after_sha256':after})
    value={'schema':1,'kind':'override','head':(git(root,'rev-parse','--verify','HEAD') or b'').decode().strip(),'check':check,'paths':bindings,'reason':reason,'user_words':user_words}
    if cited:value['authority']=cited
    return save_receipt(root,session,value)

def warning_receipt(root,session,lines):
    warnings=[line for line in lines if line.split(' ',1)[0] in WARNING_KINDS]
    if not warnings:return None
    # The recorded diagnostics bind the staged view before this Log is staged. Re-run checks after staging it.
    return save_receipt(root,session,{'schema':1,'kind':'warnings','head':(git(root,'rev-parse','HEAD') or b'').decode().strip(),'index_tree':(git(root,'write-tree') or b'').decode().strip(),'warnings':[line[:500] for line in warnings[:5]],'diagnostics_sha256':hashlib.sha256('\n'.join(lines).encode()).hexdigest(),'summary':lines[-1] if lines else ''})

class SettingsError(ExceptionsError):
    """Two differing copies of the Settings in one place the check reads; it never chooses between them."""

def view_settings(reader):
    """The Settings of one Git view: at the newest of `_Instructions/`, `_Config/` and `_Axis/` that has them; None when it
    has neither. Two differing copies in one view refuse the check."""
    found=[(rel,data) for rel in CONFIG_PLACES['SETTINGS.md'] for data in [reader(rel)] if data is not None]
    for rel,data in found[1:]:
        if data!=found[0][1]:raise SettingsError(found[0][0]+' and '+rel+' differ in this view; keep one copy')
    return found[0][1] if found else None

def archive_root(root,text=None,allow_missing=False):
    if text is None:
        try:settings=project_file(root,'SETTINGS.md')
        except ValueError as error:raise SettingsError(str(error)+'; keep one copy') from None
        try:text=settings.read_text(encoding='utf-8')
        except OSError:return None
    m=re.search(r'^### Archive Location\s*$.*?^\*\*Value:\*\*\s*(.+?)\s*$',text,re.M|re.S)
    v=(m.group(1).strip() if m else '_Axis/Archive/')
    if v.startswith('~/'):v=os.path.expanduser('~')+v[1:]
    p=Path(v) if os.path.isabs(v) else root/v
    return p if allow_missing or p.is_dir() else None

def identities(root,arch):
    """Every identifier timestamp that names something real: record files, path names, sessions."""
    known=set()
    for base in [root/'_Axis',root/'_Dev/Evidence',root/'_Memos']+([arch] if arch else []):
        if not base.is_dir():continue
        for dirpath,dirs,files in os.walk(base):
            dirs[:]=[d for d in dirs if d not in ('Secrets','.git','node_modules')]
            for n in dirs+files:known.update(IDENT.findall(n))
    try:known.update(IDENT.findall((root/'_Dev/Evidence/DELETED.md').read_text(encoding='utf-8',errors='replace')))
    except OSError:pass
    return known

def cold_references(known,names,reader,paths):
    catalog={}
    for rel in paths:
        if not re.fullmatch(r'_Axis/ColdStorage/'+IDENT.pattern+r'\.md',rel):continue
        raw=reader(rel)
        if raw is None:continue
        blocks=re.findall(rb'```axis-cold-storage\n(.*?)\n```',raw,re.S)
        if len(blocks)!=1:raise ExceptionsError('invalid cold locator: '+rel)
        value=json.loads(blocks[0],object_pairs_hook=_json_unique);files=value['files'];identity=Path(rel).stem
        canonical=(json.dumps(files,sort_keys=True,indent=2)+'\n').encode()
        if value.get('schema')!=1 or value.get('id')!=identity or value.get('manifest_sha256')!=hashlib.sha256(canonical).hexdigest():raise ExceptionsError('invalid cold manifest: '+rel)
        # Original IDs remain reserved even while copying or while the external device is offline.
        for item in files:
            src=item['source']
            if not _safe_relative(src) or not re.fullmatch('[0-9a-f]{64}',item['sha256']):raise ExceptionsError('unsafe cold member')
            if item.get('record_id'):known.add(item['record_id'])
        receipt=reader('_Axis/ColdStorage/'+identity+'/copied.json')
        if receipt is None:continue
        proof=json.loads(receipt,object_pairs_hook=_json_unique)
        if proof!={'schema':1,'id':identity,'manifest_sha256':value['manifest_sha256']}:raise ExceptionsError('invalid cold copy receipt')
        for item in files:
            if item['source'] in catalog:raise ExceptionsError('duplicate cold source identity')
            catalog[item['source']]=rel
    names['__cold__']=catalog

def context(root,scopes,with_archive):
    """Files in scope with their text, plus everything an identifier or link may resolve to."""
    arch=archive_root(root);known=identities(root,arch);files=[]
    for sc in scopes:
        base=root/sc
        if base.is_file():files.append(base);continue
        for dirpath,dirs,names in os.walk(base):
            dirs[:]=[d for d in dirs if d not in ('Secrets','.git','node_modules','Dashboard','Branding')]
            files+=[Path(dirpath)/n for n in names if n.endswith('.md')]
    if with_archive and arch:files+=[p for p in arch.rglob('*.md')]
    texts={}
    for f in files:
        if f==root/EXCEPTIONS_PATH:continue
        try:texts[f]=f.read_text(encoding='utf-8',errors='replace')
        except OSError:continue
        known.update(re.findall(r'session[^\n]{0,12}?('+IDENT.pattern+')',texts[f],re.I))
    tracking=root/'_Axis/Tracking'
    if tracking.is_dir():known.update(x for n in os.listdir(tracking) for x in IDENT.findall(n))
    names={}
    for f in files:names.setdefault(f.name,[]).append(f)
    if arch:
        for q in arch.rglob('*.md'):names.setdefault(q.name,[]).append(q)
    reference_history(root,known,names,lambda p:_working_source(root,p),working_logs(root))
    # Built-in alias: only while the old file is absent and the new one is a plain file.
    names['__config__']={old:new for old,later in CONFIG_ALIAS.items() if not os.path.lexists(root/old)
                         for new in [next((x for x in later if not (root/x.split('/')[0]).is_symlink() and (root/x).is_file() and not (root/x).is_symlink()),None)] if new}
    cold_references(known,names,lambda p:_working_source(root,p),[p.relative_to(root).as_posix() for p in (root/'_Axis/ColdStorage').glob('*.md')])
    return arch,known,names,texts

def snapshot_context(root,revision):
    """Resolve Git checks against the chosen index/commit, not uncommitted source/registry bytes."""
    entries=_git_entries(root,revision);reader=_git_reader(root,revision,entries)
    settings=view_settings(reader);arch=archive_root(root,settings.decode('utf-8','replace') if settings else '',True)
    archive_rel=arch.relative_to(root).as_posix() if arch.is_relative_to(root) else None
    known=set();names={};texts={};present=set()
    for rel,(mode,_) in entries.items():
        if any(p in ('Secrets','.git','node_modules') for p in rel.split('/')):continue
        present.add(rel)
        present.update(p.as_posix() for p in PurePosixPath(rel).parents if p.as_posix()!='.')
        if rel.startswith(('_Axis/','_Dev/Evidence/','_Memos/')):known.update(IDENT.findall(rel))
        if in_scope(rel) and mode in ('100644','100755'):
            data=reader(rel);f=root/rel;texts[f]=data.decode('utf-8','replace')
            known.update(re.findall(r'session[^\n]{0,12}?('+IDENT.pattern+')',texts[f],re.I))
            names.setdefault(f.name,[]).append(f)
        elif archive_rel is not None and rel.startswith(archive_rel+'/') and rel.endswith('.md'):
            names.setdefault(Path(rel).name,[]).append(root/rel)
    deleted=reader('_Dev/Evidence/DELETED.md')
    if deleted:known.update(IDENT.findall(deleted.decode('utf-8','replace')))
    if archive_rel is not None:
        if archive_rel not in present:arch=None
    elif arch.is_dir():
        for dirpath,dirs,files in os.walk(arch):
            dirs[:]=[d for d in dirs if d not in ('Secrets','.git','node_modules')]
            for n in dirs+files:known.update(IDENT.findall(n))
            for n in files:
                if n.endswith('.md'):names.setdefault(n,[]).append(Path(dirpath)/n)
    else:arch=None
    def exists(path):
        path=Path(os.path.normpath(path))
        try:rel=path.relative_to(root).as_posix()
        except ValueError:return path.exists()
        return rel in present
    reference_history(root,known,names,reader,entries,revision)
    names['__config__']={old:new for old,later in CONFIG_ALIAS.items() if old not in entries
                         for new in [next((x for x in later if entries.get(x,('',''))[0] in ('100644','100755')),None)] if new}
    cold_references(known,names,reader,entries)
    return arch,known,names,texts,reader,exists

def coordination_metadata_lines(text,rel):
    if not re.match(r'^_Axis/(?:Archive/)?(?:Teams|Messages|Jobs|Schedules)/',rel):return set()
    try:
        import importlib.util
        spec=importlib.util.spec_from_file_location('axis_record_format',Path(__file__).with_name('coordination-record.py'))
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module.reference_metadata_lines(text)
    except (OSError,ValueError,TypeError,AttributeError,RecursionError):return set()

WARNING_KINDS={'EXTERNAL-LINK','HISTORICAL-LINK'}
ANCHORS=('AGENTS.md','CLAUDE.md','GEMINI.md','_Axis/MANIFEST.md','_Axis/PRACTICES.md','_Axis/RULES.md','_Temp')
# A nested project keeps its brief in _Instructions/ once moved, and in _Config/ or _Axis/ before; neither folder is an anchor.
BRIEFS=('_Instructions/PROJECT.md','_Config/PROJECT.md','_Axis/PROJECT.md')

def foreign_link(root,f,target,exists=None):
    from urllib.parse import unquote
    if target.startswith('parent:'):return True
    if re.match(r'^[a-z][a-z0-9+.-]*:',target,re.I) or target.startswith('#'):return False
    value=unquote(target.split('#',1)[0].split('?',1)[0])
    if not value:return False
    local=Path(os.path.normpath(f.parent/value))
    if not local.is_relative_to(root):return True
    check=exists or (lambda p:p.exists())
    # Only inspect anchors along this target's path; never traverse or read child instructions.
    for ancestor in (local,*local.parents):
        if ancestor==root:break
        if any(all(test(ancestor/a) for a in ANCHORS) and any(test(ancestor/b) for b in BRIEFS) for test in (check,lambda p:p.exists())):return True
    return False

def scan(root,arch,known,names,f,text,rel,exists=None):
    """Findings in one file: (kind, line, detail, write-once?)."""
    from urllib.parse import unquote
    if rel==EXCEPTIONS_PATH:return []
    receipt=receipt_data(text.encode('utf-8'))
    if receipt and rule_kind(rel)=='Logs' and (receipt['kind']!='archive-round' or rel in names.get('__round_logs__',())):
        text=re.sub(r'^```axis-record-receipt\n.*?\n```\s*$',lambda m:'\n'*m[0].count('\n'),text,flags=re.M|re.S)
    out=[]
    kind=rule_kind(rel);done=(kind=='Tasks' and (field(text,'status') or '').casefold() in ('completed','cancelled')) or (kind in ('Followups','Reminders') and (field(text,'outcome') or 'N/A') not in ('N/A',''))
    worm=kind in WORM or done or rel.startswith(('_Axis/Archive/','ARCHIVE/'))
    metadata=coordination_metadata_lines(text,rel)
    for i,line in enumerate(text.splitlines(),1):
        if i in metadata:continue
        if re.match(r'^\s*"(?:created|updated|expires|deadline|authority_expires|session|issuer_session)"\s*:',line):continue
        if VALUE.match(line) or '<!-- compiled:' in line or re.fullmatch(r'\s*[\w-]+:\s*'+IDENT.pattern+r'\s*',line) or re.match(r'#+ .* - '+IDENT.pattern+r'\s*$',line):continue
        bare=re.sub(r'[a-z][a-z0-9+.-]*://\S+',lambda u:' '*len(u.group(0)),line,flags=re.I)
        foreign=[]
        for match in LINK.finditer(line):
            if foreign_link(root,f,match[1],exists):foreign.append((match.start(),match.end(),match[1]))
        for match in re.finditer(r'parent:[^\s`<>\)]+',line):foreign.append((match.start(),match.end(),match[0]))
        legacy=re.search(r'delegated by parent supervision record\s+[`*]*(?:_Axis/Supervision/)?('+IDENT.pattern+r')',line,re.I)
        if legacy:foreign.append((legacy.start(),legacy.end(),'parent:_Axis/Supervision/'+legacy[1]+'.md'))
        emitted=set()
        for start,end,target in foreign:
            bare=bare[:start]+' '*(end-start)+bare[end:]
            if target not in emitted:out.append(('EXTERNAL-LINK',i,target,worm));emitted.add(target)
        # Scratch path components are file names, not record references. Mask only that span;
        # a bare identifier beside it and ordinary Markdown destination checks still apply.
        bare=re.sub(r"(?<![\w])_Temp/[^\s`<>\[\]()\"']+",lambda m:' '*len(m[0]),bare)
        for m in NEAR.finditer(bare):
            tok=m.group(0).rstrip('.:');full=IDENT.match(tok)
            if not full:
                if re.fullmatch(r'\d{4}\.\d{2}\.\d{2}\.\d{2}',tok) or line[m.end():].lstrip().startswith('UTC'):continue
                out.append(('MALFORMED',i,tok,worm))
            elif tok[full.end():].startswith('.tsclaim') or SESSION_WORD.search(line[:m.start()]):continue
            elif full.group(0) not in known and full.group(0)!=f.stem:
                out.append(('ACKNOWLEDGED' if re.match(r'[`*_]*\s*\(missing\)',line[m.end():]) else 'UNRESOLVED',i,full.group(0),worm))
        for m in LINK.finditer(line):
            target=m.group(1)
            if foreign_link(root,f,target,exists) or re.match(r'^[a-z][a-z0-9+.-]*:',target,re.I) or target.startswith(('#','/')):continue
            t=unquote(target.split('#',1)[0].split('?',1)[0])
            if not t or (exists(f.parent/t) if exists else (f.parent/t).exists()):continue
            local=Path(os.path.normpath((f.parent/t).as_posix()))
            cold=names.get('__cold__',{}).get(local.relative_to(root).as_posix()) if local.is_relative_to(root) else None
            if cold:
                out.append(('HISTORICAL-LINK',i,target+' -> cold locator '+cold,worm));continue
            builtin=names.get('__config__',{}).get(local.relative_to(root).as_posix()) if local.is_relative_to(root) else None
            if builtin:
                out.append(('HISTORICAL-LINK',i,target+' -> '+builtin,worm));continue
            alias=names.get('__history__',{}).get(local.relative_to(root).as_posix()) if local.is_relative_to(root) else None
            if alias:
                out.append(('HISTORICAL-LINK',i,target+' -> '+alias,worm));continue
            if arch:
                try:
                    sub=local.relative_to(root/'_Axis/Archive') if local.is_relative_to(root/'_Axis/Archive') else local.relative_to(root)
                    if exists(arch/sub) if exists else (arch/sub).exists():continue
                except ValueError:pass
            alt=[q for q in names.get(Path(t).name,[]) if q!=f]
            if alt:out.append(('MOVED-LINK',i,target+' -> '+(alt[0].relative_to(root).as_posix() if alt[0].is_relative_to(root) else 'Archive/'+alt[0].relative_to(arch).as_posix()),worm))
            else:out.append(('BROKEN-LINK',i,target,worm))
    return out

def report(found,count,arch):
    counts={k:0 for k in ('MALFORMED','UNRESOLVED','BROKEN-LINK','MOVED-LINK')}
    seen=sum(1 for _,x in found if x[0]=='ACKNOWLEDGED');ack=sum(1 for _,x in found if x[0]==ACK_EXCEPTION)
    visible=[x for x in found if x[1][0]!='ACKNOWLEDGED'];problems=[x for x in visible if x[1][0]!=ACK_EXCEPTION and x[1][0] not in WARNING_KINDS]
    for _,(k,_,_,_) in problems:counts[k]+=1
    rows=[f'{k} {rel}:{i} {d}'+(' (write-once)' if w else '') for rel,(k,i,d,w) in visible]
    lines=rows[:LIMIT*4]+([f'... {len(rows)-LIMIT*4} more'] if len(rows)>LIMIT*4 else [])
    summary=', '.join(f'{v} {k.lower()}' for k,v in counts.items())
    warns=sum(x[1][0] in WARNING_KINDS for x in visible)
    summary+=f', {warns} warning(s)' if warns else ''
    summary+=f', {seen} acknowledged missing' if seen else ''
    summary+=f', {ack} acknowledged exception(s)' if ack else ''
    return (1 if problems else 0),([] if arch else ['NOTE: Archive Location unavailable; archived targets were not checked'])+lines+[('FINDINGS: ' if problems else 'OK: ')+summary+f' in {count} files']

def relof(root,arch,f):
    return f.relative_to(root).as_posix() if f.is_relative_to(root) else 'ARCHIVE/'+f.relative_to(arch).as_posix()

def links(root,scopes,with_archive):
    try:
        entries=load_exceptions(root)
        arch,known,names,texts=context(root,scopes,with_archive);found=[];raw={}
        reader=lambda rel:_working_source(root,rel,arch)
        for f,text in texts.items():
            rel=relof(root,arch,f)
            try:data=reader(rel)
            except ExceptionsError:data=None
            raw[rel]=scan(root,arch,known,names,f,data.decode('utf-8','replace') if data is not None else text,rel)
            findings=apply_exceptions(entries,rel,data,raw[rel]) if data is not None else raw[rel]
            found+=[(rel,x) for x in findings]
        code,lines=report(found,len(texts),arch)
        return code,exception_diagnostics(entries,reader,raw)+lines
    except SettingsError as error:return 1,['REFUSED: '+str(error)]
    except ExceptionsError as error:return 1,['REFUSED: invalid '+EXCEPTIONS_PATH+': '+str(error)]

def moved_finding_key(root,f,kind,detail):
    """A link finding of a moved project file is known by its kind and the project-relative path it resolves to, with
    enclosing angle brackets removed, not by its text."""
    from urllib.parse import unquote
    if kind not in ('BROKEN-LINK','MOVED-LINK','HISTORICAL-LINK','EXTERNAL-LINK'):return kind,detail
    target=detail.split(' -> ',1)[0]
    if target.startswith('<') and target.endswith('>'):target=target[1:-1]
    if re.match(r'^[a-z][a-z0-9+.-]*:',target,re.I):return kind,target
    local=Path(os.path.normpath((f.parent/unquote(target.split('#',1)[0].split('?',1)[0])).as_posix()))
    return kind,(local.relative_to(root).as_posix() if local.is_relative_to(root) else local.as_posix())

def in_scope(rel):
    return rel!=EXCEPTIONS_PATH and rel.endswith('.md') and any(rel==s or rel.startswith(s+'/') for s in SCOPE)

def links_range(root,span):
    """Handoff check (^resume): scan the in-scope files a received range changed."""
    if not exact_repo(root):return 2,['UNAVAILABLE: no Git repository at this root']
    if span.count('..')!=1 or '...' in span:return 2,['UNAVAILABLE: --range requires {old}..{new}']
    old,new=span.split('..');ends=[]
    for ref in (old or 'HEAD',new or 'HEAD'):
        oid=git(root,'rev-parse','--verify','--end-of-options',ref+'^{commit}')
        if oid is None:return 2,['UNAVAILABLE: range endpoint is not a commit']
        ends.append(oid.decode().strip())
    raw=git(root,'diff','--name-only','-z',*ends,'--')
    if raw is None:return 2,['UNAVAILABLE: git diff '+span+' failed']
    try:
        arch,known,names,_,reader,exists=snapshot_context(root,ends[1]);entries=load_exceptions(root,reader=reader)
        paths=set(raw.decode('utf-8','surrogateescape').split('\0'));found=[];findings={};n=0;warnings=[]
        if EXCEPTIONS_PATH in paths:
            paths.update(e['path'] for e in entries)
            try:paths.update(e['path'] for e in load_exceptions(root,revision=ends[0]))
            except ExceptionsError as error:warnings.append('NOTE: invalid prior exception registry: '+str(error))
        for rel in sorted(p for p in paths if p and in_scope(p)):
            data=reader(rel)
            if data is None:continue
            n+=1;findings[rel]=scan(root,arch,known,names,root/rel,data.decode('utf-8','replace'),rel,exists)
            found+=[(rel,x) for x in apply_exceptions(entries,rel,data,findings[rel])]
        code,lines=report(found,n,arch)
        return code,warnings+exception_diagnostics(entries,reader,findings)+lines
    except ExceptionsError as error:return 1,['REFUSED: invalid '+EXCEPTIONS_PATH+' or Git source view: '+str(error)]

def links_staged(root):
    """Commit check (^save): refuse a reference problem a staged record adds; problems already at HEAD are history."""
    if not exact_repo(root):return 2,['UNAVAILABLE: no Git repository at this root']
    raw=git(root,'diff','--cached','--name-only','-z','--diff-filter=AMRD')
    if raw is None:return 2,['UNAVAILABLE: git diff --cached failed']
    try:
        arch,known,names,_,reader,exists=snapshot_context(root,'INDEX');entries=load_exceptions(root,reader=reader)
        head_view=None;head_entries=[];warnings=[];head_valid=True
        if has_head(root):
            # Two differing Settings at HEAD give no baseline; the commit that removes one copy must stay possible.
            try:head_view=snapshot_context(root,'HEAD')
            except SettingsError as error:warnings=['NOTE: no historical baseline exemptions: at HEAD '+str(error)]
        if head_view:
            try:head_entries=load_exceptions(root,reader=head_view[4])
            except ExceptionsError as error:
                head_valid=False;warnings=['NOTE: invalid HEAD exception registry; no historical baseline exemptions: '+str(error)]
        paths=set(raw.decode('utf-8','surrogateescape').split('\0'));new=[];findings={};n=0
        if EXCEPTIONS_PATH in paths:paths.update(e['path'] for e in entries+head_entries)
        for rel in sorted(p for p in paths if p and in_scope(p)):
            staged=reader(rel)
            if staged is None:continue
            n+=1;f=root/rel;head=head_view[4](rel) if head_view else None;before={};hrel=rel
            # A newly moved file or removed identical old twin carries the old layout's finding baseline.
            if head_view and rel in CONFIG_SOURCE:
                for oldrel in CONFIG_SOURCE[rel]:
                    oldhead=head_view[4](oldrel)
                    if oldhead is not None and (head is None or (head==oldhead and reader(oldrel) is None)):
                        head=oldhead;hrel=oldrel;break
            hf=root/hrel;key=(lambda file,k,d:moved_finding_key(root,file,k,d)) if hrel!=rel else (lambda file,k,d:(k,d))
            if head is not None and head_valid:
                ha,hk,hn,_,_,he=head_view
                prior=apply_exceptions(head_entries,hrel,head,scan(root,ha,hk,hn,hf,head.decode('utf-8','replace'),hrel,he))
                for k,_,d,_ in prior:
                    if k not in ('ACKNOWLEDGED',ACK_EXCEPTION):before[key(hf,k,d)]=before.get(key(hf,k,d),0)+1
            findings[rel]=scan(root,arch,known,names,f,staged.decode('utf-8','replace'),rel,exists)
            for x in apply_exceptions(entries,rel,staged,findings[rel]):
                if x[0]=='ACKNOWLEDGED':continue
                if x[0]!=ACK_EXCEPTION and before.get(key(f,x[0],x[2]),0):before[key(f,x[0],x[2])]-=1
                else:new.append((rel,x))
        approvals=approved_paths(root,'links')
        new=[(rel,(ACK_EXCEPTION,x[1],x[2]+' (User-approved checkpoint override)',x[3])) if rel in approvals and x[0] not in WARNING_KINDS else (rel,x) for rel,x in new]
        diagnostics=warnings+exception_diagnostics(entries,reader,findings);code,lines=report(new,n,arch)
        if code:
            count=sum(x[0]!=ACK_EXCEPTION and x[0] not in WARNING_KINDS for _,x in new)
            return 1,diagnostics+lines[:-1]+[f'REFUSED: {count} new reference problem(s) in staged records; fix them (copy each identifier from disk) before committing']
        return 0,diagnostics+(lines if any(x[0]==ACK_EXCEPTION or x[0] in WARNING_KINDS for _,x in new) else ['OK'])
    except ExceptionsError as error:return 1,['REFUSED: invalid '+EXCEPTIONS_PATH+' or Git source view: '+str(error)]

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

def staged_round(root,path,value,reader,rebased=None):
    """Verify every row. For a changed target, HEAD proves its source bytes;
    the final gate also requires archive_rebasing's exact correction chain."""
    body=reader(path)
    if body is None or len(body)>8192:raise ExceptionsError('missing or oversized archive round receipt')
    rows=round_rows(value,reader)
    for src,dst,digest in rows:
        target=reader(dst)
        if target is not None:
            if hashlib.sha256(target).hexdigest()==digest:continue
            if (rebased is None or (src,dst) in rebased) and blob_digest(root,'HEAD',src)==digest:continue
        else:
            source=reader(src)
            if git(root,'check-ignore','-q','--',dst) is not None:
                target=_working_source(root,dst)
                if target is not None:
                    if hashlib.sha256(target).hexdigest()!=digest:raise ExceptionsError('archive move bytes differ or are missing: '+src+' -> '+dst)
                    if source is None and blob_digest(root,'HEAD',src)==digest:continue
            # A matching source permits intent to be staged before its move.
            if source is not None and hashlib.sha256(source).hexdigest()==digest:continue
        raise ExceptionsError('archive move bytes differ or are missing: '+src+' -> '+dst)
    return rows


def archive_receipt_entries(root,entries):
    """Split a guessed rename to a fresh receipt only after finding the real, byte-identical archive copy."""
    lists={path for status,path,_ in entries if status=='A' and ROUND_LIST.fullmatch(path)}
    if not lists:return entries
    result=[];reader=None

    def preserved(old,new):
        nonlocal reader
        value=receipt_data(git(root,'show',':'+new))
        if not value or value['kind']!='archive-round':return False
        path=value.get('list')
        if not isinstance(path,str) or path not in lists or ever_committed(root,path) or ever_committed(root,new):return False
        if reader is None:reader=_git_reader(root,'INDEX')
        for src,dst,digest in round_rows(value,reader):
            if src!=old:continue
            if git(root,'show','HEAD:'+dst) is not None:return False
            data=reader(dst)
            if data is None and git(root,'check-ignore','-q','--',dst) is not None:
                data=_working_source(root,dst)
            return data is not None and hashlib.sha256(data).hexdigest()==digest and data==git(root,'show','HEAD:'+old)
        return False

    for status,old,new in entries:
        if status.startswith('R') and status!='R100' and new and re.fullmatch(r'_Axis/Logs/'+IDENT.pattern+r'\.md',new):
            try:
                if preserved(old,new):
                    result.extend([('D',old,None),('A',new,None)])
                    continue
            except ExceptionsError:pass
        result.append((status,old,new))
    return result


def staged_round_errors(root,paths,rebased):
    """Validate new rounds even for pure renames, without requiring a link to expose a bad list."""
    errors=[];claimed=set()
    lists={p for p in paths if ROUND_LIST.fullmatch(p)}
    reader=None
    for path in paths:
        if not MOVE_LOG.fullmatch(path):continue
        raw=git(root,'show',':'+path)
        value=receipt_data(raw)
        if not value or value['kind']!='archive-round':continue
        try:
            if reader is None:reader=_git_reader(root,'INDEX')
            if Path(path).parent.as_posix()!='_Axis/Logs':
                # Archiving the original Log transfers its claim. Another
                # archived copy cannot claim the same list under a new name.
                prior=[folder+'/'+Path(path).name for folder in ('_Axis/Logs','_Axis/Logs/Archive','_Axis/Archive/Logs')]
                others=[old for old in prior if old!=path]
                if all(reader(old) is None for old in others) and any(git(root,'show','HEAD:'+old)==raw for old in others):continue
                if not isinstance(value.get('list'),str):raise ExceptionsError('invalid archive round receipt')
                if value['list'] in lists:raise ExceptionsError('publish a new archive receipt Log under _Axis/Logs')
                raise ExceptionsError('archive move list already has a receipt Log')
            staged_round(root,path,value,reader,rebased)
            list_path=value['list']
            if list_path in claimed or list_path not in lists or ever_committed(root,list_path):
                raise ExceptionsError('archive move list already has a receipt Log: '+list_path)
            claimed.add(list_path)
        except ExceptionsError as error:errors.append('WRITE-ONCE '+path+': '+str(error))
    errors.extend('WRITE-ONCE '+p+': archive move list needs its receipt Log' for p in sorted(lists-claimed))
    return errors


def write_once(root):
    if not exact_repo(root):return 2,['UNAVAILABLE: no Git repository at this root']
    if not has_head(root):
        added=git(root,'diff','--cached','--name-only','-z','--diff-filter=A')
        if added is None:return 2,['UNAVAILABLE: git diff --cached failed']
        errors=staged_round_errors(root,added.decode('utf-8','surrogateescape').split('\0'),set())
        return (1,errors) if errors else (0,['OK'])
    raw=git(root,'-c','core.quotePath=false','diff','--cached','--no-ext-diff','--name-status','-z','-M','HEAD')
    if raw is None:return 2,['UNAVAILABLE: git diff --cached failed']
    tokens=raw.decode('utf-8','surrogateescape').split('\0');entries=[];i=0
    while i<len(tokens) and tokens[i]:
        status=tokens[i]
        if status[:1] in 'RC':entries.append((status,tokens[i+1],tokens[i+2]));i+=3
        else:entries.append((status,tokens[i+1],None));i+=2
    entries=archive_receipt_entries(root,rename_entries(entries))
    exempt=update_exempt(root,[p for s,p,_ in entries if s=='A'])|corrections(root,[p for s,p,_ in entries if s=='A'])|cosmetic_corrections(root,[p for s,p,_ in entries if s=='A'])
    # A move Git did not pair (heavy edit, rename limit) keeps its identity: pair a deletion and an addition by name.
    deleted={}
    for status,path,_ in entries:
        if status=='D':deleted.setdefault(Path(path).name,[]).append(path)
    for status,path,_ in list(entries):
        candidates=deleted.get(Path(path).name,[]) if status=='A' and not update_transaction(path) else []
        candidates=[old for old in candidates if not update_transaction(old) and (Path(old).parent==Path(path).parent or NAME.fullmatch(Path(path).name))]
        old=candidates[0] if len(candidates)==1 else None
        if old and git(root,'rev-parse','HEAD:'+old)!=git(root,'rev-parse',':'+path):entries.append(('R000',old,path))
    overrides=approved_paths(root,'write-once');refused=[];rebased=archive_rebasing(root,entries,[p for s,p,_ in entries if s=='A'])
    refused.extend(staged_round_errors(root,[new or path for status,path,new in entries if status[:1] in 'AMR'],rebased))
    for status,path,new in entries:
        if status[:1] in 'MTR' and status!='R100' and MOVE_LOG.fullmatch(path) and round_log(path,git(root,'show','HEAD:'+path)):
            refused.append('WRITE-ONCE '+path+': archive round receipts are immutable')
            continue
        if ROUND_LIST.fullmatch(path):
            if status[:1] in 'MTRD':refused.append('WRITE-ONCE '+path+': archive move lists are retained unchanged')
            continue
        if path.startswith('_Axis/Merges/') and status[:1] in 'DR':why=rule(root,path);label=path+(' -> '+new if new else '')
        elif status[:1] in 'MT':why=rule(root,path);label=path
        elif status[:1]=='R' and status!='R100' and (path,new) not in rebased:why=rule(root,path);label=path+' -> '+new;why=why and why+' (renamed with changes)'
        else:continue
        if why and path not in exempt and not (path in overrides and (new is None or new in overrides)):refused.append('WRITE-ONCE '+label+': '+why)
    if refused:return 1,refused[:LIMIT]+[f'REFUSED: {len(refused)} write-once file(s) changed; do not commit; show User these paths and ask how to proceed']
    return 0,['OK']

def gate(root,session=None):
    """Run all three commit checks; any refusal refuses, and a check that cannot run sends the caller to the manual steps."""
    def once():
        out=[];codes={}
        for name,run in (('names',lambda:names(root,None)),('write-once',lambda:write_once(root)),('links --staged',lambda:links_staged(root))):
            try:code,lines=run()
            except Exception as error:code,lines=2,['UNAVAILABLE: '+type(error).__name__+' while checking']
            codes[name]=code;out+=[name+': '+line for line in lines]
        return codes,out
    codes,out=once()
    findings=[line.split(': ',1)[1] for line in out if line.startswith('links --staged: ')]
    # A rerun reuses a staged warnings Log for the same findings instead of adding another.
    if session and not any(codes.values()) and not any(v.get('warnings')==[x[:500] for x in findings if x.split(' ',1)[0] in WARNING_KINDS][:5] for _,v in staged_receipts(root,'warnings')):
        try:logged=warning_receipt(root,session,findings)
        except Exception as error:return 1,out+['REFUSED: warning Log could not be recorded: '+str(getattr(error,'code',error)),'GATE REFUSED: links --staged']
        if logged:
            if subprocess.run(['git','-C',str(root),'add','--',logged],capture_output=True,timeout=30).returncode:return 1,out+['GATE REFUSED: could not stage the warning Log '+logged]
            codes,out=once();out.insert(0,'RECORDED: '+logged+' (staged; checks rerun)')
    refused=[n for n,c in codes.items() if c==1];unavailable=[n for n,c in codes.items() if c==2]
    if refused:return 1,out+['GATE REFUSED: '+', '.join(refused)+'; do not commit']
    if unavailable:return 2,out+['GATE UNAVAILABLE: '+', '.join(unavailable)+'; use the manual steps for these checks']
    return 0,out+['GATE OK']

def main():
    p=argparse.ArgumentParser(description='Axis pre-commit record checks');p.add_argument('--root',default='.')
    sub=p.add_subparsers(dest='check',required=True);n=sub.add_parser('names');n.add_argument('--since');sub.add_parser('write-once')
    c=sub.add_parser('correct');c.add_argument('--path',required=True);c.add_argument('--old',required=True);c.add_argument('--new',required=True);c.add_argument('--link',action='store_true')
    k=sub.add_parser('links');k.add_argument('--scope',action='append');k.add_argument('--archive',action='store_true')
    k.add_argument('--staged',action='store_true');k.add_argument('--range');k.add_argument('--log-warnings',action='store_true');k.add_argument('--session')
    m=sub.add_parser('record-move');m.add_argument('--session',required=True);m.add_argument('--path',required=True);m.add_argument('--to',required=True);m.add_argument('--reason',required=True);m.add_argument('--recover',action='store_true')
    g=sub.add_parser('gate');g.add_argument('--session')
    o=sub.add_parser('approve');o.add_argument('--session',required=True);o.add_argument('--check',dest='approved_check',choices=('links','write-once'),required=True);o.add_argument('--path',action='append',required=True);o.add_argument('--reason',required=True);o.add_argument('--user-words',required=True);o.add_argument('--authority')
    a=p.parse_args();root=Path(os.path.abspath(a.root))
    if a.check=='names' and a.since is not None and not re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z',a.since):
        print('UNAVAILABLE: --since is not a Session ID');return 2
    if not (root/'_Axis').is_dir():print(('GATE ' if a.check=='gate' else '')+'UNAVAILABLE: run from the project root');return 2
    if a.check in ('record-move','approve'):
        try:
            path=move_receipt(root,a.session,a.path,a.to,a.reason,a.recover) if a.check=='record-move' else approval_receipt(root,a.session,a.approved_check,a.path,a.reason,a.user_words,a.authority)
            print('RECORDED: '+path);return 0
        except Exception as error:print('REFUSED: '+str(getattr(error,'code',error)));return 1
    if a.check=='links' and a.log_warnings and (not a.staged or not a.session):p.error('--log-warnings requires --staged and --session')
    if a.check=='gate' and a.session is not None and not re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z',a.session):
        print('GATE UNAVAILABLE: --session is not a Session ID');return 2
    if a.check=='gate':code,lines=gate(root,a.session)
    elif a.check=='links':code,lines=links_staged(root) if a.staged else links_range(root,a.range) if a.range else links(root,a.scope or SCOPE,a.archive)
    else:code,lines=names(root,a.since) if a.check=='names' else correct(root,a.path,a.old,a.new,a.link) if a.check=='correct' else write_once(root)
    if a.check=='links' and a.log_warnings:
        try:
            logged=warning_receipt(root,a.session,lines)
            if logged:lines.append('RECORDED: '+logged+'; stage this Log and re-run the three checks before committing')
        except Exception as error:code=1;lines.append('REFUSED: warning Log could not be recorded: '+str(getattr(error,'code',error)))
    for line in lines:print(line)
    return code

if __name__=='__main__':sys.exit(main())
