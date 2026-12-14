# Phase 22: scenario-conditioned life simulation

Conditional accounting of how a day and a household budget change when the labour market and technology change, on one common basis: scenario, horizon, mechanism and Phase 16 vintage. **Not a forecast of any person's life.** Where no model exists nothing is estimated.

## Identities (hold by construction and are tested)

- 24 hours: every group day and every scenario day sums to 1440 minutes (max error 4.5e-13).
- Group shares sum to the 15+ population in every scenario (max error 2.2e-16); budget categories sum to total expenditure (max error $1.5e-11).

## Who spends time how (ATUS 2023-24, hours per day, people 15+)

| group | share_of_people_15+ | work | personal_care | household | care_household | care_nonhousehold | purchasing | education | eating | leisure |
|---|---|---|---|---|---|---|---|---|---|---|
| employed_full_time | 0.51 | 6.09 | 9.44 | 1.54 | 0.52 | 0.13 | 0.58 | 0.08 | 1.16 | 3.98 |
| employed_part_time | 0.13 | 2.78 | 10.03 | 2.09 | 0.56 | 0.16 | 0.74 | 0.9 | 1.14 | 4.91 |
| unemployed | 0.03 | 0.52 | 10.61 | 2.35 | 0.55 | 0.2 | 0.57 | 1.34 | 1.27 | 5.93 |
| retired_proxy | 0.17 | 0.02 | 10.05 | 2.76 | 0.14 | 0.26 | 0.84 | 0.01 | 1.42 | 7.51 |
| other_not_in_labour_force | 0.16 | 0.1 | 10.45 | 2.27 | 0.81 | 0.21 | 0.74 | 1.27 | 1.22 | 6.14 |

Unemployed people are a separate group: their larger leisure is not comparable to an employed person's leisure. Self-employed workers are **unavailable** (class of worker is not in the ATUS summary file; not imputed). Retired is a proxy: not in the labour force and 65+.

Difference between the unemployed and full-time employed day (minutes per day, observed group difference, **not** the causal effect of losing a job):

| index | minutes_per_day |
|---|---|
| work | -334.0 |
| personal_care | 70.0 |
| household | 49.0 |
| care_household | 2.0 |
| care_nonhousehold | 5.0 |
| purchasing | -1.0 |
| education | 76.0 |
| eating | 6.0 |
| leisure | 117.0 |

## Population day by scenario and horizon (with new tasks; unemployment from Phase 16)

| horizon | scenario | unemployment_% | work | leisure | household | education |
|---|---|---|---|---|---|---|
| 2030 | slow | 5.6 | 208.1 | 307.0 | 118.0 | 24.7 |
| 2035 | slow | 7.2 | 204.9 | 308.2 | 118.4 | 25.4 |
| 2030 | base | 5.1 | 209.0 | 306.7 | 117.8 | 24.5 |
| 2035 | base | 6.7 | 205.9 | 307.8 | 118.3 | 25.2 |
| 2030 | fast | 3.8 | 211.7 | 305.8 | 117.5 | 23.9 |
| 2035 | fast | 1.7 | 215.7 | 304.3 | 116.9 | 23.0 |

Minutes per day. Participation, age structure, FT/PT split and hours of employed people are held at 2023-24 values, so the population-level change is small; the heterogeneity between groups is the larger fact. The fast 2035 scenario's 1.7% unemployment is the Phase 16 upper bound (no labour-supply constraint on AI-investment demand). 2035 carries composition effects only (no technology time-savings inputs beyond 2030).

Technology channel (Phase 9b conditional simulation, 2030 base, median / 5th / 95th percentile of each activity separately, so p5 and p95 rows are not one coherent draw; minutes per day):

| tech | household | purchasing | leisure | eating |
|---|---|---|---|---|
| none | 117.8 | 40.2 | 306.7 | 73.1 |
| tech_median | 117.7 | 37.1 | 310.9 | 74.0 |
| tech_p5 | 118.0 | 34.7 | 313.9 | 74.8 |
| tech_p95 | 117.4 | 38.5 | 309.1 | 73.6 |

## Household budgets (CEX 2025 income quintiles)

Income change is a **sweep**, not a forecast: no model of displaced households' income exists. Budget shares at baseline and after a 30% income fall (total expenditure elasticity to income 0.53, estimated here across quintiles):

Baseline shares:

| category | q1 | q3 | q5 |
|---|---|---|---|
| Alcoholic beverages | 0.006 | 0.006 | 0.009 |
| Apparel and services | 0.022 | 0.022 | 0.027 |
| Education | 0.021 | 0.013 | 0.03 |
| Entertainment | 0.043 | 0.04 | 0.058 |
| Food | 0.136 | 0.141 | 0.115 |
| Healthcare | 0.104 | 0.088 | 0.062 |
| Housing | 0.427 | 0.355 | 0.303 |
| Personal care products and services | 0.011 | 0.012 | 0.012 |
| Tobacco products and smoking supplies | 0.008 | 0.006 | 0.002 |
| Transportation | 0.153 | 0.178 | 0.158 |
| other | 0.069 | 0.139 | 0.223 |

After -30% income:

| category | q1 | q3 | q5 |
|---|---|---|---|
| Alcoholic beverages | 0.005 | 0.006 | 0.009 |
| Apparel and services | 0.021 | 0.022 | 0.026 |
| Education | 0.02 | 0.012 | 0.028 |
| Entertainment | 0.04 | 0.038 | 0.055 |
| Food | 0.137 | 0.142 | 0.118 |
| Healthcare | 0.108 | 0.092 | 0.065 |
| Housing | 0.434 | 0.363 | 0.312 |
| Personal care products and services | 0.011 | 0.011 | 0.012 |
| Tobacco products and smoking supplies | 0.01 | 0.007 | 0.002 |
| Transportation | 0.147 | 0.171 | 0.153 |
| other | 0.067 | 0.136 | 0.219 |

## Hindcasts

- ATUS 2019 -> 2023: composition model MAE 4.36 min vs last value 3.83; gain -0.53 min, 95% CI [-1.18, 0.08]. Group composition explains almost none of the 2019-2023 change; the change is within groups (e.g. remote work). **Not promoted** as a predictor of the day; kept as accounting.
- CEX 2024 -> 2025 (Engel elasticities from 2023-24 only): share MAE Engel 0.40 pp, proportional 0.39 pp, last value 0.39 pp. Engel curves do **not** beat proportional growth over one year, so category shifts in the sweep are illustrative. (The protocol's 2019->2023 CEX window is unavailable: tables cover 2023-25.)

## Not modelled (stated, not estimated)

- ageing and participation
- hours reduction for employed workers
- income of displaced households
- healthcare and education outcomes beyond time and spending
- 2035 technology time savings (no inputs)
- self-employed people
