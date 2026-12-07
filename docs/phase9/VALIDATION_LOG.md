# Phase 9 validation log

## 2026-12-07 — first vintage (O*NET 31.0 only)
- Engine: `emerging/engine.py` (corpus, LSA embeddings, dedupe, novelty, term bursts, clustering, bootstrap
  stability), `emerging/candidates.py` (topic and semantic candidates, 8 features, equal-weight index),
  `emerging/history.py` (SOC crosswalk classification and emergence backtest; awaiting data),
  `emerging/phase9.py` (runner, reports, dated vintages). 7 tests.
- 338 emerging tasks: 73 new work, 208 existing work in a new place, 46 revisions, 11 near-duplicates.
- Strongest signal: drones / uncrewed aircraft (54 tasks, 50+ occupations, none before 2020). Stable across
  embedding dimensions 100/200/300 (top candidate in all three).
- Negative findings: O*NET task statements mention AI almost nowhere (4 "artificial intelligence", 2 "machine
  learning", 2 "generative", 0 "chatbot" in 18,838) — the database lags AI. Several health topics rank because of
  O*NET's re-survey cycle, not demonstrated new work; flagged as artifacts.
- Pretrained sentence embeddings unavailable (Hugging Face blocked); LSA used.
- Not yet validated: historical backtest, learned index weights, emergence windows (data requested).

## 2026-12-07 — Phase 9b: literature review, historical backtest, Future Human Needs engine
- Literature review and methodology comparison: `docs/research/LITERATURE_REVIEW.md`,
  `docs/research/METHODOLOGY_COMPARISON.md` (10 studies; reuse decisions; originality classification — nothing
  classified original).
- Historical backtest (`emerging/backtest.py`, outputs `reports/phase9/backtest/`): predictors from O*NET 20.1
  (2015) and OEWS 2012–15 only; outcome = SOC 2010 codes split or carved from residuals in SOC 2018.
  - Crosswalk: 681 unchanged, 85 renamed, 37 carved from residual, 33 split, 31 merged; 37 of 818 old codes
    restructured.
  - **Negative:** emerging-task count/share/novelty/write-ins AUC 0.49–0.53 (intervals include 0.5). Text match of
    2015 new-work clusters to 2018 titles: recall 0.157 vs permutation null 0.166.
  - Baselines (residual flag, size, 2012–15 growth): CV AUC 0.79. O*NET detail codes AUC 0.67, no gain over
    baselines.
  - Persistence: of 402 O*NET 20.1 'New' emerging tasks, by 25.1: 56% incorporated, 30% still emerging, 14% not
    retained; novelty and write-ins do not predict which (AUC 0.51 / 0.46).
  - Decision: Emerging Occupation Index stays an equal-weight descriptive ranking; not promoted as a predictor;
    weights not learned (no signal to weight). Emergence windows remain "not estimated".
- Future Human Needs engine (`needs/`, `data/catalog/human_needs.yaml`, outputs `reports/phase9b/`): conditional
  2030 simulation; leisure-Engel option unvalidated; no historical validation yet (downloads listed).
- Defect found: `activity.sector_intensity` divides OEWS sector employment (which includes state/local
  government school and hospital staff in NAICS 61/62) by BEA private gross output, inflating jobs per $M in
  education (27.7 vs ≈5.4 corrected) and health (6.3 vs ≈4.5). Added `sector_intensity_private`; Phase 9b uses it.
  **Phase 8.1 results (new-work jobs by sector) used the uncorrected version and overstate education/health
  jobs; Phase 8 reports are left unchanged here and the fix is flagged for a Phase 8 follow-up.**
- Novelty classifier applied to Phase 9 candidates: 15 unresolved, 2 renamed, 0 novel, 0 hype (no attention
  data ingested yet).

## 2026-12-07 — Phase 9b, second pass (owner downloads: ATUS 2003-24, CEX 2023-25, del Rio-Chanona archive)
- ATUS microdata (`needs/atus.py`): hours by category and leisure minutes 2003-2024. Purchasing time fell from 0.82 to
  0.68 h/day; games 9.8 -> 22.0 and computer leisure 7.8 -> 12.1 min/day; socializing 46.7 -> 35.1, reading
  21.9 -> 16.8.
- Leisure Engel curves estimated on 2003-07 cells (approximation of Aguiar et al. 2021, no instrument).
- **Hindcast 2003-07 -> 2015-19 (negative finding kept):** RMSE (min/day). Broad categories: none 2.70,
  proportional 3.12, Engel 3.34, trend 6.76 - no rule beats "no change". Leisure: none 4.65, proportional 4.23,
  Engel 4.17, trend 4.09 - small gains; all miss technology-driven shifts (games, computer, TV). Decision:
  proportional stays default; Engel stored, not promoted; a new-goods composition channel added to Phase 10.
- CEX Engel elasticities (`needs/cex.py`, 101 items, 3 years, year FE): e.g. fees and admissions 1.82, education
  1.32, food away 1.09, food at home 0.64, healthcare 0.67. Cross-sectional, not causal (E). For Phase 10.
- del Rio-Chanona et al. (`transitions/network.py`, their code imported unchanged, not redistributed):
  **exact replication** of their automation-shock run (max abs diff 1.4e-13). HCTM 2030 shock (task savings,
  title-mapped, 81% of employment matched at cosine >= 0.5): aggregate unemployment 5.26% -> 5.30% with the
  network; occupation changes -0.39 to +0.48 pp (office, management, finance, software up; construction, food,
  transport down); ~0 with a complete network. Reallocation-only by construction (total demand constant).
