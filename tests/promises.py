"""Each promise of the plugin, told to it event by event (`omabook plugin run`), against the stand-in
webhook. What only the real reader can show is in tests/window.py.
"""

import json
import os
import re
import socket
import time
from datetime import UTC, datetime, timedelta

from bench import NAME, ROOT
from webhook import SECRET

# A book.opened as Omabook tells it, with all that must not go along.
BOOK = {
    "id": 7,
    "global_id": "global-id-of-the-book",
    "generated": "",
    "identifiers": {"isbn": "9780000000000"},
    "private": False,
    "section": 3,
    "sections": 9,
    "fraction": 0.5,
    "percent": 38,
    "book": {"id": 7, "title": "A Made-Up Voyage", "authors": ["Nobody Real"], "global_id": "global-id-of-the-book"},
}
EVENTS = ["book.opened", "book.closed"]
NOT_SAYING = [True, None, "false", "", 0, 1, [], {}]

HELPER = """
// Test only: what a window does over one run, and a form answered.
function reading(events) {
    return omabook.wait(events.reduce(function (before, one) {
        return before.then(function () { return Delivery.send(Report[one[0]](one[1])); });
    }, Promise.resolve()));
}
function formNow() { return Dialogs.form(); }
function fillIn(answer) { Dialogs.save(answer); }
"""


def manifest(bench, hook, step):
    assert bench.manifest["omabook"] == "0.8.1", "0.8.1 first said whether a book is private and closed books on quitting"
    assert bench.manifest["permissions"] == ["http"], bench.manifest
    assert not [name for _, _, files in os.walk(bench.plugin) for name in files if name.endswith(".qml")]
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as file:
        readme = file.read()
    assert "Omabook 0.8.1" in readme and "timeout" in readme and "suspend" in readme, "the README keeps its promises"
    api = {one["name"]: one for one in json.loads(bench.omabook("plugin", "api", "--json").stdout)["events"]}
    for name in EVENTS:
        assert "private" in api[name]["payload"], api[name]
    check = json.loads(bench.omabook("plugin", "check", NAME, "--folder", bench.plugins, "--json").stdout)
    assert check["ok"] and not check.get("warnings"), check
    registered = check["registered"]
    assert sorted(registered["events"]) == sorted(EVENTS), registered
    assert [key for key, value in registered.items() if value] == ["commands", "events"], registered
    step("it loads, asks only for http, needs 0.8.1, and listens to book.opened and book.closed alone")


def approval(bench, hook, step):
    refused = bench.run("settings")
    assert "approves" in refused.get("error", "") and "http" in refused["error"], refused
    bench.omabook("plugin", "enable", NAME, "--yes")
    step("Omabook holds it until the person approves the http permission")


def settings(bench, hook, step):
    bench.keep()
    assert bench.ok("settings") == {"address": "", "computer": "", "title": False}
    shown = bench.ok("configure", {"url": f"  {hook.url}  ", "computer": " Study ", "title": True})
    assert shown == {"address": hook.place, "computer": "Study", "title": True}, shown
    assert bench.kept() == {"url": hook.url, "computer": "Study", "title": True}
    assert bench.ok("settings") == shown
    before = bench.kept()
    for wrong in (
        {"url": f"ftp://127.0.0.1/{SECRET}"},
        {"url": f"127.0.0.1/{SECRET}"},
        {"url": f"http://127.0.0.1/{SECRET} x"},
        {"url": f"http:///{SECRET}"},
        {"url": f"http://{SECRET}@/x"},
        {"url": 5},
        {"computer": "x" * 101},
        {"computer": None},
        {"title": "yes"},
        {"password": SECRET},
        {"computer": "Attic", "title": 1},
        None,
    ):
        answer = bench.run("configure", wrong)
        assert answer.get("error"), wrong
        assert SECRET not in json.dumps(answer), answer
        assert bench.kept() == before, ("a refused change changed something", wrong)
    assert bench.ok("configure", {"url": ""})["address"] == ""
    assert bench.kept()["url"] == ""
    # As the README has it: one object on standard input, to the installed plugin.
    bench.omabook("plugin", "run", NAME, "configure", "-", given=json.dumps({"url": hook.url}))
    assert bench.kept()["url"] == hook.url
    assert SECRET not in bench.omabook("plugin", "run", NAME, "settings").stdout
    step("settings are checked, kept all or nothing, and never answered or quoted with the address")


