# Phase 3: Labor market rebuild

771 occupations, 143.7M workers (BLS OEWS May 2025), O*NET 2025 task ratings, BLS Employment Projections 2025–35 as the no-AI baseline, BEA 2025 total requirements for supply chains.

## Pipeline (each stage separate, see `labor_v2/model.py`)

exposure → feasibility → adoption → productivity → displacement → mobility, new work, new businesses, wages.

Share of all task time (O*NET-weighted) by automation channel: AI-exposed 51%, physical (robot) 15%, neither 35%. Each task is in at most one channel, so cognitive and physical automation are never counted twice.

## Results vs the BLS no-AI baseline

| Scenario | Year | No-AI jobs | Hours saved AI / robot | Displaced | Gained (demand) | New work | New businesses | Net (80% range) | Wage effect |
|---|---|---|---|---|---|---|---|---|---|
| slow | 2030 | 145.9M | 5.1% / 1.0% | 6.0M | 0.1M | 4.5M | 0.31M | **-1.0M** (-2.6 to +0.3) | -1.0% |
| slow | 2035 | 148.2M | 6.4% / 3.3% | 10.0M | 0.1M | 7.6M | 0.51M | **-1.8M** (-4.3 to +0.3) | -1.7% |
| base | 2030 | 145.9M | 5.5% / 1.6% | 7.0M | 0.1M | 3.9M | 0.35M | **-2.6M** (-4.5 to -0.9) | -1.2% |
| base | 2035 | 148.2M | 7.4% / 4.0% | 11.8M | 0.1M | 6.6M | 0.59M | **-4.5M** (-7.4 to -1.8) | -2.0% |
| fast | 2030 | 145.9M | 6.3% / 2.3% | 8.6M | 0.1M | 3.2M | 0.44M | **-4.9M** (-8.1 to -2.3) | -1.4% |
| fast | 2035 | 148.2M | 9.3% / 4.4% | 14.5M | 0.1M | 5.4M | 0.75M | **-8.2M** (-13.7 to -4.1) | -2.4% |

Means of joint simulations (components add up); no cross-scenario average.

## Occupations (base scenario, end-2030, 150k+ workers)

Most affected:

| occupation                                                                      | employment   |   baseline_change_pct |   ai_hours_saved_pct |   robot_hours_saved_pct |   ai_effect_jobs_pct |   ai_effect_p10 |   ai_effect_p90 |   wage_effect_pct |
|:--------------------------------------------------------------------------------|:-------------|----------------------:|---------------------:|------------------------:|---------------------:|----------------:|----------------:|------------------:|
| Payroll and Timekeeping Clerks                                                  | 153k         |                  -7.9 |                 10.2 |                     0   |                 -7.9 |           -16.4 |            -4.5 |              -2   |
| Bookkeeping, Accounting, and Auditing Clerks                                    | 1374k        |                  -2.8 |                 10.2 |                     0   |                 -7.9 |           -15.8 |            -4.5 |              -2   |
| Network and Computer Systems Administrators                                     | 314k         |                  -2   |                  9.8 |                     0.2 |                 -7.7 |           -14.7 |            -4.5 |              -1.9 |
| Computer Occupations, All Other                                                 | 435k         |                   2.6 |                 10   |                     0   |                 -7.7 |           -12.8 |            -4.5 |              -1.9 |
| Eligibility Interviewers, Government Programs                                   | 155k         |                   0.8 |                  9.9 |                     0   |                 -7.7 |           -12.6 |            -4.5 |              -1.9 |
| Insurance Claims and Policy Processing Clerks                                   | 214k         |                  -0.9 |                 10.2 |                     0   |                 -7.6 |           -15.7 |            -4.3 |              -1.9 |
| Software Developers                                                             | 1688k        |                   5.1 |                 10   |                     0   |                 -7.5 |           -18.6 |            -4.3 |              -2   |
| Medical Secretaries and Administrative Assistants                               | 962k         |                   2.4 |                  9.1 |                     0   |                 -7.5 |           -12.6 |            -4.7 |              -1.9 |
| Court, Municipal, and License Clerks                                            | 180k         |                   1.7 |                  9.7 |                     0   |                 -7.4 |           -12.3 |            -4.3 |              -1.8 |
| Secretaries and Administrative Assistants, Except Legal, Medical, and Executive | 1707k        |                  -3   |                  8.9 |                     0.6 |                 -7.4 |           -12.2 |            -4.7 |              -1.9 |
| Billing and Posting Clerks                                                      | 404k         |                  -0   |                  9.4 |                     0.4 |                 -7.4 |           -17.1 |            -4.5 |              -1.9 |
| Software Quality Assurance Analysts and Testers                                 | 187k         |                   2.8 |                  9.9 |                     0   |                 -7.4 |           -19   |            -4.2 |              -2   |

