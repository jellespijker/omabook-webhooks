"""A stand-in for a webhook, on this computer only: it keeps every request it gets and answers as the
test says. Nothing the tests do reaches any other address.
"""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# What the address keeps secret: in the path, the query and the user's part. No output may hold it.
SECRET = "s3cr3t-hook-token"


class Webhook:
    def __init__(self):
        self.received = []
        self.status = 200
        self.drop = False  # read the request, then hang up without an answer
        self.lock = threading.Lock()
        server = self

        class Handler(BaseHTTPRequestHandler):
            def serve(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length)
                headers = {name.lower(): value for name, value in self.headers.items()}
                with server.lock:
                    server.received.append({"method": self.command, "path": self.path, "headers": headers, "body": body})
                if server.drop:
                    self.close_connection = True
                    return
                self.send_response(server.status)
                self.send_header("Content-Length", "0")
                self.send_header("Connection", "close")
                self.end_headers()

            do_GET = do_POST = do_PUT = serve

            def log_message(self, *_):
                pass

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    @property
    def place(self):
        return f"http://127.0.0.1:{self.http.server_address[1]}"

    @property
    def url(self):
        """An address with a secret wherever one can be."""
        host = self.place.removeprefix("http://")
        return f"http://{SECRET}:{SECRET}@{host}/api/webhook/{SECRET}?key={SECRET}"

    def clear(self, status=200, drop=False):
        with self.lock:
            self.received.clear()
            self.status, self.drop = status, drop

    def requests(self):
        with self.lock:
            return list(self.received)

    def events(self):
        """The bodies it got, as JSON."""
        return [json.loads(one["body"]) for one in self.requests()]

    def wait(self, count, seconds=30):
        """The bodies, once there are `count` of them."""
        deadline = time.monotonic() + seconds
        while len(self.requests()) < count:
            assert time.monotonic() < deadline, f"waited for {count} requests, got {self.events()}"
            time.sleep(0.05)
        return self.events()

    def close(self):
        self.http.shutdown()
        self.http.server_close()
