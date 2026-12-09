# Phase 13: continuous intelligence

Draft PR into `v2-dev` (builds on `phase12-recommendations`).

## What
- Update schedule for 18 sources with publisher frequencies, pins and access type; due/overdue status.
- Upstream checks for pinned GitHub sources (never moved automatically).
- Data-quality monitoring of processed tables against a baseline; failures keep the previous vintage.
- Meaningful-change detection (robust z, revisions), validated by replaying EP, BDS and BFS history.
- Immutable forecast vintages with input, parameter and code fingerprints; revision reports with attribution.
- Drift monitoring (CUSUM on standardized errors, coverage tests) for capability and adoption forecasts.
- `python -m hctm update`; weekly GitHub Actions workflow that uploads the report.

## Key results
- Replay: 6 of 7 flags fall in the 2008-10 recession or 2020-21 pandemic.
- v2 -> v3 revision: jobs vs reference -2.4M -> -8.9M, unemployment 7.2% -> 10.1% (meaningful; method changes).
- Capability ensemble stays calibrated (85% coverage of 80% intervals) but raised 2 drift alarms in 2025-26 as new
  models beat the forecast - flagged for re-fit.

## Tests
`python -m pytest -q`: 178 passed.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01JwqP647QGpFuBhMm6AANWH
