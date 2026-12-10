#!/usr/bin/env python3
"""Zero-outbound-network clean-container HTTP service (--network=none ready)."""
from __future__ import annotations

import http.server
import json
import os
import socket
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import check_mandate
from src.band_factory import DarkFactoryOrchestrator


def audit_repo_mandates() -> dict[str, Any]:
    files = sorted((ROOT_DIR / "mandates").glob("*.md"))
    findings: list[str] = []
    for f in files:
        findings.extend(check_mandate.check_mandate_text(f.read_text(encoding="utf-8"), f.name))
    return {
        "files_checked": [f.name for f in files],
        "findings_count": len(findings),
        "findings": findings,
        "generic_compliant": len(findings) == 0 and len(files) >= 3,
    }


class FactoryRequestHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> dict[str, Any]:
        n = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(n).decode("utf-8")) if n > 0 else {}

    def do_GET(self) -> None:
        if self.path == "/healthz":
            self._send_json(
                200,
                {
                    "ok": True,
                    "service": "band-dark-factory",
                    "offline_clean_container": True,
                    "outbound_network_required": False,
                    "mandates_audit": audit_repo_mandates(),
                },
            )
            return
        if self.path == "/api/factory/spec":
            self._send_json(
                200,
                {
                    "band_seats": ["planner", "builder", "checker", "driver"],
                    "default_small_model": os.environ.get("SMALL_MODEL_ID", "Qwen/Qwen2.5-Coder-7B-Instruct"),
                    "clean_container_network": "none",
                },
            )
            return
        self._send_json(404, {"ok": False, "error": "not_found"})

    def do_POST(self) -> None:
        body = self._read_json()
        if self.path == "/api/mandates/check":
            findings = check_mandate.check_mandate_text(
                str(body.get("text", "")), str(body.get("filename", "inline.md"))
            )
            self._send_json(200, {"ok": not findings, "findings_count": len(findings), "findings": findings})
            return
        if self.path == "/api/factory/run":
            inj = body.get("inject_fault")
            orch = DarkFactoryOrchestrator(
                model_id=str(body.get("model_id", "Qwen/Qwen2.5-Coder-7B-Instruct")),
                max_repairs=int(body.get("max_repairs", 2)),
                inject_fault=int(inj) if inj is not None else None,
            )
            self._send_json(200, orch.run_job(str(body.get("job_prompt", "Build offline service"))))
            return
        self._send_json(404, {"ok": False, "error": "not_found"})


def start_server(host: str = "127.0.0.1", port: int = 8080) -> http.server.ThreadingHTTPServer:
    socket.setdefaulttimeout(5.0)
    return http.server.ThreadingHTTPServer((host, port), FactoryRequestHandler)


if __name__ == "__main__":
    srv = start_server(os.environ.get("HOST", "0.0.0.0"), int(os.environ.get("PORT", "8080")))
    srv.serve_forever()
