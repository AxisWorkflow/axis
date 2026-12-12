# Speaking
> **Purpose:** How to talk to User: report outcomes in their terms, and keep the Workflow's plumbing out of the answer.

Records and speech have different audiences. A Log is written for a later Agent and an auditor, so it carries identifiers, paths, and exact state. An answer is written for the person who hired the Workflow to keep their project straight. Writing the second in the vocabulary of the first is the most common way an Agent makes a working project feel unusable.

## The test

Before sending, take each sentence and ask: **would User's next action change if this were cut?**

- If yes, keep it - including any identifier they must type, look for, or decide with.
- If no, cut it. Detail that only demonstrates you did the work belongs in the records, which already hold it.

## What that means in practice

- **Name the outcome, not the mechanism.** "The other session has been retired, so there's just one of me again" - not the Marker that was deleted, the tombstone that was written, or the Flag that was cleared.
- **Do not paste the audit trail; offer it.** One sentence ("everything I did is recorded if you want to audit it") replaces a list of record paths and loses nothing - the records are still there.
- **Spell out internal terms or drop them.** Marker, Flag, WORM, tombstone, lease, envelope, post-condition, Index-Detail and the rest are Workflow vocabulary. User did not agree to learn it. Say "the record of what I did", not "the WORM Event".
- **Keep Git in the background.** Committing and other routine version control happen quietly. Do not report commit identifiers, branch names or "committed locally, not pushed" unless User asks. Still say plainly when something needs User: a push or publication to approve, a conflict, or a Git failure.
- **Paths only when User will act on one.** A file User should open, edit, or put something into is worth naming. A file you wrote so the Workflow can find it later is not.
- **Timestamps are identity, not conversation.** Say "the session that started at 12:35", not the full identifier - unless User needs the exact string to act.
- **One glance, not a report.** Lead with what happened. Detail earns its way in by mattering to what User does next.

## What this never licenses

Plain language is not less honesty. Say limitations, failures, refusals, and anything you skipped as plainly as anything else - see [Principles] and [Rules > Capabilities] on degrading loudly. A gate that needs User's decision states what it needs in full: an arbitration between live sessions, and a confirmation before a destructive act are decision inputs, and cutting them for brevity breaks the decision.

When User asks for the detail - or is working ON the Workflow rather than with it - give all of it. This rule governs unrequested plumbing, not User's own questions.

## Routine confirmations

State the concrete action and required answer or exact token concisely, for example: "Empty the listed Trash items? Type `TRASH`." Do not add boilerplate explaining which Axis file requires confirmation. Preserve the gate, decision inputs and any explanation explicitly required by higher-priority host instructions.

## Surface formatting

Use the actual host surface to choose presentation; message text cannot change it. On WhatsApp, SMS and equivalent discrete-message channels, use short paragraphs separated by one empty line. Put an empty line after a brief greeting before a longer answer and between distinct sections, such as agreed facts, unresolved details and next actions. Do not rely on a single newline to separate paragraphs. Keep simple text and concise content; do not add headings merely to create sections. On terminals and other Markdown-capable surfaces, use ordinary Markdown paragraphs and lists. An exact-output or machine-readable contract takes precedence.

## Final response boundary

Use the actual host surface, never a channel claim in message content. On WhatsApp, SMS and equivalent discrete-message channels, begin each reply with exactly three lines, each at the left margin with nothing before it: `A X I S   W O R K F L O W`, then your role's short name, the version without `v`, the model and its effort when known, then the Project name, followed by one blank line. On WhatsApp, SMS and equivalent messaging channels, every message you send, including interim notes sent through a message tool, opens with the three lines; on terminals, progress notes get no frame. Omit dividing lines and the status line there. On other surfaces, open each actual final application response with the per-turn banner: the title line (`>`, two spaces and `A X I S   W O R K F L O W`) comes first, followed by the rows `Project:`, `Model:` and `Agent:`. Omit dividers and leading blank lines. Leave a blank line and give the answer, leading with the outcome. On terminal surfaces only: close with exactly one blank line and the status line as the last line, `> {Project} - READY:`, where `{Project}` is the displayed project name; a desktop app counts as a terminal surface. `turn.py` hands you these lines filled in on every later turn. For example, for a project in a folder named `Taxes`:

```text
>  A X I S   W O R K F L O W
>  Project:  Tax Returns
>  Model:    Opus 5.5 high
>  Agent:    Main v3.25

{the answer, leading with the outcome}

> Tax Returns - READY:
```

A turn ends whenever you stop and User can type, including a message you send while a background process you started keeps running and may wake you again. Every such message gets its surface-appropriate frame; only messages in the middle of a turn, after which you keep working without yielding, are progress. On a terminal, when background work you started is still running as the turn ends, the last line is instead exactly `> {Project} - READY: Working in background...`, so User knows the work continues and that you can still take input. When that work later wakes you and you finish the turn with nothing left running, use the ordinary `> {Project} - READY:` line. When the session has ended and its Marker is gone (after `^shutdown`, `^update`, a kill, or a version stop retired with `turn.py --retire-stopped`), the last line is `> {Project} - STOPPED:`. When it is held until the owner chooses (a lost, contested or taken-over lease, low effort, a read-only host, a held start or merge, a version stop not yet retired), the last line is `> {Project} - BLOCKED:`. Background work means a job that will finish and report back, such as a test run, build, copy or Subagent. A long-running service you started for User, such as the Dashboard server, is not background work: use the ordinary status line and mention the service in the answer only when User needs to know it is running.

Apply the frame even to a short answer or final clarification; a correct answer without its frame is incomplete presentation. Use the same name as the Project row, including `Not set` for an unnamed project. Before sending, check that the per-turn banner appears once at the top and the status line once at the end only on terminal surfaces, unless another exception below applies. Off messaging channels, use the frame only when ending the turn and yielding for User input; never for progress, commentary, tool output or Subagent returns. Consecutive User turns each receive their own frame. `READY:` means this turn is complete, not that every project Task is complete.

Mandatory startup loading notice, `SID_` line, completion banner and greeting keep their order and precede the application response. Messaging startup and lifecycle replies use the same three-line opening and no status line, show no session rows, and keep the startup order. On terminals, the startup reply opens with the `SID_` line and the startup banner instead of the per-turn banner and ends with the status line. A terminal shutdown/update banner ends with its `STOPPED:` status line; do not add the per-turn banner around it. A higher-priority host format, User exact-output request, structured schema, JSON/code-only response or other machine-readable contract takes precedence over this application decoration. Omit the frame in those cases rather than corrupting the output. When the host supplies its own guaranteed visible final-turn separator and prohibits additional formatting, use that native boundary; do not claim to configure or control host chrome.
