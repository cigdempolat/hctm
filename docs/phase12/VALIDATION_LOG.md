# Phase 12 validation log

## 2026-12-09 — first version
- Similarity vs observed mobility (del Rio-Chanona CPS network, 441 Census occupations mapped via Census
  2010 code list + BLS crosswalk): AUC 0.634 vs same major group 0.532 and
  wage proximity 0.530; top-10% pairs carry 38% of observed flow.
  Moderate: recommendations are presented as options.
- Ablation: the combined Nesta weighting beats every single part (skills, knowledge, activities, context).
- Nesta's desirable rule (wage ratio >= 0.75) keeps 65% of observed transition flow.
- Design change during build: with hours saved converted one-for-one, 'share of draws with growth' is ~0 for most
  occupations and cannot rank candidates; the demand objective is the median 2030 change, stability uses the p10.
- Policy analysis: 52 of 187 high-exposure occupations (13.9M workers) have <= 2 safe and
  desirable transitions (safe = median 2030 demand change >= employment-weighted median).
- Some occupations (e.g. accountants) lack O*NET education data: education years imputed from the job-zone median,
  flagged `edu_imputed` [X].
- Not validated: the demand objective (HCTM conditional simulation), education-gap-to-time mapping, plans.

## 2026-12-09 — dashboard screens for Phases 8-12
- Five tabs added (`app/v3_tabs.py`): V3 audit (Ph. 8), Emerging work & needs (Ph. 9, four sub-tabs), Opportunities
  (Ph. 10), Skills (Ph. 11), Career planner (Ph. 12, live engine cached; falls back to saved examples if raw data
  are absent). All read saved outputs; tags follow the reports.
- Checked headless (Streamlit AppTest: no exceptions, student and policymaker modes) and by browser screenshots.
