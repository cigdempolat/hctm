# Phase 13 implementation plan: continuous intelligence

| Brief item | Implementation | Status |
|---|---|---|
| Versioned ingestion for AI capability, robotics, labor, research, business formation, economy | `data/catalog/update_schedule.yaml` (18 sources, access type, pins, frequency); manifest + manual_sources checksums; append-only `data/vintages/ingest_log.jsonl` | done |
| Source-specific update frequencies | `continuous/schedule.status`: current / due / overdue / missing per publisher frequency | done |
| Detect meaningful changes, not routine fluctuation | `continuous/changes`: robust z on new observations (MAD, |z| >= 3.5) and revision detection; replay-validated on EP, BDS, BFS | done |
| Preserve every forecast vintage | `continuous/vintages`: immutable `forecasts/vintages/<date>_<label>/` with input, parameter and code fingerprints | done |
| Revision reports: what changed, which assumptions, how conclusions changed | `continuous/revision`: meaningful-change rule (half the 80% interval / tolerance / sign / top-10 overlap) + attribution | done |
| Data quality monitoring, ingestion failure handling | `continuous/quality` (schema, rows, missing, negatives, duplicate keys) vs a baseline; failures logged, previous vintage kept; upstream checks never raise | done |
| Model drift detection | `continuous/drift`: CUSUM on PIT-standardized errors + binomial coverage tests (capability, adoption) | done |
| Scheduling | `python -m hctm update`; weekly GitHub Actions workflow (report artifact only; no automatic pin moves or commits) | done |

Retroactive v2 vintage: built from v2 outputs still in `reports/` (code fea19d1); its input fingerprints are marked
unknown, so attribution for v2 -> v3 is limited to code and method changes.
