# HCTM v1 Methodology Audit (Phase 1)

**Scope:** every source file in `src/hctm/` (2,589 lines), the data catalogs in `data/catalog/`, the snapshot in `data/snapshots/`, the reports in `reports/`, and `tests/`.
**Baseline:** commit `0869cab`, tagged `v1.0`. All 34 existing tests pass before any change. Work continues on branch `v2-dev`.
**Status:** audit only. No model code has changed. The fixes below are proposals, waiting for approval before the major rebuild.

## Evidence classes used in this audit

| Code | Class | Meaning |
|---|---|---|
| **O** | Observed data | A measured value from a primary source |
| **E** | Estimated | Fitted by this project from observed data |
| **L** | Literature prior | A published estimate used as an input |
| **X** | Expert assumption | Chosen by us; no source |
| **S** | Scenario assumption | Deliberately varied to define a scenario |

v1 does not label these classes anywhere, and Section 4 shows that many reported numbers rest on **X** and **S** inputs.

## Severity scale

- **Critical**: a result is wrong or invalid as stated.
- **High**: a material bias, or uncertainty that isn't accounted for.
- **Medium**: weakens credibility or reproducibility.
- **Low**: hygiene.

---

## 1. Critical findings

### C1. The AI capability clock starts from the wrong date (it understates the starting level by about 2 doublings)
- **Where:** `data/catalog/clock_parameters.yaml:12-16` and `src/hctm/forecast/step3.py:59`.
- **Evidence:**
  - The starting point ("anchor") is Claude Mythos Preview (early) at 17 h, dated `year: 2026.89` (November 2026), from a secondary source (cryptobriefing).
  - METR evaluated that snapshot in March 2026, and METR's data file dates it to 7 April 2026, about year 2026.27.
  - The code extrapolates from the anchor date to December 2026 at the published doubling time. With the correct date that's about 2.2 doublings; v1 used about 0.1. So v1's starting level is about 4.5× too low.
  - The 17 h value also sits at the top edge of what METR's task suite can measure. METR reports a 95% CI of 8.5–55 h and warns that results above 16 h are unreliable.
- **Impact:** every intelligence milestone date and the "8-year gap between capability and use" are biased. The effect on dates is partly offset by the fast doubling.
- **Fix:**
  - Read the anchor from METR's primary data file, not a news article.
  - Treat it as a censored observation (≥16 h) carrying its CI, or anchor on the last measurement inside the reliable range.
  - Record the source and the anchor date in the parameter registry.
- **Validation:** unit test that the anchor date matches METR's file, and recompute the milestones.

### C2. Three different measuring scales are mixed in one clock
- **Where:** `forecast/step3.py:52-60` and `forecast/metr.py`.
- **Evidence:** the clock combines (a) our reproduction of the older TH1.1 suite, doubling every 3.4 months; (b) the starting level, measured on TH1.1 at its ceiling; and (c) METR's doubling time for the combined TH1.1 + TH2 suite (3.61 months). TH2 is a harder suite and gives different absolute horizons.
- **Fix:** pick one suite for both the level and the trend, or model the two suites jointly with a suite offset.

### C3. Unconditional probabilities rest on invented scenario weights
- **Where:** `forecast/clocks.py:19` (`DEFAULT_WEIGHTS = 25/50/25`), `clocks.py:166`, `step3.py:94,238`, and README statements such as "95% chance" and "net −3.8M".
- **Evidence:** the 25/50/25 weights are an assumption (X). The "95% chance of month-long tasks by 2030" is a mixture of 79% (slow), 100% (base) and 100% (fast). Change the weights and the headline number changes.
- **Fix:**
  - Report probabilities **conditional on each scenario**.
  - Report a mixture only if the weights are estimated (for example, from historical forecast skill) and labelled as such.

### C4. The backtests use information from after the forecast date
- **Where:** `src/hctm/backtest.py:69, 75, 81, 85, 103, 178, 189`.
- **Evidence:**
  - (a) `reliable(fits)` fits every technology on its **full** history, including years after the forecast date. The "earlier technologies" used to build the prior therefore carry future information. This affects their diffusion time, their ceiling and the fit-quality filter.
  - (b) `k_floor` (line 85) is the 20th percentile of the full-history ceilings of earlier technologies.
  - (c) Line 75 keeps a target technology only if it eventually reached 75% (`sh.max() < 75`), so its eventual success decides whether it gets tested.
- **Impact:** the backtest overstates how well the model would have done at the time. The bias is mainly in coverage and in which technologies were selected.
- **Fix:** truncate every earlier technology at the forecast year and refit it; choose targets only by what was known at that time; add a leakage test that fails if any input is dated after the forecast date.

