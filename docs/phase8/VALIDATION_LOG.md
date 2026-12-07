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

## 2026-12-07 — 8.1 independent economic activity formation (partial equilibrium)
- `labor_v3/activity.py`, `data/catalog/activity_parameters.yaml`. New work now comes from (1) AI investment above
  the Oct 2024 rate (Census data-center construction anchor $105.2B SAAR Oct 2026; equipment, software and
  domestic shares assumed), (2) net new demand for AI-enabled products (speculative hypothesis, 0–1% of GDP by
  2030), (3) price-driven expansion of existing industries (Phase 3 layer). Jobs via observed sector labor
  intensity (OEWS jobs / BEA gross output) and the BEA Leontief matrix; occupations via sector staffing.
  Displaced workers taking these jobs are transfers (flows). Self-employment is a status split, not extra jobs.
- 2030 (mean, millions): new-activity jobs base 1.2 (investment 0.7 + products 0.5), slow 0.3, fast 3.0;
  v2's ρ × displaced gave 3.4 (base), 4.0 (slow), 2.8 (fast).
- Net vs BLS reference: v3 base −5.1 (80%: −8.3 to −2.4), slow −4.9, fast −4.7; v2 base −2.6, slow −1.1, fast −4.5.
- Finding: v2's new work was largest where AI was slowest (ρ is highest in the slow scenario), which has no
  economic mechanism. In v3, new work follows investment and demand, so slow AI means less new work too.
- Caveat: partial equilibrium. Income recycling (lower prices and profits spent across the economy) is not here;
  it is added in the multi-sector stock-flow model (8.3). Not promoted until 8.3 is done.

## 2026-12-07 — data received; 8.5 / 8.6 task-capability framework
- New downloads identified by content: O*NET 31.0 database (job zones, work context, emerging tasks, occupation
  data), BLS AI exposure categories for 2025–35 (BLS labels them "SI (also known as AI)"), Census BDS by sector,
  Census BFS county annual applications (summed to national: 5.67M applications in 2025).
- `labor_v3/task_capability.py`; versioned table `data/catalog/task_capability/v2026.12.csv.gz` (18,838 tasks)
  with CHANGELOG; `apply_evidence` refuses updates without a source and date.
- Stages separated: exposure (Eloundou), feasibility = P(reliable horizon ≥ required task horizon) with required
  horizon by job zone and required reliability by O*NET consequence of error, reliability ratio from Phase 2
  (median h80/h50 = 0.19), supervision (20% review), regulatory delay (2–5 years) for a regulated-occupation proxy
  (30% of task time), adoption, productivity. Cost/integration gate not identifiable (two cost points) → unvalidated.
- Results (2030, AI hours saved, employment-weighted): v3 base 4.9% (80%: 2.7–8.8) vs v2 5.5% (3.5–9.3);
  slow 4.6 vs 5.2; fast 5.4 vs 6.2. Task gating mostly lowers low-exposure, high-stakes and regulated work.
- External check against BLS exposure categories: both versions rank occupations consistently with BLS
  (Spearman 0.87 v2, 0.87 v3; both monotone across Low→Very high). No measurable gain in agreement.
- Decision: v3 task framework promoted for documented explanatory value (which tasks are blocked by
  reliability, complexity or regulation; traceable updates), not for accuracy. Job-zone task lengths, the
  reliability mapping and the regulation proxy are assumptions to be replaced by evidence when available.

## 2026-12-07 — 8.1 business formation (now with data)
- Census BDS 2023 by sector: share of gross job creation that comes from newly born establishments, applied to
  the sector mix of new-activity jobs: 26% of new-activity jobs would sit in new establishments (status split of
  the same jobs, not extra jobs).
- Census BFS: business applications 3.5M (2019) → 5.7M (2025). The rise began in 2020, before generative AI, so
  it is reported as context, not attributed to AI.

## 2026-12-07 — 8.3 multi-sector stock-flow economy
- `economy/msfc.py`, `economy/mcalib.py`: 20 sectors (BEA 2025 total requirements, compensation, taxes, final
  demand by component via the Make table), 771 occupations (OEWS 2025 sector staffing), 5 pay fifths; prices by
  cost push with partial pass-through; CES household demand across sectors; AI investment from 8.1 as extra
  investment demand; task-level AI saving from 8.5 plus robots; no ρ.
