# Phase 8 scientific audit

Branch `phase8-scientific-corrections`, from v2 (fea19d1). Code, data and tests are in this branch; the step-by-
step record, including negative results, is `docs/phase8/VALIDATION_LOG.md`. Outputs: `reports/phase8/`
(`python -m hctm phase8 --part <name>`; parts: counterfactuals, selection_bias, calibration, causal, activity,
tasks, economy, structural, adversarial). Final numbers below are from the last run of each part.

## Summary of findings

| Item | v2 problem found | Correction | Result | Decision |
|---|---|---|---|---|
| 8.7 accounting | unemployment mixed jobs and persons; shorter week used 1 − share·S·(1 − ρ) for all groups; silent clipping of excess labor demand; unchecked solver | `units.py`; `sfc3`, `msfc`: persons vs jobs vs hours vs FTE; shorter week by each group's own saving; shortage reported; convergence asserted | 17 property tests (12 random parameter sets) pass | promoted (correctness) |
| 8.2 counterfactuals | BLS projection used as "no AI" | five references; documented BLS technology assumptions; BLS track-record band | AI effect −2.34 to −2.42M across references; occupation baseline spread ~22 pp; total 2030 jobs 137–147M if BLS repeats past errors | references reported with every effect |
| 8.9 selection bias | diffusion learned from survivors only | censoring and competing outcome; KM, Aalen–Johansen, censored Weibull AFT | 10→50% time: 14.8 y (survivors) vs 16.3 (KM) vs 19.2 (Weibull); a 2027 technology: 5.1 vs 7.5 y | slower-diffusion alternative added to 8.10 |
| 8.4 calibration | 80% intervals covered 49–72% | nested rolling-origin; split conformal, family-aware, scaled, bootstrap | pooled conformal: coverage 78–93%, interval score better in 9/10; family-aware better in 4/10 only | pooled conformal promoted; family-aware and bootstrap not |
| 8.8 causal | "−4% per sd" reported as early evidence | controls, placebo year, relative-magnitude bounds | main design: −0.1% to −0.8%, all intervals include 0; placebo "2020" shows +3.0%; breakdown M = 0.39 for the pre-trend design | no robust causal effect through 2025 (negative result) |
| 8.1 new work | new work = ρ × displaced, largest when AI is slowest | AI investment (Census anchor), new products (hypothesis), price-driven expansion; transfers as flows; BDS status split | partial equilibrium base: new-activity jobs 1.2M vs v2's 3.4M; 26% would sit in new establishments | ρ removed from defaults |
| 8.5/8.6 tasks | one universal milestone | versioned task table (18,838 tasks); feasibility from job zone, consequence of error, reliability ratio (0.19), regulation proxy, supervision | AI hours saved 2030: 4.9% vs v2 5.5%; agreement with BLS exposure categories unchanged (Spearman 0.87) | promoted for explanatory value only |
| 8.3 economy | one good; no sectors | 20-sector stock-flow model; sector prices; CES demand; investment; 771 occupations | see headline below; identities ≤ 5.4e-10 of GDP; reproduces BEA 2025; aggregation-invariant | promoted (correctness) |
| 8.10 structure | parameters sampled independently; one mechanism | alternative mechanisms; Gaussian copula; Sobol with switches | reinstatement explains 0.41 of 2030 job variance (CI 0.28–0.65), capability timing 0.25, AI investment 0.10 | reinstatement kept as explicit alternative |
| 8.11 adversarial | untested extremes | 17 stress cases, 9 sign checks | all pass; found v2 fixed-dollar transfers create a price windfall (+24% real income at 78% unemployment) | transfers indexed to CPI by default |

## Headline (v3, base scenario, end-2030, vs the no-AI run; 40 draws)
- Jobs −9.0M (80%: −14.6 to −4.5); unemployment 10.1% (4.2% without AI); real GDP +0.7%.
- With within-occupation reinstatement (hypothesis, ρ 0.3–0.8): jobs −0.9M (80%: −4.1 to +1.4), unemployment 4.8%.
- These two bracket the honest range. Current data cannot tell them apart (8.8).
- Policies (base, demand-only): corrected shorter week −2.9M jobs / 6.1% unemployment; profit-funded UBI −6.6M /
  8.5%; retraining −8.6M; citizen fund −9.7M (payouts still small by 2030).

## What changed relative to v2 and why
- v2 base Phase 4: jobs −3.1% (≈ −4.4M), unemployment 7.2%, lowest fifth +1.0%. v3 is more negative mainly
  because the assumed ρ × displaced new work is gone (8.1, 8.3), and because transfers are now CPI-indexed (8.11).
- v3 makes the main open question explicit: does AI create new tasks inside jobs (reinstatement)? With it, the
  outlook is roughly neutral; without it, unemployment roughly doubles by 2030.

## Conditional simulations vs validated predictions
- Validated: adoption forecasts (8.4, Phase 7) and capability forecasts (Phase 2) are scored out of sample.
- Not validated (conditional simulations): all labor, economy and policy results. No historical data exist to
  backtest them; they rest on documented assumptions and pass accounting, convergence and adversarial checks.

## Unresolved limitations
1. Reinstatement and capability timing dominate uncertainty and are not identified by current data.
2. Task-length requirements by job zone, the reliability mapping, the regulation proxy and AI investment
   multipliers are assumptions (registry). The cost/integration gate is not identifiable (two cost points).
3. Failed technologies that never reached 10% are absent from the diffusion data.
4. The economy model has no monetary policy, no background inflation and one interest rate; households are pay
   fifths of workers (retirees not modeled separately); trade is a fixed real path.
5. OEWS is not a panel; the 2021–2025 national totals are rebuilt from industry files.
6. Phase 6 daily-life outputs still use the v2 shorter-week formula until regenerated on v3 (Phase 15).
