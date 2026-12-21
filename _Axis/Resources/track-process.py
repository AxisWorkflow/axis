"""Optional process observation for one started line. Normal Tracking owns the write."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import runpy
import sys

sys.dont_write_bytecode = True


def process_start(pid):
    """UTC start time, to the second, only when the host can show it for this PID."""
    if os.name != 'posix' or not re.fullmatch(r'[1-9][0-9]{0,6}', pid):
        return None
    import subprocess
    try:
        probe = subprocess.run(['/bin/ps', '-p', pid, '-o', 'lstart='], env={'LC_ALL':'C', 'TZ':'UTC0'},
                               capture_output=True, timeout=2, check=True)
        _, month, day, clock, year = probe.stdout.decode('ascii').split()
        number = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split().index(month) + 1
        start = dt.datetime.fromisoformat(f'{year}-{number:02d}-{int(day):02d}T{clock}')
        return start.isoformat()+'Z'
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def with_process_start(scope, text):
    """Keep the handle unchanged so a legacy ended line can still name it."""
    if scope != 'started' and not text.startswith('[started] '):
        return text
    words = text.removeprefix('[started] ').split()
    if len(words) < 2 or words[0] not in ('process', 'monitor', 'task'):
        return text
    match = re.fullmatch(r'pid:([1-9][0-9]{0,6})(?:,port:[1-9][0-9]{0,6})?', words[1])
    if match:
        start = process_start(match[1])
        if start:
            tagged = f'{text} [pid-start={start}]'
            if len(tagged.encode()) <= 4096:
                return tagged
    return text


def record(root, session, text, key=None, key_file=None):
    """Check the caller before observing the process, then recheck on the standard write."""
    source = Path(__file__).with_name('startup-state.py')
    if source.is_symlink() or not source.is_file() or source.stat().st_nlink != 1:
        raise ValueError('tracking-helper-unavailable')
    state = runpy.run_path(str(source))
    engine = None
    try:
        engine = state['Session'](root, session, proof=(key, key_file))
        engine.own_stale = True
        engine.guard()
        if engine.marker_body().startswith(state['SPAWNED_PREFIXES']) and engine.successor() is not None:
            raise ValueError('retired_identity')
        if not re.fullmatch(r'(?:process|monitor|task) pid:[1-9][0-9]{0,6}(?:,port:[1-9][0-9]{0,6})? .+', text):
            raise ValueError('process-handle')
        if '[pid-start=' in text:
            raise ValueError('process-label')
        return engine.track('STATUS', 'started', with_process_start('started', text))
    except state['Fault'] as fault:
        raise ValueError(fault.code) from None
    finally:
        if engine is not None:
            engine.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False, description='Record a process start with the same proof as track. Pass --text \"{kind} {handle} {label}\" and --root . in the project. Use --key-file for Main or --key for a keyed seat.')
    for name in ('root', 'session', 'text', 'key', 'key-file'):
        parser.add_argument('--' + name, required=name in ('root', 'session', 'text'))
    args = parser.parse_args()
    try:
        print(json.dumps(record(**vars(args)), sort_keys=True))
    except (OSError, ValueError) as exc:
        code = str(exc) if isinstance(exc, ValueError) and re.fullmatch(r'[a-z_-]+', str(exc)) else 'process-tracking'
        print(json.dumps({'status': 'error', 'code': code}))
        raise SystemExit(2)