Least affected or growing from cheaper output:

| occupation                                                                | employment   |   baseline_change_pct |   ai_hours_saved_pct |   robot_hours_saved_pct |   ai_effect_jobs_pct |   ai_effect_p10 |   ai_effect_p90 |   wage_effect_pct |
|:--------------------------------------------------------------------------|:-------------|----------------------:|---------------------:|------------------------:|---------------------:|----------------:|----------------:|------------------:|
| Exercise Trainers and Group Fitness Instructors                           | 323k         |                   3.7 |                  0.1 |                     0.3 |                  1.8 |             0.6 |             4.3 |               0.4 |
| Lifeguards, Ski Patrol, and Other Recreational Protective Service Workers | 158k         |                   2.7 |                  1   |                     0.3 |                  0.9 |            -0.5 |             3.3 |               0.2 |
| Landscaping and Groundskeeping Workers                                    | 953k         |                   2.3 |                  0   |                     2.2 |                  0   |            -1.6 |             2.5 |               0   |
| Childcare Workers                                                         | 519k         |                  -1   |                  1.4 |                     0.7 |                 -0.1 |            -1.5 |             2.2 |              -0   |
| Painters, Construction and Maintenance                                    | 225k         |                   1.5 |                  0.3 |                     2.4 |                 -0.4 |            -2.3 |             2.1 |              -0.1 |
| Psychiatric Technicians                                                   | 157k         |                  11.1 |                  2.1 |                     0.6 |                 -0.5 |            -1.9 |             1.4 |              -0.1 |
| Security Guards                                                           | 1283k        |                   0.4 |                  1.9 |                     1   |                 -0.8 |            -3.3 |             1.4 |              -0.2 |
| Preschool Teachers, Except Special Education                              | 479k         |                   2.2 |                  2.6 |                     0.4 |                 -0.9 |            -2.4 |             0.7 |              -0.2 |

![Occupation effects](occupation_effects.png)

## Sectors (2030, median)

