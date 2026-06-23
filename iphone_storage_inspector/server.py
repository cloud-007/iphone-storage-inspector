"""Local HTTP server: serves the dashboard and the JSON API.

Binds to 127.0.0.1 only — nothing is exposed to the network and nothing is
uploaded anywhere. Static assets are served from the packaged ``web`` directory.
"""
from __future__ import annotations

import json
import logging
import mimetypes
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .apps import app_browse, app_dir_size, list_apps, uninstall_app
from .config import HOST, PORT
from .device import current_udid
from .explore import dir_size, explore
from .logs import logs_clear, logs_list
from .snapshots import load_snapshots, save_snapshot
from .storage import read_device

log = logging.getLogger("iphone_storage_inspector")

WEB_DIR = Path(__file__).resolve().parent / "web"


def _confirmed(params: dict) -> bool:
    return params.get("confirm", ["0"])[0] == "1"


class Handler(BaseHTTPRequestHandler):
    """Routes API calls to the domain modules and serves static files."""

    server_version = "iPhoneStorageInspector"

    def log_message(self, fmt, *args):  # quiet by default; use logging instead
        log.debug("%s - %s", self.address_string(), fmt % args)

    # -- helpers ----------------------------------------------------------
    def _send(self, code: int, body, ctype: str = "application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj):
        self._send(200, json.dumps(obj))

    def _serve_static(self, path: str):
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        target = (WEB_DIR / rel).resolve()
        # Prevent path traversal outside the web dir.
        if WEB_DIR not in target.parents or not target.is_file():
            self._send(404, "not found", "text/plain")
            return
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        self._send(200, target.read_bytes(), ctype)

    # -- routing ----------------------------------------------------------
    def _host_ok(self):
        # Block DNS-rebinding: only accept loopback Host headers.
        hostname = self.headers.get("Host", "").rsplit(":", 1)[0].strip("[]")
        return hostname in ("127.0.0.1", "localhost", "::1", "")

    def _app_action(self):
        # CSRF guard for destructive endpoints. A cross-site <img>/form can't set
        # custom headers, and a cross-origin fetch can't either without a preflight
        # we never grant — so requiring this header blocks drive-by requests.
        return self.headers.get("X-ISI-Action") == "1"

    def do_GET(self):
        if not self._host_ok():
            self._send(403, "forbidden", "text/plain")
            return
        u = urlparse(self.path)
        q = parse_qs(u.query)
        path = u.path
        try:
            self._route(path, q)
        except BrokenPipeError:
            pass
        except Exception:  # never crash the server on a single bad request
            log.exception("request failed: %s", path)
            self._send(500, json.dumps({"error": "server_error"}))

    def _route(self, path: str, q: dict):
        if not path.startswith("/api/"):
            self._serve_static(path)
            return

        udid = current_udid()

        if path == "/api/scan":
            report = read_device()
            if report.get("ok") and report.get("storage_ok"):
                save_snapshot(report)
            # Fast list (names only) — never trigger the slow size calc on a scan.
            apps = list_apps(udid, with_sizes=False) if (report.get("ok") and udid) else None
            self._json({"report": report, "history": load_snapshots(), "apps": apps})
            return

        if path == "/api/history":
            self._json(load_snapshots())
            return

        # Everything below needs a connected device.
        if not udid:
            self._json({"error": "no_device"})
            return

        if path == "/api/storage":
            self._json(read_device())                       # read-only, no snapshot
        elif path == "/api/apps":
            self._json(list_apps(udid, with_sizes=False))   # fast: names only
        elif path == "/api/appsizes":
            self._json(list_apps(udid, with_sizes=True))    # slow: exact sizes
        elif path == "/api/uninstall":
            if not self._app_action():
                self._json({"ok": False, "err": "blocked (cross-site request)"})
            else:
                self._json(uninstall_app(udid, q.get("bundle", [""])[0])
                           if _confirmed(q) else {"ok": False, "err": "not confirmed"})
        elif path == "/api/appbrowse":
            self._json(app_browse(udid, q.get("bundle", [""])[0], q.get("path", [""])[0]))
        elif path == "/api/appdirsize":
            self._json(app_dir_size(udid, q.get("bundle", [""])[0], q.get("path", [""])[0]))
        elif path == "/api/logs/list":
            self._json(logs_list(udid))
        elif path == "/api/logs/clear":
            if not self._app_action():
                self._json({"ok": False, "err": "blocked (cross-site request)"})
            else:
                self._json(logs_clear(udid) if _confirmed(q)
                           else {"ok": False, "err": "not confirmed"})
        elif path == "/api/explore":
            self._json(explore(udid, q.get("path", [""])[0]))
        elif path == "/api/dirsize":
            self._json(dir_size(udid, q.get("path", [""])[0]))
        else:
            self._send(404, json.dumps({"error": "unknown_route"}))


def serve(port: int = PORT, open_browser: bool = True) -> None:
    """Start the dashboard server and (optionally) open it in a browser."""
    httpd = ThreadingHTTPServer((HOST, port), Handler)
    url = f"http://{HOST}:{port}/"
    bar = "=" * 60
    print(bar)
    print(" iPhone Storage Inspector is running.")
    print(f" Open:  {url}")
    print(" Press Ctrl+C in this window to quit.")
    print(bar)
    if open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
