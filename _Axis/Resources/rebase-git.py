#!/usr/bin/env python3
"""Construct a local, standalone replacement Git store. Never switch the source repository."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


def require(value, message):
    if not value:
        raise ValueError(message)


def git(repo, *args, data=None, env=None):
    clean = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    clean.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_NO_REPLACE_OBJECTS='1',
                 GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0', LC_ALL='C')
    clean.update(env or {})
    command = ['git', '-c', 'core.hooksPath=' + os.devnull, '-c', 'gc.auto=0',
               '-c', 'protocol.allow=never', '-c', 'protocol.file.allow=always', '-C', str(repo), *args]
    return subprocess.run(command, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          env=clean, check=True).stdout


def cutoff(value):
    require(re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value), 'supply one UTC date as YYYY-MM-DD')
    date = dt.date.fromisoformat(value)
    require(date <= dt.datetime.now(dt.timezone.utc).date(), 'future cutoff')
    return int(dt.datetime.combine(date, dt.time.min, dt.timezone.utc).timestamp())


def refs(repo):
    lines = git(repo, 'for-each-ref', '--format=%(refname) %(objectname)').decode().splitlines()
    return dict(line.split(' ', 1) for line in lines)


def tree(repo, revision):
    result = {}
    for line in git(repo, 'ls-tree', '-rz', revision).split(b'\0'):
        if line:
            meta, name = line.split(b'\t', 1)
            result[os.fsdecode(name)] = meta.split()
    return result


def projected_tree(repo, old, edits, index):
    base = git(repo, 'rev-parse', old + '^{tree}').decode().strip()
    if not edits:
        return base
    original = tree(repo, old)
    expected = dict(original)
    env = {'GIT_INDEX_FILE': str(index)}
    git(repo, 'read-tree', base, env=env)
    for path, edit in sorted(edits.items()):
        require(path and not path.startswith('/') and all(c not in ('', '.', '..', '.git') for c in path.split('/')), 'unsafe tree path')
        require(path in original, 'projected path absent in ' + old + ': ' + path)
        mode, kind, oid = original[path]
        require(kind == b'blob' and mode in (b'100644', b'100755') and oid.decode() == edit['before_oid'], 'tree preimage mismatch: '+path)
        if edit['after_hex'] is None:
            git(repo, 'update-index', '--force-remove', '--', path, env=env)
            del expected[path]
        else:
            blob = bytes.fromhex(edit['after_hex'])
            new_oid = git(repo, 'hash-object', '-w', '--stdin', data=blob).strip()
            git(repo, 'update-index', '--add', '--cacheinfo', mode.decode(), new_oid.decode(), path, env=env)
            expected[path] = [mode, kind, new_oid]
    result = git(repo, 'write-tree', env=env).decode().strip()
    require(tree(repo, result) == expected, 'projected tree differs from independent inventory')
    return result


def commit(repo, old, parents, tree_oid, boundary):
    raw = git(repo, 'cat-file', 'commit', old)
    if boundary is None and raw.startswith(('tree '+tree_oid+'\n').encode()) and re.findall(rb'^parent ([0-9a-f]+)$',raw.partition(b'\n\n')[0],re.M)==[p.encode() for p in parents]:
        return old
    header, sep, body = raw.partition(b'\n\n')
    lines = header.split(b'\n')
    require(not any(line.startswith((b'gpgsig', b'mergetag', b' ')) for line in lines), 'signed or extended commit needs a separate decision: '+old)
    meta = [line for line in lines if not line.startswith((b'tree ', b'parent '))]
    if boundary is not None:
        meta = [re.sub(rb' -?\d+ [+-]\d{4}$', f' {boundary} +0000'.encode(), line)
                if line.startswith((b'author ', b'committer ')) else line for line in meta]
        body = b'Axis retained boundary '+old.encode()+b'\n'
    payload=b'\n'.join([b'tree '+tree_oid.encode(), *(b'parent '+p.encode() for p in parents), *meta])+sep+body
    return git(repo,'hash-object','-w','-t','commit','--stdin',data=payload).decode().strip()


def project(source, plan, output):
    start = cutoff(plan['cutoff'])
    require(not output.exists() and not output.is_symlink() and not output.is_relative_to(source), 'choose an unused output outside the project')
    tips = refs(source)
    require(tips and tips == plan['refs'], 'empty repository or ref drift')
    require(all(n.startswith(('refs/heads/', 'refs/tags/')) for n in tips), 'unresolved auxiliary, remote-tracking or stash refs')
    head = git(source,'symbolic-ref','HEAD').decode().strip()
    require(head in tips, 'unborn or detached HEAD')
    graph = {}
    for row in git(source,'rev-list','--topo-order','--reverse','--timestamp','--parents','--branches','--tags').decode().splitlines():
        when, oid, *parents = row.split()
        graph[oid] = int(when), parents
    for oid,(when,parents) in graph.items():
        require(not any(when < start <= graph[p][0] for p in parents), 'clock-skew boundary at '+oid)
    peeled = {ref:git(source,'rev-parse',ref+'^{commit}').decode().strip() for ref in tips}
    keep={oid for oid,(date,_) in graph.items() if date >= start}
    edges={p for oid in keep for p in graph[oid][1] if p not in keep} | (set(peeled.values())-keep)
    require(set(plan['trees']) <= (keep|edges), 'unknown projected revision')
    # All visible revisions must be audited, including commits that leave no current record.
    require(set(plan['trees']) == (keep|edges), 'missing per-revision projection')
    with tempfile.TemporaryDirectory(dir=output.parent,prefix='.axis-git-project-') as tmp:
        stage=Path(tmp); work=stage/'source'
        git(stage,'clone','--local','--no-hardlinks','--no-checkout',str(source),str(work))
        mapped={}
        for oid,(_,parents) in graph.items():
            if oid not in keep|edges:continue
            projected=projected_tree(work,oid,plan['trees'][oid],stage/'index')
            newparents=[] if oid in edges else [mapped[p] for p in parents]
            mapped[oid]=commit(work,oid,newparents,projected,start if oid in edges else None)
            fields=git(work,'show','-s','--format=%T %P',mapped[oid]).decode().strip().split()
            require(fields==[projected,*newparents],'commit graph verification failed')
        dest=stage/'result.git'; git(stage,'init','--bare',str(dest)); newrefs={}
        for name,old in tips.items():
            replacement=mapped[peeled[name]]
            if old!=peeled[name]:
                raw=git(work,'cat-file','tag',old)
                require(raw.startswith(b'object '+peeled[name].encode()+b'\n'), 'nested tag requires a decision')
                if replacement!=peeled[name]:
                    require(b'-----BEGIN ' not in raw, 'signed tag requires a decision: '+name)
                    raw=raw.replace(b'object '+peeled[name].encode()+b'\n',b'object '+replacement.encode()+b'\n',1)
                    replacement=git(work,'hash-object','-w','-t','tag','--stdin',data=raw).decode().strip()
                else:replacement=old
            newrefs[name]=replacement
        # Pack from precisely the replacement tips. Stream to disk so repository size does not bound process memory.
        pack=stage/'reachable.pack'
        env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_NO_REPLACE_OBJECTS='1',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull)
        with pack.open('wb') as f:
            subprocess.run(['git','-C',str(work),'pack-objects','--stdout','--revs'],input=('\n'.join(newrefs.values())+'\n').encode(),stdout=f,env=env,check=True)
        with pack.open('rb') as f:
            subprocess.run(['git','-C',str(dest),'index-pack','--stdin'],stdin=f,stdout=subprocess.DEVNULL,env=env,check=True)
        for name,oid in newrefs.items():git(dest,'update-ref',name,oid)
        git(dest,'symbolic-ref','HEAD',head);git(dest,'fsck','--strict','--full')
        require(refs(dest)==newrefs and refs(source)==tips, 'tip drift during verification')
        dest.rename(output)
        return {'commits':mapped,'refs':newrefs,'unchanged':tips==newrefs}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('plan',type=Path);parser.add_argument('output',type=Path)
    opts=parser.parse_args()
    try: print(json.dumps(project(opts.source.resolve(),json.loads(opts.plan.read_bytes()),opts.output.absolute()),sort_keys=True))
    except (ValueError,KeyError,OSError,subprocess.CalledProcessError) as exc:parser.exit(1,'Rebase held: '+str(exc)+'\n')
