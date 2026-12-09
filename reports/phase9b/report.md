# Phase 9b: historical backtests, Future Human Needs engine, reused published models

Generated from saved outputs (`reports/phase9/backtest/`, `reports/phase9b/`). Tags: [data] observed, [model] model
output, [assumption] assumption-driven.

## 1. Historical backtest: could 2015 signals anticipate the 2018 SOC restructuring? [data]/[model]

Design: predictors only from O*NET 20.1 (Oct 2015) and OEWS 2012-2015; outcome = SOC 2010 code split, or a new
named code carved out of an 'All Other' residual, in SOC 2018 (crosswalk published Nov 2017).

- Crosswalk 2010 -> 2018 (2018 codes): {'unchanged': 681, 'renamed': 85, 'carved_from_residual': 37, 'split': 33, 'merged': 31}.
- 37 of 818 SOC 2010 codes were restructured.
- Single-signal AUC (95% bootstrap interval):

| | auc | lo | hi |
|---|---|---|---|
| n_emerging_new | 0.531 | 0.457 | 0.629 |
| emerging_share | 0.502 | 0.433 | 0.574 |
| max_novelty | 0.525 | 0.446 | 0.617 |
| write_ins | 0.533 | 0.467 | 0.613 |
| n_onet_detail | 0.667 | 0.584 | 0.751 |
| n_emerging_rev | 0.493 | 0.461 | 0.531 |
| residual | 0.696 | 0.615 | 0.776 |
| growth_12_15 | 0.596 | 0.500 | 0.690 |
| log_emp_15 | 0.647 | 0.569 | 0.724 |

- Cross-validated logistic AUC (5-fold x 20): baselines only (residual flag, 2012-15 growth, size)
  0.791 (sd 0.067); O*NET signals only
  0.649 (sd 0.120); combined 0.790
  (sd 0.076).
- Text match of 2015 new-work clusters to new 2018 titles: recall 0.157, precision@20
  0.05; null (titles permuted from unchanged codes) recall mean
  0.166, 95th pct 0.243.
- Fate of 402 O*NET 20.1 'New' emerging tasks by O*NET 25.1: {'incorporated': 0.56, 'still_emerging': 0.303, 'not_retained': 0.137}.
  AUC of novelty / write-ins for incorporation: novelty 0.506, write_ins 0.464.

**Negative finding (kept).** Emerging-task text signals (count, share, novelty, write-ins) carry no measurable
information about the 2018 restructuring (AUC 0.49-0.53, intervals include 0.5) and text matching does no better
than a permutation null. Simple baselines (an 'All Other' residual code, size, recent growth) reach CV AUC
0.79; O*NET's own detail codes (.01, .02 ...) are the only informative O*NET signal
(AUC 0.67) and add nothing once baselines are included. Decision: the Phase 9 Emerging
Occupation Index keeps equal weights as a descriptive ranking, is **not** promoted as a predictor of official
occupational recognition, and its weights are not learned from this backtest (37 events; the text features
show no signal to weight). The outcome is administrative (SOC revisions), not economic emergence; the 2020-2025
employment of the new codes is too sparse in OEWS to test (see `post2018_growth.csv`).

## 2. Future Human Needs engine, 2030 conditional simulation [model]/[assumption]

Channels: time saving (H ranges), proportional re-spending of freed hours (X), goods-time complementarity
s1 = s0 (t1/t0)^psi (X, Becker 1965), substitution of purchased services by AI (H), Leontief production and
2025 jobs per $M. Adoption 2030 [0.4, 0.8] (S).
500 draws. Baselines: ATUS 2025 (O), BEA 2025 PCE by sector (O, total $20.87 trillion in the 20 sectors).
Leisure Engel elasticities (Aguiar et al. 2021) are an interface only (unvalidated).

### Time use change, population average, minutes per day

| | p5 | median | p95 |
|---|---|---|---|
| personal_care | +0.0 | +0.0 | +0.0 |
| eating | +0.6 | +1.0 | +1.6 |
| household | -1.6 | -0.1 | +1.3 |
| purchasing | -6.1 | -3.1 | -1.1 |
| care_household | -0.4 | -0.0 | +0.3 |
| care_nonhousehold | +0.1 | +0.1 | +0.2 |
| work | -0.0 | +0.0 | +0.0 |
| education | -2.9 | -1.2 | +0.2 |
| civic | +0.1 | +0.2 | +0.4 |
| leisure | +2.5 | +4.3 | +6.9 |
| phone_mail | -2.3 | -1.3 | -0.6 |
| other | +0.1 | +0.2 | +0.3 |

