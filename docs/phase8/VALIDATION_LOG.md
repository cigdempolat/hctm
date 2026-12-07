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