def form(bench, hook, step):
    bench.keep()
    fields = {one["id"]: one for one in bench.ok("formNow")["fields"]}
    assert list(fields) == ["url", "computer", "title"] and fields["title"]["value"] is False, fields
    bench.keep(url=hook.url, computer="Study", title=False)
    asked = bench.ok("formNow")
    assert SECRET not in json.dumps(asked) and hook.place in asked["intro"], asked
    fields = {one["id"]: one for one in asked["fields"]}
    assert fields["url"]["value"] == "" and fields["computer"]["value"] == "Study" and fields["forget"]["value"] is False

    def filled(url="", forget=False, computer="Study", title=False):
        answer = bench.run("fillIn", {"url": url, "forget": forget, "computer": computer, "title": title})
        assert not answer.get("error") and SECRET not in json.dumps(answer), answer
        return " ".join(answer["said"])

    filled(computer="Attic", title=True)
    assert bench.kept() == {"url": hook.url, "computer": "Attic", "title": True}, "an empty field keeps the address"
    assert "Nothing was saved" in filled(url=f"nonsense {SECRET}", computer="Lost")
    assert bench.kept()["computer"] == "Attic" and bench.kept()["url"] == hook.url
    filled(url="http://127.0.0.1:9/other", forget=True)
    assert bench.kept()["url"] == "http://127.0.0.1:9/other", "a typed address replaces the saved one"
    filled(forget=True)
    assert bench.kept()["url"] == ""
    bench.keep(url=hook.url)
    cancelled = bench.run("command:settings", {})  # no window: the form is answered null
    assert not cancelled.get("error") and bench.kept() == {"url": hook.url}, cancelled
    step("the form never fills in the saved address; it keeps, replaces or forgets it")


def sends(bench, hook, step):
    hook.clear()
    for nothing in ({}, {"url": ""}, {"computer": "Study", "title": True}):
        bench.keep(**nothing)
        for name in EVENTS:
            assert bench.event(name, BOOK)["log"] == []
    assert hook.requests() == []
    step("with no address, nothing is sent")

    bench.keep(url=hook.url)
    for name in EVENTS:
        hook.clear()
        before = datetime.now(UTC) - timedelta(seconds=1)
        bench.event(name, BOOK)
        (request,) = hook.requests()
        assert request["method"] == "POST" and request["path"] == f"/api/webhook/{SECRET}?key={SECRET}", request
        assert request["headers"]["content-type"].startswith("application/json"), request
        (said,) = hook.events()
        assert set(said) == {"event", "time", "computer"}, said
        assert said["event"] == name and said["computer"] == "", "no name is made up, the host's least of all"
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", said["time"]), said
        assert before <= datetime.fromisoformat(said["time"]) <= datetime.now(UTC) + timedelta(seconds=1), said
        everything = request["body"].decode() + json.dumps(request["headers"])
        assert socket.gethostname() not in everything or len(socket.gethostname()) < 3, "the computer's host name went along"
    step("book.opened and book.closed are each posted once: the event, the time and the computer's name, no title")

    bench.keep(url=hook.url, computer="Study")
    hook.clear()
    bench.event("book.opened", BOOK)
    assert hook.events()[0]["computer"] == "Study"
    step("the computer's name is the one typed in the settings")


def titles(bench, hook, step):
    for off in (False, "true", 1, "yes", None):
        bench.keep(url=hook.url, title=off)
        hook.clear()
        bench.ok("reading", [["opened", BOOK], ["closed", BOOK]])
        assert [set(one) for one in hook.events()] == [{"event", "time", "computer"}] * 2, (off, hook.events())
        assert b"Voyage" not in b"".join(one["body"] for one in hook.requests())
    bench.keep(url=hook.url, title=True)
    hook.clear()
    bench.ok("reading", [["opened", BOOK], ["closed", BOOK]])
    for said in hook.events():
        assert set(said) == {"event", "time", "computer", "title"} and said["title"] == "A Made-Up Voyage", said
    hook.clear()
    other = dict(BOOK, id=8)
    other.pop("book")
    # Another book's number, a second close, and a private open in between: no title to borrow.
    private = dict(BOOK, private=True)
    bench.ok(
        "reading",
        [["opened", BOOK], ["closed", other], ["closed", BOOK], ["opened", BOOK], ["opened", private], ["closed", BOOK]],
    )
    assert ["title" in one for one in hook.events()] == [True, False, False, True, False], hook.events()
    step("the title goes only when switched on, and a closed book only gets the title it was opened with")


