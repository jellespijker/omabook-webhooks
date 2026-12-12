# Changelog

## Unreleased

## 1.0 - 2026-12-13

- The first version: tells a webhook, such as a Home Assistant automation, when a book is opened or
  closed, with the event, the time and a name for the computer typed in the settings (#1). It needs
  Omabook 0.8.1 and asks for the `http` permission.
- The book's title goes along only when switched on. Nothing is sent of a private book, or of an event
  that doesn't say the book isn't private.
- Each event is sent once: no retry and no queue. The webhook's address is not shown again or logged.
