# Plugin: axis-sms
> **Purpose:** Carries text messages between one dedicated Twilio number and this project's assistant.

## What it does

While the route is served, the connector takes every one-to-one text from any phone number to the dedicated number and hands it to the Axis core with its sender, the words and the time. The webhook refuses only a request with a wrong signature, account, `To` or media, or a `From` that is no phone number or is the dedicated number itself. This connector sends only what the core hands it, to the one number the core names. The core decides what a message means: a text from the Project Owner's recorded number carries the owner's instructions, except spending, deleting and sending to other people, which the assistant confirms by email or at the desk; every other text is data, read and recorded like the owner's.

## While the route is held

While this Plugin is off, not approved or changed, the webhook answers 503 and the SID command exits 75: Axis keeps nothing, and the message stays with the carrier. When the Plugin is usable again, list what arrived meanwhile and take it in, oldest first:

```sh
python3 -B "$AXEL_PLUGIN/axel-sms-ingress.py" --host-dir "$HOST_DIR" twilio-held "$ROUTE" --days 2
python3 -B "$AXEL_PLUGIN/axel-sms-ingress.py" --host-dir "$HOST_DIR" twilio-held "$ROUTE" --days 2 --fetch
```

`twilio-held` reads Twilio's list of messages to the dedicated number sent in the last 1 to 7 days (`--days`, default 2). For each it shows the identifier, the time, whether the sender is the Project Owner or someone else, and its state: `captured`, `waiting` (kept for a closed project), `not-captured`, or `unreadable` with the reason `receive` would give (media, a sender that is no phone number, not received). It shows no words. `--fetch` takes in each readable message not yet captured, oldest first, through the same check as `twilio-receive`; it stops at the first that can be retried, so the order holds, and marks the rest `not-fetched`. Exit 0 means every listed message is captured, unreadable or refused; exit 75 means something is left or the list was cut short (`complete: false`, more than 1,000 messages). `twilio-receive ROUTE --sid MESSAGE_SID` still takes in one message by its identifier.

## Needs

- A dedicated Twilio number and its Auth Token, kept by the operator outside every project.
- Python 3 on the operator's host. For signed webhooks, the Twilio Python SDK in a private interpreter.
- The Axis host bridge, set up by an operator at a terminal. This is a stated limit of this release.

## Set-up

