# Phase 14: independent scientific validation report

All numbers are computed by `python -m hctm phase14` from saved model outputs and public data; forecasts are
scored only with information available at each forecast origin. Detailed tables: `reports/phase14/*.csv`.
Model card: `docs/MODEL_CARD.md`. Unsuccessful predictions and open problems: `docs/validation/UNSUCCESSFUL_AND_OPEN.md`.

## Summary scorecard

| Component | Test | Result | Verdict |
|---|---|---|---|
| AI capability (Phase 2) | rolling origin, 41 forecasts | 80% coverage 85%; 2 drift alarms | calibrated; re-fit flagged |
| Technology adoption (Ph. 5/7/8) | 68 5-year forecasts, 1960-2013 origins | best MAE: linear 5-year (4.9 pp) beats hierarchical (6.9 pp) | simple baseline wins on accuracy |
| Adoption uncertainty | leave-one-family-out conformal | hierarchical 73% raw -> 82% held-out-family | transfers across families |
| Occupational emergence (Ph. 9) | 2015 signals -> SOC 2018 | precision@20 0.05, recall 0.16 (null 0.17), lead 7.6 y | **fails**; baselines AUC 0.79 vs signals 0.65 |
| Industry growth (Ph. 10) | 2015 rank -> 2015-25 real output | Spearman 0.50 (long-run), top-quintile precision 0.35 | informative ranking, large errors |
| Industry formation (Ph. 10) | 2011-15 net establishment growth -> 2015-23, 19 sectors | Spearman 0.67; MAE 0.82 vs 1.16 pp (mean) | informative at sector level |
| Skill demand (Ph. 11) | 2015 momentum -> 2015-25 intensity | Spearman 0.08; MAE 6.17 vs 6.55 (none) | **fails** (no trend extrapolation) |
| Skill premia (Ph. 11) | 2015 premium -> 2015-25 intensity change | Spearman 0.79; premia rank stability 0.96 | supported |
| Recommendations (Ph. 12) | precision@10 vs observed CPS moves | 0.65 vs same-group 0.56, wage 0.40, base 0.33 | feasible, moderately |
| Ranking robustness | random component weights | explorer top-20 overlap 0.78 (p10 0.65); skills top-10 0.67 (p10 0.30) | explorer robust; skill top-10 weight-sensitive |
| Macro / SFC (Ph. 4/8) | identities, stress tests, posterior checks | identities close (<1e-9); no out-of-sample macro test possible yet | **unvalidated** as a forecast |

## 1. Technology adoption and AI capability

Accuracy by family and horizon (MAE, pp; common targets only). Best model counts: {'v1_bayes': 5, 'linear_5y': 5, 'last_value': 2, 'hierarchical': 2}.

| family          |   horizon |   hierarchical |   last_value |   linear_5y |   logistic_fit |   v1_bayes | best         |
|:----------------|----------:|---------------:|-------------:|------------:|---------------:|-----------:|:-------------|
| appliances      |         5 |           5    |        3.19  |       3.84  |           5.13 |       4.47 | last_value   |
| appliances      |        10 |           6.98 |        4.94  |       6.02  |           7.1  |       5.35 | last_value   |
| computing       |         5 |           3.5  |        9.56  |       5.2   |           2.8  |       1.07 | v1_bayes     |
| computing       |        10 |           2.29 |       25.9   |      13.9   |           3.9  |       3.6  | hierarchical |
| electrification |         5 |           1.38 |        0.483 |       0.295 |           1.11 |       1.16 | linear_5y    |
| electrification |        10 |           3.19 |        4.24  |       3.21  |           4.5  |       3.87 | hierarchical |
| internet        |         5 |           8.89 |       15.7   |      10.3   |          13.2  |       7.5  | v1_bayes     |
| internet        |        10 |          16    |       32.2   |      23.9   |          19.4  |       5.01 | v1_bayes     |
| media           |         5 |           9.85 |        6.33  |       5.01  |           9.42 |       8.68 | linear_5y    |
| media           |        10 |          10.5  |       11.1   |       9.73  |          10.7  |       8.92 | v1_bayes     |
| mobile          |         5 |           6.55 |       16.5   |       3.48  |          12.8  |       8.65 | linear_5y    |
| mobile          |        10 |          10.4  |       32.4   |       8.83  |          26.5  |      15.2  | linear_5y    |
| transport       |         5 |           6.66 |        1.93  |       1.4   |           3.67 |       2.73 | linear_5y    |
| transport       |        10 |           8.04 |        3.69  |       3.85  |           4.37 |       3.1  | v1_bayes     |

