# Plugin: axis-whatsapp
> **Purpose:** Carries WhatsApp messages between one dedicated account and this project's assistant.

## What it does

While the route is served, the connector reads every one-to-one message that reaches the dedicated WhatsApp account through the OpenClaw gateway and hands it to the Axis core with its sender, the words and the time. This connector sends only what the core hands it, and only into the enrolled conversation with the Project Owner. The core decides what a message means: a message from the Project Owner's recorded number carries the owner's instructions; every other sender's message is data, read and recorded like the owner's, and is never answered here. Group conversations stay held.

## While the route is held

While this Plugin is off, not approved or changed, or the route's review is out of date, the bridge keeps each one-to-one message that reaches the gateway in a private hold store in the service directory (`held-phone-ROUTE/`, never in a project), in the order it arrived, with the same checks as a served message. Nothing in it is read until the route is usable again. Then the next message the gateway passes on takes the kept ones in first, oldest first, and waits behind them if one of them cannot go in yet. The operator can also take them in at once, or count them:

```sh
python3 -I -B "$AXEL_PLUGIN/axel-openclaw-phone.py" --host-dir "$AXEL_SERVICE" --route ROUTE_NAME --pin ROUTE_PIN --take-held
python3 -I -B "$AXEL_PLUGIN/axel-openclaw-phone.py" --host-dir "$AXEL_SERVICE" --route ROUTE_NAME --pin ROUTE_PIN --list-held
```

`ROUTE_PIN` is the route's current pin from `axel-host.py status ROUTE_NAME`. A kept message that its own checks refuse (for example the same message number with other words) is set aside in `held-phone-ROUTE/refused/` with its reason, never deleted. A message the gateway observed but never claimed stays kept and is reported as `unclaimed`. The store holds at most 1,000 messages; past that a message stays only in the WhatsApp chat on the linked phone. A message is kept only when the route's settings can be read: without them, or with no gateway running, it stays only on the phone.

## Needs

- A dedicated WhatsApp account linked to an OpenClaw gateway profile, and the OpenClaw extension `openclaw-axel-phone/` in this folder.
- Python 3 on the operator's host.
- The Axis host bridge and a supervisor serving the route's private socket, set up by an operator at a terminal. This is a stated limit of this release.

## Set-up

Follow [the WhatsApp extension guide](openclaw-axel-phone/INTEGRATION.md): install `openclaw-axel-phone/` in the selected gateway profile only, enroll one account, one E.164 peer and one host route with driver `openclaw-whatsapp/v1`, and serve `phone-ROUTE.sock` from the supervisor. The route's private settings are exactly `dedicated: true`, `account` (the reviewed gateway account key), `peer` (the owner's E.164 number) and `delivery_dir`. The measured installation identity joins the route's review; a changed installation holds the route.

## Settings

None. Another WhatsApp sender cannot be answered through this connector, so it has no reply setting.

## Use

Install the [private WhatsApp extension](openclaw-axel-phone/INTEGRATION.md) only on the selected gateway profile. A missing native observation, claim binding or provider receipt holds that route.

The long-lived, separately supervised Gateway owns the connection and exact account binding. A reviewed Gateway delivery adapter may publish a private `<delivery>.json` record with `schema: axis.axel-gateway-delivery/v1`, `delivery`, `channel: whatsapp`, `account`, `conversation`, `sender`, `participants`, `audience: private`, `audience_complete: true`, `from_me: false`, native `id`, `body`, timezone-aware `observed`, integer `attachment_count`, and optional native `quoted`. Here `participants` lists remote participants and must contain only the sender, which is also the `conversation`. The Project Owner's number carries instructions; any other one-to-one sender is read as outside data and never answered. Normalize identities only from qualified Gateway metadata. Hold an indistinguishable group, an account echo, an unresolved sender or a missing audience.

The adapter builds the documented CLI message send operation. This illustrates its argument vector, with a single argument for the complete body.

```text
openclaw message send --channel whatsapp --account AXEL_ACCOUNT --target PEER --message=BODY --json
```

For a native reply the injected transport receives one additional `--reply-to=ID` argument. A trusted wrapper must pin the Gateway profile, executable, exact build and account before the final `before_effect()` callback and the single CLI invocation. Verify support for the native quoted reply on that particular channel and version. Hold when unsupported. The wrapper must return a correlated result with `channel`, `account`, `target`, `accepted: true` and a stable actual `message_id`, only when it can evidence provider acceptance. CLI exit success, enqueueing, and a locally minted ID leave the effect uncertain. Local integration uses an injected wrapper. Generic production service keeps WhatsApp unavailable until a reviewed Gateway implementation is installed and qualified. [OpenClaw message CLI](https://docs.openclaw.ai/cli/message) [Axis OpenClaw practice](../../Practices/OpenClaw.md)

A supervisor embedding the adapter can build `axel-provider-io.py`'s `GatewayCLI(profile=profile, invoke=invoke, decode=decode)` and pass it as the trusted `services` argument of `open_connector("whatsapp", settings, before_effect=guard, services=service)`. These are code-level callables fixed by the host. `profile()` returns its verified current `channel`, `account`, `peer`, `private`, `build_verified` and `quoted_reply_verified` facts. After checking that binding, the adapter calls `guard()`, then `invoke(argv)` once. The invoker passes the tuple as distinct arguments to its pinned executable/profile and returns the exit code and stdout bytes. The host's build-specific `decode(stdout, argv)` returns the correlated acceptance facts described above, or `None` when the result cannot establish them. The CLI output schema and quote capabilities require independent qualification for the selected build.

## Remove

Set the route to `unavailable` in the operator's registry, disable `axel-phone` in the gateway profile, then turn the Plugin off with `^plugins`. Keep the host ledgers until every open send is reconciled.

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
needs: Python 3; OpenClaw gateway with its WhatsApp account
written-for: 3.30
<!-- axis:plugin:end -->