### C5. The household/business model leaks money and is not stock-flow consistent
- **Where:** `src/hctm/society/model.py`.
- **Evidence:**
  - **Line 200:** the retraining tax (`profit_gain *= 0.9`) removes 10% of profits, but the money goes nowhere. There's no spending on training and no budget for it.
  - **Lines 202–205:** the citizen fund pays a dividend of `FUND_RETURN × fund` with nothing funding it. No one owes the return, so it creates money from nothing.
  - **Line 209:** the shelter price adds the consumer price gain to an income-growth term. That formula is made up and double counts the consumer gain.
  - **Line 205:** profits flow out in proportion to 2026 wealth, and wealth is never updated as a stock.
  - There is no government budget, saving, investment or debt, and no checks that the accounts balance.
- **Fix:** a model where every flow has a source and a destination (Phase 4), with tests that the accounting identities hold every period.

---

## 2. High findings

### H1. The diffusion trend only learns from technologies that succeeded
- **Where:** `analysis/adoption.py:124-128` (`reliable()`).
- **Evidence:**
  - Only household technologies with fit quality r² ≥ 0.9 and a takeoff year near the observed data are kept: 24 of 44.
  - Dropped: Automobile, Landline, Vacuum, Running water, Washer, VCR, Television, Podcasting, e-readers and others.
  - Technologies that never spread aren't in the dataset at all.
- **Impact:** the "13.5% faster per decade" trend is learned from successful, smoothly S-shaped curves. The projected AI diffusion time is likely too fast and too confident.
- **Fix:**
  - Sensitivity analysis over the filter settings.
  - Include partial curves as censored observations.
  - Document how the sample was chosen.
  - Use leave-one-technology-family-out validation.

### H2. Duplicate series are counted as independent technologies
- **Where:** `data/catalog/technology_map.yaml` and `adoption.py:fit_all`.
- **Evidence:** Refrigerator and Household refrigerator, Computer and Microcomputer, and Washer and Washing machine are near-duplicates. Two pairs are in the reliable set.
  - **Re-run without them:** n goes from 24 to 22, the trend from −13.5% to **−14.5%** per decade, and the AI projection from 9.8 to **9.0 years** (90% PI 4.8–16.7).
  - The bootstrap also resamples individual technologies, ignoring that technologies in the same family are correlated.
- **Fix:** remove or merge duplicates; resample by technology family; use a hierarchical model with family-level effects.

### H3. Uncertainty is lost between steps
- **Where:**
  - `society/step5.py:34`: Step 5 uses **median** AI-saving paths for each scenario.
  - `labor/step4.py` `_inputs`: Step 4 takes only Step 3's **median** work-week year.
  - `forecast/step3.py:72-77`: Step 3 takes Step 2's point projection and interval as a fixed prior.
- **Impact:** downstream ranges, especially Step 5's income and policy ranges, are too narrow.
- **Fix:** pass joint draws through the whole pipeline, or nest the Monte Carlo runs.

### H4. The labor inputs are outdated
- **Where:** `labor/tasks.py` (`EXPOSURE_COL="gpt4_exposure"`) and `sources.yaml:121-134`.
- **Evidence:** exposure labels were made by GPT-4 in 2023, and employment and wages are from BLS OEWS May 2021. Both predate agentic AI and the post-2022 labor market.
- **Fix:** update to the newest OEWS release; add exposure measures backed by benchmark evidence (a version history, plus a human-label comparison using `human_exposure_agg`, which is already in the file).

### H5. Task weights ignore how long and how often tasks are done
- **Where:** `labor/tasks.py:29` (Core = 2, Supplemental = 1).
- **Fix:** use O*NET's task frequency and importance ratings (these need downloading), and estimate time shares from them.

### H6. Exposure is treated as realized time saved
- **Where:** `labor/tasks.py:52`.
- **Evidence:** every exposed task (E1 or E2) is assumed to save at least 50% of its time. But "E1" means time could be cut by 50% or more at equal quality. It says nothing about realized savings, and nothing about E2 tasks, which need extra tools to be exposed at all.
- **Fix:** separate five quantities: exposure → feasibility → adoption → productivity → displacement. Give each its own parameters and evidence.

### H7. Demand elasticities are uncited assumptions at the wrong level
- **Where:** `labor/employment.py:21-36` (by major occupation group), `employment.py:41-42` (labor share and pass-through ranges).
- **Evidence:** class X throughout. Demand is modelled for occupations rather than industries, and there are no links between industries.
- **Fix:** model production and demand by industry using BEA input-output tables (Phase 3/4), with elasticities taken from cited literature and their ranges.

