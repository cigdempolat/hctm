# Phase 6: Civilization modules and a day in 2030

Base scenario unless stated. Tags: [data] observed, [model] simulation output, [assumption] stated assumption, [illustrative] fictional framing. Sources and classes: `data/catalog/civilization_parameters.yaml`.

## Social adaptation: who uses AI

[data] Pew: adults who use AI chatbots, 2024 → 2026: 18–29 55→66%, 30–49 41→61%, 50–64 25→42%, 65+ 12→23%. [model] Two-point logistic per age group, ceiling 85–98% [assumption]:

|       |   2025 |   2030 median |   2030 p10 |   2030 p90 |
|:------|-------:|--------------:|-----------:|-----------:|
| 18-29 |     61 |            81 |         79 |         82 |
| 30-49 |     51 |            84 |         81 |         87 |
| 50-64 |     33 |            74 |         72 |         76 |
| 65+   |     17 |            56 |         55 |         57 |

[data] Home broadband ranges from 54% (income under $30k) to 94% (over $100k); used as an access multiplier on AI use [assumption].

## Education: which credentials hold up

[model] Jobs by typical entry education (BLS), 2025→end-2030, % change:

| education                         |   workers_2025_m |   no_ai_growth_pct |   ai_hours_saved_pct |   robot_hours_saved_pct |   ai_effect_pct |   net_pct |
|:----------------------------------|-----------------:|-------------------:|---------------------:|------------------------:|----------------:|----------:|
| No formal educational credential  |             37.1 |                1.2 |                  1.8 |                     3.3 |            -2.9 |      -1.8 |
| High school diploma or equivalent |             47.1 |                0.3 |                  5.5 |                     1.4 |            -4.6 |      -4.3 |
| Some college, no degree           |              2.5 |               -2.4 |                  9   |                     0.5 |            -6.9 |      -9.3 |
| Postsecondary nondegree award     |              9.7 |                2.8 |                  3.3 |                     1.8 |            -2.6 |       0.2 |
| Associate's degree                |              3.2 |                2.6 |                  5.1 |                     0.7 |            -3.2 |      -0.7 |
| Bachelor's degree                 |             37.3 |                2.9 |                  7.6 |                     0.1 |            -5.2 |      -2.3 |
| Master's degree                   |              3.1 |                5.2 |                  6.1 |                     0.1 |            -3.4 |       1.7 |
| Doctoral or professional degree   |              3.8 |                3.3 |                  6.4 |                     0.1 |            -3.9 |      -0.6 |

[data] Teens using ChatGPT for schoolwork: 13% (2023), 26% (2024). [model] 2030: 77% (80%: 63%–88%).

## Health care

- [data] Health spending 18.0% of GDP (2024); [data] 65+ share 18.9% (2025) → about 20% (2030).
- [model] Aging alone raises care demand per person by 1.6% by 2030 (range 1.4–1.8%).
- [model] Health workforce (13.0M): BLS projects +4.0% by 2030; AI and robots add the equivalent of 5.6% more hours. Capacity gap vs aging demand: -2.4 points without AI, -8.0 with AI (negative = capacity grows faster than demand).
- [model] Health prices -3.4%: spending share 2030 19.5% of GDP without AI (CMS path) vs 18.9% with AI for the same care.

## Resources: electricity

| Scenario | Data-center share of US power 2030 | Added demand vs 2023 | Price pressure (80%) | Lower-income budget | Higher-income budget |
|---|---|---|---|---|---|
| slow | 9.5% | +6.0% | +3.0% (1.6–4.4) | 0.12% | 0.04% |
| base | 11.8% | +8.8% | +4.3% (2.4–6.5) | 0.17% | 0.06% |
| fast | 15.3% | +13.5% | +6.8% (3.5–9.9) | 0.27% | 0.10% |

[data] LBNL: 4.4% (2023); 11.8% (9.5–15.3%) by 2030. Price response and budget shares are assumptions.

