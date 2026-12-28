#!/usr/bin/env python3
"""Minimal static server for the mirrored site with clean extensionless routing."""
import http.server
import mimetypes
import os
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 4173

mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("font/woff", ".woff")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("image/svg+xml", ".svg")


class SiteHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        # Always serve fresh edits locally (avoid stale cached JS/HTML chunks)
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        super().end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path

        # Serve favicon.ico using icon.svg so browsers never log a 404
        if path == "/favicon.ico":
            icon = ROOT / "icon.svg"
            if icon.is_file():
                body = icon.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "image/svg+xml")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

        # Silence Vercel analytics/speed-insights probes in local clone
        if path.startswith("/_vercel/") or path in (
            "/1989c20815d40cbd/script.js",
            "/43caa98fd336de3a/script.js",
        ):
            body = b"/* local noop */\n"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        # Serve exact file if present
        candidate = (ROOT / path.lstrip("/")).resolve()
        if str(candidate).startswith(str(ROOT)):
            if candidate.is_file():
                return super().do_GET()
            # Handle extensionless routes like /work/eigna -> /work/eigna/index.html
            index_file = candidate / "index.html"
            if index_file.is_file():
                body = index_file.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

        self.send_error(404, "Not Found")

    def log_message(self, format, *args):
        print(f"[{self.log_date_time_string()}] {format % args}", flush=True)


if __name__ == "__main__":
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    with http.server.ThreadingHTTPServer(("127.0.0.1", PORT), SiteHandler) as httpd:
        print(f"Serving {ROOT} at http://127.0.0.1:{PORT}", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
