# Phase 10 validation log

## 2026-12-08 — first version
- Scenario deltas: msfc re-run, 3 scenarios x 2 mechanisms x 20 draws; identities asserted inside msfc.
- Bottlenecks (pressure = required / 90th-pct sustained 10-yr growth): electric power 1.48-1.66
  (BLS already projects growth above its best decades; the AI delta adds to it); construction
  0.62-0.97; compute 0.41-0.52; labor groups all < 1 (BLS projects slower growth than 2019-25).
- Trust, land, regulation: unvalidated (no data).
- Growth backtest (2015 -> 2015-25, 168 market industries at most): Spearman long-run 1997-2015
  0.50, momentum 2005-15 0.42, 2010-15 0.31;
  MAE shrunk-momentum 2.15 pp vs mean baseline 2.37 pp.
  Decision: long-run growth added to the attractiveness composite (best validated signal); short momentum not used.
  BLS projections themselves cannot be backtested here (no 2015 projection vintage) - listed as a gap.
- Explorer: profiles {'less attractive, higher-margin': 49, 'attractive, higher-margin, lower-churn': 36, 'less attractive, lower-margin': 35, 'attractive, mixed profitability': 25, 'attractive but crowded': 23}.
- Known limits: sector-level deltas and profitability proxies are shared by all industries in a sector; BLS
  projections embed BLS AI assumptions (possible double count with the HCTM delta); revised (not real-time) history.
