#!/usr/bin/env python3
"""Optional portable Message transport. No network, model calls or execution of message text.
Only own Main imports into canonical records; direct neighbours receive bounded envelopes.
"""
from pathlib import Path
import argparse, contextlib, datetime as dt, hashlib, importlib.util, json, os, re, secrets, stat, sys, time
sys.dont_write_bytecode = True
spec=importlib.util.spec_from_file_location('coordination',Path(__file__).with_name('coordination.py'))
core=importlib.util.module_from_spec(spec); spec.loader.exec_module(core)
MAX=131072
LEGACY_MAX=262144
SCHEMA='axis.submission/v1'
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
# Proposal submissions: every schema ever issued stays importable; a role row with a submit schema may send.
PROPOSAL_SCHEMAS=frozenset(ROLE_LEDGER['submission_schemas'])
SUBMITTERS=tuple(r for r in ROLE_TABLE if r['cls']=='session' and r['submit_schema'])
# Exact keys per proposal schema. A ledger schema with no entry here is refused, never read as another schema.
PROPOSAL_V1='axis.external-submission/v1';PROPOSAL_V2='axis.external-submission/v2'
PROPOSAL_KEYS={PROPOSAL_V1:frozenset({'schema','submission','destination','origin_session','origin_log','log_digest','body','expires'})}
PROPOSAL_KEYS[PROPOSAL_V2]=PROPOSAL_KEYS[PROPOSAL_V1]|{'origin_context'}
# Only a trusted host adapter may write a v2 origin context, and this build has none: delivery writes these schemas only.
WRITABLE=frozenset({SCHEMA,PROPOSAL_V1})
# Import records a v2 origin context as untrusted source metadata. It never authorizes; owner is not User approval.
CONTEXT_KEYS=frozenset({'issuer_role','surface','binding_digest','policy_digest','requester_principal'})
CONTEXT_ROLES=frozenset(r['name'] for r in SUBMITTERS)
PRINCIPALS=('owner','participant')
# The surfaces.py shapes of a surface name, a host binding and a policy digest.
SURFACE_NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}');BINDING=re.compile(r'openclaw:v1:[0-9a-f]{64}');HEX64=re.compile(r'[0-9a-f]{64}')
ANCHORS=('AGENTS.md','CLAUDE.md','GEMINI.md','_Axis/MANIFEST.md','_Axis/PRACTICES.md','_Axis/RULES.md')
# The brief identifies a project in either place; a neighbour may still hold it in _Axis/.
BRIEFS=('_Instructions/PROJECT.md','_Config/PROJECT.md','_Axis/PROJECT.md')

def safe(path, directory=False, missing=False):
 p=Path(os.path.abspath(path)); current=Path(p.anchor)
 for part in p.parts[1:]:
  current/=part
  try:info=current.lstat()
  except FileNotFoundError:
   if current==p and missing:return p
   raise ValueError('missing path') from None
  if stat.S_ISLNK(info.st_mode):raise ValueError('symlink path')
  if current!=p or directory:
   if not stat.S_ISDIR(info.st_mode):raise ValueError('not a directory')
  elif not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ValueError('unsafe file')
 return p

def read_bytes(path,limit=MAX):
 p=safe(path);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  info=os.fstat(fd)
  if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>limit:raise ValueError('unsafe/oversize file')
  chunks=[];size=0
  while True:
   chunk=os.read(fd,min(8192,limit+1-size))
   if not chunk:break
   chunks.append(chunk);size+=len(chunk)
   if size>limit:raise ValueError('oversize file')
  return b''.join(chunks)
 finally:os.close(fd)

def brief(root):
 for name in BRIEFS:
  try:
   if safe(root/name).is_file():return True
  except (OSError,ValueError):pass
 return False

def anchored(root):
 try:return safe(root,directory=True).is_dir() and all(safe(root/a).is_file() for a in ANCHORS) and brief(root) and safe(root/'_Temp',directory=True).is_dir()
 except (OSError,ValueError):return False

