# Phase 3: Labor market rebuild

771 occupations, 143.7M workers (BLS OEWS May 2025), O*NET 2025 task ratings, BLS Employment Projections 2025–35 as the no-AI baseline, BEA 2025 total requirements for supply chains.

## Pipeline (each stage separate, see `labor_v2/model.py`)

exposure → feasibility → adoption → productivity → displacement → mobility, new work, new businesses, wages.

Share of all task time (O*NET-weighted) by automation channel: AI-exposed 51%, physical (robot) 15%, neither 35%. Each task is in at most one channel, so cognitive and physical automation are never counted twice.

## Results vs the BLS no-AI baseline

| Scenario | Year | No-AI jobs | Hours saved AI / robot | Displaced | Gained (demand) | New work | New businesses | Net (80% range) | Wage effect |
|---|---|---|---|---|---|---|---|---|---|
| slow | 2030 | 145.9M | 5.1% / 1.0% | 5.6M | 0.2M | 4.3M | 0.29M | **-0.9M** (-2.4 to +0.3) | -0.9% |
| slow | 2035 | 148.2M | 6.4% / 3.3% | 9.6M | 0.1M | 7.3M | 0.49M | **-1.7M** (-4.0 to +0.3) | -1.6% |
| base | 2030 | 145.9M | 5.5% / 1.6% | 6.6M | 0.1M | 3.7M | 0.33M | **-2.4M** (-4.1 to -0.8) | -1.1% |
| base | 2035 | 148.2M | 7.4% / 4.0% | 11.3M | 0.1M | 6.4M | 0.57M | **-4.2M** (-7.1 to -1.6) | -2.0% |
| fast | 2030 | 145.9M | 6.3% / 2.3% | 8.3M | 0.1M | 3.1M | 0.43M | **-4.7M** (-7.6 to -2.2) | -1.4% |
| fast | 2035 | 148.2M | 9.3% / 4.4% | 14.0M | 0.2M | 5.2M | 0.72M | **-7.9M** (-13.1 to -3.9) | -2.3% |

Means of joint simulations (components add up); no cross-scenario average.

## Occupations (base scenario, end-2030, 150k+ workers)

Most affected:

| occupation                                                                      | employment   |   baseline_change_pct |   ai_hours_saved_pct |   robot_hours_saved_pct |   ai_effect_jobs_pct |   ai_effect_p10 |   ai_effect_p90 |   wage_effect_pct |
|:--------------------------------------------------------------------------------|:-------------|----------------------:|---------------------:|------------------------:|---------------------:|----------------:|----------------:|------------------:|
| Bookkeeping, Accounting, and Auditing Clerks                                    | 1374k        |                  -2.8 |                 10.2 |                     0   |                 -7.7 |           -15.4 |            -4.3 |              -1.9 |
| Insurance Claims and Policy Processing Clerks                                   | 214k         |                  -0.9 |                 10.2 |                     0   |                 -7.7 |           -15.6 |            -4.4 |              -1.9 |
| Payroll and Timekeeping Clerks                                                  | 153k         |                  -7.9 |                 10.2 |                     0   |                 -7.7 |           -16.4 |            -4.1 |              -1.9 |
| Software Developers                                                             | 1688k        |                   5.1 |                 10   |                     0   |                 -7.5 |           -18.6 |            -4   |              -1.9 |
| Computer Occupations, All Other                                                 | 435k         |                   2.6 |                 10   |                     0   |                 -7.4 |           -12.3 |            -4   |              -1.8 |
| Network and Computer Systems Administrators                                     | 314k         |                  -2   |                  9.8 |                     0.2 |                 -7.4 |           -14.5 |            -4.1 |              -1.8 |
| Software Quality Assurance Analysts and Testers                                 | 187k         |                   2.8 |                  9.9 |                     0   |                 -7.3 |           -18.9 |            -3.9 |              -1.9 |
| Bill and Account Collectors                                                     | 159k         |                  -5.2 |                  9.3 |                     0   |                 -7.2 |           -12.2 |            -4.2 |              -1.8 |
| Dispatchers, Except Police, Fire, and Ambulance                                 | 203k         |                  -0.3 |                  9.1 |                     0   |                 -7.2 |           -12.3 |            -4.3 |              -1.8 |
| Secretaries and Administrative Assistants, Except Legal, Medical, and Executive | 1707k        |                  -3   |                  8.9 |                     0.6 |                 -7.1 |           -11.6 |            -4.3 |              -1.8 |
| Information Security Analysts                                                   | 191k         |                  10.5 |                  9.3 |                     0   |                 -7.1 |           -12.1 |            -4.2 |              -1.8 |
| Data Scientists                                                                 | 262k         |                  17.3 |                  9.1 |                     0   |                 -7.1 |           -12.1 |            -4.2 |              -1.8 |