### Spending change by need domain, $M per year (2025 prices)

| | spend_2025 | p5 | median | p95 | median_pct |
|---|---|---|---|---|---|
| household_chores | 333,778 | -4,655 | -2,143 | 8 | -1 |
| shopping | 309,499 | -5,745 | -2,721 | -235 | -1 |
| caregiving | 319,159 | -7,581 | -3,179 | 844 | -1 |
| learning | 138,189 | -17,221 | -9,898 | -3,659 | -7 |
| admin_communication | 160,156 | -26,477 | -14,790 | -5,524 | -9 |
| leisure_media | 885,094 | 4,496 | 8,857 | 15,517 | 1 |
| eating | 1,603,728 | 6,076 | 13,144 | 27,788 | 1 |
| civic_social | 117,402 | 438 | 952 | 1,810 | 1 |

### Jobs change by sector (median and 90% range)

| | p5 | median | p95 |
|---|---|---|---|
| Agriculture | +191 | +425 | +684 |
| Mining | +15 | +168 | +331 |
| Utilities | +96 | +304 | +526 |
| Construction | +228 | +501 | +804 |
| Manufacturing | +2,374 | +6,951 | +11,696 |
| Wholesale | -43 | +1,650 | +3,368 |
| Retail | -1,606 | +13,679 | +29,886 |
| Transportation | -2,911 | +387 | +3,271 |
| Information | -4,079 | -1,372 | +1,491 |
| Finance | -12,000 | -6,168 | -1,976 |
| Real estate | -199 | +747 | +1,678 |
| Professional services | -36,336 | -19,852 | -7,114 |
| Management | +1,198 | +2,135 | +3,777 |
| Admin and support | -4,126 | -1,851 | +63 |
| Education | -83,853 | -47,745 | -17,821 |
| Health and social assistance | -25,847 | -6,819 | +9,721 |
| Arts and recreation | +9,603 | +17,025 | +29,253 |
| Accommodation and food | +49,554 | +88,311 | +162,010 |
| Other services | -4,854 | +33 | +5,390 |
| Government | -431 | +848 | +2,089 |

### Occupations most affected (median jobs)

Largest declines:

| | occupation | jobs_median |
|---|---|---|
| 25-2021 | Elementary School Teachers, Except Special Education | -5,595 |
| 25-2031 | Secondary School Teachers, Except Special and Career/Technical Education | -4,288 |
| 25-2022 | Middle School Teachers, Except Special and Career/Technical Education | -2,504 |
| 25-3031 | Substitute Teachers, Short-Term | -1,722 |
| 15-1252 | Software Developers | -1,530 |
| 29-1141 | Registered Nurses | -1,500 |
| 43-6014 | Secretaries and Administrative Assistants, Except Legal, Medical, and Executive | -1,479 |
| 11-9032 | Education Administrators, Kindergarten through Secondary | -1,309 |

Largest gains:

| | occupation | jobs_median |
|---|---|---|
| 35-3023 | Fast Food and Counter Workers | +21,013 |
| 35-3031 | Waiters and Waitresses | +13,636 |
| 35-2014 | Cooks, Restaurant | +8,518 |
| 35-1012 | First-Line Supervisors of Food Preparation and Serving Workers | +6,487 |
| 41-2011 | Cashiers | +4,718 |
| 35-3011 | Bartenders | +4,117 |
| 35-2011 | Cooks, Fast Food | +3,897 |
| 41-2031 | Retail Salespersons | +3,649 |

Reading: median direct shifts are -32.7 $bn in domains where AI substitutes for purchased services or saves time, and +23.0 $bn in domains that gain time (leisure, eating out, civic); the largest cut is 'admin_communication'. After the budget closes (savings re-spent across all PCE), the median net jobs change is +49,360 - a reallocation from professional, financial and education services toward food service, recreation and retail, small against 20.9 $tn of PCE.

