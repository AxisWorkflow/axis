# ^onboard
> **Purpose:** Guide a new User through a five-minute tour - one Note, one Idea, one project report.

For `^onboard setup` or an explicit request for guided Project, Plan and Tasks, load [Guided Project](../Resources/Guided-Project.md) only after User selects it, then STOP when it returns. If that resource is unavailable, say so and offer the existing tour or `^plan`; do not claim guided setup ran. For bare `^onboard`, mention the optional setup route while offering the tour below; follow it only if selected. Declining loads no guided procedure.

1. Offer the tour in two lines: you will capture one Note, one Idea, and write the project's first project report - about five minutes, and everything lands in the project for keeps. If User declines: STOP.

2. Note. Explain in one line: a Note is a short-term fact the project should remember between sessions. Ask User for one real fact worth keeping (a deadline, a preference, a constraint). Save it per [Practices > Notes], and tell User where it landed (`_Axis/Notes/`).

3. Idea. Explain in one line: an Idea is a speculative thought to revisit as the project evolves. Ask User for one. Save it per [Practices > Ideas], and mention that `^ideas` reviews them later.

4. Status. Write the project's first project report under [Practices > Memos > Project report], and present the link.

5. Close with a 3-line hint card:
	- Type `^help` to list all commands (and `^dashboard` for the live overview).
	- Drop new files into `_Inbox/` and Main Agent files them where they belong; Wiki-only sources may go straight to `_Wiki/_Inbox/`; keep untouchable originals outside the project.
	- Ask for a Plan (`^plan`) or the Wiki (`^wiki`) whenever you are ready.

6. Log one Event for the tour. STOP.
