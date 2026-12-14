# Effort Scale
> **Purpose:** One scale for the reasoning effort that every host and model states, the floor below which a role that writes does not run, and how a value the table does not list is read. `host-effort.py` reads this file for `boot.py` and `turn.py`.

## Scale

Lowest first: `none`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`.

Floor: medium

Main, Auxiliary and Assistant (every role that writes) run only at the floor or above. A start below the floor is refused without writing; a session that drops below it mid-session gets `EFFORT LOW` from `turn.py`. Observer writes nothing and is outside the floor.

## Reading a value

- Letter case, spaces, hyphens and underscores do not count: `X-High`, `x_high` and `XHIGH` all read as `xhigh`.
- A value in the table below reads as its Axis level. A value it does not list, and every bare number, reads as `unknown`: no host's numeric form (a thinking budget in tokens, or the numeric reasoning value Claude Code shows a model) can be placed on this scale from what the host publishes.
- When no effort is reported, a model name that ends in a listed level in brackets, such as `Gemini 4 Neon (High)` in Antigravity, states that level.
- When the host itself gives commands the session's effort (Claude Code sets `CLAUDE_EFFORT` for the commands it runs), that value stands in for an unknown report, and a value below the floor refuses the start even when the agent reported more. Codex's configuration files can also refuse a start; they never stand in for a report, because a session can change its effort without them.
- On Codex an unknown effort is settled by Codex's own session records for the thread, read only with the User's permission; without it, or when they do not show the effort, it reads as low. The User may state the effort instead, as the report ([Rules > Capabilities]).
- `unknown` keeps its handling: Main may start in a vacant project, showing `Effort: unknown - not reported by host`, and may take over an idle Main only on the owner's yes to a question that names the unknown effort.
- If this file is missing or cannot be read, the levels of the scale and the aliases `off`, `fast`, `standard` and `default` keep their places and everything else is `unknown`.

## Table

| Value | Axis level | Hosts | Source |
| --- | --- | --- | --- |
| `none` | none | Codex, Grok Build | Codex `enabled-reasoning-efforts`; Grok Build configuration reference (`auto_mode.reasoning_effort`) |
| `minimal` | minimal | Codex, Grok Build | Codex `enabled-reasoning-efforts`; Grok Build configuration reference |
| `low` | low | Claude Code, Codex, Antigravity, Grok Build, Ollama, Gemini | `claude --help` (`--effort`); Codex model list; `agy --help` (`--effort`); Grok Build configuration reference; `ollama run --help` (`--think`); Gemini CLI `thinkingLevel` `LOW` |
| `medium` | medium | Claude Code, Codex, Antigravity, Grok Build, Ollama | `claude --help`; Codex model list; `agy --help`; Grok Build configuration reference; `ollama run --help` |
| `high` | high | Claude Code, Codex, Antigravity, Grok Build, Ollama, Gemini | `claude --help`; Codex model list; `agy --help`; Grok Build configuration reference; `ollama run --help`; Gemini CLI `thinkingLevel` `HIGH` |
| `xhigh` | xhigh | Claude Code, Codex, Antigravity, Grok Build | `claude --help`; Codex model list; `agy --help`; Grok Build configuration reference |
| `extra high` | xhigh | Codex | Codex model list: `xhigh` is "Extra high reasoning depth" |
| `max` | max | Claude Code, Codex, Antigravity, Grok Build | `claude --help`; Codex model list; `agy --help`; Grok Build configuration reference |
| `ultra` | max | Codex | Codex model list: `ultra`, listed after `max`, is "Maximum reasoning with automatic task delegation" |
| `off` | none | Axis | Axis alias below the floor since 3.31 |
| `false` | none | Ollama | `ollama run --help`: `--think false` turns thinking off |
| `fast` | low | Axis | Axis alias below the floor since 3.31 |
| `standard` | medium | Axis | Axis alias at the floor since 3.31 |
| `default` | medium | Axis | Axis alias at the floor since 3.31 (a host's own default may be lower: Codex lists `low` as the default of several models) |
| `true` | unknown | Ollama | `ollama run --help`: `--think true` turns thinking on without a level |
| `auto` | unknown | Claude Code | Claude Code release notes: `CLAUDE_CODE_EFFORT_LEVEL` `auto` sends no level |
| `unset` | unknown | Claude Code | Claude Code release notes: `CLAUDE_CODE_EFFORT_LEVEL` `unset` sends no level |
| `ultracode` | unknown | Claude Code | Claude Code release notes: Ultracode is a switch that stays on at any effort level |
| `THINKING_LEVEL_UNSPECIFIED` | unknown | Gemini | Gemini CLI `ThinkingLevel` values |
| `unknown` | unknown | Axis | the word agents pass when the host states nothing |
