# Plugin: axis-gmail
> **Purpose:** Carries mail between one dedicated Gmail mailbox and this project's assistant.

## What it does

Collect mail from one dedicated Gmail or Workspace inbox. Only the verified Project Owner can give instructions. Reading grants no reply permission. The gateway authorizes each send to one recipient. Other services need their own Plugin.

## While the route is held

While the Plugin is off, unapproved or changed, the monitor stops before reading Gmail or moving its saved position. The next authorized poll resumes saved work.

## Needs

- A dedicated Gmail or Workspace mailbox, signed in by the owner in an isolated OpenClaw browser profile. Nothing is registered with Google and no password, cookie or token is stored.
- Python 3 and OpenClaw on the operator's host.
- A computer where Main can run programs: Connect Gmail below does the whole set-up there. Elsewhere the set-up waits and the desk keeps working.

## Set-up

Main sets the mailbox up with **Connect Gmail**, on the owner's word at the desk, on a computer where it can run programs. The project first records the assistant's dedicated mailbox (`assistant-accounts.py set email ADDRESS google-workspace`) and the Project Owner file (`axel-project-owner.py write`). Then:

```sh
python3 -B _Axis/Plugins/axis-gmail/axel-gmail-connect.py --root . --session MAIN_SESSION --route owner-gmail \
  --assistant ASSISTANT_SESSION --cli /ABSOLUTE/PATH/openclaw --openclaw-home ISOLATED_HOME \
  --state-dir ISOLATED_STATE --config ISOLATED_CONFIG --browser-profile BROWSER_PROFILE next
```

Each run does the next steps it can and stops where someone must act: it prints `"status": "waiting"`, the step, and in `say` the words for Main to tell the owner (exit 3). Run `next` again once they have. Later runs need only `--root`, `--session`, `--route` and `next`. In order:

1. It copies the Axis programs to an operator folder outside every project (`--runtime`, default `~/.axis/axel-runtime`) and continues from that copy. Its private state stays in `--service` (default `~/.axis/axel-service`), also outside every project.
2. It registers the route from project records only: the dedicated mailbox, the Project Owner's address, the project and its sessions, never words from a message.
3. It opens Google's sign-in page in the isolated browser, once. The owner signs in to the dedicated mailbox there.
4. It checks the signed-in mailbox, pins the session and enrolls the binding. The project then grants the route `receive` and `reply` with the binding fingerprint; the program shows Main the exact commands.
5. The owner sends one email from their own address with the challenge it shows and nothing else, no signature; the challenge ends with the first 16 characters of the binding fingerprint. The program requires Gmail's SPF, DKIM and DMARC passes aligned with the recorded address, the exact words, and arrival within 30 minutes. It then sends one fixed reply in that conversation. The reply names one word; the owner answers it with that word, in the same conversation, within 30 minutes, and the answer is checked the same way.
6. It writes the evidence (source `program-observed`) and the route approval (`axis.axel-owner-review/v1`). The approval lasts as long as the Setting Route approval expiry says: by default it does not expire.
7. It previews one change to the isolated OpenClaw profile: the monitor entry `plugins.entries.axis-axel-gateway.config`. Install the [bundled OpenClaw extension](../../Resources/axel-openclaw/openclaw.plugin.json) in that profile first, under `^openclaw`. On the owner's yes Main runs `approve-service CODE` with the code the preview shows. The next run makes the change, validates the profile and starts the monitor.

For an idle private route see [Gmail receiver maintenance](../../Resources/axel-host.md#gmail-receiver-maintenance). Run `check-connection` locally. Use `stage-runtime` for a separate copy. Require approval of `repair-preview` before `repair-apply`.

`status` lists the finished steps. A run never opens a second sign-in and never sends a second reply: an uncertain reply is looked up on the next run. Show the challenge before search. Resume with `next` after a search timeout. Require an expired, unused trial and the owner’s word for `new-challenge`. When the binding, the programs, the settings or the account change, the route approval no longer fits: the next run moves the old approval aside and asks for a new round trip.

The program refuses to run for an Assistant session (`assistant-cannot-set-up-its-own-mail`), with its service folder inside a project, and refuses the owner's route approval when the route's projects name more than one Project Owner (`owner-review-needs-one-owner`). A gateway that serves several people keeps the operator set-up below, and its route approval must come from someone other than the operator who enrolled it. Where Main cannot run programs it tells the owner: "The assistant's mailbox needs Axis to run its gateway program, and this host does not allow it. Your desk and local assistant keep working. Open this project once in an Axis host that can run programs on this computer, and I will finish there."

### Operator set-up

An operator registers the email route as the host guide describes ([Run Axel on a private operator host](../../Resources/axel-host.md)) with driver `gmail-web/v1`. The route's private settings are `dedicated: true`, `driver: "gmail-web/v1"`, `account` (the dedicated mailbox), `peer` (the owner's mailbox), `session_ref`, `session_sha256` and `authserv_id` (normally `mx.google.com`). `AXEL_PLUGIN` below is this folder in the operator's installed Axis tree.

