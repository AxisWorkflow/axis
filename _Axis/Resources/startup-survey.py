#!/usr/bin/env python3
"""Optional one-call startup survey. Python3/POSIX only; one bounded localhost probe, no model calls.

Runs Start-Session's mechanical checks under the retained startup admission, using the
unchanged startup-state.py record operations for every Flag write. The Agent keeps
eligibility, instruction loading, semantic reads, queue handling and presentation.
Detect-Capabilities.md > Optional Startup Survey defines the contract; the numbered
Start-Session steps remain the complete fallback.
"""
from __future__ import annotations
import argparse,importlib.util,json,os,platform,re,secrets,subprocess,sys,time,urllib.request
from pathlib import Path
sys.dont_write_bytecode=True
_spec=importlib.util.spec_from_file_location('axis_startup_state',Path(__file__).with_name('startup-state.py'))
state=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(state)
Fault,need,stamp,parse_stamp=state.Fault,state.need,state.stamp,state.parse_stamp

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
SURVEYED=[r for r in ROLE_TABLE if r['cls']=='session' and r['survey']]

def network_mount(root):
    """File-system type when the project sits on a network mount (smbfs, cifs, nfs, afpfs, webdav), else None."""
    try:out=subprocess.run(['mount'],capture_output=True,text=True,timeout=5).stdout
    except (OSError,subprocess.SubprocessError):return None
    best=None
    for line in out.splitlines():
        m=re.match(r'^(.*?) on (/.*?) (?:\(|type )([a-z0-9]+)',line)
        if m and (str(root)==m.group(2) or str(root).startswith(m.group(2).rstrip('/')+'/')) and (best is None or len(m.group(2))>len(best[0])):best=(m.group(2),m.group(3))
    return best[1] if best and best[1] in ('smbfs','cifs','smb3','nfs','nfs4','afpfs','webdav') else None

def inventory(self, name):
    """Queue inventory under Start-Session: confirmed empty only for a readable ordinary directory holding at most an ordinary .gitkeep."""
    try:directory=self.path(name,kind='directory')
    except Fault as error:return {'state':'missing' if error.code=='missing_path' else 'unsafe','entries':[]}
    entries=[];unexpected=False
    for entry in sorted(os.scandir(directory),key=lambda e:e.name):
        if name=='_Axis/Submissions' and entry.name=='_received' and entry.is_dir(follow_symlinks=False):continue
        if name=='_Axis/Submissions' and entry.name in ('_migration.md','_migration-complete.md') and entry.is_file(follow_symlinks=False):continue
        if entry.name=='.gitkeep' and entry.is_file(follow_symlinks=False):continue
        entries.append(entry.name)
        if entry.is_symlink() or not entry.is_file(follow_symlinks=False) or entry.name.startswith('.'):unexpected=True
    return {'state':'empty' if not entries else 'unexpected' if unexpected else 'nonempty','entries':entries[:50],'count':len(entries)}

def open_records(self, name):
    """Open Follow-Ups or Reminders: live records whose outcome is N/A or absent; the family Archive is history."""
    count=0;malformed=[];directory=self.path(name,kind='directory')
    for item in sorted(os.scandir(directory),key=lambda e:e.name):
        entry=item.name
        if entry in ('.gitkeep','.DS_Store') and item.is_file(follow_symlinks=False):continue
        if entry=='Archive' and item.is_dir(follow_symlinks=False):continue
        try:
            if not re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z\.md',entry) or not item.is_file(follow_symlinks=False):raise ValueError(entry)
            # The structured fields sit at the top; a bounded header read suffices.
            fd=os.open(self.path(name+'/'+entry),os.O_RDONLY|os.O_NOFOLLOW)
            try:header=os.read(fd,16384).decode('utf-8','replace')
            finally:os.close(fd)
        except (OSError,ValueError,Fault):count+=1;malformed.append(entry);continue
        outcome=next((m[1].strip().strip('*').strip() for m in (re.fullmatch(r'outcome:[ \t]*(.*)',line.strip()) for line in header.splitlines()) if m),'N/A')
        if outcome in ('N/A',''):count+=1
    return {'open_count':count,'malformed':malformed[:50],'malformed_count':len(malformed)}