Least affected or growing from cheaper output:

| occupation                                                                | employment   |   baseline_change_pct |   ai_hours_saved_pct |   robot_hours_saved_pct |   ai_effect_jobs_pct |   ai_effect_p10 |   ai_effect_p90 |   wage_effect_pct |
|:--------------------------------------------------------------------------|:-------------|----------------------:|---------------------:|------------------------:|---------------------:|----------------:|----------------:|------------------:|
| Exercise Trainers and Group Fitness Instructors                           | 323k         |                   3.7 |                  0.1 |                     0.3 |                  2   |             0.8 |             4.4 |               0.5 |
| Lifeguards, Ski Patrol, and Other Recreational Protective Service Workers | 158k         |                   2.7 |                  1   |                     0.3 |                  1.2 |            -0.3 |             3.6 |               0.3 |
| Childcare Workers                                                         | 519k         |                  -1   |                  1.4 |                     0.7 |                  0.7 |            -1   |             3.4 |               0.1 |
| Psychiatric Technicians                                                   | 157k         |                  11.1 |                  2.1 |                     0.6 |                  0.3 |            -1.4 |             2.4 |               0.1 |
| Landscaping and Groundskeeping Workers                                    | 953k         |                   2.3 |                  0   |                     2.2 |                  0.2 |            -1.5 |             3.1 |               0.1 |
| Preschool Teachers, Except Special Education                              | 479k         |                   2.2 |                  2.6 |                     0.4 |                 -0.2 |            -1.8 |             1.8 |              -0.1 |
| Painters, Construction and Maintenance                                    | 225k         |                   1.5 |                  0.3 |                     2.4 |                 -0.4 |            -2.2 |             2   |              -0.1 |
| Correctional Officers and Jailers                                         | 380k         |                  -3.7 |                  2.8 |                     0.5 |                 -0.5 |            -3   |             1.8 |              -0.1 |

![Occupation effects](occupation_effects.png)

## Sectors (2030, median)