An operator registers the route as the host guide describes ([Run Axel on a private operator host](../../Resources/axel-host.md)) with driver `twilio-sms/v1` and these private settings: `dedicated: true`, `account` and `peer` as distinct E.164 numbers, the exact Twilio `account_sid`, `single_recipient_sms_only: true`, `credential_ref` and `credential_sha256` (the SHA-256 of the Auth Token file's exact bytes, including a final newline if present), and optionally `webhook_url`. `AXEL_PLUGIN` below is this folder in the operator's installed Axis tree.

A reviewed local dispatcher or operator can forward only the received Message SID. The command independently retrieves the authenticated Message, derives sender, text and time from its resource, then feeds the enrolled bridge. It needs neither a webhook listener nor a caller-supplied project Log or JSON. This command processes a known ID. For event-driven reception, use a reviewed installation of the official Twilio Python SDK in the CGI interpreter. An unavailable SDK holds only the callback. Set the private SMS registration's optional `webhook_url` to a dedicated HTTPS URL with a simple path and no query. Map only that path in a trusted HTTPS CGI gateway to the fixed command `python3 -I -B /opt/axis-runtime/_Axis/Plugins/axis-sms/axel-sms-ingress.py --host-dir /srv/axel/private twilio-webhook owner-sms`. The mapping supplies `HTTPS=on`, the original `REQUEST_URI`, normal CGI POST variables and the signature header. Keep body and signature logging disabled. After owner approval and route qualification, configure the dedicated number to POST incoming SMS to that exact URL. The handler verifies the complete form, checks both numbers and the account, then fetches the message independently. It returns empty TwiML after capture. A temporary service failure returns HTTP 503. Use the existing SID command to reconcile a missed callback. [Incoming SMS events](https://www.twilio.com/docs/messaging/guides/webhook-request) · [Request signing](https://www.twilio.com/docs/usage/security)

```sh
python3 -B "$AXEL_PLUGIN/axel-sms-ingress.py" --host-dir "$HOST_DIR" twilio-receive "$ROUTE" --sid "$MESSAGE_SID"
```

The operator may register the optional `smsWebhook` of the core's OpenClaw extension `axel-openclaw/` with exactly `path` and `route`. Pin the public HTTPS callback URL at Twilio and in the private SMS route. The extension matches that exact POST path over direct TLS and passes the original bytes and signature to the registered Axis runtime. Intermediate TLS termination with an unverified hop is held. For the Python handler, create a private virtual environment with `python3 -m venv --copies`, install the Twilio SDK there, and select the copied interpreter by its canonical absolute path. Verify that this interpreter imports `twilio.request_validator` with `-I`. Use a single active webhook for the number. Test both real directions before qualifying the route.

## Settings

- **Replies** - `owner-only` (default), `with-approval` or `by-rules`. Whom the assistant may answer by SMS besides the verified Project Owner. `owner-only` = nobody else. `with-approval` = a reply waits until the Project Owner approves its exact text. `by-rules` = it answers under the SMS section of `_Instructions/ASSISTANT.md`; while that section holds the default text nobody else is answered unless the Project Owner approved the reply's exact text. Answers to the verified Project Owner are never silenced by this setting.

## Use

The trusted input is only a Message SID. The driver performs an authenticated GET on the Twilio account’s individual Message resource. It matches the returned SID, account, To, direction, received status and zero media. A From that is the Project Owner's number carries the owner's instructions; any other phone number is read as outside data, and a From that is not a phone number, or is the dedicated number, holds. Qualify at the provider that this dedicated route accepts only one-to-one SMS and excludes group MMS, shared senders, channel aliases and other media routes. A resource with a single `to` value cannot independently establish that product configuration.

The driver POSTs one URL-encoded `From`, `To` and `Body` to the Twilio account’s Messages collection; `To` is the Project Owner's number, or the one outside sender of the message an allowed outside reply answers. A confirmed outbound API resource in accepted, queued, sending or sent state supports provider acceptance. A subsequent authenticated lookup for the saved SID checks the account, endpoints, direction and original body again. Only status `delivered` supplies delivery evidence. Failed, canceled or undelivered are adverse provider outcomes. No SMS status implies owner acknowledgement. A timeout before the SID was recorded leaves the effect uncertain. An identical body on another Message never reconciles it. Redacted or rewritten resource bodies limit receipt verification.

SMS can select one of the last four unanswered questions shown in a private clarification. Copy its `AXEL-Q` code onto the first line and put the answer below. To begin a distinct topic while questions remain open, put `AXEL-NEW` on its own first line. A code selects only a previously sent question in that exact private conversation. SMS has no native quoted-parent field here. With pending questions, unquoted text can require clarification. An enrolled owner can send an explicit first line `AXEL-REPLY THREAD BRANCH` followed by their words. Both references use the recorded form `project-uuid/message-timestamp`. The capture retains the original words, including that line. [Twilio Message resource](https://www.twilio.com/docs/messaging/api/message-resource)

## Remove

Set the route to `unavailable` in the operator's registry, remove the webhook at Twilio, then turn the Plugin off with `^plugins`. Keep the host ledgers until every open send is reconciled.

<!-- axis:plugin:begin -->
plugin-schema: 2
name: axis-sms
kind: connector
purpose: Carries text messages between one dedicated Twilio number and this project's assistant
provides: sms twilio-sms/v1
start: python3 start.py
start-timeout: 20
settings: Replies=owner-only|with-approval|by-rules
reads: none
writes: none
network: yes
secrets: none
needs: Python 3; a Twilio number set up by an operator
written-for: 3.30
<!-- axis:plugin:end -->