def note_index(project, settings):
    """Check the stamp on each file. Read a subject only while the index has room."""
    settings = settings.replace('\r\n', '\n')
    def number(name, default):
        sections = re.findall(r'^### ' + name + r'[ \t]*\n(.*?)(?=^##+ |\Z)', settings, re.M | re.S)
        values = re.findall(r'^\*\*Value:\*\*[ \t]*([^\n]*)$', sections[0], re.M) if len(sections) == 1 else []
        value = values[0].strip() if len(values) == 1 else ''
        if re.fullmatch(r'[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+', value):
            digits = value.replace(',', '').lstrip('0') or '0'
            number = int(digits) if len(digits) <= 6 else 100001
            if name == 'Startup Note Subjects' or number <= 100000:
                return number
        return default

    maximum = number('Max Notes', None)
    limit = number('Startup Note Subjects', 250)
    limit = min(limit, maximum if maximum is not None else 5000)
    with os.scandir(project.path('_Axis/Notes', kind='directory')) as entries:
        names = sorted((e.name for e in entries if re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z\.md', e.name)
                        and e.is_file(follow_symlinks=False)), reverse=True)
    subjects = []
    unreadable = []
    failures = 0
    obsolete = 0
    count = 0
    for name in names:
        try:
            selected = len(subjects) < limit
            with os.fdopen(project.open_existing('_Axis/Notes/' + name), 'rb') as stream:
                # Probe before the buffered reader can fetch any of an unselected body.
                prefix = os.read(stream.fileno(), 11)
                if prefix == b'OBSOLETE - ':
                    obsolete += 1
                    continue
                if selected:
                    line = prefix.partition(b'\n')[0] if b'\n' in prefix else prefix + stream.readline(790)
                    subjects.append(line.rstrip(b'\r\n').decode('utf-8', 'replace')[:200])
                count += 1
        except (OSError, Fault):
            failures += 1
            if len(unreadable) < limit:
                unreadable.append(name)
    result = {'count': count, 'over_limit': maximum is not None and count > maximum,
              'subjects': subjects, 'obsolete_in_live': obsolete}
    if failures:
        result['unreadable'] = unreadable
        if failures > len(unreadable):
            result['unreadable_count'] = failures
    return result


