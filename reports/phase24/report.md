# Phase 24 independent validation (V4 stack)

Rule fixed in `docs/v4/VALIDATION_PROTOCOL.md`: a predictive model is **production** only if its improvement over the best named baseline has a 95% CI above zero; otherwise **experimental** and excluded from production recommendations. Every number is read from a saved backtest file.

- Tests registered: 19; production: 7; experimental: 12 (of which significantly worse than baseline: 1).
- Accounting and traceability identities all pass: True.
- Failures preserved from validation logs: 45. Prospective registry: 9 entries, hashes intact: True.

## Model registry

| component | model | baseline | metric | gain | ci_low | ci_high | result | eligibility |
|---|---|---|---|---|---|---|---|---|
| occupation staffing drift (P16) | occupation-level drift, lambda 0.2 | static 2023 shares | error reduction in share of jobs (2025 holdout) | 0.0041 | 0.0024 | 0.0058 | beats baseline | production |
| sector growth (P20, BDS 1992-2018 origins) | births + momentum | expanding mean | MAE gain, pp | 0.0469 | -0.2547 | 0.297 | no detectable difference | experimental |
| sector growth (P20, BDS 1992-2018 origins) | entry + momentum | expanding mean | MAE gain, pp | 0.0622 | -0.2469 | 0.2968 | no detectable difference | experimental |
| sector growth (P20, BDS 1992-2018 origins) | momentum only | expanding mean | MAE gain, pp | -0.2968 | -0.8112 | 0.1469 | no detectable difference | experimental |
| career move feasibility (P21) | logistic, all features | similarity only | AUC gain, leave-family-out | 0.1358 | 0.131 | 0.1407 | beats baseline | production |
| career move feasibility (P21) | logistic, all features | destination size (strongest baseline) | AUC gain, leave-family-out | 0.0504 | 0.0469 | 0.0539 | beats baseline | production |
| emerging occupations, DOT editions (P18) | Poisson GLM | title frequency | precision@20 difference | 0.0 | -0.0667 | 0.0833 | no detectable difference | experimental |
| emerging occupations, DOT editions (P18) | Poisson GBM | title frequency | precision@20 difference | -0.0167 | -0.1333 | 0.0833 | no detectable difference | experimental |
| emerging occupations, DOT editions (P18) | host past-emergence rule | permutation null | precision@20 difference | -0.0167 | -0.1333 | 0.1 | no detectable difference | experimental |
| emerging occupations, DOT editions (P18) | host past-emergence rule | frequency | precision@20 difference | -0.0083 | -0.1167 | 0.1 | no detectable difference | experimental |
| emerging occupations, DOT editions (P18) | host past-emergence rule | V3 text novelty | precision@20 difference | 0.0417 | -0.0667 | 0.15 | no detectable difference | experimental |
| emerging occupation survival (P18) | survival logistic | definition length | AUC difference | 0.035 | 0.0267 | 0.0429 | beats baseline | production |
| skill element outlook (P19) | momentum | composition-only momentum | Spearman difference | 0.2425 | 0.0709 | 0.414 | beats baseline | production |
| skill element outlook (P19) | half momentum | no change (static) | MAE reduction | 0.0016 | 0.0006 | 0.0026 | beats baseline | production |
| skill element outlook (P19) | ridge on occupation features | momentum | Spearman difference | -0.2851 | -0.4648 | -0.1055 | worse than baseline | experimental |
| technology outlook (P19) | momentum | frequency | Spearman difference | 0.0457 | 0.014 | 0.0774 | beats baseline | production |
| technology outlook (P19) | hot-technology flag | frequency | Spearman difference | -0.005 | -0.0403 | 0.0304 | no detectable difference | experimental |
| time-use composition (P22, ATUS 2019 to 2023) | scenario composition model | last value | MAE reduction, minutes | -0.5273 | -1.1807 | 0.082 | no detectable difference | experimental |
| household budget shares (P22, CEX 2024 to 2025) | Engel elasticities | last value | MAE reduction, pp | -0.013 | - | - | no detectable difference | experimental (no CI) |

## Identities