|       |   ('price_change_pct', 'slow') |   ('price_change_pct', 'base') |   ('price_change_pct', 'fast') |   ('output_change_pct', 'slow') |   ('output_change_pct', 'base') |   ('output_change_pct', 'fast') |
|:------|-------------------------------:|-------------------------------:|-------------------------------:|--------------------------------:|--------------------------------:|--------------------------------:|
| 11    |                          -1.74 |                          -2.17 |                          -2.6  |                            1.96 |                            2.28 |                            2.7  |
| 21    |                          -1.58 |                          -1.91 |                          -2.17 |                            1.97 |                            2.28 |                            2.68 |
| 22    |                          -1.29 |                          -1.55 |                          -1.76 |                            1.65 |                            1.91 |                            2.24 |
| 23    |                          -2.37 |                          -2.94 |                          -3.46 |                            2.04 |                            2.39 |                            2.87 |
| 31-33 |                          -2.24 |                          -2.7  |                          -3.12 |                            2.12 |                            2.45 |                            2.88 |
| 42    |                          -2.14 |                          -2.54 |                          -2.85 |                            1.99 |                            2.28 |                            2.65 |
| 44-45 |                          -2.03 |                          -2.44 |                          -2.78 |                            1.79 |                            2.1  |                            2.44 |
| 48-49 |                          -2.44 |                          -2.99 |                          -3.49 |                            2.13 |                            2.46 |                            2.92 |
| 51    |                          -2.13 |                          -2.48 |                          -2.78 |                            2.08 |                            2.31 |                            2.65 |
| 52    |                          -2.6  |                          -2.98 |                          -3.21 |                            2.13 |                            2.41 |                            2.67 |
| 53    |                          -0.51 |                          -0.61 |                          -0.69 |                            1.06 |                            1.21 |                            1.39 |
| 54    |                          -3.2  |                          -3.62 |                          -4.03 |                            2.46 |                            2.76 |                            3.12 |
| 55    |                          -3.85 |                          -4.39 |                          -4.83 |                            2.1  |                            2.44 |                            2.83 |
| 56    |                          -2.82 |                          -3.36 |                          -3.91 |                            2.19 |                            2.51 |                            2.93 |
| 61    |                          -3.03 |                          -3.54 |                          -3.9  |                            2.65 |                            2.98 |                            3.29 |
| 62    |                          -2.9  |                          -3.44 |                          -3.79 |                            2.55 |                            2.85 |                            3.19 |
| 71    |                          -2.07 |                          -2.45 |                          -2.82 |                            1.92 |                            2.2  |                            2.56 |
| 72    |                          -2.14 |                          -2.66 |                          -3.17 |                            1.98 |                            2.3  |                            2.77 |
| 81    |                          -2.54 |                          -3.06 |                          -3.51 |                            2.17 |                            2.54 |                            2.97 |
| 99    |                          -3    |                          -3.55 |                          -3.99 |                            2.6  |                            2.98 |                            3.39 |

## Sensitivity (base scenario, 2030)

| variant                        |   net_m |   displaced_m |   hours_saved_ai_pct |
|:-------------------------------|--------:|--------------:|---------------------:|
| GPT-4 labels, gamma 0.5 (main) |   -2.72 |          7.2  |                 5.88 |
| human labels                   |   -2.63 |          6.77 |                 5.41 |
| gamma 0 (no frequency weight)  |   -2.74 |          7.17 |                 5.87 |
| gamma 1                        |   -2.72 |          7.17 |                 5.79 |
| BEA labor shares x0.8-1.2      |   -2.72 |          7.2  |                 5.88 |
| elasticity 1.0-2.0             |   -1.37 |          4.86 |                 5.88 |

## Early evidence (descriptive, not causal — Phase 5 does the causal analysis)

Across 695 occupations, the change in employment trend (2022–25 growth minus 2019–22 growth) vs AI exposure: slope -17.7 log points per unit exposure (95% CI -30.9 to -4.6). Most-exposed fifth: -0.3; least-exposed fifth: +5.4 (employment-weighted, log points x100). Pandemic recovery and interest rates overlap this window, so this is a correlation only.

![Early evidence](early_evidence.png)

## v1 vs v2 (base scenario, 2030)

| | v1 | v2 |
|---|---|---|
| Reference | static 2021 employment | BLS 2025–35 projection (146M in 2030) |
| Hours saved | 7.9% (AI only) | 5.5% AI + 1.6% robots |
| Displaced | 8.4M | 6.6M |
| Net | -3.7M | -2.4M |
| Demand | occupation-group elasticity guesses | sector prices through BEA supply chains |

## Limits

- O*NET has no task durations; frequency × importance × relevance stands in for time share.
- Physical tasks are found with a keyword rule (transparent but crude); robot reach and timing are assumptions.
- Sector labor shares and final demand are observed (BEA 2025 Use and Make tables); pass-through and demand elasticities remain assumptions (see sensitivity).
- Exposure labels are from 2023; human and GPT-4 label versions are compared in the sensitivity table.
- Mobility is aggregate (new work and new businesses absorb displaced workers); destinations by occupation come in Phase 4.