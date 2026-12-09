# Phase 11: future skill intelligence

Generated from saved outputs in `reports/phase11/`. Tags: [data], [L] official projection, [model] HCTM conditional
simulation, [X] assumption. Elements: O*NET's 35 skills and 33 knowledge areas ([K]; matched by element ID across 2015, 2020, 2026).

## 1. Knowledge graph [data]

`graph_nodes.csv.gz` / `graph_edges.csv.gz`. Nodes {'task': 18838, 'technology': 8753, 'esco_occupation': 1680, 'occupation': 830, 'skill': 68, 'industry': 20}; edges {'requires': 51612, 'uses': 28731, 'performs': 18206, 'employed_in': 4327, 'esco_match': 1483}. Sources: O*NET 31.0 (skills, knowledge, tasks,
technology, education), OEWS 2025 (employment, wages, industry staffing), BLS EP 2025-35, HCTM 2030 AI hours
saved, Nesta's O*NET-ESCO crosswalk (ESCO CC BY 4.0; Nesta MIT, see `data/external/`).

## 2. Skill metrics, 2030 [data]/[L]/[model]

Demand = employment-weighted importance. AI effect = 2030 demand with HCTM hours saved (3 scenarios x 20
draws, AI + robots) relative to the BLS path. Hours saved are similar across skills (about 6.5%), so
the useful signal is relative: rel. AI effect = the skill's effect minus the all-skill mean; robust share = draws in
which the skill's share of remaining human work rises above its 2025 share. Absolute demand also depends on
reinstatement and demand effects (Phase 8), which this layer does not add.
Durable value = equal-weight percentile ranks of robustness, relative AI effect, wage correlation, complementarity and
transferability (descriptive, not a probability). Education years: what top-quartile users typically hold [X
mapping], not time to learn the skill. Training costs: **not estimated** (no cost data; see DATA_DOWNLOADS).

Top 15 by durable value:

| | type | demand_growth_bls_2030_pct | ai_effect_2030_median_pct | rel_ai_effect_median_pp | robust_share | ai_substitution_pct | complementarity | wage_corr | transfer_emp_share | education_years_top_quartile_users | durable_value |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Therapy and Counseling [K] | knowledge | 2.03 | -5.83 | 0.67 | 1.00 | 5.83 | 0.33 | 0.21 | 0.11 | 3.33 | 0.72 |
| Medicine and Dentistry [K] | knowledge | 2.40 | -5.84 | 0.65 | 1.00 | 5.83 | 0.27 | 0.17 | 0.11 | 2.94 | 0.71 |
| Biology [K] | knowledge | 2.72 | -5.76 | 0.75 | 1.00 | 5.74 | 0.29 | 0.31 | 0.06 | 3.87 | 0.71 |
| Education and Training [K] | knowledge | 1.69 | -6.31 | 0.08 | 1.00 | 6.36 | 0.17 | 0.35 | 0.37 | 4.31 | 0.70 |
| Psychology [K] | knowledge | 1.81 | -6.21 | 0.25 | 1.00 | 6.22 | 0.23 | 0.31 | 0.17 | 3.65 | 0.70 |
| Monitoring | skill | 1.64 | -6.43 | -0.04 | 0.30 | 6.48 | 0.00 | 0.65 | 0.77 | 3.70 | 0.68 |
| Sociology and Anthropology [K] | knowledge | 1.87 | -6.11 | 0.32 | 1.00 | 6.15 | 0.24 | 0.27 | 0.08 | 3.94 | 0.67 |
| Science | skill | 3.05 | -6.20 | 0.28 | 1.00 | 6.21 | 0.11 | 0.59 | 0.04 | 4.70 | 0.66 |
| Chemistry [K] | knowledge | 2.10 | -5.87 | 0.48 | 1.00 | 5.89 | 0.37 | 0.14 | 0.04 | 3.78 | 0.66 |
| Public Safety and Security [K] | knowledge | 1.56 | -6.21 | 0.20 | 0.75 | 6.23 | 0.34 | -0.02 | 0.32 | 1.71 | 0.62 |
| Learning Strategies | skill | 1.74 | -6.54 | -0.08 | 0.68 | 6.52 | -0.05 | 0.59 | 0.33 | 4.06 | 0.62 |
| Physics [K] | knowledge | 2.04 | -6.07 | 0.30 | 1.00 | 6.12 | 0.21 | 0.23 | 0.04 | 2.63 | 0.62 |
| Food Production [K] | knowledge | 1.77 | -5.80 | 0.79 | 0.90 | 5.63 | 0.34 | -0.46 | 0.07 | 0.98 | 0.61 |
| Philosophy and Theology [K] | knowledge | 1.63 | -6.05 | 0.44 | 1.00 | 6.04 | 0.26 | 0.14 | 0.01 | 3.73 | 0.61 |
| Operation and Control | skill | 1.76 | -6.16 | 0.41 | 0.77 | 5.99 | 0.31 | -0.12 | 0.14 | 0.75 | 0.60 |

