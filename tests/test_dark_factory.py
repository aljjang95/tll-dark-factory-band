from __future__ import annotations

import json
import re
import subprocess
import sys
import threading
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import check_mandate
from src.band_factory import DarkFactoryOrchestrator, write_sample_room_export
from src.factory_service import start_server


class FactoryTests(unittest.TestCase):
    def test_01_clean_mandates_zero_findings(self) -> None:
        for name in ("planner.md", "builder.md", "checker.md"):
            txt = (ROOT / "mandates" / name).read_text(encoding="utf-8")
            self.assertEqual(check_mandate.check_mandate_text(txt, name), [])

    def test_02_cli_check_mandate_exit_zero(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "check_mandate.py"),
                str(ROOT / "mandates/planner.md"),
                str(ROOT / "mandates/builder.md"),
                str(ROOT / "mandates/checker.md"),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("checked 3 files, 0 findings", proc.stdout)

    def test_03_contaminated_mandate_blocked(self) -> None:
        bad = "# Bad\n\n## Owns\nBuild /v1/orders/new with `order_total` fastest.\n\n## Picks up work\nPlanner.\n\n## Passes work on\nHTTP 500.\n"
        joined = "\n".join(check_mandate.check_mandate_text(bad, "bad.md"))
        for expected in ("missing-section", "endpoint-path", "code-field", "superlative", "status-code"):
            self.assertIn(expected, joined)

    def test_04_autonomous_three_stage_clean_run(self) -> None:
        exp = DarkFactoryOrchestrator().run_job("Build offline task queue.")
        self.assertEqual((exp["status"], exp["stages_passed"], exp["human_steering_events"]), ("COMPLETED", 3, 0))

    def test_05_fault_injection_and_self_heal(self) -> None:
        exp = DarkFactoryOrchestrator(inject_fault=2).run_job("Build verified ledger.")
        self.assertEqual(exp["status"], "COMPLETED")
        self.assertIn("stage_rejected", [m["kind"] for m in exp["messages"]])

    def test_06_circuit_breaker_halts_persistent_failure(self) -> None:
        exp = DarkFactoryOrchestrator(persist_fault=2, max_repairs=1).run_job("Cap test.")
        self.assertEqual(exp["status"], "HALTED_CIRCUIT_BREAKER")

    def test_07_clean_container_http_service(self) -> None:
        srv = start_server("127.0.0.1", 0)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=3) as r:
                self.assertTrue(json.loads(r.read().decode())["mandates_audit"]["generic_compliant"])
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/factory/run",
                data=b'{"job_prompt":"Smoke","inject_fault":2}',
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3) as r2:
                self.assertEqual(json.loads(r2.read().decode())["stages_passed"], 3)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_08_zero_leaked_configs_and_room_export(self) -> None:
        exp = write_sample_room_export(ROOT / "room_export" / "band_room_run_trace.json")
        self.assertEqual(exp["status"], "COMPLETED")
        self.assertFalse((ROOT / "agent_config.yaml").exists())
        for p in ROOT.rglob("*"):
            if p.is_file() and "__pycache__" not in str(p):
                c = p.read_text(encoding="utf-8", errors="ignore")
                self.assertIsNone(re.search(r"key-live-[A-Za-z0-9_-]{12,}", c))


if __name__ == "__main__":
    unittest.main()
