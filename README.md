# TLL Dark Factory on BAND — Autonomous 4-Seat Open-Weight Coding Factory

Autonomous multi-agent coding dark factory built for the **Starfield Labs x BAND Dark Factory Hackathon**. At least three independent coding-agent seats (`@planner`, `@builder`, `@checker`) plus a zero-steering `@driver` collaborate through strict `@mention` room handoffs, generic reusable mandates, and a zero-outbound-network clean container service.

- **Live Interactive Control Room & Mandate Linter**: https://aljjang95.github.io/tll-dark-factory-band/
- **Factory Design & Handoff Topology**: [`FACTORY.md`](FACTORY.md)
- **Generic Seat Mandates (`0` findings)**: [`mandates/planner.md`](mandates/planner.md) · [`mandates/builder.md`](mandates/builder.md) · [`mandates/checker.md`](mandates/checker.md)
- **Sample BAND Desktop Room Export**: [`room_export/band_room_run_trace.json`](room_export/band_room_run_trace.json)

## Quick Start (Zero External Dependencies Required Offline)

```bash
# 1. Verify all three seat mandates pass generic disqualifier checks (exit 0)
python3 check_mandate.py mandates/planner.md mandates/builder.md mandates/checker.md

# 2. Run the full unit & clean-container integration test suite (8/8 PASS)
python3 -m unittest discover -s tests -v

# 3. Export a verified multi-stage BAND room handoff trace (including autonomous fault self-heal)
python3 src/band_factory.py

# 4. Boot the zero-outbound-network clean-container HTTP service
OFFLINE_CLEAN_CONTAINER=1 PORT=8080 python3 src/factory_service.py
```

## Live BAND Desktop Room Setup
1. Create four remote agents (`Planner Agent`, `Builder Agent`, `Checker Agent`, `Driver Agent`) at `app.band.ai` and add them to a shared room.
2. Copy `.env.example` and populate `agent_config.yaml` locally (kept out of git via `.gitignore`).
3. Install `band-sdk[langgraph]==9.1.0` and launch each seat via `python3 -m src.seats_band_live planner|builder|checker`.

## Reuse Disclosure & License
Clean-room open-source starter authored from scratch under the **MIT License** (`LICENSE`).
