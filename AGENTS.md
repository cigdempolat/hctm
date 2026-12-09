# AGENTS.md — rules for anyone (human or AI) changing HCTM

## What this repository is
HCTM forecasts how AI and robotics change technology adoption, work, the economy and daily life, and (from V3)
emerging occupations, industries, skills and opportunities. Read `docs/V3_MASTER_PLAN.md` first, then
`docs/MODEL.md`, `docs/LIMITATIONS.md` and the latest phase report.

## Branches
- `main`: v1 (tag `v1.0`). `v2-dev`: v2 (Phases 1–7, tip fea19d1). `phase8-scientific-corrections`: Phase 8.
- One branch per later phase (`phase9-…`, …). Never merge into `main` or `v2-dev` without the owner's approval.
- Commit in small, tested increments. Pull requests target `v2-dev` (draft while material issues remain).

## Commands
```
pip install -e .[dev,app,bayes]
python -m pytest -q                 # must pass before every commit
python -m hctm run-all              # full pipeline (needs data/raw/manual downloads, see docs/DATA_DOWNLOADS.md)
python -m hctm phase3 | phase4 | phase5 [--part …] | phase6 | phase7 | phase8 … | phase9 | phase9b | phase10 | phase11 | phase12 | update | phase14
python -m hctm provenance           # regenerates docs/DATA_PROVENANCE.md and docs/ASSUMPTION_REGISTRY.md
streamlit run app/streamlit_app.py
```
Long jobs (PyMC fits, full Sobol) can exceed 3 minutes; split them with `--part`/`--quick` where available.

## Scientific rules (non-negotiable)
1. Never fabricate data, sources, parameter values or validation results. If data is missing, build the
   interface, mark the component **unvalidated**, and list the download in `docs/DATA_DOWNLOADS.md`.
2. Every parameter has a class: **O** observed, **E** estimated from data here, **L** literature/official
   projection, **X** assumption, **S** scenario, **H** speculative hypothesis. Record it in
   `docs/parameter_registry.csv` or a `data/catalog/*_parameters.yaml` entry with `class` and `source`/`note`.
3. Keep data vintages: remote files are pinned (commit SHA) and checksummed in `data/raw/manifest.json`;
   manual files are checksummed in `data/catalog/manual_sources.yaml`; hand-copied values live in
   `data/snapshots/*.csv` with a `source` column.
4. No temporal leakage: a forecast made "as of" t may only use data dated ≤ t (see `backtest.fits_as_of`).
5. Compare every new model with simple baselines (last value, linear trend, v2 model) on the same targets.
   Promote only with measured improvement or documented explanatory value; record the decision.
6. Keep failed experiments and negative findings in the phase report and `docs/phase*/VALIDATION_LOG.md`.
7. Conditional simulations are not predictions; probabilities only where statistically defensible
   (no scenario weights presented as probabilities, no scores read as probabilities).
8. Accounting must close: tests check identities, bounds, non-negativity and solver convergence.
9. Weak causal designs are reported as correlations, with pre-trend, placebo and sensitivity results.
10. Narratives are generated only from saved structured outputs and tagged [data]/[model]/[assumption]/[illustrative].

## Where things are
`src/hctm/` code (one package per area), `tests/` (pytest), `data/catalog/` (sources, parameters),
`reports/phaseN/` (generated outputs + report.md), `docs/` (plans, audits, logs, registries).
Preserve old results: never overwrite `reports/v1_baseline/` or a previous phase's reports when developing a
new phase; write to the new phase's folder.
