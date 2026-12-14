# Phase 21: personalised career pathways V2

Pathway types: stay, adapt, adjacent, multi-step (via a stepping stone), leadership, entrepreneurship. Emerging specialties are **not offered**: no Phase 18 model passed out-of-sample promotion. Every occupation pathway is evaluated under the slow, base and fast scenarios of the Phase 16 shared draws; ranking is by minimum maximum regret of a rank utility whose weights the user sets. The utility is a preference aggregation, not a prediction.

## Feasibility (observed moves) is validated separately from outcomes

CPS job-switch network, 441 Census occupations, leave-one-family-out (family = origin's Census major classification); per-origin AUC and precision@10 (observed transition among the top-10 predicted destinations). Outcomes (wage or employment after a move) cannot be evaluated: no panel data in the repository.

| Model | Mean AUC per origin | Precision@10 | AUC gain vs similarity [95% CI] |
|---|---|---|---|
| logistic (all features) | 0.802 | 0.854 | 0.136 [0.131, 0.141] |
| similarity only | 0.667 | 0.654 |  |
| same group | 0.668 | 0.656 | 0.001 [0.000, 0.002] |
| wage proximity | 0.557 | 0.397 | -0.109 [-0.117, -0.101] |
| destination size (base rate) | 0.752 | 0.741 | 0.085 [0.079, 0.093] |

Similarity alone (AUC 0.67) is no better than 'same group' and worse than destination size (0.75), because observed flows concentrate in large occupations. The logistic model combining similarity, group, wage change, destination size and job-zone gap reaches 0.80 and is used as the **feasibility** feature; similarity is not a hard filter. Standardised coefficients:

| feature | coefficient |
|---|---|
| sim | 0.50 |
| same_group | 0.10 |
| dlogwage | 0.07 |
| abs_dlogwage | -0.02 |
| dest_logsize | 0.86 |
| dzone | -0.06 |

Limitation: feasibility is estimated at Census-occupation level (441 buckets for 651 SOC codes); small SOC occupations inherit their bucket's feasibility, so the odd candidate (e.g. a small occupation grouped with a large one) can appear. Destination size dominates the model, which describes where people actually move, not necessarily where they should.

## Rules

- Declining occupations never carry a stability label: a destination is labelled stable only if the median 2030 job change is above -2% in all three scenarios; otherwise the row is 'not stable' and carries the Phase 16 driver as justification. The -2% threshold was set after seeing a -7% secretary example (reasoning, not tuning on outcomes). Violations across 6 example profiles: 0.
- A minimum wage ratio (default 0.75), an income floor and a maximum training time are user constraints; infeasible pathways are listed with the reason.
- Learning plans come from ESCO skill requirements and skill-skill prerequisite links (staged by prerequisite order, depth 2), the destination's technologies not used in the current occupation (ordered by Phase 19 momentum, ubiquitous tools excluded), and the modal formal education. **No durations** are produced: no source exists for them, and O*NET level gaps are not converted to days or years.
- Geography is not applied (no state-level data). Entrepreneurship pathways come from Phase 20 records and report outcomes as unknown.

## Example profiles

See `examples/*.md` and `pathways_examples.csv`.
