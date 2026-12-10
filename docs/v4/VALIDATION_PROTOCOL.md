# V4 validation protocol (fixed before models are built)

## General rules
- As-of data only (`backtest.fits_as_of`); historical vintages for every backtest.
- Every predictive model has named baselines and a pre-stated primary metric; improvements reported with
  bootstrap 95% CIs; a model whose CI includes zero improvement is **experimental** and excluded from production
  recommendations unless a documented non-predictive purpose justifies it.
- Failures are written to `docs/v4/VALIDATION_LOG.md` and kept in the app's evidence page.
- Forecasts for checkable future data are registered in `forecasts/prospective_registry.yaml` (hashed) before the data exist.

## Per phase

| Phase | Target | Primary metric | Baselines | Design |
|---|---|---|---|---|
| 16 accounting | identities | max relative error | — | every draw, year, scenario, mechanism |
| 16 staffing drift | 2025 within-sector occupation shares | employment-weighted MAE of shares; occupation-level employment MAPE | static 2023 shares; sector-average drift | fit 2021→2023, predict 2025 |
| 16 occupation model | occupational employment changes | Spearman / MAE vs realized | BLS reference, V3 shortcut, last value | 2019→2025 hindcast where a pre-period exists (AI shock small: tests the machinery, not AI effects); prospective registry for 2026-2030 |
| 18 emergence | new SOC detailed occupations / new O*NET alternate titles | precision@k, recall, AUC | frequency, growth, host-occupation, permutation null | 2010→2018 SOC revision; Autor et al. new-title data if obtained |
| 19 skills | change in O*NET skill importance across vintages | Spearman | static, momentum | 20.1→25.1 fit, 25.1→31.0 test |
| 20 markets | emergence of new industries/firms (BDS/BFS) | precision@k | sector growth, size | rolling origin |
| 21 careers | feasibility (observed transitions) **and** outcomes (wage/employment after move) kept separate; regret across scenarios | precision@10; outcome where panel data exist; max regret | same-group, wage, base rate | leave-one-family-out; scenario regret |
| 22 life | 24 h and budget identities; ATUS/CEX hindcast | identity error; MAE | last value | 2019→2023 |
| 23 insights | traceability | share of numeric statements matched to a source cell (must be 100%) | — | automated test |
