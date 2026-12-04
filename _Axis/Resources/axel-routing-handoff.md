# Axel transport handoff
> **Purpose:** Exercise route binding, one-shot delivery and receipt recovery on a disposable project.

Axel can exercise private home and exact project group routes with synthetic messages. The host owns its dedicated accounts, provider identifiers and transport state. The project retains its authorized Message, source, logical channel, pinned return route and observed outcome. All evidence produced by these offline adapters is marked `offline-fixture`.

For the separately qualified operator service, see [Run Axel on a private operator host](axel-host.md).

## Bind a route

Ask “Which project should receive your private messages to Axel?” Use its UUID as `home`. A single project can name itself. Configure one verified owner identity per dedicated account. List each permitted author explicitly. Bind a WhatsApp group to an exact conversation identifier and its own project UUID. The group project is its sole author. Group names, folders and recent activity have no routing authority.

A single-project private fixture uses one account and one route.

```json
{
  "mode": "offline-fixture",
  "home": "13c839ea-be65-491a-ae07-4d908fb245c6",
  "owner": "synthetic-owner",
  "accounts": [
    {"transport": "whatsapp", "account": "synthetic-bot", "dedicated": true}
  ],
  "routes": [
    {
      "route": "owner-direct", "transport": "whatsapp", "account": "synthetic-bot",
      "conversation": "synthetic-peer-1", "audience": "private",
      "project": "13c839ea-be65-491a-ae07-4d908fb245c6",
      "senders": ["synthetic-owner-on-this-account"],
      "authors": ["13c839ea-be65-491a-ae07-4d908fb245c6"], "qualified": true
    }
  ]
}
```

Here `qualified` describes the synthetic route. Every live configuration is held. Keep this configuration and the local SQLite state in a private host directory. The CLI is a trusted operator interface. Project sessions should see only their own scoped capture, packet or outcome.

## Run a local handoff

Run `python3 axel-routing.py --state DIR --config FILE --driver local-handoff COMMAND` from the installed resource directory. Commands take one UTF-8 JSON object on stdin. The checked fixture demonstrates the complete exchange, including the host process restarting between steps. From the development root, run `python3 -B _Dev/Scripts/Tests/Candidate/test-axel-routing.py --candidate-root _Dev/Candidate`. The test runs helper processes only in disposable directories.

1. **Admit an event.** The host supplies a verified transport, dedicated account, exact conversation, audience, sender, stable provider message ID in `id`, actual `body` and timezone-aware ISO `observed` time. SMS and email also require the complete `recipients` list to contain only the dedicated destination. `receive` returns an opaque event key and a project-scoped decision. A WhatsApp quote uses `quoted`. Email uses `in_reply_to` or the immediate parent in `references`. A verified private owner can specify both `thread` and `branch` across authorized private channels. The recorded return destination stays pinned. An unquoted response with pending questions returns a clarification. An explicit `new_topic` opens a topic.
2. **Capture and review.** `receive-project` takes the event plus a host-selected disposable project `root`, bound Axel `session`, source `log` and `subject`. The project must exist under `DIR/projects/`. Its `.axel-offline-fixture` file contains `{"schema":"axis.axel-offline-project/v1","sessions":{"owner-direct":"AXEL_SESSION_ID"}}`, substituting the actual fixture session ID. Use the same source Log for every retry of that event. Main imports the returned Submission and independently decides whether to admit work. Group observations have participant scope even when the owner wrote the message.
3. **Prepare the answer.** A project Main records the outgoing question or answer through `axel-threads.py send`. Use `owner` as recipient for a private route and `group` for a group. `send-project` takes `root`, Main `session`, local authored `message`, stable `operation`, retained `pin` and `audience`. It checks the authored record, prepares its exact words, and writes a local notification. For an authorized routine, use `route-pin` at setup and retain its digest. At delivery, `prepare` takes the author project, occurrence operation, stored pin, route, audience, local Job reference and retained body. `deliver` stages that preparation.
4. **Take the packet once.** `take-handoff` takes the author `project` and `operation`. The host receives the intended audience, exact destination, words, originating project, Axis reference, any native reply identifier, and a digest of the complete packet. Taking it twice returns `already-taken`. At this boundary the state is `uncertain`. The handoff itself supplies no provider receipt.
5. **Reconcile an observation.** `observe-handoff` takes the same project and operation plus an `observation` with `intent`, `packet_digest`, `transport`, `account`, `conversation`, `audience`, `provider_id`, `state` and timezone-aware `observed`. Owner acknowledgement also requires the exact verified private `sender`. A wrong account, audience, packet digest, provider ID association or sender holds. `inspect` shows the durable state history. A retry of `send-project` or routine notification projects the latest observation into its project under the same operation. A missing observation leaves the effect uncertain and keeps the packet from being taken again.

A host integration can supply its own factory to `Router(state_dir, config, adapter_factory=...)`. The factory receives the host state directory and the contract module. The adapter implements `TransportAdapter` with a stable driver identity, evidence kind, `send(intent, packet)` and `lookup(intent)`. Lookup returns the exact intent, packet digest, provider ID, observed time and state, or `None`. The core validates the receipt against its saved intent and current binding. The CLI has a fixed driver list. The offline Router admits only the offline evidence kind. See [adapter contract](axel-routing-contract.py) and [local handoff](axel-routing-handoff.py).

## Remaining live qualification

An operator must qualify each actual account, transport, pinned host build and audience separately before Main can enable a live connector.

- On the owner's chosen dedicated account, verify inbound identity, private pairing, complete participant scope, outbound destination and provider reply identifiers with benign test messages. An unknown sender, unmatched group, copied email or unexpected account must stop before project context loads.
- On WhatsApp, verify the exact private peer and each exact group independently, including concurrent private and group traffic, quoted replies, audience-scoped transcripts, restart and group sender restrictions. For SMS, verify the dedicated number, exact owner peer, complete recipient set, stable inbound identifiers and explicit branch replies. For email, verify the dedicated mailbox, authenticated sender, complete envelope audience, Message-ID and reply headers in both directions.
- On the pinned host, attest the chat, sender and run before restore or model access. Verify complete role guidance, a required guard that closes on startup or reload failure, authenticated requester and lease checks on every tool call and final effect, and immutable origin metadata for strict capture. The installed OpenClaw practice records strict chat admission as unavailable. Its legacy setup and an offline rehearsal cannot establish these properties. [Strict chat gate](../Practices/OpenClaw.md#strict-chat-gate)
- Demonstrate one project-authored send to the recorded audience, its provider acceptance, available delivery evidence and a distinct owner acknowledgement. Interrupt once after submission to the provider, reconcile against that same intended send, and verify one work admission with no repeated effect. If a provider lacks a receipt, retain the last evidenced state.
- Record the evidence for each route and review the live adapter, host qualification gate and project boundary before activation. The owner selects the home project, live accounts, trial groups and time. This offline handoff exercises the contract. Deploy reviewed private connectors through [the operator bridge](axel-host.md).
