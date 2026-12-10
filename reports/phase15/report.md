# Phase 15 report - Future Observatory

Outputs: `reports/phase15/`. App: `streamlit run app/observatory.py` (11 pages). Rebuild: `python -m hctm phase15`.
All numbers are conditional simulations from saved models (Phases 2-12), 200 draws per scenario; nothing is a
probability-weighted prediction. Medians are reported (the Phase 8 table reports means; the jobs distribution is
skewed, so the Phase 8 mean of -8.9M corresponds to a median of about -7M).

## Macro (base scenario; median and 80% range vs the no-AI path)
| horizon | mechanism | jobs (M) | unemployment % | real GDP % | Q1 real income % |
|---|---|---|---|---|---|
| 2030 | demand_only | -6.9 (-13.7 to -4.3) | 8.8 (7.0 to 13.2) | 0.7 (0.2 to 1.1) | 0.5 (-0.2 to 1.3) |
| 2030 | with_new_tasks | -1.0 (-4.6 to 0.8) | 4.9 (3.7 to 7.2) | 1.5 (1.0 to 2.1) | 1.0 (0.5 to 1.9) |
| 2035 | demand_only | -13.1 (-23.8 to -9.4) | 12.7 (10.3 to 19.6) | 0.1 (-0.7 to 0.8) | -0.5 (-1.7 to 0.8) |
| 2035 | with_new_tasks | -3.5 (-9.5 to -0.3) | 6.5 (4.4 to 10.3) | 1.4 (0.6 to 2.5) | 0.6 (-0.4 to 2.2) |

By 2035 the mechanism (whether saved hours turn into new tasks, class H) matters more than the capability scenario.

## Occupations (all scenarios pooled)
| horizon | mechanism | category | occupations | workers 2025 | AI main driver |
|---|---|---|---|---|---|
| 2030 | demand_only | mixed / stable | 699 | 131.2M | 86% |
| 2030 | demand_only | significantly less | 63 | 11.4M | 43% |
| 2030 | demand_only | significantly more | 9 | 1.0M | 0% |
| 2030 | with_new_tasks | mixed / stable | 723 | 139.3M | 54% |
| 2030 | with_new_tasks | significantly less | 23 | 0.7M | 0% |
| 2030 | with_new_tasks | significantly more | 25 | 3.7M | 0% |
| 2035 | demand_only | mixed / stable | 545 | 105.3M | 82% |
| 2035 | demand_only | significantly less | 200 | 35.7M | 74% |
| 2035 | demand_only | significantly more | 26 | 2.7M | 0% |
| 2035 | with_new_tasks | mixed / stable | 606 | 119.9M | 52% |
| 2035 | with_new_tasks | significantly less | 89 | 8.7M | 8% |
| 2035 | with_new_tasks | significantly more | 76 | 15.1M | 0% |

Negative finding: every 'significantly more' occupation is driven by the BLS trend (aging, energy transition), not by
AI. The occupation layer has no channel through which AI raises demand for a specific occupation; that channel exists
only at sector level in the macro model.

## Resources
| resource | status | value | source |
|---|---|---|---|
| compute (intelligence supply) | adequate | 0.41 (p90 case 0.52) | Phase 10 bottlenecks |
| energy | constrained | 1.48 (p90 case 1.66) | Phase 10 bottlenecks |
| infrastructure | watch | 0.62 (p90 case 0.97) | Phase 10 bottlenecks |
| physical/care labor: construction and extraction | adequate | 0.82 | Phase 10 bottlenecks |
| physical/care labor: healthcare practitioners | adequate | 0.37 | Phase 10 bottlenecks |
| physical/care labor: healthcare support | adequate | 0.39 | Phase 10 bottlenecks |
| physical/care labor: installation, maintenance and repair | adequate | 0.50 | Phase 10 bottlenecks |
| physical/care labor: transportation and material moving | adequate | 0.29 | Phase 10 bottlenecks |
| health care capacity | constrained | -2.4 / -8.0 | Phase 6 health module |
| attention | constrained | content per leisure hour x2.7 | Phase 10 bottlenecks_other |
| distribution / customer access | constrained | applications per establishment x2.0 (2005-2023) | Phase 10 bottlenecks_other |
| intelligence (AI capability) | abundant | METR 50% task horizon doubling every 3.4 months since 2024 (reports/step3); cost per successful task is not yet a validated trend (reports/phase2) | Phase 10 bottlenecks_other |
| trust | unmeasured |  | Phase 10 bottlenecks_other |
| land | unmeasured |  | Phase 10 bottlenecks_other |
| regulation | unmeasured |  | Phase 10 bottlenecks_other |
| free time | abundant | +4.3 (2.5 to 6.9) | Phase 9b needs engine |
| household admin & shopping | abundant | -5.1 | Phase 9b needs engine |

## Limits
- 2035 daily hours are not modelled (Phase 6 stops at 2030); 2035 narratives say so.
- Career navigator stays at 2030 (its validated horizon). Emerging occupations failed their backtest; shown with a warning.
- Monte Carlo: with 200 draws the demand-only medians move by <0.1M across seeds; with-new-tasks medians move by about
  0.6M because the reinstatement share is itself drawn.