Held-out technology family calibration (interval correction learned only on other families, only from outcomes
known at the forecast origin):

| model        |   covered_raw |   covered_lofo |   abs_error |
|:-------------|--------------:|---------------:|------------:|
| hierarchical |         0.731 |          0.821 |        7.43 |
| last_value   |         0.577 |          0.756 |        9.79 |
| linear_5y    |         0.526 |          0.756 |        7.14 |
| logistic_fit |         0.639 |          0.689 |        8.22 |
| v1_bayes     |         0.654 |          0.795 |        6.95 |

| model        | held_out_family   |   n |   coverage_raw |   coverage_lofo |   p_value_vs_80 |    mae |
|:-------------|:------------------|----:|---------------:|----------------:|----------------:|-------:|
| hierarchical | appliances        |  29 |          0.759 |           0.793 |           1     |  4.71  |
| hierarchical | computing         |   5 |          0.8   |           1     |           0.59  |  6.15  |
| hierarchical | electrification   |   4 |          1     |           1     |           1     |  0.678 |
| hierarchical | internet          |   8 |          0.5   |           0.75  |           0.664 | 13.6   |
| hierarchical | media             |  21 |          0.667 |           0.81  |           1     | 11.1   |
| hierarchical | mobile            |   7 |          0.714 |           0.714 |           0.633 |  9.1   |
| hierarchical | transport         |   4 |          1     |           1     |           1     |  1.07  |

AI capability (rolling origin, Phase 2):

| model       |   n |   coverage |   p_value |   cusum_alarms |   first_alarm_t |   mean_z |
|:------------|----:|-----------:|----------:|---------------:|----------------:|---------:|
| ensemble    |  41 |      0.854 |  0.557    |              2 |        2.03e+03 |    0.473 |
| exponential |  41 |      0.317 |  2.92e-11 |              9 |        2.03e+03 |    1.58  |
| gompertz    |  41 |      0.488 |  8.36e-06 |              7 |        2.03e+03 |    1.08  |
| logistic    |  41 |      0.488 |  8.36e-06 |              6 |        2.03e+03 |    1.2   |
| piecewise   |  41 |      0.561 |  0.000548 |              5 |        2.03e+03 |   -1.01  |
| random_walk |  41 |      0.732 |  0.327    |              3 |        2.03e+03 |    0.821 |

## 2. Occupational emergence (O*NET 20.1, 2015 -> SOC 2018)

Precision@20 0.05, recall 0.16 vs a permutation null of 0.17; the
median lead time of matched signals (7.6 years) is not meaningful when matching is at chance.
Persistence of 2015 'new' emerging tasks by 2020: {'incorporated': 0.56, 'still_emerging': 0.303, 'not_retained': 0.137}.

True positives among the top 20:

| label                                                                            | matched                                                                                                                  |   first_date |
|:---------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------------------------------------------|-------------:|
| Collaborate with other teachers that provide instruction to special education st | Special Education Teachers, Kindergarten, Special Education Teachers, Elementary School, Substitute Teachers, Short-Term |     2.01e+03 |

False positives (top-20 signals that matched no new 2018 occupation), first 10:

| label                                                                            |   size |   novelty |   first_date |
|:---------------------------------------------------------------------------------|-------:|----------:|-------------:|
| Develop computer programs to collect meteorological data or to present meteorolo |      4 |     0.373 |     2.01e+03 |
| Coach athletic teams.                                                            |      3 |     0.423 |     2.01e+03 |
| Send samples of clients' work and other promotional material to potential employ |      3 |     0.355 |     2.01e+03 |
| Monitor inventory levels of products or materials in warehouses.                 |      3 |     0.345 |     2.01e+03 |
| Manage safety programs at power generation facilities.                           |      2 |     0.417 |     2.01e+03 |
| Hang wallpaper.                                                                  |      2 |     0.407 |     2e+03    |
| Explain repair procedures to customers.                                          |      2 |     0.382 |     2.01e+03 |
| Move furniture.                                                                  |      2 |     0.379 |     2e+03    |
| Apply safety tags to equipment needing maintenance.                              |      2 |     0.369 |     2.01e+03 |
| Enforce traffic laws regarding the transit system and reprimand individuals who  |      2 |     0.366 |     2.01e+03 |

Misses (new 2018 occupations no 2015 signal anticipated): 59 of 70; first 12:

