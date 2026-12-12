#!/usr/bin/env python3
"""Keep an enclosing Axis project's entry files out of a Subproject's Claude Code session.

Claude Code loads every CLAUDE.md from the working folder up to the root. A Subproject therefore also loads its
parent's CLAUDE.md, whose `@./AGENTS.md` import points at the parent's entry file outside the working folder: the host
asks "Allow external CLAUDE.md file imports?", and a yes loads the parent's protocol beside the child's. This program
writes `claudeMdExcludes` into the child's `.claude/settings.local.json`, naming each enclosing Axis project's
`CLAUDE.md` and `CLAUDE.local.md`, so the host skips them. The paths are absolute and belong to this computer, so they
go in the local settings file, which Git ignores, never in the shared `.claude/settings.json`.

  apply --root {child} --host {host} [--parent {folder}]... [--dry-run]
  check --root {child} --host {host} [--parent {folder}]...   (read-only; exit 0 present, 1 missing)

- Only host `claude` (or `claude-code`, the harness name `boot.py` takes) is acted on; any other host prints `skipped`
  and writes nothing.
- Without --parent, every ancestor of the child that carries the Standard Setup Anchors is named. A set-up that
  stages the child elsewhere (a split's scratch folder) passes the final parent folder with --parent.
- An existing settings file keeps every other key; only missing exclusion entries are added, and entries already
  there stay. A file that is not a JSON object, or a `claudeMdExcludes` that is not a list of strings, is left
  untouched and reported as held (exit 2). The file is rewritten with two-space indentation.
- Writes only `.claude/settings.local.json` inside --root. Prints one JSON line. Exit 0 done or nothing to do, 1 `check`
  found entries missing, 2 held. Standard library only.
"""
import argparse, json, os, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True

ENTRY = ('AGENTS.md', 'CLAUDE.md', 'GEMINI.md')
CORE = ('_Axis/MANIFEST.md', '_Axis/PRACTICES.md', '_Axis/RULES.md')
PROJECT = ('_Instructions/PROJECT.md', '_Config/PROJECT.md', '_Axis/PROJECT.md')
EXCLUDED = ('CLAUDE.md', 'CLAUDE.local.md')
KEY = 'claudeMdExcludes'


class Held(Exception):
    pass


def anchored(folder):
    """The Standard Setup Anchors of [Practices > Subprojects > Recognition Contract]."""
    return (all((folder / n).is_file() for n in ENTRY + CORE) and any((folder / n).is_file() for n in PROJECT)
            and (folder / '_Temp').is_dir())


def parents(root, given):
    if given:
        found = [Path(os.path.abspath(g)) for g in given]
        for p in found:
            if not p.is_dir():
                raise Held('parent folder is missing: ' + str(p))
        return found
    return [a for a in Path(os.path.abspath(root)).parents if anchored(a)]


def patterns(folders):
    out = []
    for folder in folders:
        # The host matches the path it loaded; name the spelling given and the resolved one when they differ.
        for base in dict.fromkeys((folder, folder.resolve())):
            for name in EXCLUDED:
                p = (base / name).as_posix()
                if p not in out:
                    out.append(p)
    return out


def load(path):
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise Held('settings file is not readable JSON: ' + type(e).__name__)
    if not isinstance(data, dict):
        raise Held('settings file is not a JSON object')
    return data


def plan(root, host, given):
    root = Path(os.path.abspath(root))
    if host not in ('claude', 'claude-code'):
        return root, None, [], [], 'skipped'
    target = root / '.claude' / 'settings.local.json'
    wanted = patterns(parents(root, given))
    if not wanted:
        return root, target, [], [], 'none'
    data = load(target)
    have = data.get(KEY, [])
    if not isinstance(have, list) or not all(isinstance(x, str) for x in have):
        raise Held(KEY + ' is not a list of strings')
    return root, target, wanted, [p for p in wanted if p not in have], 'ok'


def apply(root, host, given, dry=False):
    root, target, wanted, missing, state = plan(root, host, given)
    if state == 'skipped':
        return {'status': 'skipped', 'reason': 'host is not claude'}
    if state == 'none':
        return {'status': 'unchanged', 'reason': 'no enclosing Axis project'}
    if not missing:
        return {'status': 'unchanged', 'excludes': wanted}
    if dry:
        return {'status': 'would-add', 'add': missing}
    data = load(target)
    data[KEY] = list(data.get(KEY, [])) + missing
    target.parent.mkdir(exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix='.settings-', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    again = load(target).get(KEY, [])
    if any(p not in again for p in wanted):
        raise Held('readback does not show the exclusions')
    return {'status': 'applied', 'add': missing}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='command', required=True)
    for name in ('apply', 'check'):
        c = sub.add_parser(name)
        c.add_argument('--root', required=True)
        c.add_argument('--host', required=True)
        c.add_argument('--parent', action='append', default=[])
        if name == 'apply':
            c.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    try:
        if a.command == 'apply':
            result = apply(a.root, a.host, a.parent, a.dry_run)
        else:
            _, _, wanted, missing, state = plan(a.root, a.host, a.parent)
            result = {'status': 'present' if not missing else 'missing', 'add': missing} if state == 'ok' else {'status': state}
            print(json.dumps(result, sort_keys=True))
            return 1 if missing else 0
        print(json.dumps(result, sort_keys=True))
        return 0
    except (Held, OSError) as e:
        print(json.dumps({'status': 'held', 'reason': str(e)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
