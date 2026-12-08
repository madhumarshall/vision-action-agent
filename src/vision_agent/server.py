from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from vision_agent.actions import ActionRegistry
from vision_agent.camera.capture import decode_base64_jpeg
from vision_agent.core.agent import VisionAgent
from vision_agent.core.audit import AuditLog

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "static"


class VisionServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], agent: VisionAgent) -> None:
        super().__init__(address, VisionHandler)
        self.agent = agent
        self.actions = ActionRegistry(ROOT / "config" / "actions.json", agent.audit)


class VisionHandler(BaseHTTPRequestHandler):
    server: VisionServer

    def log_message(self, format: str, *args: Any) -> None:
        print(f"{self.address_string()} - {format % args}")

    def json(self, status: int, value: Any) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/actions":
            self.json(200, self.server.actions.list())
            return
        if path in {"/", "/index.html"}:
            self.file(STATIC / "index.html")
            return
        if path.startswith("/static/"):
            candidate = (STATIC / path.removeprefix("/static/")).resolve()
            try:
                candidate.relative_to(STATIC.resolve())
            except ValueError:
                self.send_error(403)
                return
            self.file(candidate)
            return
        self.send_error(404)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", "0"))
        if length > 15_000_000:
            self.json(413, {"error": "Image is too large"})
            return
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
            if path == "/api/analyze":
                frame = decode_base64_jpeg(str(body.get("image", "")))
                report = self.server.agent.analyze(frame, str(body.get("prompt", "Describe visible objects.")))
                self.json(200, report.to_dict())
                return
            if path == "/api/action":
                result = self.server.actions.execute(
                    str(body.get("action", "")),
                    approved=body.get("approved") is True,
                    dry_run=body.get("dryRun", True) is not False,
                    payload=body.get("payload") if isinstance(body.get("payload"), dict) else {},
                )
                self.json(200, result.to_dict())
                return
        except (ValueError, json.JSONDecodeError, RuntimeError) as exc:
            self.json(400, {"error": str(exc)})
            return
        self.send_error(404)

    def file(self, path: Path) -> None:
        if not path.is_file():
            self.send_error(404)
            return
        body = path.read_bytes()
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type + ("; charset=utf-8" if content_type.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)
