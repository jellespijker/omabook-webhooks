"""End to end: Omabook's own window (offscreen) with its real reader, plugin runner and approval, and the
stand-in webhook. Books are opened by `omabook://book/...` links, handed to the open window as a click on
one is. Nothing can press a key offscreen, so a window that is to quit by itself is started with
`--screenshot`, which takes a picture and then quits as the quit command does. A second plugin, written
here, keeps a kind of book private and notes every event it is told, so a silence is known to be about a
book that really was opened.
"""

import json
import os
import subprocess
import time

from bench import NAME, OMABOOK

DIARY = {
    "plugin.json": json.dumps(
        {
            "name": "Diary",
            "version": "1.0",
            "omabook": "0.8.1",
            "script": "main.js",
            "private": ["diary"],
            "formats": [{"extension": "diary", "name": "Diary"}],
        }
    ),
    "main.js": """
omabook.format.register({name: "Diary", extensions: ["diary"], open: function (source) {
    return {title: "A Private Diary", authors: [], chapters: [{title: "Monday", text: "Dear diary."}]};
}});
function note(name, event) {
    omabook.settings.set("seen", omabook.settings.get("seen", []).concat([[name, event.id, event.private]]));
}
omabook.on("book.opened", function (event) { note("book.opened", event); });
omabook.on("book.closed", function (event) { note("book.closed", event); });
function globalId(id) { return omabook.library.get(id).global_id; }
""",
}


class Window:
    def __init__(self, bench, spy, book, quits):
        self.bench, self.spy = bench, spy
        self.noted = len(self.seen())
        self.log = os.path.join(bench.scratch, "window.log")
        command = [OMABOOK, self.link(book), "--library", bench.library]
        if quits:
            command += ["--screenshot", os.path.join(bench.scratch, "window.png")]
        with open(self.log, "ab") as log:
            self.process = subprocess.Popen(command, env=bench.env, stdout=log, stderr=log)

    @staticmethod
    def link(book):
        return "omabook://book/" + book["global_id"]

    def seen(self):
        try:
            with open(self.spy, encoding="utf-8") as file:
                return json.load(file).get("seen", [])
        except (FileNotFoundError, ValueError):
            return []

    def expect(self, *events):
        """Waits until the reader has told the plugins exactly these, as (name, book, private)."""
        wanted = [[name, book["id"], private] for name, book, private in events]
        deadline = time.monotonic() + 60
        while len(self.seen()) - self.noted < len(wanted):
            assert self.process.poll() is None or time.monotonic() < deadline, self.output()
            assert time.monotonic() < deadline, (wanted, self.seen()[self.noted :], self.output())
            time.sleep(0.05)
        got = self.seen()[self.noted :]
        assert got == wanted, (wanted, got)
        self.noted += len(got)

    def open(self, book):
        done = subprocess.run(
            [OMABOOK, self.link(book), "--library", self.bench.library], env=self.bench.env, capture_output=True, text=True, timeout=60
        )
        assert done.returncode == 0, done.stdout + done.stderr

    def quit(self):
        """Waits for a window started with `quits` to end by itself."""
        self.process.wait(timeout=60)
        assert self.process.returncode == 0, (self.process.returncode, self.output())

    def stop(self):
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait()

    def output(self):
        with open(self.log, encoding="utf-8", errors="replace") as file:
            return file.read()


def told(hook, count, *expected):
    """The webhook got `count` requests and, after a moment, no more; each is (event, title). Two that
    were sent together may arrive either way round, so the order is that of their times."""
    hook.wait(count)
    time.sleep(1)
    events = sorted(hook.events(), key=lambda one: (one["time"], one["event"] != "book.closed"))
    assert [(one["event"], one.get("title")) for one in events] == list(expected), events
    assert all(one["computer"] == "Study" for one in events), events
    hook.clear()


def check(bench, hook, step):
    folder = os.path.join(bench.plugins, "diary")
    os.makedirs(folder)
    for name, text in DIARY.items():
        with open(os.path.join(folder, name), "w", encoding="utf-8") as file:
            file.write(text)
    spy = os.path.join(folder, "data", "settings.json")
    first, second = bench.epub("First Voyage"), bench.epub("Second Voyage")
    entry = os.path.join(bench.scratch, "monday.diary")
    with open(entry, "w", encoding="utf-8") as file:
        file.write("Dear diary.\n")
    diary = bench.add(entry)
    # A link names a book by the id that is the same on every computer.
    for book in (first, second, diary):
        asked = bench.omabook("plugin", "run", "diary", "globalId", json.dumps([book["id"]]), "--folder", bench.plugins, "--json")
        book["global_id"] = json.loads(asked.stdout)["result"]
    # Set up before it is approved, as by hand, so the first silence is the approval's doing.
    bench.keep(url=hook.url, computer="Study", title=True)
    hook.clear()
    windows = []

    def start(book, quits=False):
        windows.append(Window(bench, spy, book, quits))
        return windows[-1]

    def silent():
        time.sleep(1)
        assert hook.requests() == [], hook.events()

    try:
        window = start(first, quits=True)
        window.quit()
        window.expect(("book.opened", first, False), ("book.closed", first, False))
        silent()
        step("the window sends nothing before the person has approved the http permission")

        refused = bench.omabook("plugin", "enable", NAME, check=False)
        assert refused.returncode != 0 and "http" in refused.stdout + refused.stderr, refused
        bench.omabook("plugin", "enable", NAME, "--yes")

        window = start(first)
        window.expect(("book.opened", first, False))
        told(hook, 1, ("book.opened", "First Voyage"))
        window.open(second)
        window.expect(("book.closed", first, False), ("book.opened", second, False))
        told(hook, 2, ("book.closed", "First Voyage"), ("book.opened", "Second Voyage"))
        step("the real reader: a book opened, and another opened over it, are told with their own titles")

        window.open(diary)
        window.expect(("book.closed", second, False), ("book.opened", diary, True))
        told(hook, 1, ("book.closed", "Second Voyage"))
        window.open(first)
        window.expect(("book.closed", diary, True), ("book.opened", first, False))
        told(hook, 1, ("book.opened", "First Voyage"))
        window.open(diary)
        window.expect(("book.closed", first, False), ("book.opened", diary, True))
        told(hook, 1, ("book.closed", "First Voyage"))
        window.stop()
        window = start(diary, quits=True)
        window.quit()
        window.expect(("book.opened", diary, True), ("book.closed", diary, True))
        silent()
        step("a book of a private kind is never told of: not opened, not closed over, not closed by quitting")

        window = start(second, quits=True)
        window.quit()
        window.expect(("book.opened", second, False), ("book.closed", second, False))
        told(hook, 2, ("book.opened", "Second Voyage"), ("book.closed", "Second Voyage"))
        step("quitting with a book open sends book.closed before Omabook ends")

        window = start(first)
        window.expect(("book.opened", first, False))
        told(hook, 1, ("book.opened", "First Voyage"))
        window.stop()  # SIGKILL, as a crash
        silent()
        window = start(second, quits=True)
        window.quit()
        window.expect(("book.opened", second, False), ("book.closed", second, False))
        told(hook, 2, ("book.opened", "Second Voyage"), ("book.closed", "Second Voyage"))
        step("a killed Omabook sends no book.closed, then or at the next start")

        printed = "".join(bench.printed) + windows[-1].output()  # one log for all the windows
        assert "s3cr3t" not in printed, printed
    finally:
        for one in windows:
            one.stop()
