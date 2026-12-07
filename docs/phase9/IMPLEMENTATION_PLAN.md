# Phase 9 — Emerging Occupation Prediction Engine: plan

Branch `phase9-emerging-occupations` (from Phase 8, 095b6ed). Code `src/hctm/emerging/`, outputs `reports/phase9/`.

## Data
| Source | Status | Use |
|---|---|---|
| O*NET 31.0: task statements (with dates), emerging tasks (338, 2019–2026, New/Revision), technology skills (hot / in-demand flags), reported titles, skills, related occupations | have | current signals, novelty, skills, technology dependency |
| BLS EP 2025–35, OEWS 2019–2025, BEA, Phase 8 task model | have | demand outlook, industries, AI exposure |
| SOC 2000→2010 and 2010→2018 crosswalks | requested | historical emergence: which occupations were created |
| OEWS national 2012–2018 | requested | growth of newly created occupations |
| O*NET 20.1 (2015), 25.0 (2020) | requested | backtest: did earlier emerging tasks foreshadow later occupations / growth |
| Job postings, patents, regulations, business-activity text | not available (licensing / network) | interfaces only; marked unvalidated |
Pretrained sentence embeddings cannot be downloaded in the build sandbox (Hugging Face blocked): the embedding
backend is TF-IDF + truncated SVD (LSA), behind an interface that accepts other backends.

## Method
1. Corpus: all O*NET task statements + emerging tasks; normalized text; dates.
2. Embeddings (LSA), near-duplicate removal (cosine ≥ 0.9).
3. New title vs new work: an emerging task is "new work" if its novelty (1 − max cosine to all existing task
   statements in any occupation) is high; low novelty means existing work appearing in a new place.
4. Emerging topics: term burst = smoothed log ratio of term frequency in recently dated tasks (≥ 2024) vs
   older dated tasks, with minimum counts; technology terms flagged against O*NET hot technologies.
5. Temporal clustering of new-work tasks (agglomerative, cosine) → candidate work clusters; stability by bootstrap.
6. Features per cluster: novelty, breadth (host occupations), recency, host demand growth (BLS), viability (host
   wage), human complementarity (non-exposed task share, face-to-face context), technology dependency (hot-tech
   and AI-term share, Phase 8 exposure), AI effect on hosts (Phase 8). Each kept separately.
7. Emerging Occupation Index = mean of standardized features with equal weights (assumption), reported with its
   components; it is a ranking score, not a probability. Weights learned from history only when 2010/2018 SOC
   data arrive (positives: occupations later created; outcome: their growth).
8. Candidate reports: label, evidence tasks, hosts, skills, industries, demand outlook, uncertainty, emergence
   window (from historical lag distribution once available; otherwise "unvalidated").
9. Validation: cluster stability; sensitivity to embedding dimension and threshold; historical backtest (pending
   data); prospective: every run saves a dated candidate vintage for later scoring.

## Acceptance
Deterministic, tested components; every candidate traceable to O*NET task IDs/dates; index components shown;
no probability language; historical validation marked unvalidated until the crosswalk data exist.

## 9b (added 2026-12-07, per the owner's literature-review instruction)
1. Literature review + methodology comparison (`docs/research/`) before further Phase 9–12 features. Done.
2. Historical backtest with O*NET 20.1/25.1, SOC 2010→2018 crosswalk, OEWS 2012–2018 (`emerging/backtest.py`). Done.
3. Future Human Needs engine (`needs/`): time use → spending → industries → jobs → occupations; novel/renamed/hype
   classifier. Done as conditional simulation; historical validation pending downloads.
Command: `python -m hctm phase9b [--draws N]`.
