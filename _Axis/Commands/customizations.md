# ^customizations
> **Purpose:** List this project's Customizations with their state; scan for new ones; enable, disable or remove one.

1. Main Agent only. <!-- BEGIN GENERATED: role-gate customizations -->An Auxiliary Agent or Assistant lists only, and STOPs; an Assistant on a shared channel or Observer tells User to ask Main and STOPs.<!-- END GENERATED: role-gate customizations -->

2. Load [Practices > Customizations]. Without Python, follow it by hand and treat none as enabled until its fingerprint is compared.

3. By the text after `^customizations`:
- Nothing: run `python3 _Axis/Resources/plugins.py customizations list` and show one row per Customization: name, what it replaces, state (on; found, not enabled; waiting for the owner's yes; changed; in conflict; not supported; refused; malformed). STOP.
- `scan`: run `plugins.py customizations scan --session {Session ID}`, then list.
- `enable {name}`: follow [Practices > Customizations > Enabling]; enable only on the owner's yes in this conversation; `plugins.py` cannot check what was said.
- `disable {name}`: on the owner's word, run `plugins.py customizations disable {name} --session {Session ID}`.
- `remove {name}`: confirm with the owner as for a deletion, then run `plugins.py customizations remove {name} --session {Session ID}`.

4. Log one Event naming the Customization and the change, quoting the owner's words; for `enable` it is the Log of the enabling step. Reply with the new state in one line. STOP.
