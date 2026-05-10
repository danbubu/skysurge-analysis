#!/usr/bin/env python3
"""
Serve this folder over HTTP and proxy POST /api/voucher/lookup to the real API (no CORS from the browser).

Usage (from this folder or anywhere):
  python sky_runner_server.py
  python sky_runner_server.py --port 8765

Optional env:
  SKYSURGE_UPSTREAM        default https://skysurgewifi.com
  SKYSURGE_PROXY_TIMEOUT   seconds (default 125)
"""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

ROOT = os.path.abspath(os.path.dirname(__file__))
UPSTREAM = os.environ.get("SKYSURGE_UPSTREAM", "https://skysurgewifi.com").rstrip("/")
PROXY_TIMEOUT = float(os.environ.get("SKYSURGE_PROXY_TIMEOUT", "125"))

HOP_BY_HOP = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
}


class SkyRunnerHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def do_OPTIONS(self) -> None:  # noqa: N802
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path == "/api/voucher/lookup":
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            return
        super().send_error(404, "Not Found")

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path == "/api/voucher/lookup":
            self._proxy_voucher_lookup()
            return
        super().send_error(404, "Not Found")

    def _proxy_voucher_lookup(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length > 0 else b""
        target = UPSTREAM + "/api/voucher/lookup"
        req = urllib.request.Request(target, data=body, method="POST")
        ct = self.headers.get("Content-Type") or "application/json"
        req.add_header("Content-Type", ct)

        try:
            with urllib.request.urlopen(req, timeout=PROXY_TIMEOUT) as resp:
                data = resp.read()
                self._write_upstream_response(resp.status, resp.headers, data)
        except urllib.error.HTTPError as e:
            data = e.read() if hasattr(e, "read") else b""
            self._write_upstream_response(e.code, e.headers, data)
        except urllib.error.URLError as e:
            msg = json.dumps({"success": False, "error": f"proxy_error: {e.reason!s}"}).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(msg)

    def _write_upstream_response(self, status: int, headers, body: bytes) -> None:
        self.send_response(status)
        try:
            items = headers.items()
        except Exception:
            items = []
        for k, v in items:
            kl = k.lower()
            if kl in HOP_BY_HOP:
                continue
            if kl.startswith("access-control-"):
                continue
            self.send_header(k, v)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    ap = argparse.ArgumentParser(description="Skysurge voucher runner static + API proxy.")
    ap.add_argument("--host", default="127.0.0.1", help="Bind address (default 127.0.0.1)")
    ap.add_argument("--port", type=int, default=8765, help="Port (default 8765)")
    args = ap.parse_args()

    httpd = ThreadingHTTPServer((args.host, args.port), SkyRunnerHandler)
    print(f"Serving {ROOT}")
    print(f"Open http://{args.host}:{args.port}/actual_sky_code_runner.html")
    print(f"Proxying POST /api/voucher/lookup -> {UPSTREAM}/api/voucher/lookup")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
