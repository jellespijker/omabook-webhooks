# Webhooks

A plugin for [Omabook](https://github.com/jellespijker/omabook), the ebook library and reader for Omarchy.
It tells a webhook, such as a Home Assistant automation, when you open a book and when you close it: a
reading lamp that comes on with the book, a "do not disturb" while you read. Any service that takes a
`POST` with JSON will do.

**It needs Omabook 0.8.1 or newer**, the first version whose events say whether a book is private and
that closes the open book when you quit
([jellespijker/omabook#334](https://github.com/jellespijker/omabook/issues/334)). An older Omabook does
not load it, and says so.

## Install

```bash
omabook plugin add jellespijker/omabook-webhooks
```

Or press `P` in Omabook and `I` to install. It asks for one permission, **`http`** (reach the network),
which Omabook shows you before it installs. A copy you put in the plugin folder yourself stays off until
you approve it, as every plugin that asks for a permission does from Omabook 0.8.0: in the plugin manager,
or with `omabook plugin enable webhooks --yes`.

## Set it up

Open **Webhooks: settings** from the `⋯` menu of the shelf or the reader, or from the list of keys (`?`).

| Setting | To start with | |
|---|---|---|
| Webhook address | none | Where to send, `http://` or `https://`. With none, nothing is sent |
| This computer's name | empty | Sent with each event. Only what you type: the host name is never read |
| Send the book's title | off | |

From a terminal, once the plugin is approved, hand the settings in on standard input, so the address stays out of your shell's history
and the list of running programs:

```bash
omabook plugin run webhooks configure - < webhooks.json
omabook plugin run webhooks settings      # what is saved; of the address only the host
```

where `webhooks.json` holds `{"url": "https://…", "computer": "Study", "title": false}`. Name only what you
want changed; `"url": ""` forgets the address. Delete the file afterwards.

Give the webhook's final address. Omabook follows redirects: after a 307 or 308 the event goes on to the
new address, and after a 301, 302 or 303 an empty request goes there instead, which can look delivered
while your automation heard nothing.

## What is sent

One `POST` for each `book.opened` and `book.closed`, and nothing else: no page turns, no place in the book,
no author, no identifiers.

```json
{"event": "book.opened", "time": "2026-01-31T20:15:04.512Z", "computer": "Study"}
```

| Field | |
|---|---|
| `event` | `book.opened` or `book.closed` |
| `time` | When it happened, by the computer's clock, in UTC |
| `computer` | The name you typed, or `""` |
| `title` | The book's title. Only when **Send the book's title** is on |

Omabook's `book.closed` carries no title, so the plugin sends the one the book was opened with. If it was
loaded (updated, or switched on) while the book was already open, that closing goes without a title.

### Private books

**Nothing is sent about a private book**: not that it was opened or closed, and never its title. The
plugin sends only when Omabook's event says `private: false` in so many words; anything else, a missing
answer included, sends nothing. Omabook before 0.8.1 says nothing about it, so there the plugin would send
nothing at all (and Omabook doesn't load it).

**"Private" is Omabook's meaning of it:** a book of a kind some plugin keeps private, such as a notebook
of [Omabook Notebooks](https://github.com/jellespijker/omabook-notebooks), whether or not you let it into a
shared or published space. An ordinary book is not private, whatever it is about; you cannot mark one so.
That is why titles are off until you switch them on. With them off, the webhook still learns *when* you
read.

When a private book is opened over another one, you still hear the other one close.

## When nothing arrives

**Don't count on a `book.closed` for every `book.opened`.** Give your automation a timeout of its own.
It is sent when you go back to the shelf, open another book over the open one, remove the open book, or
quit Omabook (which then gives the request three seconds). It is **not** sent:

- when the computer is **suspended** or its lid is closed: the book stays open;
- after a **crash**, a power cut or a killed Omabook;
- when Omabook is ended from outside instead of quit, by a signal such as `SIGTERM` (`pkill omabook`,
  and maybe a logout or shutdown with the window still open).

**There is no retry and no queue.** An automation that fires late is worse than one that doesn't fire, so
each event is sent once; if the network is down or the webhook answers with an error, it is gone. Omabook
gives a request 30 seconds. A failure is noted in the plugin's log, in plain words and without the
address; the window shows no message.

**Order.** When one book is opened over another, `book.closed` and then `book.opened` are sent at once, as
two requests. They normally arrive in that order, but nothing guarantees it (in the example below, the
other way round would leave the lamp off); compare `time` if it matters.

## The address is a secret

Anyone who has a webhook's address can set it off, so treat it like a password.

- The plugin never shows it again (the settings show the host only) and never writes it to a log.
- Omabook has no secret store or hidden field for plugins. The address is typed in the clear, and kept
  **as plain text** in `~/.config/omabook/plugins/webhooks/data/settings.json`, which other programs
  running as you can read.
- That file stays on its computer: syncing does not carry it, so set up each computer. If you take
  library snapshots in Omabook, they do include plugins' data, this file with it.
- Over `http://` the address and the events cross the network unencrypted. Use `https://` for anything
  beyond a network you trust.

## Home Assistant

An automation with a [webhook trigger](https://www.home-assistant.io/docs/automation/trigger/#webhook-trigger)
that turns on a reading lamp, and turns it off when the book is closed or, because that may never be told,
after three hours:

```yaml
alias: Reading lamp
mode: restart   # a new event ends the wait of the one before
triggers:
  - trigger: webhook
    webhook_id: replace-with-a-long-random-string
    allowed_methods: [POST]
    local_only: true
actions:
  - if: "{{ trigger.json.event == 'book.opened' }}"
    then:
      - action: light.turn_on
        target:
          entity_id: light.reading_lamp
      - delay: "03:00:00"   # the timeout
  - action: light.turn_off
    target:
      entity_id: light.reading_lamp
```

The address to give the plugin is `http://<your Home Assistant>:8123/api/webhook/<that string>`. With
`local_only: true` it answers only on your own network. The example follows one reader; with several
computers, make an automation each (a webhook each), or tell them apart by `trigger.json.computer`.

## For developers

```bash
python3 tests/run.py    # everything, against a stand-in webhook on 127.0.0.1, in a scratch folder
```

[AGENTS.md](AGENTS.md) says how the parts are laid out and what checks a change.

## Licence

MIT; see [LICENSE](LICENSE).