def survey(self, model, harness, interaction, spawn, parallel):
    """Mechanical Start-Session checks in one call; the Agent keeps every semantic, queue-handling and overlay step."""
    need(self.state['phase']=='initialized','phase',self.owner_name);self.guard()
    for value in (model,harness,interaction):need(isinstance(value,str) and 0<len(value)<=128 and value.strip()==value and '\n' not in value,'arguments')
    need(spawn in ('yes','no') and parallel in ('yes','no') and interaction in ('interactive','headless','channel','unknown'),'arguments')
    import platform,subprocess,urllib.request
    report={'status':'surveyed','session':self.sid,'notices':[]}
    # Capabilities (Detect-Capabilities Step 2): the Agent supplies model, spawn and parallel from its own tool inventory.
    try:shell='yes' if subprocess.run(['/bin/sh','-c','uname -s && date -u +"%Y.%m.%d"'],capture_output=True,timeout=5).returncode==0 else 'no'
    except (OSError,subprocess.SubprocessError):shell='no'
    local='no'
    if shell=='yes':
        try:
            with urllib.request.urlopen('http://localhost:11434/v1/models',timeout=2) as response:local='yes' if response.status==200 else 'no'
        except Exception:local='no'
    # Cloud-sync classification keeps a nonsecret reason (2.02) so a wrong verdict can be diagnosed and corrected.
    path=str(self.root).lower();term=next((k for k in ('Library/CloudStorage','Mobile Documents','com~apple~CloudDocs','Dropbox','OneDrive','Google Drive') if k.lower() in path),'')
    cloud,reason=('yes',f"the folder path contains '{term}'") if term else ('no','no cloud-storage term in the folder path and no sync marker above it')
    if cloud=='no':
        mark=next((f"{m} beside an enclosing folder" for parent in self.root.parents for m in ('.dropbox','.dropbox.cache') if (parent/m).exists()),'')
        if mark:cloud,reason='yes',f'a Dropbox marker ({mark})'
    policy=self.setting('Storage Policy')
    if policy!='auto':
        storage='serialized'
        if policy!='single-writer':report['notices'].append('storage-policy-missing-or-malformed')
    elif cloud=='yes':storage='serialized'
    elif network_mount(self.root):
        # Shared network folder: on Apple's SMB server, folder-lock handoffs showed overlapping or stale state in
        # 93 of 1,800 handoffs and lost updates (multi-user Phase 2, 2026-10-04), so writers serialize here.
        storage='serialized';report['network_folder']=network_mount(self.root)
    else:
        probe=self.path('_Temp/.startup-survey-'+secrets.token_hex(8),missing=True);moved=probe.with_name(probe.name+'.moved')
        try:
            probe.write_bytes(b'probe\n');need(probe.read_bytes()==b'probe\n','probe');os.replace(probe,moved)
            need(moved.read_bytes()==b'probe\n' and moved.stat().st_mtime>0,'probe');storage='atomic'
        except (OSError,Fault):storage='unknown'
        finally:
            for q in (probe,moved):
                try:q.unlink()
                except FileNotFoundError:pass
    caps={'model':model,'host-spawn':spawn,'host-parallel':parallel,'host-shell':shell,'host-local-llm':local,'host-cloud-sync':cloud,'host-storage':storage}
    self.record_capabilities(json.dumps(caps));report['capabilities']=caps
    access_spec=importlib.util.spec_from_file_location('axis_model_access',Path(__file__).with_name('model-access.py'))
    access=importlib.util.module_from_spec(access_spec);access_spec.loader.exec_module(access)
    access_mode=access.observed_mode()
    self.write_flag('model-access',access_mode+'\n'+stamp()+'\n')
    report['model_access']=access_mode
    if shell=='no':report['notices'].append('non-posix-shell')
    report['cloud_reason']=reason
    if cloud=='yes':report['notices'].append('cloud-synced-folder')
    # Environment signature (Portability > Optional Environment Signature): write only when unchanged; a change is returned for the Agent's validation.
    osclass={'Darwin':'macos','Linux':'linux','Windows':'windows'}.get(platform.system(),'unknown')
    current={'harness':harness,'os':osclass,'interaction':interaction,'storage':storage}
    environment={'state':'unavailable'}
    try:
        home=Path(os.path.expanduser('~/.axis'));instance=home/'instance-id'
        if not instance.exists():
            home.mkdir(mode=0o700,exist_ok=True);value=stamp()
            with open(instance,'x') as f:f.write(value+'\n')
        opaque=instance.read_text().strip();parse_stamp(opaque)
        old=(self.read('_Axis/Flags/environment-binding',optional=True) or '').splitlines()
        fields=dict(line.split(': ',1) for line in old[1:] if ': ' in line)
        changed=[k for k in current if fields.get(k)!=current[k]]
        if len(old)!=6 or old[0]!=opaque or 'verified' not in fields:environment={'state':'changed','fields':'binding-missing-or-malformed'}
        elif changed:environment={'state':'changed','fields':changed,'current':current}
        else:
            self.write_flag('environment-binding',opaque+'\n'+''.join(f'{k}: {v}\n' for k,v in current.items())+'verified: '+stamp()+'\n');environment={'state':'unchanged'}
    except (OSError,ValueError,Fault):environment={'state':'unavailable'}
    report['environment']=environment
    # Manifest presence (literal paths only) and Mindset provenance stamp.
    missing=[]
    manifest=re.split(r'^### Optional project files\n.*?(?=^### )',self.read('_Axis/MANIFEST.md'),flags=re.M|re.S)
    for literal in re.findall(r'^- (?:\*\*)?`([^`{}*|]+)`',''.join(manifest),re.M):
        if literal in ('README.md','LICENSE'):continue
        if not (self.root/literal.rstrip('/')).exists():missing.append(literal)
    report['manifest_missing']=missing
    mindset=self.read('_Instructions/MINDSET.md',optional=True) or '';stampline=re.findall(r'<!-- generated-from: (.*?) -->',mindset)
    settings=self.read('_Instructions/SETTINGS.md');mindset_part=settings.split('## Mindset Settings',1)[1] if '## Mindset Settings' in settings else ''
    expected=' '.join(f'{n}={v}' for n,v in re.findall(r'^### (\w+)\s*\n.*?^\*\*Value:\*\* ([^\n]*)$',mindset_part,re.M|re.S))
    report['mindset']='current' if stampline and stampline[-1]==expected else 'regenerate'
    # Markers: informational counts only; admission already excluded a fresh foreign Main.
    now=time.time();stale=0;census={r['survey_key']:([] if r['survey']=='list' else 0) for r in SURVEYED};ignored=[]
    for path in sorted(self.path('_Axis/Agents',kind='directory').glob('*.md')):
        if path.stem==self.sid:continue
        # The census counts Markers only. Any other entry (a name that is not a Session ID, a folder, a link, a file that
        # cannot be read) is named in a notice and left alone; it never stops the start (fault tolerance, 3.36).
        try:
            if not re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z',path.stem) or path.is_symlink() or not path.is_file():raise OSError(path.name)
            first=(path.read_text(errors='replace').splitlines() or [''])[0];dead=(path.with_suffix('.kill')).exists();age=now-path.stat().st_mtime
        except OSError:ignored.append(path.name);continue
        if age>=3600:stale+=1;continue
        row=next((r for r in SURVEYED if first.startswith(r['subject'].rstrip())),None)
        if dead or row is None:continue
        if row['survey']=='list':census[row['survey_key']].append(path.stem)
        else:census[row['survey_key']]+=1
    # Keys already in the report contract always appear; a newer row's key appears when it has a fresh session.
    report['markers']={'stale':stale,**{k:v for k,v in census.items() if v or k in ROLE_LEDGER['survey_keys']}}
    if ignored:
        report['markers']['ignored']=ignored[:50]
        shown=', '.join(''.join(c if c.isprintable() else '?' for c in n)[:80] for n in ignored[:10])+(f' and {len(ignored)-10} more' if len(ignored)>10 else '')
        one=len(ignored)==1
        report['notices'].append(f"{len(ignored)} item{'' if one else 's'} in _Axis/Agents/ {'is not a session record' if one else 'are not session records'} ({shown}); Axis ignored {'it' if one else 'them'} and left {'it' if one else 'them'} unchanged. Remove {'it' if one else 'them'} if not needed.")
    # Queues and Trash (inventory only), stale locks and claims, Notes count.
    report['queues']={name:inventory(self,'_Axis/'+name) for name in ('Followups','Reminders','Submissions')}
    for name in ('Followups','Reminders'):
        if report['queues'][name]['state'] in ('nonempty','unexpected'):report['queues'][name].update(open_records(self,'_Axis/'+name))
        elif report['queues'][name]['state']=='empty':report['queues'][name].update(open_count=0,malformed=[],malformed_count=0)
    report['legacy_requests']=inventory(self,'_Axis/Requests')
    report['pending_messages']=None
    try:
        message_view=self.read('_Axis/MESSAGES.md')
        if len(message_view.encode())<=65536:
            pending=re.search(r'^pending-count: ([0-9]+)$',message_view,re.M)
            if pending:report['pending_messages']=int(pending[1])
            main=re.search(r'^main-pending-count: ([0-9]+)$',message_view,re.M)
            uncertain=re.search(r'^main-uncertain-count: ([0-9]+)$',message_view,re.M)
            if main and uncertain and 'main-view: recipient-lifecycle/v1' in message_view:
                report['main_pending_messages']=int(main[1]);report['main_uncertain_messages']=int(uncertain[1])
    except (OSError,ValueError,Fault):pass
    report['coordination_indexes']=[n for n in ('TEAMS.md','MESSAGES.md','JOBS.md','SCHEDULES.md') if (self.root/'_Axis'/n).is_file()]
    report['trash']=inventory(self,'_Trash')
    locks=[q.relative_to(self.root).as_posix() for base in ('_Axis','_Instructions','_Config') for q in self.root.joinpath(base).rglob('*.lock') if q.is_dir() and q.relative_to(self.root).as_posix()!=self.claim_name]
    report['locks']={'lock_dirs':locks,'timestamp_claims':[q.name for q in self.path('_Temp',kind='directory').glob('*.tsclaim')]}
    report['notes']=note_index(self,settings)
    try:report['indexes']=self.check_indexes()
    except (OSError,UnicodeError,Fault) as error:
        # Index inspection is an observation, not admission or update integrity.
        # Malformed retained history must not veto an otherwise valid startup.
        self.guard()
        report['indexes']={'status':'unavailable','outcome':'unverified','reason':getattr(error,'code','io_or_record'),'path':getattr(error,'path','')}
        report['notices'].append('index-inspection-unavailable')
    # Reminder checkpoint for a confirmed empty healthy queue only; a nonempty queue needs the Reminders Practice.
    if report['queues']['Reminders']['state']=='empty':
        self.write_flag('reminder-check',self.sid+'\n'+stamp()+'\n');report['reminder_checkpoint']='advanced'
    else:report['reminder_checkpoint']='agent'
    self.guard();return report


