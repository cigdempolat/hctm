# HCTM model card

**Model:** Human Civilization Transition Model (HCTM), V3 (Phases 1-14). **Owner:** Cigdem Polat Dautov.
**Repository:** https://github.com/cigdempolat/hctm. **Card date:** 2026-12-09. **Forecast vintage:** see
`forecasts/vintages/`. **Validation:** `reports/phase14/VALIDATION_REPORT.md`.

## What it is
An open research model of how AI and robotics may change technology adoption, work, the US economy, household
time and spending, emerging occupations and industries, skills and career options, roughly 2026-2035. It combines
historical diffusion data, AI capability measurements (METR), task-level occupational data (O*NET, BLS), a
multi-sector stock-flow-consistent economy with input-output links, scenario and uncertainty analysis, and
reused published models (Nesta career similarity, del Rio-Chanona occupational mobility network).

## Intended uses
- Research and teaching on AI and work; exploring conditional scenarios and their sensitivities.
- Structured, transparent starting points for career, training and opportunity exploration, with stated evidence.
- Benchmarking against published projections (BLS, WEF, ILO, OECD, MGI) and tracking forecast revisions.

## Out of scope / not for
- Point predictions of employment, unemployment or GDP: macro outputs are **conditional simulations**.
- Individual employment, hiring, lending or admission decisions about specific people.
- Investment decisions; revenue, margin or salary forecasts for specific businesses or people.
- Local labor markets (all labor data national).

## Components and evidence class
| Component | Method | Validation status |
|---|---|---|
| AI capability | ensemble of growth models on METR time horizons | rolling-origin 80% coverage 85%; drift alarms in 2025-26 |
| Technology adoption | hierarchical diffusion + baselines, conformal intervals | linear baseline most accurate; held-out-family coverage 82% |
| Occupations and tasks | O*NET tasks x capability feasibility | convergent with BLS AI exposure (rank 0.875, partly shared source) |
| Economy | multi-sector SFC + IO, policies | identities close; no out-of-sample test (unvalidated) |
| Emerging occupations | O*NET emerging-task text engine | **failed** historical test; descriptive only |
| Household needs | time use -> spending -> IO | partial; reallocation hindcast failed to beat no change |
| Industries | BLS EP panel, scenario deltas, bottlenecks | growth ranks informative (Spearman 0.50); formation 0.67 (19 sectors) |
| Skills | O*NET graph, scenario metrics | premia supported (0.79); trend extrapolation failed |
| Recommendations | Nesta similarity, Pareto pathways | precision@10 0.65 vs 0.33 base rate on observed moves |
| Continuous intelligence | schedules, quality, change and drift detection, vintages | change detector flags 2009/2020 shocks |

## Data
Public and openly licensed sources (BLS OEWS, EP, ATUS, CEX, AI exposure; BEA IO; Census BDS, BFS, occupation codes;
O*NET CC BY 4.0; METR; OWID; Nesta MIT / ESCO CC BY 4.0; del Rio-Chanona Zenodo, not redistributed). Every file is
checksummed (`data/raw/manifest.json`, `data/catalog/manual_sources.yaml`); every parameter is classed O/E/L/X/S/H
(`docs/parameter_registry.csv`, `data/catalog/*.yaml`).

## Key assumptions and their influence
New-task reinstatement (H) and AI capability timing dominate the jobs uncertainty (Sobol 0.41 and 0.25).
Hours saved convert one-for-one in the skill and recommendation layers. Scenario weights are never probabilities.

## Ethical considerations
- Recommendation profiles hold no identifiers and are not stored; geography is not applied.
- Outputs can affect people's choices: every recommendation shows its evidence, uncertainty and what was not
  estimated (costs, openings, local conditions). Users should verify licences and requirements.
- Distributional results (income by fifth) are reported because aggregates hide unequal effects.

## Known failures and open problems
See `docs/validation/UNSUCCESSFUL_AND_OPEN.md`.

## Prospective validation
Five predictions registered on 2026-12-09 with hashes and resolution dates 2028-2031
(`forecasts/prospective_registry.yaml`).