def neighbour(left,right):
 left=safe(left,directory=True);right=safe(right,directory=True)
 if left==right or not anchored(left) or not anchored(right):raise ValueError('unrecognized boundary')
 child,parent=(right,left) if left in right.parents else (left,right)
 nearest=next((p for p in child.parents if anchored(p)),None)
 if nearest!=parent:raise ValueError('not a direct boundary')
 return left,right

def write_new(path,raw):
 if len(raw)>LEGACY_MAX:raise ValueError('oversize retained data')
 p=safe(path,missing=True);safe(p.parent,directory=True)
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 try:
  with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 except Exception:
  # A partial created file stays held for explicit recovery, never silently overwritten.
  raise
 if read_bytes(p,LEGACY_MAX)!=raw:raise ValueError('write readback')

@contextlib.contextmanager
def submissions_lock(store):
 store.require_placement();path=store.path('_Axis/submissions.lock',missing=True,kind='directory');path.mkdir()
 token=secrets.token_hex(16);owner=json.dumps({'session':store.session,'nonce':token}).encode();write_new(path/'OWNER',owner)
 try:
  started=time.monotonic();store.require_placement();yield;store.require_placement()
  if time.monotonic()-started>10:raise ValueError('submissions lock exceeded ten seconds; inspect persisted outcome')
 finally:
  if read_bytes(path/'OWNER')==owner:(path/'OWNER').unlink();path.rmdir()

def _key(envelope):
 if envelope.get('schema')==SCHEMA:
  return hashlib.sha256((envelope['origin_project']+':'+envelope['origin_message']).encode()).hexdigest()
 if envelope.get('schema') in PROPOSAL_SCHEMAS:
  return hashlib.sha256((envelope['destination']+':'+envelope['origin_log']).encode()).hexdigest()
 raise ValueError('unknown submission schema')

def _subject(envelope):
 content=envelope.get('record',{}).get('subject') or envelope.get('body','').split('\n')[0] or 'Information for Main'
 return ('Submission: '+content)[:80].strip()

def encode(envelope):
 raw=core._FORMAT.render(_subject(envelope),envelope).encode('utf-8')
 if len(raw)>MAX:raise ValueError('oversize submission; reference a scoped artifact')
 return raw

def origin_context(value):
 """A v2 origin context of exactly five string fields, checked for shape only: a recorded claim, never a grant."""
 if type(value) is not dict or set(value)!=CONTEXT_KEYS or not all(type(v) is str for v in value.values()):raise ValueError('invalid origin context')
 if value['issuer_role'] not in CONTEXT_ROLES or value['requester_principal'] not in PRINCIPALS:raise ValueError('origin context role or principal not permitted')
 if not SURFACE_NAME.fullmatch(value['surface']) or not BINDING.fullmatch(value['binding_digest']) or not HEX64.fullmatch(value['policy_digest']):raise ValueError('invalid origin context')
 return dict(value)

def decode(raw):
 subject,envelope=core._FORMAT.decode(raw.decode('utf-8'),MAX)
 schema=envelope.get('schema') if type(envelope.get('schema')) is str else None
 required={'schema','submission','origin_project','origin_message','destination','digest','expires','route','record'} if schema==SCHEMA else PROPOSAL_KEYS.get(schema,set()) if schema in PROPOSAL_SCHEMAS else set()
 if not required or set(envelope)!=required:raise ValueError('incompatible submission schema')
 if envelope['schema']==SCHEMA:
  if not isinstance(envelope['record'],dict) or not isinstance(envelope['record'].get('subject'),str):raise ValueError('invalid source record')
  core._envelope(envelope['record']);core.identity(envelope['origin_message'])
  if not isinstance(envelope['origin_project'],str) or not isinstance(envelope['route'],list) or not all(isinstance(v,str) for v in envelope['route']):raise ValueError('invalid source identity')
  if not isinstance(envelope['digest'],str) or not re.fullmatch(r'[0-9a-f]{64}',envelope['digest']):raise ValueError('invalid source digest')
 else:
  core.identity(envelope['origin_session']);core.identity(envelope['origin_log'])
  if not isinstance(envelope['body'],str) or not isinstance(envelope['log_digest'],str) or not re.fullmatch(r'[0-9a-f]{64}',envelope['log_digest']):raise ValueError('invalid proposal data')
  if schema==PROPOSAL_V2:origin_context(envelope['origin_context'])
 if not isinstance(envelope['destination'],str):raise ValueError('invalid destination')
 core.timestamp(envelope['expires'])
 if subject!=_subject(envelope):raise ValueError('submission Subject mismatch')
 core.identity(envelope.get('submission'))
 return envelope