The operator names the isolated OpenClaw profile once:

```sh
python3 -B "$AXEL_PLUGIN/axel-gmail-enroll.py" --host-dir SERVICE_HOME --route=ROUTE \
  --cli /ABSOLUTE/PATH/openclaw --openclaw-home ISOLATED_HOME --state-dir ISOLATED_STATE \
  --config ISOLATED_CONFIG --browser-profile BROWSER_PROFILE
```

On `ready-for-owner-sign-in`, repeat with `--sign-in`. It opens Gmail in the isolated browser and does nothing else; the owner signs in to the dedicated mailbox on Google's ordinary sign-in page. Then repeat with `--verify`. It reads the signed-in mailbox, requires the dedicated account, rechecks the project settings, writes `gmail-session.json` in the service directory and prints `session_sha256` for the route settings. A held result leaves Gmail inactive. Local work continues. Check the isolated gateway, browser, tab and dedicated account separately. Request sign-in for a verified signed-out page. Leave an open draft untouched. Never switch accounts to clear a hold. The isolated profile and its paths stay outside every served project. Sign-in, a second account and sign-out happen only in that browser, by the owner.

Before mapping or activating a route, and before each active Gmail request, the operator checks the dedicated Workspace account in every participating project. Changes hold further calls on the shared route. Reconcile any uncertain send before retrying.

Before activating a new route, the operator can run the owner's round trip by hand. Prepare the exact dedicated Gmail registration and reviewed-mode target described in [host setup](../../Resources/axel-host.md), leaving its route approval absent. Run `axel-gmail-pilot.py --host-dir SERVICE_HOME prepare ROUTE TEST_NAME`. It shows the expected sender, mailbox, the challenge with the binding fingerprint, the fixed reply with its one word, and the 30-minute expiry. The owner emails exactly that challenge in its own conversation. Pass its Gmail message ID to `reply ROUTE TEST_NAME --message-id PROVIDER_ID`. The gateway checks that the challenge came from the verified Project Owner and sends the fixed reply in the original thread. The operation is stored before sending. After an interruption, use `reconcile ROUTE TEST_NAME`. Pass the owner's one-word answer to `answer ROUTE TEST_NAME --message-id PROVIDER_ID`; it must be the owner's verified mail, in reply to the fixed reply, within 30 minutes. This test grants no access to project content. Normal project admission and authored replies need their own check.

Install the [bundled OpenClaw extension](../../Resources/axel-openclaw/openclaw.plugin.json) from the operator's reviewed runtime copy, in the selected profile only. Preview and approve the profile change under `^openclaw`. Configure `plugins.entries.axis-axel-gateway.config` with canonical absolute paths `python`, `runtime` (the installed `_Axis/Resources`; the monitor is found in this Plugin beside it) and `serviceDir`, the finite list `gmailRoutes`, and `intervalSeconds` from 30 to 3600. An empty list disables polling. The extension requires the gateway's v2 service scheduler and starts only the fixed monitor with separate arguments. Enroll each initial cursor before enabling its route. Restarting the profile resumes the saved cursor. Disabling the extension retires its timers. Keep the operator's runtime and private state outside served projects.

### Check and recover the inbox

Keep one sender and monitor per qualified route. Run `axel-gmail-monitor.py --host-dir SERVICE_HOME start ROUTE` once, then `poll ROUTE` on each tick. This service uses no model and grants no Assistant or Main authority.

Polls check unread arrivals and scan the whole inbox repeatedly in batches, including older mail. Opening a conversation can clear Gmail's unread flag. A read needs complete text and a receipt or waiting ticket. Review ambiguous messages in Gmail when separate inline bodies might contain different instructions. Check tickets separately for project delivery.

