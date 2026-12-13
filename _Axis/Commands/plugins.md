# ^plugins
> **Purpose:** List this project's Plugins with their state; scan for new ones; enable, disable or remove one.

1. Main Agent only. <!-- BEGIN GENERATED: role-gate plugins -->An Auxiliary Agent or Assistant lists only, and STOPs; an Assistant on a shared channel or Observer tells User to ask Main and STOPs.<!-- END GENERATED: role-gate plugins -->

2. Load [Practices > Plugins]. Without Python, follow it by hand: read `_Axis/PLUGINS.md` and the folders, and treat none as enabled until its fingerprint is compared.

3. By the text after `^plugins`:
- Nothing: run `python3 _Axis/Resources/plugins.py list` and show one row per Plugin: name, shipped or own, kind, state (on; found, not enabled; not enabled on this computer; waiting for the owner's yes; changed; malformed; listed but missing) and its settings. STOP.
- `scan`: run `plugins.py scan --session {Session ID}`, then list as above, naming what was added or dropped.
- `enable {name}`: follow [Practices > Plugins > Enabling]. Ask the owner, and enable only on the owner's yes in this conversation; `plugins.py` cannot check what was said. A Plugin approved on another computer is enabled here the same way; the owner's yes adds this computer.
- `disable {name}`: on the owner's word, run `plugins.py disable {name} --session {Session ID}`.
- `remove {name}`: confirm with the owner as for a deletion, then run `plugins.py remove {name} --session {Session ID}`. A shipped Plugin is turned off instead.

4. Log one Event naming the Plugin and the change, quoting the owner's words; for `enable` it is the Log of step 2 in [Practices > Plugins > Enabling]. Reply with the new state in one line. STOP.