def retained_bytes(store,name,*,optional=False):
 # Inspect a known local handle only. Never discover, import or dispatch work from the mirror.
 core.identity(name[:-3])
 if not name.endswith('.md'):raise ValueError('invalid submission name')
 rel='_Axis/Submissions/_received/'+name
 active=store.root/rel
 copies=set()
 if os.path.lexists(active):copies.add(read_bytes(active,LEGACY_MAX))
 archive=core.archive_module()
 if archive is not None:
  mirror,why=archive._usable(store.root)
  if not why and mirror is not None and os.path.lexists(mirror/rel):
   safe(mirror,directory=True)
   if archive.archive_inside(store.root) is None and read_bytes(mirror/'_Axis/History.project')!=(store.project_id()+'\n').encode():
    raise ValueError('retained submission project mismatch')
   copies.add(read_bytes(mirror/rel,LEGACY_MAX))
 if not copies and optional:
  receipt=store.root/'_Axis/HistoryReceipts'/(core.digest(core.canonical(rel))+'.json')
  if not os.path.lexists(receipt):return None
 if len(copies)!=1:raise ValueError('missing or divergent retained submission')
 return copies.pop()

def settlement(store,name,raw):
 # A retained handle alone has no authority. Require a unique accepted decision and its exact digest.
 envelope=decode(raw)
 if name!=envelope['submission']+'.md' or envelope['destination']!=store.project_id():
  raise ValueError('retained submission identity')
 matches=[]
 for record in store.records('Messages'):
  data=record.get('data',{})
  for field in ('proposal','transport','submission_disposition'):
   evidence=data.get(field,{})
   if evidence.get('submission')!=name:continue
   core.accepted(record)
   if field=='submission_disposition':
    if evidence['digest']!=core.digest(raw):raise ValueError('changed rejected submission')
    status='already-declined'
   else:
    key='submission_digest' if field=='transport' else 'digest'
    if evidence[key]!=core.digest(envelope) or evidence['key']!=_key(envelope):raise ValueError('retained submission mismatch')
    status='already-imported'
   matches.append({'status':status,'id':record['id'],'submission':name,'envelope':name})
 if len(matches)!=1:raise ValueError('no unique accepted submission decision')
 return matches[0]

def _retired_delivery(directory,name,candidate):
 # The sender can verify one receipt at the neighbour, never search its mirror.
 rel='_Axis/Submissions/_received/'+name
 folder=directory.parent/'HistoryReceipts'
 if not os.path.lexists(folder):return False
 key=hashlib.sha256(json.dumps(rel).encode()).hexdigest()
 path=safe(folder,directory=True)/(key+'.json')
 if not os.path.lexists(path):return False
 receipt=json.loads(read_bytes(path,LEGACY_MAX))
 if (not isinstance(receipt,dict) or receipt.get('project')!=candidate['destination']
     or receipt.get('path')!=rel or not isinstance(receipt.get('files'),dict)
     or receipt['files'].get(rel)!=hashlib.sha256(encode(candidate)).hexdigest()):
  raise ValueError('ambiguous archived delivery')
 return True

