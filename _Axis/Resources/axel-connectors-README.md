# Axel dedicated messaging connectors
> **Purpose:** Receive and return private messages over individually qualified accounts, through connector Plugins.

An operator can enroll one private Gmail mailbox, SMS number or WhatsApp account for the owner's chosen home project. Each channel is carried by a connector Plugin: `axis-gmail`, `axis-sms` or `axis-whatsapp` in `_Axis/Plugins/`, or the owner's own. Mail works with Gmail only; this is a stated limit. Live group disclosure requires provider evidence of both membership at acceptance and later history visibility. Each channel has its own private account, exact owner peer, code identity, qualification and return route. During a trial all receipts carry `offline-fixture` evidence.

## Host operations

The normal host operations use the following arguments. `INSTALL` is the trusted installed resource directory, `HOST_DIR` is the canonical absolute path of the private operator service directory, and `ROUTE` is the enrolled logical alias. Run the commands in the operator service context. A project message cannot select any of those three values.

```sh
python3 -B "$INSTALL/axel-host.py" --host-dir "$HOST_DIR" status "$ROUTE"
python3 -B "$INSTALL/axel-host.py" --host-dir "$HOST_DIR" check "$ROUTE"
python3 -B "$INSTALL/axel-host.py" --host-dir "$HOST_DIR" capture "$ROUTE" < capture.json
python3 -B "$INSTALL/axel-host.py" --host-dir "$HOST_DIR" send "$ROUTE" < send.json
python3 -B "$INSTALL/axel-host.py" --host-dir "$HOST_DIR" inspect "$ROUTE" < inspect.json
```

`capture.json` contains exactly `wire`, `log` and `subject`. The operator supplies the existing project source Log ID and subject. Each connector names its `wire`: Gmail uses `{"message":"GMAIL_ID"}`, WhatsApp `{"delivery":"64 lowercase hex digits"}` and SMS `{"sid":"SM followed by 32 hex digits"}`. The service obtains the words and sender from the authenticated delivery. The host queues a Submission, which the project's Main can import. After Main records a question or answer, `send.json` contains exactly its project UUID as `project`, local authored Message ID as `message`, stable send key as `operation`, original capture's `return_pin` as `pin`, and `"private"` as `audience`. Reuse all five fields when inspecting the result through `send`.

For `inspect.json`, supply the same `project` and `operation`. This reads the saved outcome without initiating a send. A terminal provider failure remains visible across restart.

## Register a dedicated account

Ask the owner which project should receive private messages and which dedicated accounts may serve it. Configure the host's protected `registry.json` using a manual private project-wide Axel surface, existing Axel and Main sessions, transport, dedicated account, exact private conversation, single permitted sender and author project UUIDs. For these drivers `conversation` and the sole `senders` element both equal `peer`. Use service `local-operator`. Start with mode `pending`. Mode `trial` requires explicit in-process transport injection against a disposable project. Live email and SMS require the bridge's independently reviewed exact target and operator evidence.

Keep `settings.ROUTE.json` and referenced files under the private service directory outside project roots. Directories must be owned by the service user with mode 0700, and files must be private regular files, mode 0600. Use canonical paths without links. Separate the service account and spool writer from project processes. An owner-only directory under a shared OS identity offers no isolation from other code running as that identity.

| Transport, driver and Plugin | Exact private settings |
| --- | --- |
| `sms`, `twilio-sms/v1`, `axis-sms` | `dedicated: true`, `account` and `peer` as distinct E.164 numbers, exact Twilio `account_sid`, `single_recipient_sms_only: true`, `credential_ref`, `credential_sha256` |
| `email`, `gmail-web/v1`, `axis-gmail` | `dedicated: true`, `driver: "gmail-web/v1"`, `account` as the dedicated mailbox's address, `peer` as the owner's mailbox, `session_ref`, `session_sha256`, `authserv_id` (normally `mx.google.com`) |
| `whatsapp`, `openclaw-whatsapp/v1`, `axis-whatsapp` | `dedicated: true`, `account` as the exact reviewed Gateway account key, `peer` as the owner's E.164 number, `delivery_dir` |

The credential file contains the Twilio Auth Token. Record the SHA-256 of its exact bytes, including a final newline if present, in the private settings. Rotation requires reviewing the new digest. Live transport reads validate it again after authenticating or connecting and before the final host guard. Twilio uses a direct TLS connection to `api.twilio.com` with certificate verification, one account-scoped resource path, and no HTTP redirects. Keep private settings, credential hashes and provider identifiers out of project Messages.

## Connector Plugins

