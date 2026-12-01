# The plugin's JavaScript

Webhooks runs in Omabook's script engine (`omabook plugin api` has the whole
API). Its rules are not style: code that breaks them doesn't run, or runs
somewhere it shouldn't. Enforced by `rules/js/*.yml` on the lines a change adds.

## The script language

- **No `async`/`await`, modules or timers.** Slow things are promises chained
  with `.then`; files are joined with `omabook.include`; later work is
  `omabook.after`. (`no-async-await`, `no-modules`, `no-timers`)
- **Lookbehind and `\p{...}` never match, silently.**
- **Running the top level changes nothing.** Omabook loads a script more than
  once; effects happen in a command, an event or a function.
- **The world only through `omabook`** (`no-host-network`). Never `eval` or
  `new Function` (`no-eval`).

## The plugin's design

- **When in doubt, send nothing.** A reader event counts only when it says
  `private: false`.
- **Nothing of an event is passed on as it came.** `Report` names every field
  that is sent; a new one is a change of design, and of the README.
- **Only `Delivery` sends** (`post-through-delivery`), once. No retry, queue or
  timer.
- **The address is a secret.** It is answered only to `Delivery`; no message
  quotes what was typed, and an error of `omabook.http` is never passed on: it
  can hold the address (`log-no-values`).
- **Only the `http` permission.** Another is a change of design.
- **Errors are `Error`s whose message the person can act on**
  (`no-throw-literal`).

## Style

- `===` and `!==`, never `==` and `!=`. (`no-loose-equality`)
- `const` for what doesn't change, `let` for what does; `var` only for the one
  global a part makes.
- Comments say *why*. The words a person sees are plain English: a plugin has
  no translation catalog.
