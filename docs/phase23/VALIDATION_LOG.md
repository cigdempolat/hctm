# Phase 23 validation log (insight engine)

| Check | Result | Status |
|---|---|---|
| Traceability: every number re-read from its saved file | 154 facts, 0 mismatches | passed |
| No typed numbers in templates (years allowed) | enforced at render | passed |
| Nine questions answered per insight | 10 insights, 88 statements | passed |
| Change-point detector, synthetic AR(1) length 22, no break | false-positive rate 0.17 at nominal 0.05 | anti-conservative |
| Change-point detector, 1.5 sd shift | power 0.52 | low |
| Change points on real series | 10 of 31 at BH 10 percent | exploratory only |
| Evidence retrieval | TF-IDF smoke test | not validation of insight quality |

## Limitations (kept)
- The change-point null is too liberal for 22-point series even after a small-sample bias correction. Results are candidates; 2020 breaks are pandemic years.
- Occupation gainers are small manufacturing and trade roles driven by the product-demand channel; this is a model result, not a forecast.
- Aggregate medians do not add exactly (median of draws); the gap is saved as `median_gap_m`.
- Insights are templates over saved outputs: they cannot assert more than the outputs, and carry the validation status of their sources (macro and occupation outlooks are unvalidated).
- Career insights use the six Phase 21 example profiles only.
