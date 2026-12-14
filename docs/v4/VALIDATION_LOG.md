# V4 validation log

## Phase 16

| Check | Result | Status |
|---|---|---|
| V3 reproducibility after msfc change | Phase 15 tables byte-identical (sha256) | pass |
| Accounting gate (a, b) | max relative error 4.9e-10 over all draws, years, scenarios, mechanisms | pass |
| BLS calibration (c) | aggregate path exact; sector jobs follow BLS industry growth (fixed point < 1e-8) | pass |
| Staffing drift (d) | occupation-level drift (lambda 0.2) error 7.07% vs static 7.47% of jobs; improvement 0.41 pp, 95% CI [0.24, 0.58] | promoted |
| Raw cell-level drift | lambda chosen = 0 (noise); full drift error 96% | rejected (kept in table) |
| 2021 start year | COVID-depressed hospitality (bartenders +56% 2021-25) would be extrapolated | excluded, documented |
| Clip sensitivity (0.03-0.15/yr) | occupation drift wins at every clip; clip fixed at 0.15 before testing (not tuned on 2025) | recorded |
| Comparison (e) | Spearman V4 vs V3 0.45-0.64, vs BLS 0.48-0.52 | recorded |
| Negative finding | no occupation is 'significantly more' because of AI demand; AI demand gains are <= ~2% per occupation vs no-AI | kept |
| Fast scenario 2035 with new tasks | unemployment 1.7%: AI-investment demand (+11M jobs) with no labour-supply constraint | flagged as upper bound |
| Mobility | network friction adds ~1.15 pp unemployment vs complete network; AI reallocation shock adds ~0.03 pp | recorded |
| Skills on unified draws | rank of durable value vs V3: Spearman 0.95 (2030), 0.98 (2035) | stable |
| Occupational levels vs realised data | not possible yet (no post-2025 OEWS) | prospective P6 registered |

## Phase 18
See docs/phase18/VALIDATION_LOG.md. Summary (revised after sentence-embedding re-run): past-emergence rule validated under LSA only (p@20 0.28) and NOT under sentence embeddings (0.13 = null): fragile, not validated; survival model promoted (small gain over definition length); supervised models not promoted; V3 novelty failed again; O*NET check inconclusive.

## Phase 19
See docs/phase19/VALIDATION_LOG.md. Competency momentum validated (0.51); technology momentum weak but above null; feature models and hot flag not promoted.

## Phase 20
See docs/phase20/VALIDATION_LOG.md. Records audited (no invented market fields); BDS business-formation signals do not beat the mean; new-market emergence cannot be validated with available data.

## Phase 21
See docs/phase21/VALIDATION_LOG.md. Feasibility model beats similarity-only and destination-size baselines leave-family-out (AUC 0.80 vs 0.67/0.75); outcomes not evaluable; no rule violations.

## Phase 22
See docs/phase22/VALIDATION_LOG.md. Identities hold; composition model and Engel curves do not beat last-value/proportional baselines in hindcasts (accounting only); 2035 has no technology inputs; self-employed unavailable.

## Phase 23
Insights traceable (154 facts, no mismatches). Change-point detector anti-conservative (FP 0.17); results exploratory. See docs/phase23/VALIDATION_LOG.md.

## Phase 24
7 of 19 tested models beat their baselines with CI above zero; the rest are experimental and excluded from production recommendations. Prospective P7 to P9 registered. See docs/phase24/VALIDATION_LOG.md.

## Phase 25
Observatory V4 (ten decision pages) renders on all pages and horizons; summaries trace to Phase 23; no composite score is shown as a probability; recommendations provenance lowered to partial. See docs/phase25/VALIDATION_LOG.md.
