# Logs
> **Purpose:** Define what to log and how to write WORM Log entries.

Logged events are used for long-term reference of all major events, such as:

- Project kickoff
- Changes to scope
- Completed milestones
- Decisions & rationale
- Strong feedback or guidance from User
- Mistakes and dead-ends
- Other events you deem important

**Reports are logged first.** A report substantial enough to give User (a result, a decision needed, a problem, a changed plan) is written as a Log before it is given, and the report is given from the Log ([Rules > Speaking]), unless **Transparency** below limits logging. A progress ping with nothing new is not logged.

Logs are Write-Once-Read-Many (WORM). Never overwrite files in `_Axis/Logs/`; a broken link in one is left as it is ([Practices > LinkMaintenance]). Logs are retained indefinitely unless User moves inactive history through `^archive`; an archived Log remains WORM. Sessions that need minimal logging can set **Transparency** to -2 in [Settings] (only important problems, errors, and exceptions get recorded).

**How to log an Event.** Create `_Axis/Logs/{timestamp}.md` with the `startup-state.py record` helper, or mint the timestamp manually, both per [Practices > Timestamps] (existence check across all record directories, then the atomic claim - both unconditional). Follow the Index-Detail Pattern: Line 1 is a short Subject (≤ 80 chars) identifying the event, Line 2 is blank, Line 3 is a `by:` line naming the author (e.g., `by: Main Agent` - Subagents do not write Logs, but Main logs on their behalf), Lines 4+ are the body with whatever a future reader will need - decision, rationale, redacted input/output summaries, content digests, and links to related Tasks, Snapshots, or Notes. Never copy a credential, secret, full Subagent prompt, or raw embedded source into a Log; put an explicitly requested diagnostic prompt in `_Axis/Secrets/` or `_Temp/` instead. Logs are WORM: no edits except the exact reference corrections above, and no deletion after writing. If the timestamp collides with an existing file, increment the `xxx` milliseconds suffix and retry. After writing a Log by hand, touch (`mtime` refresh) your own `Main: session` Marker in the same pass (the helper renews it) - Log writes are the heartbeat that keeps an active session's Marker fresh (see [Practices > Markers]). When [Settings > Auto Send] is `on`, the same pass then commits the project and, once the interval has passed, pushes it (Auto Send in [Practices > GIT > Checkpoints]); the `Session Starting`, `Session Started` and `Shutdown by User` lifecycle Logs do not trigger it.

## Capability Downgrades

Whenever a missing or failed Capability changes how work runs, use the Subject `Capability downgrade: {feature}` and include these bare fields:

	feature: {feature affected}
	missing-capability: {invalid, absent, or unavailable Host fact}
	behavior-used: {safe degraded behavior}
	work-skipped: {work that did not run, or N/A}
	user-impact: {material effect, or none}

This fixed Subject powers the Dashboard and `^audit`. Do not treat an absent local endpoint as an error by itself; Log it only when a requested feature actually downgrades.
