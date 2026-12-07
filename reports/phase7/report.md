# Phase 7: Historical validation

788 forecasts from origins 1940–2013, horizons 5 and 10 years; every model sees only data up to its origin (leakage check: 0 violations). Origins 1960–2008 come from Phase 2; 1940, 1945 and 2013 were added here so farm tractors and smartphones are covered.

![Families](families.png)

## All technologies (same targets for every model)

| model        |   horizon |   n |   MAE_pp |   MASE |   CRPS_pp |   coverage_80 |   brier_50 |   n_brier |
|:-------------|----------:|----:|---------:|-------:|----------:|--------------:|-----------:|----------:|
| linear_5y    |         5 |  68 |    4.913 |  0.772 |     4.062 |         0.618 |      0.131 |         8 |
| v1_bayes     |         5 |  68 |    5.993 |  0.942 |     4.894 |         0.618 |      0.234 |         8 |
| last_value   |         5 |  68 |    6.364 |  1     |     5.167 |         0.588 |      0.549 |         8 |
| hierarchical |         5 |  68 |    6.851 |  1.076 |     5.579 |         0.603 |      0.24  |         8 |
| logistic_fit |         5 |  68 |    6.84  |  1.075 |     5.584 |         0.632 |      0.234 |         8 |
| linear_5y    |        10 |  56 |    7.941 |  0.71  |     6.553 |         0.536 |      0.257 |         8 |
| v1_bayes     |        10 |  56 |    8.406 |  0.751 |     7.069 |         0.446 |      0.195 |         8 |
| hierarchical |        10 |  56 |    9.437 |  0.843 |     8.002 |         0.518 |      0.353 |         8 |
| logistic_fit |        10 |  56 |   10.055 |  0.898 |     8.43  |         0.554 |      0.288 |         8 |
| last_value   |        10 |  56 |   11.192 |  1     |     9.595 |         0.536 |      0.585 |         8 |

MASE < 1 beats the naive 'share stays where it is' forecast. Brier: event 'share ≥ 50% at target', only where the share was below 50% at the origin (probabilities from stored quantiles, approximate).

## The brief's families

| family                     | model        |   n |   MAE_pp |   MASE |   CRPS_pp |   coverage_80 |   brier_50 |
|:---------------------------|:-------------|----:|---------:|-------:|----------:|--------------:|-----------:|
| agricultural mechanization | hierarchical |   4 |    8.209 |  0.447 |     5.505 |         0.5   |      0.093 |
| agricultural mechanization | linear_5y    |   4 |    6.923 |  0.377 |     6.144 |         0.25  |      0     |
| agricultural mechanization | v1_bayes     |   4 |   12.557 |  0.683 |     9.436 |         0     |      0.205 |
| agricultural mechanization | last_value   |   4 |   18.377 |  1     |    17.55  |         0     |      0.25  |
| computers                  | logistic_fit |   3 |    3.169 |  0.211 |     2.213 |         0.333 |    nan     |
| computers                  | v1_bayes     |   5 |    4.035 |  0.219 |     2.793 |         1     |      0.302 |
| computers                  | hierarchical |   5 |    6.155 |  0.334 |     3.946 |         0.8   |      0.313 |
| computers                  | linear_5y    |   5 |   10.527 |  0.572 |     9.001 |         0     |      0.5   |
| computers                  | last_value   |   5 |   18.408 |  1     |    16.849 |         0     |      0.5   |
| electrification            | linear_5y    |  20 |    3.338 |  0.59  |     2.783 |         0.65  |      0.82  |
| electrification            | v1_bayes     |  20 |    4.199 |  0.742 |     3.401 |         0.65  |      0.301 |
| electrification            | hierarchical |  20 |    5.68  |  1.003 |     4.124 |         0.75  |      0.058 |
| electrification            | logistic_fit |  16 |    4.988 |  0.875 |     4.262 |         0.688 |    nan     |
| electrification            | last_value   |  20 |    5.661 |  1     |     4.808 |         0.45  |      0.935 |
| internet                   | v1_bayes     |   8 |   12.57  |  0.53  |     8.237 |         0.75  |      0.148 |
| internet                   | hierarchical |   8 |   13.593 |  0.573 |    10.452 |         0.5   |      0.186 |
| internet                   | linear_5y    |   8 |   13.525 |  0.57  |    11.32  |         0.25  |      0.211 |
| internet                   | logistic_fit |   4 |   14.741 |  0.744 |    13.248 |         0     |      0     |
| internet                   | last_value   |   8 |   23.72  |  1     |    20.86  |         0.125 |      0.561 |
| smartphones                | hierarchical |   7 |    9.102 |  0.382 |     6.418 |         0.714 |      0.001 |
| smartphones                | v1_bayes     |   7 |    9.156 |  0.384 |     6.882 |         0.714 |      0.008 |
| smartphones                | linear_5y    |   7 |    9.31  |  0.391 |     7.308 |         0.714 |      0.001 |
| smartphones                | logistic_fit |   5 |   18.271 |  0.8   |    16.032 |         0.2   |      0.132 |
| smartphones                | last_value   |   7 |   23.825 |  1     |    18.818 |         0.143 |      0.604 |

