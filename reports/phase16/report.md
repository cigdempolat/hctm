# Phase 16 report - unified occupational demand model

Occupational jobs now come from the multi-sector stock-flow model (`economy.msfc`) for every draw, so displacement,
new tasks, price/income-driven demand, AI investment demand and input-output spillovers are in one accounting system.
200 shared draws per scenario (seed 16), 3 scenarios x 2 mechanisms, horizons 2030 and 2035.
Conditional simulations, not predictions.

## Accounting gate (acceptance criterion a-c)
Max relative error over all scenarios, mechanisms, draws and horizons: **4.9e-10**
(occupations = sectors = aggregate; decomposition telescopes; stock-flow residual). Gate: < 1e-6 -> **passed**.
No-AI run reproduces the BLS aggregate path and BLS industry employment growth by sector (fixed point, < 1e-8).

## Staffing drift backtest (criterion d) - fit 2022->2023, predict 2025, lambda chosen on 2021->2022 => 2023
| model | lambda | abs_error_share_of_jobs | improvement_vs_static | ci_low | ci_high |
|---|---|---|---|---|---|
| static_2023 | 0.0000 | 0.0747 | nan | nan | nan |
| cell | 0.0000 | 0.0747 | 0.0000 | -0.0000 | 0.0000 |
| cell_big | 0.1500 | 0.0720 | 0.0027 | 0.0012 | 0.0043 |
| occupation | 0.2000 | 0.0707 | 0.0041 | 0.0024 | 0.0058 |
| major_group | 0.1500 | 0.0729 | 0.0018 | 0.0010 | 0.0026 |

Promoted: **occupation** (lambda 0.2). Improvement is small (about 0.4 pp
of jobs misallocated) but its 95% CI excludes zero. 2021 is excluded as a start year (COVID-depressed leisure and
hospitality). Some 2022-25 occupation trends may reflect OEWS coding changes; drift is clipped at 15%/yr (set before testing).

## Decomposition of the AI effect on jobs (base scenario, millions, median of draws, vs technology-neutral path)
| horizon | mechanism | displacement | new_tasks | product_demand_direct | product_demand_spillover | new_activity_direct | new_activity_spillover | total | unemployment_median |
|---|---|---|---|---|---|---|---|---|---|
| 2030 | demand_only | -8.42 | 0.00 | -0.22 | -0.17 | 0.98 | 0.62 | -7.18 | 8.92 |
| 2030 | with_new_tasks | -8.42 | 4.67 | 0.55 | 0.19 | 1.03 | 0.65 | -1.40 | 5.12 |
| 2035 | demand_only | -13.69 | 0.00 | -0.47 | -0.31 | 0.81 | 0.52 | -13.44 | 12.91 |
| 2035 | with_new_tasks | -13.69 | 7.81 | 0.79 | 0.27 | 0.90 | 0.56 | -3.85 | 6.69 |

Reading: displacement is the largest term; whether it is offset depends almost entirely on the new-task share
(class H). Lower prices raise product demand only when incomes hold up (with new tasks); under demand-only the
income loss outweighs the price effect. AI investment adds 1-2M jobs in the base scenario (construction, utilities,
equipment, software), half of it through supply chains.

## All scenarios (millions vs no-AI path; unemployment %)
| horizon | scenario | mechanism | total_m_median | total_m_p10 | total_m_p90 | unemployment_median |
|---|---|---|---|---|---|---|
| 2030 | slow | demand_only | -7.00 | -12.93 | -4.75 | 8.80 |
| 2030 | slow | with_new_tasks | -2.08 | -5.35 | -0.19 | 5.57 |
| 2035 | slow | demand_only | -12.74 | -23.92 | -9.14 | 12.45 |
| 2035 | slow | with_new_tasks | -4.65 | -9.76 | -1.52 | 7.21 |
| 2030 | base | demand_only | -7.18 | -14.10 | -4.53 | 8.92 |
| 2030 | base | with_new_tasks | -1.40 | -5.09 | 0.83 | 5.12 |
| 2035 | base | demand_only | -13.44 | -26.17 | -9.43 | 12.91 |
| 2035 | base | with_new_tasks | -3.85 | -9.38 | -0.19 | 6.69 |
| 2030 | fast | demand_only | -6.50 | -15.14 | -3.46 | 8.47 |
| 2030 | fast | with_new_tasks | 0.65 | -3.84 | 3.34 | 3.77 |
| 2035 | fast | demand_only | -7.18 | -22.62 | -2.44 | 8.85 |
| 2035 | fast | with_new_tasks | 5.38 | -2.62 | 10.83 | 1.74 |

