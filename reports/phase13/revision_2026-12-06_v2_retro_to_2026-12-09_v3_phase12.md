# Forecast revision report: 2026-12-06_v2_retro -> 2026-12-09_v3_phase12

Old vintage: 2026-12-06 (v2_retro; code fea19d1; v2 outputs (Phases 1-7) reconstructed from reports/)
New vintage: 2026-12-09 (v3_phase12; code 3af48407e4; after Phases 8-12)

A change is meaningful when it exceeds half of the forecast's 80% interval (or the metric's absolute tolerance), flips sign, or replaces more than 30% of a top-10 list. Attribution lists the inputs, parameter files and code that changed between vintages and that the metric depends on; it narrows causes, it does not prove them.

## What changed

- **capability_median_hours_end2027** [unchanged]: 257.0496.
- **jobs_vs_reference_2030_base_m** [MEANINGFUL]: -2.4244 -> -8.9465 (|change| 6.52 > threshold 5.07 (half the 80% interval)). Attributed to: model code changed.
- **unemployment_2030_base** [MEANINGFUL]: 7.151 -> 10.0843 (|change| 2.93 > threshold 0.3 (absolute tolerance)). Attributed to: model code changed.
- **q1_real_income_2030_base_pct** [MEANINGFUL]: 1.0165 -> 0.6453 (|change| 0.371 > threshold 0.3 (absolute tolerance)). Attributed to: model code changed.
- **energy_bottleneck_pressure**: not comparable (missing in one vintage).
- **top_emerging_candidate**: not comparable (missing in one vintage).
- **top10_opportunity_industries**: not comparable (missing in one vintage).
- **top10_durable_skills**: not comparable (missing in one vintage).

Note: the old vintage was reconstructed after the fact (created 2026-12-09 from v2 outputs kept in reports/); its input fingerprints were not recorded at the time, so input attribution is limited to code and method changes.

## Conclusions

3 of 8 headline metrics changed meaningfully.