#!/usr/bin/env python3
"""Local startup records and record creation. Ordinary admission requires POSIX file operations.

The Agent owns eligibility, instruction loading, update permission and presentation.
This helper owns only the documented mechanical record operations on one root.
Any Index-Detail record, under the caller's own live Marker (body on stdin or --body-file):
  python3 _Axis/Resources/startup-state.py --root . record --session {Session ID} --family Logs
Clear an abandoned, unpublished start at the user's request:
  python3 _Axis/Resources/startup-state.py --root . clear-start --session {held Main's Session ID}
Stop a seat this session spawned (its Marker's `spawned-by:` names the caller):
  python3 _Axis/Resources/startup-state.py --root . stop --session {Session ID} --target {seat} --reason TEXT
On record, memo, track and stop, Main adds `--key-file _Axis/Secrets/session-keys/{Main's Session ID}.key` (checked as a
path only; the file is never created or read) and a seat whose Marker has `key-sha256:` adds `--key {its seat key}`;
otherwise the call is refused `caller_unproven`.
"""
from __future__ import annotations
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import time
import unicodedata
try:
    import fcntl
except ImportError:
    fcntl = None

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
# Session Markers other than the lease holder's, and the Agents records another session may create for a spawn.
SHARED_PREFIXES = tuple(r['subject'] for r in ROLE_TABLE if r['cls'] == 'session' and not r['exclusive'])
SPAWNED_PREFIXES = tuple(r['subject'] for r in ROLE_TABLE if r['cls'] == 'session' and r['created_by'] == 'spawner')
SPAWNED_FAMILIES = {p + r['name']: tuple(f.split('/')[1] for f, new in (r.get('write_scope') or ()) if new and f.startswith('_Axis/'))
                    for p in SPAWNED_PREFIXES for r in ROLE_TABLE if r['cls'] == 'delegated'}
# 3.16 declared session roles: rows whose session file a helper writes (or that write nothing) and the surface table.
DECLARABLE = {r['name']: r for r in ROLE_TABLE if r['cls'] == 'session' and r['created_by'] in ('helper', 'none')}
SURFACES = '_Axis/SURFACES.md'
SURFACE_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}')
FOLDER_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9 ._-]{0,127}')
# surfaces.py beside this helper is the surface table's parser. Admission never runs it: the reader below repeats the
# parts admission uses (the schema marker and the schema-2 table) and refuses unless that file is the parser it was
# checked against (test-surface-reader.py), by size and SHA-256. A host binding takes that file's BINDING_PREFIX.
SURFACE_PARSER = (26291, 'b4383b73f1cf7a3292ba337bf20d50781f9a75608a18c314e5fd6de23512ca71')
# That parser's frozen Unicode 16 sets: the code points a table line may not hold, and White_Space.
UNSAFE_TEXT = ((0x0,0x1F),(0x7F,0x9F),(0xAD,0xAD),(0x600,0x605),(0x61C,0x61C),(0x6DD,0x6DD),(0x70F,0x70F),(0x890,0x891),(0x8E2,0x8E2),
    (0x180E,0x180E),(0x200B,0x200F),(0x202A,0x202E),(0x2060,0x2064),(0x2066,0x206F),(0xD800,0xDFFF),(0xFEFF,0xFEFF),(0xFFF9,0xFFFB),
    (0x110BD,0x110BD),(0x110CD,0x110CD),(0x13430,0x1343F),(0x1BCA0,0x1BCA3),(0x1D173,0x1D17A),(0xE0001,0xE0001),(0xE0020,0xE007F))
WHITE_SPACE = ((0x9,0xD),(0x20,0x20),(0x85,0x85),(0xA0,0xA0),(0x1680,0x1680),(0x2000,0x200A),(0x2028,0x2029),(0x202F,0x202F),(0x205F,0x205F),(0x3000,0x3000))
_SURFACE_PARSER = []

def sha256_hex(data):
    """SHA-256 (FIPS 180-4) of DATA, for the parser identity; this helper's import contract has no hashlib."""
    M=0xffffffff;primes=[p for p in range(2,312) if all(p%d for d in range(2,int(p**0.5)+1))]
    def root(n,k):
        x=int(round(n**(1.0/k)))
        while x**k>n:x-=1
        while (x+1)**k<=n:x+=1
        return x
    # The constants: the first 32 fraction bits of the cube roots of the first 64 primes and the square roots of the first 8.
    K=[root(p<<96,3)&M for p in primes];h=[root(p<<64,2)&M for p in primes[:8]]
    n=len(data);data=bytes(data)+b'\x80'+b'\0'*((55-n)%64)+(8*n).to_bytes(8,'big')
    for i in range(0,len(data),64):
        w=[int.from_bytes(data[j:j+4],'big') for j in range(i,i+64,4)]
        for t in range(16,64):
            x,y=w[t-15],w[t-2]
            w.append((w[t-16]+(((x>>7|x<<25)^(x>>18|x<<14)^x>>3)&M)+w[t-7]+(((y>>17|y<<15)^(y>>19|y<<13)^y>>10)&M))&M)
        a,b,c,d,e,f,g,z=h
        for t in range(64):
            t1=(z+(((e>>6|e<<26)^(e>>11|e<<21)^(e>>25|e<<7))&M)+((e&f)^(~e&g))+K[t]+w[t])&M
            t2=((((a>>2|a<<30)^(a>>13|a<<19)^(a>>22|a<<10))&M)+((a&b)^(a&c)^(b&c)))&M
            a,b,c,d,e,f,g,z=(t1+t2)&M,a,b,c,(d+t1)&M,e,f,g
        h=[(x+y)&M for x,y in zip(h,(a,b,c,d,e,f,g,z))]
    return ''.join('%08x'%x for x in h)

def surface_parser():
    """The host-binding prefix of surfaces.py beside this helper, once its bytes are the pinned parser's (read, never run)."""
    if not _SURFACE_PARSER:
        try:
            # Opened without waiting and read only as a regular file: a FIFO, device or directory there refuses at once.
            fd=os.open(Path(os.path.abspath(__file__)).with_name('surfaces.py'),os.O_RDONLY|getattr(os,'O_NONBLOCK',0)|getattr(os,'O_NOCTTY',0));data=b''
            try:
                if stat.S_ISREG(os.fstat(fd).st_mode):
                    with open(fd,'rb',closefd=False) as handle:data=handle.read(SURFACE_PARSER[0]+1)
            finally:os.close(fd)
        except OSError:data=b''
        found=re.findall(rb'^BINDING_PREFIX = "([a-z0-9:]+)"$',data,re.M)
        need(len(data)==SURFACE_PARSER[0] and sha256_hex(data)==SURFACE_PARSER[1] and len(found)==1,'surface_parser',SURFACES)
        _SURFACE_PARSER.append(found[0].decode())
    return _SURFACE_PARSER[0]

def _among(c, ranges):return any(a<=ord(c)<=b for a,b in ranges)

def _trim(value):
    """VALUE without leading and trailing White_Space (the parser's frozen set, not the runtime's)."""
    start,end=0,len(value)
    while start<end and _among(value[start],WHITE_SPACE):start+=1
    while end>start and _among(value[end-1],WHITE_SPACE):end-=1
    return value[start:end]

def surface_schema(text):
    """1 or 2: the table's `surface-schema:` marker; no marker is 1. A blank, unknown, misspelled, repeated, hidden or
    late marker refuses and never reads as 1. The label inside ordinary prose is not a marker."""
    need(len(text)<=65536,'surface_table_limit',SURFACES)
    try:size=len(text.encode('utf-8'))
    except UnicodeEncodeError:raise Fault('unsafe_unicode',SURFACES) from None
    need(size<=65536,'surface_table_limit',SURFACES)
    label='surface-schema';breaks='\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029'
    # The label is sought with unsafe characters and LS/PS out of view, at its original offsets; LF stays a boundary.
    visible=[(i,c) for i,c in enumerate(text) if c=='\n' or not (_among(c,UNSAFE_TEXT) or c in '\u2028\u2029')]
    for match in re.finditer(label,''.join(c for _,c in visible),re.I|re.A):
        start=prefix=visible[match.start()][0]
        while prefix and text[prefix-1] not in breaks and (text[prefix-1].isspace() or _among(text[prefix-1],UNSAFE_TEXT)):prefix-=1
        if prefix and text[prefix-1] not in breaks:continue
        need(not text[prefix:start].strip() and text[start:start+len(label)].lower()==label,'surface_schema_invalid',SURFACES)
    lines=text.splitlines();table=next((i for i,line in enumerate(lines) if line.lstrip().startswith('|')),None)
    markers=[(i,line.strip()) for i,line in enumerate(lines) if line.lstrip().lower().startswith(label)]
    if not markers:return 1
    need(len(markers)==1,'surface_schema_duplicate',SURFACES)
    match=re.fullmatch(r'surface-schema: ([12])',markers[0][1])
    need(match is not None,'surface_schema_invalid',SURFACES)
    need(table is None or markers[0][0]<table,'surface_schema_position',SURFACES)
    return int(match.group(1))

def strict_table(text, prefix):
    """A schema-2 table's rows as (surface, role name, read scope, host binding), the scope 'project' or a tuple of folders.
    The table is one block of pipe lines (LF or CRLF) under the four-column header; prose may surround it and any later
    pipe line refuses. A host binding is `manual` or PREFIX and 64 lowercase hex digits."""
    lines=[];ended=False;raw=text.split('\n')
    for index,line in enumerate(raw):
        if index<len(raw)-1 and line.endswith('\r'):line=line[:-1]
        if '|' not in line:
            ended=ended or bool(lines);continue
        need(not ended,'surface_table_invalid',SURFACES)
        # A line of a table within 65536 bytes is within the parser's line limit.
        need(not any(_among(c,UNSAFE_TEXT) for c in line),'unsafe_unicode',SURFACES)
        need('\u2028' not in line and '\u2029' not in line,'surface_table_invalid',SURFACES)
        clean=_trim(line)
        need(line.startswith('|') and clean.endswith('|'),'surface_table_invalid',SURFACES)
        cells=[_trim(part) for part in clean[1:-1].split('|')]
        need(len(cells)==4,'surface_table_invalid',SURFACES);lines.append(cells)
    need(len(lines)>=2 and lines[0]==['Surface','Role','Read scope','Host binding'] and all(re.fullmatch(r':?-{3,}:?',c) for c in lines[1]),'surface_table_invalid',SURFACES)
    need(len(lines)-2<=256,'surface_row_limit',SURFACES)
    def cell(value):
        # One inline-code wrapping is syntax; the value inside stays exact.
        if value.startswith('`') or value.endswith('`'):
            need(len(value)>=2 and value[0]==value[-1]=='`' and '`' not in value[1:-1],'surface_table_invalid',SURFACES);return value[1:-1]
        need('`' not in value,'surface_table_invalid',SURFACES);return value
    rows=[];names=set();bindings=set()
    for raw_name,raw_role,raw_scope,raw_binding in lines[2:]:
        name,role,binding=cell(raw_name),cell(raw_role),cell(raw_binding)
        # A role is its name or title, any case, without White_Space; the ledger's retired names map to their successors.
        key=alias(''.join(c for c in role if not _among(c,WHITE_SPACE)).lower())
        row=role_keyed(key)
        need(SURFACE_NAME.fullmatch(name) is not None and name not in names,'surface_table_invalid',SURFACES)
        need(row is not None and (row['name'] in DECLARABLE or row['name']=='Main'),'surface_table_invalid',SURFACES)
        if raw_scope=='project':
            need(row['serves']=='User','surface_scope_required',SURFACES);scope='project'
        else:
            parts=raw_scope.split(',');need(1<=len(parts)<=64,'surface_scope_limit',SURFACES);scope=[]
            for part in parts:
                folder=cell(_trim(part));folder=folder[:-1] if folder.endswith('/') else folder
                need(folder==_trim(folder) and FOLDER_NAME.fullmatch(folder) is not None,'surface_table_invalid',SURFACES)
                need(folder not in scope,'surface_scope_duplicate',SURFACES);scope.append(folder)
            scope=tuple(scope)
        need(binding=='manual' or re.fullmatch(re.escape(prefix)+'[0-9a-f]{64}',binding) is not None,'surface_binding_invalid',SURFACES)
        need(row['name']!='Main' or binding!='manual','main_binding_required',SURFACES)
        if binding!='manual':
            need(binding not in bindings,'surface_binding_duplicate',SURFACES);bindings.add(binding)
        rows.append((name,profile(row,scope)['name'],scope,binding));names.add(name)
    return rows

def alias(key):
    """A role key (lower case, no spaces) with the ledger's retired names read as the rows that succeed them."""
    return ROLE_LEDGER['role_aliases'].get(key, key).lower()

def profile(row, scope):
    """3.26: the row a channel's table row admits. A row with folders is a shared channel: an Assistant there is its
    shared-channel profile (the row served by the same role file). A row giving the whole project keeps its row."""
    if row is None or scope is None or scope == 'project': return row
    return next((r for r in ROLE_TABLE if r['cls'] == 'session' and r['file'] == row['name'] and r is not row), row)

def role_keyed(key):
    """The session row whose name or title (lower case, no spaces) is KEY; a shared-channel profile answers to its name
    (the older Group Agent) only, as the pinned surfaces.py reads it."""
    return next((r for r in ROLE_TABLE if r['cls'] == 'session' and (key == r['name'].lower() or r['file'] == r['name'] and key == r['title'].replace(' ', '').lower())), None)

def role_named(value):
    """The session row a declaration or AXIS_ROLE names (name or title, any case; the ledger's retired names map to their successors), else None."""
    return role_keyed(alias(re.sub(r'\s+', '', str(value or '')).lower()))

def role_of_subject(first):
    for r in ROLE_TABLE:
        if r['cls'] == 'session' and ((first == r['subject']) if r['match'] == 'exact' else first.startswith(r['subject'])):return r
    return None

def declared_role():
    """The role the launcher declared for this process (AXIS_ROLE), or None when undeclared."""
    value = os.environ.get('AXIS_ROLE', '').strip()
    if not value:return None
    row = role_named(value)
    if row is None:raise Fault('declared_role_unknown', 'AXIS_ROLE')
    return row

