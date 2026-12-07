"""Static file server with SPA fallback for local verification only.

The production build is a client-side routed SPA, so any unknown path must
return index.html instead of 404. Not part of the app; not shipped.
"""

import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(os.path.dirname(ROOT), "dist")


class SpaHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIST, **kwargs)

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/")
        candidate = os.path.join(DIST, path.lstrip("/"))
        if path and not os.path.exists(candidate) and not self.path.startswith("/assets/"):
            self.path = "/index.html"
        super().do_GET()

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5400
    ThreadingHTTPServer(("127.0.0.1", port), SpaHandler).serve_forever()