Bottom 10:

| | type | demand_growth_bls_2030_pct | ai_effect_2030_median_pct | rel_ai_effect_median_pp | robust_share | ai_substitution_pct | complementarity | wage_corr | transfer_emp_share | education_years_top_quartile_users | durable_value |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Mathematics [K] | knowledge | 1.53 | -6.70 | -0.24 | 0.00 | 6.70 | -0.34 | 0.46 | 0.46 | 3.40 | 0.35 |
| Mathematics | skill | 1.66 | -6.77 | -0.28 | 0.02 | 6.75 | -0.37 | 0.58 | 0.16 | 3.30 | 0.35 |
| Management of Financial Resources | skill | 1.94 | -6.86 | -0.41 | 0.30 | 6.87 | -0.32 | 0.56 | 0.08 | 2.61 | 0.33 |
| Computers and Electronics [K] | knowledge | 1.55 | -6.77 | -0.34 | 0.00 | 6.80 | -0.41 | 0.50 | 0.45 | 3.15 | 0.33 |
| Telecommunications [K] | knowledge | 1.52 | -6.52 | -0.10 | 0.00 | 6.54 | -0.06 | 0.22 | 0.04 | 2.45 | 0.33 |
| Technology Design | skill | 2.02 | -6.88 | -0.41 | 0.45 | 6.88 | -0.29 | 0.55 | 0.02 | 2.90 | 0.31 |
| Sales and Marketing [K] | knowledge | 1.38 | -6.74 | -0.22 | 0.00 | 6.72 | -0.18 | -0.06 | 0.23 | 1.85 | 0.29 |
| Administrative [K] | knowledge | 1.22 | -6.84 | -0.35 | 0.00 | 6.81 | -0.41 | 0.20 | 0.40 | 2.28 | 0.26 |
| Programming | skill | 2.15 | -7.26 | -0.92 | 0.20 | 7.42 | -0.45 | 0.58 | 0.03 | 3.18 | 0.26 |
| Economics and Accounting [K] | knowledge | 1.40 | -6.91 | -0.47 | 0.00 | 6.95 | -0.44 | 0.31 | 0.14 | 2.41 | 0.22 |

## 3. Historical validation [data]

**A. Skill-intensity forecast, as of 2015 -> realized 2015-25** (composition of employment only; 747 occupations):

| | spearman | mae_x1000 |
|---|---|---|
| none | nan | 6.55 |
| momentum | 0.08 | 6.17 |
| half_momentum | 0.08 | 6.18 |

Lowest error: momentum (6.17 x1e-3, 6% below no-change); momentum Spearman 0.08. Momentum barely improves on no-change and has almost no rank information: 2012-15 composition shifts are a weak guide to 2015-25, so HCTM does not extrapolate skill-demand trends.

**B. Wage premia.** Rank correlation of 2015 and 2025 premia across the 68 elements: 0.96 (stable).
Did elements with high 2015 premia gain employment intensity by 2025? Spearman 0.79.

**C. O*NET revisions 2015 -> 2026** (mean within-occupation importance change, common SOC codes). Largest rises:
Computers and Electronics (+0.15), Administrative (+0.13), Education and Training (+0.11), Production and Processing (+0.10), English Language (+0.10). Largest falls:
Operations Analysis (-0.10), Management of Personnel Resources (-0.09), Science (-0.07), Persuasion (-0.04), Psychology (-0.04).

**D. 'Hot' technologies (O*NET 25.1, 2020) six years later (31.0):**

| | n | still_listed | median_log_growth | mean_log_growth |
|---|---|---|---|---|
| False | 8004.00 | 0.94 | 0.00 | -0.05 |
| True | 796.00 | 0.91 | 0.00 | -0.14 |

Hot-flagged technologies were still listed 91% of the time vs 94% for others; median change in occupations listing them +0.00 vs +0.00 (log points).

## 4. Limitations
- Importance ratings are O*NET's occupational averages; workers within an occupation differ.
- AI effects use hours saved one-for-one; reinstatement and demand effects (Phase 8) are not in the skill layer.
- BLS projections embed BLS AI assumptions; adding HCTM savings may double count part of them.
- The 2025->2010 SOC mapping splits employment equally across matched codes [X].
- No ESCO skills (only occupation links); no training-cost data.
