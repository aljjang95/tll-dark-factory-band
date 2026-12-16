#!/usr/bin/env python3
"""Exposure Autonomous Factory — Stage 1: Baseline Vulnerability & Asset Normalization (Port 8080, <10ms deterministic latency)."""
import hashlib, json, os
from http.server import BaseHTTPRequestHandler, HTTPServer

STAGE_ID = 1
STAGE_NAME = "Baseline Vulnerability & Asset Normalization"

def compute_patch_plan(payload: dict) -> dict:
    assets = payload.get("assets") or payload.get("findings") or []
    daily_cap = int(payload.get("daily_capacity", max(1, min(10, len(assets) or 3))))
    freeze_windows = set(payload.get("freeze_days", []))
    normalized = []
    for idx, item in enumerate(assets):
        if isinstance(item, dict):
            aid = str(item.get("id") or item.get("asset_id") or f"asset-{idx+1}")
            cvss = float(item.get("cvss", item.get("severity_score", 7.0)))
            crit = float(item.get("criticality", 1.0))
            deps = list(item.get("depends_on", []))
            rollback_ready = bool(item.get("rollback_ready", True))
        else:
            aid = str(item)
            cvss, crit, deps, rollback_ready = 7.0, 1.0, [], True
        risk_score = round(cvss * crit * (1.15 if STAGE_ID >= 2 and deps else 1.0), 4)
        normalized.append({
            "asset_id": aid,
            "risk_score": risk_score,
            "cvss": cvss,
            "depends_on": sorted(deps),
            "rollback_ready": rollback_ready,
            "action": "DEFER_NO_ROLLBACK" if (STAGE_ID >= 4 and not rollback_ready) else "SCHEDULE_PATCH"
        })
    normalized.sort(key=lambda x: (-x["risk_score"], x["asset_id"]))

    batches = []
    schedulable = [n for n in normalized if n["action"] == "SCHEDULE_PATCH"]
    deferred = [n for n in normalized if n["action"] != "SCHEDULE_PATCH"]
    day = 1
    cursor = 0
    while cursor < len(schedulable):
        while f"day-{day}" in freeze_windows or day in freeze_windows:
            day += 1
        chunk = schedulable[cursor:cursor + daily_cap]
        batches.append({
            "day": day,
            "batch_id": f"S{STAGE_ID}-D{day:02d}",
            "count": len(chunk),
            "items": chunk
        })
        cursor += daily_cap
        day += 1

    canonical = json.dumps({"stage": STAGE_ID, "batches": batches, "deferred": deferred}, sort_keys=True)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return {
        "ok": True,
        "stage": STAGE_ID,
        "stage_name": STAGE_NAME,
        "total_assets": len(normalized),
        "scheduled_count": len(schedulable),
        "deferred_count": len(deferred),
        "daily_batches": batches,
        "deferred_items": deferred,
        "plan_sha256": digest
    }

class ExposureHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _send(self, status: int, body: dict):
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path in ("/", "/health", "/ready"):
            self._send(200, {"ok": True, "stage": STAGE_ID, "name": STAGE_NAME, "port": 8080})
        elif self.path.startswith("/plan"):
            self._send(200, compute_patch_plan({"assets": [{"id": "edge-gw-01", "cvss": 9.8, "criticality": 1.5}]}))
        else:
            self._send(404, {"ok": False, "error": "not_found", "path": self.path})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            self._send(400, {"ok": False, "error": "invalid_json"})
            return
        self._send(200, compute_patch_plan(payload))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    srv = HTTPServer(("0.0.0.0", port), ExposureHandler)
    srv.serve_forever()
