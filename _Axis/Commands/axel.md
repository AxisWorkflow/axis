# ^axel
> **Purpose:** Set up this project's assistant, inspect its capabilities and resume a selected route or routine.

Main leads setup. An Assistant or Auxiliary forwards an authenticated owner's request to the owning Main through project messaging. Other roles return it to Main. Never expose private setup on a shared channel.

1. Run `python3 -B _Axis/Resources/axel-setup.py --root . --session {Session ID} status` first. Show project name, local assistant status, outstanding logical requests, known channel scopes and wake mode. Within scope, read the owning project's preferences and [Practices > Channels > Setting up Axel]. Offer local assistance, Email, WhatsApp, SMS or routines. For status alone or a declined preview, STOP.
2. For local setup, preview responsibilities, handoffs to Main, follow-through and the owner's preferred private home. After agreement, use the same helper's `local` operation to create missing preferences. Preserve existing text except for owner-selected edits. File-based assistance runs at project checkpoints.
3. For external setup, preview one operation on one exact logical route. Use `request {email|whatsapp|sms} {logical-route} {receive|reply|notify|wake} --origin axel`. Replies stay in the originating conversation. The connector Plugin must be on. Offer `^plugins` to enable it and set reply choices. Follow the request's continuation into [Gateway setup](openclaw.md) at the selected step. Connect Gmail shows the exact `request` and `grant` commands when needed. Rediscover the selected account and binding, then return to this project UUID. Reuse the original entry on retry or resumption. A request grants no host privilege or send authority.
4. Once receiving qualifies, return to this project's Main for missing surface grants. For a new private route, confirm the exact provider account, peer, logical alias, registered project and displayed binding fingerprint with the operator. Run `axel-project-grants.py --root . --session MAIN_SESSION grant CHANNEL ROUTE BINDING SURFACE OPERATION` per approved operation. Connect Gmail asks for `receive` and `reply` immediately after binding enrollment, before the owner's test email. Use `revoke` with the same arguments to withdraw one permission. Reenrollment issues a fresh grant and invalidates older pending work. Check actual intake and same-thread reply receipts separately.

   For routines, preview content, destination, time, time zone, next occurrences, expiry, wake and delivery permissions per [Practices > Scheduling] and the [routine guide](../Resources/axel-routines.md). Save the Schedule identifier in preferences. Record the logical gateway route, optional monitoring carrier, unresolved capabilities and checkpoint fallback in the project environment. Run at checkpoints until external wake and the selected destination qualify.
5. Report each route, operation and routine as local, requested, awaiting the operator, verified for the named scope, unavailable, or held. Without the helper, follow the same steps using the project's UUID, assistant instructions, channels and receipts.

**Start the Assistant on request.** When the owner asks, Main launches it. The channel needs a usable row in `_Axis/SURFACES.md`. Without one, explain and start nothing. Only an explicit declaration from the owner permits adding a row. A start request alone is insufficient.

Without Python or tmux, have the owner start the channel per [Practices > Channels > Declarations]. With both available, run `python3 _Axis/Resources/axis-launch.py . --agent {claude|codex} --role Assistant --surface {channel} --detach --wait 180` with the owner's chosen agent, otherwise Main's. The host may require approval. The launcher isolates the new terminal from Main's host session, sends the first message and waits for the Assistant's Marker.

If already running, report the status, any Session ID verbatim and the attach command. Never type into that session or claim it. Report other outcomes plainly. Track only your own launches.

- Exit 0. Verify the new Assistant's Marker for this channel. If unverified, follow exit 4. Only after verification append `STATUS [started] seat {its Session ID} Assistant on {channel}` to your Tracking file, confirm it runs, report its Session ID word for word and give the attach command.
- Exit 2. Report the refusal. Nothing started.
- Exit 3. Explain the refusal or termination from the printed lines. Close any session it left open with the supplied command.
- Exit 4 (pending). Report that the Marker is unconfirmed, describe the screen and give the attach command. Track the running terminal as `STATUS [started] task {printed terminal name} Assistant on {channel}`. Once its Marker verifies, append the seat entry above before `STATUS [ended] {printed terminal name} closed`. If the terminal ends first, append `STATUS [ended] {printed terminal name} stopped`.

Keep each launch visible to `^shutdown` until stopped or explicitly kept by the owner. For a seat the owner keeps, append `STATUS [ended] {its Session ID} kept (detached; the owner ends it with ^retire {its Session ID})`.

Both walkthroughs share one request with a stored origin. Once the owner selects the channel, logical route and operation, Main may withdraw that intent from either walkthrough. Withdrawal alone leaves the route live. Use the gateway's unbind and revocation procedure for that binding first.

Log a project Event for applied setup, grant changes or an Assistant start. Record operation and outcome without message content or credentials. Report read-only inspections directly. STOP.
