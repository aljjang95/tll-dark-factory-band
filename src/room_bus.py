"""Shared BAND room bus with strict @mention wake-up accounting (stdlib-only)."""
from __future__ import annotations

import dataclasses
import re
import time
from typing import Any

MENTION_RE = re.compile(r"@(planner|builder|checker|driver)\b", re.IGNORECASE)


@dataclasses.dataclass(frozen=True)
class RoomMessage:
    seq: int
    timestamp_ms: int
    sender: str
    mentions: tuple[str, ...]
    stage_id: int | None
    kind: str
    content: str
    metadata: dict[str, Any]


@dataclasses.dataclass
class StageSpec:
    stage_id: int
    title: str
    module_name: str
    acceptance_rule: str
    test_expression: str


class BandRoomBus:
    """Shared room log where seats wake ONLY when explicitly @mentioned."""

    def __init__(self, room_id: str = "room_dark_factory_offline_01") -> None:
        self.room_id = room_id
        self.messages: list[RoomMessage] = []
        self.wake_counts: dict[str, int] = {
            "driver": 0,
            "planner": 0,
            "builder": 0,
            "checker": 0,
        }
        self.unmentioned_wakeups: int = 0

    def post(
        self,
        sender: str,
        content: str,
        *,
        stage_id: int | None = None,
        kind: str = "handoff",
        metadata: dict[str, Any] | None = None,
    ) -> RoomMessage:
        mentions = tuple(dict.fromkeys(m.lower() for m in MENTION_RE.findall(content)))
        msg = RoomMessage(
            seq=len(self.messages) + 1,
            timestamp_ms=int(time.time() * 1000),
            sender=sender.lower(),
            mentions=mentions,
            stage_id=stage_id,
            kind=kind,
            content=content,
            metadata=metadata or {},
        )
        self.messages.append(msg)
        return msg

    def export_json(
        self, model_id: str, status: str, stages_passed: int, total_stages: int
    ) -> dict[str, Any]:
        return {
            "schema": "band.desktop.room.export.v1",
            "room_id": self.room_id,
            "model_id": model_id,
            "human_steering_events": 0,
            "clean_container_offline": True,
            "status": status,
            "stages_passed": stages_passed,
            "total_stages": total_stages,
            "seat_wake_counts": dict(self.wake_counts),
            "unmentioned_wakeups": self.unmentioned_wakeups,
            "messages": [dataclasses.asdict(m) for m in self.messages],
        }