### H8. There is no no-AI baseline
- **Where:** Step 4 and Step 5 reports.
- **Evidence:** all job and income changes are measured against static 2021 employment and 2026 incomes. There's no population growth, normal job churn or trend growth. "Net −3.8M jobs" is therefore not a forecast of jobs.
- **Fix:** an explicit baseline (BLS employment projections, demographics) and AI effects measured against it.

### H9. Steps 4 and 5 treat job gains inconsistently
- **Where:** `society/model.py:133` (`m = min(m, 1)`) versus Step 4, which counts demand-driven gains.
- **Fix:** one shared employment-response function across both steps; route demand-driven gains to hiring in Step 5.

### H10. Rehiring ignores how many jobs exist
- **Where:** `society/model.py:114`.
- **Evidence:** the chance of finding a new job is a fixed draw for each scenario. It doesn't depend on job openings, and it isn't linked to Step 4's "new work".
- **Fix:** a matching function linking openings (from the new-work and demand channels) to hires.

---

## 3. Medium findings

| ID | Where | Issue | Fix |
|---|---|---|---|
| M1 | `labor/step4.py:22-26`; `clock_parameters.yaml` drift ranges; `clocks.py:93,103`; `clock_parameters.yaml:41` | Scenario mechanics (task intensity, adoption speed-up after 2027, robot growth ±3 points, humanoid takeoff spread ±1.5 years, low/high around a single cited midpoint) are all X or S with no provenance | Label as S or X in the registry; run global sensitivity analysis |
| M2 | `forecast/clocks.py:75-77` | The cost clock builds its spread from the lower bound only (4.7×), ignoring the upper bound (75×). "Rate halves within 2 years" describes a single capability level after launch, but it's applied economy-wide | Use the full published range; distinguish frontier from fixed-capability cost; separate cost per successful task |
| M3 | `forecast/clocks.py:62` | Uncertainty in today's level (0.5 doublings) is arbitrary | Use METR's published CI for the starting level |
| M4 | `forecast/clocks.py:135-137` | Ceiling and midpoint ranges for the adoption curves are arbitrary; survey noise is fixed; only 9 data points | Fit the noise; check that the fitted model reproduces the observed data; test sensitivity to ceilings |
| M5 | `labor/step4.py:20,74,124` | "End-2030" means 2030.75 in Step 4 but 2030.92 in Step 3; T_OBS is hard-coded | One shared time module; read the observation date from the data |
| M6 | `labor/step4.py:145-146` | Each component is summarized by its own median, so displaced, gained, new work and net don't need to add up | Report all components from the same simulation draws |
| M7 | `forecast/step3.py:87` | Unreached milestones are set to 2035.5 when computing the gap | Treat them as censored (survival analysis); report the probability of being reached by each year |
| M8 | `analysis/jcurve.py` | The J-curve uses US data only, has no counterfactual, overlaps with depression, war and the 2008 crisis, and the series ends in 2015 | A proper event study with controls (Phase 5) or label as descriptive only (as now) |
| M9 | `data/snapshots/fred_genai_adoption.csv`; `society_parameters.yaml:10-11,24,27-28`; `sources.yaml:97,105,123,131` | (a) FRED values were copied by hand from a web page, with no checksum against the source. (b) The middle wealth shares are marked "approximate". (c) The shelter weight is approximate. (d) The spending-basket shifts by income group are invented. (e) Remote files are fetched from moving `main` branches, so results may not reproduce | Re-verify against primary sources; pin commit SHAs; record retrieval dates and checksums |
| M10 | `society/step5.py:54` | The baseline Gini hard-codes a 0.05 return instead of using `FUND_RETURN` | Use the constant |

## 4. Low findings

| ID | Where | Issue |
|---|---|---|
| L1 | `ingest/fetch.py` | The manifest records SHA-256 checksums but never checks them on rebuild |
| L2 | `tests/` | No regression tests on reported numbers, no accounting-identity tests, and the dashboard test is skipped in CI because reports are missing |
| L3 | Steps 3–5 | Fixed seeds, with no check of how results move with the seed; Step 5 uses only 30 runs, so its random error isn't reported |
| L4 | OWID `Television` | The series starts in 1992 at a high share (an OWID data quirk) and is silently dropped |

## 5. Checked and confirmed correct

