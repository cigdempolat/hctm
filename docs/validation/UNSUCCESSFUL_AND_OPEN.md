# Unsuccessful predictions, negative findings and open methodological problems

Maintained across phases; numbers from the validation logs and `reports/phase14/VALIDATION_REPORT.md`.
Nothing here has been removed from the reports it came from.

## Unsuccessful or no-better-than-baseline predictions
| Phase | What was tried | Result | Decision |
|---|---|---|---|
| 2/7 | Logistic, hierarchical and Bayesian adoption curves vs linear extrapolation | Linear 5-year extrapolation has the lowest 5- and 10-year MAE | Simple baselines kept as references; complex models only where they add calibrated uncertainty |
| 2 | Single exponential capability trend | 32% coverage of 80% intervals, 9 drift alarms | Ensemble only |
| 8 | AI employment effect through 2025 (event study) | No robust effect; 2020 placebo of similar size | Reported as no detectable effect |
| 9 | O*NET emerging-task text predicting SOC 2018 restructuring | AUC 0.49-0.53; text matching recall 0.16 vs null 0.17; precision@20 0.05 | Index kept as descriptive ranking; weights not learned |
| 9 | Novelty / write-ins predicting which emerging tasks persist | AUC 0.51 / 0.46 | Not used |
| 9b | Leisure Engel curves and proportional reallocation predicting time-use composition | No rule beats "no change" at broad level | Proportional default, Engel not promoted |
| 10 | Short momentum (2010-15) predicting industry growth | Spearman 0.31 vs 0.50 for long-run growth | Long-run growth used |
| 11 | 2012-15 skill-intensity momentum predicting 2015-25 | Spearman 0.08 | No skill trend extrapolation |
| 11 | O*NET "hot technology" flag predicting persistence | Not more persistent than other technologies | Flag not used |
| 13 | Change detector on short annual series | Misses the 2009 fall in establishment entries | Documented low power |

## Unresolved methodological limitations
1. **Macro model not validated out of sample.** The SFC/IO model closes its identities and passes stress tests,
   but no AI-era outcome exists to test 2030 employment or income effects. Prospective test P5 registered.
2. **Reinstatement (new tasks) is a hypothesis.** It explains about 41% of jobs-outcome variance and is class H.
   The Acemoglu-Restrepo decomposition on BEA GDP-by-industry history would turn it into an estimate (data needed).
3. **Hours saved -> demand.** Skill and recommendation layers convert hours saved one-for-one, without the demand
   and reinstatement offsets of Phase 8.
4. **Possible double counting** of BLS's own AI assumptions when HCTM deltas are added to BLS projections.
5. **New-work detection** lacks a validated data source; title lists (Census CAI) and job-posting data are needed.
6. **Household needs engine** lacks spending history (BEA PCE by product, annual 2003-2025) for validation.
7. **Recommendation outcomes** (wages and employment of people who move) cannot be tested without longitudinal data;
   feasibility is validated only against aggregate observed moves (precision@10 0.65).
8. **Geography:** all labor results are national.
9. **Skill ranking sensitivity:** the top-10 composite depends on component weights; show components.
10. **Retroactive v2 vintage** has no input fingerprints; attribution of the v2 -> v3 revision is to method only.
