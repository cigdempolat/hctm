# Phase 19 validation log

| Check | Result | Status |
|---|---|---|
| Frame | 701 occupations (SOC 2018) present in O*NET 20.1 (mapped), 25.1, 31.0 and OEWS 2012/15/20/25; 161 elements | ok |
| Change split | composition + intensity = total, exact (test) | pass |
| Element momentum (2015-20 change -> 2020-25 change) | Spearman 0.51; permutation p95 0.13; beats composition-only momentum (Phase 11 method) CI [0.07, 0.42] | validated |
| Half momentum vs 'no change' (MAE) | improvement CI excludes 0 | validated |
| Ridge on origin features (trained 2015->20) | Spearman 0.22, worse than momentum (CI < 0) | not promoted |
| Technology names across vintages | 31.0 dropped vendor prefixes; suffix-token resolution maps 95% of 2020 names | fixed (before: 5% growth base rate artefact) |
| Technology momentum (20.1->25.1 -> 25.1->31.0 reach) | Spearman 0.19 vs null p95 0.02; beats frequency CI [0.004, 0.077] | validated, weak |
| O*NET 'hot' flag (postings) | does not beat frequency | not promoted |
| AI substitution/complementarity | labels from 2023, after any usable origin | scenario-conditioned, unvalidated |
| Learning durations | not inferred from O*NET level gaps or ESCO links | rule respected |
