# Notes
> **Purpose:** Define how to write, contextualize, renew, and archive Notes.

Notes are used for short-term reference to track/remember:

- special instructions
- ad-hoc preferences
- ad-hoc settings
- deadlines
- reminders
- facts that can go stale
- etc.

Notes have a body length limit (≤ 250 words) to economize on context. A live Note carries no fields, so its filename timestamp is the only record of when its content was true - and both precedence (a newer Note wins) and active-history selection read it. Revise a Note by writing a new one that supersedes it, or by renaming it to a current timestamp; never leave revised content sitting under an old timestamp. The User may edit a live Note directly, so treat a Note the User has touched as content whose timestamp is only approximate.

For the startup Notes index, use [Start-Session] item 13: live Notes only, newest first by filename, up to 200 characters of each Line 1, never more than Max Notes. Check any unreadable entries before relying on them.

**Contextualizing Notes:**

Consider each new Note in the context of the project. If making a new Note implies something important for the project, then surface that issue immediately with the User and suggest how to incorporate it into the project.

For example, if a Note says something like:

> `Use FedEx for all shipping.`

Then think through the implications of how the project would use that information (e.g., perhaps you should check if FedEx can actually ship the size of items required for the project; or perhaps the project needs to find a specialized shipper for the over-sized items).

## Review and Salience

`^notes` reviews every active Note against the current Project, Plan, Tasks, and latest Snapshot. Its classifications are derived review findings, not fields added to the Note:

- `Salient` materially affects active work, a live decision, an upcoming deadline, or a recurring User preference.
- `Current` remains accurate and useful without presently driving work.
- `Review` may be aging, ambiguous, or disconnected from current work.
- `Superseded` has been replaced or contradicted by newer durable state.
- `Obsolete` concerns a condition that demonstrably ended.

Recency carries weight because a newer Note wins when meanings conflict. A Note older than 30 days deserves review, but age alone never expires it. Renew an old Note only after confirming it is still accurate and important; the new timestamp means it was revalidated now. When its content changed, save the correction through `^note`.

Do not add numeric priority or review fields to Notes. Keep their record shape small; `^notes` orders its report by action need, salience, and recency.

## Retiring a Note

Main alone retires a live Note. Retire it at once on User's word or when a newer Note, User's statement in the conversation or a decided record plainly contradicts it. In every other case Main asks first. At Restricted Permissions Main always asks first, even on a direct request. Age alone never warrants retirement. Other roles propose the Note, reason and any replacement to Main through their role's shared-write route.

Stamp line 1 `OBSOLETE - {subject}`, clipping the end to fit 80 characters. After the blank line insert `obsolete: {YYYY-MM-DD}; {reason}`, append `; replaced by Note {identifier}` if there is a replacement, and add a blank line. Preserve the body and its line endings. The Note moves to the archive folder under its own name; at Archiving Never it stays in place, stamped. Skip any file whose first line begins `OBSOLETE - ` in startup subjects, ordinary reading, searches and the Max Notes count. The survey reports how many stamped Notes remain in the live folder. Include them in history and retrieval searches. Never delete a Note.

Run `python3 _Axis/Resources/archive.py --root . note-retire --session {session} --id {identifier} --reason "{reason}"`, adding `--replacement {identifier}` for a replacement. Report the retirement and reason in one line. Without Python, stamp the Note by hand, move it under [Practices > Archiving], read back the result and Log the paths, full original subject, reason and replacement.

## Restoring a Note

Only `^retrieve` restores a retired Note, including one stamped in place at Archiving Never. Run `python3 _Axis/Resources/archive.py --root . note-restore --session {session} --id {identifier}`. It brings the Note back, restores the full subject and removes the inserted detail and blank line. Without Python, do the same by hand, compare the restored subject with the retiring Log's full subject and Log the result.

## Archiving Notes

When the live count exceeds **Max Notes**, Main moves the oldest excess Notes to the archive folder under [Practices > Archiving]. Every other role asks Main instead (`^note` step 5).
