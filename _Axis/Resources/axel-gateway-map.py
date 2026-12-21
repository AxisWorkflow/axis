#!/usr/bin/env python3
"""Operator-only mapping changes on the dedicated gateway. New and replacement routes start pending."""
import argparse
from contextlib import contextmanager
import copy
import fcntl
import importlib.util
import json
import re
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
loader = importlib.util.spec_from_file_location("axel_host", Path(__file__).with_name("axel-host.py"))
api = importlib.util.module_from_spec(loader)
loader.loader.exec_module(api)
need = api.need


@contextmanager
def locked(directory):
    # Independent handle to a stable inode; atomic registry replacement never replaces the lock.
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield fd
    finally:
        os.close(fd)


def plain_json(data):
    return (json.dumps(data, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode()


def preserve(path, data):
    """An interrupted exclusive backup must never count as a verified preimage."""
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".backup-", delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(plain_json(data))
            out.flush()
            os.fsync(out.fileno())
            try:
                os.link(tmp, path)
            except FileExistsError:
                need(api.read_private(path.parent, path.name) == data, "registry-backup-conflict")
        finally:
            tmp.unlink(missing_ok=True)


def alias(value):
    need(isinstance(value, str) and api.routing.ALIAS.fullmatch(value), "route-alias")
    return value


def edited(before, request):
    need(type(request) is dict and request.get("action") in ("bind", "remap", "unbind", "enroll", "suspend", "history"), "mapping-action")
    action = request["action"]
    required = {"action"}
    if action != "bind":
        required.add("old_route")
    if action in ("bind", "remap"):
        required |= {"binding", "driver"}
    if action == "history":
        required |= {"enabled", "originals", "private_backup"}
    need(set(request) == required, "mapping-fields")
    new = copy.deepcopy(before)
    # Retiring an alias prevents a later return to a previous mapping from reviving its pins.
    retired = new.setdefault("retired_aliases", [])
    need(isinstance(retired, list) and all(alias(x) for x in retired) and len(set(retired)) == len(retired),
         "retired-aliases")
    bindings = new["bindings"]["routes"]
    if action == "history":
        old = alias(request["old_route"])
        previous = new["routes"].get(old)
        route = api.LocalBindings(new["bindings"]).routes.get(old)
        need(previous and route and previous["mode"] in ("reviewed", "trial")
             and route["qualified"] and route["transport"] in ("email", "whatsapp")
             and route["audience"] == "private" and route["authors"] == [route["project"]]
             and "plugin" not in previous, "history-private-route-required")
        need(all(type(request[k]) is bool for k in ("enabled", "originals", "private_backup")), "history-options")
        if request["enabled"]:
            previous["history"] = dict(schema="axis.channel-history/v1", project=route["project"],
                                       binding=route["pin"], originals=request["originals"],
                                       private_backup=request["private_backup"])
        else:
            need(not request["originals"] and not request["private_backup"], "history-options")
            previous.pop("history", None)
    if action in ("enroll", "suspend"):
        old = alias(request["old_route"])
        previous = new["routes"].get(old)
        matches = [r for r in bindings if r["route"] == old]
        need(previous and len(matches) == 1, "unknown-mapping")
        if action == "enroll":
            need(previous["mode"] == "pending" and previous.get("project_grants") == 1, "fresh-enrollment-required")
            previous["mode"] = "reviewed"
            matches[0]["qualified"] = True
        else:
            need(previous["mode"] in ("pending", "reviewed", "trial"), "route-already-stopped")
            previous["mode"] = "unavailable"
            matches[0]["qualified"] = False
    if action in ("unbind", "remap"):
        old = alias(request["old_route"])
        previous = new["routes"].get(old)
        need(previous and previous["mode"] in ("pending", "unavailable"), "pause-drain-and-fence-old-route")
        need(len([r for r in bindings if r["route"] == old]) == 1 and old not in retired, "mapping-conflict")
        bindings[:] = [r for r in bindings if r["route"] != old]
        del new["routes"][old]
        retired.append(old)
    if action in ("bind", "remap"):
        row = request["binding"]
        need(type(row) is dict, "binding-fields")
        name = alias(row.get("route"))
        need(name not in new["routes"] and name not in retired, "new-route-identity-required")
        need(row.get("qualified") is False and row.get("project") in new["projects"] and
             isinstance(row.get("authors"), list) and all(p in new["projects"] for p in row["authors"]),
             "pending-registered-project-required")
        transport = row.get("transport")
        need(api.driver_available(transport, request["driver"]), "driver-unavailable")
        bindings.append(copy.deepcopy(row))
        new["routes"][name] = {"mode": "pending", "service": "local-operator", "driver": request["driver"], "project_grants": 1}
    parsed = api.LocalBindings(new["bindings"])
    need(set(parsed.routes) == set(new["routes"]) and not set(retired).intersection(parsed.routes),
         "registry-mapping-conflict")
    need(len(plain_json(new)) <= 131072, "registry-size")
    return new


def change(host, request, expected=None):
    with locked(host.directory) as directory_fd:
        before = host.registry()
        # Compare the inputs before validating the transition, including on retries after a lost reply.
        proof = api.digest(["axis.gateway-map/v2", before, request])
        if expected is not None:
            need(expected == proof, "mapping-preview-stale")
        after = edited(before, request)
        action = request["action"]
        if action in ("bind", "remap", "enroll"):
            name = request["old_route"] if action == "enroll" else request["binding"]["route"]
            if after["routes"][name]["driver"] == "gmail-web/v1":
                host.gmail_binding(after, name)
        result = {"preview": proof, "action": request["action"],
                  "old_route": request.get("old_route"), "new_route": request.get("binding", {}).get("route"),
                  "project": request.get("binding", {}).get("project"), "status": "preview"}
        if action == "history":
            name = request["old_route"]
            route = api.LocalBindings(after["bindings"]).routes[name]
            grant = after["routes"][name].get("history")
            if grant:
                host.storage_grants(after, name, route, grant)
            result.update(project=route["project"], binding=route["pin"], enabled=bool(grant),
                          originals=request["originals"], private_backup=request["private_backup"],
                          requires_route_review=True)
        if expected is None:
            return result
        backup_name = "registry-before-" + api.digest(before) + ".json"
        preserve(host.directory / backup_name, before)
        os.fsync(directory_fd)
        with tempfile.NamedTemporaryFile(dir=host.directory, prefix=".registry-", delete=False) as out:
            tmp = Path(out.name)
            try:
                out.write(plain_json(after))
                out.flush()
                os.fsync(out.fileno())
                need(api.read_private(host.directory, "registry.json") == before, "mapping-preview-stale")
                os.replace(tmp, host.directory / "registry.json")
                os.fsync(directory_fd)
            finally:
                tmp.unlink(missing_ok=True)
        need(host.registry() == after, "registry-readback")
        return dict(result, status="applied", backup=backup_name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-dir", type=Path, required=True)
    parser.add_argument("command", choices=("status", "preview", "apply"))
    parser.add_argument("--expected")
    args = parser.parse_args()
    try:
        need((args.command == "apply") == bool(args.expected), "mapping-preview-required")
        host = api.Host(args.host_dir)
        if args.command == "status":
            registry = host.registry()
            bindings = api.LocalBindings(registry["bindings"])
            result = {"routes": [{"route": name, "channel": row["transport"], "project": row["project"], "binding": row["pin"],
                                  "mode": registry["routes"][name]["mode"]}
                                 for name, row in sorted(bindings.routes.items())]}
        else:
            result = change(host, api.routing.read_json(sys.stdin), args.expected)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (ValueError, OSError, KeyError, TypeError, api.Error) as error:
        reason = str(error)
        if not isinstance(error, api.Error) or not re.fullmatch("[a-z0-9-]{1,80}", reason):
            reason = "mapping-unavailable"
        print(json.dumps({"status": "held", "reason": reason}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
