# V4 algorithmic audit (2026-12-10)

Reference: branch `phase15-observatory` (tip fb3e367). Baseline reproduced on `v4-future-intelligence` before any
change: `python -m hctm phase15` regenerates all six Phase 15 tables byte-identical (sha256 checked); 209 tests pass.

## Data flow today (V3)

```
METR runs ─► Phase 2 capability ensemble ─┐
Eloundou task labels + O*NET tasks ───────┼─► labor_v3.task_capability ─► S_occ (draw, year, occ) hours saved
Phase 3 adoption draws ───────────────────┘                                 │
                                                                             ├─► economy.msfc (20 sectors, jobs_os inside)
OEWS 2025 sector staffing, BEA IO 2025 ─────────────────────────────────────┘      └─► macro / sector outlook
BLS 2024-34 occupation projections ─► BLS path × (1 − S) ─► observatory occupations, skills.metrics, recommend.demand_stats
O*NET text (task statements, emerging tasks) ─► TF-IDF+SVD ─► novelty / bursts / clusters ─► emerging.candidates.index
BEA/BDS industry data + Phase 10 scenario deltas ─► opportunities.explorer.attractiveness
Phase 6 profiles (base scenario only) + Phase 15 tables ─► observatory.narrative
```

The macro model already computes occupation × sector jobs with demand expansion and IO spillovers
(`msfc.run`, variable `jobs_os`), but it only returns sums by sector and by pay fifth. The occupation, skill and
recommendation layers do not use it; they use the separate BLS × (1 − S) shortcut. This is the root of findings 1, 2
and 12.

## Findings

| # | Finding | Exact location | Assumption | Scientific consequence | Correction (phase) |
|---|---|---|---|---|---|
| 1 | Occupational forecast = BLS path × (1 − hours saved) | `observatory/outlook.py::occupations`, `recommend/engine.py::demand_stats`, `skills/metrics.py::compute` (`e30*(1-Ss[i])`) | Saved hours convert one-for-one into fewer jobs; nothing else moves | Systematically pessimistic for exposed occupations, never positive from AI; inconsistent with the macro model run on the same draws | Unified occupational model from `msfc` occupation × sector jobs (16) |
| 2 | No AI-induced demand expansion, complementarity or sector output effects at occupation level | same; `msfc.run` computes `jobs_os` but returns only `jobs_sec`, `jobs_q` | Occupation = sector-blind | All 'significantly more' occupations are BLS-trend driven (Phase 15 report) | Return `jobs_occ` + additive decomposition (16) |
| 3 | Emergence = TF-IDF/SVD novelty, keyword bursts, agglomerative clusters, equal-weight z-score index | `emerging/engine.py::Embedder, novelty, term_bursts, cluster`; `emerging/candidates.py::index` (weights all 1.0) | Text novelty in O*NET ≈ new work; equal weights | Index has no learned or validated weighting | Sentence embeddings, temporal clusters, demand acceleration; supervised only with labels (18) |
| 4 | Emergence fails backtest (precision@20 0.05, recall 0.16 vs null 0.17) | `emerging/backtest.py::run`, `emerging/history.py::emergence_backtest` | — | Not predictive; must not drive recommendations | Keep as baseline; new model promoted only if it beats it (18, 24) |
| 5 | Skill momentum fails (Spearman 0.08) | `skills/validate.py` (Phase 11), `scival/` (Phase 14) | Momentum = recent change in importance | Skill 'rising' claims unsupported | Hierarchical taxonomy + posting-based demand where data exist (19) |
| 6 | Recommendations: static similarity + Pareto over established occupations | `recommend/engine.py::candidates, recommend, pareto` | Similarity ≥ 90th pct and job-zone ±1 are hard filters | Feasible but useful moves can be excluded; no multi-step paths | Career transition graph, similarity as a feature (21) |
| 7 | Current occupation excluded | `recommend/engine.py::candidates` → `o.drop(index=p.occupation)` | Moving is always the recommendation | No stay-and-adapt option even when the own occupation grows | Add stay / adapt-role nodes (21) |
| 8 | Emerging occupations cannot enter the candidate pool | `candidates` draws only from `w.occ` (OEWS SOC list) | Only SOC occupations exist | New specialties invisible to users | Emerging specialties as graph nodes, gated by Phase 18 validation (21) |
| 9 | Learning plans = smallest O*NET level gaps + technologies sorted by breadth | `recommend/engine.py::learning_plan` (`gap <= 1.0` → '90 days'; `breadth` sort) | One O*NET level ≈ 90 days | Generic (spreadsheet/office) advice; durations not evidence-based | Prerequisite graph and documented training durations (19, 21) |
| 10 | Opportunities = industry attractiveness (size + BLS CAGR + AI delta percentile sum) and margin proxy | `opportunities/explorer.py::table` | Big, growing industries are good businesses | Not a business opportunity; ignores customer, problem, competition, capital | Opportunity records from needs/bottlenecks/regulation evidence (17, 20) |
| 11 | Narratives mix Phase 6 (base scenario, 2030 only) with Phase 15 (selected scenario) | `observatory/narrative.py::day` (hours from `profiles_2030.json`) | Scenario only affects job lines | Hours/leisure do not respond to the scenario selector | Scenario-conditioned life simulation (22) |
| 12 | Macro, occupation, skill and recommendation forecasts not integrated | four separate demand computations (rows 1-2) on different draw sets (`seed`s differ) | — | Numbers on different pages can contradict each other | Single forecast object consumed downstream (16) |
| 13 | Recommendation validation = observed mobility (CPS transitions), not outcomes | `recommend/validate.py`, `scival/recommend.py` | Common moves are good moves | Measures feasibility, not success (wage, employment after move) | Outcome evaluation where panel data exist; regret across scenarios (24) |
| 14 | `main` documentation presents v1 results | `README.md`, `docs/MODEL.md` on `main` | — | Public readers see superseded numbers | README on V4 branch points to current results; `main` update needs owner approval |