## Wealth distribution (Phase 4 economy, 2030)

| run          |   income_gini_5groups |   income_top_fifth_share |   wealth_top_fifth_share |   wealth_bottom_two_fifths_share |   fund_owns_pct |
|:-------------|----------------------:|-------------------------:|-------------------------:|---------------------------------:|----------------:|
| 2025         |                 0.179 |                    0.342 |                    0.482 |                            0.203 |           0     |
| no_ai        |                 0.19  |                    0.351 |                    0.52  |                            0.174 |           0     |
| status_quo   |                 0.188 |                    0.35  |                    0.519 |                            0.175 |           0     |
| ubi          |                 0.186 |                    0.348 |                    0.519 |                            0.174 |           0     |
| citizen_fund |                 0.187 |                    0.349 |                    0.52  |                            0.174 |           0.708 |
| retraining   |                 0.188 |                    0.349 |                    0.519 |                            0.175 |           0     |
| shorter_week |                 0.188 |                    0.349 |                    0.519 |                            0.174 |           0     |

[model] Without new policy the top fifth's share of wealth is 51.9% vs 52.0% without AI. Inequality here is between pay fifths only.

## A day in 2030

![Day](day_2030.png)

### Maya, 27 — customer service representative

[illustrative] Maya is a fictional composite; every number below comes from the simulation tables.

[model] Chance of still working as a customer service representative at the end of 2030 (base scenario): 89%; moved to another job: 4%; unemployed: 7%.

[model] AI and robots handle about 8% of this occupation's task hours. Under current policy the workday stays 8.1 h; firms take the saving as output or fewer staff. With a shorter-week policy it would be about 7.9 h.

[model] Real disposable income of this pay fifth (Q2) vs a no-AI 2030: +0.4% (status quo policy; +2.1% with a profit-funded UBI).

[model+assumption] Chance of using AI chatbots by 2030: 78% (from Pew age trends, adjusted for home-internet access by income). An AI user saves an assumed 5–30% of shopping, errand and email time; in this model it goes to leisure.

[data+assumption] Data centers could use 11.8% of US power by 2030 (LBNL); with an assumed price response this adds about 4% to electricity prices, roughly 0.2% of a lower-income budget.

[model] Average 2030 day (averaged over the chance of job loss and of using AI): sleep 9.0 h, paid work 7.5 h, leisure 3.2 h, housework 1.1 h. Biggest change vs 2025: leisure & sport +0.29 h, paid work -0.59 h.

[illustrative] One way the hours could fall on the clock: 06:30–07:17 personal care; 07:17–07:30 eating; 07:30–11:15 paid work; 11:15–11:33 eating; 11:33–15:17 paid work; 15:17–15:45 learning / job search; 15:45–16:06 shopping & errands; 16:06–17:09 housework; 17:09–17:42 caring for family; 17:42–17:47 civic & religious; 17:47–17:51 calls, mail, email; 17:51–18:02 other; 18:02–18:16 eating; 18:16–21:26 leisure & sport; 21:26–06:28 sleep.
### Daniel, 41 — registered nurse

[illustrative] Daniel is a fictional composite; every number below comes from the simulation tables.

[model] Chance of still working as a registered nurse at the end of 2030 (base scenario): 92%; moved to another job: 2%; unemployed: 6%.

[model] AI and robots handle about 6% of this occupation's task hours. Under current policy the workday stays 8.1 h; firms take the saving as output or fewer staff. With a shorter-week policy it would be about 7.9 h.

[model] Real disposable income of this pay fifth (Q5) vs a no-AI 2030: -0.2% (status quo policy; +0.5% with a profit-funded UBI).

[model+assumption] Chance of using AI chatbots by 2030: 98% (from Pew age trends, adjusted for home-internet access by income). An AI user saves an assumed 5–30% of shopping, errand and email time; in this model it goes to leisure.

