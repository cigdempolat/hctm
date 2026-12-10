# Phase 15 report - Future Observatory

Outputs: `reports/phase15/` (macro_outlook, sector_outlook, occupation_outlook, skills_2030/2035, resources, today).
App: `streamlit run app/observatory.py` (11 pages). Rebuild: `python -m hctm phase15`. All numbers are conditional
simulations from saved models (Phases 2-12), 20 draws per scenario; nothing is a probability-weighted prediction.

## Macro (base scenario; median and 80% range vs the no-AI path)
| horizon | scenario | mechanism | jobs (M) | unemployment % | real GDP % | Q1 real income % |
|---|---|---|---|---|---|---|
| 2030 | base | demand_only | -6.2 (-11.0 to -4.6) | 8.3 (7.2 to 11.4) | 0.7 (0.2 to 1.0) | 0.3 (-0.2 to 0.8) |
| 2030 | base | with_new_tasks | -1.0 (-3.7 to 1.2) | 4.9 (3.4 to 6.7) | 1.4 (1.0 to 2.1) | 1.0 (0.3 to 1.5) |
| 2035 | base | demand_only | -13.3 (-20.7 to -10.4) | 12.8 (11.0 to 17.6) | 0.1 (-0.7 to 0.6) | -0.8 (-1.7 to 0.1) |
| 2035 | base | with_new_tasks | -3.8 (-9.0 to 0.6) | 6.6 (3.8 to 10.0) | 1.2 (0.7 to 2.4) | 0.5 (-0.3 to 1.7) |

Reading: by 2035 the mechanism (whether saved hours turn into new tasks, class H) matters far more than the
capability scenario. The pessimistic bound gives 12.8% unemployment; with reinstatement 6.6%.

## Occupations (all scenarios pooled)
| horizon | mechanism | category | occupations | workers 2025 |
|---|---|---|---|---|
| 2030 | demand_only | mixed / stable | 712 | 140.4M |
| 2030 | demand_only | significantly less | 48 | 1.9M |
| 2030 | demand_only | significantly more | 11 | 1.4M |
| 2030 | with_new_tasks | mixed / stable | 721 | 139.2M |
| 2030 | with_new_tasks | significantly less | 23 | 0.7M |
| 2030 | with_new_tasks | significantly more | 27 | 3.7M |
| 2035 | demand_only | mixed / stable | 530 | 101.3M |
| 2035 | demand_only | significantly less | 211 | 39.0M |
| 2035 | demand_only | significantly more | 30 | 3.4M |
| 2035 | with_new_tasks | mixed / stable | 606 | 119.8M |
| 2035 | with_new_tasks | significantly less | 86 | 8.6M |
| 2035 | with_new_tasks | significantly more | 79 | 15.3M |

Negative finding: every 'significantly more' occupation is driven by the BLS trend (aging, energy transition), not by
AI. The occupation model has no channel through which AI *raises* demand for a specific occupation; that channel exists
only at sector level in the macro model. AI is the main driver for 23% of 'significantly less' occupations in 2030
(pessimistic bound) and 76% in 2035.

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

## Not done / limits
- 2035 daily hours are not modelled (Phase 6 stops at 2030); 2035 narratives state this explicitly.
- Career navigator stays at 2030 (its validated horizon).
- Emerging occupations failed their backtest; shown with a warning.