| identity | max_error | passed |
|---|---|---|
| occupation, sector and total employment reconcile (P16, every draw) | 4.91e-10 | True |
| 24-hour day sums to 1440 (P22) | 0.0 | True |
| time-use shares sum to one (P22) | 0.0 | True |
| household budgets close (P22) | 1.5e-11 | True |
| untraceable numbers in insights (P23, count) | 0.0 | True |

## Calibration of interval forecasts (Phase 14 holdouts)

| forecast | n | nominal | observed_coverage | p_value |
|---|---|---|---|---|
| capability: ensemble | 41.0 | 0.85 | 0.854 | 0.557 |
| capability: exponential | 41.0 | 0.85 | 0.317 | 0.0 |
| capability: gompertz | 41.0 | 0.85 | 0.488 | 0.0 |
| capability: logistic | 41.0 | 0.85 | 0.488 | 0.0 |
| capability: piecewise | 41.0 | 0.85 | 0.561 | 0.001 |
| capability: random_walk | 41.0 | 0.85 | 0.732 | 0.327 |
| adoption: hierarchical (leave-one-out, conformal) | - | - | 0.821 | - |
| adoption: last_value (leave-one-out, conformal) | - | - | 0.756 | - |
| adoption: linear_5y (leave-one-out, conformal) | - | - | 0.756 | - |
| adoption: logistic_fit (leave-one-out, conformal) | - | - | 0.689 | - |
| adoption: v1_bayes (leave-one-out, conformal) | - | - | 0.795 | - |

## Recommendation evaluation across scenarios (modelled outcomes)

80 origin occupations sampled at random (employment of at least 50 thousand). Differences are *minimax-regret pick minus comparison policy*, bootstrap 95% CI over origins. These are model outputs under the Phase 16 scenarios; **realised outcomes after a move cannot be evaluated** (no panel data).

| metric | vs | n_origins | mean_difference | ci_low | ci_high |
|---|---|---|---|---|---|
| worst_demand | stay | 80 | 7.323 | 6.17 | 8.499 |
| worst_demand | highest feasibility | 80 | 7.624 | 6.502 | 8.708 |
| worst_demand | highest wage | 80 | 8.88 | 8.033 | 9.76 |
| worst_demand | random feasible | 80 | 5.631 | 4.564 | 6.66 |
| wage_ratio | stay | 80 | 0.499 | 0.385 | 0.617 |
| wage_ratio | highest feasibility | 80 | 0.326 | 0.207 | 0.441 |
| wage_ratio | highest wage | 80 | -2.469 | -2.815 | -2.118 |
| wage_ratio | random feasible | 80 | -0.267 | -0.522 | -0.027 |
| feasibility | stay | 80 | -0.015 | -0.02 | -0.011 |
| feasibility | highest feasibility | 80 | -0.015 | -0.02 | -0.011 |
| feasibility | highest wage | 80 | 0.275 | 0.23 | 0.325 |
| feasibility | random feasible | 80 | 0.12 | 0.087 | 0.158 |
| edu_gap | stay | 80 | 0.734 | 0.485 | 1.017 |
| edu_gap | highest feasibility | 80 | 0.238 | 0.016 | 0.463 |
| edu_gap | highest wage | 80 | -2.861 | -3.249 | -2.492 |
| edu_gap | random feasible | 80 | -0.859 | -1.328 | -0.402 |

**Reading this table:** the minimax pick is chosen using demand, downside, wage, feasibility and training weights, so it is *expected* to look good on those axes; this checks internal consistency and trade-offs (it gives up wage versus the highest-wage pick and asks for more education than staying), not whether people who follow it do better. Random feasible picks are the fair baseline for the feasible set; staying is the status quo.

Share of picks carrying the 'stable' label:

| policy | share_stable_label |
|---|---|
| highest feasibility | 0.412 |
| highest wage | 0.012 |
| minimax regret | 1.0 |
| random feasible | 0.65 |
| stay | 0.512 |

## Component eligibility

