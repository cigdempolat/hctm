# Phase 22 validation log

| Check | Result | Status |
|---|---|---|
| 24-hour identity | every group and scenario day sums to 1440 min (max error 4.5e-13) | pass |
| Share and budget identities | shares close (2e-16); CEX categories sum to total expenditure ($1.5e-11) | pass |
| ATUS hindcast 2019 -> 2023 (composition model vs last value) | MAE 4.36 vs 3.83 min; gain -0.53 min, CI [-1.18, 0.08] | **not promoted** (group composition explains almost none of the change) |
| CEX hindcast 2024 -> 2025 (Engel from 2023-24 vs proportional vs last value) | share MAE 0.40 / 0.39 / 0.39 pp | **Engel not promoted**; category shifts illustrative |
| Protocol deviation | CEX tables cover 2023-25, so 2019->2023 is impossible; 2024->2025 used | recorded |
| 2035 | composition only; no adoption / time-saving inputs beyond 2030 | by design |
| Self-employed | not identifiable in ATUS summary file | unavailable, not imputed |
| Not modelled | ageing and participation, hours reduction, displaced households' income, healthcare/education outcomes, self-employed | stated |

Group differences (e.g. unemployed vs employed) are observed associations, not causal effects of job loss.
