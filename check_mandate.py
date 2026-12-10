#!/usr/bin/env python3
"""Generic seat mandate validator for Starfield Labs x BAND Dark Factory Hackathon.

Verifies that every seat mandate file:
1. Contains the four required headings:
   - ## Owns
   - ## Picks up work
   - ## Passes work on
   - ## Says no when
2. Includes at least one explicit refusal rule under "## Says no when".
3. Contains zero task-specific disqualifiers:
   - Endpoint paths (e.g. /v1/orders/{id}, /api/users)
   - HTTP status codes or numbered error codes (e.g. HTTP 500, 404 error)
   - Backticked field or identifier names (e.g. `order_total`)
   - Superlatives (e.g. best, fastest, biggest, greatest, most, ultimate, perfect, optimal)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REQUIRED_SECTIONS = (
    "## Owns",
    "## Picks up work",
    "## Passes work on",
    "## Says no when",
)

ENDPOINT_RE = re.compile(r"(?:^|\s)(/[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_{}.-]+)+)")
STATUS_RE = re.compile(r"\b(?:HTTP\s*[1-5]\d{2}|[45]\d{2}\s+error)\b", re.IGNORECASE)
FIELD_RE = re.compile(r"`[^`\n]+`")
SUPERLATIVE_RE = re.compile(
    r"\b(?:best|worst|fastest|slowest|biggest|smallest|greatest|most|least|ultimate|perfect|optimal|highest|lowest)\b",
    re.IGNORECASE,
)


def check_mandate_text(text: str, filename: str = "<memory>") -> list[str]:
    findings: list[str] = []
    lines = text.splitlines()
    headings_found = {line.strip() for line in lines if line.strip().startswith("## ")}

    for req in REQUIRED_SECTIONS:
        if req not in headings_found:
            findings.append(f"{filename}:1: missing-section: {req}")

    if "## Says no when" in headings_found:
        in_says_no = False
        bullet_count = 0
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("## "):
                in_says_no = stripped == "## Says no when"
                continue
            if in_says_no and (stripped.startswith("- ") or stripped.startswith("* ")):
                bullet_count += 1
        if bullet_count == 0:
            findings.append(f"{filename}:1: empty-refusal-rules: ## Says no when requires at least one bullet item")

    for idx, line in enumerate(lines, start=1):
        for m in ENDPOINT_RE.finditer(line):
            findings.append(f"{filename}:{idx}: endpoint-path: {m.group(1)}")
        for m in STATUS_RE.finditer(line):
            findings.append(f"{filename}:{idx}: status-code: {m.group(0)}")
        for m in FIELD_RE.finditer(line):
            findings.append(f"{filename}:{idx}: code-field: {m.group(0)}")
        for m in SUPERLATIVE_RE.finditer(line):
            findings.append(f"{filename}:{idx}: superlative: {m.group(0)}")

    return findings


def main(argv: list[str]) -> int:
    if not argv:
        print("Usage: python3 check_mandate.py mandates/planner.md mandates/builder.md mandates/checker.md", file=sys.stderr)
        return 2

    all_findings: list[str] = []
    for raw_path in argv:
        p = Path(raw_path)
        text = p.read_text(encoding="utf-8")
        all_findings.extend(check_mandate_text(text, str(p)))

    for item in all_findings:
        print(item)
    print(f"checked {len(argv)} files, {len(all_findings)} findings")
    return 1 if all_findings else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