Best model by family (lowest CRPS among models scored on all of the family's targets): agricultural mechanization: hierarchical; computers: v1_bayes; electrification: linear_5y; internet: v1_bayes; smartphones: hierarchical.

Small samples: agricultural mechanization has 4 forecasts, smartphones and computers only a handful; treat family-level rankings as indicative.

## Industrial robotics (US robot density, forecast from 2015–2017)

|   origin |   target_year |   actual | model             |   forecast |   abs_error |   MASE_vs_last_value |
|---------:|--------------:|---------:|:------------------|-----------:|------------:|---------------------:|
|     2017 |          2023 |      295 | last_value        |      200   |        95   |                  1   |
|     2017 |          2023 |      295 | linear_trend      |      272.3 |        22.7 |                  0.2 |
|     2017 |          2023 |      295 | exponential_trend |      294.2 |         0.8 |                  0   |
|     2017 |          2025 |      323 | last_value        |      200   |       123   |                  1   |
|     2017 |          2025 |      323 | linear_trend      |      296.3 |        26.7 |                  0.2 |
|     2017 |          2025 |      323 | exponential_trend |      334.3 |        11.3 |                  0.1 |

Mean absolute error: last value 109.0, linear trend 24.7, exponential trend 6.1 robots per 10,000 workers. Three early points only; no probabilistic scoring.

## Leave-one-family-out (diffusion time D, years; from Phase 2)

| family          |   n |   hb_MAE_years |   v1_MAE_years |   hb_cover_80 |   v1_cover_90 |
|:----------------|----:|---------------:|---------------:|--------------:|--------------:|
| appliances      |  10 |          14.3  |          14.73 |          1    |          0.5  |
| computing       |   1 |           5.81 |           8.22 |          1    |          1    |
| electrification |   3 |          10.9  |           9.57 |          1    |          1    |
| internet        |   2 |           4.59 |           3.18 |          1    |          1    |
| media           |   3 |          16.32 |          11.98 |          0.67 |          0.67 |
| mobile          |   3 |           4.47 |           2.96 |          1    |          1    |

## Economic accounting and model invariants

| invariant                                                                                               |   max_error | unit         | pass   |
|:--------------------------------------------------------------------------------------------------------|------------:|:-------------|:-------|
| Stock-flow model: sector net lending sums to zero and claims = liabilities (all scenario x policy runs) | 8.53221e-10 | share of GDP | True   |
| Stock-flow model under 40 random parameter sets and policies                                            | 4.66017e-10 | share of GDP | True   |
| Labor model: net = gained + new work + new businesses - displaced                                       | 1.86265e-09 | workers      | True   |
| Time use: each simulated day sums to 24 h (ATUS rows sum to 23.97-24.03)                                | 0.02        | hours        | True   |

## Seed stability (audit L3; Phase 3 base, 2030, 150 draws per seed)

|   seed |   net_jobs_m |   displaced_m |   net_p10_m |   net_p90_m |
|-------:|-------------:|--------------:|------------:|------------:|
|      1 |        -2.6  |          6.83 |       -4.32 |       -0.86 |
|      2 |        -2.51 |          6.57 |       -4.64 |       -0.61 |
|      3 |        -2.52 |          6.61 |       -4.52 |       -0.84 |
|      4 |        -2.3  |          6.15 |       -4.09 |       -0.94 |
|      5 |        -2.72 |          7.2  |       -4.95 |       -0.94 |

Seed-to-seed spread of mean net jobs: 0.41M, small next to the 80% range (-4.5M to -0.8M).

## Model promotion decisions

| component                                    | v1                                       | v2 candidate                                     | evidence                                                                                                           | decision                                              |
|:---------------------------------------------|:-----------------------------------------|:-------------------------------------------------|:-------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------|
| AI capability forecast                       | exponential trend                        | growth-model ensemble                            | Phase 2 rolling-origin CRPS 0.88 -> 0.48, coverage 32% -> 85%                                                      | promoted (measured gain)                              |
| Technology adoption shares (5-10 y)          | v1_bayes                                 | hierarchical Bayes                               | Phase 7 all families: best CRPS at 5 y = linear_5y, at 10 y = linear_5y; hierarchical MASE 1.08 (5 y), 0.84 (10 y) | not promoted for share forecasts; simpler models kept |
| New-technology diffusion time (gen AI prior) | speed-trend regression                   | hierarchical Bayes, new family                   | Phase 2 leave-one-family-out: similar error, 80% interval covers 95% vs v1 73% for its 90% interval                | promoted (calibration gain)                           |
| Labor market                                 | occupation-group elasticities, 2021 data | task pipeline + BLS baseline + BEA supply chains | no long history to backtest; Phase 5: model-implied 2025 effect (-1.2%/sd) inside the event-study range            | promoted for documented explanatory value             |
| Household economy                            | agent model with money leaks (C5)        | stock-flow consistent                            | accounting invariants hold to 1e-9 of GDP (v1 failed them)                                                         | promoted (correctness)                                |
| Civilization modules                         | none                                     | calibrated descriptive modules                   | calibrated to observed 2024-26 data; not forecast-validated                                                        | reported as scenarios, not forecasts                  |

## Limits

- Household adoption shares are the only long, comparable series; firm technologies (robots, tractors) have few published points. Tractor 1954 includes garden tractors.
- Rolling-origin targets are technologies observed at both dates, so technologies that never took off are under-represented after their series stop.
- Labor and household-economy models cannot be backtested over history with available data; they are judged on invariants, early-evidence consistency (Phase 5) and documented explanatory value.