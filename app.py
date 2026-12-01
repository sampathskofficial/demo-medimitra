"""MediMitra demo server.

Serves the demo page and keeps one shared copy of the demo hospital in memory, so a phone and a
laptop on the same Wi-Fi see the same bookings: book on the phone's chat, watch it appear on the
laptop's reception and doctor screens.

Standard library only. Run:  python3 app.py            (http://localhost:8000)
                             python3 app.py --port 9000
"""

from __future__ import annotations

import argparse
import json
import socket
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = Path(__file__).resolve().parent / "static" / "index.html"
MAX_BODY = 5 * 1024 * 1024  # the whole demo state is well under 1 MB


class Store:
    """The shared demo state with a revision number, so two screens can't overwrite each other."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.rev = 0
        self.state: dict | None = None

    def get(self) -> dict:
        with self._lock:
            return {"rev": self.rev, "state": self.state}

    def put(self, rev: int, state: dict) -> tuple[bool, dict]:
        """Saves `state` if the caller saw the latest revision. Returns (saved, current)."""
        with self._lock:
            if rev != self.rev:
                return False, {"rev": self.rev, "state": self.state}
            self.rev += 1
            self.state = state
            return True, {"rev": self.rev}

    def reset(self) -> None:
        with self._lock:
            self.rev += 1
            self.state = None


PAGES_HEAD = (
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
    '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
    '<meta name="description" content="Clickable MediMitra demo: WhatsApp appointment booking with live '
    'reception, doctor and admin screens. Sample data only.">\n</head>\n<body>\n'
)


def build_pages() -> Path:
    """Writes docs/index.html, the standalone page GitHub Pages serves (no server, runs in one tab)."""
    out = PAGE.parent.parent / "docs" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(PAGES_HEAD + PAGE.read_text(encoding="utf-8") + "\n</body>\n</html>\n", encoding="utf-8")
    return out


def page_html() -> bytes:
    body = PAGE.read_text(encoding="utf-8")
    head = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
        "<script>window.MM_SERVER = true;</script></head><body>"
    )
    return (head + body + "</body></html>").encode("utf-8")


def make_handler(store: Store):
    class Handler(BaseHTTPRequestHandler):
        server_version = "MediMitraDemo/1.0"

        def log_message(self, fmt: str, *args) -> None:  # keep the terminal quiet except errors
            if not str(args[1] if len(args) > 1 else "").startswith(("2", "3")):
                super().log_message(fmt, *args)

        def _send(self, status: int, body: bytes, ctype: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, obj: dict) -> None:
            self._send(status, json.dumps(obj).encode("utf-8"), "application/json")

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path in ("/", "/index.html"):
                self._send(HTTPStatus.OK, page_html(), "text/html; charset=utf-8")
            elif path == "/api/state":
                self._json(HTTPStatus.OK, store.get())
            elif path == "/healthz":
                self._json(HTTPStatus.OK, {"ok": True})
            else:
                self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})

        def do_PUT(self) -> None:
            if self.path.split("?", 1)[0] != "/api/state":
                return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                return self._json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "bad size"})
            try:
                data = json.loads(self.rfile.read(length))
                rev, state = int(data["rev"]), data["state"]
                if not isinstance(state, dict):
                    raise ValueError("state must be an object")
            except (ValueError, KeyError, TypeError):
                return self._json(HTTPStatus.BAD_REQUEST, {"error": "expected {rev, state}"})
            saved, current = store.put(rev, state)
            self._json(HTTPStatus.OK if saved else HTTPStatus.CONFLICT, current)

        def do_POST(self) -> None:
            if self.path.split("?", 1)[0] == "/api/reset":
                store.reset()
                return self._json(HTTPStatus.OK, store.get())
            self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})

    return Handler


def lan_address() -> str | None:
    """Best guess at this computer's Wi-Fi address, to open the demo from a phone."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))  # no packet is sent; this only picks a route
            return s.getsockname()[0]
    except OSError:
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description="Run the MediMitra demo")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--host", default="0.0.0.0", help="0.0.0.0 lets phones on the same Wi-Fi connect")
    ap.add_argument("--build-pages", action="store_true", help="write docs/index.html for GitHub Pages and exit")
    args = ap.parse_args()
    if args.build_pages:
        print(f"Wrote {build_pages()}")
        return
    httpd = ThreadingHTTPServer((args.host, args.port), make_handler(Store()))
    print(f"MediMitra demo running on http://localhost:{args.port}")
    ip = lan_address()
    if ip and args.host == "0.0.0.0":
        print(f"On a phone on the same Wi-Fi: http://{ip}:{args.port}/#chat")
    print("Press Ctrl+C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
