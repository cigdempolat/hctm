# HCTM V3 master plan

Mission: move HCTM from a transition-scenario simulator to an empirically grounded forecasting and
decision-support system that also forecasts emerging occupations, industries, skills and opportunities.
Rules: `AGENTS.md`. Baseline: v2 at commit fea19d1 (branch `v2-dev`), 88 tests passing.

| Stage / phase | Branch | Output | Depends on | Data needed beyond what we have |
|---|---|---|---|---|
| Stage 0 repository preparation | phase8-scientific-corrections | AGENTS.md, plans, logs, registries, reproducibility check | – | – |
| 8 scientific corrections (8.1–8.11) | phase8-scientific-corrections | corrected labor/economy core, calibration, causal and adversarial tests, Phase 8 audit | v2 | Census Business Formation Statistics; Census BDS; O*NET database (Job Zones, Work Context); BLS AI exposure categories |
| 9 emerging occupation engine | phase9-emerging-occupations | historical emergence dataset, index, candidates | 8 | SOC/O*NET version histories, new-and-emerging task files, licensed job postings (not yet available) |
| 10 industry and business opportunity engine | phase10-opportunities | bottleneck model, opportunity explorer | 8 | Census BDS/BFS by sector, BEA industry output history |
| 11 future skill intelligence | phase11-skills | skill–task–occupation graph, skill demand forecasts | 8, 9 | O*NET skills/knowledge/abilities, ESCO (CC-BY), education pathways |
| 12 personalized recommendations | phase12-recommendations | Pareto pathways, plans | 9–11 | – (no personal data stored) |
| 13 continuous intelligence | phase13-continuous | versioned ingestion, revision reports, drift | all | scheduled access to sources |
| 14 independent validation | phase14-validation | model card, validation report | all | held-out vintages |
| 15 future observatory | phase15-observatory | 10-tab Streamlit app | all | – |

Execution protocol per phase: inspect → implementation plan with acceptance criteria and missing data →
small tested increments → numerical validation → report with comparison to previous version and baselines →
limitations → push branch → pull request for review. No dashboard work before the corrections it depends on.

Status is tracked in each phase's `docs/phaseN/VALIDATION_LOG.md`.

## Known constraints of this environment
- Pushing to GitHub and opening pull requests must be done from the owner's own terminal (the build sandbox
  can read GitHub but not write to it).
- Several official sites are not reachable from the build sandbox; those files are downloaded by the owner into
  `data/raw/manual/` and identified by content (`hctm manual`).
