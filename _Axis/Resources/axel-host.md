# Run Axel on a private operator host
> **Purpose:** Deploy, qualify and dry-run an owner-private connector for a registered Axis project.

The local bridge accepts an opaque provider delivery locator, captures the verified words for a registered project, and returns a Message authored in that project to its pinned owner route. The operator can qualify a dedicated Gmail mailbox, SMS number and a private WhatsApp conversation, each carried by its connector Plugin ([Connector Plugins](axel-connectors-README.md#connector-plugins)). Provider qualification, project authorization, and delivery are separate observations. A provider acceptance alone leaves delivery unconfirmed. For the dedicated Gmail mailbox of a single owner, Main runs **Connect Gmail** instead, which does every step below from project records and the owner's own mail ([Gmail Plugin](../Plugins/axis-gmail/PLUGIN.md#set-up)); this guide stays the route for SMS, WhatsApp and a gateway that serves several people.

## Register the owner's choices

1. Ask which project receives private requests. Record its existing UUID, canonical absolute root, existing local Main session, and an existing Axel or Assistant session admitted on a manual project-wide surface. Confirm that the active Main owns the local placement. The supervisor updates session IDs only after normal Axis admission or placement handoff. Group audiences and OpenClaw chat sessions remain unavailable. Qualify the fixed return service separately for each private phone route. [Strict chat gate](../Practices/OpenClaw.md#strict-chat-gate)
2. Install the reviewed Axis tree, `_Axis/Resources/` with the connector Plugins in `_Axis/Plugins/` beside it, in an operator-controlled directory outside every served project. In each served project the owner turns the route's Plugin on with `^plugins`; until then the route is held. Use an OS service identity or equivalent isolation that prevents projects, model tools, other users and incoming events from reading or writing its code, credentials, ledgers and review files. Grant the service only the required project access. A process sharing that privilege can act as the operator. The shipped CLI requires POSIX ownership and no-follow file access. A host with insufficient isolation stays unavailable, except that a gateway only the owner uses may run under the owner's own login with Main as its operator (`OPERATOR_UNDER_OWNER_LOGIN` in `axel-host.py`, on). There the OS does not stop a misbehaving Main from changing gateway files; the route approval's target detects a change and holds the route until a new route approval.
3. In the operator's shell, set `AXEL_RUNTIME` to the installed resource directory and `AXEL_SERVICE` to a canonical private path outside every project. The following commands create the directory for a new installation. Existing installations retain their ledgers across restarts.

```sh
umask 077
mkdir -m 700 "$AXEL_SERVICE"
python3 -I -B "$AXEL_RUNTIME/axel-host.py" --host-dir "$AXEL_SERVICE" init-ledger
```

Create `registry.json` inside that directory. The following exact schema uses fictional registration values. Substitute the owner's actual choices. Use one named route per exact peer. When several projects may author a private return, add their UUIDs to `authors` and register each project. The bridge resolves a quoted answer to the responsible author before opening its project.

```json
{
  "schema": "axis.axel-host/v1",
  "bindings": {
    "mode": "local-operator",
    "home": "13c839ea-be65-491a-ae07-4d908fb245c6",
    "owner": "local-owner",
    "accounts": [{"account": "+12025550101", "transport": "sms", "dedicated": true}],
    "routes": [{
      "route": "owner-sms", "transport": "sms", "account": "+12025550101",
      "conversation": "+12025550102", "audience": "private",
      "project": "13c839ea-be65-491a-ae07-4d908fb245c6",
      "authors": ["13c839ea-be65-491a-ae07-4d908fb245c6"],
      "senders": ["+12025550102"], "qualified": true
    }]
  },
  "projects": {
    "13c839ea-be65-491a-ae07-4d908fb245c6": {
      "root": "/srv/axis-projects/oversight", "surface": "desk",
      "main": "2026.01.02.03.04.05.100Z", "axel": "2026.01.02.03.04.05.101Z"
    }
  },
  "routes": {"owner-sms": {"mode": "pending", "service": "local-operator", "driver": "twilio-sms/v1", "project_grants": 1}}
}
```

`"project_grants": 1` has each authoring project grant its operations itself ([Project operation grants](#project-operation-grants)); `axel-gateway-map.py` enrolls a route only with it.

4. Create `settings.owner-sms.json` with the dedicated connector settings. An SMS example follows. Record the SHA-256 of the credential file's exact bytes, including a final newline if present. Keep credentials and the WhatsApp delivery directory under the private service directory. Check the connector Plugin's qualification and field requirements. [Connector setup](axel-connectors-README.md)

```json
{
  "account": "+12025550101", "peer": "+12025550102", "dedicated": true,
  "account_sid": "AC00000000000000000000000000000000",
  "single_recipient_sms_only": true,
  "credential_ref": "/srv/axel-private/sms.key",
  "credential_sha256": "0000000000000000000000000000000000000000000000000000000000000000"
}
```

For Axel's dedicated Gmail mailbox, register the email route with `"driver": "gmail-web/v1"`, connect the mailbox with the `axis-gmail` Plugin's `axel-gmail-enroll.py`, then create `settings.owner-gmail.json` with the printed `session_sha256`. Its `driver` must match the registry. [Gmail Plugin](../Plugins/axis-gmail/PLUGIN.md)

```json
{
  "account": "assistant@example.test", "peer": "owner@example.test", "dedicated": true,
  "driver": "gmail-web/v1", "authserv_id": "mx.google.com",
  "session_ref": "/srv/axel-private/gmail-session.json",
  "session_sha256": "0000000000000000000000000000000000000000000000000000000000000000"
}
```

Use mode 0600 for the registry, connector settings, credentials, route approval, and evidence. Private JSON is UTF-8, with unique keys, and limited to 128 KiB per file. Set the route to `unavailable` to hold it explicitly. An operator can use `trial` only with an injected transport in a disposable project under `AXEL_SERVICE/trial-projects/`. A production service cannot dispatch a trial.

## Approve one route

Run the read-only status check. Its exit status is zero for a readable pending, trial, unavailable or qualified registration. A refused check exits 2 and prints a reason.

```sh
python3 -I -B "$AXEL_RUNTIME/axel-host.py" --host-dir "$AXEL_SERVICE" status owner-sms
```

When ready for an owner-authorized route approval, set only the registration mode to `reviewed` and repeat the command. Until the route approval and evidence are present, it reports `pending` with a target digest. This identifies the binding, settings, driver, code, runtime, private service directory, both delivery ledger identities, project roots and surfaces. The status check makes no network requests. Independently qualify the dedicated account, authenticated inbound identity, complete private audience, exact authored return, receipt correlation, and recovery from an uncertain effect under this build. Preserve the real observations in the operator's private records. Each check below takes the SHA-256 of its retained evidence. The operator attests these facts. The program verifies the binding and integrity of the attestation.

Write `evidence.owner-sms.json` with these keys. Replace the illustrative values with the reviewed target and actual evidence digests.

```json
{
  "source": "operator-observed-provider",
  "target": "target digest from status",
  "checks": {
    "dedicated-account": "digest of the dedicated account check",
    "inbound-identity": "digest of the authenticated inbound check",
    "private-audience": "digest of the complete audience check",
    "immutable-return": "digest of the authored return check",
    "receipt-correlation": "digest of the matched receipt check",
    "uncertain-no-repeat": "digest of the interrupted return check"
  }
}
```

A `gmail-web/v1` route also requires `primary-mailbox`, `header-authenticity`, `thread-continuity`, `sent-copy-readback` and `model-change-continuity`; an `openclaw-whatsapp/v1` route requires `hook-claim`, `fail-closed-profile`, `attested-text` and `single-message-acceptance` ([WhatsApp Plugin](../Plugins/axis-whatsapp/PLUGIN.md#set-up)). A route approval with only the six standard checks holds the route.

Digest the evidence document as canonical JSON. An independent operator's route approval is the separate `review.owner-sms.json` with schema `axis.axel-live-review/v1`, the same `target`, a `reviewer` identity, the resulting `evidence_sha256`, and timezone-aware ISO `reviewed_at` and `expires` timestamps.

```sh
python3 -I -c 'import hashlib,json,sys; value=json.load(open(sys.argv[1],encoding="utf-8")); print(hashlib.sha256(json.dumps(value,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False).encode()).hexdigest())' "$AXEL_SERVICE/evidence.owner-sms.json"
python3 -I -B "$AXEL_RUNTIME/axel-host.py" --host-dir "$AXEL_SERVICE" status owner-sms
python3 -I -B "$AXEL_RUNTIME/axel-host.py" --host-dir "$AXEL_SERVICE" check owner-sms
```

Where the route's projects name different Project Owners, the gateway serves several people: the evidence also names its `operator`, and a route approval whose `reviewer` is that operator holds the route (`reviewer-is-operator`). Program identifiers, file names (`review.ROUTE.json`) and record schemas keep the word review.

### The owner's route approval

A Gmail route whose authoring projects all name the same Project Owner, who is the route's correspondent, can be approved by that owner instead of a second person. Connect Gmail writes it after the owner's round trip: an authenticated challenge carrying the binding fingerprint, the fixed reply, and the owner's one-word answer in the same thread. `review.ROUTE.json` then has schema `axis.axel-owner-review/v1`, `target`, `evidence_sha256`, `reviewed_at`, `expires` (a record of the expiry under the Setting at the time, null for No Expiration), `owner_messages` (the challenge's and the answer's Message-IDs) and `verdicts` (`verified` for both). The evidence has source `program-observed`, the `operator` session and `program` `axel-gmail-connect/v1`. Any other route, or projects that name different owners, refuses it (`owner-review-needs-one-owner`, `owner-review-not-allowed`); `OWNER_REVIEW` in `axel-host.py` turns it off. It expires only by the Gmail Plugin's Setting Route approval expiry (default No Expiration; the shortest Setting of the route's projects applies). Because the route approval binds the target, a changed binding, program, settings or account needs a new round trip whatever the Setting says. `status` shows which kind of route approval a route has (`review.kind`: `owner` or `operator`) and when it expires.

`status` returns the qualified route pin. `check` performs the session and placement dry run, opens no provider connection and sends nothing. The service rechecks the registration and receipt at each effect. A changed binding, credential pin, implementation, moved author project, changed or expired route approval, revoked session or lost placement holds the affected operation. Disable a route by atomically replacing the registry with mode `unavailable`, or withdrawing its route approval. Keep both ledgers intact for reconciliation. A replacement database invalidates the route approval; restoring earlier contents can lose the record of an effect. Resolve all outstanding operations before authorizing replacement storage. Once an effect has started, a revocation can prevent further attempts but cannot recall an accepted packet.

For optional private history, originals, approved mail intervals, backup checks and archive recovery, follow [Private channel history](Channel-History.md). Storage needs separate project and operator approval.

## Operator entry points

Only a trusted local supervisor runs these commands. The supervisor fixes the service directory and logical route. The default CLI accepts one bounded JSON object on stdin. It exposes no network listener or model tools.

| Command | Input | Result |
| --- | --- | --- |
| `ingest ROUTE` | `wire` | The connector obtains the authenticated message. The host selects its project, reserves one source Log and queues one capture for Main. Replaying a locator resumes an interrupted Log or Submission write. |
| `capture ROUTE` | `wire`, existing source `log` ID, `subject` | SMS uses `{"sid":"SM…"}`, Gmail `{"message":"GMAIL_ID"}` and WhatsApp `{"delivery":"…"}` with the private delivery locator. The connector authenticates or fetches the evidence. Axel queues one capture proposal. Main imports and decides on work independently. |
| `clarify ROUTE` | `project` UUID and imported `predecessor` Message ID | Main requests the saved clarification for a private ambiguous intake. The host checks its capture receipt, records Axel’s question on the neutral topic and sends it once. The response contains the operation and its current delivery state. |
| `reply ROUTE` | Author `project` UUID, local `predecessor` Message ID, stable `operation` and exact reply `body` | Main authors an answer on the recorded thread and branch, then sends it on the predecessor's retained private return pin. A restart between authoring and dispatch reuses that exchange. `reference` identifies the authored Message. |
| `send ROUTE` | Author project UUID, authored `message` ID, stable `operation`, original `pin`, `audience` equal to `private` | The host loads the project's original words and return destination, records preparation, commits one claim, and checks session and qualification at the provider effect. Reusing the same input reconciles the original intent. |
| `reply-outside ROUTE` | `project`, captured `event_key`, exact `message`, stable `operation`, and `approval` when the Plugin's Replies setting needs the owner's approval | Answers the one sender of a captured open message, only as the connector Plugin's Replies and Answer unverified mail settings allow. `approval` is the SHA-256 of the canonical JSON of `[event_key, message]`. Obtain any required consent from the Project Owner before supplying that digest. A digest binds the words to the event but cannot prove who authorized them. To reconcile, reuse the exact operation and message with the original approval when required. |
| `inspect ROUTE` | `project`, `operation` | Local ledger state, evidence, pin, body digest and historical observations. A retained terminal provider failure is exposed alongside the last evidenced positive state. |

For an ordinary incoming message, if Axel’s registered private session is absent and its authorization still holds, automatic ingress keeps the authenticated words and the original routing decision in the private service ledger. The callback returns only after retention. Run `pending ROUTE` to see waiting tickets, then `resume ROUTE` with `{"ticket":"…"}` after normal project entry and registration. Resume uses the retained message even when the provider is offline. A revoked route, another project or a changed account cannot consume a ticket.

### Wake on a private message

A dedicated supervisor may bind a user-owned Unix datagram socket named `incoming.sock` inside the private service directory with mode 0600. Each best-effort hint contains only `route` and `ticket`. On startup or after a lost hint, the first 100 entries in the `wake` list from `pending ROUTE` identify outstanding events. A hint can be duplicated and grants no authority.

For a route the owner selected, record one named project authorization in a Log. The operator then creates a mode-0600 `incoming-wake.ROUTE.json` in the service directory. Set `schema` to `axis.axel-incoming-wake/v1`, `project` to the authorized UUID, `route_pin` to the qualified incoming pin and `purpose` to `handle-private-incoming`. Include `issued` and `expires` as timezone-aware ISO dates, `max_age_seconds` for old messages, `authority_ref` and `authority_sha256` for the exact project Log, and `adapter_sha256` for the operator’s reviewed mode-0600 `incoming-host.py`. Keep this file and adapter outside every project. Remove the mandate to withdraw wake authority.

The supervisor calls `axel-incoming-wake.py`’s `request(host, route, ticket, request_normal_entry=…, request_existing=…)` with the two functions already loaded from that fixed adapter. The first receives a project-bound handoff and must atomically request normal project entry if absent. The second also receives the exact registered Main session and marker device/inode and must signal that same session. Neither may create a marker or put message text in a startup prompt. A host that cannot guarantee these operations uses the pending queue. Each ticket claims at most one callback. An uncertain or refused result is held for reconciliation. After normal startup, Main restores its registered private Axel, resumes any waiting ticket, imports the resulting Submission and handles the request through the normal project workflow. A host-accepted request records only the handoff. It establishes neither project startup nor delivery.

On a `clarify` ingress result, Main imports the returned `capture_receipt` and uses `clarify ROUTE` with the imported ID. Both the owner’s exact words and the proposed question survive a closed or unavailable Main. An inbound callback queues the exchange. Main’s separate call sends the question.

The connector Plugins' Twilio and Gmail entry points construct their authenticated input and call `Host.ingest`. A Gmail route's `wire` is `{"message":"GMAIL_ID"}`, supplied by the monitor or `gmail-receive`. Follow the instructions in each [connector Plugin](axel-connectors-README.md#connector-plugins).

After the owner authorizes a trial on the actual reviewed account, a supervisor may use the following forms with its privately generated input files. These commands may contact the provider.

```sh
python3 -I -B "$AXEL_RUNTIME/../Plugins/axis-sms/axel-sms-ingress.py" --host-dir "$AXEL_SERVICE" twilio-receive owner-sms --sid "$PROVIDER_MESSAGE_SID"
python3 -I -B "$AXEL_RUNTIME/axel-host.py" --host-dir "$AXEL_SERVICE" reply owner-sms < "$AXEL_SERVICE/reply.json"
python3 -I -B "$AXEL_RUNTIME/axel-host.py" --host-dir "$AXEL_SERVICE" inspect owner-sms < "$AXEL_SERVICE/inspection.json"
```

For example, after Main imports the Submission, the supervisor can prepare `reply.json` with the imported Message ID as `predecessor`. The same four fields identify a replay.

```json
{"project":"13c839ea-be65-491a-ae07-4d908fb245c6","predecessor":"2026.01.02.03.04.05.102Z","operation":"renewal-answer-1","body":"The revised quote is ready for review."}
```

A crash or timeout after the transport claim leaves the send uncertain. Keep the same operation, pin and database. A new operation or replacement ledger cannot reconcile an earlier send. SMS can inspect the exact previously observed provider message ID. A submitted packet with no independently recoverable provider ID can stay uncertain. Gmail records acceptance only from its read-back sent copy. Confirmed delivery and owner acknowledgement require their own observations.

The routine supervisor obtains a project-scoped object with `Host(host_dir).routine_router(root, session, route, before_send=guard)`. The final callback revalidates the Job mandate and quiet period. The scoped methods retain the existing route pin, prepare, deliver, reconcile and inspect signatures. Every returned receipt binds the project, operation, reference, route, audience, pin, body SHA-256, and evidence kind. [Scheduled brief and wake](axel-routines.md)

## Project operation grants

Gmail and new registry mappings bind receive, same-thread reply, new notification and external wake independently. The operator displays the enrollment binding using `axel-gateway-map.py --host-dir SERVICE_HOME status`. For each authoring project, its Main records the selected operations under the bound project surface using [Axel setup](../Commands/axel.md). Route status displays provider qualification, the operations granted by each authoring project and whether any project grant is present. A missing operation holds that use. Credential verification and carrier observation establish separate facts. A changed project grant invalidates the previous return pin across its route. Reconcile queued work under its original scope.

Use `axel-gateway-map.py` with the preview and apply steps in [gateway setup](../Commands/openclaw.md). A request such as `{"action":"enroll","old_route":"owner-mail"}` advances a fresh pending binding to the review stage. Read its binding fingerprint **after** this step. The project confirms that fingerprint. The provider stays pending while evidence is missing. `{"action":"suspend","old_route":"owner-mail"}` stops the route. Reconcile outstanding effects before remapping onto a fresh alias.

## File locally and revoke a linked owner

On an authenticated owner-private route, start a new message with
`AXEL FILE-ONLY <project UUID> <optional request ID>`. On the next line write
`Source: <owner-supplied label>`, then a blank line and the forwarded text.
A cross-project filing also needs an explicit receive grant in the target.
Keep the request ID to retry across deliveries. The host returns a local filing
handle as its capture receipt and the disposition filed-local. Use inspect-filing with project and filing_id on the same private route.

To revoke a principal, capture the exact private owner instruction
`AXEL REVOKE-PRINCIPAL <project UUID>` in the project. The local operator then
uses revoke-principal with project, event_key, pin and the capture submission.
The subject is the registered owner, across all linked handles in that project.
Revocation persists across restarts and route reenrollment. Filing never executes a
command found in forwarded text. Both operations require an active project Main.

## Gmail receiver maintenance

From the private project terminal, use the same project, Main, Assistant, route and service options for these maintenance actions. Keep the service stopped throughout repair.

- `check-connection` reads the local registration, sessions, approval and saved position. An unknown result needs a separate check. This action never opens the mailbox.
- `stage-runtime` checks or installs an operator copy beside the old one and returns before setup. Use the approved project copy and a private operator directory outside the project.
- `repair-preview` checks one dormant private receiver and returns the proposed session fields and a ticket. Verify the mailbox, absence of another operator, and retirement of the old sessions. With the owner's approval of the exact preview, use `--confirmed-idle repair-apply TICKET`. Keep the private recovery directory beside the service. If interrupted, use the same ticket only after checking for intervening activity. Conflicts, pending mail, an uncertain send or an existing monitor require separate reconciliation. These actions leave service approval and delivery to the ordinary checks.
