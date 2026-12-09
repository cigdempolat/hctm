# Phase 13 validation log

## 2026-12-09 — first version
- Schedule: 18 sources; all current or static in the build environment (OEWS zips held on the owner's machine).
  GitHub pins (METR, GPTs-are-GPTs) match upstream HEAD.
- Data quality: 28 processed tables pass after fixing the duplicate-key rule (first version flagged soc x sector
  tables and blank EP rows as duplicates - false positives).
- Change detection replay: 7 of 158 observations flagged; 6 in 2008-10 or 2020-21, the other is the 2022 job-creation
  rebound. Limitation: low power on short annual series (2009 drop in establishment entries not flagged).
- Revision v2 -> v3: 3 of 4 comparable headline metrics changed meaningfully (jobs vs reference -2.4M -> -8.9M,
  unemployment 7.2% -> 10.1%, Q1 real income +1.0% -> +0.6%); capability forecast unchanged. Attribution: code and
  method (v2 inputs not fingerprinted at the time).
- Drift: capability ensemble 80% coverage 85% (p = 0.56) with 2 CUSUM alarms (first 2025.6, models beating the
  forecast); exponential alone 32% coverage, 9 alarms. Adoption: linear 5-year 2010s (44%) and logistic 2000s (62%)
  under-cover (p < 0.05); hierarchical 2000s borderline (67%, p = 0.05).