| new_code   | new_title                                              | kind                 |
|:-----------|:-------------------------------------------------------|:---------------------|
| 11-2033    | Fundraising Managers                                   | split                |
| 11-3012    | Administrative Services Managers                       | split                |
| 11-3013    | Facilities Managers                                    | split                |
| 11-9072    | Entertainment and Recreation Managers, Except Gambling | carved_from_residual |
| 11-9179    | Personal Service Managers, All Other                   | carved_from_residual |
| 13-1199    | Business Operations Specialists, All Other             | carved_from_residual |
| 13-2022    | Appraisers of Personal and Business Property           | split                |
| 13-2023    | Appraisers and Assessors of Real Estate                | split                |
| 13-2051    | Financial and Investment Analysts                      | split                |
| 13-2099    | Financial Specialists, All Other                       | carved_from_residual |
| 15-1242    | Database Administrators                                | split                |
| 15-1254    | Web Developers                                         | split                |

## 3. Industry growth and formation

| signal                              |   spearman |   mae_pp |   top_quintile_precision |
|:------------------------------------|-----------:|---------:|-------------------------:|
| momentum_2010_15                    |      0.305 |     2.85 |                    0.382 |
| momentum_2005_15                    |      0.423 |     2.46 |                    0.412 |
| long_run_1997_2015                  |      0.498 |     2.17 |                    0.353 |
| shrunk_2005_15                      |      0.423 |     2.15 |                    0.412 |
| baseline: all-industry mean 2005-15 |    nan     |     2.37 |                    0.2   |

Predicted top-quintile industries that grew below the median (false positives), first 10:

| title                                                                                                   |   long_run_1997_2015 |   realized_2015_25 |
|:--------------------------------------------------------------------------------------------------------|---------------------:|-------------------:|
| Support activities for mining                                                                           |               0.0883 |          -0.0336   |
| Community food and housing, emergency and other relief services, and vocational rehabilitation services |               0.0574 |           0.00948  |
| Facilities support services                                                                             |               0.0486 |           0.000472 |
| Telecommunications                                                                                      |               0.0477 |           0.00941  |
| Junior colleges, colleges, universities, and professional schools; private (6112,3)                     |               0.0406 |           0.00133  |
| Railroad rolling stock manufacturing                                                                    |               0.0379 |          -0.0891   |
| Wholesale trade                                                                                         |               0.0367 |           0.00901  |
| General merchandise retailers                                                                           |               0.0347 |           0.00747  |
| Funds, trusts, and other financial vehicles                                                             |               0.033  |           0.0037   |

Fast growers the signal missed (realized top quintile, predicted below median), first 10:

| title                                                                                                      |   long_run_1997_2015 |   realized_2015_25 |
|:-----------------------------------------------------------------------------------------------------------|---------------------:|-------------------:|
| Sound recording industries                                                                                 |             -0.00469 |             0.0715 |
| Office administrative services                                                                             |              0.00949 |             0.0549 |
| Photographic services                                                                                      |             -0.00135 |             0.0466 |
| Marketing research, public opinion polling, and all other professional, scientific, and technical services |              0.00226 |             0.0454 |
| Sawmills and wood preservation                                                                             |             -0.00143 |             0.044  |
| Other personal services                                                                                    |              0.00267 |             0.0425 |
| Other support services                                                                                     |             -0.00147 |             0.0399 |

Establishment formation by sector: {'n_sectors': 19, 'spearman_momentum_2011_15': 0.6666666666666666, 'spearman_entry_rate_2015': 0.6666666666666666, 'mae_momentum_pp': 0.8161193116939086, 'mae_mean_baseline_pp': 1.1587559159601728}.

## 4. Skill demand

| forecast      |   spearman |   mae_x1000 |   n_occupations |
|:--------------|-----------:|------------:|----------------:|
| none          |   nan      |        6.55 |             747 |
| momentum      |     0.0755 |        6.17 |             747 |
| half_momentum |     0.0755 |        6.18 |             747 |

Hot technologies (O*NET 2020 flag) six years later:

| hot   |    n |   still_listed |   median_log_growth |   mean_log_growth |
|:------|-----:|---------------:|--------------------:|------------------:|
| False | 8004 |          0.937 |                   0 |           -0.0464 |
| True  |  796 |          0.906 |                   0 |           -0.137  |

## 5. Recommendation feasibility and robustness

Precision@k of recommended destinations against observed occupational moves (CPS mobility network):