Limits: jobs use 2025 jobs per $M (no 2025-2030 productivity growth); the 61/62 intensity is corrected for public
school and hospital staff (see VALIDATION_LOG), but occupations within a sector follow the 2025 OEWS staffing mix,
which in Education is dominated by K-12 teachers while household education spending is mostly tuition, so the
teacher rows overstate K-12 exposure. Every magnitude inherits the H/X ranges; none is validated against history
(ATUS 2003-2025 and PCE-by-function history needed - see docs/DATA_DOWNLOADS.md).

## 3. Time use 2003-2024 and leisure Engel curves (ATUS microdata) [data]/[model]

Hours per day, all persons 15+, weighted (2020 uses the pandemic weight; travel assigned to its activity):

| | 2003 | 2007 | 2019 | 2024 |
|---|---|---|---|---|
| care_household | 0.56 | 0.53 | 0.49 | 0.51 |
| care_nonhousehold | 0.28 | 0.20 | 0.19 | 0.17 |
| civic | 0.32 | 0.35 | 0.30 | 0.30 |
| eating | 1.21 | 1.24 | 1.18 | 1.24 |
| education | 0.47 | 0.43 | 0.46 | 0.42 |
| household | 1.83 | 1.84 | 1.78 | 2.01 |
| leisure | 5.11 | 5.11 | 5.19 | 5.07 |
| other | 0.19 | 0.20 | 0.28 | 0.21 |
| personal_care | 9.34 | 9.33 | 9.62 | 9.80 |
| phone_mail | 0.19 | 0.19 | 0.16 | 0.18 |
| purchasing | 0.82 | 0.78 | 0.75 | 0.68 |
| work | 3.69 | 3.81 | 3.61 | 3.43 |

Leisure minutes per day:

| | 2003 | 2007 | 2019 | 2024 |
|---|---|---|---|---|
| computer_leisure | 7.8 | 8.4 | 10.3 | 12.1 |
| events | 5.9 | 5.6 | 4.6 | 3.3 |
| games | 9.8 | 11.3 | 15.4 | 22.0 |
| leisure_travel | 13.7 | 14.4 | 12.9 | 10.0 |
| other_leisure | 6.5 | 6.4 | 6.0 | 6.4 |
| reading | 21.9 | 21.1 | 16.2 | 16.8 |
| relaxing | 19.9 | 17.5 | 18.8 | 21.9 |
| socializing | 46.7 | 43.6 | 38.2 | 35.1 |
| sports | 19.7 | 20.8 | 20.1 | 20.4 |
| tv | 154.8 | 157.4 | 168.8 | 156.0 |

Leisure Engel curves, 2003-2007 cells (sex x age x education x weekend x year; year fixed effects): marginal share
beta, mean minutes, elasticity. Approximation of Aguiar et al. (2021), without their instrument (E).

| | beta | mean_minutes | elasticity |
|---|---|---|---|
| computer_leisure | 0.003 | 8.570 | 0.112 |
| events | 0.013 | 5.740 | 0.695 |
| games | 0.049 | 10.739 | 1.394 |
| leisure_travel | 0.028 | 14.238 | 0.600 |
| other_leisure | 0.026 | 6.657 | 1.188 |
| reading | 0.100 | 22.058 | 1.396 |
| relaxing | 0.108 | 18.669 | 1.786 |
| socializing | 0.101 | 45.115 | 0.687 |
| sports | 0.039 | 19.661 | 0.612 |
| tv | 0.533 | 156.022 | 1.051 |

**Hindcast (2003-07 -> 2015-19, no leakage).** Given the observed change in total discretionary time, how well does
each rule predict the change in each component? RMSE, minutes per day:
broad categories none 2.70, proportional 3.12, engel 3.34, trend_2003_07 6.76;
leisure sub-activities none 4.65, proportional 4.23, engel 4.17, trend_2003_07 4.09.

