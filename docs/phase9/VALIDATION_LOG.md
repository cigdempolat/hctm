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