[model] Average 2030 day (averaged over the chance of job loss and of using AI): sleep 8.7 h, paid work 7.6 h, leisure 2.9 h, housework 1.4 h. Biggest change vs 2025: leisure & sport +0.27 h, paid work -0.46 h.

[illustrative] One way the hours could fall on the clock: 06:30–07:15 personal care; 07:15–07:29 eating; 07:29–11:17 paid work; 11:17–11:37 eating; 11:37–15:25 paid work; 15:25–15:37 learning / job search; 15:37–16:03 shopping & errands; 16:03–17:24 housework; 17:24–18:16 caring for family; 18:16–18:19 helping others; 18:19–18:26 civic & religious; 18:26–18:31 calls, mail, email; 18:31–18:44 other; 18:44–18:59 eating; 18:59–21:51 leisure & sport; 21:51–06:30 sleep.
### Priya, 35 — software developer

[illustrative] Priya is a fictional composite; every number below comes from the simulation tables.

[model] Chance of still working as a software developer at the end of 2030 (base scenario): 86%; moved to another job: 5%; unemployed: 8%.

[model] AI and robots handle about 10% of this occupation's task hours. Under current policy the workday stays 8.1 h; firms take the saving as output or fewer staff. With a shorter-week policy it would be about 7.9 h.

[model] Real disposable income of this pay fifth (Q5) vs a no-AI 2030: -0.2% (status quo policy; +0.5% with a profit-funded UBI).

[model+assumption] Chance of using AI chatbots by 2030: 98% (from Pew age trends, adjusted for home-internet access by income). An AI user saves an assumed 5–30% of shopping, errand and email time; in this model it goes to leisure.

[model] Average 2030 day (averaged over the chance of job loss and of using AI): sleep 8.7 h, paid work 7.4 h, leisure 2.9 h, housework 1.4 h. Biggest change vs 2025: leisure & sport +0.33 h, paid work -0.68 h.

[illustrative] One way the hours could fall on the clock: 06:30–07:15 personal care; 07:15–07:29 eating; 07:29–11:11 paid work; 11:11–11:31 eating; 11:31–15:13 paid work; 15:13–15:29 learning / job search; 15:29–15:56 shopping & errands; 15:56–17:18 housework; 17:18–18:11 caring for family; 18:11–18:15 helping others; 18:15–18:22 civic & religious; 18:22–18:26 calls, mail, email; 18:26–18:40 other; 18:40–18:55 eating; 18:55–21:51 leisure & sport; 21:51–06:30 sleep.
### Marcus, 52 — long-haul truck driver

[illustrative] Marcus is a fictional composite; every number below comes from the simulation tables.

[model] Chance of still working as a long-haul truck driver at the end of 2030 (base scenario): 92%; moved to another job: 2%; unemployed: 6%.

[model] AI and robots handle about 6% of this occupation's task hours. Under current policy the workday stays 8.1 h; firms take the saving as output or fewer staff. With a shorter-week policy it would be about 8.0 h.

[model] Real disposable income of this pay fifth (Q3) vs a no-AI 2030: +0.2% (status quo policy; +1.7% with a profit-funded UBI).

[model+assumption] Chance of using AI chatbots by 2030: 71% (from Pew age trends, adjusted for home-internet access by income). An AI user saves an assumed 5–30% of shopping, errand and email time; in this model it goes to leisure.

[data+assumption] Data centers could use 11.8% of US power by 2030 (LBNL); with an assumed price response this adds about 4% to electricity prices, roughly 0.2% of a lower-income budget.

[model] Average 2030 day (averaged over the chance of job loss and of using AI): sleep 8.7 h, paid work 7.6 h, leisure 3.1 h, housework 1.5 h. Biggest change vs 2025: leisure & sport +0.24 h, paid work -0.47 h.

