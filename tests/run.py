#!/usr/bin/env python3
"""The plugin's tests, against a stand-in webhook on this computer: each promise event by event
(tests/promises.py), then end to end in Omabook's own window, offscreen (tests/window.py).

    python3 tests/run.py            # needs `omabook` on the PATH, or OMABOOK=/path/to/omabook
    python3 tests/run.py --keep     # leave the scratch folder behind, to look at

Everything happens in a scratch folder: HOME, the XDG folders and the runtime folder point into it, so no
real settings, plugins, library or open window are read or touched. Requests go to 127.0.0.1 only.
"""

import sys

import promises
import window
from bench import OMABOOK, Bench, numbers
from webhook import Webhook


def main():
    if not OMABOOK:
        sys.exit("omabook was not found: put it on the PATH or set OMABOOK=/path/to/omabook.")
    passed = []

    def step(title):
        passed.append(title)
        print(f"ok {len(passed):2d}  {title}", flush=True)

    hook = Webhook()
    try:
        # A bench each: the window's begins with the plugin not yet approved.
        for part in (promises, window):
            bench = Bench()
            try:
                needed = bench.manifest["omabook"]
                if numbers(bench.version) < numbers(needed):
                    sys.exit(f"The tests need Omabook {needed} or newer; this is {bench.version}.")
                part.check(bench, hook, step)
            finally:
                if "--keep" in sys.argv:
                    print(f"kept: {bench.scratch}")
                else:
                    bench.close()
    finally:
        hook.close()
    print(f"All {len(passed)} steps passed.")


if __name__ == "__main__":
    main()
