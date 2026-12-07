# Phase 8 validation log

Each entry: date, step, what was run, result, decision. Negative results stay in this log.

## 2026-12-07 — Stage 0 baseline
- Baseline commit: fea19d1 (branch v2-dev = phase8-scientific-corrections at start).
- Environment: Python 3.10.12; numpy 2.2.6, pandas 2.3.3, scipy 1.15.3, pymc 5.25.1, arviz 0.23.4,
  duckdb 1.5.6, matplotlib 3.10.9, streamlit 1.65.0, altair 6.2.2, pytest 9.2.0, PyYAML 6.0.4, openpyxl 3.1.5
  (owner's machine). Cloud build copy: Python 3.13.18, same pins via pyproject.
- Tests: 88 passed (owner's machine and cloud copy).
- Reproduction of v2 outputs from a clean clone: Phase 3 aggregate.csv max relative difference 1.3e-15;
  Phase 4 results.csv 1.1e-7 (floating-point order effects). Reproduced.
- Not re-run at Stage 0 (time): Phase 2 PyMC fits, Phase 5 full Sobol/bootstraps, Phase 7 hierarchical refits.
  Their saved outputs are the baseline.
- Push/PR: the build sandbox cannot push (GitHub write blocked); owner pushes from own terminal.

## 2026-12-07 — 8.7 accounting corrections
- Added `hctm/units.py` (jobs, workers, hours, FTE, labor force; CES 34.2 h/week, CPS 5.4% multiple jobholders).
- Added `economy/sfc3.py` (v2 `sfc.py` untouched). Findings in v2, now corrected in sfc3:
  1. Labor force and unemployment mixed jobs and persons (LF built from job counts). Now persons.
  2. Shorter week used 1 − share × S × (1 − ρ) for every pay fifth: it mixed the new-work share into hours and
     ignored differences between fifths. Now h_q = 1 − share × S_q. The same formula is in v2 Phase 6
     (`civilization/phase6.py`); to be replaced when Phase 6 is regenerated on v3.
  3. Excess labor demand was clipped silently; now reported as `shortage`.
  4. Solver could stop after 60 iterations without reporting; now iterations and residual are stored and asserted.
- Tests: 17 new (unit conversions; baseline unemployment = u0 in persons; 12 random-parameter property runs for
  non-negativity, bounds, FTE identity, unemployed ≤ labor force, convergence, flow/stock identities; shorter
  week by fifth; documented v2 formula). Full suite: 105 passed.

## 2026-12-07 — 8.2 economic counterfactuals
- `labor_v3/counterfactuals.py`, `data/catalog/counterfactuals.yaml` (BLS technology assumptions with sources).
- Finding: the BLS 2025–35 projection is not a no-AI world. It assumes technology "in line with historical
  patterns", full employment in 2035, and includes AI judgments for some occupations (MLR Feb 2025 names
  reductions for claims adjusters, auto-damage appraisers, credit analysts, paralegals, lawyers; sizes not
  published). R2 neutralizes only those five (assumption-based).
- AI effect (Phase 3 model, base 2030) against five references: −2.34M to −2.42M. The effect hardly depends on
  the reference because the model applies AI multiplicatively to each occupation's reference path.
- Baseline uncertainty is far larger than this at occupation level: employment-weighted range across references
  is about 22 percentage points of 2025 employment by 2030 (median occupation 21 pp). Trend references use OEWS
  2019–25 including the rebuilt 2021–25 totals and pandemic years, so they are noisy; reported as uncertainty,
  not as better forecasts.
- Aggregate reference uncertainty: if BLS repeats its past total-employment growth errors (projected − actual
  CAGR from +1.26 to −0.2 pp, 2002–22 evaluations), 2030 total jobs move by several million (see
  aggregate_reference_band.csv). BLS has overprojected total growth in four of five evaluated decades.
- Negative result kept: R2 (removing named BLS AI adjustments) changes the AI effect by < 0.01M.

## 2026-12-07 — 8.9 historical selection bias
- `analysis/selection_bias.py`: 33 household series classified: 21 reached 50%, 4 right-censored (Amazon Prime,
  e-book readers, podcasting, water heaters), 1 stalled below 50% (freezers, peak 42%), 7 left-truncated
  (first observation > 15%, cannot be timed).
- Time from 10% to 50% of households: survivors-only median 14.8 years; Kaplan–Meier 16.3; censored Weibull 19.2.
- Speed trend: for a technology starting in 2027, survivors-only regression gives 5.1 years, the censoring-aware
  Weibull AFT 7.5 years (+47%). Ignoring censoring makes recent technologies look faster.
- Limitation (not fixable with this data): technologies that never reached 10% are absent from the dataset, so
  real failure rates are higher than the 4.5% stalled incidence measured here.
- Decision: the v2 gen-AI diffusion prior (ceiling-relative D) is not directly comparable (this analysis uses
  absolute shares). It stays; the censoring-aware absolute-share prior is added as a structural alternative in 8.10.

## 2026-12-07 — 8.4 forecast calibration
- `validation/calibration.py`; 5 models x 2 horizons x origins 1960–2013, calibration sets hold only forecasts
  whose target year is ≤ the test origin (nested; test checks it).
- Raw 80% intervals under-cover: 49–72%. Pooled split conformal brings coverage to 78–93% and improves the
  interval score in 9 of 10 model-horizon pairs. CRPS improves for linear_5y and hierarchical (10 y) but
  slightly worsens for v1_bayes; MAE unchanged (point forecasts not altered).
- Family-aware (Mondrian) conformal beats pooled in only 4 of 10 pairs: families are too small. Not promoted.
- Residual bootstrap: better CRPS for last_value but under-covers (60–63%); not promoted.
- Best by interval score: 5 y linear_5y + conformal (coverage 84%, CRPS 4.04); 10 y linear_5y + scaled conformal
  (87%, CRPS 5.78).
- Decision: promote pooled, horizon-specific split conformal as the interval layer for adoption forecasts.

## 2026-12-07 — 8.8 causal evidence
- `causal/did.py` gains controls (time-invariant occupation covariates × year) and a reference-year argument;
  `causal/robustness.py` adds placebo reference years and relative-magnitude bounds (Rambachan–Roth style).
- 675 occupations, OEWS 2019–2025, 120 occupation-cluster bootstrap draws.
- Main specification (major group × year) with industry-mix and/or 2019 wage-level controls: 2025 effect
  −0.1% to −0.8% per sd of exposure; every 95% interval includes zero. Adding the wage-level control removes the
  pre-trend violation (p = 0.19).
- Exposure-specific pre-trend specification: −4.3% (interval −7.6 to +0.1, now includes zero with 120 draws) and
  −5.5% with controls (−8.5 to −0.8). Breakdown M = 0.39: the effect is no longer identified if the post-2022
  trend violation may change by 39% of the largest pre-period change per year.
- Placebo ("ChatGPT in 2020", sample 2019–22): exposed occupations show a +3.0% "effect" by 2022 (interval
  1.3 to 5.5; +2.6% with controls). A spurious pre-ChatGPT "effect" of the same size as the claimed post effect
  means differential trends of exposed occupations are large in normal times.
- Conclusion (negative result, kept): no robust causal evidence that AI exposure changed US occupational
  employment through May 2025. Reports must call these correlations.
