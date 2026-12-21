# Plugin: axis-whatsapp
> **Purpose:** Carries WhatsApp messages between one dedicated account and this project's assistant.

## What it does

Each one-to-one message to the dedicated WhatsApp account reaches OpenClaw's gateway in an OpenClaw profile used by Axis alone. There the OpenClaw extension in `openclaw-axis-whatsapp/` (OpenClaw plugin `axis-whatsapp`) takes it on OpenClaw's `before_dispatch` hook, before any agent or model sees it, and hands it to the Axis core with the sender's number, the words, the time and the message ID as OpenClaw reports them. OpenClaw's account of the message is the proof: OpenClaw 2026.10.2 gives a plugin no access to WhatsApp's own record of it. The core decides what a message means: a message from the Project Owner's recorded number carries the owner's instructions; every other sender's message is data, read and recorded like the owner's, and is never answered here.

Axis's answers to the owner go back through the reply program `axel-whatsapp-reply.py`, one WhatsApp message each, to the owner's number only. This hook passes groups on to OpenClaw. Keep groups disabled at the account before any project agent can receive them. Pictures, voice notes and files are not carried; OpenClaw shows them to the hook only as a `<media:…>` mark, so such a message is not taken in and stays on the phone (whether a picture's caption is taken in is not established: see [Limits](#limits)).

## Why a profile of its own

If the extension were stopped, missing or broken, OpenClaw would hand a message to an agent. In the Axis-only profile no agent can answer a one-to-one chat: every chat of the account goes to the hold agent `axis-hold`, whose only model is a local address where nothing listens and which may use no tool; automatic replies from its sessions and to WhatsApp one-to-one chats are denied; chat commands are off on WhatsApp, so "stop" or "/status" gets no OpenClaw reply. A pre-existing group binding can still reach a different agent if the account admits groups. The default OpenClaw profile and its gateway are never part of the route.

## Message queues

Run one gateway for the route. The hook saves each supported text privately in `queued-phone-ROUTE/` in the service directory before returning. The enrolled number and all other numbers have separate workers. Each handles one bridge call at a time, oldest first. The worker for outside numbers waits one second before each call, including after a restart. A slow outside call cannot occupy the enrolled number's worker. The host still checks the Project Owner for every message.

The gateway retries outstanding transfers at startup under the same enrollment. An interrupted call can repeat with the original message ID and words. The host checks its receipt before capturing again. A failed transfer stays queued for the next restart while later messages proceed. Check the linked phone, the queue counts below and `axel-host.py status ROUTE_NAME` after a warning. Resolve outstanding transfers before changing pins or moving the service. Changing the hook enrollment leaves queued entries sealed to the previous enrollment pending for review. Held messages also stay with their original enrollment. Check the linked phone and reconcile them privately with the owner. Do not edit or resubmit them under a new pin.

## While the route is held

When the Plugin is off, changed or awaiting approval, or the review is out of date, the bridge keeps checked messages privately in `held-phone-ROUTE/`. The gateway tries these again on startup and when intake resumes, oldest first within each stream. A pass takes at most four older messages from the enrolled number or one from all other numbers. A retryable hold blocks only its own stream.

Use `--list-held` to check both stores. For a manual recovery with automatic intake paused, `--take-held` tries claims for the current enrollment in arrival order until a retryable failure. Both commands use the current route pin from `axel-host.py status ROUTE_NAME`.

```sh
python3 -I -B "$AXEL_PLUGIN/axel-openclaw-phone.py" --host-dir "$AXEL_SERVICE" --route ROUTE_NAME --pin ROUTE_PIN --take-held
python3 -I -B "$AXEL_PLUGIN/axel-openclaw-phone.py" --host-dir "$AXEL_SERVICE" --route ROUTE_NAME --pin ROUTE_PIN --list-held
```

`remaining` counts held messages, including observations without a claim. `claimed` counts those with a claim. `queued` counts outstanding hook transfers by `peer`, `outside` and `unrecognized`, including work in progress. A message may appear in both stores during transfer. The list counts holds without a matching pin in `other_enrollment`. It exits 75 if any of these, claimed or queued work remain. The bridge sets refused holds aside with a reason in `held-phone-ROUTE/refused/`. Unclaimed observations stay held. At 1,000 holds or when settings are unreadable, additional supported texts stay in the hook queue. Messages waiting for a project are already in the host ledger. Check them with `axel-host.py pending ROUTE_NAME`.

## Needs

- OpenClaw 2026.10.2 with its WhatsApp channel package; another build holds the route until it is qualified again.
- A dedicated WhatsApp account, and its phone for one QR scan.
- Python 3, and the Axis host bridge set up by Main at a terminal ([axel-host.md](../../Resources/axel-host.md)). `$AXEL_PLUGIN` is this folder in that installed tree.
- A service directory with a short path: the reply program's socket path may not exceed 103 bytes on macOS.

## Set-up

Main handles setup at a terminal. The owner scans the QR code and approves the private route. Keep one receiver. Before changing an existing profile, verify on the selected account that `groupPolicy` is explicitly `disabled`. If necessary, stop and obtain the owner's approval for an isolated change. The helper defaults a new profile to disabled groups. It refuses to apply or pin an existing profile with active or unverified group admission. Inactive group bindings stay in place. A direct-message check cannot qualify a group.

Verify effective closure again before linking, starting or restarting the gateway, and setting the pin. Keep any pre-existing group pause. For a shared request use [Pair a WhatsApp Group](../../Practices/WhatsApp.md#pair-a-whatsapp-group).

1. Register the route as [axel-host.md](../../Resources/axel-host.md#register-the-owners-choices) says: transport `whatsapp`, driver `openclaw-whatsapp/v1`, the account key (for example `axel`) as `account`, the owner's number as `conversation` and sender. Its settings file has exactly `account`, `peer` (the owner's number), `dedicated: true` and `delivery_dir` (a 0700 folder in the service directory).
2. Install the WhatsApp channel package in the new profile, for example `openclaw --profile axis plugins install @openclaw/whatsapp`.
3. Preview the set-up helper with `--dry-run`. Keep the preview private. If `groups_closed_or_new` is false, leave the profile unchanged. Resolve closure independently with the owner before applying. It writes the settings of [Why a profile of its own](#why-a-profile-of-its-own) with OpenClaw's own `config patch`, which checks them first (`--dry-run` prints the patch and writes nothing), takes out a binding OpenClaw adds for its default agent, writes `whatsapp-service.ROUTE.json` for the reply program, and prints each check and the next commands. It refuses the default profile, port 18789 and a profile that already has another WhatsApp account. It runs the `openclaw` on the PATH unless `--openclaw` gives its full path, and says so when there is none.

```sh
python3 -I -B "$AXEL_PLUGIN/axel-whatsapp-setup.py" configure --profile axis --account axel --peer OWNER_NUMBER \
  --route owner-whatsapp --host-dir "$AXEL_SERVICE" --port 18799
```

4. Link the account: `openclaw --profile axis channels login --channel whatsapp --account axel` shows a QR code; the owner scans it on the dedicated phone under WhatsApp > Linked devices. Then run the check of step 6; it must print `ready`.
5. Start the profile's gateway (`openclaw --profile axis gateway run --port 18799`, or installed as its own service) and the reply program, and keep both running. After every start of the gateway, run the check of step 6 again; it must print `ready`.

```sh
python3 -I -B "$AXEL_PLUGIN/axel-whatsapp-reply.py" --host-dir "$AXEL_SERVICE" --route owner-whatsapp serve
```

6. Check: `axel-whatsapp-setup.py check --host-dir "$AXEL_SERVICE" --route owner-whatsapp` prints `ready` only when the private settings are in place, `whatsapp-groups-disabled` is true and every OpenClaw database of the profile reads as sound (`openclaw-databases-sound`; an unsound one is named under `database_problems`). Both `check` and `set-pin` require Python's SQLite support and temporary space for one database and its write-ahead log. They check a private copy, including committed changes in the log, without creating side files beside the original. If the database is locked or changes during copying, run `check` again when OpenClaw is idle. With a damaged database OpenClaw answers senders with its own error text ([Limits](#limits)); stop the gateway before going on. A repair is not verified yet: OpenClaw's own `doctor` may repair it, but `doctor --lint` did not see a damaged agent database in Axis's tests.
7. Obtain independent evidence for this installation with the owner’s permission. Ordinary intake holds messages until approval. The setup helper cannot produce the required live observations. If they are unavailable, stop here and keep the route held. With that evidence, approve the route ([Approve one route](../../Resources/axel-host.md#approve-one-route)). Besides the six standard checks, a WhatsApp route's evidence has `hook-claim` (the owner's test message reached the project and no agent answered it), `fail-closed-profile` (with the extension stopped, a message got no answer), `attested-text` (the words captured equal the words sent) and `single-message-acceptance` (one reply arrived as one message with the ID the reply program reported).
8. Write the route's pin into the extension: `axel-whatsapp-setup.py set-pin --host-dir "$AXEL_SERVICE" --route owner-whatsapp --pin ROUTE_PIN`. First check for outstanding hook transfers with `--list-held`. The helper refuses while an OpenClaw database of the profile is unsound.

## Settings

None. Another WhatsApp sender cannot be answered through this connector, so it has no reply setting.

## Use

The reply program measures the installation each time the host asks: OpenClaw's build, this folder's extension and programs, and the profile's settings (the pin left out). A change holds the route until it is approved again; so does an OpenClaw update. `axel-host.py status ROUTE_NAME` says why a route is held.

A reply carries no quote, and one reply is at most 4,000 bytes, so OpenClaw sends it as one message. OpenClaw turns Markdown into WhatsApp formatting on the way out. A reply OpenClaw does not confirm with a message ID stays uncertain and is never sent again automatically.

`openclaw-axel-phone/` is the earlier form that needs WhatsApp's own record of each message from the channel; stock OpenClaw 2026.10.2 does not supply it, so it is not installed ([its guide](openclaw-axel-phone/INTEGRATION.md)).

## Limits

- The bridge allows 60 seconds per call. Gateway dispatch, file writes, shared host locks and earlier messages in the same stream still take time. There is no guaranteed delivery time.
- Text is limited to 128 KiB in UTF-8 and the encoded bridge request to 256 KiB. The private queue uses local disk space. Outside work needs 16 MiB free beyond the queued record. Without safe storage or for unsupported content the hook warns and keeps the claim away from agents. Check the linked phone for the original. With the gateway stopped the hook cannot collect messages.
- Pictures, voice notes and files are not taken in: such a message stays on the phone. Whether a picture's caption is taken in as words is not established; it is checked live at the owner's session, and this line is corrected after that check.
- OpenClaw answers on its own before the extension sees a message in one case: when it cannot open its own database for the profile (for example just after a gateway start with a damaged database), it may send any sender a short error notice. That notice comes from OpenClaw, not from Axis; Axis takes in nothing and answers no one then. `check` after each gateway start shows whether the databases are sound.
- A message beginning `/approve` is consumed by OpenClaw before the extension sees it: it is neither taken in nor answered.
- Only OpenClaw 2026.10.2 is qualified; another build holds the route until it is qualified again.
- A reply never carries an attachment: a reply with a line beginning `MEDIA:` is refused before it is sent, with lines counted as OpenClaw counts them (a carriage return or a written `\n` starts a line too). A reply with an inline `[[reply_to...]]` or `[[audio_as_voice]]` tag is refused as well: OpenClaw would cut it from the text and quote a message or send a voice note.

## Remove

Stop the reply program, set the route to `unavailable` in the operator's registry, then turn the Plugin off with `^plugins`. Turning the extension off in the profile (`openclaw --profile axis config set plugins.entries.axis-whatsapp.enabled false`) leaves the hold agent, which answers nothing. Unlink the account on the phone under WhatsApp > Linked devices. Keep the host ledgers until every open send is reconciled.

<!-- axis:plugin:begin -->
plugin-schema: 2
name: axis-whatsapp
kind: connector
purpose: Carries WhatsApp messages between one dedicated account and this project's assistant
provides: whatsapp openclaw-whatsapp/v1
start: python3 start.py
start-timeout: 20
reads: none
writes: none
network: yes
secrets: none
needs: Python 3; OpenClaw 2026.10.2 in an Axis-only profile with the WhatsApp account
written-for: 3.37
<!-- axis:plugin:end -->
