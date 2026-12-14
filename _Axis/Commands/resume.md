# ^resume
> **Purpose:** Pick up where project left off - load latest Snapshot, Tasks, recent Logs.

`^restore` means this Command. It reads this folder's records only: it never contacts a remote, takes in work from another copy, or checks the computer or folder.

1. **Sweep Trash.** Quietly sweep `_Trash/` per [Practices > Trash]: delete items 2 or more days old by their trash-date prefix, date any undated item, recreate `.gitkeep` if absent, and note the count removed below. If the host blocks deletion, remind User to empty `_Trash/` instead.

2. Read the last entry of `_Axis/SNAPSHOTS.md` and its detail file in `_Axis/Snapshots/` if any.

3. Read `_Instructions/TASKS.md` and identify Active and Blocked Tasks, including any `updated: Unknown` recency that needs review. When the selected work references an Initiative, load its current section under [Practices > Initiatives], check its Task link, and include its phase and next decision in the resume context. Do not load every Initiative or infer that a Snapshot overrides current Initiative state.

4. Read the Subjects of the five most recent Logs in `_Axis/Logs/`; lazy-load any body that looks decision-relevant.

5. Read [Practices > Followups] and the open queue. Include the first ten self-contained asks in its defined ordering. If more than ten are open, give the total and say `^followups` lists the complete queue.

6. Read [Practices > Reminders] and the open queue. Show due items first and the nearest upcoming items, up to ten total; report unverified time or malformed state honestly. If more remain, give the count and say `^reminders` lists the complete queue.

7. **Count this use.** Unless [Settings > Tracking] is `off`, append one Tracking line `STATUS [resume] ^resume ran`: `python3 _Axis/Resources/startup-state.py --root . track --session {Session ID} --key-file _Axis/Secrets/session-keys/{Session ID}.key --type STATUS --scope resume --text '^resume ran'`; without Python, append the same line with file tools and read it back. Write no Log for it.

8. Summarize in one glance: where the project left off; what is active/blocked; Follow-Ups; due/upcoming Reminders; Trash count; and anything else unresolved. Say whether the archive folder ([Settings > Archive Location]) is reachable on this computer. Never expose secret values/names, accounts, local paths, or host job IDs.

9. Propose the next 1-3 actions and wait for User direction. STOP.

Presentation follows `_Axis/Resources/Lifecycle-Presentation.md` > Compact notices. Preserve every required cause, disclosure and decision. This notice never creates another startup success banner or changes the booted role.
