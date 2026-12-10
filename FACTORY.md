# FACTORY.md — Autonomous BAND Multi-Agent Coding Factory

## 1. Factory Architecture & Seat Topology
This repository implements an autonomous coding dark factory engineered for **BAND Desktop** (`band-sdk[langgraph]==9.1.0`) and **Starfield Labs Small-Model Open-Weight Execution**.

| Seat | Mandate File | Primary Responsibility | Permitted Room Mentions | Forbidden Actions |
| :--- | :--- | :--- | :--- | :--- |
| **Driver** | *(job launcher)* | Posts initial job specification once and awaits verified completion (`0` human steering) | `@planner` | Modifying files or steering mid-run |
| **Planner** | `mandates/planner.md` | Decomposes job into sequential, testable stages with explicit verification commands | `@builder`, `@driver` | Writing feature code or certifying tests |
| **Builder** | `mandates/builder.md` | Implements or repairs the single active stage and runs local syntax smoke checks | `@checker`, `@planner` | Self-approving work or mutating the stage list |
| **Checker** | `mandates/checker.md` | Re-runs verification tests and clean-container checks independently from scratch | `@planner`, `@builder` | Authoring feature code or trusting Builder claims |

## 2. Generic Mandate Guarantee (`0` Disqualifiers)
Every standing instruction in `mandates/` uses the four canonical headings (`## Owns`, `## Picks up work`, `## Passes work on`, `## Says no when`) and contains zero task-specific endpoint paths, HTTP status codes, backticked field names, or superlatives.

Run the built-in validator before every commit:
```bash
python3 check_mandate.py mandates/planner.md mandates/builder.md mandates/checker.md
# -> checked 3 files, 0 findings (exit code 0)
```

## 3. Open-Weight Small-Model Tiering (`$2,000` Starfield Track + `$1,500` BAND Track)
- Default small open-weight coder model: `Qwen/Qwen2.5-Coder-7B-Instruct` (also compatible with `meta-llama/Llama-3.1-8B-Instruct` and `deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct` via any OpenAI-compatible API or local runtime).
- Narrow per-seat context keeps 7B–8B parameter models reliable: `@planner` handles decomposition only, `@builder` edits one module per stage, and `@checker` executes deterministic verification commands rather than LLM-as-judge guessing.

## 4. Zero-Network Clean Container Verification
The service starts and passes health and stage execution inside an isolated container with `--network=none`:
```bash
docker build -t tll-dark-factory-band .
docker run --rm --network=none -p 8080:8080 tll-dark-factory-band
```
