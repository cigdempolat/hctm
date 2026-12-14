# Phase 24 validation log (independent validation)

| Check | Result | Status |
|---|---|---|
| Promotion rule (CI of gain over best named baseline above zero) applied to 19 saved tests | 7 production, 12 experimental, 1 significantly worse | applied mechanically |
| Production models | career move feasibility (P21): logistic, all features; emerging occupation survival (P18): survival logistic; occupation staffing drift (P16): occupation-level drift, lambda 0.2; skill element outlook (P19): half momentum; skill element outlook (P19): momentum; technology outlook (P19): momentum | promoted |
| Not promoted (kept) | sector growth (BDS), DOT emergence rules and models, hot-technology flag, ATUS composition, CEX Engel, ridge skill model | experimental |
| Accounting and traceability identities | all pass | pass |
| Calibration | capability ensemble 0.85 coverage on 41 held-out points (nominal 0.85); single-curve models badly under-cover; adoption hierarchical 0.82 | recorded |
| Recommendation evaluation | 80 sampled origins; modelled outcomes only; realised outcomes after a move cannot be evaluated | limited |
| Prospective registry | 9 entries (P7 to P9 added), hashes intact, none rewritten | pending resolution |
| Failures preserved | 45 rows extracted from phase logs into `failures_preserved.csv` | kept |

## Limits
- The minimax pick is chosen on an objective that includes demand, so winning on demand is expected; the comparison shows trade-offs (lower wage than the highest-wage pick, more education than staying), not user outcomes.
- Gains for DOT emergence, Engel and ATUS use CIs saved by earlier phases; CEX Engel has no saved CI.
- Macro and occupational levels remain unvalidated until prospective data resolve (P5 to P7).
- The registry reads saved results; it does not rerun the backtests (each phase's tests do).