def main():
    engine=None
    try:
        parser=state.Parser();parser.add_argument('--root',required=True);sub=parser.add_subparsers(dest='operation',required=True,parser_class=state.Parser)
        sub.add_parser('notes',help='read the live Notes index without starting a session')
        command=sub.add_parser('survey')
        for option in ('--session','--owner','--model','--harness','--interaction','--spawn','--parallel'):command.add_argument(option,required=True)
        args=parser.parse_args()
        if args.operation=='notes':
            project=state.ProjectFiles(args.root)
            settings=project.read(project.config('SETTINGS.md'),optional=True) or ''
            print(json.dumps(note_index(project,settings),sort_keys=True))
            return 0
        if state.fcntl is None or not hasattr(os,'O_NOFOLLOW') or os.utime not in os.supports_fd:
            print(json.dumps({'status':'unavailable','code':'platform'}));return 3
        engine=state.Startup(args.root);engine.load(args.session,args.owner)
        print(json.dumps(survey(engine,args.model,args.harness,args.interaction,args.spawn,args.parallel),sort_keys=True));return 0
    except Fault as error:
        print(json.dumps({'status':'error','code':error.code,'path':error.path},sort_keys=True));return 2
    except (OSError,UnicodeError,ValueError,KeyError,TypeError):
        print(json.dumps({'status':'error','code':'io_or_record','path':''},sort_keys=True));return 2
    finally:
        if engine is not None:engine.close()

if __name__=='__main__':raise SystemExit(main())