Run `status ROUTE` privately. Report distinct messages found, read and unresolved. Even `listed-only` covers just observed mail. Gmail's moving list cannot prove a mailbox total.

- For `more-pending`, keep polling. Check Gmail's English view if pages repeat or go missing.
- For `partial`, inspect `issues ROUTE` on the operator host. Continue with `--offset N` using `next_offset`. Keep IDs private. Check originals and retry recoverable items with `gmail-receive` below. Never replay an uncertain capture.
- Free space without deleting ledgers. Restore any held account or route before retrying.

For a saved history gap repeat `repair ROUTE --days 2` while `repair-pending`. Keep the old position and report uncovered dates. Before changing a route, reconcile outstanding tickets and replies with the owner. For a newly qualified binding, use `renew ROUTE --expected-old-pin OLD --expected-new-pin NEW` in the same service directory. Renewal retains the previous items and gaps but automatic intake starts after the new baseline. Review earlier mail separately. The previous binding can keep coverage `partial`.

## Settings

- **Replies** - `owner-only` (default), `with-approval` or `by-rules`. Whom the assistant may answer by mail besides the verified Project Owner. `owner-only` = nobody else. `with-approval` = a reply waits until the Project Owner approves its exact text. `by-rules` = it answers under the Email section of `_Instructions/ASSISTANT.md`; while that section holds the default text nobody else is answered unless the Project Owner approved the reply's exact text. Answers to the verified Project Owner are never silenced by this setting.
- **Answer unverified mail** - `never` (default) or `by-setting`. Whether mail whose sender Gmail could not verify (a DMARC pass for that sender with an aligned DKIM or SPF pass), including mail that claims to be from the Project Owner without passing the stricter owner check, may be answered. `never` = it is read and never answered. `by-setting` = it may be answered as Replies allows.

- **Route approval expiry** - `no-expiration` (default), `30-days`, `90-days`, `180-days` or `1-year`. How long the route approval that Connect Gmail records after your challenge email and one-word answer lasts: No Expiration, 30 days, 90 days, 180 days or 1 year, counted from that answer. `no-expiration` = an approval stays an approval. When it expires, the route holds until you repeat the round trip. Changing this Setting takes effect at once and needs no new round trip. Whatever it says, a change of the route's binding, of the Axis programs, of the route settings or of the mailbox needs a new round trip. Where several projects share the route, the shortest of their Settings applies. An operator's route approval keeps the expiry its reviewer wrote.

Automatic and list mail is never answered without the owner's approval of the exact text; attachments are never sent to anyone but the owner.

## Use

`gmail-web/v1` serves one dedicated Gmail or Workspace mailbox through the owner's ordinary Google sign-in within an isolated browser. Nothing is registered with Google and no token is stored, and changing the model or session needs no new sign-in. `axel-gmail-web.py` is the only code that talks to the browser. It runs the installed OpenClaw CLI's `browser` commands against one browser profile of one isolated OpenClaw profile, and every page it opens stays on `https://mail.google.com/mail/u/0/`. The sign-in stays inside that browser profile; Axis never types, reads or stores a password, cookie or token.

