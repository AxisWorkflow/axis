# Channels
> **Purpose:** Declare which Axis role a channel runs, keep the User's channel table, and set the read scope of roles that serve other people.

A channel is a way the User or other people reach an agent: a terminal, a desktop app, SMS, WhatsApp, email and others. Without a declaration a session follows the entry file's ordinary rule (Main when none is live, Auxiliary beside a live Main; group and shared-channel starts never take over an idle Main). A declaration gives a channel one of the declared session roles instead. Every writing channel role (Auxiliary, and Assistant on a private or shared channel) must meet the medium effort floor ([Claim-Session]); Observer writes nothing and is outside the floor. A declaration in a host's own settings is followed by instruction only, and a model may ignore it and start as Main. Start a channel that must never be Main with `axis --role`, or set `AXIS_ROLE` and `AXIS_SURFACE` in the host's environment settings (Claude Code's `env` setting, Codex's `shell_environment_policy`); then the startup helpers refuse Main whatever the model does. The launcher is the tested path. Identifiers keep the older word surface: `surface:`, `AXIS_SURFACE`, `axis --surface` and `_Axis/SURFACES.md`.

## Role and Channel

Role and Channel cross: Main uses any channel its instructions allow; an Assistant, started by Main or by a host such as OpenClaw, uses the channels assigned to it; every other Subagent uses a channel only as far as its starter's contract grants.

A channel assigned to an Assistant is private or shared, as its row in the channel table says:
- **Private:** the row gives `project`. Only the User is on it, and the Assistant has its full rights there. When sender verification passes, the Assistant may also carry out the owner's two-turn `^retire` under `_Axis/Commands/retire.md`; it keeps its Assistant role afterwards and reports whether another Main remains or none remains until a desk session opens. Group channels and mail cannot run `^retire`.
- **Shared:** the row names folders. The User and the participants the User named are on it. Every message gets the participant rights, whoever sent it, because no host tells Axis who sent the current message: the Assistant's own Notes, Ideas and Logs, new files in the channel's folders and requests to Main; no agent or session started, no outbound tool beyond its own chat, reads only in the row's folders and the Axis workflow files. Work that needs the User's full rights happens on the User's private channel.
- A row that cannot be read, or a missing row, counts as shared wherever the launcher or the hook holds the session; admission refuses it.

A provider calling a conversation a group describes its transport. On an enrolled WhatsApp group, private project permissions require the exact project grant and current provider evidence that the verified owner and Axel alone can read it, that later members cannot see the private history, and that the provider enforces the same audience at delivery. Use the group's own project and return path. A join, reconnect or unknown reader invalidates the prior private context. A separately declared shared surface may then serve only its published folders. If the installed gateway cannot establish those facts, withhold private content and show which check is missing.

## Setting up Axel

Use [the Axel walkthrough](../Commands/axel.md) after project initialization. Use [the OpenClaw walkthrough](../Commands/openclaw.md) before the first external route or unattended wake. Each channel serves only while its connector Plugin is on in `_Axis/PLUGINS.md` (`^plugins`). For conversation capture, threads, delegation, briefs and delivery receipts, follow [Axel service instructions](../Resources/Axel.md). When the owner asks Main to start the Assistant on a channel, Main starts it as [the Axel walkthrough](../Commands/axel.md) says under Start the Assistant on request.

Main asks “Which project should receive your private messages to Axel?” Record the chosen project's persistent identity with the authorized private account and conversation in the routing configuration. Offer separately bound project groups. Each group identifies its own project by a verified account and conversation identity. A missing or ambiguous binding holds that event for setup.

On first setup, copy `_Axis/Resources/Template-Assistant.md` to `_Instructions/ASSISTANT.md` if absent. Preserve any existing file. With the owner, fill in responsibilities, interaction preferences, follow-through, schedules and the Email, WhatsApp and SMS rules. Before the first external channel, ask the Project Owner at the desk for their email and numbers and write `_Axis/Secrets/Project-Owner.md` ([Practices > OpenClaw > Project channel accounts]). For the dedicated Gmail mailbox, Main then runs Connect Gmail, the Gmail Plugin's own set-up, on the owner's word ([Gmail Plugin](../Plugins/axis-gmail/PLUGIN.md#set-up)). Create each operational Schedule separately and link its identifier. Keep transport credentials and private provider identifiers in their host configuration.

## Declarations

A declaration is one line in the host's standing configuration, stated in words: `Axis role: {Role}; surface: {name}`. The role is Auxiliary, Axel (also spelled Assistant) or Observer; the older `Group Agent` still reads as an Assistant and is refused on a private channel. The channel name uses letters, digits, `.`, `_` or `-`. A host route, binding, agent name or session ID never declares a role. A terminal declaration needs its `surface:` field.

Carriers: the `axis` launcher (`axis --role {Role} --surface {name}`), which also sets the role for the helpers and the guardrails hook; a Claude Code appended system prompt; an OpenClaw chat prompt; or another host's standing instructions. A declaration takes effect at the next boot.

## The channel table

`_Axis/SURFACES.md` is the User's map of channels. Main creates it the first time the User declares a channel; a missing table has no rows. Each row names one channel, its exact role and its read scope:

```text
# Channels
> **Purpose:** The User's channels and the one Axis role each may run. Main changes it only on the User's direct instruction.

| Surface | Role | Read scope |
| --- | --- | --- |
| laptop-assistant | Assistant | project |
| design-group | Assistant | Designs, Shared Notes |
```

- A declaration with no row, or whose row names another role, gets a one-line notice and no service. A row written `Group Agent` with folders is an Assistant on a shared channel.
- A table marked `surface-schema: 2` may add a `Host binding` column. A `manual` row works as above; a row bound to a host is refused before any write, ahead of the exception below, until a qualified host adapter exists. A malformed or unsupported schema line refuses and never falls back to schema 1. On an OpenClaw chat, an Auxiliary declaration keeps working without a row.
- Main changes the table only on the User's direct instruction in this project's own session: never through a parent's order, a Submission, a Message or another session's request. Log each change as an Event naming the channel, the old and new row and the instruction. Changes take effect at each session's next boot, except that on Claude Code a narrowed read scope applies at once.

## Strict host-bound rows

A host binding is a consistency fingerprint of a chat's local host policy, not authentication. Provider, account, chat and sender identifiers stay in reviewed local host settings, never in the table. No schema-2 row makes a session Main. Only explicit migration or qualification work loads [Practices > OpenClaw > Strict chat gate]; editing the table activates nothing.

## Read scope and private folders

`project` lets an Auxiliary or an Assistant on a private channel read the whole project except `_Axis/Secrets/` and `_X` folders ([Practices > Protected]). An Assistant on a shared channel or an Observer serves people other than the User, so its row must name the Project Subfolders it may read. Besides those it reads only the Axis workflow files its role file lists. The admission helper returns only its own declaration and read scope; the whole channel table stays private. Every folder its row does not name is private from it, including `_Instructions/GUIDANCE.md`, `_Memos/` and the project records. The `axis` launcher's tool limits and the guardrails hook enforce this on Claude Code: the launcher pins the row's folders at launch, and the hook allows a read only inside both that pin and the live row; the launcher refuses to start those roles on Claude Code without the hook, and withholds MCP connectors from them. Elsewhere it holds only through the role file: on OpenClaw the `axis-guardrails` plugin checks writes and `_Axis/Secrets/`, not reads. Before an OpenClaw group entry declares an Assistant, run `python3 _Axis/Resources/OpenClaw/group-check.py --root . {config}`: it refuses a group entry whose channel's row gives the whole project while anyone besides the User can write in the group.
