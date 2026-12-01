# Structure: parts in include order

A script plugin has no modules. `main.js` includes each file of `lib/`,
**lowest first**, and each file makes **one global**, named for what it does:

```js
var Report = (function () {
    // ...
    return {opened: opened, closed: closed};
})();
```

The order in `main.js` is the dependency order: a part may use the globals of
the parts included before it, never after it. `check_layers.py` checks this,
that every file in `lib/` is included, and that each makes exactly one global.

## Where code goes

| Part | What it is for |
|---|---|
| `Settings` | what the person chose, and what of it may be shown |
| `Report` | **what is sent, and whether anything is**: the privacy check and the payload, field by field |
| `Delivery` | **the one request**, made once, and what is logged when it fails |
| `Dialogs` | the settings form |
| `main.js` | the front door: registers the two events and the command, and the functions the command line calls |

A new part is a new file with one global, included at the place in the order
its dependencies allow.

## When a part needs a later one

The dependency points the wrong way. Move the shared piece into an earlier
part, or have the earlier part take a function as a parameter. A use that must
stay (it runs only long after everything is loaded) says so:
`// layers-allow: <why>`.