|       |   ('price_change_pct', 'slow') |   ('price_change_pct', 'base') |   ('price_change_pct', 'fast') |   ('output_change_pct', 'slow') |   ('output_change_pct', 'base') |   ('output_change_pct', 'fast') |
|:------|-------------------------------:|-------------------------------:|-------------------------------:|--------------------------------:|--------------------------------:|--------------------------------:|
| 11    |                          -2.33 |                          -3.01 |                          -3.82 |                            2.04 |                            2.59 |                            3.23 |
| 21    |                          -2.37 |                          -2.83 |                          -3.37 |                            2.05 |                            2.45 |                            2.8  |
| 22    |                          -1.85 |                          -2.17 |                          -2.56 |                            1.7  |                            1.98 |                            2.27 |
| 23    |                          -2.38 |                          -2.89 |                          -3.49 |                            2.04 |                            2.47 |                            2.82 |
| 31-33 |                          -2.86 |                          -3.37 |                          -4    |                            2.2  |                            2.59 |                            2.97 |
| 42    |                          -2.36 |                          -2.73 |                          -3.15 |                            2.09 |                            2.42 |                            2.76 |
| 44-45 |                          -2.03 |                          -2.39 |                          -2.8  |                            1.81 |                            2.12 |                            2.4  |
| 48-49 |                          -2.32 |                          -2.83 |                          -3.39 |                            2.03 |                            2.43 |                            2.79 |
| 51    |                          -2.66 |                          -3.05 |                          -3.47 |                            2.25 |                            2.51 |                            2.83 |
| 52    |                          -2.84 |                          -3.31 |                          -3.67 |                            2.31 |                            2.59 |                            2.85 |
| 53    |                          -2.3  |                          -2.69 |                          -3.06 |                            2.01 |                            2.31 |                            2.59 |
| 54    |                          -2.2  |                          -2.52 |                          -2.89 |                            2.02 |                            2.3  |                            2.59 |
| 55    |                          -2.46 |                          -2.78 |                          -3.16 |                            2.12 |                            2.4  |                            2.66 |
| 56    |                          -2.34 |                          -2.75 |                          -3.28 |                            2.03 |                            2.39 |                            2.7  |
| 61    |                          -1.97 |                          -2.24 |                          -2.54 |                            1.74 |                            1.95 |                            2.13 |
| 62    |                          -2.17 |                          -2.5  |                          -2.82 |                            1.91 |                            2.14 |                            2.36 |
| 71    |                          -2.14 |                          -2.51 |                          -2.96 |                            1.92 |                            2.23 |                            2.53 |
| 72    |                          -1.92 |                          -2.42 |                          -2.94 |                            1.75 |                            2.14 |                            2.47 |
| 81    |                          -2.16 |                          -2.54 |                          -3    |                            1.92 |                            2.24 |                            2.57 |
| 99    |                          -2.29 |                          -2.64 |                          -3.07 |                            2.05 |                            2.34 |                            2.66 |

## Sensitivity (base scenario, 2030)

| variant                               |   net_m |   displaced_m |   hours_saved_ai_pct |
|:--------------------------------------|--------:|--------------:|---------------------:|
| GPT-4 labels, gamma 0.5 (main)        |   -2.88 |          7.51 |                 5.88 |
| human labels                          |   -2.78 |          7.07 |                 5.41 |
| gamma 0 (no frequency weight)         |   -2.91 |          7.48 |                 5.87 |
| gamma 1                               |   -2.88 |          7.48 |                 5.79 |
| labor share 0.35-0.65 (pre-fix range) |   -1.64 |          5.54 |                 5.88 |
| elasticity 1.0-2.0                    |   -1.68 |          5.35 |                 5.88 |

## Early evidence (descriptive, not causal — Phase 5 does the causal analysis)

Across 695 occupations, the change in employment trend (2022–25 growth minus 2019–22 growth) vs AI exposure: slope -17.7 log points per unit exposure (95% CI -30.9 to -4.6). Most-exposed fifth: -0.3; least-exposed fifth: +5.4 (employment-weighted, log points x100). Pandemic recovery and interest rates overlap this window, so this is a correlation only.

![Early evidence](early_evidence.png)

## v1 vs v2 (base scenario, 2030)

| | v1 | v2 |
|---|---|---|
| Reference | static 2021 employment | BLS 2025–35 projection (146M in 2030) |
| Hours saved | 7.9% (AI only) | 5.5% AI + 1.6% robots |
| Displaced | 8.4M | 7.0M |
| Net | -3.7M | -2.6M |
| Demand | occupation-group elasticity guesses | sector prices through BEA supply chains |

## Limits

- O*NET has no task durations; frequency × importance × relevance stands in for time share.
- Physical tasks are found with a keyword rule (transparent but crude); robot reach and timing are assumptions.
- Sector labor shares (now 0.2–0.4 of gross output), demand elasticities and final-demand weights are provisional until the BEA Use and Make tables are added. The sensitivity table shows net jobs move by about 1M with this choice — the largest open input.
- Exposure labels are from 2023; human and GPT-4 label versions are compared in the sensitivity table.
- Mobility is aggregate (new work and new businesses absorb displaced workers); destinations by occupation come in Phase 4.