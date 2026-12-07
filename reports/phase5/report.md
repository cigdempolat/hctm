# Phase 5: Causal evidence, sensitivity and model checks

## A. Did AI-exposed occupations lose jobs after ChatGPT? (event study, OEWS May 2019–2025)

675 occupations present in all seven surveys. Exposure is standardized (1 sd = one employment-weighted standard deviation across occupations). Coefficients compare each year with May 2022.

| outcome    | exposure                   | spec                             |   b2025_pct |   ci_low |   ci_high |   perm_p_2025 |   pretrend_p |
|:-----------|:---------------------------|:---------------------------------|------------:|---------:|----------:|--------------:|-------------:|
| employment | GPT-4 labels, E1 + half E2 | A. group x year effects          |       -0.13 |    -2.34 |      1.95 |         0.947 |        0.019 |
| employment | GPT-4 labels, E1 + half E2 | B. + exposure-specific pre-trend |       -4.29 |    -7.68 |     -0.57 |         0.047 |        0.616 |
| employment | GPT-4 labels, E1 + half E2 | C. year effects only             |       -1.65 |    -3.11 |     -0.15 |         0.28  |        0.002 |
| employment | GPT-4 labels, E1 only      | A. group x year effects          |       -0.31 |    -2.06 |      1.41 |       nan     |        0.946 |
| employment | GPT-4 labels, E1 only      | B. + exposure-specific pre-trend |        0.08 |    -2.59 |      3.58 |       nan     |        0.831 |
| employment | Human labels, E1 + half E2 | A. group x year effects          |        0.61 |    -1.13 |      3.74 |       nan     |        0.014 |
| employment | Human labels, E1 + half E2 | B. + exposure-specific pre-trend |       -2.56 |    -5.58 |      2.68 |       nan     |        0.696 |
| mean wage  | GPT-4 labels, E1 + half E2 | A. group x year effects          |       -0.96 |    -1.68 |      0.04 |       nan     |        0     |
| mean wage  | GPT-4 labels, E1 + half E2 | B. + exposure-specific pre-trend |        0.7  |    -0.22 |      1.94 |       nan     |        0.001 |

**Reading:**

- Comparing occupations within the same major group (A), employment in 2025 is -0.1% per sd of exposure (95% CI -2.3 to +2.0): no detectable effect. But the pre-2022 coefficients are not flat (pre-trend p = 0.019): exposed occupations were growing faster in 2019–2022.
- Allowing each exposure level its own pre-2022 trend (B, pre-trend p = 0.62), exposed occupations fell below their trend after 2022: -4.3% per sd by 2025 (95% CI -7.7 to -0.6; permutation p = 0.047).
- Which is right depends on whether the 2019–22 surge of exposed (office and tech) jobs would have continued. If it was a one-off (remote work, tech hiring boom), A is closer; if it would have continued, B is. So the range for the AI effect so far is about 0% to -4% per sd, not a single number.
- Robustness: with E1-only exposure neither specification finds an effect, and with human labels B is weaker and its interval includes zero (see table).
- The Phase 3 model implies -1.16% per sd by 2025 in the same regression, inside the interval of A and inside the interval of B.

![Event study](event_study.png)

## B. Which assumptions drive the forecasts? (Sobol, base scenario, 2030)

3840 model runs over 13 uncertain inputs (ranges as in the Monte Carlo).

**Net jobs, millions (Phase 3)** — mean -2.50, 80% range -4.61 to -0.83

| parameter                                    |   ST |    S1 |
|:---------------------------------------------|-----:|------:|
| new work created                             | 0.42 |  0.4  |
| when AI handles work-week tasks (capability) | 0.29 |  0.18 |
| demand response to prices                    | 0.25 |  0.2  |
| cost savings passed to prices                | 0.09 |  0.08 |
| robot timing                                 | 0.03 |  0.03 |
| share of physical tasks robots take          | 0.02 | -0    |

**Unemployment rate, % (Phase 4)** — mean 7.08, 80% range 5.26 to 9.17

| parameter                                    |   ST |    S1 |
|:---------------------------------------------|-----:|------:|
| new work created                             | 0.61 |  0.57 |
| when AI handles work-week tasks (capability) | 0.35 |  0.24 |
| cost savings passed to prices                | 0.04 |  0.05 |
| robot timing                                 | 0.02 |  0    |
| AI adoption speed (fit to surveys)           | 0.02 |  0.04 |
| share of physical tasks robots take          | 0.01 | -0.01 |

**Lowest-paid fifth real income vs no-AI, % (Phase 4)** — mean 1.03, 80% range 0.28 to 2.00

| parameter                                    |   ST |   S1 |
|:---------------------------------------------|-----:|-----:|
| when AI handles work-week tasks (capability) | 0.55 | 0.57 |
| cost savings passed to prices                | 0.32 | 0.26 |
| new work created                             | 0.03 | 0.02 |
| AI adoption speed (fit to surveys)           | 0.02 | 0    |
| wage response                                | 0.02 | 0.03 |
| demand response to prices                    | 0.02 | 0.02 |

ST = share of variance this input is involved in (with interactions); S1 = alone.

![Sobol](sobol_net_jobs.png)

## C. Does the fitted model reproduce the data? (posterior predictive checks)

- Share of work hours saved by gen AI (survey series): 75% of 8 observed points fall inside the model's 80% predictive band.
- Holdout (fit without the last two survey points, then predict them): observed 2.17%, 2.08%; predicted median 2.67%, 3.11% (80%: 2.18–2.93, 2.33–3.41).
- The model over-predicts the held-out points: the 2026 plateau in the survey is not in the fitted curve, so the near-term adoption path may be too fast.
- Capability and technology-adoption models were already scored out of sample in Phase 2.

![PPC](ppc_hours_saved.png)

## Limits

- OEWS is a cross-section survey, not a panel; May 2021–2025 national totals are rebuilt from industry files. Small occupations are noisy (occupations under 1,000 workers dropped; regressions weighted).
- Exposure labels are from 2023 and describe tasks, not adoption. An event study cannot separate AI from other 2023–25 shocks that hit exposed occupations differently (interest rates, tech layoffs).
- Sobol indices hold the scenario at 'base'; the slow/base/fast scenario choice moves results by a similar amount and is not included.