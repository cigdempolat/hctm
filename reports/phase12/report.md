# Phase 12: personalized recommendation engine

Generated from saved outputs. Profiles: employees, students, entrepreneurs, education institutions, policymakers
(`reports/phase12/examples/`). Command for any occupation: `python -m hctm recommend --occupation 43-6014`.

## Method
- Transitions: Nesta's combined similarity (0.25 skills + knowledge + work activities + work context, O*NET 31.0)
  with Nesta's viable / desirable rules; thresholds at the 90th / 95th percentile of HCTM's own similarity
  distribution (0.731 / 0.782) [X].
- Objectives: median 2030 demand change across 60 HCTM scenario draws on the BLS path [L]/[model], wage ratio
  (OEWS) [data], fit (similarity or RIASEC interests) [data], skill gap (O*NET levels) [data], education gap
  (O*NET required education, X mapping to years). Uncertainty = p10-p90 range of 2030 demand; the stability pathway
  maximizes the p10 (worst-case) demand change.
- Output: the Pareto-efficient set plus four labelled pathways (income, stability, low transition cost, balanced);
  skill gaps, 90-day and one-year plans built from O*NET gaps, tasks and technologies; business opportunities from
  Phase 10; template explanations from structured numbers.
- LLM use: none in the scoring. Explanations are generated deterministically from saved numbers; an LLM may only
  rephrase them, never add figures.
- Privacy: profiles hold no identifiers and are not stored; region is accepted but not applied (no state data).
- Not estimated (no data): salaries beyond OEWS medians, training costs, job openings by place.

## Validation against observed mobility (del Rio-Chanona et al. CPS network, 441 Census occupations)
- AUC for an observed transition: similarity 0.634; same major group 0.532;
  wage proximity 0.530.
- Among observed pairs, Spearman with transition probability 0.291.
- Top-10% most similar pairs: observed-transition rate 0.54 vs 0.31
  elsewhere; they carry 38% of transition flow (10% expected at random).
- Nesta's wage rule keeps 65% of observed transition flow.

Ablation (does each part help?):

| similarity               |   auc |   spearman_observed |   share_of_flow_in_top10pct |
|:-------------------------|------:|--------------------:|----------------------------:|
| skills                   | 0.61  |               0.24  |                       0.31  |
| knowledge                | 0.618 |               0.273 |                       0.359 |
| activities               | 0.605 |               0.236 |                       0.315 |
| context                  | 0.625 |               0.254 |                       0.339 |
| combined (Nesta weights) | 0.634 |               0.292 |                       0.381 |

The combined Nesta weighting beats every single component, so it is kept unchanged.

## Limitations
- Similarity explains observed mobility only moderately (AUC 0.63): recommendations are options, not predictions.
- Demand uses hours saved one-for-one (no reinstatement or demand offsets) and may double count BLS AI assumptions.
- National data only; no local vacancies, licences or costs.