A route's connector is the Plugin that `provides` its transport and driver (see each `PLUGIN.md`). Shipped connectors are loaded from the installed Axis tree that holds the bridge: `_Axis/Plugins/axis-*/connector.py` beside `_Axis/Resources/`. The bridge serves a project's route only while the project's `_Axis/PLUGINS.md` shows that Plugin enabled and approved for its present files; otherwise every operation on the route is held with a reason that names the Plugin, such as `plugin-off-axis-sms`, `plugin-not-approved-axis-sms` or `plugin-changed-axis-sms`. The check runs again at each effect. Gmail resumes its inbox scan and reports gaps, including mail it cannot read. SMS stays with the carrier until the operator fetches it. The WhatsApp gateway keeps supported texts in private queues and holds checked messages while the route is unavailable. Check both counts with `--list-held` before changing a route pin (see each `PLUGIN.md`). A reviewed route's target includes the digest of every file of its Plugin, so a changed Plugin holds the route until it is reviewed again.

The reply choices are the Plugin's settings in `_Axis/PLUGINS.md`: `Replies` (`owner-only`, `with-approval`, `by-rules`) for Gmail and SMS, and `Answer unverified mail` (`never`, `by-setting`) for Gmail. A missing or invalid value is the default, `owner-only` and `never`. Answers to the verified Project Owner are never silenced by them.

The owner rules are the core's, the same for every connector. Only a message from the address or number recorded in the Project Owner file, verified by the provider (for mail SPF, DKIM and DMARC), is the Project Owner's instruction; the bridge reads every connector's event again and turns any other private claim from the route's peer into open data. Every other message the bridge receives is data, recorded like the owner's. The bridge alone decides whether an outside reply is allowed and builds the packet; owner returns and outside replies alike go through one take-once record, so one operation is sent once and a send that began without evidence stays uncertain. These rules bind what reaches the bridge: a user's own connector reports its own provider facts.

A user's own connector is a Plugin folder with `PLUGIN.md` (kind `connector`, `provides: {transport} {driver}`) and `connector.py`. The loader sets `core` (this folder's `axel-connectors.py`) before the file runs; the file defines `TRANSPORT`, `DRIVER`, `settings_keys(settings)` and `open(settings, *, services, before_effect, before_request)` returning a connector, normally a subclass of `core.PrivateRoute` that builds its events with `event`, `outside_event` or `mail_event` and sends only the packet it is handed after `destination` and `before_effect`. The bridge loads it only when the route's registration in `registry.json` names it, `"plugin": {"name": "...", "fingerprint": "..."}`, and the home project's Plugin list shows that fingerprint enabled and approved. Axis cannot stop a user's own connector from going around the core, for example by sending on its own; that is the responsibility of the user who installs it. The Axis project does not write, review, test or support a user's own Plugins.

## Receive messages without a custom feeder

Each shipped connector Plugin carries its own entry point, run as the operator service identity: `axel-gmail-ingress.py` and `axel-gmail-monitor.py` in `axis-gmail`, `axel-sms-ingress.py` in `axis-sms`, and the WhatsApp extension's intake `axel-openclaw-phone.py` in `axis-whatsapp`. Each calls `Host.ingest` on the fixed alias. For ordinary intake the bridge checks the provider facts, audience and project, validates the registered Axel session and writes a source Log and a Submission. A duplicate reuses the original receipt. Main imports the Submission and decides what work to admit. If the registered private Assistant is absent and its registration remains valid, check `pending ROUTE` for waiting tickets. Restore the session and use `resume ROUTE` on the same approved route. A revoked session cannot use this fallback. A verified standalone `AXEL FILE-ONLY` instead uses the target’s active Main to save a local filing. No entry point creates a session or starts a model process. The core's OpenClaw extension `axel-openclaw/` serves two of them: it polls Gmail routes and receives the signed SMS webhook.

## Qualify and recover

Demonstrate a private inbound capture, actual project-authored reply to the pinned peer, two simultaneous questions, group and wrong-account refusal, and restart after losing a send response. Verify what the provider says about delivery and confirm that no new send or project work appears after restart. Obtain separate evidence for each account and channel, and keep that qualification with the operator's private host state. The test suite produces synthetic observations only.

The bridge commits its uncertain state and claims the packet before calling a connector. A repeated send with the original operation reconciles the same intent. If evidence is missing after an interruption, keep that operation open. No connector searches by similar text, infers owner acknowledgement, or autonomously resends. Existing manual project workflows remain available when the host bridge, trusted ingress or Python is unavailable.

## Run the offline rehearsal in a development checkout

From the integrated development root, run the following command. It copies the helpers and Plugins to a disposable install, creates synthetic projects, and injects mailbox, HTTPS and Gateway operations. Python 3 and the POSIX private-file checks are required for this host bridge.

```sh
python3 -B _Dev/Scripts/Tests/Candidate/axel-connectors-test.py --candidate-root _Dev/Candidate -v
```
