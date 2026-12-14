# Phase 23 validation log (insight engine)

| Check | Result | Status |
|---|---|---|
| Traceability: every number re-read from its saved file | 154 facts, 0 mismatches | passed |
| No typed numbers in templates (years allowed) | enforced at render | passed |
| Nine questions answered per insight | 10 insights, 88 statements | passed |
| Change-point detector, synthetic AR(1) length 22, no break | false-positive rate 0.17 at nominal 0.05 (calibration runs of 150 to 200 replicates gave 0.06 to 0.13 depending on seed and noise level; still somewhat liberal at phi 0.5) | approximately nominal, noisy |
| Change-point detector, 1.5 sd shift | power 0.52 (about 0.4 at 1.5 sd, 0.75 at 2.5 sd) | modest |
| Change points on real series | 10 of 31 at BH 10 percent | exploratory only |
| Evidence retrieval | TF-IDF smoke test | not validation of insight quality |

## Limitations (kept)
- The null estimates AR(1) persistence by blending split-residual (bias-corrected) and single-mean estimates; chosen after synthetic comparison (demean-only was conservative: FP 0.02, power 0.15 at 1.5 sd; split-only was liberal: FP 0.17). Calibration used AR(1) noise only; real series may differ. 2020 breaks are pandemic years.
- Occupation gainers are small manufacturing and trade roles driven by the product-demand channel; this is a model result, not a forecast.
- Aggregate medians do not add exactly (median of draws); the gap is saved as `median_gap_m`.
- Insights are templates over saved outputs: they cannot assert more than the outputs, and carry the validation status of their sources (macro and occupation outlooks are unvalidated).
- Career insights use the six Phase 21 example profiles only.