## Additional findings from this audit

| # | Finding | Location | Consequence | Correction |
|---|---|---|---|---|
| 15 | Staffing patterns are static (OEWS 2025 shares fixed to 2035) although OEWS sector tables exist for 2021, 2022, 2023, 2025 | `labor_v2/phase3.py::load_inputs` (`staff`), `msfc.run` (`staff_x`) | Within-industry occupational change (the main channel of past technology) is absent | Estimate and backtest staffing drift (16) |
| 16 | BLS projections embed BLS's own technology judgements, and V3 applies HCTM's AI effect on top | rows 1, `opportunities/scenarios.py` | Possible double count, not quantifiable without BLS's occupation-level adjustments | Technology-neutral baseline (sector output growth × 2025 staffing) for the AI counterfactual; BLS kept as a separate reference (16) |
| 17 | Labor force path is exogenous; participation and hours respond only under `shorter_week` | `msfc.run` (`LF = emp_path/...`, `h_q`) | 'Hours and participation' channel is off by default | Report it as a fixed assumption; participation response as a sensitivity (16) |
| 18 | Displaced workers' reallocation is not linked to the occupation forecast | `transitions/network.py::hctm_shock` takes hours saved, not demand | Occupation unemployment ignores where demand rises | Feed unified occupation demand into the network model (16) |
| 19 | Infrastructure constraints (electricity pressure > 1, Phase 10) do not feed back into AI investment or adoption | `opportunities/bottleneck.py` outputs unused by `msfc` | Fast scenario may be infeasible | Constrained variant scaling AI investment by feasible capacity (16, class X) |
| 20 | Monte Carlo: different modules draw different random sets (seeds 0, 81, 82, …) | `phase8.economy_draw_inputs`, `recommend/run.py`, `skills/run.py` | Same scenario label, different draws | Shared draw set saved once per vintage (16) |