| | observed | none | proportional | engel | trend_2003_07 |
|---|---|---|---|---|---|
| computer_leisure | +2.2 | +0.0 | +0.1 | +0.0 | +0.3 |
| events | -0.8 | +0.0 | +0.1 | +0.1 | -1.8 |
| games | +4.7 | +0.0 | +0.2 | +0.2 | +4.0 |
| leisure_travel | -1.7 | +0.0 | +0.2 | +0.1 | +2.8 |
| other_leisure | -0.2 | +0.0 | +0.1 | +0.1 | -0.1 |
| reading | -5.0 | +0.0 | +0.4 | +0.5 | -3.2 |
| relaxing | +0.5 | +0.0 | +0.3 | +0.5 | -5.2 |
| socializing | -6.0 | +0.0 | +0.7 | +0.5 | -7.4 |
| sports | -0.1 | +0.0 | +0.3 | +0.2 | +2.1 |
| tv | +11.2 | +0.0 | +2.5 | +2.6 | +1.2 |

**Finding.** At the broad level no reallocation rule beats 'no change': composition moved for reasons other than
total time (purchasing time fell 8 minutes per day from 2003 to 2024 as
e-commerce grew; personal care and sleep rose). Inside leisure, Engel and proportional rules beat 'no change' only
slightly, the 2003-07 linear trend is best by a hair, and all miss the dominant shifts (games, computer leisure and,
to 2019, TV up; socializing and reading down) - technology changing what people do with the same free time, not
income-like Engel effects. Decision: the needs engine keeps
the proportional default; Engel weights are stored (E) but not promoted; a technology-driven composition channel
(new goods) is needed and is added to the Phase 10 plan. Plausibility check: the engine's 2030 median purchasing
time cut (-3.1 min/day over 5 years) is
1.6x the 2003-2024 pace
(-2.0 min per 5 years, the e-commerce era): same order, faster.

## 4. Engel elasticities from the Consumer Expenditure Survey [data]/[model]

Log spending on log total expenditure across income quintiles, 3 survey years, year fixed effects (E;
cross-sectional, not causal; per-person version divides by household size).

| | elasticity | se | budget_share | elasticity_per_person |
|---|---|---|---|---|
| Food at home | 0.64 | 0.02 | 0.08 | 0.34 |
| Food away from home | 1.09 | 0.03 | 0.05 | 1.13 |
| Shelter | 0.75 | 0.02 | 0.21 | 0.58 |
| Healthcare | 0.67 | 0.02 | 0.08 | 0.39 |
| Entertainment | 1.18 | 0.04 | 0.05 | 1.36 |
| Fees and admissions | 1.82 | 0.03 | 0.01 | 2.47 |
| Education | 1.32 | 0.24 | 0.02 | 1.94 |
| Reading | 1.12 | 0.10 | 0.00 | 1.20 |
| Personal care products and services | 0.99 | 0.03 | 0.01 | 0.95 |
| Transportation | 1.08 | 0.04 | 0.17 | 1.09 |
| Personal insurance and pensions | 2.44 | 0.16 | 0.12 | 3.30 |
| Cash contributions | 1.15 | 0.07 | 0.03 | 1.30 |