[illustrative] One way the hours could fall on the clock: 06:30–07:15 personal care; 07:15–07:30 eating; 07:30–11:18 paid work; 11:18–11:38 eating; 11:38–15:26 paid work; 15:26–15:37 learning / job search; 15:37–16:01 shopping & errands; 16:01–17:29 housework; 17:29–17:50 caring for family; 17:50–18:01 helping others; 18:01–18:12 civic & religious; 18:12–18:18 calls, mail, email; 18:18–18:27 other; 18:27–18:42 eating; 18:42–21:46 leisure & sport; 21:46–06:30 sleep.
### Linda, 47 — bookkeeping clerk

[illustrative] Linda is a fictional composite; every number below comes from the simulation tables.

[model] Chance of still working as a bookkeeping clerk at the end of 2030 (base scenario): 87%; moved to another job: 5%; unemployed: 8%.

[model] AI and robots handle about 10% of this occupation's task hours. Under current policy the workday stays 8.1 h; firms take the saving as output or fewer staff. With a shorter-week policy it would be about 7.9 h.

[model] Real disposable income of this pay fifth (Q3) vs a no-AI 2030: +0.2% (status quo policy; +1.7% with a profit-funded UBI).

[model+assumption] Chance of using AI chatbots by 2030: 81% (from Pew age trends, adjusted for home-internet access by income). An AI user saves an assumed 5–30% of shopping, errand and email time; in this model it goes to leisure.

[data+assumption] Data centers could use 11.8% of US power by 2030 (LBNL); with an assumed price response this adds about 4% to electricity prices, roughly 0.2% of a lower-income budget.

[model] Average 2030 day (averaged over the chance of job loss and of using AI): sleep 8.7 h, paid work 7.4 h, leisure 3.1 h, housework 1.5 h. Biggest change vs 2025: leisure & sport +0.31 h, paid work -0.66 h.

[illustrative] One way the hours could fall on the clock: 06:30–07:15 personal care; 07:15–07:30 eating; 07:30–11:13 paid work; 11:13–11:33 eating; 11:33–15:15 paid work; 15:15–15:29 learning / job search; 15:29–15:54 shopping & errands; 15:54–17:23 housework; 17:23–17:45 caring for family; 17:45–17:56 helping others; 17:56–18:07 civic & religious; 18:07–18:13 calls, mail, email; 18:13–18:22 other; 18:22–18:38 eating; 18:38–21:46 leisure & sport; 21:46–06:30 sleep.
### Rosa, 33 — restaurant cook

[illustrative] Rosa is a fictional composite; every number below comes from the simulation tables.

[model] Chance of still working as a restaurant cook at the end of 2030 (base scenario): 94%; moved to another job: 1%; unemployed: 5%.

[model] AI and robots handle about 4% of this occupation's task hours. Under current policy the workday stays 8.1 h; firms take the saving as output or fewer staff. With a shorter-week policy it would be about 8.0 h.

[model] Real disposable income of this pay fifth (Q1) vs a no-AI 2030: +1.0% (status quo policy; +2.7% with a profit-funded UBI).

[model+assumption] Chance of using AI chatbots by 2030: 58% (from Pew age trends, adjusted for home-internet access by income). An AI user saves an assumed 5–30% of shopping, errand and email time; in this model it goes to leisure.

[data+assumption] Data centers could use 11.8% of US power by 2030 (LBNL); with an assumed price response this adds about 4% to electricity prices, roughly 0.2% of a lower-income budget.

[model] Average 2030 day (averaged over the chance of job loss and of using AI): sleep 9.0 h, paid work 7.7 h, leisure 3.1 h, housework 1.0 h. Biggest change vs 2025: leisure & sport +0.20 h, paid work -0.42 h.

[illustrative] One way the hours could fall on the clock: 06:30–07:17 personal care; 07:17–07:30 eating; 07:30–11:20 paid work; 11:20–11:38 eating; 11:38–15:27 paid work; 15:27–15:52 learning / job search; 15:52–16:13 shopping & errands; 16:13–17:15 housework; 17:15–17:47 caring for family; 17:47–17:52 civic & religious; 17:52–17:56 calls, mail, email; 17:56–18:08 other; 18:08–18:21 eating; 18:21–21:26 leisure & sport; 21:26–06:28 sleep.
### Walter, 71 — retiree

