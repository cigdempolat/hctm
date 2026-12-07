# Phase 8 — Scientific corrections: implementation plan

Branch `phase8-scientific-corrections` from v2 tip fea19d1. New code goes in new modules; v2 modules stay
callable so v2 results can be regenerated. Outputs go to `reports/phase8/`.

## Order (dependencies first)
| Step | Item | Why this order |
|---|---|---|
| 1 | 8.7 accounting units and corrections | every later item reports workers, jobs, FTEs or hours |
| 2 | 8.2 counterfactual references | 8.1 and 8.3 measure effects against a reference |
| 3 | 8.5 / 8.6 task-capability framework and task thresholds | feeds feasibility into 8.1 and 8.3 |
| 4 | 8.1 independent activity formation | replaces new work = ρ × displaced |
| 5 | 8.3 multi-sector stock-flow economy | integrates 8.1, 8.2, 8.5–8.7 |
| 6 | 8.4 forecast calibration | independent of 1–5 (adoption/capability forecasts) |
| 7 | 8.9 historical selection bias | adoption data; feeds 8.4 |
| 8 | 8.8 causal evidence | labor data; independent |
| 9 | 8.10 structural uncertainty | needs the finished model |
| 10 | 8.11 adversarial validation | last: tests the whole system |
| 11 | Phase 8 audit, V2-vs-V3 comparison, pull request | |

## Items, methods and acceptance criteria

### 8.7 Accounting corrections
- `hctm/units.py`: workers (CPS persons), jobs (positions; OEWS/EP count jobs), FTE (2,080 h/yr), hours,
  labor force, participation, unemployment. Jobs per worker from CPS multiple-jobholding rate (O).
- Labor model computes **hours** first; jobs = hours / hours per job; FTE = hours / 2,080.
- Shorter week: hours per job fall only by the converted share of each group's own saved hours; heads =
  FTE / hours-per-head; pay per person held, so the hourly wage rises (cost to firms).
- Economy model reports jobs, workers, FTE, hours, labor force, unemployment separately; the solver reports
  convergence (iterations, residual).
- **Accept:** property tests (random parameters) for non-negativity, shares in [0, 1], Σ heads × hours = FTE,
  workers ≤ labor force, flow and stock identities ≤ 1e-8 × GDP, solver converged in every run.

### 8.2 Economic counterfactuals
- References: (R1) BLS 2025–35 projection as published (embeds historical-rate technology change and BLS's
  occupation-specific AI judgments); (R2) no-additional-AI: R1 with the BLS AI adjustments neutralized where
  BLS documents them, otherwise R1 (marked); (R3) demographic: employment grows with the projected labor force,
  occupation shares fixed at 2025; (R4) trend: occupation shares follow their 2019–2025 OEWS log-linear trend.
- Baseline uncertainty = spread of R1–R4 per occupation and in total; AI effects reported against each.
- **Accept:** documented technology assumptions of R1 with citations; all AI-effect tables show the reference;
  baseline spread reported next to AI effects.

### 8.5 / 8.6 Task-capability framework and task-specific thresholds
- Versioned table `data/catalog/task_capability/vYYYY.MM.csv`: per task — technical exposure (Eloundou
  label), physical requirement, domain complexity (O*NET Job Zone), reliability need (O*NET Work Context
  "consequence of error" where available), regulatory permission flag (licensed occupations where available),
  evidence id. Each change is a new version with a changelog row and a source.
- Feasibility of a task at time t = P(capability horizon(t) ≥ required horizon(task)) × P(reliability(t) ≥
  required reliability), where the required horizon distribution depends on job zone (X, documented);
  then cost, integration, supervision and regulation gates; adoption; productivity; displacement.
- **Accept:** each stage separable and testable; no update without an evidence row; where O*NET Job Zones /
  Work Context are not downloaded, the gate uses a documented default and the component is marked unvalidated.

### 8.1 Independent economic activity formation
- New work from: (a) newly enabled activities (new final demand for AI-enabled goods and services and AI
  investment, scenario S with cited anchors), (b) price-induced expansion of existing industries (Phase 3
  industry layer), (c) business formation (Census BFS/BDS rates, when downloaded), each converted to jobs by
  sector labor intensity (OEWS jobs ÷ BEA gross output) and staffed by sector occupation mix.
- Stocks vs flows: employment stocks by occupation; displaced and re-employed workers are flows (transferred
  employment), not added to the stock. Self-employment is a status, not extra jobs.
- **Accept:** test that total employment change = new activity + expansion − displacement (no ρ term);
  test that transfers do not change totals; sensitivity of results to each channel.

### 8.3 Multi-sector stock-flow economy
- 20 sectors with BEA input-output coefficients, sector prices (cost-push), sector labor requirements and
  wages, household demand by BEA PCE composition, investment by sector, the five household groups.
- **Accept:** identities per sector and in total; Σ sector jobs = aggregate jobs; convergence of the
  multi-sector solver; reduces to the one-sector v2 model when sectors are merged (test).

### 8.4 Forecast calibration
- Family-aware residual bootstrap and split-conformal intervals for adoption forecasts, calibrated only on
  forecasts scored before each origin (nested rolling origin).
- **Accept:** coverage, width, CRPS, MAE, MASE, Brier vs uncalibrated v2 and naive baselines; promote only
  with better coverage at similar width or better CRPS.

### 8.8 Causal evidence
- Event study extended: placebo treatment years, placebo outcomes, alternative controls (industry-mix ×
  year), Rambachan–Roth-style bounds allowing post-period deviations up to M × max pre-period deviation.
- **Accept:** report the M at which the effect's sign becomes unidentified; no causal language unless robust.

### 8.9 Historical selection bias
- Classify every technology series: reached threshold, right-censored, peaked below threshold / abandoned
  (competing outcome). Time-to-threshold with censoring (Kaplan–Meier, Weibull AFT) and a competing-risk
  cumulative incidence; compare with v2 diffusion prior.
- **Accept:** documented list of included failures and their data; diffusion prior updated only if fit improves.

### 8.10 Structural uncertainty
- Alternative mechanisms (demand closure vs supply-constrained; constant vs CES-type demand; new-work
  channel on/off), correlated parameter sampling (Gaussian copula, correlations stated as X), Sobol including
  a structural switch.

### 8.11 Adversarial validation
- Scenarios: zero AI progress, extreme AI, demand collapse, robotics stagnation, rapid robotics, high/low
  elasticity, policy interventions, alternative ownership. **Accept:** identities hold, outputs stay in bounds,
  responses have the expected sign (e.g., zero progress → zero AI effect).

## Missing data (owner downloads; components unvalidated until present)
1. O*NET database, text format (Job Zones, Work Context, Task Statements) — onetcenter.org/database.html.
2. Census Business Formation Statistics, national CSV — census.gov/econ/bfs.
3. Census Business Dynamics Statistics, by sector — census.gov BDS datasets.
4. BLS AI exposure categories for 2025–35 projections — bls.gov/emp/publications/ai-exposure-categories.htm.