| component | n_tests | n_beat_baseline | production_models |
|---|---|---|---|
| career move feasibility (P21) | 2 | 2 | logistic, all features |
| emerging occupation survival (P18) | 1 | 1 | survival logistic |
| emerging occupations, DOT editions (P18) | 5 | 0 |  |
| household budget shares (P22, CEX 2024 to 2025) | 1 | 0 |  |
| occupation staffing drift (P16) | 1 | 1 | occupation-level drift, lambda 0.2 |
| sector growth (P20, BDS 1992-2018 origins) | 3 | 0 |  |
| skill element outlook (P19) | 3 | 2 | half momentum, momentum |
| technology outlook (P19) | 2 | 1 | momentum |
| time-use composition (P22, ATUS 2019 to 2023) | 1 | 0 |  |

## Prospective registry

| id | resolve_after | intact | status |
|---|---|---|---|
| P1_capability_2027 | 2028-03-31 | True | pending |
| P2_emerging_occupations | 2029-12-31 | True | pending |
| P3_energy_bottleneck | 2031-12-31 | True | pending |
| P4_skill_shares | 2031-06-30 | True | pending |
| P5_macro_2030 | 2031-06-30 | True | pending |
| P6_unified_occupations_2028 | 2029-06-30 | True | pending |
| P7_unemployment_2030 | 2031-06-30 | True | pending |
| P8_bds_sector_growth_2028 | 2030-12-31 | True | pending |
| P9_skill_elements_2030 | 2031-06-30 | True | pending |

## Failures and limits preserved

