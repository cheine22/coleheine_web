#!/usr/bin/env python3
"""Local preview of the landing page:  python3 serve.py  ->  http://localhost:5455

Rebuilds docs/ every time the page is loaded, so edits to bio.md, src/index.html
or src/style.css show on reload. Two preview-only conveniences that never reach
docs/:
  * the Photography Portfolio card points at the local photo site (port 5454)
  * /?blue=rrggbb tries a different page blue
"""
import mimetypes
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import build

PORT = int(os.environ.get("LANDING_PORT", "5455"))
PHOTO_SITE = "http://localhost:%s" % os.environ.get("COLEHEINE_PORT", "5454")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, ctype, body):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        trial = re.search(r"(?:^|&)blue=([0-9a-fA-F]{6})(?:&|$)", u.query or "")
        if u.path == "/preview.css" and trial:
            return self.send(200, "text/css; charset=utf-8", (":root{--blue:#%s}" % trial.group(1)).encode())
        if u.path in ("/", "/index.html"):
            page = build.build().replace("https://portfolio.coleheine.com", PHOTO_SITE)
            if trial:
                page = page.replace("</head>", '<link rel="stylesheet" href="preview.css?blue=%s">\n</head>' % trial.group(1))
            return self.send(200, "text/html; charset=utf-8", page.encode("utf-8"))
        if u.path in ("/down.html", "/404.html"):
            # these load their files from https://coleheine.com; here, from this preview
            with open(os.path.join(build.OUT, u.path.lstrip("/")), encoding="utf-8") as fh:
                page = fh.read().replace(build.SITE + "/assets/", "/assets/").replace(build.SITE + "/style.css", "/style.css")
            return self.send(200, "text/html; charset=utf-8", page.encode("utf-8"))
        rel = u.path.lstrip("/")
        full = os.path.realpath(os.path.join(build.OUT, rel))
        if not full.startswith(os.path.realpath(build.OUT) + os.sep) or not os.path.isfile(full):
            return self.send(404, "text/plain; charset=utf-8", b"Not found")
        with open(full, "rb") as fh:
            self.send(200, mimetypes.guess_type(full)[0] or "application/octet-stream", fh.read())

    do_HEAD = do_GET


if __name__ == "__main__":
    build.build()
    print("landing page on http://localhost:%d" % PORT, flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
