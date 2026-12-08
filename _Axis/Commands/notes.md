# ^notes
> **Purpose:** Review active Notes - surface salient guidance, renew aging facts, and retire outdated or incorrect Notes.

For `^notes obsolete {subject words or identifier}` or the same request in plain words, match live subjects or the exact ID. If several match, ask which one. If none match, report that. For one match follow [Practices > Notes > Retiring a Note] and STOP.

1. Read [Practices > Notes] and [Practices > Archiving]. Read the current Project, Plan, Tasks summary, and latest Snapshot needed to judge relevance.

2. Inventory `_Axis/Notes/` by filename timestamp, Line-1 Subject, size, and word count before loading bodies. If there are no live Notes, say so and STOP.

3. Read each live Note and classify it as `Salient`, `Current`, `Review`, `Superseded` or `Obsolete` under [Practices > Notes > Review and Salience]. Age is a review signal only.

4. Resolve conflicts by subject and meaning. Apply [Practices > Notes > Retiring a Note] to each Superseded or Obsolete Note. Flag any uncertain facts for User.

5. Present one concise table ordered by action need, then salience, then newest first. Show timestamp, Subject, classification, reason, and proposed action. Distinguish completed retirements from proposals awaiting User. Do not add a priority field to Note files.

6. Ask User which remaining proposals to apply:
	- a. Keep - make no change.
	- b. Renew - after User confirms the content is still accurate and salient, rename the Note to a current timestamp under [Practices > Notes].
	- c. Update - create a new Note with the corrected content through `^note`.

7. Apply only approved renewals and updates. For every rename, prevent collisions, preserve the body, and verify the old path is absent and the new path exists.

8. If the resulting active count exceeds [Settings > Max Notes], follow [Practices > Archiving > Automatic Note Overflow]. Then summarize the salient Notes that should guide current work and any uncertain Note User left unresolved.

9. Log one Event for the review with counts by classification, approved actions, retirements and declined proposals, and verification results. Do not copy full Note bodies into the Log. STOP.