def privacy(bench, hook, step):
    bench.keep(url=hook.url, computer="Study", title=True)
    hook.clear()
    unclear = [dict(BOOK, private=value) for value in NOT_SAYING]
    silent = dict(BOOK)
    del silent["private"]  # what Omabook before 0.8.1 says
    unclear += [silent, {}]
    for payload in unclear:
        bench.ok("reading", [["opened", payload], ["closed", payload]])
    # And through the events themselves, as Omabook calls them.
    for payload in (dict(BOOK, private=True), silent, dict(BOOK, private="false")):
        for name in EVENTS:
            answer = bench.event(name, payload)
            assert answer["said"] == [] and answer["log"] == [], answer
    assert hook.requests() == [], hook.events()
    step(f"nothing at all is sent unless the event says private: false ({len(unclear)} ways of not saying it)")


def other_events(bench, hook, step):
    bench.keep(url=hook.url, title=True)
    hook.clear()
    for name in ("page.turned", "reader.selected", "book.added", "book.changed", "book.removed", "library.switched", "app.started"):
        bench.event(name, dict(BOOK, path=bench.library))
    assert hook.requests() == [], hook.events()
    step("page turns, selections and the library's events send nothing")


def failures(bench, hook, step):
    bench.keep(url=hook.url, computer="Study")
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        closed_port = taken.getsockname()[1]
    answers = []
    for status in (404, 500, 503):
        hook.clear(status=status)
        answers.append(bench.event("book.opened", BOOK))
        assert len(hook.requests()) == 1, (status, "an answer that fails was tried again", hook.events())
        assert str(status) in " ".join(answers[-1]["log"]), answers[-1]
    hook.clear(drop=True)  # hung up on without an answer: it may have got there, so it isn't sent again
    answers.append(bench.event("book.opened", BOOK))
    time.sleep(1)
    assert len(hook.requests()) == 1 and "couldn't be reached" in " ".join(answers[-1]["log"]), (hook.events(), answers[-1])
    for address in (
        f"http://127.0.0.1:{closed_port}/{SECRET}",
        f"http://{SECRET}.invalid/{SECRET}",
        f"https://127.0.0.1:{closed_port}/{SECRET}",
        f"http://127.0.0.1:99999/{SECRET}",  # passes the plugin's check, not Qt's
        f"http://[{SECRET}/x",
        f"{SECRET} is not an address",
        f"ftp://127.0.0.1/{SECRET}",
    ):
        bench.keep(url=address)
        answers.append(bench.event("book.closed", BOOK))
        assert "not delivered" in " ".join(answers[-1]["log"]), (address, answers[-1])
    bench.keep(url=12)
    assert "isn't an http or https address" in " ".join(bench.event("book.closed", BOOK)["log"])
    for answer in answers:
        assert SECRET not in json.dumps(answer), answer
    step("a failure is tried once, is logged in plain words, and the address is in no log or answer")

    bench.keep(url=f"http://127.0.0.1:{closed_port}/{SECRET}")
    bench.event("book.opened", BOOK)  # nobody there
    bench.keep(url=hook.url)
    hook.clear()
    bench.event("book.closed", BOOK)
    assert [one["event"] for one in hook.events()] == ["book.closed"], hook.events()
    assert sorted(os.listdir(os.path.dirname(bench.settings_file))) == ["settings.json"]
    assert set(bench.kept()) == {"url"}, bench.kept()
    step("there is no queue: what wasn't delivered is gone, and nothing is kept of it")


def no_trace(bench, hook, step):
    """Run last of these: all Omabook printed, and all it wrote outside the plugin's settings."""
    assert not any(SECRET in text for text in bench.printed), next(text for text in bench.printed if SECRET in text)
    holding = []
    for folder, _, files in os.walk(bench.scratch):
        for name in files:
            path = os.path.join(folder, name)
            if os.path.isfile(path):
                with open(path, "rb") as file:
                    if SECRET.encode() in file.read():
                        holding.append(path)
    assert holding in ([], [bench.settings_file]), holding
    assert not os.path.exists(os.path.join(bench.plugins, NAME + ".error"))
    step("nothing Omabook printed or wrote holds the address, apart from the plugin's settings file")


def check(bench, hook, step):
    bench.add_helper(HELPER)
    for part in (manifest, approval, settings, form, sends, titles, privacy, other_events, failures, no_trace):
        part(bench, hook, step)