- (phase16) Raw cell-level drift: lambda chosen = 0 (noise); full drift error 96% | rejected (kept in table)
- (phase16) 2021 start year: COVID-depressed hospitality (bartenders +56% 2021-25) would be extrapolated | excluded, documented
- (phase16) Clip sensitivity (0.03-0.15/yr): occupation drift wins at every clip; clip fixed at 0.15 before testing (not tuned on 2025) | recorded
- (phase16) Negative finding: no occupation is 'significantly more' because of AI demand; AI demand gains are <= ~2% per occupation vs no-AI | kept
- (phase16) Fast scenario 2035 with new tasks: unemployment 1.7%: AI-investment demand (+11M jobs) with no labour-supply constraint | flagged as upper bound
- (phase16) Occupational levels vs realised data: not possible yet (no post-2025 OEWS) | prospective P6 registered
- (phase17) Crosswalk v1.1 concepts missing from ESCO 1.2.1: dropped and counted (not re-linked by guessing) | recorded
- (phase17) LLM extraction: not used; interface enforces verbatim quotes and rejects invented numbers (tests) | n/a
- (phase18) HDBSCAN (leaf): LSA: 76-83% noise; sentence embeddings: 78-87% noise (39-88 clusters) | not used; k-means (entries/40)
- (phase18) DOT rolling origin, LSA embedding (earlier run): past-emergence rule p@20 0.28 vs null 0.03, frequency 0.15, V3 novelty 0.05; CIs exclude 0 | validated under LSA only
- (phase18) DOT rolling origin, sentence embeddings (final): past-emergence rule p@20 0.133 = null 0.133, frequency 0.133, V3 novelty 0.083; CIs vs each include 0 (null [-0.13, 0.10]); mean Spearman 0.28 vs null 0.02 | **not validated on the primary metric; fin
- (phase18) Poisson GLM / GBM (size, growth, acceleration, industry diversity, tech terms, drift, past emergence): do not beat the rule (CI includes 0, point estimate lower) | experimental, not promoted
- (phase18) V3 text novelty (centroid drift): ~ chance (p@20 0.05) | failed (second time; kept as baseline)
- (phase18) Survival, sentence embeddings (final): AUC 0.716 vs definition length 0.681, CI of difference [0.027, 0.043]; test base rate 0.81 vs train 0.52 so calibration not claimed | promoted (small gain)
- (phase18) O*NET 20.1 -> 25.1 -> 31.0 titles: 'new' titles mostly curation; rule inconclusive (CI vs null includes 0) | inconclusive; needs job postings
- (phase18) Protocol deviation: VALIDATION_PROTOCOL named the SOC 2010->2018 revision / Autor new-title data; the full Autor package (>1 TB, confidential Census) is unavailable, so DOT editions from the same authors' dataset were us
- (phase19) Half momentum vs 'no change' (MAE): improvement CI excludes 0 | validated
- (phase19) Ridge on origin features (trained 2015->20): Spearman 0.22, worse than momentum (CI < 0) | not promoted
- (phase19) Technology momentum (20.1->25.1 -> 25.1->31.0 reach): Spearman 0.19 vs null p95 0.02; beats frequency CI [0.004, 0.077] | validated, weak
- (phase19) O*NET 'hot' flag (postings): does not beat frequency | not promoted
- (phase19) AI substitution/complementarity: labels from 2023, after any usable origin | scenario-conditioned, unvalidated
- (phase19) Learning durations: not inferred from O*NET level gaps or ESCO links | rule respected
- (phase20) Records built: 74 labour-substitution, 21 household-time, 8 emerging-activity signals | hypotheses, unvalidated
- (phase20) Growth layer vs BDS (origins 1992-2018, 5-yr CAGR by sector): births+momentum MAE 1.65 pp, entry+momentum 1.64, mean 1.70, momentum 1.99. Gain vs mean 0.05 / 0.06 pp, CI [-0.25, 0.30] | **not promoted** (no gain over mean)
- (phase20) Raw momentum: worse than the mean (MAE 1.99); business formation repairs it (CI of gain over momentum excludes 0) but only to mean level | recorded
- (phase20) New-market emergence: BDS has no product dimension; BFS is county totals only | **cannot be validated**; signals only
- (phase20) Market-size proxy: exposed labour cost is a labour-cost upper bound, labelled as such | not a market size
- (phase21) Outcomes after moves (wage/employment): no panel data in the repository | **not evaluated**
- (phase21) Declining-occupation rule: 0 violations across 6 example profiles; threshold -2% (set after seeing a -7% secretary example; reasoning, not tuned) | pass
- (phase21) Learning plans: from ESCO requirements and prerequisite links; no durations; O*NET level gaps not converted to time | pass
- (phase21) Emerging specialties: not offered (no Phase 18 model promoted) | by design
- (phase21) Entrepreneurship: outcomes unknown; Phase 20 records matched by skill overlap | unvalidated
- (phase21) Scenario regret: computed on a user-weighted rank utility; preference aggregation, not a forecast | documented
- (phase22) ATUS hindcast 2019 -> 2023 (composition model vs last value): MAE 4.36 vs 3.83 min; gain -0.53 min, CI [-1.18, 0.08] | **not promoted** (group composition explains almost none of the change)
- (phase22) CEX hindcast 2024 -> 2025 (Engel from 2023-24 vs proportional vs last value): share MAE 0.40 / 0.39 / 0.39 pp | **Engel not promoted**; category shifts illustrative
- (phase22) Self-employed: not identifiable in ATUS summary file | unavailable, not imputed
- (phase22) Not modelled: ageing and participation, hours reduction, displaced households' income, healthcare/education outcomes, self-employed | stated
- (phase23) Change-point detector, synthetic AR(1) length 22, no break: false-positive rate 0.17 at nominal 0.05 (calibration runs of 150 to 200 replicates gave 0.06 to 0.13 depending on seed and noise level; still somewhat liberal at phi 0.5) | approximately nominal, noi
- (phase23) Evidence retrieval: TF-IDF smoke test | not validation of insight quality
- (v4) Raw cell-level drift: lambda chosen = 0 (noise); full drift error 96% | rejected (kept in table)
- (v4) 2021 start year: COVID-depressed hospitality (bartenders +56% 2021-25) would be extrapolated | excluded, documented
- (v4) Clip sensitivity (0.03-0.15/yr): occupation drift wins at every clip; clip fixed at 0.15 before testing (not tuned on 2025) | recorded
- (v4) Negative finding: no occupation is 'significantly more' because of AI demand; AI demand gains are <= ~2% per occupation vs no-AI | kept
- (v4) Fast scenario 2035 with new tasks: unemployment 1.7%: AI-investment demand (+11M jobs) with no labour-supply constraint | flagged as upper bound
- (v4) Occupational levels vs realised data: not possible yet (no post-2025 OEWS) | prospective P6 registered