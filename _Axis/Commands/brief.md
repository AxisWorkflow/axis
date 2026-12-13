# ^brief
> **Purpose:** Show the daily brief; `^brief me` for just what needs you, `^brief memo` to also save it as a Memo.

Follow [Practices > Status > Daily brief] for the brief and [Practices > Status > What needs me] for "what needs me?". The brief comes from the shipped Customization `axis-daily-brief`, on unless the owner switched it off; "what needs me?" is standard. Neither changes a record, so any Agent serving User (<!-- BEGIN GENERATED: role-gate brief -->Main, Auxiliary or Assistant<!-- END GENERATED: role-gate brief -->) may give them at any time, whatever [Settings > Daily Brief] says; an Assistant on a shared channel or an Observer says the project's status is for User's own sessions and STOPs.

1. Read User's words after `^brief`: `me`, `mine`, `waiting` or `needs me` select "what needs me?"; anything else, `memo` included, asks for the brief.

2. **What needs me.** With `host-shell` valid `yes` and Python 3 available, run `python3 _Axis/Resources/status.py --root . --view needs --session {Session ID} --surface {terminal|chat}` from the project root and show its output under [Practices > Status > Formats], on a terminal inside a fenced `text` block. Exit 3 means this session may not give it: say so and STOP. Any other nonzero exit or a traceback: compose it by hand under [Practices > Status]; never retry in a loop.

3. **The brief.** Give it under [Practices > Status > Daily brief], which `axis-daily-brief` replaces while it is on. While it is off, say in one line that the daily brief is switched off in this project and that `^brief me` and `^status` still work.

4. Log nothing for "what needs me?"; the Customization says when a brief Memo is logged. STOP.
