# Phase 11 implementation plan: future skill intelligence

| Brief item | Implementation | Status |
|---|---|---|
| Knowledge graph: skills, tasks, occupations, industries, technologies, wages, education | `skills/graph.py` -> `reports/phase11/graph_*.csv.gz` (O*NET 31.0, OEWS 2025, EP, Nesta O*NET-ESCO crosswalk) | done |
| O*NET, ESCO and licensed sources | O*NET (CC BY 4.0), ESCO occupations via Nesta crosswalk (MIT; ESCO CC BY 4.0) | done (ESCO skills not yet: ESCO download needed) |
| Skill demand, wage premium, AI substitution, complementarity, transferability | `skills/metrics.py` (BLS path + HCTM 2030 hours saved, 3 scenarios) | done |
| Acquisition cost and training time where evidence exists | education typically held by top users (O*NET RL, X mapping); costs not estimated | partial (no cost data) |
| Skills valuable across scenarios | robust share + durable-value ranking | done |
| Validate against history | `skills/validate.py`: 2015->2025 intensity forecast, premia stability, O*NET revisions, hot technologies | done |

Command: `python -m hctm phase11 [--draws N]`. Needed for gaps: ESCO v1.2 skills/occupations CSV, IPEDS tuition and
program length, BLS EP education/training categories by occupation (have typical education only via O*NET).