def _deliver(store,directory,envelope,initial):
 if envelope.get('schema') not in WRITABLE:raise ValueError('no writer for this submission schema in this build; nothing was sent')
 # Sender identities are handles in this queue, outside receiver record IDs.
 # Check just the queue and its retained copy; never claim receiver timestamps.
 ident=initial
 for _ in range(1000):
  name=ident+'.md';path=directory/name;retained=directory/'_received'/name
  candidate=dict(envelope,submission=ident)
  found=None
  if directory!=store.root/'_Axis/Submissions' and _retired_delivery(directory,name,candidate):
   return {'status':'already-delivered','submission':name,'envelope':name}
  if directory==store.root/'_Axis/Submissions' and not os.path.lexists(path) and not os.path.lexists(retained):
   archived=retained_bytes(store,name,optional=True)
   if archived is not None:
    old=decode(archived)
    if _key(old)!=_key(candidate):ident=core._START.advance(ident);continue
    if old!=candidate:raise ValueError('changed submission for existing origin')
    return {'status':'already-delivered','submission':name,'envelope':name}
  for existing in (path,retained):
   if existing.exists() or existing.is_symlink():
    raw_existing=read_bytes(existing,LEGACY_MAX)
    if raw_existing.startswith(b'Request: '):found=False;break
    old=decode(raw_existing)
    if _key(old)==_key(candidate):
     if old!=candidate:raise ValueError('changed submission for existing origin')
     found=existing
    else:found=False;break
  if found is False:ident=core._START.advance(ident);continue
  if found is not None:return {'status':'already-delivered','submission':name,'envelope':name}
  store.guard()
  if store.io.lease[2]:store.require_placement()
  write_new(path,encode(candidate))
  return {'status':'queued','submission':name,'envelope':name}
 raise ValueError('submission timestamp collisions')

def export_message(store,destination,message,expires=None):
 store.require_placement();left,right=neighbour(store.root,Path(destination))
 target=core.Store(right);destination_id=target.project_id()
 if destination_id==store.project_id():raise ValueError('copied project identity')
 incoming=safe(right/'_Axis/Submissions',directory=True)
 record=store.read('Messages',message);expiry=expires or record['expires']
 if core.timestamp(expiry)<=store.now():raise ValueError('expired submission')
 if core.timestamp(expiry)>core.timestamp(record['expires']):raise ValueError('submission cannot extend source expiry')
 envelope={'schema':SCHEMA,'origin_project':store.project_id(),'origin_message':message,'destination':destination_id,'digest':core.digest(record),'expires':expiry,'route':[store.project_id(),destination_id],'record':record}
 store.require_placement()
 return _deliver(store,incoming,envelope,message)

def validate(envelope,destination,now):
 if not isinstance(envelope,dict) or set(envelope)!={'schema','submission','origin_project','origin_message','destination','digest','expires','route','record'} or envelope['schema']!=SCHEMA:raise ValueError('incompatible submission schema; upgrade required')
 core.identity(envelope['submission'])
 if envelope['destination']!=destination:raise ValueError('destination mismatch')
 record=envelope['record'];core._envelope(record)
 if record['family']!='Messages' or record['id']!=envelope['origin_message'] or record['project']!=envelope['origin_project'] or core.digest(record)!=envelope['digest']:raise ValueError('origin integrity mismatch')
 if envelope['route']!=[envelope['origin_project'],destination] or len(set(envelope['route']))!=2:raise ValueError('cycle or hop limit')
 if core.timestamp(envelope['expires'])<=now or core.timestamp(record['expires'])<=now:raise ValueError('expired submission')
 if core.timestamp(envelope['expires'])>core.timestamp(record['expires']):raise ValueError('submission extends source expiry')
 return record

def submit_proposal(store,log_id,body,expires=None):
 store.guard();marker=store.io.read(store.io.marker_name)
 row=next((r for r in SUBMITTERS if marker.startswith(r['subject'])),None)
 if row is None:raise ValueError('proposal route not permitted for this role')
 core.identity(log_id)
 if not isinstance(body,str) or len(body.encode())>core.MAX_BODY:raise ValueError('proposal size')
 raw_log=read_bytes(store.path('_Axis/Logs/'+log_id+'.md'))
 expiry=expires or core.stamp(core.timestamp(log_id)+dt.timedelta(hours=24))
 if core.timestamp(expiry)<=store.now():raise ValueError('expired proposal')
 envelope={'schema':row['submit_schema'],'destination':store.project_id(),'origin_session':store.session,'origin_log':log_id,'log_digest':core.digest(raw_log),'body':body,'expires':expiry}
 return _deliver(store,store.path('_Axis/Submissions',kind='directory'),envelope,log_id)

