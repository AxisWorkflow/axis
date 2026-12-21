# WhatsApp
> **Purpose:** Check an optional WhatsApp installation, separate private intake from group traffic and hold shared service unless the host can enforce it.

Run only for explicit setup, migration or qualification. Keep the existing private receiver and all holds. No channel changes, linking, discovery messages, resets or live trials without the owner's approval.

- **Private messages to Axel.** Use [the WhatsApp Plugin](../Plugins/axis-whatsapp/PLUGIN.md#set-up) in its own Axis-only profile. Skip the legacy direct-message settings below. Do not start a second receiver.
- **A group, including an existing binding or resumed conversation.** Go directly to [Pair a WhatsApp Group](#pair-a-whatsapp-group). Keep group service disabled. Strict per-chat WhatsApp service is unavailable in this release ([Practices > OpenClaw > Strict chat gate]).
- **A separate legacy direct chat.** The steps below require an installed, onboarded OpenClaw. Resolve the controls against its live schema. They do not qualify a shared route.

## Enable WhatsApp
> **Purpose:** Enable the WhatsApp channel in the selected Axis OpenClaw profile. Run this section once per profile - if WhatsApp is already enabled there, SKIP its linking steps.

**Tell User what is about to happen, before starting.** In your own words: this connects WhatsApp to the selected OpenClaw profile, and Axis projects on that profile reuse the connection. They will need a second phone number - the bot's number - with its own WhatsApp account, kept separate from their personal one; that is the number their projects will speak through. Three things need User: deciding whether the Gateway is Axis-only or needs a dedicated `axis` profile, getting that number, and logging the profile into its WhatsApp account plus sending one message from their own phone so the bot can recognize them as its owner. Everything else is setup you handle. Say roughly how long it will take and that linking is one-time per profile, then begin.

- **Select and preserve the Axis profile.** Follow [Practices > OpenClaw > Schema-Adaptive Hardening] before any onboarding or channel change. If the existing Gateway also serves non-Axis agents, propose a dedicated `axis` profile and obtain approval for its separate state, port/service, and channel login. Run every command below against that same selected profile; do not switch profiles mid-procedure or apply Axis hardening to unrelated agents. The examples omit a profile flag for readability: when a named profile is selected, insert `--profile <AXIS_PROFILE>` immediately after `openclaw` in every command and derive any state location from that profile's `openclaw config file` result rather than `~/.openclaw`.

- **Close group admission before linking or signing in again.** Record the current effective account policy and bindings privately. Require `groupPolicy` set explicitly to `disabled` on this account, including when resuming an old setup. Check the effective settings after account, default and profile overrides. On OpenClaw 2026.10.2 an empty group map admits every group. If closure is unverified, stop before making the account reachable. Preview any required change and get approval before applying it. Preserve other accounts, sender restrictions and exact bindings.

- **Check whether this is already done.** Enablement is a fact about the selected OpenClaw profile, not durable workflow state, so ask OpenClaw rather than recording a Flag: OpenClaw can be re-linked, unpaired, or reinstalled without Axis ever hearing about it, and a Flag would then assert something false. Run both commands against the selected profile. WhatsApp is already enabled when the channel reports linked and connected AND the Owner list carries a `whatsapp:` entry - if both hold, SKIP to **Harden an already-enabled install** at the end of this section. If only one holds, enablement is half-finished: work through the section, which is safe to re-run.

  `openclaw channels status`

  `openclaw config get commands.ownerAllowFrom`

- **Sign a paired bot account in again.** If the channel no longer reports linked and connected while the Owner list still carries its `whatsapp:` entry, User signs in again with the bot number's WhatsApp, and you rerun the check above:

  `openclaw channels login --channel whatsapp`

  Do not repeat the Owner pairing. Whether the Owner entry, the group gates and the bindings survive a logout is untested on an installed OpenClaw: read each back (`commands.ownerAllowFrom`, `channels.whatsapp.groupAllowFrom`, `channels.whatsapp.groups`, `channels.whatsapp.groupPolicy`, `bindings`), require group admission still disabled, and review changes with the owner. Never restore group access as part of a login. When both checks hold, SKIP to **Harden an already-enabled install**.

- Confirm that the OpenClaw installation and onboarding process is complete. Onboarding sets the full tool profile when none is configured and may set up memory, skills, persona, the Proactive check, and other assistant features; decline those optional layers for the Axis profile, and treat the profile as unsafe until the hardening readback below passes:

  `openclaw onboard`

- **Apply the thin-harness baseline.** Follow [Practices > OpenClaw > Schema-Adaptive Hardening] against the live schema. This preserves `AGENTS.md` while disabling optional bootstrap/persona files, non-Axis bootstrap hooks, memory search and plugins, session-memory capture, the memory flush, dreaming, the Proactive check, standing intents, self-learned and default skills, open cross-agent access, and broad tools. Do not copy a fixed config key from this Practice merely because one release used it.

- **Link a dedicated WhatsApp account to OpenClaw.**
  Instruct the User to obtain a separate phone number (the "bot number") and establish a WhatsApp account with it for OpenClaw to use. That phone number is separate from the WhatsApp phone number/account used by the User. When User is ready and is running WhatsApp with the bot number, you can add yourself (this OpenClaw "device") to the account by following this command:

  `openclaw channels login --channel whatsapp`

- Confirm OpenClaw is enabled, configured, linked, running, connected:

  `openclaw channels status`

- **Do NOT set `plugins.allow`.** OpenClaw prints "plugins.allow is empty; may auto-load" on unrelated commands and invites you to silence it by trusting the plugin. Do not: setting it broke model resolution outright on a measured run, and the damage surfaces later and looks like an unrelated problem. The warning is cosmetic. See **Harden an already-enabled install** below for the evidence.

- **Pair an Owner.**
  From the Owner's phone, send a WhatsApp-message to the bot number. The default `dmPolicy` for OpenClaw is pairing, so you will get a pairing `<CODE>` back on WhatsApp (for example BPHP4LRS). Note that when `commands.ownerAllowFrom` in the OpenClaw config file is empty, the following approval will also make that User (that phone number) the "command **Owner** for WhatsApp" (with owner-level command rights), not merely "allowed to DM." When you receive the pairing code, approve the WhatsApp pairing with the following command:

  `openclaw pairing approve whatsapp <CODE>`

- **Confirm that the Owner is set.**
  Run the following command and it should return a `<channel>:<identifier>` (for example, something like `["whatsapp:+12025550143"]`):

  `openclaw config get commands.ownerAllowFrom`

- Write no Flag. The two confirmations above are exactly the check at the top of this section, so a later session re-derives enablement from OpenClaw itself instead of trusting a stored copy that nothing keeps current.

### Harden an already-enabled install

Arrive here either by working through the section above or by skipping it. The skip is the point: a profile that enabled WhatsApp before this Practice existed may satisfy the channel check while still carrying persona, memory, a heartbeat or the Proactive check, skills, or unrestricted tools. Run the targeted hardening audit every time, skip or no skip.

- **Plugin trust - do NOT set `plugins.allow`, despite what the warning says.** An empty `plugins.allow` lets discovered plugins auto-load and prints "plugins.allow is empty; may auto-load" on unrelated commands. That warning is cosmetic. Acting on it is not: setting `plugins.allow` to `["whatsapp"]` on OpenClaw 2026.7.1-2 left the model unresolvable (`Unknown model: claude-cli/claude-opus-5 ... no matching models.providers["claude-cli"].models[] entry`) and a freshly registered agent could not run at all, while agents with an established session binding kept working - so the breakage looks partial and arrives later than the change. `openclaw config unset plugins.allow` restored it immediately and the identical probe then booted in full. `plugins.allow` is an allowlist over more than the plugin named in the warning. Leave it unset unless you are prepared to re-run the boot probe for every agent afterwards and revert the moment one fails.

- **Thin-harness audit.** Follow `^audit openclaw` read-only. If it reports `Degraded` or `Unverified`, preview and obtain approval for `^install openclaw` to apply only the resolved semantic controls in [Practices > OpenClaw]. Do not authenticate, mutate, restart, move legacy files, or erase old state merely because the audit found it.

- **Outbound tools.** For approved direct replies verify the narrow messaging/session-send capability without `tools.profile: full`. Keep routine startup and progress off WhatsApp. Put useful text first, then the WhatsApp footer from the current session.

## Pair a WhatsApp Group

**Keep group intake disabled.** A working directory, Assistant declaration or correct answer cannot confine a model. OpenClaw can restore private material and a shell can leave the workspace. No qualified live shared adapter ships here. If any check below is unavailable, keep the route paused, name the missing check privately and continue through the desk.

1. **Preserve existing service.** Check current policy, inherited account settings, explicit bindings, fallback agents and pending replies privately. Keep old group histories sealed. Never prompt, import, replay, forward or resume an affected conversation. Do not attach a group to the project directory, pre-warm a project agent, or ask the group to take over, retire or replace Main. Leave private and sibling sessions alone.
2. **Identify the audience without opening admission.** Use read-only host identity evidence or a separately approved isolated receiver with no project, model, tools or outbound route. Never widen sender access or open unknown groups for discovery. Require an exact account, group, project UUID, receiver, permitted writers and complete reader set. Have the owner confirm the people, purpose and public material privately. A name, sender list or owner's membership report alone cannot establish the audience at delivery. Even the owner's words get participant rights here.
3. **Review only.** Check the exact peer binding, no catch-all or competing receiver, and a folder-scoped Assistant row. A group entry and its single declaration must be reviewed together (`"systemPrompt":"Axis role: <ROLE>; surface: <SURFACE>"`). Check `_Axis/Resources/OpenClaw/group-check.py` with `--root .` on the active profile's configuration file. Resolve refusals and unverified items before proceeding. Its configuration check cannot prove process isolation. A Group Agent declaration in the group prompt booted the group session in its role on four of five fresh starts on OpenClaw 2026.10.2. One started as Main.
4. **Qualify in isolation.** Follow [Shared Assistant handoff](../Resources/Shared-Assistant.md) on disposable inputs before considering live service. Prove on the actual host that unrelated files, directory names, bootstrap, transcripts, tools, inherited environment and previous audiences cannot reach the reader. Check a second question, a changed row, late revocation and ambiguous delivery. A shared role's internal Marker differs from the private Assistant's (`Assistant:` for a private channel, `Group Agent:` for one on a shared channel). A role check alone cannot qualify service.
5. **Hold for a separate decision.** Even after qualification, require explicit owner approval for each replacement or retirement, fresh isolated sessions, trial, pairing and resumption. Confirm identity, one answer in the original group, no other recipient and independent delivery evidence. Do not report success based on the listener, the session key or the reply alone.

### Persistent conversations and displaced sessions

Check the handoff again before every input and reply. Keep only the admitted shared Axis identity within the unchanged approval and audience. Start a clean reader each turn. Never restore a provider session or raw history. A stale version, lost lease, unknown recipient, changed route, move, membership change or continuity gap stops service. Keep the old records private. Have the owner decide on fresh admission after review. Use a verified fresh identity, never `/reset`, `/new` or an archive alone. Reconcile uncertain effects privately before considering any new work.

### Interrupted setup

Check closure even after a failed write, logout or restart. Restore the value you recorded only if it preserves the approved closed state. If the old map is ambiguous, undeclared, open or otherwise unsafe, restore `disabled` instead with owner authorization. Verify the effective policy and report any unresolved exposure immediately. Never erase bindings or transcripts to recover.
