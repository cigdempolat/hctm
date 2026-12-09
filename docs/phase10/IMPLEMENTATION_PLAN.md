# Phase 10 implementation plan: emerging industry and business opportunity engine

Brief (V3, Phase 10): model new industry formation independently of job destruction; scarcity/bottleneck model over
intelligence, energy, physical labor, attention, trust, infrastructure, land, regulation and distribution; market
growth, saturation, capital, operating costs, labor, regulation and scenario sensitivity; separate market
attractiveness from business profitability; no unsupported revenue or margin estimates; explorer and reports.

| Item | Implementation | Data | Status |
|---|---|---|---|
| Industry panel | `opportunities/data.py`: 176 EP industries, real/nominal output 1997-2025, BLS 2025-35 projections, jobs | BLS EP (on hand) | done |
| Scenario deltas | `opportunities/scenarios.py`: msfc 3 scenarios x 2 mechanisms x draws, sector real output vs no-AI | Phase 8 model | done |
| Bottlenecks | `opportunities/bottleneck.py`: pressure = required / sustained growth (energy, infrastructure, compute, 5 labor groups); attention, distribution trends | EP, OEWS 2019-25, ATUS, BFS, BDS | done; trust, land, regulation unvalidated |
| Explorer | `opportunities/explorer.py`: attractiveness rank composite vs sector profitability proxies, profiles | BEA 2025, BDS 2019-23 | done |
| Backtest | `opportunities/backtest.py`: 2015 growth signals vs realized 2015-25 | EP history | done |
| Cards + report | `opportunities/run.py`, `reports/phase10/` | saved outputs | done |
| Acceptance | identities inherited from msfc (asserted); tests `tests/test_phase10.py`; no revenue/margin forecasts | | met |

Still needed for a fuller engine: BEA fixed assets by industry (capital requirements), Mercatus RegData
(regulation), FHFA land prices, FTC Consumer Sentinel (trust), BEA GDP-by-industry history (Acemoglu–Restrepo
decomposition to estimate reinstatement rho), Census-SOC occupation crosswalk.
Command: `python -m hctm phase10 [--draws N]`.
