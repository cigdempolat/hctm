# Phase 10: emerging industry and business opportunity engine

Draft PR into `v2-dev` (builds on `phase9-emerging-occupations`).

## What
- 176-industry panel from BLS Employment Projections (output 1997-2025, projections to 2035, jobs).
- HCTM AI deltas by sector for 2030 from the multi-sector SFC model: 3 scenarios x 2 mechanisms x 20 draws.
- Scarcity/bottleneck model: measured for energy, infrastructure, compute and five labor groups; trend indicators
  for attention and distribution; trust, land and regulation marked unvalidated.
- Opportunity explorer separating market attractiveness from sector profitability/competition proxies; 12
  opportunity cards; no revenue or margin forecasts.
- Backtest of growth signals (2015 -> 2015-25).
- Fix: `data/catalog/human_needs.yaml` had a YAML syntax error from Phase 9b; added a parse test for all catalogs.

## Key results
- Electric power is the one measured bottleneck: BLS's own projection already exceeds its best decades since
  1997; the AI delta raises the pressure to 1.5-1.7.
- Every sector except real estate grows in most AI draws in real output terms (lower prices + AI investment);
  construction, manufacturing and information are pulled most.
- Long-run growth predicts which industries grow next better than recent momentum (Spearman 0.50 vs 0.31), but
  errors stay large: the explorer gives rankings, not forecasts.

## Tests
`python -m pytest -q`: 161 passed. Run: `python -m hctm phase10`.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01JwqP647QGpFuBhMm6AANWH