[illustrative] Walter is a fictional composite; every number below comes from the simulation tables.

[model] Not in the labor model. Benefits are fixed in dollars, so lower prices (-1.6% by 2030) raise their real value by about 1.6%.

[model+assumption] Chance of using AI chatbots by 2030: 39% (from Pew age trends, adjusted for home-internet access by income). An AI user saves an assumed 5–30% of shopping, errand and email time; in this model it goes to leisure.

[data+assumption] Data centers could use 11.8% of US power by 2030 (LBNL); with an assumed price response this adds about 4% to electricity prices, roughly 0.2% of a lower-income budget.

[model] Health care: aging raises demand per person by about 1.6% by 2030; AI lowers health prices about 3.4%.

[model] Average 2030 day (averaged over the chance of job loss and of using AI): sleep 8.9 h, paid work 1.1 h, leisure 7.0 h, housework 2.7 h. Biggest change vs 2025: leisure & sport +0.10 h, shopping & errands -0.05 h.

[illustrative] One way the hours could fall on the clock: 06:30–07:16 personal care; 07:16–07:39 eating; 07:39–08:13 paid work; 08:13–08:43 eating; 08:43–09:17 paid work; 09:17–10:07 shopping & errands; 10:07–12:50 housework; 12:50–12:58 caring for family; 12:58–13:13 helping others; 13:13–13:40 civic & religious; 13:40–13:58 calls, mail, email; 13:58–14:14 other; 14:14–14:37 eating; 14:37–21:37 leisure & sport; 21:37–06:29 sleep.
### Jayden, 17 — high school student

[illustrative] Jayden is a fictional composite; every number below comes from the simulation tables.

[data] Teen use of ChatGPT for schoolwork rose from 13% (2023) to 26% (2024); [model+assumption] it reaches 77% by 2030 (ceiling 60–95% assumed).

[model+assumption] Chance of using AI chatbots by 2030: 78% (from Pew age trends, adjusted for home-internet access by income). An AI user saves an assumed 5–30% of shopping, errand and email time; in this model it goes to leisure.

[data+assumption] Data centers could use 11.8% of US power by 2030 (LBNL); with an assumed price response this adds about 4% to electricity prices, roughly 0.2% of a lower-income budget.

[model] Average 2030 day (averaged over the chance of job loss and of using AI): sleep 10.1 h, paid work 0.7 h, leisure 5.9 h, housework 0.7 h. Biggest change vs 2025: leisure & sport +0.28 h, learning / job search -0.19 h.

[illustrative] One way the hours could fall on the clock: 06:30–07:22 personal care; 07:22–07:43 eating; 07:43–09:40 learning / job search; 09:40–10:02 paid work; 10:02–10:30 eating; 10:30–11:48 learning / job search; 11:48–12:09 paid work; 12:09–12:30 shopping & errands; 12:30–13:11 housework; 13:11–13:16 caring for family; 13:16–13:19 helping others; 13:19–13:50 civic & religious; 13:50–13:59 calls, mail, email; 13:59–14:08 other; 14:08–14:30 eating; 14:30–20:26 leisure & sport; 20:26–06:30 sleep.

## Limits

- Time use comes from ATUS age averages (all days, workers and non-workers mixed); workdays are rebuilt by rescaling. No commute, weekday/weekend or parent detail.
- Home time savings from AI, the electricity price response and budget shares are assumptions (ranges given).
- Profiles are fictional composites; their odds come from their occupation's average, not from individual traits.
- Retirees and students are outside the labor and stock-flow models; only price and access channels apply.
- Electricity uses one scenario mapping (slow = low end of LBNL range, fast = high end).