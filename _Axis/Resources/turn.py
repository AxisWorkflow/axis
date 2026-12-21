#!/usr/bin/env python3
"""Axis per-turn check: read and judge your own Marker, renew its lease, and glance at shared state.

Runs from the project root at the start of every later turn (and about every 30 minutes inside a long turn):
  python3 _Axis/Resources/turn.py --session {Session ID}
With --check-only it validates without renewing or writing context/host state; it does not authorize a notification or effect.
With --recover it renews nothing and prints the files to re-read after compaction plus pointers to current state.
With --recover-id (--remembered, --transcript, --host) it renews nothing and writes nothing: ADOPT {ID} (exit 0) when exactly one live
Main record for this project and host matches the session-id Flag and the remembered copy (the transcript copy only when there is
no remembered copy), any binding of this host session names it, and startup is not held; otherwise, or for a linked control folder, ASK (exit 5).
Exit 0 prints OK, internal identity and reply guidance for user-facing roles (plus any items to handle); 3 KILLED; 4 LOST LEASE (missing Marker); 6 FOREIGN MAIN, TAKEN OVER or STARTUP HELD;
7 READ-ONLY (the host refused the renewal); 8 VERSION CHANGED or VERSION UNVERIFIED; 9 MERGE HELD (a merge is pending or unverified); 10 CONTEXT LOST (a context check failed); 11 EFFORT LOW (checked before renewal: not renewed, no shared writes); 2 an error (a malformed or refused call).
Stopped means retired: an ordinary turn that meets VERSION CHANGED removes this session's own Marker and, for Main, hands back
the session-id Flag as ^shutdown does (exit 8, STOPPED); after VERSION UNVERIFIED, or a VERSION CHANGED seen by --check-only or
--recover, --retire-stopped does the same; without such a stop it refuses and changes nothing. A Main
held by EFFORT LOW or MERGE HELD records that it is blocked (_Temp/Context/blocked-{ID}.json, bound to its unrenewed Marker), so a
new interactive start takes it over without the takeover question; its next OK turn removes the record. It never recreates a
missing Marker, never executes an update helper, and never writes anything except the renewed Marker mtime, its own files under
_Temp/Context/ (context check state, the optional hook binding and the block record) and, when it retires (VERSION CHANGED, or
--retire-stopped), its own Marker's removal, one own Tracking line and the session-id handback.
Clean stop (the owner's decision of 14 December 2026): --stop-check, read-only and run before any stop, reads this session's own
record of what it started (typed Tracking lines, see inventory()) and checks processes by ID and port: exit 0 with the stop
block's clean-up line when nothing still runs, 12 with the list when something does; it also lists the project's other running
sessions and, with --move, the outside connections Axis knows of. A retirement refuses (BLOCKED, nothing changed) and a
displaced or killed window shows BLOCKED instead of STOPPED while that record shows something still running."""
import argparse,datetime as dt,errno,hashlib,importlib.util,json,os,re,stat,sys,time
from contextlib import contextmanager
from pathlib import Path
try:
    import fcntl
except ImportError:
    fcntl=None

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
SESSION_ROLES=[r for r in ROLE_TABLE if r['cls']=='session']
MAIN_SUBJECT=next(r['subject'] for r in SESSION_ROLES if r['exclusive'])
def model_label(model):
    """The banners' Model row (boot.py's rule): the reported model id in readable form; an unrecognized form unchanged; Unknown when none."""
    m=re.sub(r'\[[^\]]*\]$','',(model or '').strip()).strip()
    if not m or '<' in m or m.lower() in ('unknown','cleared','none','n/a') or not m.isprintable():return 'Unknown'
    x=re.fullmatch(r'claude-([a-z]+)-(\d+)(?:-(\d{1,2}))?(?:-\d{8})?',m.lower())
    if x:return x[1].title()+' '+x[2]+('.'+x[3] if x[3] else '')
    x=re.fullmatch(r'(gpt|gemini|grok)-(\d[0-9a-z.]*)((?:-[0-9a-z.]+)*)',m.lower())
    if x:return ' '.join(['GPT-'+x[2] if x[1]=='gpt' else x[1].title()+' '+x[2]]+[w.title() for w in x[3].split('-') if w])
    return m
def role_of(first):
    """The session row whose Marker subject names this first line, else None."""
    for r in SESSION_ROLES:
        if (first==r['subject']) if r['match']=='exact' else re.fullmatch(re.escape(r['subject'])+r'[^\r\n]+',first):return r
    return None

a=argparse.ArgumentParser(description='Axis per-turn lease check');a.add_argument('--session',required=True);a.add_argument('--boot-version');a.add_argument('--recover',action='store_true',help='read-only: list the recovery set and state pointers; renews nothing')
a.add_argument('--check-only',action='store_true',help='validate the existing lease without renewing it or writing context/host state')
a.add_argument('--prove',nargs=2,metavar=('CHECK_ID','ANSWERS'),help="answer a context check: 'a | b | c'");a.add_argument('--reloaded',action='store_true',help='record a reload the context check ordered');a.add_argument('--gate',action='store_true',help='before a commit, push, spawn, publication or deletion: a context check is due after 10 minutes')
a.add_argument('--model',help='your model id, for the reply frame (for Main, the model this session started with)');a.add_argument('--effort',help='your model effort when known')
a.add_argument('--interaction',help='group on a shared channel, channel on private messaging, interactive on a terminal or desktop app')
a.add_argument('--transport',default='standard',help='actual host transport: whatsapp, plain or standard')
a.add_argument('--approved-folder',help='exact home-relative display path already approved for this shared audience')
a.add_argument('--recover-id',action='store_true',help='read-only: re-establish a Main Session ID when the remembered one and the latest SID_ line differ or one is missing')
a.add_argument('--remembered',default='');a.add_argument('--transcript',default='');a.add_argument('--host',default='')
a.add_argument('--retire-stopped',action='store_true',help='after VERSION CHANGED or VERSION UNVERIFIED: remove your own Marker and hand back session-id (Main), as ^shutdown does')
a.add_argument('--stop-check',action='store_true',help='read-only, before any stop: list what this session started that still runs (exit 12) or confirm nothing does (exit 0), and the other running sessions')
a.add_argument('--move',action='store_true',help='with --stop-check, for a shutdown before a move: also list the outside connections Axis knows of')
if '--recover-id' in sys.argv[1:] and '--session' not in sys.argv[1:]:sys.argv+=['--session','0000.00.00.00.00.00.000Z']
o=a.parse_args()
if o.check_only and (o.recover or o.prove or o.reloaded or o.gate):a.error('--check-only cannot combine with --recover, --prove, --reloaded or --gate')
if o.retire_stopped and (o.check_only or o.recover or o.prove or o.reloaded or o.gate or o.recover_id):a.error('--retire-stopped runs alone')
if o.stop_check and (o.retire_stopped or o.check_only or o.recover or o.prove or o.reloaded or o.gate or o.recover_id):a.error('--stop-check runs alone')
if o.move and not o.stop_check:a.error('--move needs --stop-check')
if o.check_only:sys.dont_write_bytecode=True
# The helpers this turn loads (host-effort.py and others) leave no bytecode in _Axis/Resources: the turn writes nothing there.
sys.dont_write_bytecode=True
# The session banner and WhatsApp footer start with this typed bar. An output stream that
# cannot encode it (a legacy code page) switches to UTF-8, else escapes it, so the frame never fails a turn.
BAR='▌'
for change in ({'encoding':'utf-8'},{'errors':'backslashreplace'}):
    try:BAR.encode(sys.stdout.encoding or 'ascii');break
    except (UnicodeError,LookupError):
        try:sys.stdout.reconfigure(**change)
        except (AttributeError,ValueError,OSError):pass
root=Path.cwd().resolve();agents=root/'_Axis/Agents'
if os.path.lexists(root/'_Axis/Flags/rebase-pending'):
    print('STOP: local history cutover pending. Follow _Axis/Resources/Rebase.md to recover before startup or writes.');sys.exit(9)
if not re.fullmatch(r'\d{4}(\.\d{2}){5}\.\d{3}Z',o.session):print('ERROR: not a Session ID.');sys.exit(2)
marker=agents/f'{o.session}.md'
def safe_file(path):
    try:
        current=root
        parts=path.relative_to(root).parts
        for i,part in enumerate(parts):
            current/=part;info=current.lstat()
            if stat.S_ISLNK(info.st_mode):return False
            if i<len(parts)-1:
                if not stat.S_ISDIR(info.st_mode):return False
            elif not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:return False
        return True
    except (OSError,ValueError):return False

def group_hold():
    print('STOP: keep WhatsApp group intake disabled. Use the private desk.')
    sys.exit(9)

group_chat=(o.interaction or '').strip().lower()=='group' and o.transport.strip().lower()=='whatsapp'
if group_chat:
    # A private identity never becomes the group reader. Only a bounded rehearsal can check a shared role.
    if o.recover_id or o.recover or o.gate or o.move or o.stop_check or not safe_file(marker):group_hold()
    try:
        with marker.open() as source:
            header=role_of(source.readline(256).rstrip('\n'))
        if not header or header['name']!='GroupAgent':group_hold()
    except (OSError,UnicodeError):group_hold()

@contextmanager
def open_startup_record(path,limit,*,prefix=False):
    """Read a bounded regular record, matching the opened file to its name even without O_NOFOLLOW."""
    try:before=path.lstat()
    except FileNotFoundError:
        yield None,None
        return
    if not safe_file(path):raise ValueError('unsafe startup record')
    flags=os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0)|getattr(os,'O_BINARY',0)
    with os.fdopen(os.open(path,flags),'rb') as stream:
        info=os.fstat(stream.fileno())
        if not os.path.samestat(before,info) or not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:
            raise ValueError('startup record changed')
        data=stream.read(limit if prefix else limit+1)
        if len(data)>limit or not os.path.samestat(path.lstat(),info):raise ValueError('startup record changed')
        if prefix and len(data)==limit and not data.endswith(b'\n'):
            data=data[:data.rfind(b'\n')+1]  # A clipped session field cannot identify a target.
        yield data.decode('utf-8', errors='replace' if prefix else 'strict'),stream.fileno()

def startup_record(path,limit,*,prefix=False):
    with open_startup_record(path,limit,prefix=prefix) as (value,_):
        return value

OWN_START = ("your start-up did not finish. Make no writes. Tell the user: this window's start-up did not finish. "
             'To recover, end this session - type ^retire in another Axis window of this project, or run "axis retire" '
             'in a terminal - and then start Axis again; the next start clears the unfinished start.')
STARTING = 'The new session is still starting. Make no writes. Check again in a moment.'

def own_start_status(fd,fallback):
    if fcntl is not None:
        try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
        except (BlockingIOError,PermissionError):return STARTING
        except OSError:pass  # This filesystem may not support advisory locks.
        else:return OWN_START
    return fallback

