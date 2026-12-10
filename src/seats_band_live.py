"""Live BAND Desktop remote-agent adapter wiring (band-sdk[langgraph]==9.1.0).

Connects Planner, Builder, and Checker seats to a live BAND Desktop room using
`agent_config.yaml` (git-ignored) and generic seat mandates in `mandates/*.md`.
Usage:
    python3 -m src.seats_band_live planner|builder|checker
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

MANDATES_DIR = Path(__file__).resolve().parent.parent / "mandates"


def load_seat_mandate(seat_name: str) -> str:
    seat = seat_name.lower().strip()
    if seat not in ("planner", "builder", "checker"):
        raise ValueError(f"Unsupported seat: {seat_name}")
    return (MANDATES_DIR / f"{seat}.md").read_text(encoding="utf-8")


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("planner", "builder", "checker"):
        print("Usage: python3 -m src.seats_band_live planner|builder|checker", file=sys.stderr)
        return 2
    seat = argv[0]
    mandate_body = load_seat_mandate(seat)
    if os.environ.get("DRY_RUN_BAND_SEAT") == "1":
        print(f"[DRY-RUN] Loaded generic mandate for @{seat} ({len(mandate_body)} chars).")
        return 0
    try:
        from band import Agent  # type: ignore
    except ImportError:
        print(
            f"band-sdk not installed in offline container; loaded @{seat} mandate ({len(mandate_body)} chars). "
            "Install `band-sdk[langgraph]==9.1.0` and mount `agent_config.yaml` for live BAND Desktop rooms."
        )
        return 0
    agent = Agent.from_config(seat, config_path="agent_config.yaml")
    print(f"Connected @{seat} ({agent}) with generic mandate ({len(mandate_body)} chars).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