ID = re.compile(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z')
# Caller identity (3.35, owner's decisions 2 and 3): a mistake-catcher, not a proof against a deliberate helper; every
# agent on a computer runs as the same user in the same folder. Main's command-line calls of track, stop, record and memo
# name Main's key file by its path; the program checks the argument only and never creates, reads or lists the file.
# A seat whose Marker carries `key-sha256:` passes `--key` with the key its spawner put in its prompt.
MAIN_KEY_FILE = '_Axis/Secrets/session-keys/{}.key'
SEAT_KEY = re.compile(r'axk1-[0-9a-f]{32}')
SEAT_KEY_LINE = 'key-sha256: '

def caller_proof(root, sid, marker_text, key=None, key_file=None):
    """None when a command-line caller naming SID proves it, else which proof is missing ('main-key-file' or 'seat-key').
    For Main, KEY_FILE names exactly this project's MAIN_KEY_FILE for SID (relative to ROOT, or that absolute path). A
    spawned seat whose Marker has `key-sha256:` lines: exactly one, and KEY's SHA-256 equals it. Any other Marker (an
    unkeyed seat, an Auxiliary, an Assistant) needs no proof, as before."""
    lines = marker_text.splitlines()
    if lines[:1] == ['Main: session']:
        if not isinstance(key_file, str) or not key_file or '\0' in key_file:return 'main-key-file'
        want = os.path.normpath(os.path.abspath(os.path.join(root, MAIN_KEY_FILE.format(sid))))
        named = os.path.normpath(os.path.abspath(key_file if os.path.isabs(key_file) else os.path.join(root, key_file)))
        return None if named == want else 'main-key-file'
    if not marker_text.startswith(SPAWNED_PREFIXES):return None
    anchors = [line[len(SEAT_KEY_LINE):].strip() for line in lines if line.startswith(SEAT_KEY_LINE.rstrip())]
    if not anchors:return None
    if len(anchors) != 1 or not re.fullmatch(r'[0-9a-f]{64}', anchors[0]):return 'seat-key'
    if not isinstance(key, str) or not SEAT_KEY.fullmatch(key):return 'seat-key'
    return None if secrets.compare_digest(sha256_hex(key.encode('ascii')), anchors[0]) else 'seat-key'

FAMILIES = ('Agents','Audit','CX','Followups','Ideas','Logs','Notes','Reminders','Reviews','Snapshots','Status','Supervision','Tasks','Teams','Messages','Jobs','Schedules')
# Reviews/ holds reports written by 2.01 to 2.07 on projects updated from 2.00; Status/ is the pre-2.01 name it replaces.
OPTIONAL_FAMILIES = ('Reviews','Status','Teams','Messages','Jobs','Schedules')
# The inspected indexes: (family, index file, prefix of its links to the records under _Axis/).
INDEXES = (('Tasks','_Instructions/TASKS.md','../_Axis/'),('Snapshots','_Axis/SNAPSHOTS.md',''))
CAPS = ('model','host-spawn','host-parallel','host-shell','host-local-llm','host-cloud-sync','host-storage')
REFUSED = 8
UNKNOWN_EFFORT = 'Effort: unknown - not reported by host'
INTERACTIVE_ONLY = 'Only a person at an interactive start can replace the idle Main.'
BLOCK_REASONS = ('effort-low', 'merge-held')
ACTIVITY_TIMESTAMP = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{9}Z')


def version_key(value):
    """'3.35' -> (3, 35); anything that is not dot-separated digits, or too long to read, -> None (never compared)."""
    if not re.fullmatch(r'\d{1,9}(?:\.\d{1,9}){0,7}', value or ''):
        return None
    return tuple(int(part) for part in value.split('.'))


EFFORT_SCALE = ('none', 'minimal', 'low', 'medium', 'high', 'xhigh', 'max')
_SCALE = []


def _effort_scale():
    """The effort table Effort-Scale.md beside this file, read with the same rules as host-effort.py read_scale() (the
    sealed import rule keeps this helper from loading another program): {'floor', 'values'}, or None when it is
    missing or malformed, and then the 3.34 names decide. test-host-effort.py checks that both readers agree."""
    if not _SCALE:
        _SCALE.append(None)
        try:
            text = Path(__file__).with_name('Effort-Scale.md').read_text(encoding='utf-8')
            floors = re.findall(r'(?m)^Floor: *([a-z]+) *$', text)
            values, state = {}, 'before'
            if len(floors) != 1 or floors[0] not in EFFORT_SCALE:
                return None
            for line in text.splitlines():
                cells = [c.strip() for c in line.strip()[1:-1].split('|')] if line.strip().startswith('|') else None
                if state == 'before':
                    if cells and cells[:2] == ['Value', 'Axis level']:
                        state = 'separator'
                    continue
                if state == 'separator':
                    if not cells or not all(re.fullmatch(r':?-{3,}:?', c) for c in cells):
                        return None
                    state = 'rows'
                    continue
                if cells is None:
                    break
                value = re.fullmatch(r'`([^`]+)`', cells[0]) if len(cells) == 4 else None
                level = cells[1].lower() if value else ''
                if not value or level not in EFFORT_SCALE + ('unknown',):
                    return None
                key = re.sub(r'[\s_-]+', '', value.group(1)).lower()
                if not key or key in values:
                    return None
                values[key] = None if level == 'unknown' else level
            if state != 'rows' or any(values.get(level) != level for level in EFFORT_SCALE):
                return None
            _SCALE[0] = {'floor': floors[0], 'values': values}
        except (OSError, UnicodeError):
            return None
    return _SCALE[0]


def effort_class(value):
    """'below' the floor, 'eligible' at or above it, or 'unknown', by the effort table; the 3.34 names without it."""
    scale = _effort_scale()
    if scale is None:
        return fixed_effort_class(value)
    if not isinstance(value, str) or not value.strip():
        return 'unknown'
    level = scale['values'].get(re.sub(r'[\s_-]+', '', value).lower())
    if level is None:
        return 'unknown'
    return 'below' if EFFORT_SCALE.index(level) < EFFORT_SCALE.index(scale['floor']) else 'eligible'


def fixed_effort_class(value):
    """The 3.34 names, used when the effort table cannot be read; boot.py keeps the spelling of a report they place."""
    value = (value or '').strip().lower()
    if value in ('none', 'minimal', 'off', 'fast', 'low'):
        return 'below'
    if value in ('medium', 'standard', 'default', 'high', 'xhigh', 'max'):
        return 'eligible'
    return 'unknown'


def deciding_effort(values):
    """Use the first report in the lowest class. The environment supplies an omitted option."""
    if not values:
        return os.environ.get('AXIS_EFFORT')
    rank = {'below': 0, 'unknown': 1, 'eligible': 2}
    return min(values, key=lambda value: rank[effort_class(value)])


def small_model(model):
    return re.search(r'(?:^|[\W_])(?:haiku|mini|nano|flash-lite|small|tiny)(?=$|[\W_])',
                     (model or '').casefold()) is not None


def declaration(*values):
    """A non-Main declaration from either source prevails, including an unknown role."""
    for value in values:
        if value and value.strip():
            row = role_named(value)
            if row is None or not row['exclusive']:
                return row['name'] if row else value.strip()
    return 'Main'


def activity_time(ns):
    second, fraction = divmod(ns, 10**9)
    utc = dt.datetime.fromtimestamp(second, dt.timezone.utc)
    return utc.strftime('%Y-%m-%dT%H:%M:%S.') + f'{fraction:09d}Z'


def takeover_answers(pairs):
    """An omitted observation is never consent. Reject ambiguous or malformed arguments."""
    answers = {}
    for pair in pairs:
        if isinstance(pair, str):  # The earlier Python API took a sequence of session IDs.
            pair = [pair]
        need(1 <= len(pair) <= 2, 'arguments')
        sid = pair[0]
        parse_stamp(sid)
        observed = pair[1] if len(pair) == 2 else None
        if sid in answers and answers[sid] != observed:
            answers[sid] = None
        else:
            answers[sid] = observed
    return answers


def without_answers(argv):
    """Remove old consent when printing a fresh question. Preserve all other option words."""
    kept = []
    in_answer = False
    for word in argv:
        if word.startswith('--'):
            in_answer = '--take-over'.startswith(word.split('=', 1)[0])
        if not in_answer:
            kept.append(word)
    return kept


def live_notice(main):
    minutes = int(main.get('idle_seconds', main.get('age_seconds', 0))) // 60
    renewed = "The Main was active again since the question. " if main.get('active_since_question') else ""
    return (f"A Main appears to be active on {main['host']} (last active {minutes} minutes ago). "
            f"{renewed}This window joins as Auxiliary; to end that Main and make this window Main, type ^retire.")


def takeover_question(main):
    minutes = main['idle_seconds'] // 60
    hours, remainder = divmod(minutes, 60)
    idle = f"{hours} hour" + ('' if hours == 1 else 's')
    if remainder:
        idle += f" {remainder} minute" + ('' if remainder == 1 else 's')
    task = 'last task: ' + main['task'] if main['task'] else 'no open task found'
    return (f"A Main on {main['host'] or 'an unknown host'} has been idle {idle} ({task}). "
            'Reply "take over" to make this window Main, or "Auxiliary" to join beside it and leave it alone. '
            f"Last active at {main['last_active']}.")


OWNER_LIMIT = 65536
OWNER_KEYS = {'schema','kind','token','session','host','phase','starting_log','started_log'}

def replace_shared(src, dst, before_replace=None):
    """os.replace with a bounded retry. On shared network folders (SMB) a rename can fail briefly with EBUSY or
    EACCES while another computer reads the target (SMB lab, 2026-10-04: worst wait 1.05 s)."""
    import errno as _errno, time as _time
    deadline=_time.monotonic()+10
    while True:
        if before_replace is not None:before_replace()
        try:os.replace(src,dst);return
        except OSError as e:
            if e.errno not in (_errno.EBUSY,_errno.EACCES) or _time.monotonic()>deadline:raise
            _time.sleep(0.05)

class Fault(Exception):
    def __init__(self, code, path='', **details):
        self.code, self.path, self.details = code, path, details
        super().__init__(code)

def need(condition, code, path=''):
    if not condition:
        raise Fault(code, path)

def parse_stamp(value):
    need(isinstance(value,str) and ID.fullmatch(value), 'timestamp')
    try:
        return dt.datetime.strptime(value,'%Y.%m.%d.%H.%M.%S.%fZ').replace(tzinfo=dt.timezone.utc)
    except ValueError:
        raise Fault('timestamp') from None

def stamp(value=None):
    value = value or dt.datetime.now(dt.timezone.utc)
    return value.strftime('%Y.%m.%d.%H.%M.%S.')+f'{value.microsecond//1000:03d}Z'

def advance(value):
    return stamp(parse_stamp(value)+dt.timedelta(milliseconds=1))

def encoded(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()

def regular(info, name):
    need(stat.S_ISREG(info.st_mode) and info.st_nlink==1, 'unsafe_path', name)

def identity(info):
    return info.st_dev, info.st_ino

def marker_revision(info):
    return [info.st_dev, info.st_ino, info.st_mtime_ns]

def read_fd(fd, name, limit=65536):
    regular(os.fstat(fd),name)
    os.lseek(fd,0,os.SEEK_SET)
    chunks=[];size=0
    while True:
        chunk=os.read(fd,4096)
        if not chunk:break
        chunks.append(chunk);size+=len(chunk)
        need(size<=limit,'record_too_large',name)
    return b''.join(chunks)

def write_fd(fd, data):
    offset=0
    while offset<len(data):
        count=os.write(fd,data[offset:])
        need(count>0,'write_failed')
        offset+=count
    os.fsync(fd)

def no_settings(error):
    """The project has no Settings file in any place (the either-place rule then names the new one). Only this reads as a default."""
    return error.code=='missing_path' and error.path=='_Instructions/SETTINGS.md'

def in_project(root, path):
    """path's project-relative path ('' for the project folder itself) when the folder it names is the project folder or
    lies inside it, else None: archive.py's in_project, kept here because the admission engine loads no other executable.
    Judged on the folders themselves: links followed, then the nearest existing folder and each of its parents compared
    with the project folder by identity, so another letter case, Unicode form or mount path of the same folder is inside.
    Parts are spelled as on disk; a part not on disk yet keeps its typed spelling, in NFC."""
    try:top=os.stat(root);cur=os.path.realpath(os.path.abspath(os.fspath(path)))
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
    fold=lambda name:unicodedata.normalize('NFC',name).casefold()
    out=[];here=str(root)
    for part in below:
        name=unicodedata.normalize('NFC',part)
        if os.path.lexists(os.path.join(here,part)):
            try:entries=os.listdir(here)
            except OSError:entries=[]
            if part in entries:name=part
            else:
                same=[e for e in entries if fold(e)==fold(part) and os.path.lexists(os.path.join(here,e)) and os.path.samefile(os.path.join(here,e),os.path.join(here,part))]
                if len(same)==1:name=same[0]
        out.append(name);here=os.path.join(here,name)
    return '/'.join(out)

def archive_folder(startup):
    """[Settings > Archive Location] as the folder it writes, an absolute path: absent or empty is `_Archive` inside the
    project; `~/` is the home folder; a relative value is inside the project. None when malformed (a backslash or a `..`
    segment), as archive.py reads it."""
    try:value=startup.setting('Archive Location')
    except Fault as error:
        if not no_settings(error):raise
        value=None
    value=(value or '').strip().strip('`').strip() or '_Archive'
    if value=='~' or value.startswith('~/'):
        home=os.path.expanduser('~')
        if not home.startswith('/') or home=='/':return None
        value=home.rstrip('/')+value[1:]
    if '\\' in value or '\0' in value or '..' in value.split('/'):return None
    return Path(os.path.abspath(value if value.startswith('/') else os.path.join(str(startup.root),value)))

def archive_root(startup):
    """Resolve [Settings > Archive Location], the archive folder with the project's layout, read-only and by the rules of
    archive.py: (project-relative folder, None) for a folder inside the project by any spelling (in_project), also
    before it is first used; (None, folder outside the project); or (None, None) when it is not reachable or not usable
    (the project folder or a folder that holds it). The admission engine loads no other executable, so it reads the
    Setting itself."""
    folder=archive_folder(startup)
    if folder is None:return None,None
    relative=in_project(startup.root,folder)
    if relative=='':return None,None
    if relative is not None:
        try:startup.path(relative,missing=True,kind='directory')
        except Fault:return None,None
        return relative,None
    try:
        info=os.stat(folder);here=os.path.realpath(str(startup.root))
        while True:
            if os.path.samestat(os.stat(here),info):return None,None
            if os.path.dirname(here)==here:break
            here=os.path.dirname(here)
    except OSError:return None,None
    return (None,folder) if stat.S_ISDIR(info.st_mode) else (None,None)

class ProjectFiles:
    def __init__(self, root):
        need('..' not in Path(root).parts,'unsafe_path','root')
        self.root=Path(os.path.abspath(root))
        current=Path(self.root.anchor)
        for part in self.root.parts[1:]:
            current=current/part;info=current.lstat()
            need(stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode),'unsafe_path','root')
        self.path('_Axis/Flags',kind='directory');self.path('_Axis/Agents',kind='directory')

    def path(self, name, missing=False, kind='file'):
        need(isinstance(name,str) and name and not name.startswith('/') and '\\' not in name and all(p not in ('','.','..') for p in name.split('/')),'unsafe_path',name)
        current=self.root
        parts=name.split('/')
        for i,part in enumerate(parts):
            current=current/part
            try:info=current.lstat()
            except FileNotFoundError:
                if missing and i==len(parts)-1:return current
                raise Fault('missing_path',name) from None
            need(not stat.S_ISLNK(info.st_mode),'unsafe_path',name)
            if i<len(parts)-1 or kind=='directory':need(stat.S_ISDIR(info.st_mode),'unsafe_path',name)
            else:regular(info,name)
        return current

    def open_existing(self, name, mode=os.O_RDONLY):
        path=self.path(name,missing=True)
        before=path.lstat()
        regular(before,name)
        fd=os.open(path,mode|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0)|getattr(os,'O_BINARY',0))
        try:
            info=os.fstat(fd)
            regular(info,name)
            need(os.path.samestat(before,info) and os.path.samestat(path.lstat(),info),'path_changed',name)
            return fd
        except BaseException:
            os.close(fd)
            raise

    def read(self, name, optional=False, limit=65536):
        try:fd=self.open_existing(name)
        except FileNotFoundError:
            if optional:return None
            raise Fault('missing_path',name) from None
        try:return read_fd(fd,name,limit).decode('utf-8')
        finally:os.close(fd)

    def exists(self, name):
        try:self.path(name);return True
        except Fault as error:
            if error.code=='missing_path':return False
            raise

    def config(self, name):
        """Project-relative name of project file NAME by the either-place rule; two differing copies are a Fault, never a choice."""
        need(name in PROJECT_FILES,'project_file',name)
        try:return project_name(self.root,name)
        except ValueError:raise Fault('project_file_conflict','_Instructions/'+name) from None

    def merge_access(self):
        need(not os.path.lexists(self.root/'_Axis/Flags/rebase-pending'),'rebase_pending','_Axis/Flags/rebase-pending')
        # Source-side maintenance retires all writing authority, including a previously booted session.
        # Destination Main retains only the recovery lane under the Merging practice.
        need(not self.exists('_Axis/Merges/retired.json'),'merge_retired','_Axis/Merges/retired.json')
        raw=self.read('_Axis/Flags/merge-pending',optional=True,limit=4096)
        if raw is None:return
        try:value=json.loads(raw)
        except (ValueError,TypeError):raise Fault('merge_state_invalid','_Axis/Flags/merge-pending') from None
        need(isinstance(value,dict) and set(value)=={'schema','transaction','plan_sha256','destination_id','source_id'} and value.get('schema')==1 and re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z',str(value.get('transaction',''))) and re.fullmatch(r'[0-9a-f]{64}',str(value.get('plan_sha256',''))),'merge_state_invalid','_Axis/Flags/merge-pending')
        project=self.read(self.config('PROJECT.md'));ids=re.findall(r'^project-id: (\S+)\s*$',project,re.M)
        need(len(ids)==1 and isinstance(value.get('destination_id'),str) and isinstance(value.get('source_id'),str) and value['destination_id']!=value['source_id'] and ids[0] in (value['source_id'],value['destination_id']),'merge_state_invalid','_Axis/Flags/merge-pending')
        need(ids[0]==value['destination_id'],'merge_source_held','_Axis/Flags/merge-pending')

def clear_start(root, session, *, stopped_only=False):
    """A held Main may stop an old starter. Ordinary admission can only clear an already stopped, absent starter."""
    steps=[]
    lock='_Axis/Flags/starting.lock'
    owner=lock+'/OWNER'
    starting='_Axis/Flags/starting'
    fd=None
    guard_fd=None
    failure_code=None
    clearance={}
    step='check the unfinished start'
    unsupported='This host cannot lock the start-up record. Use the manual recovery steps.'

    def require(condition, reason):
        if not condition:raise ValueError(reason)

    class LockRefusal(ValueError):
        pass

    def lock_record(handle, busy):
        try:
            if fcntl is not None:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
            else:raise LockRefusal(unsupported)
        except (BlockingIOError,PermissionError):raise LockRefusal(busy) from None
        except OSError:raise LockRefusal(unsupported) from None

    def caller():
        files.merge_access()
        if stopped_only:
            require(files.read(stop,optional=True)==stop_text and not files.exists(marker),
                    'The stopped session record changed.')
            return
        current=files.read('_Axis/Flags/session-id',optional=True) or ''
        require(current.splitlines()[:1]==[session],'The project no longer names you as Main.')
        caller_record='_Axis/Agents/'+session
        lines=(files.read(caller_record+'.md',optional=True) or '').splitlines()
        require(len(lines)==4 and lines[:3]==['Main: session','','session: '+session] and
                lines[3].startswith('host: ') and lines[3][6:].strip(),'Your Main record is missing or invalid.')
        require(not files.exists(caller_record+'.kill'),'Your session has a stop record.')

    def starter():
        flag=files.read(starting,optional=True)
        if flag is None and stopped_only:return None
        lines=(flag or '').splitlines()
        require(lines and ID.fullmatch(lines[0]) and lines[0]!=session,'The starting flag must name another session.')
        parse_stamp(lines[0])
        if not stopped_only:
            require(time.time()-files.path(starting).stat().st_mtime>150,'The starting flag must be older than 150 seconds.')
        return lines[0]

    def lock_identity():
        try:return identity(files.path(lock,missing=True,kind='directory').lstat())
        except FileNotFoundError:return None

    def check_lock():
        require(lock_identity()==directory_id,'The start-up lock changed.')
        if directory_id is not None:
            require(os.path.samestat(files.path(owner).stat(),os.fstat(fd)),'The start-up lock changed.')
            verify_owner(read_fd(fd,owner))
        if guard_fd is not None:
            require(os.path.samestat(files.path(guard_name).stat(),os.fstat(guard_fd)), 'The start-up lock changed.')
            if guard_name==stop:
                require(not files.exists('_Axis/Flags/session-id'),'The start-up lock changed.')

    def verify_owner(raw):
        record=json.loads(raw)
        require(isinstance(record,dict) and record.get('session')==unfinished,
                'The start-up lock does not name the unfinished session.')
        require(record.get('kind','axis-startup-admission')=='axis-startup-admission',
                'This lock belongs to another operation. Ask the user to finish or recover it.')

    def check(need_flag=True):
        caller()
        check_lock()
        if need_flag:require(starter()==unfinished,'The starting flag changed.')

    try:
        if not stopped_only:
            parse_stamp(session)
            role=declared_role()
            require(role is None or role['exclusive'],'Only the held Main can clear a start.')
        files=ProjectFiles(root)
        if not stopped_only:caller()
        unfinished=starter()
        lock_only=unfinished is None
        directory=files.path(lock,missing=True,kind='directory')
        directory_id=lock_identity()
        if lock_only:
            if directory_id is None:return None
            step='remove the start-up lock'
            # Report an unreadable or missing OWNER, but never clear a directory by name alone.
            failure_code='occupied_admission'
            record=json.loads(files.read(owner))
            failure_code=None  # The named session must still qualify for recovery.
            unfinished=record.get('session') if isinstance(record,dict) else None
            parse_stamp(unfinished)
        marker='_Axis/Agents/'+unfinished+'.md'
        stop='_Axis/Agents/'+unfinished+'.kill'
        if stopped_only:
            stop_text=files.read(stop,optional=True)
            if stop_text is None or files.exists(marker):return None
            if directory_id is not None:verify_owner(files.read(owner))
            failure_code='unfinished_start_recovery'
        if directory_id is not None:
            require([p.name for p in directory.iterdir()]==['OWNER'],'The start-up lock has unexpected contents.')
            fd=files.open_existing(owner,os.O_RDWR)
            lock_record(fd,'The starter is still working. Wait for it to finish or close it first.')
        else:
            # Serialize lockless clears before the first write. A held Main always has session-id.
            # An unpublished first start can lack it; its existing stop record then guards the clear.
            guard_name='_Axis/Flags/session-id' if files.exists('_Axis/Flags/session-id') else stop
            guard_fd=files.open_existing(guard_name,os.O_RDWR if os.name=='nt' else os.O_RDONLY)
            if os.name=='nt':os.lseek(guard_fd,65536,os.SEEK_SET)  # Keep the record readable during a byte-range lock.
            lock_record(guard_fd,'Another clear is running. Wait for it to finish.')
        if not stopped_only:
            check()
            path=files.path(marker,missing=True)
            try:original=path.lstat()
            except FileNotFoundError:original=None
            step='verify the stop record'
            body=(f'killed-by: {session}\n{stamp()}\nUnfinished start cleared at the user\'s request.\n').encode()
            try:stop_fd=os.open(files.path(stop,missing=True),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_BINARY',0),0o644)
            except FileExistsError:
                files.read(stop)  # A previous attempt may have stopped here. Preserve its record.
            else:
                try:write_fd(stop_fd,body)
                finally:os.close(stop_fd)
                require(files.read(stop)==body.decode(),'The stop record changed.')
            steps.append('Stop record verified.')
            step='remove the session record'
            check()
            require(files.exists(stop),'The stop record is missing.')
            if original is not None:
                require(os.path.samestat(files.path(marker).stat(),original),'The session record changed.')
                path.unlink()
            require(not files.exists(marker),'The session record is still present.')
            steps.append('Session record absent.')
        if not lock_only:
            step='clear the starting flag'
            check()
            files.path(starting).unlink()
            require(files.read(starting,optional=True) is None,'The starting flag is still present.')
            steps.append('Starting flag cleared.')
        step='remove the start-up lock'
        check(need_flag=False)
        require(files.read(starting,optional=True) is None,'The starting flag changed.')
        if fd is not None:
            owner_bytes=read_fd(fd,owner)
            owner_mode=os.fstat(fd).st_mode & 0o777
            verify_owner(owner_bytes)
            if os.name=='nt':
                # Windows cannot unlink an open OWNER. The verified stop and missing Marker fence the starter.
                os.close(fd);fd=None
            files.path(owner).unlink()
            if fd is not None:os.close(fd);fd=None
            require(lock_identity()==directory_id,'The start-up lock changed.')
            try:
                directory.rmdir()
            finally:
                if lock_identity()==directory_id:
                    # Keep the verified owner available to the next start if rmdir failed or did nothing.
                    create=os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_BINARY',0)
                    restored=os.open(files.path(owner,missing=True),create,owner_mode)
                    try:write_fd(restored,owner_bytes)
                    finally:os.close(restored)
        require(lock_identity() is None,'The start-up lock is still present.')
        steps.append('Start-up lock absent.')
        if stopped_only:
            step='write the log of the unfinished start'
            who=next((line[11:].strip() for line in stop_text.splitlines() if line.startswith('killed-by: ')), '')
            clearance={'cleared_start':unfinished,'stopper_named':bool(who)}
            RecoveryLog(root).write(unfinished,who or 'unknown (not named in the stop record)')
        return {'status':'cleared','session':unfinished,'steps':steps,**clearance}
    except (Fault,OSError,ValueError) as error:
        if stopped_only:
            if not failure_code:return None  # Preserve occupied admission for a different or unverifiable session.
            reason=f'Could not {step}. Check the records with the user before continuing.'
            if isinstance(error,LockRefusal):reason=str(error)
            raise Fault(failure_code,lock if step=='remove the start-up lock' else starting,reason=reason,**clearance) from error
        if isinstance(error,Fault):reason='Could not verify '+(error.path or 'the session ID')+'.'
        elif isinstance(error,ValueError) and not isinstance(error,(UnicodeError,json.JSONDecodeError)):reason=str(error)
        else:reason=f'Could not {step}. Check the records with the user before continuing.'
        return {'status':'refused','reason':reason,'steps':steps}
    finally:
        if guard_fd is not None:os.close(guard_fd)
        if fd is not None:os.close(fd)

class SurfaceReader(ProjectFiles):
    def private_channel(self, lines, role):
        """Resolve current read scope for display and status, without a project or mailbox read."""
        names=[line[9:] for line in lines if line.startswith('surface: ')]
        launched=os.environ.get('AXIS_SURFACE','').strip()
        if len(names)!=1 or (launched and launched!=names[0]) or any(
                line.startswith('axel-group-pin:') for line in lines):return False
        hit=self.surfaces().get(names[0])
        return bool(hit and hit[0]['name']==role and hit[0]['serves']=='User' and hit[1] is None)

    def surfaces(self):
        """The User's surface table: {surface: (role row, read scope)}; a missing table has no rows. An explicit
        `surface-schema: 2` table goes to strict_surfaces(); a malformed or unsupported marker refuses, never schema 1."""
        text=self.read(SURFACES,optional=True,limit=65536);self.bound=set()
        if text is None:return {}
        try:
            # A reader failure that is not one of its own refusals is still a stated refusal, never a traceback.
            prefix=surface_parser()
            if surface_schema(text)==2:return self.strict_surfaces(strict_table(text,prefix))
        except Fault:raise
        except Exception:raise Fault('surface_parser',SURFACES) from None
        rows={};header=None
        for line in text.splitlines():
            if not line.startswith('|'):continue
            cells=[c.strip() for c in line.strip().strip('|').split('|')]
            if header is None:
                need([c.lower() for c in cells]==['surface','role','read scope'],'surface_table_invalid',SURFACES);header=cells;continue
            if all(set(c)<=set('-: ') for c in cells):continue
            need(len(cells)==3,'surface_table_invalid',SURFACES)
            name,role,scope=cells;row=role_named(role.strip('`'))
            need(SURFACE_NAME.fullmatch(name.strip('`')) is not None and row is not None and row['name'] in DECLARABLE and name.strip('`') not in rows,'surface_table_invalid',SURFACES)
            if scope.lower()=='project':folders=None
            else:
                folders=tuple(f.strip().strip('`').rstrip('/') for f in scope.split(',') if f.strip())
                need(folders and all(FOLDER_NAME.fullmatch(f) and not f.startswith(('_','.')) for f in folders),'surface_table_invalid',SURFACES)
            need(folders is not None or row['serves']=='User','surface_scope_required',SURFACES)
            rows[name.strip('`')]=(profile(row,folders),folders)
        need(header is not None or not rows,'surface_table_invalid',SURFACES)
        return rows

    def strict_surfaces(self, table):
        """Schema-2 rows in the schema-1 shape. A `manual` row is an ordinary row. A host-bound row needs a verified host
        declaration, which no host supplies yet: it goes to self.bound, which admit() refuses, and is never returned."""
        rows={}
        for surface,role,scope,binding in table:
            row=role_named(role);folders=None if scope=='project' else tuple(scope)
            need(row is not None and row['name']==role,'surface_table_invalid',SURFACES)
            if binding!='manual':self.bound.add(surface);continue
            need(row['name'] in DECLARABLE and all(not f.startswith(('_','.')) for f in folders or ()),'surface_table_invalid',SURFACES)
            need(folders is not None or row['serves']=='User','surface_scope_required',SURFACES)
            rows[surface]=(row,folders)
        return rows

class MainActivity(SurfaceReader):
    """Admission checks shared by the native and portable startup paths."""
    claim_name = '_Axis/Flags/starting.lock'
    clearance = None

    def tracking_tail(self, sid):
        name = '_Axis/Tracking/' + sid + '.md'
        try:
            fd = self.open_existing(name)
        except FileNotFoundError:
            return []
        except Fault as error:
            if error.code == 'missing_path':
                return []
            raise
        try:
            size = os.fstat(fd).st_size
            offset = max(0, size - 65536)
            os.lseek(fd, offset, os.SEEK_SET)
            data = os.read(fd, 65536)
        finally:
            os.close(fd)
        # When the first line is partial it cannot be used as evidence.
        if offset:
            data = data.partition(b'\n')[2]
        return data.decode('utf-8', 'replace').splitlines()

    def activity(self, sid, mtime_ns):
        """Return the newest activity at filesystem precision and the newest unfinished intent."""
        best = mtime_ns
        task = None
        done = set()
        for line in reversed(self.tracking_tail(sid)):
            parts = line.split(' - ', 2)
            try:
                timestamp = parse_stamp(parts[0])
            except Fault:
                continue
            best = max(best, round(timestamp.timestamp() * 1000) * 10**6)
            if task is not None or len(parts) != 3 or parts[1] != sid:
                continue
            entry = re.fullmatch(r'(DONE|INTENT) \[([^\]]+)\] (.+)', parts[2])
            if entry:
                kind, scope, words = entry.groups()
                if kind == 'DONE':
                    done.add(scope)
                elif scope not in done:
                    task = words
        directory = self.path('_Axis/Logs', missing=True, kind='directory')
        if directory.exists():
            names = sorted((p.name for p in directory.iterdir() if p.name.endswith('Z.md')), reverse=True)
            session_line = ('session: ' + sid).encode()
            for name in names:
                try:
                    value = round(parse_stamp(name[:-3]).timestamp() * 1000) * 10**6
                except Fault:
                    continue
                if value <= best:
                    break
                # Only the header can name this session. Every newer Log matters, however busy the project.
                with os.fdopen(self.open_existing('_Axis/Logs/' + name), 'rb') as handle:
                    header = handle.read(65536)
                    lines = header.splitlines()
                    if len(lines) <= 12 and len(header) < os.fstat(handle.fileno()).st_size:
                        raise Fault('unreadable_log_header', '_Axis/Logs/' + name)
                if session_line in lines[:12]:
                    best = value
                    break
        return best, task

    def observed_mains(self, observed=None):
        """One pass, so a renewal between two scans cannot make an incumbent disappear."""
        found = []
        installed = self.installed_version()
        for path in sorted(self.path('_Axis/Agents', kind='directory').glob('*.md')):
            if not re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z', path.stem):continue
            name = path.relative_to(self.root).as_posix()
            lines = self.read(name).splitlines()
            if lines[:1] != ['Main: session'] or self.exists(name[:-3] + '.kill'):
                continue
            parse_stamp(path.stem)
            need(len(lines) == 4 and lines[1] == '' and lines[2] == 'session: ' + path.stem and
                 lines[3].startswith('host: ') and lines[3][6:].strip(), 'marker_invalid', name)
            info = self.path(name).stat()
            activity, task = self.activity(path.stem, info.st_mtime_ns)
            now = time.time_ns()
            elapsed = now - activity
            if observed is not None:
                observed[path.stem] = marker_revision(info)
            reason = (self.blocked(path.stem, info) or self.outdated(path.stem, installed)) if elapsed >= 0 else None
            found.append({'session': path.stem, 'host': lines[3][6:], 'idle_seconds': elapsed // 10**9,
                          'last_active': activity_time(activity), 'task': task,
                          'age_seconds': (now - info.st_mtime_ns) / 10**9,
                          **({'clock_anomaly': True} if elapsed < 0 else {}), **({'blocked': reason} if reason else {})})
        return found

    def blocked(self, sid, info):
        """The reason a Main recorded that it is blocked (turn.py, at EFFORT LOW or MERGE HELD), while its record names this
        session and matches the Marker exactly as it is now; any renewal or change voids it, and any fault reads as not blocked."""
        try:
            value = json.loads(self.read('_Temp/Context/blocked-' + sid + '.json', optional=True, limit=4096) or 'null')
            if not (isinstance(value, dict) and set(value) == {'schema', 'kind', 'session', 'reason', 'since', 'marker'}
                    and value['schema'] == 1 and value['kind'] == 'axis-blocked-session' and value['session'] == sid
                    and value['reason'] in BLOCK_REASONS):
                return None
            mark = {'dev': info.st_dev, 'ino': info.st_ino, 'size': info.st_size, 'mtime_ns': info.st_mtime_ns,
                    'sha256': sha256_hex(self.read('_Axis/Agents/' + sid + '.md').encode())}
        except (Fault, OSError, ValueError, UnicodeError):
            return None
        return value['reason'] if value['marker'] == mark else None

    def installed_version(self):
        """The one current-version line of the installed CHANGELOG as a number tuple, else None."""
        try:
            found = re.findall(r'^current-version: (\S+)$', self.read('_Axis/CHANGELOG.md', optional=True, limit=4194304) or '', re.M)
        except (Fault, OSError, UnicodeError):
            return None
        return version_key(found[0]) if len(found) == 1 else None

    def outdated(self, sid, installed):
        """'version-old' when an update left this Main behind: its recorded boot version is older than the installed version, so
        its next turn stops with VERSION CHANGED and it cannot continue (Main's decision of 11 December after CHK-SRT; the case
        of a window closed after an update without another turn). The boot version is read as turn.py reads it: the session's
        own binding lines near the start of its Tracking file, else its Session Started Log; it must be exactly one value.
        An unknown, unreadable, equal or newer version, or any fault, reads as not blocked."""
        if installed is None:
            return None
        try:
            values = []
            try:
                fd = self.open_existing('_Axis/Tracking/' + sid + '.md')
            except FileNotFoundError:
                fd = None
            except Fault as error:
                if error.code != 'missing_path':
                    raise
                fd = None
            if fd is not None:
                try:
                    head = os.read(fd, 65536).decode('utf-8', 'replace')
                finally:
                    os.close(fd)
                values = re.findall(r'^\S+ - ' + re.escape(sid) + r' - STATUS \[session\] Axis boot version: (\S+)$', head, re.M)
            if not values:
                directory = self.path('_Axis/Logs', missing=True, kind='directory')
                names = sorted(p.name for p in directory.iterdir() if p.name.endswith('Z.md') and p.name[:-3] >= sid)[:2000] if directory.exists() else []
                for name in names:
                    try:
                        fd = self.open_existing('_Axis/Logs/' + name)
                    except (Fault, OSError):
                        continue
                    try:
                        body = os.read(fd, 2048).decode('utf-8', 'replace')
                    finally:
                        os.close(fd)
                    lines = body.splitlines()
                    if lines[:1] == ['Session Started'] and 'session: ' + sid in lines[:8]:
                        values += re.findall(r'^axis-version: (\S+)$', body, re.M)
        except (Fault, OSError, ValueError, UnicodeError):
            return None
        booted = version_key(values[0]) if len(set(values)) == 1 else None
        return 'version-old' if booted is not None and booted < installed else None

    def check_claim(self, initial, host):
        self.merge_access()
        need(parse_stamp(initial)<=dt.datetime.now(dt.timezone.utc),'timestamp_future')
        need(isinstance(host,str) and host.strip()==host and 0<len(host)<=120 and all(ord(c)>=32 for c in host),'host')
        path=self.path(self.claim_name,missing=True,kind='directory')
        # Ask and join without even a temporary lock. Preserve unfinished-start precedence,
        # then repeat the decision under exclusive admission before creating the new Main.
        need(not os.path.lexists(path), 'occupied_admission', self.claim_name)
        prior = self.read('_Axis/Flags/starting', optional=True)
        need(not prior or prior.splitlines()[0].strip() in ('', 'cleared'), 'unfinished_starting', '_Axis/Flags/starting')
        return path

    def prepare_claim(self, initial, host):
        self.clearance = None
        try:
            return self.check_claim(initial, host)
        except Fault as held:
            if held.code not in ('occupied_admission','unfinished_starting'):raise
            recovered = clear_start(self.root, None, stopped_only=True)
            if not recovered:raise
        self.clearance = {key:recovered[key] for key in ('cleared_start','stopper_named')}
        return self.check_claim(initial, host)

    def takeover_decision(self, answers, can_take_over):
        observed = {}
        idle = self.observed_mains(observed)
        # A Main that recorded it is blocked gives way to an interactive start without the question; others hold as before.
        held = [m for m in idle if not (can_take_over and m.get('blocked'))]
        recent = [m for m in held if m['idle_seconds'] < 3600]
        if recent:
            for main in recent:
                previous = answers.get(main['session'])
                if (can_take_over and not main.get('clock_anomaly') and previous
                        and ACTIVITY_TIMESTAMP.fullmatch(previous) and previous < main['last_active']):
                    main['active_since_question'] = True
            return external_result(recent), {}, []
        if idle and not can_take_over:
            return external_result(idle, idle_join=True), {}, []
        if any(answers.get(m['session']) != m['last_active'] for m in held):
            return {'status': 'ask', 'mains': held}, {}, []
        return None, observed, idle

    def idle_mains(self, observed=None):
        return [m for m in self.observed_mains(observed) if m['age_seconds'] >= 3600]


def bound_target(target):
    """Older unfinished takeovers carry no evidence of the activity named in the answer."""
    return (isinstance(target, dict) and target.get('basis') in ('explicit', 'blocked')
            and isinstance(target.get('last_active'), str)
            and ACTIVITY_TIMESTAMP.fullmatch(target['last_active']) is not None)


def declared_notice(root):
    try:
        if any(m['idle_seconds'] >= 3600 for m in MainActivity(root).idle_mains()):
            return INTERACTIVE_ONLY
    except (OSError, UnicodeError, Fault):
        # A declaration still routes away from Main when its activity cannot be read.
        return 'Only a person at an interactive start can replace an idle Main.'
    return None


def external_result(mains, *, idle_join=False):
    # Auxiliary needs the cause of admission. An open task is private to the takeover question.
    result = {'status': 'external', 'mains': [{k:v for k,v in m.items() if k != 'task'} for m in mains]}
    if idle_join:
        result.update(idle_join=True, message=INTERACTIVE_ONLY)
    else:
        notices = [live_notice(m) for m in mains if not m.get('clock_anomaly')]
        if notices:
            result['message'] = ' '.join(notices)
    return result


def admission_floor(root, role, effort, model, *, can_take_over=True, resuming=False):
    row = role_named(role)
    if row is None or row['created_by'] not in ('claim', 'helper'):
        return None
    low = effort_class(effort) == 'below'
    small = row['exclusive'] and small_model(model)
    if not (low or small):
        return None
    role = row['subject'].split(':', 1)[0]
    view = MainActivity(root)
    mains = view.observed_mains()
    incumbent = bool(mains)
    if row['exclusive'] and not resuming:
        live = [m for m in mains if m['idle_seconds'] < 3600]
        if live or (mains and not can_take_over):
            role = 'Auxiliary'
            if not low:
                return external_result(live or mains, idle_join=not live)
    existing = ' and your existing session is untouched' if incumbent else ''
    name = ' '.join((model or 'unknown').split()) or 'unknown'
    floor = (_effort_scale() or {}).get('floor', 'medium')  # the floor the table states, so the advice matches the refusal
    if low:
        message = (f'Axis cannot run {name} at {effort.strip().lower()} effort as {role}, so nothing changed{existing}. '
                   f'Raise the effort to {floor} or higher and say "start", or ask a read-only question.')
        if small and role == 'Main':
            message += ' Also choose a standard-capability model to start as Main.'
    else:
        message = (f'Axis cannot run the small model {name} as Main, so nothing changed{existing}. '
                   f'Choose a standard-capability model at {floor} effort or higher and say "start", or ask a read-only question.')
    return {'status': 'refused', 'written': False, 'message': 'Make no writes. Answer read-only. Tell the user: ' + message}


class Startup(MainActivity):
    def __init__(self, root):
        need(hasattr(os,'O_NOFOLLOW'),'platform')
        super().__init__(root)
        self.owner_fd=None;self.state=None;self.claim_identity=None
        self.sweep_outcomes={}
        self.displacement_log_failures=[]
        self.took_over=[]
        self.published_takeovers=()
        self.takeover_bodies={}
        self.owner_name=self.claim_name+'/OWNER'
        self.path('_Temp',kind='directory')

    def owner_check(self):
        need(self.owner_fd is not None and self.state is not None,'owner_missing',self.owner_name)
        directory=self.path(self.claim_name,kind='directory')
        need(identity(directory.stat())==self.claim_identity,'owner_changed',self.claim_name)
        path=self.path(self.owner_name)
        need(identity(path.stat())==identity(os.fstat(self.owner_fd)),'owner_changed',self.owner_name)
        need(read_fd(self.owner_fd,self.owner_name)==encoded(self.state),'owner_changed',self.owner_name)

    def owner_update(self, **changes):
        self.owner_check()
        new=dict(self.state,**changes);data=encoded(new)
        need(len(data)<=OWNER_LIMIT,'record_too_large',self.owner_name)
        os.lseek(self.owner_fd,0,os.SEEK_SET);os.ftruncate(self.owner_fd,0)
        write_fd(self.owner_fd,data)
        need(read_fd(self.owner_fd,self.owner_name)==data,'owner_readback',self.owner_name)
        self.state=new;self.owner_check()

    @property
    def sid(self):return self.state['session']
    @property
    def marker_name(self):return '_Axis/Agents/'+self.sid+'.md'
    def marker_body(self):return f'Main: session\n\nsession: {self.sid}\nhost: {self.state["host"]}\n'

    def foreign_mains(self, displaced=()):
        found=[];now=time.time()
        for path in sorted(self.path('_Axis/Agents',kind='directory').glob('*.md')):
            if not re.fullmatch(r'\d{4}(?:\.\d{2}){5}\.\d{3}Z',path.stem):continue
            if path.stem in displaced:continue
            if self.state and self.state['phase']!='claiming' and path.name==self.sid+'.md':continue
            name=path.relative_to(self.root).as_posix();text=self.read(name)
            if text.splitlines()[:1]!=['Main: session']:continue
            if self.exists(name[:-3]+'.kill'):continue
            age=now-path.stat().st_mtime
            if age>=3600:continue
            lines=text.splitlines()
            need(len(lines)==4 and lines[1]=='' and lines[2]=='session: '+path.stem and lines[3].startswith('host: ') and lines[3][6:].strip(),'marker_invalid',name)
            parse_stamp(path.stem)
            found.append({'session':path.stem,'host':lines[3][6:],'age_seconds':age,**({'clock_anomaly':True} if age<0 else {})})
        return found

    def last_activity(self, sid, mtime):
        """Newest sign of a Main session: Marker mtime, its last Tracking line, or a newer Log naming it."""
        best=mtime
        def when(text):
            try:return parse_stamp(text).timestamp()
            except Fault:return None
        tracking=''
        try:
            path=self.path('_Axis/Tracking/'+sid+'.md',missing=True)
            if path.exists():
                fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
                try:
                    regular(os.fstat(fd),path.name);os.lseek(fd,max(0,os.fstat(fd).st_size-16384),os.SEEK_SET)
                    tracking=os.read(fd,16384).decode('utf-8','replace')
                finally:os.close(fd)
        except (Fault,OSError):pass
        for line in tracking.splitlines()[-50:]:
            value=when(line.split(' - ',1)[0].strip())
            if value is not None and value>best:best=value
        try:names=sorted((p.name for p in self.path('_Axis/Logs',kind='directory').glob('*Z.md')),reverse=True)
        except (Fault,OSError):names=[]
        for name in names[:2000]:
            value=when(name[:-3])
            if value is None:continue
            if value<=best:break
            try:text=self.read('_Axis/Logs/'+name)
            except (Fault,OSError,UnicodeError):continue
            if 'session: '+sid in text.splitlines()[:12]:best=value;break
        return best

    def permissions(self):
        try:value=self.setting('Permissions')
        except Fault as error:
            if not no_settings(error):raise
            value=None
        return value if value in ('Restricted','Default','Autonomous') else 'Default'

    def remove_session_record(self, name, minimum, now, target=None, fenced_marker=None):
        try:
            path=self.path(name,missing=True)
            try:before=path.lstat()
            except FileNotFoundError:return 'kept'
            if not target and now-before.st_mtime<minimum:return 'kept'
            raw=self.read(name);intent=None
            if target:
                if (target['observed'][:2]!=list(identity(before)) or raw!=self.takeover_bodies.get(path.stem)
                        or raw.splitlines()[:1]!=['Main: session'] or self.exists(name[:-3]+'.kill')):
                    return 'kept'
            if name.endswith('.md') and raw.splitlines()[:1]==['Main: session']:
                # An untombstoned Main missed by the admission scan has no takeover decision.
                if not target and not self.exists(name[:-3]+'.kill'):return 'kept'
                old_host=next((line[6:] for line in raw.splitlines() if line.startswith('host: ')),'unverified')
                idle=int(max(0,now-self.last_activity(path.stem,path.stat().st_mtime)))
                basis=('blocked session takeover' if target.get('basis')=='blocked' else 'explicit User takeover') if target else 'stale lifecycle sweep'
                detail=f'displaced-session: {path.stem}\nhost: {old_host}\nidle-seconds: {idle}\nauthorization: {basis}\n'
                intent,_=self.record('Logs',lambda _:f'Main displacement prepared\n\nby: Main Agent\nsession: {self.sid}\n'+detail+'Removal intent only; completion must be verified separately.\n')
                self.guard();need(self.read(name)==raw,'marker_changed',name)
            current=self.path(name).lstat()
            if target:
                need(identity(current)==identity(before) and not self.exists(name[:-3]+'.kill'),'marker_changed',name)
            else:need(marker_revision(current)==marker_revision(before),'marker_changed',name)
            if fenced_marker and self.exists(fenced_marker):return 'kept'
            os.unlink(path)
            need(not self.exists(name),'marker_removal_unverified',name)
        except (Fault,OSError,UnicodeError):return 'failed'
        if intent:
            try:self.record('Logs',lambda _:f'Main displaced\n\nby: Main Agent\nsession: {self.sid}\n'+detail+f'prepared: {intent}\nVerified old Marker absent after removal. Persistent host conversation may still be open.\n')
            except (Fault,OSError,UnicodeError):self.displacement_log_failures.append(path.stem)
        if target and marker_revision(current)!=target['observed']:return 'removed_after_renewal'
        return 'removed'

    def sweep(self, deferred):
        """Clear ordinary stale records at admission. The named idle Mains wait for publication."""
        self.guard();now=time.time();outcomes=self.sweep_outcomes={}
        for path in sorted(self.path('_Axis/Agents',kind='directory').glob('*Z.kill')):
            if path.stem==self.sid:continue
            name='_Axis/Agents/'+path.name
            try:expired=now-self.path(name).stat().st_mtime>3600
            except (Fault,OSError):
                outcomes[name]='failed';continue
            if expired and path.stem not in deferred:
                marker=name[:-5]+'.md'
                outcomes[marker]=self.remove_session_record(marker,0,now)
                outcomes[name]=self.remove_session_record(name,3600,now,fenced_marker=marker)
            else:outcomes[name]='kept'
        for path in sorted(self.path('_Axis/Agents',kind='directory').glob('*Z.md')):
            name='_Axis/Agents/'+path.name
            if name in outcomes:continue
            outcomes[name]='kept' if path.stem==self.sid or path.stem in deferred else self.remove_session_record(name,86400,now)
        self.guard()
        return outcomes

    def guard(self, starting=True, foreign=True):
        self.merge_access()
        self.owner_check()
        if self.exists('_Axis/Agents/'+self.sid+'.kill'):raise Fault('lease_killed',self.marker_name)
        text=self.read(self.marker_name,optional=True)
        need(text is not None,'lease_missing',self.marker_name)
        need(text==self.marker_body(),'marker_mismatch',self.marker_name)
        if foreign:
            if self.published_takeovers:
                name='_Axis/Flags/session-id'
                need(self.read(name).splitlines()[:1]==[self.sid],'completion',name)
            live=self.foreign_mains(displaced=(*self.published_takeovers,*self.blocked_pending()))
            if live:
                survivors=[m for m in live if m['session'] in self.state.get('takeover',{})]
                raise Fault('foreign_main','_Axis/Agents',**({'survivors':survivors} if survivors else {}))
        if starting:
            value=self.read('_Axis/Flags/starting',optional=True)
            need(value is not None,'starting_missing','_Axis/Flags/starting')
            need(value.splitlines()[:1]==[self.sid],'starting_mismatch','_Axis/Flags/starting')

    def blocked_pending(self):
        """Pending takeovers of Mains that recorded a block. Before publication they are not live foreign Mains while their
        Marker is unchanged since the decision; a renewed one counts as live again, and a removed one is gone."""
        found=[]
        for sid,target in ((self.state or {}).get('takeover') or {}).items():
            if target.get('basis')!='blocked':continue
            try:info=self.path('_Axis/Agents/'+sid+'.md').stat()
            except (Fault,OSError):continue
            if marker_revision(info)==target.get('observed'):found.append(sid)
        return found

    def renew(self, name, expected):
        self.guard()
        path=self.path(name);fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
        try:
            need(read_fd(fd,name)==expected.encode(),'readback',name)
            if name==self.marker_name and expected.splitlines()[:1]==['Main: session'] and fcntl is not None:
                try:fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
                except (BlockingIOError,PermissionError):raise
                except OSError:pass  # This file system has no advisory locks; the checks below still run.
            self.guard()
            need(identity(path.stat())==identity(os.fstat(fd)),'path_changed',name)
            regular(os.fstat(fd),name)
            os.utime(fd,None)
            need(identity(self.path(name).stat())==identity(os.fstat(fd)),'path_changed',name)
            self.guard()
        finally:os.close(fd)

    def write_flag(self, name, text, bootstrap=False):
        if bootstrap:self.owner_check()
        else:self.guard()
        relative='_Axis/Flags/'+name;destination=self.path(relative,missing=True)
        temporary=relative+'.'+secrets.token_hex(12)+'.tmp';path=self.path(temporary,missing=True)
        fd=os.open(path,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
        try:write_fd(fd,text.encode());need(read_fd(fd,temporary)==text.encode(),'readback',temporary)
        finally:os.close(fd)
        if bootstrap:self.owner_check()
        else:self.guard()
        self.path(relative,missing=True)
        if name=='session-id':
            self.publish_session_id(path,destination)
        else:replace_shared(path,destination)
        need(self.read(relative)==text,'readback',relative)

    def publish_session_id(self, staged, destination):
        # Exclude a turn already between its last lease check and utime. The kernel releases these on process exit.
        opened=[]
        try:
            for sid in self.state.get('takeover',{}):
                marker='_Axis/Agents/'+sid+'.md'
                try:fd=self.open_existing(marker)
                except FileNotFoundError:continue
                opened.append(fd)
                need(fcntl is not None,'platform')
                try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except (BlockingIOError,PermissionError):
                    raise Fault('foreign_main',marker,survivors=[{'session':sid}]) from None
            self.check_starting_age()
            replace_shared(staged,destination,self.check_publication)
        finally:
            for fd in opened:os.close(fd)
            staged.unlink(missing_ok=True)

    def check_publication(self):
        # The starter might have been stopped or a pending Main renewed while the rename was waiting.
        self.guard()
        for sid,target in self.state.get('takeover',{}).items():
            marker='_Axis/Agents/'+sid+'.md'
            body=self.read(marker,optional=True)
            if body is None:
                self.takeover_bodies.pop(sid,None)
                continue
            if target['observed']!=marker_revision(self.path(marker).stat()):
                raise Fault('marker_changed',marker,survivors=[{'session':sid}])
            self.takeover_bodies[sid]=body
        need(not self.exists('_Axis/Agents/'+self.sid+'.kill'),'lease_killed',self.marker_name)

    def clear_flag(self, name, starting=True):
        self.guard(starting=starting)
        relative='_Axis/Flags/'+name;path=self.path(relative,missing=True)
        try:os.unlink(path)
        except FileNotFoundError:return
        except PermissionError:
            self.write_flag(name,'cleared\n'+stamp()+'\n')
        value=self.read(relative,optional=True)
        need(value is None or value.splitlines()[:1]==['cleared'],'clear_failed',relative)

    def release_admission(self, lease=False):
        if lease:self.guard(starting=False)
        else:self.owner_check()
        os.unlink(self.path(self.owner_name))
        # Close the unlinked OWNER before rmdir: on SMB shares a deleted file stays "delete pending" while open, so
        # rmdir fails ENOTEMPTY (Phase 2 on Apple SMB, 2026-10-04). The claim directory still blocks new admission.
        if self.owner_fd is not None:os.close(self.owner_fd);self.owner_fd=None
        os.rmdir(self.path(self.claim_name,kind='directory'))
        need(not (self.root/self.claim_name).exists(),'release_failed',self.claim_name)

    def archive_unlinked(self):
        """The archive folder as the Setting writes it, when it is there, is reached through no link: every part of its
        path is a plain entry (the coordination store refuses the same). A folder that is not there yet, or a malformed
        Setting, is passed; nothing is written there."""
        folder=archive_folder(self)
        if folder is None or not os.path.lexists(folder):return
        current=Path(folder.anchor)
        for part in folder.parts[1:]:
            current/=part
            try:info=current.lstat()
            except OSError:return
            if stat.S_ISLNK(info.st_mode):
                real=os.path.realpath(folder)
                raise Fault('unsafe_path','Archive',reason='the archive folder '+str(folder)+' is reached through a link; set [Settings > Archive Location] to the real folder path'+(' ('+real+')' if os.path.isdir(real) and real!=str(folder) else '')+', not the link')

    def collision(self, candidate):
        """A record named candidate anywhere live or archived: the family folders and _Memos/ in the project, then the
        same folders in the archive folder (the project's layout). A reachable archive folder reached through a link
        refuses before any write. Inside the project every entry must be plain; in an archive folder outside the project
        links and other entries are skipped, and an unreadable folder is passed."""
        occupied=False;roots=[]
        self.archive_unlinked()
        for relative in ['_Axis/'+family for family in FAMILIES]:
            if relative[6:] in OPTIONAL_FAMILIES and not os.path.lexists(self.root/relative):continue
            roots.append((self.path(relative,kind='directory'),relative,True))
        if os.path.lexists(self.root/'_Memos'):
            roots.append((self.path('_Memos',kind='directory'),'_Memos',True))
        inside,outside=archive_root(self)
        for relative in ['_Axis/'+family for family in FAMILIES]+['_Memos']:
            if inside is not None and os.path.lexists(self.root/inside/relative):
                roots.append((self.path(inside+'/'+relative,kind='directory'),inside+'/'+relative,True))
            elif outside is not None and not (outside/relative).is_symlink() and (outside/relative).is_dir():
                roots.append((outside/relative,relative,False))
        # Channels are sharded by the creation ID. Only probe its month and name.
        # Do not enumerate years of correspondence or open any message at startup.
        for base in (self.root, self.root/inside if inside else outside):
            if base is None:continue
            axis=base/'_Axis'
            if not os.path.lexists(axis):continue
            need(not axis.is_symlink() and axis.is_dir(),'unsafe_path','_Axis')
            channels=axis/'Channels'
            if os.path.lexists(channels):
                need(not channels.is_symlink() and channels.is_dir(),'unsafe_path','_Axis/Channels')
                for kind in ('WhatsApp','Gmail'):
                    folder=channels/kind
                    if not os.path.lexists(folder):continue
                    need(not folder.is_symlink() and folder.is_dir(),'unsafe_path','_Axis/Channels')
                    for chat in folder.iterdir():
                        if chat.name in ('.gitkeep','.DS_Store'):continue
                        need(not chat.is_symlink(),'unsafe_path','_Axis/Channels')
                        if not chat.is_dir():continue
                        month=chat/candidate[:4]/candidate[5:7]
                        need(not month.parent.is_symlink() and not month.is_symlink(),'unsafe_path','_Axis/Channels')
                        if os.path.lexists(month/(candidate+'.md')) or os.path.lexists(month/candidate):occupied=True
            # A Submission handle is assigned by its sender; avoid existing handles on a new local mint.
            queue=axis/'Submissions'
            if os.path.lexists(queue):
                need(not queue.is_symlink() and not (queue/'_received').is_symlink(),'unsafe_path','_Axis/Submissions')
                if any(os.path.lexists(p/(candidate+'.md')) for p in (queue,queue/'_received')):occupied=True
        for base,label,strict in roots:
            stack=[base]
            while stack:
                parent=stack.pop()
                try:entries=os.scandir(parent)
                except OSError:
                    if strict:raise
                    continue
                with entries:
                    for entry in entries:
                        info=entry.stat(follow_symlinks=False);name=label+'/'+Path(entry.path).relative_to(base).as_posix()
                        if not strict and not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):continue
                        need(not stat.S_ISLNK(info.st_mode),'unsafe_path',name)
                        if stat.S_ISDIR(info.st_mode):stack.append(Path(entry.path))
                        else:
                            if strict:regular(info,name)
                            if entry.name==candidate+'.md' or (label.endswith('_Memos') and entry.name.startswith(candidate+' - ') and entry.name.endswith('.md')):occupied=True
        return occupied

    def release_timestamp(self, relative, body, expected_identity, deadline):
        need(time.monotonic()-deadline<10,'claim_expired',relative)
        need(identity(self.path(relative,kind='directory').stat())==expected_identity,'timestamp_owner',relative)
        need(self.read(relative+'/OWNER')==body,'timestamp_owner',relative)
        os.unlink(self.path(relative+'/OWNER'));os.rmdir(self.path(relative,kind='directory'))

    def record(self, family, body, initial=None, bootstrap=False, renew_lease=True, memo_subject=None, message_directory=None, channel=None):
        need(type(renew_lease) is bool,'renew_lease')
        if channel is not None:
            need(family=='Channels' and not bootstrap and memo_subject is message_directory is None and
                 re.fullmatch(r'(WhatsApp|Gmail)/[a-f0-9]{64}',channel), 'channel_directory')
        if message_directory is not None:
            need(family=='Messages' and (message_directory=='_Axis/Messages/Individual' or re.fullmatch(r'_Axis/Messages/Teams/\d{4}(?:\.\d{2}){5}\.\d{3}Z',message_directory)), 'message_directory')
            self.path(message_directory,kind='directory')
        self.archive_unlinked()
        candidate=initial or stamp();parse_stamp(candidate)
        for _ in range(1000):
            content=body(candidate)
            raw=content.encode();record_limit=131072 if family in ('Teams','Messages','Jobs','Schedules') else 65536
            if channel is not None:
                record_limit=8*1024*1024
                message_directory='_Axis/Channels/'+channel+'/'+candidate[:4]+'/'+candidate[5:7]
                self.path(message_directory,kind='directory')
            need(len(raw)<=record_limit,'record_too_large',family)
            if bootstrap:self.owner_check()
            else:self.guard()
            relative='_Temp/'+candidate+'.tsclaim';path=self.path(relative,missing=True,kind='directory');started=time.monotonic()
            try:os.mkdir(path)
            except FileExistsError:candidate=advance(candidate);continue
            claim_identity=identity(path.stat());owner=secrets.token_hex(16)+'\n'+(candidate if bootstrap else self.sid)+'\n'
            owner_path=self.path(relative+'/OWNER',missing=True);fd=os.open(owner_path,os.O_RDWR|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_BINARY',0),0o644)
            try:write_fd(fd,owner.encode());need(read_fd(fd,relative+'/OWNER')==owner.encode(),'timestamp_owner',relative)
            finally:os.close(fd)
            occupied=self.collision(candidate)
            need(time.monotonic()-started<10,'claim_expired',relative)
            if occupied:
                self.release_timestamp(relative,owner,claim_identity,started);candidate=advance(candidate);continue
            if bootstrap:
                need(not self.exists('_Axis/Agents/'+candidate+'.kill'),'lease_killed','_Axis/Agents/'+candidate+'.md');self.owner_check()
            else:self.guard()
            need(self.read(relative+'/OWNER')==owner,'timestamp_owner',relative)
            name=('_Memos/'+candidate+' - '+memo_subject+'.md') if memo_subject is not None else ((message_directory or '_Axis/'+family)+'/'+candidate+'.md');destination=self.path(name,missing=True)
            need(time.monotonic()-started<10,'claim_expired',relative)
            fd=os.open(destination,os.O_RDWR|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_BINARY',0),0o600 if channel is not None else 0o644)
            try:write_fd(fd,raw);need(read_fd(fd,name,record_limit)==raw,'record_readback',name)
            finally:os.close(fd)
            need(self.read(name,limit=record_limit)==content,'record_readback',name)
            if bootstrap:need(not self.exists('_Axis/Agents/'+candidate+'.kill'),'lease_killed',name)
            else:self.guard()
            self.release_timestamp(relative,owner,claim_identity,started)
            if not bootstrap and renew_lease:self.renew(self.marker_name,self.marker_body())
            return candidate,name
        raise Fault('collision_limit')

    def claim(self, initial, host, take_over=(), *, effort=None, model=None, can_take_over=True):
        result = admission_floor(self.root, 'Main', effort, model, can_take_over=can_take_over)
        if result and result['status'] == 'refused':
            return result
        answers = take_over if isinstance(take_over, dict) else takeover_answers(take_over)
        need(fcntl is not None,'platform')
        path = self.prepare_claim(initial, host)
        cleanup = self.clearance or {}
        if result:
            return {**result, **cleanup}
        result, _, _ = self.takeover_decision(answers, can_take_over)
        if result:
            return {**result, **cleanup}
        try:os.mkdir(path)
        except FileExistsError:raise Fault('occupied_admission',self.claim_name) from None
        self.claim_identity=identity(path.stat());token=secrets.token_hex(16)
        self.owner_fd=os.open(self.path(self.owner_name,missing=True),os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
        fcntl.flock(self.owner_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.state={'schema':1,'kind':'axis-startup-admission','token':token,'session':initial,'host':host,'phase':'claiming','starting_log':None,'started_log':None}
        write_fd(self.owner_fd,encoded(self.state));self.owner_check()
        try:self.merge_access()
        except Fault:
            self.release_admission();raise
        prior=self.read('_Axis/Flags/starting',optional=True)
        if prior is not None and prior.splitlines() and prior.splitlines()[0].strip() not in ('','cleared'):
            self.release_admission();raise Fault('unfinished_starting','_Axis/Flags/starting')
        try:
            result, observed, idle = self.takeover_decision(answers, can_take_over)
        except (Fault, OSError, UnicodeError):
            self.release_admission()
            raise
        if result:
            self.release_admission()
            return {**result, **cleanup}
        pending={m['session']:{'host':m['host'][:120],'idle_seconds':m['idle_seconds'],'observed':observed[m['session']],
                               'basis':'blocked' if m.get('blocked') else 'explicit','last_active':m['last_active']} for m in idle}
        takeover={'takeover':pending} if pending else {}
        # A collision changes the ID, never its length. Reserve both fixed-length Log paths too.
        log_path='_Axis/Logs/'+initial+'.md'
        largest=dict(self.state,phase='committing',starting_log=log_path,started_log=log_path,**takeover)
        if len(encoded(largest))>OWNER_LIMIT:
            self.release_admission()
            raise Fault('record_too_large',self.owner_name)
        final,name=self.record('Agents',lambda value:f'Main: session\n\nsession: {value}\nhost: {host}\n',initial,bootstrap=True)
        self.owner_update(session=final,phase='admitted',**takeover)
        self.write_flag('starting',final+'\n'+stamp()+'\n',bootstrap=True)
        self.guard()
        outcomes=self.sweep(pending)
        return {**cleanup,'status':'admitted','session':final,'owner':token,'marker':name,'took_over':[],'pending_takeover':idle,
                'sweep':outcomes,'displacement_log_failures':list(self.displacement_log_failures),'cleared':list(outcomes.values()).count('removed')}

    def load(self, session, token, readonly=False):
        need(fcntl is not None,'platform')
        parse_stamp(session);need(re.fullmatch('[0-9a-f]{32}',token),'owner_mismatch',self.owner_name)
        directory=self.path(self.claim_name,kind='directory');self.claim_identity=identity(directory.stat())
        self.owner_fd=os.open(self.path(self.owner_name),(os.O_RDONLY if readonly else os.O_RDWR)|os.O_NOFOLLOW)
        regular(os.fstat(self.owner_fd),self.owner_name)
        try:fcntl.flock(self.owner_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        # flock contention reads as EACCES on macOS SMB mounts (SMB lab, 2026-10-04), EWOULDBLOCK elsewhere.
        except (BlockingIOError,PermissionError):raise Fault('operation_busy',self.owner_name) from None
        try:value=json.loads(read_fd(self.owner_fd,self.owner_name))
        except (ValueError,UnicodeError):raise Fault('owner_malformed',self.owner_name) from None
        need(isinstance(value,dict) and set(value) in (OWNER_KEYS, OWNER_KEYS|{'takeover'}) and value['schema']==1 and value['kind']=='axis-startup-admission','owner_malformed',self.owner_name)
        need(value['session']==session and value['token']==token,'owner_mismatch',self.owner_name)
        need(value['phase'] in ('claiming','admitted','initialized','committing') and isinstance(value['host'],str) and value['host'] and '\n' not in value['host'],'owner_malformed',self.owner_name)
        pending=value.get('takeover',{})
        need(isinstance(pending,dict),'owner_malformed',self.owner_name)
        for sid,target in pending.items():
            need(ID.fullmatch(sid) and sid!=session and isinstance(target,dict) and set(target)=={'host','idle_seconds','observed','basis','last_active'} and
                 isinstance(target['host'],str) and type(target['idle_seconds']) is int and (target['idle_seconds']>=3600 or target['basis']=='blocked') and
                 bound_target(target) and isinstance(target['observed'],list) and
                 len(target['observed'])==3 and all(type(n) is int for n in target['observed']),'owner_malformed',self.owner_name)
        self.state=value;self.owner_check()

    def check_indexes(self):
        """Inspect only Task/Snapshot links and filenames; never open detail bodies. A detail may be in the project or at the
        same path in the archive folder; when the archive folder is not reachable, links to details absent from the
        project are counted as unverified, not as missing."""
        need(self.state['phase']=='initialized','phase',self.owner_name)
        self.guard()
        deadline=time.monotonic()+5
        inside,outside=archive_root(self)
        def metadata(path):
            value=path.lstat()
            return (value.st_dev,value.st_ino,value.st_mode,value.st_nlink,value.st_size,value.st_mtime_ns,value.st_ctime_ns)
        def capture():
            result={}
            for family,name,_ in INDEXES:
                path=self.path(name)
                fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
                try:
                    before=metadata(path)
                    need(identity(path.stat())==identity(os.fstat(fd)),'path_changed',name)
                    text=read_fd(fd,name,262144).decode('utf-8')
                    need(metadata(path)==before,'index_changed',name)
                finally:os.close(fd)
                files={};directories={}
                # The project's family folder, then the same folder in the archive folder (the project's layout).
                for place in ('project','archive'):
                    directory='_Axis/'+family
                    if place=='archive' and outside is not None:
                        folder=outside/'_Axis'/family;directory=str(folder)
                        if folder.is_symlink() or not folder.is_dir():continue
                    elif place=='archive' and inside is not None:
                        if not os.path.lexists(self.root/inside/'_Axis'/family):continue
                        directory=inside+'/'+directory;folder=self.path(directory,kind='directory')
                    elif place=='archive':continue
                    else:folder=self.path(directory,missing=True,kind='directory')
                    if not folder.exists():continue
                    directories[place]=metadata(folder)
                    with os.scandir(folder) as listing:
                        for entry in listing:
                            need(time.monotonic()<deadline,'inspection_limit')
                            need(len(files)<10000,'inspection_limit',directory)
                            info=entry.stat(follow_symlinks=False)
                            # An older Archive/ folder waits for archive-migrate.py; it is no detail of the index.
                            if place=='project' and entry.name=='Archive' and stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode):continue
                            regular(info,directory+'/'+entry.name)
                            if entry.name=='.gitkeep':continue
                            need(entry.name.endswith('.md') and ID.fullmatch(entry.name[:-3]),'unexpected_entry',directory+'/'+entry.name)
                            parse_stamp(entry.name[:-3])
                            files[(place,family+'/'+entry.name)]=metadata(Path(entry.path))
                    need(directories[place]==metadata(folder),'index_changed',directory)
                result[family]=(text,before,files,directories)
            return result
        before=capture();issues=[];issue_count=0;counts={};identities={};unverified=0
        reachable=inside is not None or outside is not None
        def issue(family,code,path):
            nonlocal issue_count
            issue_count+=1
            if len(issues)<32:issues.append({'family':family,'code':code,'path':path})
        for family,(text,_,files,_) in before.items():
            links=[];prefix=next(p for f,_,p in INDEXES if f==family)
            for number,section in enumerate(re.split(r'(?m)^##[ \t]+',text)[1:],1):
                if '{{' in section:continue
                matches=re.findall(r'\[Details\.\.\.\]\(([^)\n]*)\)',section)
                if len(matches)!=1 or section.count('[Details...]')!=1:
                    issue(family,'entry_link_count','entry '+str(number))
                for link in matches:
                    # A link written before the one archive folder may still name an Archive/ folder: the lookup's
                    # legacy step reads it as the same record at its family path.
                    found=re.fullmatch(re.escape(prefix)+r'(?:Archive/)?'+family+r'/(?:Archive/)?('+ID.pattern+r')\.md',link)
                    if found:
                        try:parse_stamp(found[1])
                        except Fault:found=None
                    if not found:issue(family,'invalid_link','entry '+str(number));continue
                    links.append(family+'/'+found[1]+'.md')
            live={name for place,name in files if place=='project'}
            counts[family]={'entries':len(links),'files':len(files)}
            linked={}
            for link in links:linked[link]=linked.get(link,0)+1
            for link,count in linked.items():
                if count!=1:issue(family,'duplicate_link',link)
                if link in live or ('archive',link) in files:continue
                if reachable:issue(family,'missing_detail',link)
                else:unverified+=1
            for place,name in files:
                if place=='project' and name not in linked:issue(family,'unindexed_detail',name)
                record=name.rsplit('/',1)[-1]
                if record in identities:issue(family,'duplicate_identity',('archive:' if place=='archive' else '')+name)
                identities[record]=name
        self.guard()
        need(capture()==before,'index_changed')
        self.guard()
        return {'status':'indexes-checked','outcome':'mismatch' if issue_count else 'clear','counts':counts,'issue_count':issue_count,'issues':issues,'issues_truncated':issue_count>len(issues),
                'archive':'reachable' if reachable else 'not reachable','unverified':unverified}

    def setting(self, name):
        source=self.config('SETTINGS.md')
        text=self.read(source);sections=re.findall(r'^### '+re.escape(name)+r'\s*\n(.*?)(?=^### |\Z)',text,re.M|re.S)
        need(len(sections)<=1,'setting_ambiguous',source)
        if not sections:return None
        values=re.findall(r'^\*\*Value:\*\* ([^\n]*)$',sections[0],re.M)
        need(len(values)<=1,'setting_ambiguous',source)
        return values[0].strip() if values else None

    def tracking(self, require_opening):
        if self.setting('Tracking')=='off':return None
        name='_Axis/Tracking/'+self.sid+'.md';text=self.read(name,optional=True)
        opening=False
        for line in (text or '').splitlines():
            if not line.strip():continue
            parts=line.split(' - ',2)
            need(len(parts)==3 and parts[1]==self.sid and parts[2].strip(),'tracking_malformed',name);parse_stamp(parts[0])
            opening |= parts[2]=='Session start'
        if require_opening:need(opening,'tracking_opening',name)
        return name,text or '',opening

    def initialize(self):
        need(self.state['phase']=='admitted','phase',self.owner_name);self.guard()
        self.renew('_Axis/Flags/starting',self.read('_Axis/Flags/starting'))
        tracking=self.tracking(False)
        if tracking is not None:
            name,old,opening=tracking;need(not opening,'already_initialized',name);self.guard()
            line=stamp()+' - '+self.sid+' - Session start\n'
            changelog=self.read('_Axis/CHANGELOG.md',optional=True,limit=4194304) or ''
            versions=re.findall(r'^current-version: (\S+)$',changelog,re.M)
            if len(versions)==1:line+=stamp()+' - '+self.sid+' - STATUS [session] Axis boot version: '+versions[0]+'\n'
            fd=os.open(self.path(name,missing=True),os.O_WRONLY|os.O_APPEND|os.O_CREAT|os.O_NOFOLLOW,0o644)
            try:regular(os.fstat(fd),name);write_fd(fd,line.encode())
            finally:os.close(fd)
            need(self.read(name)==old+line,'tracking_readback',name)
        _,log=self.record('Logs',lambda _:f'Session Starting\n\nby: Main Agent\nsession: {self.sid}\n')
        self.owner_update(phase='initialized',starting_log=log)
        return {'status':'initialized','session':self.sid,'starting_log':log}

    def record_capabilities(self, observations):
        need(self.state['phase']=='initialized','phase',self.owner_name);self.guard()
        need(isinstance(observations,str) and len(observations)<=8192,'observations')
        def unique(pairs):
            values={}
            for key,value in pairs:
                need(key not in values,'observations');values[key]=value
            return values
        try:values=json.loads(observations,object_pairs_hook=unique)
        except (ValueError,RecursionError):raise Fault('observations') from None
        need(isinstance(values,dict) and set(values)==set(CAPS),'observations')
        for name in CAPS:
            value=values[name]
            need(isinstance(value,str) and 0<len(value)<=512 and all(ord(c)>=32 and ord(c)!=127 for c in value),'observations',name)
            need(len(value.splitlines())==1,'observations',name)
            value.encode('utf-8') # Reject unencodable data before creating any flag temporary.
            if name=='model':valid=bool(value.strip()) and value!='cleared'
            elif name=='host-storage':valid=value in ('atomic','serialized','unknown')
            else:valid=value in ('yes','no')
            need(valid,'capability_domain',name)
        policy=self.setting('Storage Policy')
        need((policy=='auto' or values['host-storage']=='serialized') and not (values['host-storage']=='atomic' and values['host-cloud-sync']=='yes'),'storage_ceiling')
        when=stamp();need(parse_stamp(self.sid)<=parse_stamp(when),'capability_time')
        # Preflight every destination before any write; later failures retain partial evidence.
        for name in CAPS:self.path('_Axis/Flags/'+name,missing=True)
        self.guard()
        for name in CAPS:
            body=values[name]+'\n'+when+'\n'
            if name=='host-local-llm' and values[name]=='yes':body+='http://localhost:11434/v1\n'
            self.write_flag(name,body)
        self.validate_capabilities();self.guard()
        return {'status':'capabilities-recorded','session':self.sid}

    def validate_capabilities(self):
        now=dt.datetime.now(dt.timezone.utc);values={}
        for name in CAPS:
            text=self.read('_Axis/Flags/'+name);lines=text.splitlines();need(len(lines)>=2,'capability_shape','_Axis/Flags/'+name)
            value=lines[0];when=parse_stamp(lines[1]);need(parse_stamp(self.sid)<=when<=now,'capability_time','_Axis/Flags/'+name)
            if name=='model':valid=bool(value.strip()) and value!='cleared'
            elif name=='host-storage':valid=value in ('atomic','serialized','unknown')
            else:valid=value in ('yes','no')
            need(valid,'capability_domain','_Axis/Flags/'+name)
            if name=='host-local-llm' and value=='yes':need(len(lines)==3 and lines[2]=='http://localhost:11434/v1','capability_shape','_Axis/Flags/'+name)
            else:need(len(lines)==2,'capability_shape','_Axis/Flags/'+name)
            values[name]=value
        policy=self.setting('Storage Policy')
        need((policy=='auto' or values['host-storage']=='serialized') and not (values['host-storage']=='atomic' and values['host-cloud-sync']=='yes'),'storage_ceiling','_Axis/Flags/host-storage')

    def check_starting_age(self):
        name='_Axis/Flags/starting'
        need(time.time()-self.path(name).stat().st_mtime<120,'starting_stale',name)

    def commit(self, log):
        need(self.state['phase']=='initialized','phase',self.owner_name)
        need(re.fullmatch(r'_Axis/Logs/\d{4}(?:\.\d{2}){5}\.\d{3}Z\.md',log) and log==self.state['starting_log'],'starting_log','_Axis/Logs')
        # A start that is slow but still owned (a long adoption, a busy host) renews its flag here and finishes; the
        # age check before publication still refuses a commit that stalls after this point.
        self.guard();self.renew('_Axis/Flags/starting',self.read('_Axis/Flags/starting'));self.check_starting_age()
        self.tracking(True);self.validate_capabilities()
        need(self.read(log)==f'Session Starting\n\nby: Main Agent\nsession: {self.sid}\n','starting_log',log)
        self.owner_update(phase='committing')
        versions=re.findall(r'^current-version: (\S+)$',self.read('_Axis/CHANGELOG.md',optional=True,limit=4194304) or '',re.M)
        version_line=('axis-version: '+versions[0]+'\n') if len(versions)==1 else ''
        _,started=self.record('Logs',lambda _:f'Session Started\n\nby: Main Agent\nsession: {self.sid}\n'+version_line)
        self.owner_update(started_log=started)
        self.clear_flag('project-overlay')
        self.write_flag('session-id',self.sid+'\n'+stamp()+'\n')
        self.verify_session_id()
        # Authority for this exception begins at verified publication and ends with this commit.
        self.published_takeovers=self.state.get('takeover',{})
        try:return self.finish_commit(started)
        finally:self.published_takeovers=()

    def finish_commit(self, started):
        self.guard()
        self.displacement_log_failures=[]
        # After confirmed publication a renewal cannot reclaim the old Main's authority.
        outcomes=self.sweep_outcomes={};took_over=self.took_over;survivors=[]
        for sid,target in self.state.get('takeover',{}).items():
            name='_Axis/Agents/'+sid+'.md'
            result=self.remove_session_record(name,3600,time.time(),target=target)
            row={'session':sid,'host':target['host'],'idle_seconds':target['idle_seconds'],'basis':target['basis']}
            if result=='removed_after_renewal':
                row['renewed']=True
                result='removed'
            outcomes[name]=result
            if os.path.lexists(self.root/name):
                survivors.append(row)
                if result=='removed':outcomes[name]='failed'
            elif result=='removed':took_over.append(row)
        self.clear_flag('starting');self.release_admission(lease=True)
        remaining=self.read('_Axis/Flags/starting',optional=True)
        need(remaining is None or remaining.splitlines()[:1]==['cleared'],'completion','_Axis/Flags/starting')
        self.verify_session_id();need(not (self.root/self.claim_name).exists(),'completion',self.claim_name)
        return {'status':'committed','session':self.sid,'started_log':started,'sweep':outcomes,'cleared':len(took_over),
                'took_over':took_over,'survivors':survivors,'displacement_log_failures':self.displacement_log_failures}

    def verify_session_id(self):
        name='_Axis/Flags/session-id';lines=self.read(name).splitlines()
        need(len(lines)==2 and lines[0]==self.sid,'completion',name)
        need(parse_stamp(self.sid)<=parse_stamp(lines[1])<=dt.datetime.now(dt.timezone.utc) and time.time()-self.path(name).stat().st_mtime<60,'completion',name)

    def close(self):
        if self.owner_fd is not None:os.close(self.owner_fd);self.owner_fd=None

class RecoveryLog(Startup):
    """Use the ordinary timestamp reservation before a new Main has a lease."""
    def __init__(self, root):
        ProjectFiles.__init__(self,root)

    def owner_check(self):
        self.merge_access()

    def write(self, session, who):
        body=f'Unfinished start cleared\n\nby: Axis startup\ncleared-session: {session}\nkilled-by: {who}\n'
        self.record('Logs',lambda _:body,bootstrap=True)


class Session(Startup):
    """Ordinary record creation after startup. The lease is the caller's own live, untombstoned Marker; there is no
    admission claim. Minting, claim, collision scan, exclusive create, read-back and Marker renewal are record()'s."""
    def __init__(self, root, session, proof=None):
        super().__init__(root);parse_stamp(session)
        self.state={'session':session,'phase':'session'};self.lease=None;self.own_stale=False
        # proof: (key, key file) of a command-line call, checked once by guard() with the Marker it reads (caller_proof);
        # None for a program that opens a Session in-process, as before.
        self.proof=proof

    def marker_body(self):return self.lease[0]

    def publish_session_id(self, staged, destination):
        # A running session refreshes its own flag under its lease; the start-up fence belongs to a start's commit.
        try:replace_shared(staged,destination)
        finally:staged.unlink(missing_ok=True)

    def guard(self, starting=True, foreign=True):
        self.merge_access()
        if self.exists('_Axis/Agents/'+self.sid+'.kill'):raise Fault('lease_killed',self.marker_name)
        text=self.read(self.marker_name,optional=True)
        need(text is not None,'lease_missing',self.marker_name)
        info=self.path(self.marker_name).stat();lines=text.splitlines()
        if self.lease is None:
            # Only this admission's writer may use its unfinished reservation.
            pending=getattr(self,'_pending_declaration',None)
            if pending:
                prefix,ready=pending
                need(text==prefix+ready and ready.startswith(SHARED_PREFIXES),'marker_mismatch',self.marker_name)
                lines=ready.splitlines()
            main=lines[:1]==['Main: session']
            if main:need(len(lines)==4 and lines[1]=='' and lines[2]=='session: '+self.sid and lines[3].startswith('host: ') and lines[3][6:].strip(),'marker_invalid',self.marker_name)
            else:need(bool(lines) and lines[0].startswith(SHARED_PREFIXES),'marker_invalid',self.marker_name)
            declared=declared_role()
            row=role_of_subject(lines[0] if lines else '')
            # A declared process writes only through its own role's session file; helpers it spawns keep their own.
            need(declared is None or row is declared or (row is not None and row['created_by']=='spawner'),'declared_role_mismatch',self.marker_name)
            if self.proof is not None:
                missing=caller_proof(self.root,self.sid,text,*self.proof)
                if missing:raise Fault('caller_unproven',self.marker_name,proof=missing)
            self.lease=(text,identity(info),main)
        need(text==self.lease[0] and identity(info)==self.lease[1],'marker_mismatch',self.marker_name)
        # The Tracking helper accepts a spawned seat's own stale Marker while it is present and untombstoned (checked above).
        if not (self.own_stale and not self.lease[2] and text.startswith(SPAWNED_PREFIXES)):
            need(time.time()-info.st_mtime<3600,'lease_stale',self.marker_name)
        if self.lease[2]:need(not self.foreign_mains(),'foreign_main','_Axis/Agents')

    def track(self, kind, scope, text, wait_minutes=None):
        """Append one current-time line to this session's telemetry, including its first line. With wait_minutes the line
        is `STATUS [{scope}] waiting until {time} {text}`; without a scope it takes the open INTENT's. A spawned seat's own
        line renews its own Marker at most once a minute, and its own stale Marker is accepted while present and untombstoned;
        a seat whose ID a present `continues:` Marker names is refused (retired_identity)."""
        need(kind in ('INTENT','STATUS','ASK','REPLY','DONE'),'tracking_type')
        need(wait_minutes is None or (kind=='STATUS' and type(wait_minutes) is int and 1<=wait_minutes<=1440),'tracking_wait')
        need(isinstance(text,str) and bool(text.strip()) and len(text.encode())<=4096 and not any(ord(c)<32 for c in text),'tracking_text')
        self.own_stale=True
        try:
            if scope is None and wait_minutes is not None:
                self.guard();scope=self.open_intent();need(scope is not None,'tracking_no_intent')
            need(isinstance(scope,str) and 0<len(scope)<=1024 and not any(c in scope for c in '\r\n[]'),'tracking_scope')
            if kind=='REPLY':
                pair=re.fullmatch(r're:(\S+) (\S+)',scope);need(pair is not None and scope.isascii(),'tracking_reply_scope')
                for part in pair.groups():
                    try:parse_stamp(part)
                    except Fault:raise Fault('tracking_reply_scope') from None
            self.guard();relative='_Axis/Tracking/'+self.sid+'.md';seat=self.lease[0].startswith(SPAWNED_PREFIXES)
            # A re-issued seat's old ID is never revived: a present Marker that `continues:` it retires it.
            heir=self.successor() if seat else None
            need(heir is None,'retired_identity','_Axis/Agents/'+str(heir)+'.md')
            if kind=='DONE' and seat:
                pending=self.unanswered_asks();need(not pending,'tracking_unanswered_ask',' | '.join(pending))
            path=self.path(relative,missing=True)
            fd=os.open(path,os.O_RDWR|os.O_APPEND|os.O_CREAT|os.O_NOFOLLOW,0o644)
            try:
                info=os.fstat(fd);regular(info,relative)
                if info.st_size:
                    os.lseek(fd,-1,os.SEEK_END);need(os.read(fd,1)==b'\n','tracking_partial_line',relative)
                self.guard();moment=dt.datetime.now(dt.timezone.utc);now=stamp(moment)
                if wait_minutes is not None:
                    text=f'waiting until {stamp(moment+dt.timedelta(minutes=wait_minutes))} {text}';need(len(text.encode())<=4096,'tracking_text')
                line=f'{now} - {self.sid} - {kind} [{scope}] {text}\n';raw=line.encode()
                write_fd(fd,raw);os.fsync(fd)
                need(identity(path.stat())==identity(info),'tracking_replaced',relative)
                os.lseek(fd,-len(raw),os.SEEK_END);need(os.read(fd,len(raw))==raw,'tracking_readback',relative)
                # Only this seat's own line renews only its own Marker; a missing or tombstoned one fails the guard below.
                lease=renew_own(self.root,self.sid,io=self) if seat else None
                self.guard()
                result={'status':'appended','path':relative,'timestamp':now,'type':kind}
                if lease is not None:result['lease']=lease
                return result
            finally:os.close(fd)
        finally:self.own_stale=False

    def successor(self):
        """The Session ID of a present Marker whose `continues:` line names this session, else None. A successor is
        minted after its seat, so only later IDs are read, 8 KB each, without following links."""
        folder=self.path('_Axis/Agents',kind='directory');line=re.compile(r'^continues: '+re.escape(self.sid)+r'[ \t]*\r?$',re.M)
        for entry in sorted(os.scandir(folder),key=lambda e:e.name):
            sid=entry.name[:-3]
            if not entry.name.endswith('.md') or not ID.fullmatch(sid) or sid<=self.sid or not entry.is_file(follow_symlinks=False):continue
            try:fd=os.open(entry.path,os.O_RDONLY|os.O_NOFOLLOW)
            except OSError:continue
            try:head=os.read(fd,8192).decode('utf-8','replace')
            finally:os.close(fd)
            if line.search(head):return sid
        return None

    def open_intent(self):
        """Scope of this session's latest INTENT that no later DONE of the same scope closed, or None."""
        mine=self.read('_Axis/Tracking/'+self.sid+'.md',optional=True,limit=16777216) or ''
        open_scopes={}
        for kind,scope in re.findall(r'^\S+ - '+re.escape(self.sid)+r' - (INTENT|DONE) \[([^\]\r\n]*)\]',mine,re.M):
            open_scopes.pop(scope,None)
            if kind=='INTENT':open_scopes[scope]=True
        return list(open_scopes)[-1] if open_scopes else None

    def unanswered_asks(self):
        """IDs of ASK lines addressed to this session by a live sender with no REPLY in this session's own file."""
        mine=self.read('_Axis/Tracking/'+self.sid+'.md',optional=True,limit=16777216) or ''
        answered=set(re.findall(r'^\S+ - '+re.escape(self.sid)+r' - REPLY \[re:(\S+ \S+)\]',mine,re.M));pending=[]
        for entry in sorted(os.listdir(self.path('_Axis/Tracking',kind='directory'))):
            sender=entry[:-3]
            if not entry.endswith('.md') or sender==self.sid or not ID.fullmatch(sender):continue
            marker='_Axis/Agents/'+sender+'.md'
            if self.exists('_Axis/Agents/'+sender+'.kill') or not self.exists(marker) or time.time()-self.path(marker).stat().st_mtime>=3600:continue
            text=self.read('_Axis/Tracking/'+entry,optional=True,limit=16777216) or ''
            for ts in re.findall(r'^(\S+) - '+re.escape(sender)+r' - ASK \[to:'+re.escape(self.sid)+r'\] ',text,re.M):
                if ts+' '+sender not in answered:pending.append(ts+' '+sender)
        return pending

    def memo(self, subject, content):
        need(isinstance(subject,str) and 0<len(subject)<=80 and subject.strip()==subject and not subject.endswith('.')
             and unicodedata.normalize('NFC',subject)==subject
             and not any(c in '/\\:*?"<>|' or unicodedata.category(c)=='Cc' for c in subject),'memo_subject')
        need(0<len(content.encode('utf-8'))<=65536,'record_size')
        self.guard();need(self.lease[2],'memo_main_only')
        self.path('_Memos',kind='directory')
        final,name=self.record('Memos',lambda _:content,memo_subject=subject)
        return {'status':'created','id':final,'path':name}

    def create(self, family, content):
        need(family in FAMILIES and family!='Status','family',family)
        need(family!='Agents' or content.startswith(SPAWNED_PREFIXES),'family',family)
        lines=content.split('\n')
        need(0<len(content.encode('utf-8'))<=65536,'record_size')
        need(len(lines)>=2 and lines[0].strip() and len(lines[0])<=80 and lines[1]=='' and '\r' not in lines[0],'record_shape')
        self.guard()
        # A spawned session creates only the record families its delegated row may add (its new-file folders under
        # _Axis/); its spawner writes every other record.
        subject=self.lease[0].split('\n',1)[0].strip()
        if subject.startswith(SPAWNED_PREFIXES):need(family in SPAWNED_FAMILIES.get(subject,()),'subagent_record',family)
        # 3.16: a helper-admitted session creates only its row's record families (its own Notes, Ideas and Logs).
        row=role_of_subject(subject);families=row['families'] if row else None
        spawn=family=='Agents' and row is not None and row['guard'] is not None and not row['guard']['block_spawn']
        if isinstance(families,tuple) and not spawn:need(family in families,'role_record',family)
        final,name=self.record(family,lambda _:content)
        return {'status':'created','id':final,'path':name}

# A seat's own lease and its spawner's stop. seat-lease.py exposes these two to checked-session.py and team-delegation.py;
# they live here because this helper imports no other file.
def renew_own(root, session_id, now=None, min_interval=60, *, io=None):
    """Renew a spawned seat's own Marker through the checked renewal (Session.renew: lease guard, read-back, same file,
    tombstone before and after) once it is min_interval seconds old by the clock `now` (default the host clock). io is the
    caller's own validated Session; without it a new one is opened, whose guard refuses a Marker an hour old. Never creates
    a Marker or renews a tombstoned one; Main and the other session roles keep their own lease rules and are refused.
    Returns 'renewed', 'fresh', 'missing', 'killed' or 'refused'."""
    if not (isinstance(session_id,str) and ID.fullmatch(session_id)) or type(min_interval) not in (int,float) or min_interval<0:return 'refused'
    marker='_Axis/Agents/'+session_id+'.md';kill='_Axis/Agents/'+session_id+'.kill'
    try:
        files=ProjectFiles(root);files.merge_access()
        if files.exists(kill):return 'killed'
        text=files.read(marker,optional=True)
        if text is None:return 'missing'
        if not text.startswith(SPAWNED_PREFIXES):return 'refused'
        clock=time.time() if now is None else float(now)
        if clock-files.path(marker).stat().st_mtime<min_interval:return 'fresh'
        session=io if io is not None else Session(root,session_id)
        if session.sid!=session_id:return 'refused'
        session.renew(session.marker_name,text)
        return 'killed' if files.exists(kill) else 'renewed'
    except FileNotFoundError:return 'missing'
    except Exception as error:
        code=getattr(error,'code',None)
        if code=='lease_killed':return 'killed'
        if code=='lease_missing' or (code=='missing_path' and getattr(error,'path',None)==marker):return 'missing'
        return 'refused'

MEMBER_SUBJECT_TAIL='Delegated Team member'  # team-delegation.py mints `{spawned prefix}Delegated Team member` Markers

def stop_seat(root, issuer, target, reason, now=None, *, member_of=None):
    """Write `_Axis/Agents/{target}.kill` (`killed-by: {issuer}`, the time, the reason) exclusively, only when the target's
    spawned-seat Marker names the issuer in its one `spawned-by:` line and is not a child-Team member's. With member_of the
    caller is the sponsor of that child Team and has proved it under the Team's lock; the target must be a member Marker
    minted for exactly that Team.
    The Marker stays. Returns 'stopped', 'already', 'missing', 'not-yours' or 'refused'."""
    if not all(isinstance(v,str) and ID.fullmatch(v) for v in (issuer,target)) or issuer==target:return 'refused'
    if member_of is not None and not (isinstance(member_of,str) and ID.fullmatch(member_of)):return 'refused'
    if not (isinstance(reason,str) and reason.strip() and len(reason.encode('utf-8'))<=2048
            and all(line.strip() and not any(ord(c)<32 or ord(c)==127 for c in line) and not line.startswith('killed-by:') for line in reason.split('\n'))):return 'refused'
    marker='_Axis/Agents/'+target+'.md';kill='_Axis/Agents/'+target+'.kill'
    try:
        files=ProjectFiles(root)
        if files.exists(kill):return 'already'
        text=files.read(marker,optional=True)
        if text is None:return 'missing'
        lines=text.splitlines()
        if not text.startswith(SPAWNED_PREFIXES):return 'not-yours'
        member=lines[0].split(': ',1)[-1]==MEMBER_SUBJECT_TAIL
        if member_of is not None:
            mine=member and [l for l in lines if l.startswith('delegated-team:')]==['delegated-team: '+member_of]
        # A child-Team member is stopped through its Team (team-delegation.py retire or replace, under the Team's lock and
        # with its retire record), never by a plain stop naming its sponsor (3.35; CHK-B2 R1).
        else:mine=not member and [l for l in lines if l.startswith('spawned-by:')]==['spawned-by: '+issuer]
        if not mine:return 'not-yours'
        when=stamp(None if now is None else dt.datetime.fromtimestamp(float(now),dt.timezone.utc))
        body=('killed-by: '+issuer+'\n'+when+'\n'+reason+'\n').encode('utf-8')
        try:fd=os.open(files.path(kill,missing=True),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
        except FileExistsError:return 'already'
        try:write_fd(fd,body)
        finally:os.close(fd)
        return 'stopped' if files.read(kill).encode('utf-8')==body else 'refused'
    except Exception:return 'refused'

class Admission(Startup):
    """3.16 declared-role admission. The helper checks the declaration against the User's surface table and writes the
    role's session file; it never takes Main's admission claim and never writes a Main Marker. An Observer writes nothing."""
    def __init__(self, root):
        super().__init__(root);self.state={'session':'','phase':'declared'}

    def owner_check(self):
        # No admission claim: record(bootstrap=True) re-checks merge state, then its own timestamp claim and tombstone.
        self.merge_access()

    def update_waiting(self):
        """True while _Axis/Updates/ holds a transaction that is not closed (completed, consumed, or rolled back and released). Names only."""
        if not os.path.lexists(self.root/'_Axis/Updates'):return False
        for entry in self.path('_Axis/Updates',kind='directory').iterdir():
            if entry.name in ('.gitkeep','operation.lck','.DS_Store') and entry.is_file() and not entry.is_symlink():continue
            if entry.is_symlink() or not entry.is_dir():return True
            if (entry/'completed.json').exists():continue
            view=self.root/'_Temp'/('Update-'+entry.name) if (entry/'recovery.json').exists() else entry
            try:names={p.name for p in view.iterdir()}
            except OSError:return True
            if 'consumed.json' in names or {'rollback.json','released.json'}<=names:continue
            return True
        return False

    def declared_version(self):
        path='_Axis/CHANGELOG.md'
        text=self.read(path,limit=4194304)
        versions=re.findall(r'^current-version: (\S+)$',text,re.M)
        need(len(versions)==1 and re.fullmatch(r'[0-9]+\.[0-9]{2}',versions[0]),'boot_version_unverified',path)
        return versions[0]

    def record_declared_start(self,result,version,prefix,ready):
        """Attach startup evidence only to the marker just created by this admission."""
        sid=result['session'];session=Session(self.root,sid,proof=(None,None))
        session._pending_declaration=(prefix,ready)
        session.guard()
        row=role_of_subject(ready.splitlines()[0])
        need(row and row['name']==result['role'] and row['name']!='Main','marker_mismatch',result['marker'])
        need(self.declared_version()==version,'boot_version_changed','_Axis/CHANGELOG.md')
        tracking=session.tracking(False)
        if tracking is not None:
            name,old,_=tracking
            need(not old,'already_initialized',name)
            line=stamp()+' - '+sid+' - Session start\n'
            line+=stamp()+' - '+sid+' - STATUS [session] Axis boot version: '+version+'\n'
            session.guard()
            fd=os.open(session.path(name,missing=True),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
            try:regular(os.fstat(fd),name);write_fd(fd,line.encode())
            finally:os.close(fd)
            need(session.read(name)==line,'tracking_readback',name)
        session.guard()
        _,started=session.record('Logs',lambda _:f"Session Started\n\nby: {result['title']}\nsession: {sid}\naxis-version: {version}\n")
        session.guard()
        need(self.declared_version()==version,'boot_version_changed','_Axis/CHANGELOG.md')
        # The pending first line cannot confer a lease, even if a process stopped after writing Tracking.
        marker=session.path(result['marker'])
        staged=marker.with_name('.opening-'+secrets.token_hex(16))
        fd=os.open(staged,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
        try:
            write_fd(fd,ready.encode())
            need(read_fd(fd,result['marker'])==ready.encode(),'marker_mismatch',result['marker'])
            staged_id=identity(os.fstat(fd))
        finally:os.close(fd)
        def before_publish():
            session.guard()
            need(not self.update_waiting(),'update_pending','_Axis/Updates')
            need(self.declared_version()==version,'boot_version_changed','_Axis/CHANGELOG.md')
            need(identity(staged.lstat())==staged_id and session.read(str(staged.relative_to(self.root)))==ready,
                 'marker_mismatch',result['marker'])
        replace_shared(staged,marker,before_publish)
        need(session.read(result['marker'])==ready and identity(marker.lstat())==staged_id,'marker_mismatch',result['marker'])
        result.update(started_log=started,boot_version=version)

    def admit(self, role, host, surface=None, cause='declared', legacy_channel=False, initial=None, *, effort=None, model=None, record_start=False):
        row=role_named(role)
        need(row is not None and row['name'] in DECLARABLE,'role_not_declarable',str(role))
        refusal = admission_floor(self.root, row['name'], effort, model)
        if refusal:
            return refusal
        declared=declared_role()
        need(declared is None or declared['file']==row['file'],'declared_role_mismatch','AXIS_ROLE')
        # The guardrails hook reads the launcher's AXIS_SURFACE; when it is set, it must name this declaration's surface.
        launched=os.environ.get('AXIS_SURFACE')
        need(launched is None or launched.strip()==surface,'declared_surface_mismatch','AXIS_SURFACE')
        need(isinstance(host,str) and host.strip()==host and 0<len(host)<=120 and all(ord(c)>=32 for c in host),'host')
        self.merge_access();scope=None
        # No declared role, an Observer included, is admitted while an update waits for adoption or a project file is still in
        # an earlier place (_Config/ or _Axis/, by the name it had there): a Main starts first and moves it into _Instructions/.
        need(not self.update_waiting(),'update_pending','_Axis/Updates')
        for name in PROJECT_FILES:
            for folder in ('_Config','_Axis'):
                old=folder+'/'+('INSTRUCTIONS.md' if name=='GUIDANCE.md' else name)
                need(not os.path.lexists(self.root/old),'project_files_unmoved',old)
        if cause=='declared':
            # Channel hosts keep the 3.15 Auxiliary declaration, with or without a surface, until Round B2 asks each chat its role.
            legacy=legacy_channel and row['name']=='Auxiliary'
            need((legacy and surface is None) or (isinstance(surface,str) and SURFACE_NAME.fullmatch(surface) is not None),'surface_name',str(surface))
            table=self.surfaces()
            # A host-bound row is refused before the legacy channel exception: no verified host declaration exists yet.
            need(surface not in self.bound,'surface_unverified',SURFACES)
            if surface in table:
                # 3.26: the row decides the profile. An Assistant declaration takes the row's profile; a declaration that
                # names the shared-channel profile (the older Group Agent) never reaches a private row.
                held,scope=table[surface]
                need(held is row or (held['file']==row['name']!=held['name']),'surface_mismatch',SURFACES);row=held
            else:need(legacy,'surface_missing',SURFACES)
        else:
            need(cause=='live-main' and row['name']=='Auxiliary' and surface is None,'cause',str(cause))
            # The claim steps down for a fresh Main, a recently active idle one, or the User's choice to join beside an idle one.
            need(bool(self.observed_mains()),'no_live_main','_Axis/Agents')
        # AXIS_ROLE names the admitted row, or the base row of an admitted shared-channel profile (the hook then holds the row's profile).
        need(declared is None or declared is row or declared['name']==row['file']!=row['name'],'declared_role_mismatch','AXIS_ROLE')
        # The guardrails hook reads only inside both the launcher's AXIS_READ_SCOPE and the live row; when it is set, it must name exactly this row's folders.
        pinned=os.environ.get('AXIS_READ_SCOPE')
        need(pinned is None or (scope is not None and sorted(f.strip() for f in pinned.split(','))==sorted(scope)),'declared_scope_mismatch','AXIS_READ_SCOPE')
        out={'role':row['name'],'title':row['title'],'surface':surface,'cause':cause,'read_scope':'project' if scope is None else list(scope),'role_file':'_Axis/Roles/'+row['file']+'.md'}
        if row['created_by']=='none':return dict(out,status='observer',writes=False)
        if record_start:version=self.declared_version()
        candidate=initial or stamp();parse_stamp(candidate)
        need(parse_stamp(candidate)<=dt.datetime.now(dt.timezone.utc),'timestamp_future')
        where=f'surface: {surface}\n' if surface else ('cause: legacy-channel\n' if cause=='declared' else 'cause: live-main\n')
        def live(value):
            return f'{row["subject"]}{host}\n\nsession: {value}\n{where}host: {host}\n'
        prefix='Opening: '+secrets.token_hex(16)+'\n' if record_start else ''
        final,name=self.record('Agents',lambda value:prefix+live(value),candidate,bootstrap=True)
        result=dict(out,status='admitted',session=final,marker=name)
        if record_start:
            try:self.record_declared_start(result,version,prefix,live(final))
            except (Fault,OSError,UnicodeError,ValueError,KeyError,TypeError) as error:
                raise Fault('opening_incomplete',name,session=final) from error
        return result

class Parser(argparse.ArgumentParser):
    # Exact option names (3.35): `--sess` is an argument error, not `--session`, so a host rule can match names exactly.
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('allow_abbrev', False);super().__init__(*args, **kwargs)
    def error(self, message):raise Fault('arguments')

def body_input(path):
    """Read a record body from a file or stdin, bounded, strict UTF-8; nothing is written before this succeeds."""
    try:
        if path is None:data=sys.stdin.buffer.read(65537)
        else:
            with open(path,'rb') as handle:data=handle.read(65537)
        return data.decode('utf-8')
    except (OSError,UnicodeError):raise Fault('body') from None

def print_admission(result, effort=None):
    if result['status'] == 'ask':
        result['message'] = ' '.join(takeover_question(m) for m in result['mains'])
        if effort_class(effort) == 'unknown':
            result['message'] += ' ' + UNKNOWN_EFFORT + '.'
    print(json.dumps(result, sort_keys=True))
    return REFUSED if result['status'] == 'refused' else 0


def main():
    engine=None
    view=None
    try:
        parser=Parser();parser.add_argument('--root',required=True);sub=parser.add_subparsers(dest='operation',required=True,parser_class=Parser)
        claim=sub.add_parser('claim');claim.add_argument('--initial',required=True);claim.add_argument('--host',required=True);claim.add_argument('--take-over',action='append',nargs='+',default=[]);claim.add_argument('--declared-role')
        claim.add_argument('--interaction', default='interactive', choices=('interactive','headless','channel','unknown','group'));claim.add_argument('--scheduled', action='store_true');claim.add_argument('--surface')
        clear=sub.add_parser('clear-start');clear.add_argument('--session',required=True)
        admit=sub.add_parser('admit');admit.add_argument('--role',required=True);admit.add_argument('--host',required=True);admit.add_argument('--surface');admit.add_argument('--cause',choices=('declared','live-main'),default='declared');admit.add_argument('--legacy-channel',action='store_true');admit.add_argument('--initial');admit.add_argument('--record-start',action='store_true')
        for command in (claim, admit):
            command.add_argument('--effort', action='append')
            command.add_argument('--model')
        for name in ('initialize','record-capabilities','commit','check-indexes'):
            command=sub.add_parser(name);command.add_argument('--session',required=True);command.add_argument('--owner',required=True)
            if name=='commit':command.add_argument('--starting-log',required=True)
            if name=='record-capabilities':command.add_argument('--observations',required=True)
        record=sub.add_parser('record');record.add_argument('--session',required=True);record.add_argument('--family',required=True);record.add_argument('--body-file')
        memo=sub.add_parser('memo');memo.add_argument('--session',required=True);memo.add_argument('--subject',required=True);memo.add_argument('--body-file')
        track=sub.add_parser('track');track.add_argument('--session',required=True);track.add_argument('--type',choices=('INTENT','STATUS','ASK','REPLY','DONE'));track.add_argument('--scope');track.add_argument('--text',required=True);track.add_argument('--wait-minutes')
        stop=sub.add_parser('stop');stop.add_argument('--session',required=True);stop.add_argument('--target',required=True);stop.add_argument('--reason',required=True)
        # The caller's proof for the session it names (caller_proof): Main's key file path, or a keyed seat's key.
        for command in (record, memo, track, stop):
            command.add_argument('--key');command.add_argument('--key-file')
        args=parser.parse_args()
        if args.operation=='clear-start':
            result=clear_start(args.root,args.session)
            print(json.dumps(result,sort_keys=True));return 0 if result['status']=='cleared' else 2
        portable_only = fcntl is None or not hasattr(os,'O_NOFOLLOW') or os.utime not in os.supports_fd
        if args.operation in ('claim', 'admit'):
            args.effort = deciding_effort(args.effort)
            role = (declaration(args.declared_role, os.environ.get('AXIS_ROLE')) if args.operation == 'claim'
                    else (role_named(args.role) or {}).get('name', args.role))
            can_take_over = (args.operation == 'claim' and role == 'Main' and not args.scheduled
                             and args.interaction in ('interactive', 'channel'))
            if args.operation == 'claim' and role != 'Main':
                result = admission_floor(args.root, role, args.effort, args.model)
                if not result:
                    result = {'status': 'declared', 'role': role}
                    notice = declared_notice(args.root)
                    if notice:
                        result['message'] = notice
                return print_admission(result)
            if can_take_over and (args.surface is not None or 'AXIS_SURFACE' in os.environ):
                named = [value.strip() for value in (args.surface, os.environ.get('AXIS_SURFACE')) if value is not None]
                need(all(named) and len(set(named)) == 1, 'declared_surface_mismatch', 'AXIS_SURFACE')
                surface_reader = SurfaceReader(args.root)
                hit = surface_reader.surfaces().get(named[0])
                need(named[0] not in surface_reader.bound, 'surface_unverified', SURFACES)
                can_take_over = hit is None or hit[1] is None
            if portable_only:
                result = admission_floor(args.root, role, args.effort, args.model, can_take_over=can_take_over)
                if args.operation == 'claim' and not (result and result['status'] == 'refused'):
                    view = MainActivity(args.root)
                    answers = takeover_answers(args.take_over)
                    view.prepare_claim(args.initial, args.host)
                    result, _, _ = view.takeover_decision(answers, can_take_over)
                    if result and view.clearance:result.update(view.clearance)
                if result:
                    return print_admission(result, args.effort)
        if portable_only:
            result={'status':'unavailable','code':'platform'}
            if view and view.clearance:result.update(view.clearance)
            print(json.dumps(result));return 3
        if args.operation=='track':
            wait=None
            if args.wait_minutes is None:need(args.type is not None and args.scope is not None,'arguments')
            else:
                need(re.fullmatch(r'[0-9]{1,4}',args.wait_minutes) is not None and args.type in (None,'STATUS'),'tracking_wait')
                wait=int(args.wait_minutes)
            engine=Session(args.root,args.session,proof=(args.key,args.key_file));print(json.dumps(engine.track(args.type or 'STATUS',args.scope,args.text,wait),sort_keys=True));return 0
        if args.operation=='stop':
            # The issuer's own lease must hold; stop_seat checks that the target's spawned-by: names the issuer.
            engine=Session(args.root,args.session,proof=(args.key,args.key_file));engine.guard()
            status=stop_seat(engine.root,args.session,args.target,args.reason)
            result={'status':status,'issuer':args.session,'target':args.target}
            if status in ('stopped','already'):result['path']='_Axis/Agents/'+args.target+'.kill'
            print(json.dumps(result,sort_keys=True));return 0 if status in ('stopped','already') else 2
        if args.operation=='memo':
            content=body_input(args.body_file);engine=Session(args.root,args.session,proof=(args.key,args.key_file))
            print(json.dumps(engine.memo(args.subject,content),sort_keys=True));return 0
        if args.operation=='record':
            content=body_input(args.body_file);engine=Session(args.root,args.session,proof=(args.key,args.key_file))
            print(json.dumps(engine.create(args.family,content),sort_keys=True));return 0
        if args.operation=='admit':
            engine=Admission(args.root);result=engine.admit(args.role,args.host,args.surface,args.cause,args.legacy_channel,args.initial,effort=args.effort,model=args.model,record_start=args.record_start)
            return print_admission(result)
        engine=Startup(args.root)
        if args.operation=='claim':
            result=engine.claim(args.initial,args.host,args.take_over,effort=args.effort,model=args.model,can_take_over=can_take_over)
        else:
            engine.load(args.session,args.owner,readonly=args.operation=='check-indexes')
            if args.operation=='initialize':result=engine.initialize()
            elif args.operation=='record-capabilities':result=engine.record_capabilities(args.observations)
            elif args.operation=='check-indexes':result=engine.check_indexes()
            else:result=engine.commit(args.starting_log)
        if args.operation == 'claim':
            if result['status'] == 'admitted' and effort_class(args.effort) == 'unknown':
                result['notices'] = [UNKNOWN_EFFORT]
            return print_admission(result, args.effort)
        print(json.dumps(result,sort_keys=True));return 0
    except (Fault,OSError,UnicodeError,ValueError,KeyError,TypeError) as error:
        result={'status':'error','code':'io_or_record','path':''}
        if isinstance(error,Fault):result.update(code=error.code,path=error.path,**error.details)
        activity=engine or view
        if activity and activity.clearance:result.update(activity.clearance)
        if engine and engine.took_over:result['took_over']=engine.took_over
        if engine and engine.displacement_log_failures:result['displacement_log_failures']=engine.displacement_log_failures
        if engine and 'failed' in engine.sweep_outcomes.values():result['sweep']=engine.sweep_outcomes
        print(json.dumps(result,sort_keys=True));return 2
    finally:
        if engine is not None:engine.close()

if __name__=='__main__':raise SystemExit(main())
