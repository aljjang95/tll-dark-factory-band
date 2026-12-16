# Stage 1 — Baseline Vulnerability & Asset Normalization

Normalizes CVE/asset records, deduplicates findings, and scores base severity deterministically.

## Build & Run (Isolated Container on Port 8080)
```bash
docker build -t exposure-stage-1 .
docker run --rm -p 8080:8080 exposure-stage-1
```

## Health & Deterministic Plan Check (<1s Latency)
```bash
curl -sS http://127.0.0.1:8080/health
curl -sS -X POST http://127.0.0.1:8080/plan \
  -H "Content-Type: application/json" \
  -d '{"daily_capacity":2,"assets":[{"id":"db-01","cvss":9.8,"criticality":1.4},{"id":"web-02","cvss":7.5,"criticality":1.1}]}'
```
