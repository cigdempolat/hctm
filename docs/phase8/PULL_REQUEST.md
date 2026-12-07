# Phase 8: scientific corrections (draft)

Target: `v2-dev`. Draft: material issues remain (see "Open issues").

## What this changes
Stage 0 (AGENTS.md, plans, generated provenance and assumption registries) and Phase 8 items 8.1–8.11:
accounting units, reference scenarios, task-capability framework, independent activity formation, a
20-sector stock-flow economy, forecast calibration, causal robustness, selection bias, structural uncertainty
and adversarial tests. v2 code paths are unchanged; new code lives in `labor_v3/`, `economy/sfc3.py`,
`economy/msfc.py`, `economy/mcalib.py`, `causal/robustness.py`, `analysis/selection_bias.py`,
`validation/calibration.py`, `sensitivity/structural.py`, `phase8.py`.

## How to check
```
pip install -e .[dev,app,bayes]
python -m pytest -q            # 136 tests
python -m hctm manual          # identifies the new downloads (O*NET 31.0, BLS AI exposure, BDS, BFS)
python -m hctm phase8          # all parts; or --part <name>
```
Read `docs/phase8/PHASE8_AUDIT.md`, `docs/phase8/VALIDATION_LOG.md`, `docs/V2_VS_V3.md`.

## Open issues (why draft)
- Reinstatement (new tasks inside jobs) and capability timing dominate 2030 job uncertainty and are not
  identified by current data; results are shown both ways.
- Several new inputs are assumptions (job-zone task lengths, reliability mapping, regulation proxy, AI
  investment multipliers); listed in `docs/ASSUMPTION_REGISTRY.md`.
- Phase 6 daily-life outputs still use the v2 shorter-week formula.
