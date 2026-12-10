from __future__ import annotations
import json, sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
  sys.path.insert(0, str(ROOT_DIR))

from src.room_bus import BandRoomBus, RoomMessage, StageSpec
from src.stage_worker import plan_default_stages, synthesize_stage_code, verify_stage_code


class DarkFactoryOrchestrator:
  def __init__(
    self, *, model_id: str = "Qwen/Qwen2.5-Coder-7B-Instruct",
    max_repairs: int = 2,
    inject_fault: int | None = None,
    persist_fault: int | None = None,
  ) -> None:
    self.model_id = model_id
    self.max_repairs = max_repairs
    self.inject_fault = inject_fault
    self.persist_fault = persist_fault
    self.room = BandRoomBus()
    self.artifacts: dict[str, str] = {}
    self.repairs: dict[int, int] = {}

  def run_job(self, job_prompt: str) -> dict[str, Any]:
    self.room.wake_counts["driver"] += 1
    q: list[RoomMessage] = [self.room.post("driver", f"@planner Build: {job_prompt.strip()}", kind="job_created")]
    stages: list[StageSpec] = []
    idx, passed = 0, 0
    while q:
      msg = q.pop(0)
      for target in msg.mentions:
        self.room.wake_counts[target] += 1
        if target == "planner":
          if not stages:
            stages = plan_default_stages(job_prompt)
            s = stages[0]
            q.append(self.room.post("planner", f"@builder Stage {s.stage_id}/3 -> {s.module_name}", stage_id=s.stage_id, kind="stage_assigned"))
          elif msg.kind == "stage_passed":
            idx += 1
            if idx < len(stages):
              s = stages[idx]
              q.append(self.room.post("planner", f"@builder Stage {s.stage_id}/3 -> {s.module_name}", stage_id=s.stage_id, kind="stage_assigned"))
            else:
              q.append(self.room.post("planner", "@driver All 3/3 stages verified.", kind="factory_complete"))
          elif msg.kind == "repair_ceiling_exceeded":
            q.append(self.room.post("planner", f"@driver Halted stage {msg.stage_id}.", stage_id=msg.stage_id, kind="factory_halted"))
        elif target == "builder":
          s = stages[idx]
          att = self.repairs.get(s.stage_id, 0)
          if msg.kind == "stage_rejected":
            att += 1
            self.repairs[s.stage_id] = att
            if att > self.max_repairs:
              q.append(self.room.post("builder", f"@planner Stage {s.stage_id} retry cap.", stage_id=s.stage_id, kind="repair_ceiling_exceeded"))
              continue
          code, meta = synthesize_stage_code(s, att, inject_fault=self.inject_fault, persist_fault=self.persist_fault)
          self.artifacts[s.module_name] = code
          q.append(self.room.post("builder", f"@checker Stage {s.stage_id} ({s.module_name}) try {att+1}.", stage_id=s.stage_id, kind="stage_delivered", metadata=meta))
        elif target == "checker":
          s = stages[idx]
          ok, detail = verify_stage_code(s, self.artifacts.get(s.module_name, ""))
          if ok:
            passed += 1
            q.append(self.room.post("checker", f"@planner Stage {s.stage_id} PASS. {detail}", stage_id=s.stage_id, kind="stage_passed"))
          else:
            q.append(self.room.post("checker", f"@builder Stage {s.stage_id} FAIL. {detail}", stage_id=s.stage_id, kind="stage_rejected"))
    st = "COMPLETED" if (stages and passed == len(stages)) else "HALTED_CIRCUIT_BREAKER"
    return self.room.export_json(self.model_id, st, passed, len(stages))


def write_sample_room_export(out_path: Path) -> dict[str, Any]:
  exp = DarkFactoryOrchestrator(inject_fault=2).run_job("Build offline clean-container task ledger.")
  out_path.parent.mkdir(parents=True, exist_ok=True)
  out_path.write_text(json.dumps(exp, indent=1), encoding="utf-8")
  return exp


if __name__ == "__main__":
  write_sample_room_export(ROOT_DIR / "room_export" / "band_room_run_trace.json")