def import_proposal(store,name,envelope):
 schema=envelope.get('schema') if type(envelope.get('schema')) is str else None
 required=PROPOSAL_KEYS.get(schema) if schema in PROPOSAL_SCHEMAS else None
 if required is None or set(envelope)!=required or envelope['destination']!=store.project_id():raise ValueError('invalid proposal')
 context=origin_context(envelope['origin_context']) if schema==PROPOSAL_V2 else None
 core.identity(envelope['origin_session']);core.identity(envelope['origin_log'])
 if not isinstance(envelope['body'],str) or len(envelope['body'].encode())>core.MAX_BODY:raise ValueError('proposal size')
 if core.timestamp(envelope['expires'])<=store.now():raise ValueError('expired proposal')
 raw=read_bytes(store.path('_Axis/Logs/'+envelope['origin_log']+'.md'))
 if core.digest(raw)!=envelope['log_digest']:raise ValueError('proposal source changed')
 key=_key(envelope);digest=core.digest(envelope)
 previous=[r for r in store.records('Messages') if r.get('data',{}).get('proposal',{}).get('key')==key]
 if previous:
  if len(previous)!=1 or previous[0]['data']['proposal']['digest']!=digest:raise ValueError('proposal import conflict')
  return {'status':'already-imported','id':previous[0]['id'],'submission':name,'envelope':name}
 proposal={'key':key,'digest':digest,'submission':name,'origin_session':envelope['origin_session'],'origin_log':envelope['origin_log'],'expires':envelope['expires']}
 # The sender's unverified claim, kept as data: no field of it is read as authority, approval or a route.
 if context is not None:proposal.update(schema=schema,source_metadata={'origin_context':context,'status':'recorded-only','trusted':False})
 result=store.message('request','main',envelope['body'],correlation='proposal:'+key,expires=envelope['expires'],data={'proposal':proposal})
 return {'status':'imported','id':result['id'],'submission':name,'envelope':name}

def finish_import(store,name,raw,result):
 # Import is recording, not approval to execute or validation of a Result.
 store.require_main();store.require_placement();record=store.read('Messages',result['id'])
 if not core.accepted(record):raise ValueError('unaccepted import')
 source=store.path('_Axis/Submissions/'+name,missing=True)
 received=store.path('_Axis/Submissions/_received',missing=True,kind='directory')
 received.mkdir(exist_ok=True);safe(received,directory=True);target=received/name
 if target.exists():
  if read_bytes(target,LEGACY_MAX)!=raw:raise ValueError('retained submission collision')
 else:write_new(target,raw)
 if read_bytes(target,LEGACY_MAX)!=raw:raise ValueError('retained submission readback')
 if source.exists():
  if read_bytes(source,LEGACY_MAX)!=raw:raise ValueError('submission changed before retention')
  store.require_placement();source.unlink()
 return result

