# Phase 9b: historical backtest of emergence signals and Future Human Needs engine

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

## 3. Novel, renamed or hype? Phase 9 candidates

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