def startup_hold(session, *, displaced=False):
    flags=root/'_Axis/Flags'
    invalid='the startup record cannot be verified. Make no writes. Ask the user to finish the start or recover the start-up lock.'
    reason=invalid
    owner=''
    fallback=OWN_START
    try:
        with open_startup_record(flags/'starting',256) as (flag,fd):
            lines=(flag or '').splitlines()
            if fd is not None and time.time()-os.fstat(fd).st_mtime<150:fallback=STARTING
        owner=lines[0].strip() if lines else ''
        pattern=r'\d{4}(?:\.\d{2}){5}\.\d{3}Z'
        if owner in ('','cleared'):reason=None
        elif owner!=session and re.fullmatch(pattern,owner):
            utc=r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|\+00:00)'
            began=lines[1] if len(lines)>1 and re.fullmatch(pattern+'|'+utc,lines[1]) else owner
            reason=(f'session {owner} began to take over this project at {began} and has not finished. '
                    'Make no writes. If that session is still working, wait. If it was closed or failed, '
                    'ask the user whether to clear it; on yes run: python3 _Axis/Resources/startup-state.py '
                    f'--root . clear-start --session {session}')
        lock=flags/'starting.lock'
        try:lock_info=lock.lstat()
        except FileNotFoundError:
            if owner==session:
                # The commit may have cleared both records since our first read.
                current=(startup_record(flags/'starting',256) or '').splitlines()
                return OWN_START if current and current[0].strip()==session else STARTING
            return reason
        if not stat.S_ISDIR(lock_info.st_mode):raise ValueError('unsafe startup lock')
        with open_startup_record(lock/'OWNER',65536) as (value,fd):
            if value is None:raise ValueError('missing startup lock owner')
            record=json.loads(value)
            if displaced and isinstance(record,dict) and record.get('kind','axis-startup-admission')!='axis-startup-admission':
                return None
            if record['session']==session or owner==session:
                status=own_start_status(fd,fallback)
                # A publisher may have unlinked this OWNER before the lock probe.
                if not os.path.samestat(os.fstat(fd),(lock/'OWNER').lstat()):raise ValueError('startup lock changed')
                return status
        return reason
    except OSError as error:
        # Some hosts cannot even open a busy OWNER. Use the age of the verified flag in that case.
        if owner==session and not isinstance(error,FileNotFoundError):return fallback
    except (ValueError,TypeError,KeyError):pass
    return None if displaced else reason or invalid

if o.recover_id:
    # Decision 4 of 26 November 2026 (Log 2026.11.26.12.42.37.364Z) as narrowed after its check (Log 2026.11.27.03.26.52.493Z), for
    # Main. ADOPT {ID} only when exactly one live Main record (fresh, exact shape, no kill tombstone) exists for this project and
    # host, it matches the session-id marker, and it equals the copy that may be adopted: the remembered copy when there is one,
    # the transcript copy only when no remembered copy exists; where this host session has a binding (host-context.py bind), it
    # must name the same ID. ASK with the reason otherwise. It refuses a linked control folder first, reads only, writes nothing.
    sys.dont_write_bytecode=True;ID=re.compile(r'\d{4}(\.\d{2}){5}\.\d{3}Z');host=o.host.strip()
    def answer(word,reason,adopt=None):
        print(json.dumps({'recover_id':word,'session':adopt,'reason':reason,'remembered':o.remembered.strip() or None,'transcript':o.transcript.strip() or None,'host':host or None,'writes':'none'}))
        print(f'ADOPT {adopt}: continue as this Main session; run turn.py --session {adopt}, then log one Event "Session ID re-established" naming both copies and the basis ({reason}).' if adopt else f'ASK: {reason}. Write nothing and ask the user.')
        sys.exit(0 if adopt else 5)
    for directory in (root/'_Axis',agents,root/'_Axis/Flags',root/'_Axis/Tracking',root/'_Axis/Logs',root/'_Temp',root/'_Temp/Context',root/'_Temp/Context/bindings'):
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):answer('ask','a control folder is linked or malformed')
    remembered,transcript=(v.strip()[4:] if v.strip().startswith('SID_') else v.strip() for v in (o.remembered,o.transcript))
    copies=[v for v in (remembered,transcript) if v]
    if any(not ID.fullmatch(v) for v in copies):answer('ask','a copy is not a Session ID')
    if not host:answer('ask','no host was given, so the host cannot be matched')
    try:
        flag=root/'_Axis/Flags/session-id';owner=((flag.read_text().splitlines() or [''])[0].strip() if safe_file(flag) else '')
    except OSError:owner=''
    live,stale,dead,others=[],[],[],[]
    for p in (sorted(agents.glob('*Z.md')) if agents.is_dir() else []):
        try:
            if not safe_file(p):continue
            lines=p.read_text(errors='replace').splitlines();age=time.time()-p.stat().st_mtime
        except OSError:continue
        if lines[:1]!=[MAIN_SUBJECT]:continue
        exact=len(lines)==4 and lines[1]=='' and lines[2]=='session: '+p.stem and lines[3].startswith('host: ') and lines[3][6:].strip()
        if (agents/(p.stem+'.kill')).exists():dead.append(p.stem);continue
        if not exact:continue
        if not 0<=age<3600:stale.append(p.stem);continue
        (live if lines[3][6:].strip()==host else others).append(p.stem)
    if not live:
        named=[v for v in copies if v in dead+stale+others]
        answer('ask','the record named by a copy has a kill tombstone' if any(v in dead for v in copies) else 'the record named by a copy is stale (idle an hour or more)' if any(v in stale for v in copies)
               else 'the live Main record named by a copy is for a different host' if named else 'another live Main session holds this project on a different host' if others else 'no live Main session record for this project')
    if len(live)>1:answer('ask','two candidate live Main records for this project and host')
    if others:answer('ask','another live Main session holds this project on a different host')
    if live[0]!=owner:answer('ask','the live Main record does not match the current-session marker')
    if not copies:answer('ask','neither copy names a session')
    if remembered and remembered!=live[0]:answer('ask','the remembered copy is not the one live Main record; only the remembered copy may be adopted when there is one')
    if not remembered and transcript!=live[0]:answer('ask','the transcript copy is not the one live Main record')
    basis='the remembered copy' if remembered else 'the transcript copy (no remembered copy)'
    for var in ('CLAUDE_CODE_SESSION_ID','CODEX_THREAD_ID'):
        value=os.environ.get(var,'').strip()
        binding=root/'_Temp/Context/bindings'/hashlib.sha256(value.encode('utf-8')).hexdigest()[:12] if value else None
        if binding is None or not os.path.lexists(binding):continue
        try:bound=binding.read_text().strip() if safe_file(binding) and binding.stat().st_size<=64 else ''
        except OSError:bound=''
        if bound!=live[0]:answer('ask','the host binding of this host session names another session or cannot be read')
        basis+=' and the host binding'
    reason=startup_hold(live[0])
    if reason:answer('ask',reason.rstrip('.'))
    answer('adopt','exactly one live Main record for this project and host matches the current-session marker and '+basis,live[0])
CHOICES = ('You can continue in the new Main\'s window; type "start" to join here as a second session beside it; '
           'or type "^retire" to end the new Main and make this window Main again.')