Use: income channel for the needs engine (Phase 10, with HCTM's SFC household income by quintile). Spending on
fees and admissions, education and eating out rises faster than income; food at home, utilities and health
less so. All 101 items are in `cex_engel_elasticities.csv`.

## 5. Occupational mobility network (del Rio-Chanona et al. 2021): replication and HCTM shock [model]

Replication of their automation-shock run with their code and data: max absolute difference in per-occupation
unemployment change 1.4e-13 (long-term 4.8e-13); correlation 1.000000.
**Exact replication.**

HCTM shock: v3 2030 task savings mapped to their 464 Census occupations (Census 2010 code list + BLS SOC 2010->2018 crosswalk for 445 occupations, title similarity for 5; 100% of SOC employment matched; unmatched nodes get the mean shock),
5-year sigmoid, total labor demand held constant (their assumption: a reallocation, not a level shock).

- Aggregate unemployment: network 5.26% -> 5.30%;
  complete network (no mobility frictions) 4.11% -> 4.11%.
- Occupation demand changes range -3.7% to +4.2%; unemployment-rate changes
  -0.45 to +0.54 pp with the network, ~0 without it.

Largest increases (pp):

| | demand_change_pct | du_network_pp | du_complete_pp |
|---|---|---|---|
| accountants and auditors | -3.51 | +0.54 | +0.01 |
| secretaries and administrative assistants | -3.19 | +0.53 | +0.00 |
| miscellaneous managers, including funeral service managers and postmasters and mail superintendents | -2.88 | +0.48 | +0.00 |
| financial managers | -3.17 | +0.44 | +0.00 |
| bookkeeping, accounting, and auditing clerks | -3.53 | +0.41 | +0.01 |
| chief executives and legislators | -1.55 | +0.38 | +0.00 |
| software developers, applications and systems software | -3.34 | +0.37 | +0.01 |
| first-line supervisors of office and administrative support workers | -2.95 | +0.37 | +0.00 |

By group (mean pp):

| | du_network_pp | du_complete_pp |
|---|---|---|
| Computer, engineering, and science | +0.20 | +0.00 |
| Management, business, and financial | +0.18 | +0.00 |
| Legal | +0.15 | +0.00 |
| Sales and related | +0.14 | +0.00 |
| Education, training and library | +0.13 | +0.00 |
| Office and administrative support | +0.12 | +0.00 |
| Architecture and engineering | +0.10 | +0.00 |
| Arts, design, entertainment, sports and media | +0.09 | +0.00 |
| Community and social service | +0.08 | +0.00 |
| Life, physical and social science | +0.06 | +0.00 |
| Healthcare practitioners and technical  | +0.01 | -0.00 |
| Healthcare support | -0.02 | -0.00 |
| Protective service | -0.07 | -0.00 |
| Personal care and service  | -0.08 | -0.00 |
| Installation, maintenance and repair | -0.14 | -0.00 |
| Farming, fishing and forestry | -0.15 | -0.00 |
| Production | -0.16 | -0.00 |
| Transportation and material moving | -0.17 | -0.00 |
| Food preparation and serving | -0.21 | -0.00 |
| Construction and extraction | -0.22 | -0.00 |

Reading: HCTM's 2030 AI shock is small as a reallocation (a few % of demand per occupation), so aggregate
unemployment barely moves; mobility frictions concentrate it in office, management, finance and software
occupations, whose network neighbours are hit by the same shock. This is the occupation-level complement to
HCTM's SFC aggregate (which carries the demand-level effect); the two are not added.

## 6. Missing inputs

OECD AI Papers No. 59 PDF; BEA NIPA Table 2.4.5 history; Census-SOC occupation crosswalk.

## 7. Novel, renamed or hype? Phase 9 candidates

| | index | class | reason |
|---|---|---|---|
| drones / drone / drone technology | 0.658 | unresolved | missing: novelty, persistence, sources, employment/demand |
| vital | 0.253 | unresolved | missing: novelty, persistence, sources, employment/demand |
| monitor, aircraft, airport, airspace | 0.192 | unresolved | missing: sources, employment/demand |
| interventions | 0.157 | unresolved | missing: novelty, persistence, sources, employment/demand |
| family members | 0.108 | unresolved | missing: novelty, sources, employment/demand |
| safety equipment | 0.087 | unresolved | missing: novelty, persistence, sources, employment/demand |
| gis / systems gis | 0.038 | unresolved | missing: novelty, persistence, sources, employment/demand |
| crime | 0.012 | unresolved | missing: novelty, persistence, sources, employment/demand |
| production, estimate, scale, analyzing | -0.043 | unresolved | missing: sources, employment/demand |
| physical education | -0.073 | unresolved | missing: novelty, persistence, sources, employment/demand |
| wildlife | -0.123 | unresolved | missing: novelty, persistence, sources, employment/demand |
| employees, train, action, develop | -0.128 | unresolved | missing: sources, employment/demand |
| beverages | -0.213 | unresolved | missing: novelty, persistence, sources, employment/demand |
| customers, apply, check, claimants | -0.311 | unresolved | missing: sources, employment/demand |
| economic | -0.360 | renamed | similarity 0.96 to existing work |
| jewelry | -0.549 | renamed | similarity 0.93 to existing work |
| parts, appliances, contact vendors, equipment | -0.562 | unresolved | missing: sources, employment/demand |

Counts: {'unresolved': 15, 'renamed': 2}. None qualifies as 'novel': O*NET is a single
source type and no candidate yet has independent employment or demand evidence (BFS applications, OEWS codes,
job-ad series). That is the honest state, not a model failure.
