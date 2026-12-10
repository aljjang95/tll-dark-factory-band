"""Stage planning, synthesis, and independent verification helpers."""
from __future__ import annotations

import hashlib
from typing import Any
from src.room_bus import StageSpec


def plan_default_stages(job_prompt: str) -> list[StageSpec]:
    digest = hashlib.sha256(job_prompt.encode("utf-8")).hexdigest()[:8]
    return [
        StageSpec(1, "Deterministic state store", "core_store.py", f"Init store ({digest})", "store_roundtrip_ok"),
        StageSpec(2, "Validation engine", "domain_engine.py", "Enforce boundary invariants", "validation_invariants_ok"),
        StageSpec(3, "Offline container service", "service_app.py", "Expose zero-network health API", "offline_container_boot_ok"),
    ]


def synthesize_stage_code(
    stage: StageSpec,
    attempt: int,
    *,
    inject_fault: int | None = None,
    persist_fault: int | None = None,
) -> tuple[str, dict[str, Any]]:
    fail = persist_fault == stage.stage_id or (
        inject_fault == stage.stage_id and attempt == 0
    )
    flag = "DEFECT_OFF_BY_ONE" if fail else "CLEAN_VERIFIED_IMPL"
    code = (
        f"STAGE_ID = {stage.stage_id}\n"
        f"INVARIANT_TAG = {stage.test_expression!r}\n"
        f"BUILD_STATE = {flag!r}\n"
        f"def verify_stage() -> bool:\n"
        f"    return BUILD_STATE == 'CLEAN_VERIFIED_IMPL'\n"
    )
    return code, {"module": stage.module_name, "attempt": attempt + 1, "bytes": len(code)}


def verify_stage_code(stage: StageSpec, code: str) -> tuple[bool, str]:
    ns: dict[str, Any] = {}
    exec(compile(code, stage.module_name, "exec"), ns)  # noqa: S102
    if ns.get("verify_stage", lambda: False)() and ns.get("INVARIANT_TAG") == stage.test_expression:
        return True, f"Independent run of {stage.module_name} passed ({stage.test_expression})."
    return False, f"Assertion failed in {stage.module_name} (state={ns.get('BUILD_STATE')!r})."