- **IFR 2025:** 603,307 installations, operational stock 5,079,078 units, forecast 655,000 (2026) and 806,000 (2029). These match the IFR World Robotics 2026 executive summary. 2015 installations of 254,000 match IFR's chart.
- **METR doubling time:** 3.61 months (95% CI 2.08–4.94) for the combined suite matches METR's November 20, 2026 post.
- **Our METR reproduction:** gives 3.4 months on TH1.1, consistent with METR. The latest model in the public TH1.1 file we used is Claude Opus 4.6 (Feb 2026), at about 12 h.
- **BLS labor share:** 52.8% in Q2 2026, matching BLS TED.

## 6. Initial parameter provenance (draft; the full registry is a v2 deliverable)

| Parameter | Value used | Class | Status |
|---|---|---|---|
| METR doubling (combined suite) | 3.61 mo, CI 2.08–4.94 | L | ✅ verified |
| Starting capability level | 17 h at 2026.89 | L | ❌ wrong date (C1) |
| Scenario weights | 25/50/25 | X | ❌ drives unconditional probabilities (C3) |
| Doubling-time drift by scenario | slow 1.5–3.0, base 0.95–1.15, fast 0.6–0.9 per year | S | needs label |
| Cost decline | median 13×/yr, range 4.7–75× | L | partly used (M2) |
| IFR installations and stock | 603,307 / 5,079,078 | O | ✅ verified |
| Humanoid takeoff year | triangular 2029/2032/2036 | L (midpoint) + X (spread) | needs label |
| Gen AI adoption and hours saved | FRED RPS series | O | hand-transcribed (M9) |
| Exposure labels | GPT-4, 2023 | E (third-party) | outdated (H4) |
| Employment and wages | OEWS May 2021 | O | outdated (H4) |
| Demand elasticity by group | 0.1–2.0 | X | uncited (H7) |
| Labor share, pass-through | 0.4–0.7, 0.5–1.0 | X | uncited |
| New-work (reinstatement) ratio | 0.15–1.0 | S | uncited |
| Displaced-worker earnings loss | 15–25% | L | ✅ Upjohn (25% high-tenure) |
| Wealth shares | 2.5 / 30.5 / 34.5 / 32.5% | L (ends) + X (middle) | re-verify (M9) |
| CPI basket and income-group shifts | shelter 35, … | L (approx.) + X | re-verify (M9) |

## 7. Proposed corrections and sequence

Each correction gets: a failing test first → the fix → the v1 vs v2 comparison → registry entries.

1. **Integrity fixes, no change to the model's structure:** C1, C2, C3 (conditional reporting), C4 (leakage-free backtests), H2 (duplicates), M5, M6, M10, L1. *These are cheap, and they change headline numbers.*
2. **Uncertainty plumbing:** H3 (pass joint draws through), M7 (treat unreached milestones as censored), M3/M4.
3. **Forecasting upgrades (Phase 2):**
   - A set of growth models (exponential, logistic, Gompertz, piecewise, stochastic) with rolling-origin validation.
   - A hierarchical Bayesian adoption model in PyMC with family effects and censoring.
   - Interval recalibration, because the v1 backtest only hit its 80% ranges 62% of the time.
4. **Labor rebuild (Phase 3):** H4–H10. This needs **manual downloads** (see Section 8).
5. **Stock-flow consistent economy (Phase 4):** C5, with BEA input-output tables.
6. **Causal and sensitivity work (Phase 5):** difference-in-differences on AI-exposed vs. less-exposed occupations, 2019–2025; Sobol sensitivity analysis; checking that fitted models reproduce the observed data.
7. **Civilization modules (Phase 6)** and **expanded validation (Phase 7).**

## 8. Constraints and decisions needed

- **Data access:** neither the build machine nor the cloud workspace can reach bls.gov, bea.gov, onetcenter.org or ourworldindata.org. Phases 3–5 need manual downloads:
  - OEWS (newest national release)
  - O*NET task ratings
  - BEA input-output use tables
  - CPS or OEWS time series for the difference-in-differences
  - Ideally IFR country series and OWID agricultural-mechanization data
- **No-AI baseline:** BLS Employment Projections 2024–34 (manual download).
- **Scope realism:** Phases 4 and 6 (a stock-flow consistent agent-based economy and civilization modules) are each research projects in themselves. I recommend finishing steps 1–3 and the difference-in-differences first. The rule to keep added complexity only if it improves the backtests should then decide how far to take Phases 4 and 6.
- **Publishing:** this session can't push to `cigdempolat/hctm` because the Claude GitHub app doesn't have access to that repo. The branch is committed locally; push it with `git push -u origin v2-dev`.