UNKNOWN = 'This window is read-only. The records do not show who took over. ' + CHOICES
# 3.36 (LIVE F1): a window taken over while its rules are older than the installed release can only end; offering
# ^retire would hand the project to out-of-date rules and leave no Main once the version check stops them.
OUTDATED = 'This window is no longer Main because Axis was updated since it started. Start a new session to continue.'
STAMP = re.compile(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z')


def successor_host(sid):
    if not STAMP.fullmatch(sid) or sid == o.session or agents.is_symlink() or not agents.is_dir():
        return None
    if os.path.lexists(agents/(sid+'.kill')):
        return None
    try:
        lines = (startup_record(agents/(sid+'.md'), 4096) or '').splitlines()
        if (len(lines) == 4 and lines[:3] == [MAIN_SUBJECT, '', 'session: '+sid]
                and lines[3].startswith('host: ') and lines[3][6:].strip() and lines[3][6:].isprintable()):
            return lines[3][6:]
    except (OSError, ValueError):
        pass
    flag = root/'_Axis/Flags/session-id'
    if not safe_file(flag):
        return None
    owner = (startup_record(flag, 4096) or '').splitlines()[:1]
    return 'an unrecorded host' if owner == [sid] else None


def displacement(killed=False):
    """Scan the newest Logs once for this session's event and optional boot version."""
    for directory in (root/'_Axis',root/'_Axis/Logs'):
        if directory.is_symlink() or not directory.is_dir():
            return None, None, False, []
    logs = sorted((p for p in (root/'_Axis/Logs').glob('*Z.md') if STAMP.fullmatch(p.stem)), reverse=True)
    notice = when = None
    retired = False
    bindings = []
    for path in logs[:300]:
        try:
            lines = (startup_record(path, 65536, prefix=True) or '').splitlines()
            if not lines:
                continue
            subject = lines[0]
            if subject == 'Session Started' and 'session: '+o.session in lines[:8]:
                bindings.extend(line[14:] for line in lines if line.startswith('axis-version: '))
            if notice or subject not in ('Main displaced', 'Main retired by User',
                                         'Main retired by User (^retire)', 'Main retired by User (axis retire)'):
                continue
            fields = {}
            for line in lines[1:]:
                key, sep, value = line.partition(': ')
                if sep and value.isprintable():
                    if key in fields:
                        raise ValueError('ambiguous field')
                    fields[key] = value
            stamp = dt.datetime.strptime(path.stem, '%Y.%m.%d.%H.%M.%S.%fZ').strftime('%Y-%m-%d %H:%M:%S')
            if subject == 'Main displaced':
                if killed or fields.get('displaced-session') != o.session:
                    continue
                successor = fields.get('session', '')
                if lines[1:4] != ['', 'by: Main Agent', 'session: '+successor]:
                    continue
                basis = fields.get('authorization')
                if basis not in ('explicit User takeover', 'stale lifecycle sweep', 'blocked session takeover'):
                    continue
                host = successor_host(successor)
                if host is None:
                    continue
                notice = (f'This window is no longer Main. A new Main on {host} took over at {stamp} UTC ({basis}). '
                          'This window is read-only. ' + CHOICES)
            else:
                if len(lines) < 3 or lines[1] or lines[2] not in ('by: User (axis utility)', 'by: Main Agent'):
                    continue
                if not safe_file(marker.with_suffix('.kill')) or fields.get('target', fields.get('session')) != o.session:
                    continue
                retired = True
                caller = fields.get('caller', '')
                who = 'The owner' + (' in session '+caller if STAMP.fullmatch(caller) else '')
                route = ' with ^retire' if subject.endswith('(^retire)') else ' from a terminal' if subject.endswith('(axis retire)') else ''
                host = fields.get('host', 'an unrecorded host')
                notice = (f'This window is no longer Main. {who} retired this Main on {host} at {stamp} UTC{route}. '
                          'This window is read-only. Type "start" to open a new session here.')
            when = stamp+' UTC'
        except (OSError, ValueError):
            continue
    return notice, when, retired, bindings


# Presentation never consults private project documents or decides admission.
frame_role=None
effort_helper=[]
def effort_shown(value):
    """An effort name recognized by the shipped scale. Unrecognized or unavailable reports stay omitted."""
    if value.lower() in ('minimal','off','fast','low','medium','standard','default','high','xhigh','max'):return value
    if value.lower() in ('none','unknown','cleared'):return ''
    if not effort_helper:return ''  # Do not load fresh code to present an unverified or changed version.
    try:return effort_helper[0].axis_level(value) or ''
    except (Exception,SystemExit):return ''

def display_folder(shared):
    try:
        home=Path.home()
        folder=('~' if root==home else '~/'+root.relative_to(home).as_posix()) if root.is_relative_to(home) else root.as_posix()
        folder=folder.rstrip('/')+'/'
        if folder.isprintable() and (not shared or folder.startswith('~/') and folder==o.approved_folder):return folder
    except (OSError,RuntimeError,ValueError):pass
    return ''

def restricted_display():
    if frame_role['exclusive']:return False
    if frame_role['name'] not in ('Auxiliary','Assistant','Axel'):return True
    try:
        lines=marker_bytes.decode().splitlines()
        if (frame_role['name']=='Auxiliary' and not os.environ.get('AXIS_SURFACE')
                and not any(s.startswith(('surface:', 'axel-group-pin:')) for s in lines)):return False
        path=root/'_Axis/Resources/startup-state.py'
        if not safe_file(path):return True
        spec=importlib.util.spec_from_file_location('axis_turn_scope',path)
        state=importlib.util.module_from_spec(spec);spec.loader.exec_module(state)
        return not state.SurfaceReader(root).private_channel(lines,frame_role['name'])
    except Exception:return True

def identity_lines():
    """The session's verified role and current version. Never borrow Main's model for another role."""
    frame={}
    if frame_role['exclusive']:
        try:
            path=root/'_Temp/Context/frames'/f'{o.session}.json'
            if safe_file(path):frame=json.loads(path.read_text(encoding='utf-8',errors='replace')[:4096])
            if not isinstance(frame,dict):frame={}
        except (OSError,ValueError):frame={}
    model=o.model or (frame.get('model') if isinstance(frame.get('model'),str) else '')
    if not model and frame_role['exclusive']:
        try:model=(root/'_Axis/Flags/model').read_text().splitlines()[0].strip() if safe_file(root/'_Axis/Flags/model') else ''
        except (OSError,IndexError,UnicodeError):model=''
    title=next((r['title'] for r in SESSION_ROLES if r['name']==frame_role['short']),frame_role['title'])
    tag=' v'+installed if installed and installed.isprintable() else ' (version unavailable)'
    shown=model_label(model)
    if o.transport=='whatsapp':
        return f'{BAR} AXIS{tag} - {title} - {shown}'
    effort=o.effort if o.effort is not None else frame.get('effort')
    if isinstance(effort,str) and len(effort)<=64 and effort.isprintable():
        value=effort_shown(effort.strip())
        if value:shown+=' '+value
    shared=restricted_display() or (o.interaction or '').strip().lower()=='group' or frame.get('interaction')=='group'
    folder=display_folder(shared)
    plain=o.transport=='plain'
    head='AXIS WORKFLOW'+tag
    who=f'{title}, {shown}'
    lines=['SID_'+o.session,'',head if plain else f'{BAR} **{head}**',who if plain else f'{BAR} {who}']
    if folder:lines.append(folder if plain else f'{BAR} {folder}')
    return '\n'.join(lines)

def frame_status(word):
    text=word if word=='READY' else word+'...'
    return text if o.transport=='plain' else f'{BAR} **{text}**'

def status_line(word, message=None, action=None):
    """A held or retired session keeps the exact notices. Never infer a lost identity."""
    if action is None:
        action=('Confirm retirement and cleanup. Start a new session to continue.' if word=='STOPPED' else
                'Explain the hold, who can resolve it and how to resume.')
    if o.transport=='whatsapp':
        footer=identity_lines() if frame_role else 'Use only verified session details for the WhatsApp footer.'
        if message:return message+'\n\n'+action+'\n\n'+footer
        return 'WhatsApp: required notice first. '+action+' No visible ID, banner, path or status. After one blank line end with only:\n'+footer
    opening=identity_lines() if frame_role else 'Use only your previously verified opening.'
    heading="What's Next" if o.transport=='plain' else "### What's Next"
    body=message or 'Give the required notice and any cleanup in the body. Preserve exact-output exceptions.'
    return '\n\n'.join((opening,body,heading,action,frame_status(word)))

def save_context(name,record,create=False):
    """Write one of this session's own records as a new single-link regular file inside a real _Temp/Context of this project
    (CHK-B2 D3, D4): a linked _Temp or _Temp/Context, a link or hard link at the name, or an existing temporary name refuses the
    write (False). A missing folder refuses too unless create is set. The temporary file is created exclusively and nothing is
    followed; where Python allows, the folders are opened without following links and the file is replaced relative to them."""
    folder=root/'_Temp'/'Context';temp=f'.{name}.{os.urandom(4).hex()}.tmp'
    single=lambda info:stat.S_ISREG(info.st_mode) and info.st_nlink==1
    for f in (folder.parent,folder):
        if create and not os.path.lexists(f):os.mkdir(f)
        if not stat.S_ISDIR(f.lstat().st_mode):return False  # lstat: a linked folder is not a folder
    dfd=None
    if os.open in os.supports_dir_fd and hasattr(os,'O_DIRECTORY') and hasattr(os,'O_NOFOLLOW'):
        top=os.open(folder.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:dfd=os.open('Context',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=top)
        finally:os.close(top)
    at=(lambda n:n) if dfd is not None else (lambda n:folder/n);kw={'dir_fd':dfd} if dfd is not None else {}
    def entry(n):
        try:return os.stat(at(n),follow_symlinks=False,**kw)
        except FileNotFoundError:return None
    try:
        old=entry(name)
        if old is not None and not single(old):return False
        fd=os.open(at(temp),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600,**kw)
        try:
            try:
                if not single(os.fstat(fd)):raise OSError('unsafe temporary file')
                os.write(fd,(json.dumps(record)+'\n').encode())
            finally:os.close(fd)
            old=entry(name)
            if old is not None and not single(old):raise OSError('unsafe context file')
            os.replace(at(temp),at(name),**({'src_dir_fd':dfd,'dst_dir_fd':dfd} if dfd is not None else {}))
        except BaseException:
            try:os.unlink(at(temp),**kw)
            except OSError:pass
            raise
        return True
    finally:
        if dfd is not None:os.close(dfd)


BLOCK=root/'_Temp/Context'/f'blocked-{o.session}.json'
def marker_identity(info,data):
    return {'dev':info.st_dev,'ino':info.st_ino,'size':info.st_size,'mtime_ns':info.st_mtime_ns,'sha256':hashlib.sha256(data).hexdigest()}


def record_block(reason,info=None,data=None):
    """Main only. Record that this live Main is blocked ('effort-low' or 'merge-held'): admission lets a new interactive start
    take it over without the takeover question while the record matches this Marker exactly (device, inode, size, mtime and
    SHA-256). Any renewal or change of the Marker voids it. Never in read-only modes; any fault leaves no valid record and the
    Main then holds as before. Returns True when the record was written and the Marker did not change meanwhile."""
    if o.check_only or o.recover:return False
    try:
        if info is None:
            if not safe_file(marker) or os.path.lexists(agents/f'{o.session}.kill'):return False
            info=marker.lstat();data=marker.read_bytes()
        lines=data.decode().splitlines()
        if len(lines)!=4 or lines[:3]!=[MAIN_SUBJECT,'','session: '+o.session] or not lines[3].startswith('host: ') or not lines[3][6:].strip():return False
        now=dt.datetime.now(dt.timezone.utc)
        record={'schema':1,'kind':'axis-blocked-session','session':o.session,'reason':reason,
                'since':now.strftime('%Y.%m.%d.%H.%M.%S.')+f'{now.microsecond//1000:03d}Z','marker':marker_identity(info,data)}
        if not save_context(BLOCK.name,record,create=True):return False
        after=marker.lstat()
        if marker_identity(after,marker.read_bytes())!=record['marker'] or os.path.lexists(agents/f'{o.session}.kill'):
            clear_block();return False
        return True
    except (OSError,ValueError,UnicodeError):return False


def clear_block():
    """Remove this session's own block record (after a renewal it no longer matches anyway)."""
    try:
        if os.path.lexists(BLOCK) and safe_file(BLOCK):os.unlink(BLOCK)
    except OSError:pass


def blocked_lines(recorded):
    out=['This session is blocked, not stopped: it keeps its Marker and may continue once the cause is resolved.']
    if recorded:out.append('Recorded that this Main is blocked: if the owner opens a new interactive session instead, it becomes Main without the takeover question.')
    return out+[status_line('BLOCKED')]


# Never traverse a linked control directory, even to construct a diagnostic.
for directory in (root/'_Axis',agents,root/'_Axis/Flags',root/'_Axis/Tracking',root/'_Axis/Logs'):
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        print('LOST LEASE: control directory is linked or malformed. Make no writes; follow _Axis/Resources/Displaced-Session.md.')
        print(displacement()[0] or UNKNOWN)
        sys.exit(4)
def merge_held(text):
    # A held Main records the block, so the fresh session the merge needs becomes Main without the takeover question.
    print(text)
    for line in blocked_lines(record_block('merge-held')):print(line)
    sys.exit(9)
# Completed new merges require a fresh validation pass before ordinary edits can drift the acceptance result.
try:
    for pointer in (root/'_Axis/Merges').glob('*/recovery.json'):
        if (pointer.parent/'retired.json').exists() and not (pointer.parent/'validated.json').exists():
            merge_held('MERGE HELD: finish this session and start a fresh combined-project session to validate the merge; preserve temporary recovery.')
except OSError:merge_held('MERGE HELD: merge recovery state cannot be verified.')
# Merge state is checked before lease renewal, without running any source-project code.
if any(os.path.lexists(root/p) for p in ('_Axis/Flags/merge-pending','_Axis/Merges/retired.json')):
    try:
        helper=root/'_Axis/Resources/startup-state.py'
        if not safe_file(helper):raise ValueError('unsafe installed guard')
        spec=importlib.util.spec_from_file_location('axis_turn_merge',helper);state=importlib.util.module_from_spec(spec);spec.loader.exec_module(state);state.Session(root,o.session).merge_access()
    except Exception:
        merge_held('MERGE HELD: no renewal or shared writes. Follow _Axis/Practices/Merging.md; a retired or pending source cannot resume ordinary work.')
def versions(log_bindings=None):
    try:
        path=root/'_Axis/CHANGELOG.md'
        if not safe_file(path):raise OSError('unsafe version source')
        matches=re.findall(r'^current-version: (\S+)$',path.read_text(),re.M)
        installed=matches[0] if len(matches)==1 else None
    except (OSError,UnicodeError):installed=None
    try:
        path=root/'_Axis/Tracking'/f'{o.session}.md'
        if not safe_file(path):raise OSError('unsafe own binding')
        with path.open() as stream:text=stream.read(65536)
        values=re.findall(r'^\S+ - '+re.escape(o.session)+r' - STATUS \[session\] Axis boot version: (\S+)$',text,re.M)
    except OSError:values=[]
    # Tracking may be disabled. A bounded scan of the first startup-era Logs supplies
    # the same own-session binding; another session's global Flag never supplies it.
    if not values and log_bindings is not None:
        values=log_bindings
    elif not values:
        candidates=sorted(p for p in (root/'_Axis/Logs').glob('*Z.md') if p.stem>=o.session)[:2000]
        for p in candidates:
            try:
                if not safe_file(p):continue
                with p.open() as stream:body=stream.read(2048)
                lines=body.splitlines()
                if lines[:1]==['Session Started'] and 'session: '+o.session in lines[:8]:values+=re.findall(r'^axis-version: (\S+)$',body,re.M)
            except OSError:pass
    known=set(values+([o.boot_version] if o.boot_version else []))
    return installed,(next(iter(known)) if len(known)==1 else None)

# Clean stop (the owner's decision of 14 December 2026, Log 2026.12.14.10.14.48.978Z): no stopped text and no STOPPED while
# anything this session started still runs. The session's own record of what it started is typed lines in its own Tracking file:
#   STATUS [started] {kind} {handle} {label}    kind: helper, seat, process, monitor, schedule or task; a process handle is
#                                               pid:{n}, port:{n} or pid:{n},port:{n}; a helper or seat handle is its Session ID
#   STATUS [spawn] {seat} {label} bound {time}  (Monitoring) counts as a started helper
#   STATUS [ended] [kind] {handle} {how}               closes it; {how} `kept` and how it runs names one the owner keeps detached
#   STATUS [return] {seat} stopped | re-issued  (Monitoring) closes that seat; accepted or rejected does not, because a host
#                                               may still hold a returned helper as continuable until Main closes it
# A process is checked as well: a live process ID (unless reused) or a listening local port still runs, and one
# whose process and port are both gone has stopped. A helper or seat whose Marker is still present and fresh still runs.
# The host's own task list (Claude Code's background tasks and agents) is the accelerator; this record is the portable form.
STARTED_KINDS=('helper','seat','process','monitor','schedule','task')
def own_lines():
    """The typed lines, also after a leading work scope (`STATUS [{scope}] [started] ...`, as the Tracking helper writes
    them); [] when there is no Tracking file, None when it is present but a link, not a file, or unreadable."""
    path=root/'_Axis/Tracking'/f'{o.session}.md'
    if not os.path.lexists(path):return []
    try:
        if not safe_file(path):return None
        with path.open(encoding='utf-8',errors='replace') as stream:text=stream.read(16777216)
    except OSError:return None
    return re.findall(r'^(\S+) - '+re.escape(o.session)+r' - STATUS (?:\[[^\]\r\n]*\] )?\[(started|spawn|ended|return)\] ([^\r\n]+)$',text,re.M)
UNREADABLE={'kind':'record','handle':'own Tracking file','label':'','since':None,'closed':None,
            'state':'your own record of what this session started cannot be read (a link, not a file, or unreadable): '
                    'check the host\'s task list and stop each one, then make that file readable'}
def reused_pid(pid,recorded):
    """Only a verified later start rules out this process. Old entries and unavailable probes stay conservative."""
    if not recorded:return False
    try:
        helper=root/'_Axis/Resources/track-process.py'
        if not safe_file(helper):return False
        spec=importlib.util.spec_from_file_location('axis_stop_identity',helper)
        state=importlib.util.module_from_spec(spec);spec.loader.exec_module(state)
        start=state.process_start(pid)
        return bool(start and start>recorded)
    except Exception:return False
def process_state(handle,recorded=None):
    """'running', 'gone' or None (not a process handle, or nothing checkable here) for pid:{n} / port:{n} handles."""
    parts=dict(x.split(':',1) for x in handle.split(',') if re.fullmatch(r'(pid|port):[1-9]\d{0,6}',x))
    if not parts:return None
    seen=[]
    if 'pid' in parts and os.name!='nt':  # on Windows os.kill would end the process; there the record alone decides
        alive=True
        try:os.kill(int(parts['pid']),0)
        except ProcessLookupError:alive=False
        except (OSError,OverflowError):pass
        seen.append(alive and not reused_pid(parts['pid'],recorded))
    if 'port' in parts:
        # Both loopback addresses, each written out (REV F1): a server bound to `localhost` often listens on ::1 only.
        import socket
        listening=False
        try:
            with socket.create_connection(('127.0.0.1',int(parts['port'])),timeout=0.5):listening=True
        except (OSError,ValueError,OverflowError):pass
        if not listening:
            try:
                with socket.create_connection(('::1',int(parts['port'])),timeout=0.5):listening=True
            except (OSError,ValueError,OverflowError):pass
        seen.append(listening)
    if not seen:return None
    return 'running' if any(seen) else 'gone'
def marker_live(sid):
    m=agents/f'{sid}.md'
    try:return STAMP.fullmatch(sid) is not None and safe_file(m) and not os.path.lexists(agents/f'{sid}.kill') and time.time()-m.stat().st_mtime<3600
    except OSError:return False
def started_entry(kind,words,text):
    """(kind, handle, label) of a started or spawn line."""
    if kind=='spawn':return 'helper',(words[0] if words else text),re.sub(r' bound \S+$','',' '.join(words[1:]))
    if len(words)>1 and words[0] in STARTED_KINDS:return words[0],words[1],' '.join(words[2:])
    return 'task',(words[0] if words else text),' '.join(words[1:])
def inventory():
    """What this session started and whether it still runs: (running, stopped, kept), each a list of dicts."""
    entries={};order=[];lines=own_lines()
    if lines is None:return [dict(UNREADABLE)],[],[]  # an unreadable record is never read as "nothing started"
    for when,kind,text in lines:
        words=text.split()
        if kind in ('started','spawn'):
            what,handle,label=started_entry(kind,words,text)
            key=what,handle
            entry=entries[key]={'kind':what,'handle':handle,'label':label,'since':when,'closed':None}
            start=re.search(r'(?:^| )\[pid-start=(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)\]$',label)
            if start and what in ('process','task','monitor'):
                try:dt.datetime.fromisoformat(start[1][:-1])
                except ValueError:pass
                else:entry.update(pid_start=start[1],label=label[:start.start()])
            if key in order:order.remove(key)
            order.append(key)
        elif words:
            if kind=='ended' and len(words)>1 and words[0] in STARTED_KINDS:
                key=(words[0],words[1])
                if key not in entries:continue
                words=words[1:]
            else:
                # A legacy untyped ending cannot safely close two different things.
                choices=[k for k in entries if k[1]==words[0] and (kind!='return' or k[0] in ('helper','seat'))]
                if len(choices)!=1:continue
                key=choices[0]
            how=' '.join(words[1:])
            if kind=='ended' or re.match(r'(stopped|re-issued)\b',how):entries[key]['closed']=how or 'ended'
    running,stopped,kept=[],[],[]
    for key in order:
        e=entries[key];handle=e['handle']
        if re.match(r'kept\b\W*\w',e['closed'] or ''):  # the owner's exception, with how it runs: it runs detached on purpose and the stop block names it
            e['state']='kept';kept.append(e);continue
        state=process_state(handle,e.get('pid_start')) if e['kind'] in ('process','task','monitor') else None
        if e['kind'] in ('helper','seat') and marker_live(handle):e['state']='its Marker is still live'
        elif state=='running':
            e['state']='still running'+(' (recorded as ended)' if e['closed'] else '')
            if e['closed'] and 'pid:' not in handle:  # REV F6: another program may now hold the port; the owner's word is the way out
                e['state']+=('; if another program now holds this port, not this session\'s process, append on the owner\'s word '
                             f'STATUS [ended] {handle} kept (not this session\'s: {{what holds it}})')
        elif state=='gone':e['state']='gone'
        elif e['closed'] is None:e['state']='not recorded as ended'+(' (a returned helper stays open until its spawner closes it)' if e['kind'] in ('helper','seat') else '')
        else:e['state']='ended'
        (stopped if e['state'] in ('gone','ended') else running).append(e)
    for path in sorted(agents.glob('*Z.md')):
        if any((kind,path.stem) in entries for kind in ('helper','seat')):continue
        if marker_live(path.stem) and spawned_here(path):
            running.append(dict(kind='helper',handle=path.stem,label='missing start record',since=None,closed=None,state='its Marker is still live'))
    return running,stopped,kept
def spawned_here(path):
    try:lines=path.read_text(errors='replace').splitlines()
    except OSError:return False
    row=role_of(lines[0]) if lines else None
    return bool(row and row['created_by']=='spawner' and 'spawned-by: '+o.session in lines)
def describe(e):
    return f"{e['kind']} {e['handle']}"+(f" ({e['label']})" if e['label'] else '')
def cleanup_line(stopped,kept):
    """The stop block's one clean-up line."""
    if stopped:
        counts={}
        for e in stopped:counts[e['kind']]=counts.get(e['kind'],0)+1
        line='Clean-up: stopped '+', '.join(f"{n} {k}{'es' if k=='process' and n>1 else 's' if n>1 else ''}" for k,n in counts.items())+'; nothing this session started still runs.'
    else:line='Clean-up: nothing this session started still runs.'
    if kept:line+=' Kept running at the owner\'s word: '+'; '.join(f"{describe(e)}, {e['closed']}" for e in kept)+'.'
    return line
def running_lines(running,*,can_record=True):
    out=['Clean-up not finished: this session started these, which still run:']+['  - '+describe(e)+': '+e['state'] for e in running]
    out.append('Stop each one, using the host\'s own task list where it has one (Claude Code: its background tasks and agents), '
               +('then append STATUS [ended] {handle} stopped for each to your own Tracking file; ' if can_record else 'although this session can no longer record it; ')
               +'confirm that no child process or port is left. Verify process identity before stopping it, since IDs can be reused. Never stop what this session did not start, such as the owner\'s own gateway on port 18789. '
               'Until nothing is left, do not say this session has stopped: tell the owner what still runs.')
    return out
def other_sessions():
    """Fresh, untombstoned Markers other than this session's own and the seats it started (they are its clean-up)."""
    started=(started_entry(k,w.split(),w) for _,k,w in (own_lines() or []) if k in ('started','spawn'))
    mine={handle for kind,handle,_ in started if kind in ('helper','seat')}
    out=[];helpers=[]
    for p in sorted(agents.glob('*Z.md')):
        if p.stem==o.session or p.stem in mine or not STAMP.fullmatch(p.stem) or not safe_file(p) or os.path.lexists(agents/(p.stem+'.kill')):continue
        try:
            lines=p.read_text(errors='replace').splitlines()[:8];age=time.time()-p.stat().st_mtime
        except OSError:continue
        if age>=3600 or not lines or spawned_here(p):continue
        host=next((v[6:].strip() for v in lines if v.startswith('host: ')),'')
        row=role_of(lines[0])
        group=helpers if row and row['created_by']=='spawner' else out
        group.append({'session':p.stem,'subject':lines[0][:120],'host':host,'idle_minutes':max(0,int(age//60))})
    return out,helpers
def outside_connections():
    """For a shutdown before a move: the connections outside this folder that Axis knows of, from project records."""
    found=[]
    surfaces=root/'_Axis/SURFACES.md'
    if safe_file(surfaces):
        try:
            for row in re.findall(r'^\|\s*([^|\n]+?)\s*\|\s*([^|\n]+?)\s*\|',surfaces.read_text(errors='replace'),re.M):
                if row[0] not in ('Surface','Channel') and not set(row[0])<=set('-: '):found.append(f'channel {row[0]} ({row[1]})')
        except OSError:pass
    # Only the move list needs the checked schedule payload. A title or nested status is not activation.
    schedules=root/'_Axis/Schedules'
    codec=None
    if schedules.is_symlink():found.append('check activation by hand for schedules (linked folder)')
    for p in sorted(schedules.glob('*Z.md')) if not schedules.is_symlink() else ():
        if not STAMP.fullmatch(p.stem):continue
        try:
            if not safe_file(p) or p.stat().st_size>131072:raise ValueError
            if codec is None:
                helper=root/'_Axis/Resources/coordination-record.py'
                if not safe_file(helper):raise ValueError
                spec=importlib.util.spec_from_file_location('axis_move_record',helper)
                codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec)
            title,payload=codec.decode(p.read_text(encoding='utf-8'))
            if (payload.get('family')!='Schedules' or payload.get('id')!=p.stem or payload.get('subject')!=title
                    or payload.get('schedule_schema')!='axis.schedule/v1' or payload.get('status') not in ('draft','paused','retired','active')):
                raise ValueError
            if payload['status']=='active':found.append(f'schedule {p.stem} ({title})')
        except (OSError,ValueError,TypeError,RecursionError,ImportError,AttributeError):
            found.append(f'check activation by hand for {p.stem} (record unavailable or invalid)')
    plugins=root/'_Axis/PLUGINS.md'
    if safe_file(plugins):
        try:
            for name,body in re.findall(r'^## (\S+)\n((?:(?!^## ).*\n?)*)',plugins.read_text(errors='replace'),re.M):
                if re.search(r'^- \*\*Enabled:\*\* yes\s*$',body,re.M):found.append(f'Plugin {name} (its routes, such as a mail or messaging gateway, name this folder)')
        except OSError:pass
    found.append('not in the records, so check each one you set up: the axis launcher\'s project list, open terminal sessions (tmux) of this project, an OpenClaw agent folder, a mail route registry and any '
                 'host-scheduled start (launchd, cron, Task Scheduler) that names this folder')
    return found
def stop_check():
    """--stop-check: read-only. Exit 0 when nothing this session started still runs, 12 when something does."""
    running,stopped,kept=inventory()
    others,helpers=other_sessions()
    print('STOP CHECK: '+('RUNNING' if running else 'CLEAN'))
    if running:
        for line in running_lines(running):print(line)
    else:print(cleanup_line(stopped,kept))
    if others:
        print('Other sessions are running in this project; ask the owner to end them first ('
              +'; '.join(f"{x['subject']} {x['session']}"+(f" on {x['host']}" if x['host'] else '')+f", idle {x['idle_minutes']} min" for x in others)
              +') and wait for the answer: the owner ends them, or says to stop anyway.')
    if helpers:
        print('Helpers of other sessions (their spawners close them): '
              +'; '.join(f"{x['subject']} {x['session']}" for x in helpers)+'.')
    move=outside_connections() if o.move else []
    if move:print('Outside connections to re-point after the move: '+'; '.join(move)+'.')
    print(json.dumps({'state':'running' if running else 'clean','session':o.session,'running':running,'stopped':stopped,'kept':kept,
                      'other_sessions':others,'other_helpers':helpers,'outside_connections':move,'writes':'none'}))
    sys.exit(12 if running else 0)

def held(label,code,reason,*,starting=False,after=()):
    live=[]
    for p in sorted(agents.glob('*Z.md')):
        if p.stem==o.session or not safe_file(p) or (agents/(p.stem+'.kill')).exists():continue
        try:
            lines=p.read_text(errors='replace').splitlines();age=time.time()-p.stat().st_mtime
            if lines[:1]==[MAIN_SUBJECT] and lines[2:3]==['session: '+p.stem] and 0<=age<3600:
                live.append({'session':p.stem,'host':next((v[6:] for v in lines if v.startswith('host: ')),'unverified'),'idle_seconds':int(age)})
        except OSError:pass
    notice=when=bindings=None
    retired=False
    if label in ('LOST LEASE','TAKEN OVER','FOREIGN MAIN','KILLED'):
        notice,when,retired,bindings=displacement(killed=label=='KILLED')
    installed,booted=versions(bindings)
    advice=STARTING if starting else 'Make no writes. Follow _Axis/Resources/Displaced-Session.md for the fixed notice and User-selected fresh-session procedure.'
    print(label+': '+reason+' '+advice)
    print(json.dumps({'state':'contested' if label=='FOREIGN MAIN' else 'displaced-or-context-held','reason':label,'session':o.session,'live_mains':live,'installed_version':installed,'boot_version':booted,'displacement_time':when or 'unverified; consult actual takeover records','writes_allowed':False}))
    for line in after:print(line)
    outdated=label=='TAKEN OVER' and bool(installed) and bool(booted) and installed!=booted
    if label=='KILLED' and not retired:
        print('This session was stopped. The records do not show by whom. Type "start" to open a new session here.')
    elif outdated:
        print((notice or UNKNOWN).removesuffix(CHOICES).rstrip())  # who took over and why, without the three choices
        print(OUTDATED)
    elif label in ('LOST LEASE','TAKEN OVER','FOREIGN MAIN','KILLED'):
        notice=notice or UNKNOWN
        print(notice.removesuffix(CHOICES).rstrip() if starting else notice)
    # Clean stop: a window that has ended, or that the owner may leave for the new Main, first stops what it started.
    running=inventory()[0] if label in ('LOST LEASE','TAKEN OVER','FOREIGN MAIN','KILLED') else []
    final=label=='KILLED' or outdated
    if running and final:
        for line in running_lines(running,can_record=False):print(line)
    elif running:
        print('This window started these, which still run: '+'; '.join(describe(e)+': '+e['state'] for e in running)+'. '
              'If the owner leaves this window for another session, stop each one here first (they belong to this window, and '
              'no other session stops them); never stop what this window did not start.')
    # A tombstone ends this identity and its Marker is gone or going: STOPPED, as for an out-of-date window whose Marker
    # the takeover cleared, once nothing it started still runs. Every other hold awaits the owner: BLOCKED.
    print(status_line('STOPPED' if (label=='KILLED' or (outdated and not os.path.lexists(marker))) and not running else 'BLOCKED'))
    sys.exit(code)

def taken_over(owner, reason):
    status=None
    if STAMP.fullmatch(owner) and not os.path.lexists(agents/(owner+'.kill')):
        status=startup_hold(owner,displaced=True)
    if status==OWN_START:
        reason += " The new session's start-up did not finish, so type ^retire here to end it before this window can start again as Main."
    held('TAKEN OVER',6,reason,starting=status==STARTING)

if o.stop_check:stop_check()  # read-only, before any lease judgment: it also serves a session that is already retired
if (agents/f'{o.session}.kill').exists():
    held('KILLED',3,'This session must not resume.')
def missing():
    # A takeover clears the idle Main's Marker. When the session-id Flag names a newer, live Main, this session was
    # replaced: report TAKEN OVER, because re-registering a lost lease here would briefly make two Mains.
    try:
        flag=root/'_Axis/Flags/session-id'
        owner=((flag.read_text().splitlines() or [''])[0].strip() if safe_file(flag) else '');p=agents/f'{owner}.md'
        newer=re.fullmatch(r'\d{4}(\.\d{2}){5}\.\d{3}Z',owner) and owner>o.session and not (agents/f'{owner}.kill').exists()
        if newer and safe_file(p) and p.read_text().splitlines()[:3]==[MAIN_SUBJECT,'','session: '+owner] and 0<=time.time()-p.stat().st_mtime<3600:
            taken_over(owner,f'your Marker was cleared and a newer Main session ({owner}) now holds the project.')
    except OSError:pass
    held('LOST LEASE',4,'Your Marker is missing; never recreate it.')
if not safe_file(marker) and marker.exists():held('LOST LEASE',4,'Your Marker path is linked or malformed; ownership cannot be verified.')
if not marker.is_file():missing()
try:
    marker_info=marker.stat();marker_bytes=marker.read_bytes()
    if marker_info.st_nlink!=1:held('LOST LEASE',4,'Your Marker has multiple links; ownership cannot be verified.')
    first=(marker_bytes.decode().splitlines() or [''])[0];age=time.time()-marker_info.st_mtime
except OSError:missing()
role=role_of(first)
if group_chat and (not role or role['name']!='GroupAgent'):group_hold()
if role is None:
    held('LOST LEASE',4,'Your Marker role is malformed.')
# 3.16: a process the launcher declared (AXIS_ROLE) serves only through its own role's Marker; its helpers keep theirs.
# AXIS_ROLE may also name the base row of a shared-channel profile (an Assistant on a shared channel).
declared=re.sub(r'\s+','',os.environ.get('AXIS_ROLE','')).lower();declared=ROLE_LEDGER['role_aliases'].get(declared,declared).lower()
if declared and role['created_by']!='spawner' and declared not in (role['name'].lower(),role['title'].replace(' ','').lower(),role['file'].lower()):
    held('LOST LEASE',4,f"this process is declared {os.environ.get('AXIS_ROLE','').strip()}, but its Marker is a {role['title']} Marker.")
if role['shape']=='exact4':
    lines=marker_bytes.decode().splitlines()
    if len(lines)!=4 or lines[1]!='' or not lines[3].startswith('host: ') or not lines[3][6:].strip():
        held('LOST LEASE',4,'Your Main Marker shape is malformed.')
if role['shape'] in ('exact4','single-session-line'):
    own_sessions=re.findall(r'^session: (.+)$',marker_bytes.decode(),re.M)
    if own_sessions!=[o.session]:held('LOST LEASE',4,'Your Marker session does not exactly match your own identity.')
def check_main_owner():
    try:
        flag=root/'_Axis/Flags/session-id'
        owner=((flag.read_text().splitlines() or [''])[0].strip() if safe_file(flag) else '')
    except OSError:owner=''
    if owner!=o.session:taken_over(owner,f'session-id no longer names this Main ({owner or "missing or unsafe"}); ownership is unverified.')
def check_main_lease():
    reason=startup_hold(o.session)
    check_main_owner()
    if reason:
        # A start in progress already holds every new admission, so no block record is written here. The output stays exactly
        # this line (pinned); Displaced-Session.md gives its status line, BLOCKED.
        print(f'STARTUP HELD: {reason}')
        sys.exit(6)
    now=time.time()
    for p in agents.glob('*Z.md'):
        if p==marker or (agents/(p.stem+'.kill')).exists():continue
        if not safe_file(p):held('FOREIGN MAIN',6,'Another Marker is unsafe; ownership is unverified.')
        try:fresh=now-p.stat().st_mtime<3600;subject=(p.read_text(errors='replace').splitlines() or [''])[0]
        except OSError:continue
        if fresh and subject==MAIN_SUBJECT:
            held('FOREIGN MAIN',6,f'another Main session ({p.stem}) is live; ownership is contested.')
if role['exclusive']:check_main_lease()
items=[]
# Renewal refused by a read-only host (sandbox or file system) is not a missing Marker: report it, fail closed.
readonly='READ-ONLY: this host refused to renew your Marker (read-only sandbox or file system); the Marker is still present. Make no shared writes and do not create or repair any Marker; ask the user to rerun this session with write access.'
installed,booted=versions()
frame_role=role if role['reply_frame'] else None
def utc_stamp():
    now=dt.datetime.now(dt.timezone.utc);return now.strftime('%Y.%m.%d.%H.%M.%S.')+f'{now.microsecond//1000:03d}Z'
def hand_back():
    """^shutdown step 5 for a retiring Main. If session-id names this session, write the sole remaining untombstoned
    four-line Main that is live (under one hour old or future-dated), excluding the session named by starting, else
    'cleared', with the current UTC stamp on Line 2. Recheck both Flags before replacing; read back. Returns the outcome."""
    flags=root/'_Axis/Flags';flag=flags/'session-id';starting=flags/'starting'
    try:
        if not safe_file(flag):return 'not-ours'
        prior=flag.read_bytes()
        if prior.decode('utf-8','replace').splitlines()[:1]!=[o.session]:return 'not-ours'
        start=starting.read_bytes() if safe_file(starting) else None
        starter=(start.decode('utf-8','replace').splitlines() or [''])[0].strip() if start else ''
        heirs=[]
        for q in sorted(agents.glob('*Z.md')):
            if q.stem in (o.session,starter) or not STAMP.fullmatch(q.stem) or not safe_file(q) or os.path.lexists(agents/(q.stem+'.kill')):continue
            lines=q.read_text().splitlines()
            if (len(lines)==4 and lines[:3]==[MAIN_SUBJECT,'','session: '+q.stem] and lines[3].startswith('host: ')
                    and lines[3][6:].strip() and time.time()-q.stat().st_mtime<3600):heirs.append(q.stem)
        value=((heirs[0] if len(heirs)==1 else 'cleared')+'\n'+utc_stamp()+'\n').encode()
        temp=flags/f'session-id.{os.urandom(12).hex()}.tmp'
        fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o644)
        try:
            try:
                os.write(fd,value);os.fsync(fd)
            finally:os.close(fd)
            if not safe_file(flag) or flag.read_bytes()!=prior:return 'changed'
            if (starting.read_bytes() if safe_file(starting) else None)!=start:return 'changed'
            os.replace(temp,flag)
        finally:
            try:os.unlink(temp)
            except OSError:pass
        return 'verified' if safe_file(flag) and flag.read_bytes()==value else 'unverified'
    except (OSError,UnicodeError):return 'unverified'
def retire_own(label,reason):
    """Stopped means retired (Task 2026.12.11.09.41.51.662Z): after VERSION CHANGED or VERSION UNVERIFIED, end this identity as
    ^shutdown steps 3 to 5 do, without its save under rules that no longer match the installed ones: one own Tracking line,
    the own Marker removed (validated by descriptor, no tombstone, Main lease checks repeated), then the session-id handback."""
    try:
        fd=os.open(marker,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    except FileNotFoundError:missing()
    except OSError:held('LOST LEASE',4,'Your Marker cannot be opened; ownership cannot be verified.')
    try:
        current=os.fstat(fd)
        if not os.path.samestat(current,marker_info) or not os.path.samestat(current,marker.lstat()) or current.st_nlink!=1 or os.read(fd,len(marker_bytes)+1)!=marker_bytes:
            held('LOST LEASE',4,'Your Marker changed during validation.')
        if os.path.lexists(agents/f'{o.session}.kill'):held('KILLED',3,'This session must not resume.')
        if role['exclusive'] and fcntl is not None:
            try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
            except (BlockingIOError,PermissionError):
                print('STARTUP HELD: the session record is in use. Make no writes. Run the same command again in a moment.')
                print(status_line('BLOCKED'));sys.exit(6)
            except OSError:pass
        if role['exclusive']:check_main_lease()
        running,done,kept=inventory()
        if running:  # Clean stop: the session retires only after what it started has stopped, while it can still record that.
            print(f'{label}: {reason} This session retires once what it started has stopped; nothing changed.')
            for line in running_lines(running):print(line)
            print(f'Then run python3 _Axis/Resources/turn.py --session {o.session} --retire-stopped again. Until it succeeds this session is blocked, not stopped.')
            print(status_line('BLOCKED'));sys.exit(8)
        own=root/'_Axis/Tracking'/f'{o.session}.md'
        try:
            settings=(root/'_Instructions/SETTINGS.md').read_text() if safe_file(root/'_Instructions/SETTINGS.md') else ''
            tracking=re.search(r'^### Tracking\n(?:(?!\n### ).)*?\*\*Value:\*\* ([^\n]+)',settings,re.M|re.S)
            if safe_file(own) and not (tracking and tracking[1].strip().lower()=='off'):
                line=f'{utc_stamp()} - {o.session} - STATUS [session] Session retiring: {label}; removing own Marker\n'
                out=os.open(own,os.O_WRONLY|os.O_APPEND|getattr(os,'O_NOFOLLOW',0))
                try:os.write(out,line.encode())
                finally:os.close(out)
        except OSError:pass  # The Tracking line is evidence only; it never blocks the retirement.
        if os.name=='nt':os.close(fd);fd=None  # Windows cannot remove an open file.
        if not os.path.samestat(current,marker.lstat()):held('LOST LEASE',4,'Your Marker changed during retirement.')
        try:os.unlink(marker)
        except FileNotFoundError:pass
        except OSError as e:
            print(f'{label}: {reason} Retirement failed: this host refused to remove your Marker ({type(e).__name__}). Make no writes; '
                  'ask the owner to end this session with ^retire in another window or "axis retire" in a terminal.')
            print(status_line('BLOCKED'));sys.exit(8)
    finally:
        if fd is not None:os.close(fd)
    removed=not os.path.lexists(marker)
    if not removed:  # STOPPED only when the Marker is gone (Task acceptance); an ineffective removal is not a retirement.
        print(f'{label}: {reason} Retirement failed: your Marker is still present after its removal. Make no writes; '
              'ask the owner to end this session with ^retire in another window or "axis retire" in a terminal.')
        print(status_line('BLOCKED'));sys.exit(8)
    handback=hand_back() if role['exclusive'] else None
    clear_block()
    print(f'{label}: {reason} This session is now retired: its Marker was removed'+(' and the session-id Flag handed back' if handback=='verified' else '')+'. Make no further writes.')
    print(json.dumps({'state':'retired','reason':label,'session':o.session,'marker_removed':removed,'identity_handback':handback,'installed_version':installed,'boot_version':booted,'writes_allowed':False}))
    cleanup=cleanup_line(done,kept)
    reason=('This session has stopped because Axis was updated since it started.' if label=='VERSION CHANGED'
            else 'This session has stopped because its Axis version cannot be verified.')
    if label=='VERSION CHANGED' and booted.isprintable() and installed.isprintable():
        reason+=f' Axis changed from v{booted} to v{installed}.'
    body='\n\n'.join((reason,cleanup) if o.transport=='whatsapp' else (cleanup,reason))
    print('Tell the user:')
    if handback in ('changed','unverified'):
        print(status_line('BLOCKED',body,'The session-id Flag could not be handed back. Have the owner check recovery at the next start.'))
    else:
        print(status_line('STOPPED',body,'Start a new session to continue.'))
    sys.exit(8)
def version_stop(label,reason):
    # VERSION CHANGED retires in one step (Main's decision of 11 December after CHK-SRT, F3): the session is certainly obsolete,
    # so an ordinary turn ends it at once. VERSION UNVERIFIED can recover (its boot version may be found later), so it stays two
    # steps; the read-only modes (--check-only, --recover) never retire and keep the two-step instruction.
    if o.retire_stopped or (label=='VERSION CHANGED' and not (o.check_only or o.recover)):retire_own(label,reason)
    held(label,8,reason,after=('Stopped means retired: before you reply, run python3 _Axis/Resources/turn.py --session '+o.session+' --retire-stopped '
                               'and relay what it prints. It removes your own Marker'+(' and hands back the session-id Flag' if role['exclusive'] else '')+
                               ', so the next start becomes Main without a question. Until it succeeds this session is blocked, not stopped.',))
if role['version_bound'] and (booted or os.path.lexists(root/'_Axis/CHANGELOG.md')):
    if not installed or not booted:version_stop('VERSION UNVERIFIED','The installed or own boot version cannot be verified.')
    if installed!=booted:version_stop('VERSION CHANGED','Loaded Axis rules differ from the installed version; a fresh Axis session is required.')
if o.retire_stopped:
    print('RETIRE REFUSED: no stop applies to this session (its loaded Axis version matches the installed one); nothing changed.');sys.exit(2)
effort_floor=['medium']  # the table's floor once effort_below() has read it; named in the EFFORT LOW advice
def effort_scale():
    """host-effort.py, which reads the effort table Effort-Scale.md, loaded once (no bytecode); raises when it cannot load."""
    if not effort_helper:
        helper=root/'_Axis/Resources/host-effort.py'
        if not safe_file(helper):raise ValueError('unsafe helper')
        spec=importlib.util.spec_from_file_location('axis_turn_effort',helper);scale=importlib.util.module_from_spec(spec);spec.loader.exec_module(scale)
        effort_helper.append(scale)
    return effort_helper[0]
def effort_below(value):
    """One effort scale (EFS, Task 2026.12.11.07.46.28.954Z): host-effort.py effort_class() over Effort-Scale.md decides; the
    3.34 names decide when that helper cannot load or answer."""
    value=(value or '').strip()
    if not value:return False
    try:
        scale=effort_scale()
        below=scale.effort_class(value)=='below'
        try:effort_floor[0]=scale.floor()
        except Exception:pass
        return below
    except (Exception,SystemExit):return value.lower() in ('none','minimal','off','fast','low')
def codex_record_effort():
    """3.37 (CDX, Main's answer 2): on Codex, where the User allowed Axis to read Codex's own session records on this
    computer (host-effort.py permission yes), the effort those records show for this thread now, read again each turn,
    so an effort lowered inside the running session is seen. None when the rule does not apply (another host, no thread,
    no permission) or the records do not show the effort this turn; the reported effort then decides alone."""
    try:found=effort_scale().consent(root)
    except (Exception,SystemExit):return None
    return found.get('effort') if isinstance(found,dict) and found.get('decision')=='read' else None
# Effort before renewal (Task 2026.12.11.09.41.51.662Z): a low-effort writing role is not renewed, so it never keeps its lease
# fresh while it offers a new session; a Main records that it is blocked, so that new session takes over without a question.
# The lower of the reported effort and, on Codex with the User's permission, the effort its records show decides.
dropped=None
if not (o.check_only or o.recover) and role['name'] in ('Main','Auxiliary','Assistant','GroupAgent'):
    if effort_below(o.effort):dropped=o.effort.strip()
    else:
        recorded=codex_record_effort()
        if recorded and effort_below(recorded):dropped=f"{recorded} (in Codex's session records for this thread)"
if dropped:
    print(f"EFFORT LOW: Make no shared writes. Tell the user now: Effort dropped to {dropped}, below what Axis "
          f"needs for this role. You can raise the effort and continue, open a new session at {effort_floor[0]} or higher, "
          "or go on here read-only.")
    for line in blocked_lines(role['exclusive'] and record_block('effort-low',marker_info,marker_bytes)):print(line)
    sys.exit(11)
def renew_marker(fd):
    # A host that cannot set the time of an open record answers READ-ONLY; resolving the name again could touch a replacement.
    if os.name == 'nt' and os.utime not in os.supports_fd:
        raise PermissionError('renewal refused')
    os.utime(fd)


try:
    fd=os.open(marker,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    try:
        current=os.fstat(fd)
        if not os.path.samestat(current,marker_info) or not os.path.samestat(current,marker.lstat()) or current.st_nlink!=1 or os.read(fd,len(marker_bytes)+1)!=marker_bytes:
            held('LOST LEASE',4,'Your Marker changed during validation.')
        if (agents/f'{o.session}.kill').exists():held('KILLED',3,'This session must not resume.')
        if role['exclusive'] and not (o.recover or o.check_only) and fcntl is not None:
            try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
            except (BlockingIOError,PermissionError):
                check_main_lease()
                print('STARTUP HELD: the session record is in use. Make no writes. Wait for the current operation to finish and check again.')
                sys.exit(6)
            except OSError:pass  # This file system has no advisory locks; the lease checks below still run.
        if role['exclusive']:check_main_lease()
        if not (o.recover or o.check_only):
            renew_marker(fd)
        after=marker.lstat()
        if (agents/f'{o.session}.kill').exists():held('KILLED',3,'This session must not resume.')
        if (after.st_dev,after.st_ino)!=(current.st_dev,current.st_ino):held('LOST LEASE',4,'Your Marker changed during renewal.')
        if role['exclusive'] and not (o.recover or o.check_only):check_main_lease()
    finally:os.close(fd)
except FileNotFoundError:missing()
except OSError as e:
    if isinstance(e,PermissionError) or e.errno in (errno.EROFS,errno.EPERM,errno.EACCES):
        # Nothing is written on a refused renewal, so this hold leaves no block record; the unrenewed Marker ages as before.
        print(readonly);print(status_line('BLOCKED'));sys.exit(7)
    held('LOST LEASE',4,'Your Marker is missing; never recreate it.')
if not (o.check_only or o.recover):clear_block()  # renewed: a block record from an earlier held turn no longer applies
# Update handoff: file-only, like boot.py - never execute an update helper that an unconsumed update may have installed.
d=root/'_Axis/Updates'
try:
    for e in (d.iterdir() if d.is_dir() else []):
        if e.name in ('.gitkeep','operation.lck','.DS_Store') and e.is_file() and not e.is_symlink():continue
        if not e.is_dir() or e.is_symlink():items.append('unexpected entry in _Axis/Updates/: follow _Axis/Resources/Check-Update-Handoff.md before ordinary work');break
        if (e/'completed.json').exists():
            value=json.loads((e/'completed.json').read_text());auth=value.get('authorization',{})
            if value.get('schema')!=2 or value.get('transaction')!=e.name or value.get('outcome') not in ('consumed','rolled-back') or not re.fullmatch(r'_Axis/Logs/\d{4}(?:\.\d{2}){5}\.\d{3}Z\.md',auth.get('record','')):raise ValueError('invalid completed update')
            path=root/auth['record']
            if path.is_symlink() or path.resolve()!=path or hashlib.sha256(path.read_bytes()).hexdigest()!=auth.get('sha256'):raise ValueError('changed completed authority')
            continue
        if (e/'recovery.json').exists():
            value=json.loads((e/'recovery.json').read_text())
            if value!={'schema':2,'transaction':e.name,'path':'_Temp/Update-'+e.name}:raise ValueError('invalid recovery pointer')
            e=root/value['path']
            if e.is_symlink() or e.resolve()!=e:raise ValueError('unsafe recovery')
        names={x.name for x in e.iterdir()}
        if 'consumed.json' in names or {'rollback.json','released.json'}<=names:continue
        items.append('an update handoff needs attention: follow _Axis/Resources/Check-Update-Handoff.md before ordinary work');break
except (OSError,ValueError,KeyError,TypeError):items.append('update handoff state unverified: inspect _Axis/Updates/ under _Axis/Resources/Check-Update-Handoff.md')
if role['exclusive']:
    incoming=root/'_Axis/Submissions'
    if incoming.is_symlink():items.append('unsafe Submissions queue; hold import')
    elif incoming.is_dir() and any(p.name not in ('.gitkeep','_migration.md','_migration-complete.md') and not (p.name=='_received' and p.is_dir() and not p.is_symlink()) for p in incoming.iterdir()):items.append('Submissions await Main review: process once under _Axis/Practices/Submissions.md; inspect the compact MESSAGES.md view')
    index=root/'_Axis/MESSAGES.md'
    try:
        if index.is_symlink() or index.stat().st_size>65536:raise ValueError('unsafe index')
        text=index.read_text(); pending=re.search(r'^main-pending-count: ([0-9]+)$',text,re.M)
        uncertain=re.search(r'^main-uncertain-count: ([0-9]+)$',text,re.M)
        if pending and uncertain and 'main-view: recipient-lifecycle/v1' in text:
            if int(pending[1]):items.append(f'{pending[1]} pending Main Message(s); validate the cached view under _Axis/Practices/Messages.md before acting')
            if int(uncertain[1]):items.append(f'{uncertain[1]} Message classification(s) uncertain; inspect canonical routing and lifecycle')
        else:
            global_pending=re.search(r'^pending-count: ([0-9]+)$',text,re.M)
            if global_pending and int(global_pending[1]):items.append('Message view lacks Main classification; rebuild the cached view before treating global pending records as Main work')
    except FileNotFoundError:pass
    except (OSError,ValueError):items.append('Message view unverified; inspect canonical records before acting')
    legacy=root/'_Axis/Requests'
    if legacy.is_symlink() or (legacy.is_dir() and any(p.name!='.gitkeep' for p in legacy.iterdir())):items.append('legacy Requests held for explicit migration or upgrade; no active compatibility queue')
    # Project overlay: cheap per-turn check that the declaration and overlay file did not change since activation.
    flag=root/'_Axis/Flags/project-overlay'
    try:lines=flag.read_text().splitlines()
    except OSError:lines=[]
    if len(lines)>=4 and lines[0].strip()==o.session:
        try:
            since=flag.stat().st_mtime
            changed=any((root/n).stat().st_mtime>since for n in ('_Instructions/PROJECT.md',lines[3].strip()))
        except OSError:changed=True
        if changed:items.append('the project overlay or its declaration changed since activation: revalidate it under _Axis/Resources/Load-Project-Overlay.md (activate phase) before applying its guidance')
    # Plugins (_Axis/Practices/Plugins.md): this session's start steps, reported once when done or overdue.
    if os.path.lexists(root/'_Temp/Plugin-Starts'/f'{o.session}.json'):
        try:
            spec=importlib.util.spec_from_file_location('axis_plugins',root/'_Axis/Resources/plugins.py');pl=importlib.util.module_from_spec(spec);spec.loader.exec_module(pl)
            line=pl.report(root,o.session,mark=not (o.recover or o.check_only))
            if line:items.append(line)
        except (Exception,SystemExit):items.append("Plugin start results unreadable; ^plugins shows each Plugin's state")
# Guidance versioning: name governing files changed since this session's previous turn (never before boot), so
# version-bound sessions re-read them. A notice only; it changes no lease outcome and hashes nothing.
if role['version_bound']:
    try:
        booted_at=dt.datetime.strptime(o.session,'%Y.%m.%d.%H.%M.%S.%fZ').replace(tzinfo=dt.timezone.utc).timestamp()
        since=max(booted_at,marker_info.st_mtime);changed=[]
        names=[root/'_Axis'/n for n in ('PRINCIPLES.md','RULES.md','PRACTICES.md','GLOSSARY.md','MANIFEST.md')]+[root/'_Instructions'/n for n in ('DIRECTIVES.md','MINDSET.md','PROJECT.md','GUIDANCE.md','SETTINGS.md')]
        for folder in ('Rules','Practices','Roles'):names+=sorted((root/'_Axis'/folder).glob('*.md'))
        for n in names:
            if n.is_file() and not n.is_symlink() and n.stat().st_mtime>since:changed.append(n.relative_to(root).as_posix())
        if changed:items.append('guidance changed since your last turn ('+', '.join(changed[:4])+(f', +{len(changed)-4} more' if len(changed)>4 else '')+'): re-read it before relying on it')
    except (OSError,ValueError):pass
GRACE=600  # seconds a host-sleep grace lasts (Monitoring.md)
def grace_valid(held,now):
    """A grace record counts only while it ends after now, at most GRACE seconds after the time it records (which is not in the
    future), and starts from a time before that; booleans, NaN and infinities never count (CHK-B2 D2)."""
    num=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and abs(v)<float('inf')
    if not isinstance(held,dict) or not all(num(held.get(k)) for k in ('before','at','until')):return False
    return held['before']<held['at']<=now<held['until']<=held['at']+GRACE
def save_grace(record):
    """This session's grace record, written as save_context writes (CHK-B2 D3, D4): a missing or linked _Temp or _Temp/Context,
    a link or hard link at the grace name, or an existing temporary name refuses the write (False)."""
    return save_context(f'seat-grace-{o.session}.json',record)
def sleep_grace():
    """Monitoring.md, host sleep: after a gap between this session's turns longer than the monitor's gap rule (ten of its intervals,
    at least five minutes), quiet and silent seats wait a 10-minute grace before they are listed, as agent-monitor.py holds them.
    Returns the time to give the board as the last pass while the grace runs, else None. The grace end sits in this session's own
    file under _Temp/Context/. --check-only, --recover and --gate honour a running grace but never start or write one (CHK-B2 D1).
    Any fault in reading or writing the grace record, including a refused write, drops the grace; a faulty monitor cursor falls back to the 60-second interval and never changes a lease outcome."""
    try:
        now=time.time();interval=60
        cursor=root/'_Temp/Monitor'/f'{o.session}.json'
        if safe_file(cursor):
            try:
                value=json.loads(cursor.read_text(encoding='utf-8')[:65536])
                if isinstance(value,dict) and isinstance(value.get('interval'),int) and 0<value['interval']<=3600:interval=value['interval']
            except (OSError,ValueError):pass
        path=root/'_Temp/Context'/f'seat-grace-{o.session}.json'
        held=None
        if safe_file(path):
            try:held=json.loads(path.read_text(encoding='utf-8')[:4096])
            except (OSError,ValueError):held=None  # a malformed grace file counts as none
        if grace_valid(held,now):return float(held['before'])
        if o.check_only or o.recover or o.gate:return None  # read-only modes: no new grace, no write
        before=marker_info.st_mtime  # the renewal of the previous turn, read before this turn renewed the Marker
        if now-before<=max(10*interval,300):return None
        return before if save_grace({'before':before,'at':now,'until':now+GRACE}) else None
    except (OSError,ValueError,AttributeError,NotImplementedError):return None
def seat_items():
    """Practices/Monitoring.md: at most six items for the seats this session spawned (questions to it, then silent, past-bound,
    quiet, finishing and ended seats), and one when its monitor stopped.
    Without seats it adds one directory read and prints nothing; states come from agent-board.py's monitor()."""
    try:names=os.listdir(agents)
    except OSError:return []
    owned=re.compile(r'^spawned-by: '+re.escape(o.session)+r'[ \t]*\r?$',re.M);seats=False
    for n in names:
        if n==marker.name or not n.endswith('.md') or not STAMP.fullmatch(n[:-3]) or not safe_file(agents/n):continue
        try:
            with open(agents/n,encoding='utf-8',errors='replace') as f:seats=bool(owned.search(f.read(4096)))
        except OSError:continue
        if seats:break
    if not seats:
        own=root/'_Axis/Tracking'/f'{o.session}.md'
        try:
            with open(own,encoding='utf-8',errors='replace') as f:text=f.read(1_000_000) if safe_file(own) else ''
        except OSError:text=''
        if ' - STATUS [spawn] ' in text:
            tag=' - '+o.session+' - STATUS ['
            spawned={m[1] for m in re.finditer(r'^\S+'+re.escape(tag)+r'spawn\] ('+STAMP.pattern+r') ',text,re.M)}
            spawned-={m[1] for m in re.finditer(r'^\S+'+re.escape(tag)+r'return\] ('+STAMP.pattern+r') ',text,re.M)}
            seats=bool(spawned)
    if not seats:return []
    def show(v,n=100):
        v=' '.join(''.join(c if c.isprintable() else ' ' for c in str(v or '')).split());return v if len(v)<=n else v[:n-3]+'...'
    try:
        helper=root/'_Axis/Resources/agent-board.py'
        if not safe_file(helper):raise ValueError('unsafe board')
        spec=importlib.util.spec_from_file_location('axis_turn_board',helper);board=importlib.util.module_from_spec(spec);spec.loader.exec_module(board)
        r=board.monitor(root,spawner=o.session,last_pass=sleep_grace())
    except (Exception,SystemExit):return ["your seats' states are unavailable: read their Markers and Tracking files under _Axis/Practices/Monitoring.md"]
    words={o.session.lower(),'any',str(role.get('reference_word') or role['name']).lower()}
    seat=lambda d:f"seat {show(d.get('label') or '-',40)} ({d.get('id')})"
    listed=set();delegates=[d for d in r.get('delegates') or [] if isinstance(d,dict)];by={d.get('id'):d for d in delegates}
    # The spawner's own open status question to a seat: a quiet seat that has one is not asked again.
    asked={}
    for a in r.get('open_asks') or []:
        if isinstance(a,dict) and a.get('from')==o.session and str(a.get('text','')).lower().startswith('status') and isinstance(a.get('age_minutes'),int):
            asked[a.get('to')]=min(asked.get(a.get('to'),a['age_minutes']),a['age_minutes'])
    def quiet(d):
        if d.get('id') in asked:return f"{seat(d)} is quiet ({show(d.get('evidence'),80)}) - status asked {asked[d.get('id')]} minutes ago; wait for its REPLY (silent after 15 minutes without one)"
        return f"{seat(d)} is quiet ({show(d.get('evidence'),80)}) - ask for status: ASK [to:{d.get('id')}] status: what are you doing, what is next, when will you next write?"
    out=[f"question from {seat(by[a['from']]) if a.get('from') in by else show(a.get('from'))}, {a.get('age_minutes','?')} minutes old: \"{show(a.get('text'))}\" - answer once with REPLY [re:{a.get('time')} {a.get('from')}]"
         for a in r.get('open_asks') or [] if isinstance(a,dict) and a.get('from')!=o.session and str(a.get('to','')).strip().lower() in words]
    for test,say in ((lambda d:d.get('state')=='silent',lambda d:f"{seat(d)} is silent: your status request is unanswered - follow the stop steps of _Axis/Practices/Monitoring.md"),
                     (lambda d:'past-bound' in (d.get('flags') or []),lambda d:f"{seat(d)} is past its bound - ask it to stop and return what it has (_Axis/Practices/Monitoring.md)"),
                     (lambda d:d.get('state')=='quiet',quiet),
                     (lambda d:d.get('state')=='finishing',lambda d:f"{seat(d)} wrote DONE - accept its return from disk, then write STATUS [return] {d.get('id')} accepted or rejected; once you no longer need it, close it on the host and write STATUS [ended] {d.get('id')} closed"),
                     (lambda d:d.get('state')=='waiting' and 'interim DONE' in (d.get('evidence') or ''),lambda d:f"{seat(d)} returned interim - start what it names, then close it (_Axis/Practices/Monitoring.md)"),
                     (lambda d:d.get('state')=='ended',lambda d:f"{seat(d)} ended without DONE - salvage its work (_Axis/Practices/Monitoring.md), or record the missing DONE when its return is in hand")):
        for d in delegates:
            if d.get('id') not in listed and test(d):listed.add(d.get('id'));out.append(say(d))
    if len(out)>6:out=out[:5]+[f'{len(out)-5} more seat items: ^track shows them all']
    cursor=root/'_Temp/Monitor'/f'{o.session}.json'
    if os.path.lexists(cursor) and safe_file(cursor):
        last,interval=None,60
        try:
            last=cursor.stat().st_mtime;value=json.loads(cursor.read_text(encoding='utf-8')[:65536])
            if isinstance(value.get('last_pass'),(int,float)):last=float(value['last_pass'])
            if isinstance(value.get('interval'),int) and 0<value['interval']<=3600:interval=value['interval']
        except (OSError,ValueError,AttributeError):pass
        gap=time.time()-last if last is not None else 0
        if last is not None and gap>3*interval:
            out.append('the monitor made no pass for '+(f'{int(gap//60)} minutes' if gap>=60 else f'{int(gap)} seconds')+f'; restart it in the background if you rely on it: python3 _Axis/Resources/agent-monitor.py --root . --spawner {o.session}')
    return out
items+=seat_items()
def digest(path):
    try:return (path.stat().st_size,hashlib.sha256(path.read_bytes()).hexdigest()[:8]) if safe_file(path) else None
    except OSError:return None
def recovery_files():
    # The role row's recovery set as project paths for the context check; '@state' is pointers, not files.
    files=[]
    for x in role['recovery'] or ():
        if x=='@core':files.append('_Axis/Resources/Starting-Context.md')
        elif x=='@role':files.append('_Axis/Roles/'+role['file']+'.md')
        elif x=='@overlay':
            try:lines=(root/'_Axis/Flags/project-overlay').read_text().splitlines() if safe_file(root/'_Axis/Flags/project-overlay') else []
            except OSError:lines=[]
            if len(lines)>=4 and lines[0].strip()==o.session:files.append(lines[3].strip())
        elif x!='@state':files.append(x)
    return files
def context_check():
    # The optional content check (3.17 ships it off); a fault in it never changes a lease outcome.
    try:
        helper=root/'_Axis/Resources/context-check.py'
        if not safe_file(helper):return None
        spec=importlib.util.spec_from_file_location('axis_context_check',helper);cc=importlib.util.module_from_spec(spec);spec.loader.exec_module(cc);return cc
    except (Exception,SystemExit):return None
def bind_host():
    # 3.17: map this host session to its Axis Session ID for the optional compaction hooks (outside startup, N9); silent.
    try:
        helper=root/'_Axis/Resources/host-context.py'
        if not safe_file(helper):return
        spec=importlib.util.spec_from_file_location('axis_host_context',helper);hc=importlib.util.module_from_spec(spec);spec.loader.exec_module(hc)
        values=[v for v in (os.environ.get(x,'').strip() for x in hc.HOST_SESSION.values()) if v]
        current=hc.bound(root,values[0]) if len(values)==1 else None
        # A declared role never moves its host session's binding off another live session (RCHK): bind when unbound,
        # or when the bound session's Marker is gone, tombstoned or past its lease hour, and never onto a session another
        # host session is bound to. Main's binding is boot.py's and follows it.
        # RCHK2: a bound session whose Marker is past its lease hour is released too (a fresh start in the same host session
        # after a displaced one), and a declared role never takes a session another host session is bound to.
        def stale(sid):
            try:return time.time()-(agents/f'{sid}.md').stat().st_mtime>=3600
            except OSError:return True
        def elsewhere(sid):
            folder=hc.context_dir(root,'bindings')
            try:return folder is not None and any(p.name!=hc.digest(values[0]) and (hc.small(p,64) or '').strip()==sid for p in folder.iterdir() if not p.name.startswith('.'))
            except OSError:return True
        if len(values)==1 and current!=o.session and (role['name']=='Main' or ((current is None or hc.identity(root,current) is None or stale(current)) and not elsewhere(o.session))):hc.bind(root,o.session)
    except (Exception,SystemExit):pass
def recover(exit=True):
    # 3.17: the exact recovery set from the role row, then pointers to current state; read-only and at most 2,000 bytes.
    out=['RECOVER: re-read in full before answering; Practices and Commands read before this point count as unread.'];total=0
    for x in role['recovery'] or ():
        if x=='@state':continue
        if x=='@overlay':
            flag=root/'_Axis/Flags/project-overlay'
            try:lines=flag.read_text().splitlines() if safe_file(flag) else []
            except OSError:lines=[]
            if len(lines)>=4 and lines[0].strip()==o.session:out.append(f'- overlay: revalidate under _Axis/Resources/Load-Project-Overlay.md (activate), then read {lines[3].strip()}')
            continue
        name={'@core':'_Axis/Resources/Starting-Context.md','@role':'_Axis/Roles/'+role['file']+'.md'}.get(x,x)
        path=name.split(' > ')[0];d=digest(root/path)
        if d:total+=d[0]
        note=' via _Axis/Resources/Load-Starting-Context.md' if x=='@core' else ''
        out.append(f'- {name}{note} ({d[0]} bytes, sha256 {d[1]})' if d else f'- {name}: unavailable; say so and continue read-only')
    if '@state' in (role['recovery'] or ()):
        state=[]
        try:
            own=root/'_Axis/Tracking'/f'{o.session}.md'
            mine=[l for l in own.read_text().splitlines() if ' - INTENT [' in l or ' - STATUS [' in l] if safe_file(own) else []
            if mine:state.append('your last: '+mine[-1].split(' - ',2)[2][:160])
        except OSError:pass
        if role['exclusive'] or role['name'] in ('Auxiliary','Assistant'):
            try:
                logs=sorted(p for p in (root/'_Axis/Logs').glob('*Z.md') if safe_file(p))[-3:]
                state+=['Log '+p.stem+': '+(p.read_text(errors='replace').splitlines() or [''])[0][:80] for p in reversed(logs)]
            except OSError:pass
        if role['exclusive']:
            try:
                tasks=(root/'_Instructions/TASKS.md').read_text() if safe_file(root/'_Instructions/TASKS.md') else ''
                found=re.findall(r'^status: (Active|Blocked)\ncreated: (\S+)',tasks,re.M)
                active=[c for s,c in found if s=='Active'];state.append('Tasks Active: '+(', '.join(active[:8])+(f' (+{len(active)-8} more)' if len(active)>8 else '') if active else 'none')+f'; Blocked: {sum(1 for s,c in found if s=="Blocked")}')
                fus=[p for p in (root/'_Axis/Followups').glob('*Z.md') if safe_file(p) and 'resolved: N/A' in p.read_text()]
                snaps=sorted(p.stem for p in (root/'_Axis/Snapshots').glob('*Z.md'))
                state.append(f'open Follow-Ups: {len(fus)}; newest Snapshot: '+(snaps[-1] if snaps else 'none'))
            except OSError:pass
            try:
                settings=(root/'_Instructions/SETTINGS.md').read_text()
                pairs=[(k,re.search(r'^### '+re.escape(k)+r'\n(?:(?!\n### ).)*?\*\*Value:\*\* ([^\n]+)',settings,re.M|re.S)) for k in ('Permissions','Tracking','Working Language','Context Management','Budget','Fault Tolerance')]
                state.append('Settings: '+'; '.join(f'{k} {m[1]}' for k,m in pairs if m))
            except OSError:pass
        out.append('State: '+' | '.join(state) if state else 'State: no own records found')
        out.append('Keep every User hold or limit a summary mentions; never take approval for a User-only action from a summary alone.')
    if total>65536:out.append(f'This set is {total//1024} KB; if reloads repeat, save and recommend a fresh session.')
    if exit:out+=['Handle before answering: '+x for x in items]
    keep,size=[],0
    for n,x in enumerate(out):
        if size+len(x)+1>1950:keep.append(f'(+{len(out)-n} more lines; run turn.py without --recover for every item)');break
        keep.append(x);size+=len(x)+1
    print('\n'.join(keep))
    if exit:sys.exit(0)
if o.check_only:
    print('OK: lease validated; not renewed.')
    if role['reply_frame']:print('SID_'+o.session)
    if age>=3600:print(f'Idle: {int(age//60)} minutes; this check did not renew the lease.')
    for x in items:print('Handle before answering: '+x)
    sys.exit(0)
if o.recover:recover()
if o.prove or o.reloaded:
    cc=context_check()
    if cc is None:print('CHECK REFUSED: context check unavailable; re-read your recovery set before relying on Axis guidance.');sys.exit(2)
    try:r=cc.prove(root,o.session,o.prove[0],o.prove[1],recovery_files(),role=role['name']) if o.prove else cc.reloaded(root,o.session,recovery_files(),role=role['name'])
    except (Exception,SystemExit):print('CHECK REFUSED: context check unavailable; re-read your recovery set before relying on Axis guidance.');sys.exit(2)
    for x in r.get('lines',[]):print(x)
    if r.get('code')==10:recover(exit=False)
    for x in r.get('tail',[]):print(x)
    sys.exit(r.get('code',0))
print('OK: lease renewed.')
if frame_role:
    print(('Session (internal): '+o.session) if o.transport=='whatsapp' else identity_lines()+'\n')
if role['created_by'] in ('helper','claim'):
    # Compaction recovery for Main and each declared role: the role file it serves under, pinned by checksum.
    guide=root/'_Axis/Roles'/(role['file']+'.md')
    try:pin=hashlib.sha256(guide.read_bytes()).hexdigest()[:16] if safe_file(guide) else 'unavailable'
    except OSError:pin='unavailable'
    print(f"Role: {role['title']}; you serve under _Axis/Roles/{role['file']}.md (sha256 {pin}); after compaction, reload what turn.py --recover lists.")
    bind_host()
    cc=context_check()
    if cc is not None and role['recovery']:
        try:
            r=cc.status(root,o.session,recovery_files(),role=role['name'],gate=o.gate)
            for x in r.get('lines',[]):print(x)
            if r.get('action')=='reload':recover(exit=False)
            for x in r.get('tail',[]):print(x)
        except (Exception,SystemExit):print('Handle before answering: context check unavailable; re-read your recovery set before relying on Axis guidance.')
for x in items:print('Handle before answering: '+x)
# Daily brief (Practices > Status > Daily brief): its own line, only for the roles that give it; nothing without status.py.
if role['name'] in ('Main','Auxiliary','Assistant') and not o.gate:
    try:
        spec=importlib.util.spec_from_file_location('axis_status_brief',Path(__file__).with_name('status.py'));brief=importlib.util.module_from_spec(spec);spec.loader.exec_module(brief)
        for x in brief.due_lines(root,o.session):print(x)
    except Exception:pass
if frame_role:
    print('Reply frame: progress messages have no frame. A ping with nothing new is one line beginning "* ". Substantive reports are logged first. Preserve exact-output and mandatory notices.')
    print('Before returning: check the question AND standing assignment against the applicable order and evidence. Respect stops and limits. Continue useful authorized steps inline, including independent work. Verify who will act and how they will report back before detaching. Disclose any forced manual restart.')
    if o.transport=='whatsapp':
        print('WhatsApp: answer, question or important notice first. Include next steps and any required reading in the body. No visible ID, banner, path or status. After one blank line end with only:')
        print(identity_lines())
    else:
        heading="What's Next" if o.transport=='plain' else "### What's Next"
        print('Use the opening above, one blank line, then the answer. Immediately above the final state write '+heading+
              ' with the required owner action or verified outcome, who acts, why and how. Link required reading. One blank line before the state alone:')
        print(f'{frame_status("STOPPED")} only after retirement and verified cleanup\n'
              f'{frame_status("BLOCKED")} for a pause, limit or no safe route\n'
              f'{frame_status("ASKING")} only for a specific required owner action\n'
              f'{frame_status("WORKING")} for live work with a verified return\n'
              f'{frame_status("WAITING")} only for a named external event with verified watcher and return\n'
              f'{frame_status("READY")} only when all applicable outcomes are verified')