## Infrastructure-constrained variant (class X: AI investment x 1/electricity pressure)
| scenario | variant | factor | horizon | mechanism | new_activity_m | total_m | unemployment |
|---|---|---|---|---|---|---|---|
| base | unconstrained | 1.00 | 2030 | demand_only | 1.60 | -7.18 | 8.92 |
| base | unconstrained | 1.00 | 2030 | with_new_tasks | 1.68 | -1.40 | 5.12 |
| base | unconstrained | 1.00 | 2035 | demand_only | 1.33 | -13.44 | 12.91 |
| base | unconstrained | 1.00 | 2035 | with_new_tasks | 1.46 | -3.85 | 6.69 |
| base | electricity_constrained | 0.67 | 2030 | demand_only | 1.08 | -7.73 | 9.29 |
| base | electricity_constrained | 0.67 | 2030 | with_new_tasks | 1.13 | -1.93 | 5.47 |
| base | electricity_constrained | 0.67 | 2035 | demand_only | 0.89 | -13.87 | 13.19 |
| base | electricity_constrained | 0.67 | 2035 | with_new_tasks | 0.98 | -4.35 | 7.02 |
| fast | unconstrained | 1.00 | 2030 | demand_only | 4.00 | -6.50 | 8.47 |
| fast | unconstrained | 1.00 | 2030 | with_new_tasks | 4.27 | 0.65 | 3.77 |
| fast | unconstrained | 1.00 | 2035 | demand_only | 9.78 | -7.18 | 8.85 |
| fast | unconstrained | 1.00 | 2035 | with_new_tasks | 11.43 | 5.38 | 1.74 |
| fast | electricity_constrained | 0.67 | 2030 | demand_only | 2.69 | -7.84 | 9.36 |
| fast | electricity_constrained | 0.67 | 2030 | with_new_tasks | 2.87 | -0.77 | 4.71 |
| fast | electricity_constrained | 0.67 | 2035 | demand_only | 6.59 | -10.51 | 11.01 |
| fast | electricity_constrained | 0.67 | 2035 | with_new_tasks | 7.57 | 1.46 | 3.63 |

Note: the fast scenario with new tasks reaches very low unemployment by 2035 because AI investment demand alone adds
~11M jobs; the model has no labour-supply constraint on that build-out (reported 'shortage'), so read it as an upper bound.

## Comparison with the V3 shortcut and the BLS reference (pooled scenarios; criterion e)
| horizon | mechanism | spearman_v4_v3 | spearman_v4_bls | jobs_change_m_v4 | jobs_change_m_v3_shortcut | jobs_change_m_bls | n_more_v4 | n_less_v4 | n_more_v3_median_rule | n_less_v3_median_rule | n_more_driven_by_ai_demand |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2030 | demand_only | 0.62 | 0.48 | -4.40 | -5.92 | 2.15 | 30 | 91 | 10 | 62 | 0 |
| 2030 | with_new_tasks | 0.54 | 0.50 | 1.21 | -1.51 | 2.15 | 119 | 28 | 24 | 25 | 0 |
| 2035 | demand_only | 0.64 | 0.52 | -7.20 | -9.23 | 4.46 | 61 | 272 | 37 | 214 | 0 |
| 2035 | with_new_tasks | 0.56 | 0.52 | 1.98 | -1.67 | 4.46 | 203 | 113 | 78 | 89 | 0 |