def _legacy():
 spec=importlib.util.spec_from_file_location('axis_submission_legacy',Path(__file__).with_name('coordination-migrate.py'))
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def import_message(store,name):
 store.require_main();store.require_history()
 if not re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z\.md',name):raise ValueError('invalid submission name')
 core.identity(name[:-3])
 with submissions_lock(store):
  queue=store.path('_Axis/Submissions',kind='directory')
  if (queue/'_migration.md').exists() and not (queue/'_migration-complete.md').exists():raise ValueError('complete queue migration before processing submissions')
  path=store.path('_Axis/Submissions/'+name,missing=True)
  if not path.exists():
   raw=retained_bytes(store,name)
   if not os.path.lexists(store.root/'_Axis/Submissions/_received'/name):
    return settlement(store,name,raw)
  else:
   raw=read_bytes(path,LEGACY_MAX)
  rejected=[r for r in store.records('Messages') if r.get('data',{}).get('submission_disposition',{}).get('submission')==name]
  if rejected:
   if len(rejected)!=1 or rejected[0]['data']['submission_disposition']['digest']!=core.digest(raw):raise ValueError('changed rejected submission')
   return finish_import(store,name,raw,{'status':'already-declined','id':rejected[0]['id'],'submission':name})
  if raw.startswith(b'Request: '):
   result=_legacy().import_legacy(store,name,raw)
   return finish_import(store,name,raw,result)
  envelope=decode(raw)
  if name!=envelope['submission']+'.md':raise ValueError('submission name mismatch')
  if envelope.get('schema') in PROPOSAL_SCHEMAS:
   key=_key(envelope)
   prior=[r for r in store.records('Messages') if r.get('data',{}).get('proposal',{}).get('key')==key]
   if prior:
    if len(prior)!=1 or prior[0]['data']['proposal']['digest']!=core.digest(envelope):raise ValueError('changed proposal import')
    return finish_import(store,name,raw,{'status':'already-imported','id':prior[0]['id'],'submission':name,'envelope':name})
   return finish_import(store,name,raw,import_proposal(store,name,envelope))
  # Replays of already recorded, now expired submissions do not become new work.
  key=_key(envelope)
  prior=[r for r in store.records('Messages') if r.get('data',{}).get('transport',{}).get('key')==key]
  if prior:
   if len(prior)!=1 or prior[0]['data']['transport']['submission_digest']!=core.digest(envelope):raise ValueError('changed origin or duplicate import')
   return finish_import(store,name,raw,{'status':'already-imported','id':prior[0]['id'],'submission':name,'envelope':name})
  source=validate(envelope,store.project_id(),store.now())
  result=store.message(source['kind'],'main',source['body'],correlation='transport:'+key,expires=envelope['expires'],data={'transport':{'key':key,'digest':envelope['digest'],'submission_digest':core.digest(envelope),'origin_project':envelope['origin_project'],'origin_message':envelope['origin_message'],'submission':name,'envelope':name,'expires':envelope['expires'],'source_kind':source['kind'],'source_acceptance_class':'proposal' if source.get('proposal_only') or source.get('data',{}).get('transport',{}).get('source_acceptance_class') in {'proposal','worker-proposal'} else 'main-recorded' if source['issuer']['role']=='main' else 'worker-proposal','source_issuer':source['issuer'],'source_proposal_control':source.get('proposal_control'),**({'source_delegated_control':source.get('delegated_control')} if source.get('delegated_only') else {}),'source_team':source.get('team'),'source_job':source.get('job'),'recorded_only':True,'retained':'_Axis/Submissions/_received/'+name,'source_attachments':source.get('attachments',[]),'source_data':source.get('data',{})}})
  return finish_import(store,name,raw,{'status':'imported','id':result['id'],'submission':name,'envelope':name})

def decline(store,name,reason):
 store.require_main();store.require_placement();store.require_history()
 if not re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z\.md',name):raise ValueError('invalid submission name')
 core.identity(name[:-3])
 if not isinstance(reason,str) or not reason.strip() or len(reason.encode())>core.MAX_BODY:raise ValueError('decline reason required')
 with submissions_lock(store):
  queue=store.path('_Axis/Submissions',kind='directory')
  if (queue/'_migration.md').exists() and not (queue/'_migration-complete.md').exists():raise ValueError('complete queue migration before processing submissions')
  path=store.path('_Axis/Submissions/'+name,missing=True)
  if not path.exists():path=store.path('_Axis/Submissions/_received/'+name)
  raw=read_bytes(path,LEGACY_MAX);sha=core.digest(raw)
  messages=store.records('Messages')
  prior=[m for m in messages if m.get('data',{}).get('submission_disposition',{}).get('submission')==name]
  if prior:
   if len(prior)!=1 or prior[0]['data']['submission_disposition']['digest']!=sha:raise ValueError('changed submission disposition')
   return finish_import(store,name,raw,{'status':'already-declined','id':prior[0]['id'],'submission':name})
  if any(m.get('data',{}).get('transport',{}).get('submission')==name or m.get('data',{}).get('proposal',{}).get('submission')==name or m.get('data',{}).get('legacy',{}).get('origin')=='_Axis/Requests/'+name for m in messages):raise ValueError('submission already recorded; use Message disposition')
  record=store.message('decision','main',reason,correlation='submission:'+name,data={'submission_disposition':{'submission':name,'digest':sha,'size':len(raw),'outcome':'declined','retained':'_Axis/Submissions/_received/'+name}})
  return finish_import(store,name,raw,{'status':'declined','id':record['id'],'submission':name})

PATH_SHAPE=re.compile(r'~.*|.*/.*|.*\.[A-Za-z0-9]{1,10}',re.S)