|   k |   precision_similarity |   precision_same_group_random |   precision_wage_proximity |   base_rate |
|----:|-----------------------:|------------------------------:|---------------------------:|------------:|
|   5 |                  0.706 |                         0.575 |                      0.387 |       0.329 |
|  10 |                  0.654 |                         0.558 |                      0.397 |       0.329 |
|  20 |                  0.614 |                         0.503 |                      0.391 |       0.329 |

Stability across AI scenarios (each scenario's draws alone vs all draws):

| profile            | scenario_only   |   front_jaccard | pathways_same   |
|:-------------------|:----------------|----------------:|:----------------|
| secretary          | slow            |           1     | 4/4             |
| secretary          | base            |           1     | 4/4             |
| secretary          | fast            |           1     | 4/4             |
| accountant         | slow            |           1     | 4/4             |
| accountant         | base            |           1     | 4/4             |
| accountant         | fast            |           0.963 | 3/4             |
| software_developer | slow            |           1     | 4/4             |
| software_developer | base            |           1     | 4/4             |
| software_developer | fast            |           1     | 4/4             |
| warehouse_laborer  | slow            |           0.702 | 3/4             |
| warehouse_laborer  | base            |           1     | 4/4             |
| warehouse_laborer  | fast            |           0.943 | 3/4             |
| data_scientist     | slow            |           1     | 4/4             |
| data_scientist     | base            |           1     | 4/4             |
| data_scientist     | fast            |           1     | 4/4             |

Viable-set size and overlap when the similarity threshold moves (85th/90th/95th percentile):

| origin   |   viable_85 |   viable_90 |   viable_95 |   jaccard_90_vs_85 |
|:---------|------------:|------------:|------------:|-------------------:|
| 43-6014  |          75 |          50 |          30 |              0.667 |
| 13-2011  |         120 |          68 |          36 |              0.567 |
| 15-1252  |          50 |          31 |          17 |              0.62  |
| 53-7062  |         201 |         160 |          93 |              0.796 |
| 15-2051  |         112 |          73 |          44 |              0.652 |

Top-10 destination overlap under random similarity weights (Dirichlet(4,4,4,4), 30 draws):

| origin   |   mean |   min |
|:---------|-------:|------:|
| 13-2011  |  0.907 |   0.8 |
| 15-1252  |  0.957 |   0.8 |
| 15-2051  |  0.863 |   0.7 |
| 43-6014  |  0.853 |   0.7 |
| 53-7062  |  0.793 |   0.6 |

## 6. Robustness of descriptive rankings

| Ranking | top-k | mean overlap | p10 overlap | mean Spearman | p10 Spearman |
|---|---|---|---|---|---|
| Opportunity explorer | 20 | 0.78 | 0.65 | 0.90 | 0.80 |
| Skill durable value | 10 | 0.67 | 0.30 | 0.84 | 0.58 |

The skill top-10 depends on how the five components are weighted (in 10% of weightings only 3 of the 10 stay):
the dashboard and reports should show the component scores, not only the composite rank. Recommendations are
stable across AI scenarios (identical pathways in 12 of 15 profile-scenario pairs) and across similarity weights
(top-10 overlap 0.79-0.96); the viable set depends materially on the threshold percentile (Jaccard 0.57-0.80).

## 7. Prospective validation (registered 2026-12-09)

Predictions frozen with a hash, a resolution date, a data source and a success rule (`forecasts/prospective_registry.yaml`):

| id                      | component                      | resolve_after   | intact   | status   |
|:------------------------|:-------------------------------|:----------------|:---------|:---------|
| P1_capability_2027      | AI capability (Phase 2)        | 2028-03-31      | True     | pending  |
| P2_emerging_occupations | Emerging occupations (Phase 9) | 2029-12-31      | True     | pending  |
| P3_energy_bottleneck    | Bottlenecks (Phase 10)         | 2031-12-31      | True     | pending  |
| P4_skill_shares         | Skills (Phase 11)              | 2031-06-30      | True     | pending  |
| P5_macro_2030           | Economy (Phase 8, conditional) | 2031-06-30      | True     | pending  |

## 8. What this validation does not establish

- No out-of-sample test of the integrated macro model (SFC) or of 2030 employment effects: there is no realized
  AI-era outcome yet. These remain conditional simulations; prospective entry P5 sets the test.
- Emerging-occupation detection from O*NET task text has no demonstrated skill; title-based new work (Census CAI)
  is the next data step.
- Household needs engine (Phase 9b): only partial history checks (time-use reallocation hindcast failed to beat
  no-change; spending history not yet available).
- Recommendation outcomes (did people who followed a pathway succeed?) cannot be tested without longitudinal data.