V4 and V3 agree on direction for most occupations (Spearman 0.5-0.6) but V4 is less negative in aggregate because
demand effects and AI investment now enter, and 'significantly more' occupations rise from 24 to 119 (2030, with new tasks).
**Negative finding kept:** no occupation is 'significantly more' *because of* AI demand; their main driver is the
technology-neutral baseline (BLS industry growth + staffing drift). AI demand effects are positive but spread thinly
across many occupations (largest gains about +2% vs the no-AI path, in construction and production trades).

### Largest gains vs no-AI path (2030, with new tasks)
| occupation | vs_no_ai_median_pct | change_median_pct | bls_reference_pct |
|---|---|---|---|
| Tapers | 2.35 | -1.15 | -0.95 |
| Fiberglass Laminators and Fabricators | 2.28 | -7.55 | 2.12 |
| Textile Winding, Twisting, and Drawing Out Machine Setters, Operators, and Tenders | 2.26 | -0.84 | -5.47 |
| Metal-Refining Furnace Operators and Tenders | 2.16 | -3.08 | -1.50 |
| Tire Builders | 2.08 | 5.92 | 0.49 |
| Furnace, Kiln, Oven, Drier, and Kettle Operators and Tenders | 2.07 | -1.64 | 1.37 |
| Helpers--Painters, Paperhangers, Plasterers, and Stucco Masons | 2.06 | -2.94 | 0.66 |
| Helpers--Roofers | 2.04 | 4.10 | 0.00 |
| Sewers, Hand | 1.95 | -11.29 | -6.84 |
| Textile Bleaching and Dyeing Machine Operators and Tenders | 1.94 | -5.30 | -6.34 |

### Largest losses vs no-AI path (2030, with new tasks)
| occupation | vs_no_ai_median_pct | change_median_pct | bls_reference_pct |
|---|---|---|---|
| Real Estate Brokers | -3.07 | -7.46 | 0.39 |
| Court, Municipal, and License Clerks | -2.92 | -1.36 | 1.67 |
| Tax Examiners and Collectors, and Revenue Agents | -2.90 | -1.59 | -0.50 |
| Eligibility Interviewers, Government Programs | -2.88 | -3.85 | 0.76 |
| Property, Real Estate, and Community Association Managers | -2.78 | 3.02 | 1.85 |
| Political Scientists | -2.69 | -5.60 | -0.82 |
| Real Estate Sales Agents | -2.62 | -3.32 | 0.87 |
| Public Safety Telecommunicators | -2.61 | -2.40 | 1.83 |
| Urban and Regional Planners | -2.53 | -1.02 | 1.95 |
| Geographers | -2.48 | -4.20 | 0.00 |

## Mobility (del Rio-Chanona network fed with unified demand, base 2030)
| mechanism | network | u_start | u_2030 |
|---|---|---|---|
| demand_only | network | 0.0526 | 0.0529 |
| demand_only | complete | 0.0411 | 0.0411 |
| with_new_tasks | network | 0.0526 | 0.0529 |
| with_new_tasks | complete | 0.0411 | 0.0411 |

The reallocation component of the shock is small once aggregate effects are separated out; network frictions add
about 1 pp to unemployment relative to a frictionless network in both mechanisms.

## Downstream switch (criterion f)
- Careers (`recommend.run.build_world(unified=True)`): demand = unified draws pooled over scenarios and mechanisms.
- Skills: `reports/phase16/skills_2030/2035.csv` from unified draws; comparison with V3:
| horizon | spearman_rel_ai_effect_v4_v3 | spearman_durable_v4_v3 | top10_overlap_durable |
|---|---|---|---|
| 2030.00 | 0.90 | 0.95 | 0.90 |
| 2035.00 | 0.85 | 0.98 | 0.60 |
- Observatory reads `reports/phase16/occupation_outlook.csv` when present.

## Assumptions and limits
- Labour force and hours exogenous (no participation response); policy variants exist in msfc but are not part of this phase's outlook.
- New-task share rho ~ U(0.3, 0.8) is a hypothesis (H); demand-only is the pessimistic bound.
- BLS industry projections (L) set the baseline sector mix; they may carry BLS technology judgements at industry level.
  Occupation-level BLS projections are no longer used in the AI counterfactual (only as a reference column).
- Validation of occupational *levels* against realised data is prospective (registry entry P6).
