#!/usr/bin/env python3
"""A seat's own lease and its spawner's stop. Python standard library only.

Loaded with importlib by checked-session.py and team-delegation.py. The two functions live in startup-state.py beside
this file, which imports no other file and uses them for its Tracking helper and its `stop` operation; this module
exposes the same functions, bound to the caller's loaded startup-state module when it passes one to bind().

renew_own(root, session_id, now=None, min_interval=60, *, io=None)
    Renews the caller's own spawned-seat Marker through the checked renewal once it is min_interval seconds old by the
    clock `now`; io is the caller's own validated Session. Never creates a Marker or renews a tombstoned one; Main and
    the other session roles are refused. Returns 'renewed', 'fresh', 'missing', 'killed' or 'refused'.

stop_seat(root, issuer, target, reason, now=None, *, member_of=None)
    Writes `_Axis/Agents/{target}.kill` (`killed-by: {issuer}`, the time, the reason) only when the target's Marker names
    the issuer in its one `spawned-by:` line and is not a child-Team member's, or, with member_of, when the caller is that
    child Team's sponsor and the target a member Marker minted for it. Returns 'stopped', 'already', 'missing', 'not-yours' or 'refused'.
"""
import importlib.util
from pathlib import Path

_START = []


def bind(module):
    """Use the caller's loaded startup-state module instead of loading another copy."""
    _START[:] = [module]


def _start():
    if not _START:
        spec = importlib.util.spec_from_file_location('axis_seat_lease_start', Path(__file__).with_name('startup-state.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _START.append(module)
    return _START[0]


def renew_own(root, session_id, now=None, min_interval=60, *, io=None):
    return _start().renew_own(root, session_id, now, min_interval, io=io)


def stop_seat(root, issuer, target, reason, now=None, *, member_of=None):
    return _start().stop_seat(root, issuer, target, reason, now, member_of=member_of)
