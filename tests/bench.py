"""The scratch bench the tests drive Omabook on: HOME, the XDG folders and the runtime folder in a
scratch folder, a scratch library, and a copy of the plugin installed there. See tests/run.py.

The environment is built from nothing, so Omabook can reach no real settings, library, plugin, key,
session bus, display or window that is already open.
"""

import json
import os
import shutil
import subprocess
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OMABOOK = os.environ.get("OMABOOK") or shutil.which("omabook")
NAME = "webhooks"
KEPT = ("PATH", "LANG", "LD_LIBRARY_PATH", "QT_PLUGIN_PATH", "QML_IMPORT_PATH")


CONTAINER = """<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>"""
PACKAGE = """<?xml version="1.0"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">{title}</dc:identifier><dc:title>{title}</dc:title>
<dc:language>en</dc:language></metadata><manifest><item id="c" href="c.xhtml" media-type="application/xhtml+xml"/></manifest>
<spine><itemref idref="c"/></spine></package>"""


def numbers(version):
    return tuple(int(part) for part in version.split(".") if part.isdigit())


class Bench:
    def __init__(self):
        self.scratch = tempfile.mkdtemp(prefix="webhooks-test-")
        self.home = os.path.join(self.scratch, "home")
        self.config = os.path.join(self.home, ".config")
        self.plugins = os.path.join(self.config, "omabook", "plugins")
        self.plugin = os.path.join(self.plugins, NAME)
        self.library = os.path.join(self.scratch, "library")
        runtime = os.path.join(self.scratch, "runtime")
        for folder in (self.plugins, self.library, runtime):
            os.makedirs(folder)
        os.chmod(runtime, 0o700)
        self.env = {name: os.environ[name] for name in KEPT if name in os.environ}
        self.env.update(
            HOME=self.home,
            XDG_CONFIG_HOME=self.config,
            XDG_CACHE_HOME=os.path.join(self.home, ".cache"),
            XDG_DATA_HOME=os.path.join(self.home, ".data"),
            XDG_STATE_HOME=os.path.join(self.home, ".state"),
            XDG_RUNTIME_DIR=runtime,
            DBUS_SESSION_BUS_ADDRESS=f"unix:path={runtime}/no-bus",
            QT_QPA_PLATFORM="offscreen",
        )
        with open(os.path.join(self.config, "omabook", "config.json"), "w", encoding="utf-8") as file:
            json.dump({"library": self.library, "graph": "off", "ai_provider": "off"}, file)
        subprocess.run([OMABOOK, "libraries", "--use", self.library, "--create"], env=self.env, capture_output=True, check=True)
        # What an install holds: the repository without what .gitattributes keeps out.
        skip = shutil.ignore_patterns(".*", "data", "tests", "bin", "rules", "rule-tests", "__pycache__", "*.md", "*.yml", "*.toml")
        shutil.copytree(ROOT, self.plugin, ignore=skip)
        with open(os.path.join(ROOT, "plugin.json"), encoding="utf-8") as file:
            self.manifest = json.load(file)
        self.version = subprocess.run([OMABOOK, "--version"], env=self.env, capture_output=True, text=True).stdout.split()[-1]
        # Everything Omabook printed, for the test that the address is nowhere in it.
        self.printed = []

    def omabook(self, *arguments, check=True, given=None):
        done = subprocess.run(
            [OMABOOK] + [str(argument) for argument in arguments] + ["--library", self.library],
            env=self.env,
            input=given,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.printed.append(done.stdout + done.stderr)
        if check and done.returncode != 0:
            raise AssertionError(f"omabook {' '.join(map(str, arguments))} failed:\n{done.stdout}\n{done.stderr}")
        return done

    def run(self, what, *arguments):
        """Runs a function, event or command of the plugin; answers {result, said, log, error?}.
        The arguments go in on stdin, as the README has an address given."""
        given = json.dumps(list(arguments)) if ":" not in what else json.dumps(arguments[0])
        done = self.omabook("plugin", "run", NAME, what, "-", "--folder", self.plugins, "--json", check=False, given=given)
        try:
            return json.loads(done.stdout)
        except ValueError:
            raise AssertionError(f"plugin run {what} printed no JSON:\n{done.stdout}\n{done.stderr}") from None

    def ok(self, what, *arguments):
        answer = self.run(what, *arguments)
        assert not answer.get("error"), (what, answer)
        return answer["result"]

    def event(self, name, payload):
        """Tells the plugin of an event, and waits for what it started; answers the run."""
        answer = self.run("event:" + name, payload)
        assert not answer.get("error"), (name, payload, answer)
        return answer

    # The plugin's settings file, as a person editing it by hand would.
    @property
    def settings_file(self):
        return os.path.join(self.plugin, "data", "settings.json")

    def keep(self, **settings):
        """Replaces what the plugin has saved."""
        os.makedirs(os.path.dirname(self.settings_file), exist_ok=True)
        with open(self.settings_file, "w", encoding="utf-8") as file:
            json.dump(settings, file)

    def kept(self):
        try:
            with open(self.settings_file, encoding="utf-8") as file:
                return json.load(file)
        except FileNotFoundError:
            return {}

    def add_helper(self, code):
        """Adds test-only functions to the installed copy."""
        with open(os.path.join(self.plugin, "helper.js"), "w", encoding="utf-8") as file:
            file.write(code)
        with open(os.path.join(self.plugin, "main.js"), "a", encoding="utf-8") as file:
            file.write('\nomabook.include("helper.js");\n')

    def epub(self, title):
        """Adds a one-page EPUB; answers its {id, global_id}."""
        path = os.path.join(self.scratch, title + ".epub")
        with zipfile.ZipFile(path, "w") as book:
            book.writestr("mimetype", "application/epub+zip")
            book.writestr("META-INF/container.xml", CONTAINER)
            book.writestr("content.opf", PACKAGE.format(title=title))
            book.writestr("c.xhtml", f'<html xmlns="http://www.w3.org/1999/xhtml"><body><p>{title}.</p></body></html>')
        return self.add(path)

    def add(self, path):
        before = {entry["id"] for entry in self.books()}
        self.omabook("add", path)
        (book,) = [entry for entry in self.books() if entry["id"] not in before]
        return book

    def books(self):
        return json.loads(self.omabook("list", "--json").stdout)

    def close(self):
        shutil.rmtree(self.scratch, ignore_errors=True)
