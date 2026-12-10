# Phase 15 validation log
- Tests: `tests/test_phase15.py` (category rules, interval ordering, mechanism monotonicity, resource sources,
  narrative tags and number provenance, provenance cards for all families, AppTest of 10 pages x 2 horizons). 209 pass.
- Navigator and live simulator smoke-tested with AppTest (no exceptions; stock-flow residual printed on page).
- Finding: 'significantly more' occupations are 100% BLS-trend driven (no occupation-level AI demand channel).
- Finding: 2030 'significantly less' list is mostly pre-existing BLS decline; AI becomes the main driver by 2035
  under the pessimistic mechanism (76%).
- Fixed during build: Today page claims replaced with numbers read from files; sector codes mapped to names.
