# Phase 8 validation log

Each entry: date, step, what was run, result, decision. Negative results stay in this log.

## 2026-12-07 — Stage 0 baseline
- Baseline commit: fea19d1 (branch v2-dev = phase8-scientific-corrections at start).
- Environment: Python 3.10.12; numpy 2.2.6, pandas 2.3.3, scipy 1.15.3, pymc 5.25.1, arviz 0.23.4,
  duckdb 1.5.6, matplotlib 3.10.9, streamlit 1.65.0, altair 6.2.2, pytest 9.2.0, PyYAML 6.0.4, openpyxl 3.1.5
  (owner's machine). Cloud build copy: Python 3.13.18, same pins via pyproject.
- Tests: 88 passed (owner's machine and cloud copy).
- Reproduction of v2 outputs from a clean clone: Phase 3 aggregate.csv max relative difference 1.3e-15;
  Phase 4 results.csv 1.1e-7 (floating-point order effects). Reproduced.
- Not re-run at Stage 0 (time): Phase 2 PyMC fits, Phase 5 full Sobol/bootstraps, Phase 7 hierarchical refits.
  Their saved outputs are the baseline.
- Push/PR: the build sandbox cannot push (GitHub write blocked); owner pushes from own terminal.

## 2026-12-07 — 8.7 accounting corrections
- Added `hctm/units.py` (jobs, workers, hours, FTE, labor force; CES 34.2 h/week, CPS 5.4% multiple jobholders).
- Added `economy/sfc3.py` (v2 `sfc.py` untouched). Findings in v2, now corrected in sfc3:
  1. Labor force and unemployment mixed jobs and persons (LF built from job counts). Now persons.
  2. Shorter week used 1 − share × S × (1 − ρ) for every pay fifth: it mixed the new-work share into hours and
     ignored differences between fifths. Now h_q = 1 − share × S_q. The same formula is in v2 Phase 6
     (`civilization/phase6.py`); to be replaced when Phase 6 is regenerated on v3.
  3. Excess labor demand was clipped silently; now reported as `shortage`.
  4. Solver could stop after 60 iterations without reporting; now iterations and residual are stored and asserted.
- Tests: 17 new (unit conversions; baseline unemployment = u0 in persons; 12 random-parameter property runs for
  non-negativity, bounds, FTE identity, unemployed ≤ labor force, convergence, flow/stock identities; shorter
  week by fifth; documented v2 formula). Full suite: 105 passed.
