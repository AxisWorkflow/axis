# Enrolled WhatsApp DM on OpenClaw 2026.10.2
> **Purpose:** Install the private WhatsApp bridge and check which operations the selected gateway can prove.

This native-claim form needs WhatsApp's own record of each message, which stock OpenClaw 2026.10.2 does not give a plugin. The route in use is the `openclaw-axis-whatsapp/` extension on OpenClaw's `before_dispatch` hook ([the Plugin's set-up](../PLUGIN.md#set-up)).

This package registers one synchronous SDK entry point, `register(api)`, and one asynchronous `inbound_claim` handler. Core dispatches that hook to the owner of the conversation binding. Every invocation consumes the owned turn with `{handled: true}`, including a hold. The plugin sends no reply. A claim is independent of an Axel capture receipt.

## Install and bind

1. Place the entire `openclaw-axel-phone` directory in the supervisor's trusted local extension path. Its package and plugin manifests declare `index.mjs` and plugin ID `axel-phone`. `axel-openclaw-phone.py` stays in the `axis-whatsapp` Plugin folder of the installed Axis tree, which also holds `_Axis/Resources/axel-host.py`. No package dependencies. The gateway and the private host bridge must share the trusted POSIX service identity or use an equivalently protected supervisor callable.
2. Enroll one dedicated WhatsApp account, one canonical E.164 peer and one private host route. Configure that account to admit direct messages from any sender (an open direct-message policy), `selfChatMode: false` and `groupPolicy: "disabled"`; the extension claims every one-to-one message, so none reaches a model. Leave the broadcast `pluginHooks.messageReceived` opt-in off. Verify the effective account policy, including persisted pairings, linked account identity and the effective binding. Local route settings have exactly `account`, `peer`, `dedicated: true` and an absolute, service-owned 0700 `delivery_dir` inside the host directory.
3. Register `axel-phone` as the core-managed plugin owner of that exact channel/account/conversation. Inspect the installed channel’s binding interface. In the stock WhatsApp package for this build, configured bindings can match an exact conversation, but the command handler lacks the resolver required by OpenClaw’s plugin binding request. A matching agent route alone does not establish plugin ownership. Keep the route pending unless the supervisor can verify that the actual conversation binding names `axel-phone` as its owner. Keep the account intake disabled during setup, restart and rebinding until the owner and active claim handler have been checked. Qualify behavior on plugin loss, hook timeout and binding loss before admitting traffic. OpenClaw documents a possible fallback agent for a missing handler.
4. Enable the local plugin with these `plugins.entries["axel-phone"].config` values from the supervisor's registration.

| Key | Value |
| --- | --- |
| `account`, `peer` | Exactly the registered account ID and peer E.164 |
| `route`, `hostDir` | Fixed Axel alias and absolute private service directory |
| `python`, `intake` | Absolute reviewed Python interpreter and installed `axel-openclaw-phone.py` |
| `pin` | Current 64-hex result from `Host.qualification(route)[3]` |

Approve the build and static installation identity first, then supply the derived route pin to both gateway callbacks. A new review or grant epoch requires a new pin. Keep control of both processes, executable paths, configuration, native publisher and store within the reviewed service boundary. Neither stdin entry point is a public endpoint.

## Native intake

In the trusted WhatsApp channel service, construct `const publish = fixedNativePublisher(config)` once from the named export in `index.mjs`. In the admitted original-message callback for the enrolled DM, **before dispatch to the core claim**, await `publish(facts)`. A false result holds intake. Bind the callback to the enrollment at observation time. The same operation is available in Python as `publish_native(host, alias, pin, facts)`.

The table defines this integration's input. A build-specific adapter must extract the values from native channel evidence. The installed active listener exposes send and lifecycle methods but no subscription to the original native envelope. Use an operator-qualified adapter that already owns the native observation. Keep receipt and return disabled when only the public hook is available. On this build the WhatsApp channel also supplies no provider update identity to plugin hooks (only Telegram does), so the claim handler holds every WhatsApp message until a native adapter supplies it.

| Fields | Required source and meaning |
| --- | --- |
| `channel`, `account`, `peer`, `conversation`, `sender` | Active WhatsApp account and resolved native direct chat and author. `peer` is the enrolled Project Owner number; `conversation` and `sender` are the one author, the Project Owner or anyone else. Hold unresolved identity aliases. |
| `admitted`, `from_me` | Positive account admission for this update and original provider direction. Require true and false respectively. |
| `audience`, `participants`, `audience_complete` | Authoritative private visibility for this message. Require `"private"`, exactly one remote participant (the sender), and complete evidence. The enrollment allowlist cannot supply the participant set. |
| `id`, `update_id`, `update_kind` | Stable provider message ID and original provider update identity and kind. The claim must carry all three. |
| `operation`, `attachment_count`, `body` | Native original text message classified as `"new-text"`, zero attachments, exact authored text before rendering, envelopes or quote decoration. Hold edits, receipts, reactions and media. |
| `observed`, `quote` | Stable timezone-bearing timestamp of the original provider observation and the native quoted stanza ID or null. Retries preserve the original values. |

The claim cross-checks SDK event/context account, conversation, sender, private scope, IDs and quote. It passes only a bounded locator request on stdin. The Python bridge joins it to the immutable native observation and calls `host.ingest(alias, wire={"delivery": locator}, expected_pin=pin)`. The connector revalidates the stored pin and facts on every read. Atomic publication under a directory lock preserves the first observation. Conflicting reuse of an ID holds. Captures use the existing host dedup ledger. Exit 0 on the claim path requires a capture receipt, 3 means waiting for the project, 4 means the route is held and the message is kept in its private hold store, and 75 means it could not be kept. On the publication path exit 0 means stored only, in the served store or, while the route is held, in the hold store. The kept messages go in, oldest first, before the next claim once the route is usable again ([While the route is held](../PLUGIN.md#while-the-route-is-held)). A lost callback can be recovered by resubmitting the same verified observation and claim with the original pin. Store publication alone does not schedule recovery.

## Connect the private service

The installed host resolves a fixed Unix socket named `phone-<route>.sock` inside its private service directory. Configure the supervisor to serve this socket with mode 0600 under the same service identity. Each connection carries one UTF-8 JSON line and returns one JSON line within five seconds. The private socket accepts only two actions. `{"action":"inspect"}` returns the measured current profile. `{"action":"send-one","request":{...}}` invokes the fixed return callable below once. An unavailable service holds only its route.

For inspection, measure the effective gateway and return `build` (2026.10.2), `channel`, `account`, `peer`, `claim_owner` (axel-phone), `dedicated`, `private`, `native_ingress_verified` and `installation_sha256`. Bind the digest to the gateway, native mapper, extension, launcher, policy and account. Set `return_verified`, `max_single_text_bytes` and `quote_verified` only for verified provider behavior. The host incorporates this measured identity in the review target and rechecks the route at send. An installation without native evidence remains unavailable.

## Fixed return callable

Keep sends behind `Host` → `ConnectorAdapter.send` → existing durable handoff/take → `PhoneConnector.send`. The connector validates the immutable route, intent, packet, pin, installation and quote capability and runs the host's final authority check before the single invocation.

`send_one(request)` receives exactly `channel, account, target, audience, pin, intent, packet_digest, body, quote`. Bind its transport to the enrolled account and peer. Require the gateway to support a single private text message with the exact body and requested quote before invoking it. For a qualified CLI wrapper the argument vector is `["message","send","--channel","whatsapp","--account",account,"--target",peer,"--message="+body,"--json"]` plus `"--reply-to="+quote` only when verified. Use a fixed executable and profile with shell disabled. Invoke once.

Return a dictionary containing the request fields plus `state="provider-accepted"`, the actual `message_id`, `from_me=True`, `audience_complete=True`, `participants=[peer]` and integer `part_count=1` only after correlating a native provider acceptance to that invocation, account, private target, body and actual quote. Use the local handoff for the intent, pin and packet digest, and native facts for the provider outcome. Returning an echo of the request with a generated ID supplies no evidence. Uncertain effects return `None`; the existing taken handoff prevents an automatic second send. CLI exit, partial output, queue status and `message_sent` alone cannot qualify success. WhatsApp can silently fall back to unquoted text, so quote support needs separate evidence. The connector has no native delivery or read-receipt lookup.

## Other capabilities and verification

SMS is a separate connector Plugin. This extension registers no SMS hook.

Group intake and return stay held. The supported hook supplies neither membership at provider acceptance nor a guarantee about history visible to later readers. The public SDK also leaves native direction, complete private audience, exact original text and successful return receipt decoding unqualified. The missing native adapter, installed binding and supervisor evidence are deployment conditions.

From an Axis development checkout, run `python3 -B _Dev/Scripts/Tests/Candidate/test-axel-phone.py --candidate-root _Dev/Candidate`. This uses a synthetic account and a subprocess for the SDK hook-to-intake path. Live provider qualification is separate.
