"""Read-only stdlib war-room dashboard."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .warroom import WarRoom


def dashboard_html() -> str:
    return """<!doctype html><meta charset=utf-8><title>workrig panel</title>
<style>body{font:14px system-ui;margin:2rem;background:#111;color:#eee}pre{white-space:pre-wrap;background:#222;padding:1rem;border-radius:8px}h1{color:#8be9fd}</style>
<h1>workrig war room</h1><p>Read-only live state</p><pre id=state>loading…</pre>
<script>async function refresh(){const r=await fetch('/api/state');document.querySelector('#state').textContent=JSON.stringify(await r.json(),null,2)}refresh();setInterval(refresh,1000)</script>"""


def _handler(root: Path, run_id: str):
    room = WarRoom(root, run_id)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/api/state":
                body = json.dumps(room.state(), default=str).encode()
                content_type = "application/json"
            else:
                body = dashboard_html().encode()
                content_type = "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_: Any) -> None:
            return

    return Handler


def serve_panel(root: Path, run_id: str, port: int = 8765) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), _handler(root, run_id))
    print(f"workrig panel: http://127.0.0.1:{port} (run {run_id})", flush=True)
    server.serve_forever()