def request_text(body):
 """The --body text. A body shaped like a path alone (one word with a '/', a leading '~' or a file extension) is
 refused: --body is the request itself. The shape decides, never whether such a path exists, so the answer tells the
 caller nothing about files it may not read."""
 named=body.strip()
 if named and not re.search(r'\s',named) and PATH_SHAPE.fullmatch(named):raise ValueError('--body is the request text, not a file name, and this body is only a path ('+named[:200]+'); write the request itself with --body, or pass a project file that holds it with --body-file. Nothing was sent')
 return body

# Path parts --body-file never opens: excluded (_X) content, compared without case and on each dot-separated stem as
# Practices > Protected names it (Archive_X/, Diary_X.md), and the host and version-control folders (coordination.py's
# protected-path rule).
HIDDEN_PARTS=('.git','.claude','.codex','.gemini','.openclaw')

def protected_part(part):
 return part.casefold() in HIDDEN_PARTS or any(prefix.upper().endswith('_X') for prefix in part.split('.'))

def request_file(store,name):
 """The request text in a project file named relative to --root: a regular file, no symlink, outside any secrets
 folder, never in or named as excluded (_X) content or a host or version-control folder, strict UTF-8, at most the
 Message body limit. A role serving other people passes text with --body: this helper does not know the read scope its
 surface allows."""
 store.guard();marker=store.io.read(store.io.marker_name)
 row=next((r for r in SUBMITTERS if marker.startswith(r['subject'])),None)
 if row is None:raise ValueError('proposal route not permitted for this role')
 if row['serves']!='User':raise ValueError(row['article'].capitalize()+' '+row['title']+' passes the request text with --body; --body-file would read project files outside its read scope. Nothing was sent')
 if not isinstance(name,str) or any(protected_part(p) for p in name.split('/')):raise ValueError('--body-file never opens excluded (_X) content or a .git, .claude, .codex, .gemini or .openclaw folder (Practices > Protected). Nothing was sent')
 try:raw=read_bytes(store.path(name),core.MAX_BODY)
 except (ValueError,OSError,core.CoordinationError) as exc:raise ValueError('--body-file must name a regular project file, relative to --root and outside any secrets folder, of at most 16 KiB ('+str(exc)+'). Nothing was sent') from None
 try:return raw.decode('utf-8')
 except UnicodeDecodeError:raise ValueError('--body-file must hold UTF-8 text. Nothing was sent') from None

def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',default='.');parser.add_argument('--session',required=True);sub=parser.add_subparsers(dest='action',required=True)
 e=sub.add_parser('export');e.add_argument('--destination',required=True);e.add_argument('--message',required=True);e.add_argument('--expires')
 i=sub.add_parser('import');i.add_argument('submission')
 d=sub.add_parser('decline');d.add_argument('submission');d.add_argument('--reason',required=True)
 p=sub.add_parser('submit',description='Queue a request for Main in _Axis/Submissions/, tied to the Log that records it. Pass the request text with --body, or a project file that holds it with --body-file. The receipt is status queued (or already-delivered) with the Submission name.')
 p.add_argument('--log',required=True,help='the ID of the Log that records this request')
 body=p.add_mutually_exclusive_group(required=True)
 body.add_argument('--body',help='the request text itself, not a file name')
 body.add_argument('--body-file',metavar='PATH',help='a project file holding the request text (UTF-8, at most 16 KiB), relative to --root; a role serving other people uses --body')
 p.add_argument('--expires',help='when the request lapses (default: 24 hours after the Log)')
 args=parser.parse_args(argv)
 try:
  store=core.Store(args.root,args.session)
  if args.action=='export':result=export_message(store,args.destination,args.message,args.expires)
  elif args.action=='submit':
   body=request_file(store,args.body_file) if args.body_file is not None else request_text(args.body)
   result=submit_proposal(store,args.log,body,args.expires)
  elif args.action=='decline':result=decline(store,args.submission,args.reason)
  else:result=import_message(store,args.submission)
  print(json.dumps(result));return 0
 except (ValueError,OSError,core.CoordinationError) as exc:print(json.dumps({'status':'held','reason':str(exc)}));return 2
if __name__=='__main__':sys.exit(main())
