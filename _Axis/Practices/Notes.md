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

Stamp line 1 `OBSOLETE - {subject}`, clipping the end to fit 80 characters. After the blank line insert `obsolete: {YYYY-MM-DD}; {reason}`, append `; replaced by Note {identifier}` if there is a replacement, and add a blank line. Keep the full subject in the receipt. Preserve the body except for audited link corrections. Where Git marks the Note as `text eol=lf`, use LF line endings for the Note and its hashes. Otherwise preserve its line endings. Move the Note to `_Axis/Notes/Archive/` under its own name. At Archiving Never, stamp it in place. Skip any file whose first line begins `OBSOLETE - ` in startup subjects, ordinary reading, searches and the Max Notes count. The survey reports how many stamped Notes remain in the live folder. Include them in history and retrieval searches. Never delete a Note.

Run `python3 _Axis/Resources/archive-storage.py --root . --session {session} note-retire --id {identifier} --reason "{reason}"`, adding `--replacement {identifier}` for a replacement. Report the retirement and reason in one line. If the session writer is unavailable, use the file-tools procedure.

With file tools only, take the archive lock or serialize writers under [Practices > Archiving > Moving into the Archive]. Check holds, the source, any replacement and the empty destination. Keep the original text for recovery and read any clipped subject from that copy. Write the stamped text to the Archive path, or in place at Never. For a move, adjust and record each affected relative link under [Practices > LinkMaintenance]. Read back the whole result. If the text differs beyond the intended edits, keep the source and stop.

Write the receipt Log by hand with the paths, full original subject, date, reason, replacement and link changes. Record the original hash if available. After verifying an Archive copy, remove the live source. If the tools cannot move or delete files to finish that move, stamp the live source in place with its original link destinations. Report that the live copy remains and give its exact path for the User to remove; restore that Note only after the live copy is gone. Log what you verified. Report that file tools alone cannot verify hashes or an atomic move and may change line endings.

## Restoring a Note

Only `^retrieve` restores a retired Note, including an archived Note at Archiving Never. Run `python3 _Axis/Resources/archive-storage.py --root . --session {session} note-restore --id {identifier}`. For a tracked archived Note, start with a clean staging area. Commit the staged move and its link corrections before staging the restored live Note and retrieval Log for the second commit. After an interruption retry the same command under the archive lock.

With file tools only, or for a hand-written receipt without hashes, use the same lock and checks. Find the retirement receipt in live or archived Logs and compare it with the retired text. For an archived Note, write the stamped copy to the empty live path with only the recorded link corrections reversed. Read it back, remove the archived source and record the reverse receipt. If the source cannot be removed, leave the live copy stamped and name the archived path for the User to remove. Wait for removal before continuing. Checkpoint a tracked move with its correction Logs. If your tools cannot make that commit, ask the User to make it before continuing.

Once the move is complete, or for a Note retired in place, restore the full subject and remove the inserted detail and blank line. Then read back the subject and compare it with the receipt's full subject. Compare the restored file's hash with the retirement Log's original hash using the same line endings. If either comparison differs, keep the recovery copy and report the difference. If either hash is unavailable, report that the restored bytes are unverified. Log the retrieval and the result of the comparison.

## Archiving Notes

When the live count exceeds **Max Notes**, Main moves the oldest excess Notes under [Practices > Archiving > Automatic Note Overflow]. Every other role asks Main instead (`^note` step 5).
