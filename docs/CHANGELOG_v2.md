# v2 changelog

## Phase 1 corrections (integrity)
| Audit | Change | Files |
|---|---|---|
| C1 | Mis-dated anchor removed; same-suite external measurement (Mythos Preview, 2026-04-07, with CI) added to the trend fit | clock_parameters.yaml, forecast/metr.py, forecast/step3.py |
| C2 | Level and doubling from one suite (TH1.1); combined-suite estimate reported for comparison only | forecast/step3.py |
| C3 | All probabilities per scenario; mixture row labelled `mixture_assumed_weights` | forecast/clocks.py, step3/step4 reports, app |
| C4 | Backtests refit earlier technologies on data available at the forecast date; unreached targets kept as censored | backtest.py |
| H2 | Duplicate series excluded (`scope: duplicate`) | technology_map.yaml, analysis/adoption.py |
| M3 | Start-level uncertainty = residual scatter of models around the trend | forecast/step3.py, clocks.py |
| M5 | One time axis (`timeaxis.py`); observation dates read from data | timeaxis.py, step3/4/5 |
| M6 | Job components are means of joint draws (they add up) + 80% range of net | labor/step4.py |
| M7 | Milestones right-censored; P(reached by year) 2027–2035; gap computed only where both milestones are reached | forecast/clocks.py, step3.py |
| M9 | Remote sources pinned to commit SHAs | sources.yaml |
| M10 | Gini baseline uses FUND_RETURN | society/step5.py |
| L1 | Cached files verified against recorded SHA-256 | ingest/fetch.py |

## Phase 2 (forecasting corrections)
See reports/phase2/report.md. New modules: forecast/growth.py, forecast/capability.py, analysis/hier_adoption.py,
analysis/adoption_eval.py, validation/metrics.py, phase2.py.

## Open (later phases)
C5, H1 (partly addressed by the hierarchical model), H3, H4–H10, M1, M2, M4, M8, M9 (re-verification), L2–L4.

## Phase 3 update: BEA Use and Make tables
- `hctm manual` recognizes the BEA Use (xlsx/csv) and Make (csv) summary tables.
- Sector labor shares (compensation / gross output) and final demand by industry are now observed (BEA 2025);
  the assumed 0.2-0.4 labor share is only a fallback. Base 2030 net jobs: -2.4M (80% -4.1 to -0.8).

## Phase 4: stock-flow consistent economy (fixes C5)
- `src/hctm/economy/sfc.py`: households by pay fifth, firms, government, citizen fund, rest of world; every flow has
  a payer and a receiver; flow and stock identities asserted every year (max error ~1e-9 of GDP).
- Calibrated to BEA 2025 (GDP $30.9T, shares of compensation, surplus, taxes, consumption, investment, government).
- No-AI run solves government spending so employment follows the BLS projection; AI runs keep that path.
- Policies funded inside the model (levy on profits above the 2025 share); the citizen fund pays only what it earns.
- `hctm phase4`; report in `reports/phase4/`; tests in `tests/test_phase4.py`.

## Phase 5: causal evidence, sensitivity, model checks
- `causal/did.py`: weighted two-way fixed-effects event study on OEWS 2019-2025 (occupation and major-group x year
  effects), cluster bootstrap, permutation test, pre-trend Wald test, optional exposure-specific pre-trend.
- `sensitivity/sobol.py`: Saltelli/Jansen first-order and total indices with bootstrap CIs (validated on Ishigami).
- `labor_v2.model.simulate_draw(..., fixed=...)` and deterministic adoption quantiles for Sobol runs.
- Posterior predictive check and 2-point holdout for the adoption fit.
- `hctm phase5 [--part did|sobol|ppc|report]`; report in `reports/phase5/`.

## Phase 6: civilization modules and a day in 2030
- `data/catalog/civilization_parameters.yaml`: observed inputs with sources (ATUS 2025, Pew 2024-26, CMS NHE 2024,
  Census, LBNL 2024/2025) and labeled assumptions (class O/L/X).
- `civilization/modules.py`: social adaptation (AI use by age and access), time use, education (jobs by typical
  entry education), health (aging demand, prices, staffing), electricity (data centers), wealth distribution.
- `civilization/phase6.py`: eight fictional composite households; 24-hour days for 2025 and 2030; narratives built
  only from the saved structured output, each sentence tagged [data]/[model]/[assumption]/[illustrative].
- `ingest/manual.py`: Employment Projections table now keeps typical entry education.
- `economy/sfc.py`: also stores household financial assets and dividends per year.
- `hctm phase6`; report in `reports/phase6/`; tests in `tests/test_phase6.py`.

## Phase 7: historical validation and final deliverables
- `validation/phase7.py`: rolling-origin backtests across the brief's families (electrification, agricultural
  mechanization via Census tractor data, industrial robotics via IFR robot density, computers, internet,
  smartphones); MAE, MASE, CRPS, 80% coverage, Brier; leakage check; leave-one-family-out summary; accounting
  invariants on saved and randomized runs; seed stability (audit L3); model promotion decisions.
- `data/snapshots/historical_supplement.csv`: tractor and robot-density series with sources.
- Dashboard: new tabs "v2 jobs & economy" and "v2 day in 2030".
- Docs: `MODEL.md` (equations), `V1_VS_V2.md`, `LIMITATIONS.md` (audit status, open questions); registry extended.
