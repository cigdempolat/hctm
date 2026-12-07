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