- Checks: 2025 baseline reproduces BEA government purchases ($5.355T) and output, prices = 1, unemployment 4.2%;
  every run: sector value added = GDP, Σ net lending = 0, claims = liabilities (max error 5.5e-10 of GDP),
  Σ sector jobs = Σ occupation jobs, convergence ≤ 64 iterations; splitting a sector into two identical halves
  gives the same results (aggregation invariance test).
- 2030, status quo, vs no-AI (40 draws): jobs base −7.4M (80%: −12.8 to −3.7), slow −7.2M, fast −6.9M;
  unemployment base 9.1% (no-AI 4.2%); real GDP +1.7% base; real disposable income up in every pay fifth
  (lowest +2.7%, highest +1.1%) because prices fall ~3–5% and transfers are fixed in dollars.
- AI investment matters: without it, base jobs −9.0M and unemployment 10.1%.
- Compared with v2 Phase 4 (base −3.1% jobs ≈ −4.4M, unemployment 7.2%): v3 job losses are larger because the
  assumed reinstatement ρ × displaced is gone; demand recycling through lower prices recovers only part.
- Policies (base): corrected shorter week −1.3M jobs and 5.0% unemployment; profit-funded UBI −5.1M and 7.5%;
  citizen fund worst by 2030 (−8.2M), as its payouts start small.
- Decision: promoted for correctness (sector accounting, no unmotivated reinstatement). The larger job loss is a
  consequence of removing ρ, not a new empirical finding; 8.10 tests reinstatement as an alternative mechanism.

## 2026-12-07 — 8.10 structural uncertainty
- `sensitivity/structural.py`; multi-sector model gains an optional reinstatement mechanism (hypothesis).
- Alternative mechanisms, base, 2030, 60 draws (jobs vs no-AI): demand-only (v3 default) −6.3M; with
  within-occupation reinstatement ρ 0.3–0.8 +0.7M (80%: −2.1 to +3.6); slower diffusion (×1.47 from 8.9,
  anchored at the last survey) −5.8M; pass-through 0.5 −7.4M vs 1.0 −5.2M; demand elasticity 0.3 −6.6M vs 1.5 −5.9M.
- Correlated sampling (Gaussian copula: capability ~ AI investment 0.5, ~ adoption 0.3, ~ time saved 0.3;
  pass-through ~ elasticity −0.2) shifts the mean from −6.7M to −7.4M; the 80% band is about as wide.
- Sobol over 14 inputs incl. structural switches (768 runs): total-effect share of variance in 2030 jobs —
  reinstatement 0.47 (95% CI 0.32–0.73), capability timing 0.18, AI investment growth 0.11, pass-through 0.04;
  adoption speed, demand elasticity, wage response near zero. For the lowest-paid fifth's income: capability
  timing 0.72, pass-through 0.20.
- Finding: whether AI creates new tasks inside existing jobs is the single largest uncertainty about 2030
  employment, larger than how fast AI improves. It is not identified by current data (8.8 found no robust
  employment effect yet). Kept as an explicit alternative, not a default.

## 2026-12-07 — 8.11 adversarial validation, and a correction to 8.3
- 17 stress cases on the full v3 chain (zero AI, AI doing 80% of hours by 2030, demand collapse, no robots,
  3x robots, demand elasticity 0.05 and 3.0, equal vs concentrated ownership, five policies under extreme AI,
  transfers fixed vs indexed). All pass the identities, bounds and convergence checks; all 9 expected-sign checks
  hold (zero AI gives exactly zero effect; more automation, demand collapse and more robots raise unemployment;
  higher elasticity keeps more jobs; equal ownership helps the lowest fifth more; shorter week keeps more jobs).
- Finding (negative, kept): under extreme AI the v2 assumption of social transfers fixed in dollars gave the
  lowest fifth +24% real income at 78% unemployment — a price-level windfall, not a welfare gain. Social
  Security COLAs follow the CPI-W by law, and the model has no background inflation, so transfers are now indexed
  to consumer prices by default (`index_transfers=True`); fixed dollars kept as the v2 alternative.
- 8.3 numbers re-run with indexed transfers (supersede the entry above): base status quo jobs −9.0M
  (80%: −14.6 to −4.5), unemployment 10.1%, real GDP +0.7%, lowest-fifth real income +0.7%, highest +0.1%;
  slow −8.6M, fast −8.6M. Shorter week −2.9M (6.1%); profit-funded UBI −6.6M (8.5%).
- 8.10 re-run: reinstatement remains the largest driver of 2030 jobs (total-effect share 0.41), then capability
  timing 0.25 and AI investment 0.10.
