# AGENTS.md — Omabook Webhooks

Webhooks is a plugin for Omabook, developed in the
[omabook-workspace](https://github.com/jellespijker/omabook-workspace), the main workspace for Omabook
and its plugins (it holds the shared Kanban board, labels and milestones). Work from there:
`omabook-workspace/omabook-webhooks/`, or the worktree `herdr-kanban claim` gives you. Read the
workspace's `AGENTS.md` first.

- The design is [#1](https://github.com/jellespijker/omabook-webhooks/issues/1).
- It needs Omabook 0.8.1: the reader events' `private` and close on quit (jellespijker/omabook#334).
- Every commit names a GitHub issue of this repository (`(#1)`), or another as `jellespijker/omabook#334`.
- This repository is public: no real host names, addresses or personal details, in examples or tests.
- [omabook-barbarian-units](https://github.com/jellespijker/omabook-barbarian-units) is where this
  harness comes from.

JavaScript for Omabook's script engine (`main.js`, `lib/`) and Python tests. No view; the one permission
is `http`.

## Promises

Each has a test that fails when it is broken; a change to one is a change of design (a ticket first).

- Only `book.opened` and `book.closed` are sent: event, time, the typed computer name.
- The title only when switched on, which it is not to start with.
- Nothing unless the event says `private: false`.
- One request per event: no retry, no queue.
- The address is not shown again, answered or logged.

## The harness

Every edit and commit is checked: the script language's rules and the plugin's design (ast-grep,
`rules/js/`), the parts' include order, ruff, file-size and complexity budgets, secrets, and an issue
number in the commit message. Only what a change adds is judged. **Read the rule that applies before you
write the code**:

| Rule | When it applies |
|---|---|
| [.agents/rules/00-harness.md](.agents/rules/00-harness.md) | What runs when, and what to do when a check is wrong |
| [.agents/rules/10-structure.md](.agents/rules/10-structure.md) | Adding a part, or using one part from another |
| [.agents/rules/20-plugin-javascript.md](.agents/rules/20-plugin-javascript.md) | Any JavaScript |
| [.agents/rules/30-size-and-complexity.md](.agents/rules/30-size-and-complexity.md) | Growing a file or a function |

Once per clone: `uvx pre-commit install`. Before handing work in: `bin/check`. Never skip the hooks
(`--no-verify`) and never edit a baseline by hand.

## Testing

```bash
python3 tests/run.py     # needs omabook 0.8.1+ on the PATH, or OMABOOK=/path/to/omabook
```

Everything runs in a scratch folder with an environment built from nothing (HOME, XDG and runtime
folders, no session bus or display), so nothing real is read or reached, and requests go only to the
stand-in webhook on 127.0.0.1 (`tests/webhook.py`). `tests/promises.py` tells the plugin events one at a
time through `omabook plugin run`; `tests/window.py` runs Omabook's own window offscreen, with the real
reader, approval and quitting.

A change someone using the plugin would notice gets a line in `CHANGELOG.md` under *Unreleased*.
