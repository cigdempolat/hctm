# v1 versus v2

v1 is preserved at tag `v1.0` and in `reports/v1_baseline/`. v2 lives on branch `v2-dev`.

| Area | v1 | v2 | Why it changed |
|---|---|---|---|
| AI capability start | anchor misdated (C1) | 67 h at Dec 2026, same-suite measurements | audit C1, C2 |
| Capability forecast | single exponential: CRPS 0.88, 32% coverage | 5-model ensemble: CRPS 0.48, 85% coverage; P(work-month task) 59% by end-2027, 71% by 2030 | measured gain (Phase 2) |
| Probabilities | unconditional, invented scenario weights | per scenario, or from the data-weighted ensemble | audit C3 |
| Backtests | used future information | strict as-of-origin, leakage check = 0; honest 37% coverage for v1 crossing model | audit C4 |
| New-tech diffusion prior | speed trend, D ≈ 9.8 y | hierarchical Bayes, D 12.2 y (90% 4.5–36.7), calibrated in leave-one-family-out | calibration gain |
| Labor data | OEWS 2021, exposure = time saved | OEWS 2025, O*NET 2025 task weights, five separate stages, robot channel, BLS no-AI baseline, BEA supply chains | audit H4–H8 |
| Jobs 2030 (base, net) | −3.7M vs static 2021 jobs | −2.4M (80%: −4.1 to −0.8) vs the BLS projection | new baseline, demand, new work |
| Economy | agent model with money leaks | stock-flow consistent; identities hold to ~1e-9 of GDP; base 2030: real GDP +0.2%, jobs −3.1%, unemployment 7.2% (4.2% without AI) | audit C5 |
| Who gains (base, 2030) | bottom fifth −0.4%, top +1.2% (income fifths) | lowest-paid fifth +1.0%, highest-paid −0.25% (pay fifths) with demand feedback | feedback and price channels |
| Early evidence | none | event study: 0% to −4.3% per sd of exposure by 2025, depending on pre-trend assumption | Phase 5 |
| Sensitivity | none | Sobol: new work created, capability timing and demand elasticity dominate | Phase 5 |
| Daily life | narrative only | calibrated modules (ATUS, Pew, CMS, Census, LBNL) and 8 household days, narratives tagged by evidence type | Phase 6 |
| Validation | one leaky backtest | 6 historical families, naive and statistical baselines, LOFO, invariants, seed stability | Phase 7 |

Promotion decisions are in `reports/phase7/promotion_decisions.csv`. In short: the capability ensemble and the
hierarchical diffusion prior were promoted on measured gains; the hierarchical model was **not** promoted for
5–10-year share forecasts (simple trend models do better); the labor and economy models were promoted for
correctness and documented explanatory value, since no long history exists to backtest them.
