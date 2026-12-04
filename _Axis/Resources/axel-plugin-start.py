#!/usr/bin/env python3
"""The `start:` step of a shipped connector Plugin: one line on what this project can see of its route.

It reads only `_Axis/SURFACES.md` and starts nothing. The route's registration and its service live in the
operator's private service directory, which a project cannot read; the operator checks them with
`axel-host.py status ROUTE`.
"""
from pathlib import Path
import sys as _bytecode_sys; _bytecode_sys.dont_write_bytecode = True  # never write bytecode beside a Plugin's files: it would change the Plugin's fingerprint


def main(root, plugin, channel):
    try:
        text = (Path(root) / "_Axis/SURFACES.md").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        text = ""
    grants = sorted({line.split()[5] for line in text.splitlines()
                     if line.startswith("axel-operation/v1 ") and len(line.split()) == 7})
    seen = ("operations granted here: " + ", ".join(grants)) if grants else "no route operation granted here yet"
    print(plugin + ": on for " + channel + "; " + seen + "; the operator checks the route and its service with "
          "axel-host.py status ROUTE")
    return 0
