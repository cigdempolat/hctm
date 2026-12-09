# Phase 11 validation log

## 2026-12-08 — first version
- Graph: 30,589 nodes (18,838 tasks, 8,753 technologies, 1,680 ESCO occupations, 830 occupations, 68 elements,
  20 industries); edges requires/uses/performs/employed_in/esco_match, all endpoints checked by test.
- Skill metrics (3 scenarios x 20 draws): hours saved are near-uniform across skills (~6%), so rankings use the
  relative effect. Highest durable value: Therapy and Counseling, Medicine and Dentistry, Biology, Education and Training, Psychology. Lowest: Technology Design, Sales and Marketing, Administrative, Programming, Economics and Accounting.
- **A (negative):** as-of-2015 momentum forecast of 2015-25 skill-intensity change: Spearman 0.08,
  MAE 6.17 vs no-change 6.55 (x1e-3). Decision: no trend extrapolation of skill demand.
- **B:** wage premia stable 2015 -> 2025 (rank 0.96); elements with high 2015 premia gained employment intensity
  (Spearman 0.79) - supports using the wage premium as a component.
- **C:** O*NET importance revisions 2015 -> 2026 small (|mean change| <= 0.15 on a 1-5 scale); computers and
  electronics rose most.
- **D (negative):** O*NET 'hot' technologies (2020) were not more persistent or more widespread by 2026 than
  others (still listed 91% vs 94%). Decision: the hot flag is not used as a demand signal.
- Known limits: occupational averages; hours saved one-for-one without macro offsets; possible double count with
  BLS AI assumptions; SOC 2025->2010 equal split (X); no training-cost data.