`session_ref` is a private JSON file in the service directory with exactly `schema` (`axis.axel-gmail-session/v1`), `cli` (absolute path of the installed OpenClaw CLI), `home`, `state` and `config` (the isolated OpenClaw profile's paths), `browser_profile` and `account`. It holds no secret; `session_sha256` pins its exact bytes. Each page script is a fixed constant called with JSON-encoded arguments, and each result is checked for type, shape and size. A signed-out page, a second signed-in account, a different mailbox, an unexpected page or a changed page structure holds the operation with a named reason (`gmail-web-signed-out`, `gmail-web-second-account`, `gmail-primary-mailbox-mismatch`, `gmail-web-page-unexpected`, `gmail-web-structure-changed`). A stopped gateway or browser holds only this route (`gmail-web-unavailable`); the rest of Axis keeps working. The page scripts read Gmail's English interface.

Before every receive, send and lookup, the driver confirms that the signed-in mailbox equals `account`.

**Inbound.** The monitor passes a Gmail ID. The driver checks the original's Message-ID, conversation and labels. Only inbox mail qualifies. Sent mail, drafts, spam and trash stay out. Axel reads plain text or converts HTML to text with links. It records sender, audience, owner check, provider verdicts and reply risks. DMARC with aligned SPF or DKIM can verify a sender.

The browser streams originals. Above 1,800,000 bytes it can keep the text and headers while leaving base64 attachments in Gmail. Attachments are counted. Inspect unsupported formats, undecodable mail and text over 128 KiB privately. Keep gaps visible. A placeholder or shortened preview never counts as read.

The message is the Project Owner's instruction only when all three hold, and is private only then:

- its single From equals the Project Owner email in the project's Project Owner file, which must also be the route's `peer`
- the topmost `Authentication-Results` comes from `authserv_id`, it is the only field from that verifier, and it reports SPF, DKIM and DMARC passes aligned with that address. Every passing DKIM signature must name the owner's domain. Use the domain of `header.i` only when `header.d` is absent. A conflicting signing domain or identity fails the owner check
- no Sender or Resent header names anyone else

All other readable mail arrives in the route's home project as open data from an outside sender. Keep it separate from the owner's conversation.

Gmail ingress has two operator entry points. Each uses the existing `Host.ingest`, and a replayed ID reuses the original capture.

```sh
python3 -I -B "$AXEL_PLUGIN/axel-gmail-ingress.py" --host-dir "$AXEL_SERVICE" gmail-receive owner-gmail --message-id "$GMAIL_ID"
python3 -I -B "$AXEL_PLUGIN/axel-gmail-ingress.py" --host-dir "$AXEL_SERVICE" gmail-reconcile owner-gmail --days 2
```

`gmail-reconcile` checks one recent listing from the last 1–7 days. Gmail Web reports `complete: false` because this shortcut cannot establish the end of the inbox. The regular monitor continues across pages. Exit 0 alone says nothing about total coverage. Exit 75 signals a hold or work that can be retried.

**Outbound.** A reply goes to one recipient that the page script sets itself, never to a prefilled Reply-To, Cc or Bcc: the Project Owner, or for an allowed outside reply the single sender of the message answered (`Host.reply_outside`, gated by this Plugin's settings Replies and Answer unverified mail, refusing attachments and automatic and list mail without approval). It is written on the exact parent message in its Gmail thread, without the quoted original; Gmail sets `In-Reply-To`, `References` and the `Re:` subject. A new topic uses the compose form with the subject `Axel`. Google assigns the Message-ID. Before the first attempt the driver stores the threading facts and the mailbox position. Before any send, and at every reconcile, it looks for a stored sent copy newer than that position with the same sender, recipient, parent, references and words, and reconciles instead of sending again. After sending it reads that copy back and records `provider-accepted` with the Message-ID it carries. The plain part is hard-wrapped by Google, so words are compared with whitespace runs as one separator. The driver records durably that the send key is about to be pressed; a later send of the same intent never presses again, so a send whose copy cannot be read back stays `uncertain` until a reconcile finds the copy; two matching copies hold as `gmail-duplicate-send-evidence`. A reply or message prepared and then refused before sending is discarded with its draft; if that cannot be confirmed the route holds as `gmail-web-discard-unconfirmed`. An editor or full-page form already open in the browser is never sent or cleared: the route holds as `gmail-web-editor-open` until the operator closes it. Thread state comes only from the routing ledger and the mailbox, never from a model's memory. Gmail provides no delivered or read receipt. Keep the dedicated mailbox free of a signature and vacation reply.

**Qualification.** An approved Gmail route has the owner's route approval that Connect Gmail writes, or an operator's route approval. It needs the six standard checks plus `primary-mailbox`, `header-authenticity`, `thread-continuity`, `sent-copy-readback` and `model-change-continuity`. DKIM and DMARC authenticate the owner's domain. Mailbox-level authorship also depends on that domain's submission policy. Record which policy applies in the `header-authenticity` evidence.

## Remove

Set the route to `unavailable` in the operator's registry, remove it from `gmailRoutes`, sign out in the isolated browser, then turn the Plugin off with `^plugins`. Keep the host ledgers until every open send is reconciled.

<!-- axis:plugin:begin -->
plugin-schema: 2
name: axis-gmail
kind: connector
purpose: Carries mail between one dedicated Gmail mailbox and this project's assistant
provides: email gmail-web/v1
start: python3 start.py
start-timeout: 20
settings: Replies=owner-only|with-approval|by-rules; Answer unverified mail=never|by-setting; Route approval expiry=no-expiration|30-days|90-days|180-days|1-year
reads: none
writes: none
network: yes
secrets: none
needs: Python 3; OpenClaw for its separate browser
written-for: 3.30
<!-- axis:plugin:end -->
