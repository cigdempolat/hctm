# Phase 16 implementation plan - unified occupational demand model

Acceptance criteria (from docs/v4/IMPLEMENTATION_PLAN.md):
a. occupations = sectors = aggregate jobs, every draw/year/scenario/mechanism (rel. error < 1e-6)
b. decomposition telescopes exactly per draw
c. no-AI run reproduces the BLS aggregate path (and, added here, BLS industry growth by sector)
d. staffing drift promoted only if it beats static shares out of sample with a CI excluding zero
e. comparison with V3 shortcut and BLS reference
f. skills, careers and Observatory read the unified forecast

Code: `economy/msfc.py` (new optional args `staff_shift`, `sector_scale`; returns `jobs_occ`, `f`; V3 outputs
byte-identical when unused), `unified/{staffing,model,run,mobility,api,downstream,report}.py`, CLI `python -m hctm phase16 [--vintage]`.
