"""The local page. It answers only this computer, keeps nothing on disk and never opens a connection of its own."""
from __future__ import annotations

import argparse
import copy
import json
import re
import secrets
import webbrowser
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from threading import Lock
from typing import Any

from .bot import answer
from .names import find_doubtful
from .wall import Result, Wall

FILES = {
    "/": ("index.html", "text/html; charset=utf-8"), "/app.css": ("app.css", "text/css; charset=utf-8"), "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/cairo-arabic.woff2": ("cairo-arabic.woff2", "font/woff2"), "/cairo-latin.woff2": ("cairo-latin.woff2", "font/woff2"),
}
SAFE = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store", "Cross-Origin-Resource-Policy": "same-origin",
}
LONGEST = 60_000  # characters in one message
KEY = secrets.token_urlsafe(24)  # only a page served by this run knows it


class Conversations:
    def __init__(self) -> None:
        self.walls: OrderedDict[str, Wall] = OrderedDict()
        self.lock = Lock()

    def get(self, name: str) -> Wall:
        wall = self.walls.setdefault(name, Wall())
        self.walls.move_to_end(name)
        while len(self.walls) > 20:
            self.walls.popitem(last=False)
        return wall


TALKS = Conversations()


def _pieces(result: Result) -> list[dict[str, Any]]:
    return [{"text": p.text, "kind": p.kind, "real": p.real, "start": p.start, "end": p.end, "guess": p.guess} for p in result.pieces]


def act(path: str, body: dict[str, Any]) -> dict[str, Any]:
    text = body.get("text", "")
    if not isinstance(text, str) or len(text) > LONGEST:
        raise ValueError("too long")
    with TALKS.lock:
        wall = TALKS.get(str(body.get("talk", ""))[:40])
        if path == "/api/look":  # while typing: try it on a copy, so half-typed names leave no trace in the conversation
            result = copy.deepcopy(wall).hide(text)
            hidden = [(p.start, p.end) for p in result.pieces if p.kind]
            doubtful = list(dict.fromkeys(text[a:b] for a, b in find_doubtful(text, hidden)))
            return {"pieces": _pieces(result), "doubtful": [d for d in doubtful if d.strip()][:6]}
        if path == "/api/send":
            return {"sent": wall.hide(text).text}
        if path == "/api/ask":
            wrote = answer(wall.hide(text).text, str(body.get("task", "reply")))
            return {"wrote": wrote, **_back(wall, wrote)}
        if path == "/api/restore":
            return {"wrote": text, **_back(wall, text)}
        if path == "/api/hide":
            wall.hide_also(text)
            return {}
        if path == "/api/leave":
            wall.leave(text)
            return {}
        if path == "/api/forget":
            TALKS.walls.pop(str(body.get("talk", ""))[:40], None)
            return {}
    raise KeyError(path)


def _back(wall: Wall, wrote: str) -> dict[str, Any]:
    result = wall.restore(wrote)
    as_sent = {s for e in wall.entries if e.group != "initial" for s in e.stand.values()} | {f"+9665XXXX{e.number}" for e in wall.entries if e.kind == "phone"}
    as_sent |= {s[2:] for s in as_sent if s.startswith("ال")}
    bent = sum(1 for p in result.pieces if p.kind and len(p.real) > 1 and not any(s in p.real for s in as_sent if s))
    return {"pieces": _pieces(result), "leftovers": result.leftovers, "bent": bent}


class Page(BaseHTTPRequestHandler):
    server_version = "CLOAK"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def _local(self) -> bool:
        """Refuse other websites that try to reach this page through the browser."""
        port = self.server.server_address[1]
        return self.headers.get("Host", "") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def _give(self, code: int, body: bytes, kind: str = "application/json") -> None:
        self.send_response(code)
        for name, value in {**SAFE, "Content-Type": kind, "Content-Length": str(len(body))}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = self.path.split("?")[0]
        if not self._local() or path not in FILES:
            return self._give(404, b"{}")
        name, kind = FILES[path]
        body = resources.files("cloak").joinpath("web", name).read_bytes()
        if path == "/":
            body = body.replace(b"{{key}}", KEY.encode())
        self._give(200, body, kind)

    def do_POST(self) -> None:
        length = self.headers.get("Content-Length", "")
        if not self._local() or not secrets.compare_digest(self.headers.get("X-Cloak", ""), KEY) or not re.fullmatch(r"\d{1,7}", length) or int(length) > 400_000:
            self.close_connection = True
            return self._give(403, b"{}")
        try:
            body = json.loads(self.rfile.read(int(length)))
            self._give(200, json.dumps(act(self.path, body), ensure_ascii=False).encode())
        except KeyError:
            self._give(404, b"{}")
        except (ValueError, AttributeError):
            self._give(400, b'{"error": "too long or unreadable"}')

    def log_message(self, *_: object) -> None:
        """Nothing about a request is ever written down."""


def main() -> None:
    parser = argparse.ArgumentParser(prog="cloak", description="Covers your private details before a chatbot sees them. Opens a page on this computer only.")
    parser.add_argument("--port", type=int, default=5306)
    parser.add_argument("--no-browser", action="store_true", help="do not open the page")
    options = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", options.port), Page)
    address = f"http://127.0.0.1:{options.port}"
    print(f"CLOAK is open at {address}  (Ctrl+C closes it and forgets everything)", flush=True)
    if not options.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
