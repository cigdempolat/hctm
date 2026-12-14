# Phase 18 validation log

| Check | Result | Status |
|---|---|---|
| Sentence embeddings | all-MiniLM-L6-v2 supplied locally by the owner (data/raw/manual/all-MiniLM-L6-v2; huggingface.co blocked in the workspace); full re-run done. LSA run preserved in reports/phase18_lsa_fallback | done |
| HDBSCAN (leaf) | LSA: 76-83% noise; sentence embeddings: 78-87% noise (39-88 clusters) | not used; k-means (entries/40) |
| Label calibration | tau = 10th pct of definition similarity of 620 gender-neutral 1977 renames (0.676) | data-driven |
| Label sensitivity (tau q 0.05/0.10/0.20) | ranking of methods unchanged | robust |
| DOT rolling origin, LSA embedding (earlier run) | past-emergence rule p@20 0.28 vs null 0.03, frequency 0.15, V3 novelty 0.05; CIs exclude 0 | validated under LSA only |
| DOT rolling origin, sentence embeddings (final) | past-emergence rule p@20 0.133 = null 0.133, frequency 0.133, V3 novelty 0.083; CIs vs each include 0 (null [-0.13, 0.10]); mean Spearman 0.28 vs null 0.02 | **not validated on the primary metric; finding is not robust to the embedder** |
| Poisson GLM / GBM (size, growth, acceleration, industry diversity, tech terms, drift, past emergence) | do not beat the rule (CI includes 0, point estimate lower) | experimental, not promoted |
| V3 text novelty (centroid drift) | ~ chance (p@20 0.05) | failed (second time; kept as baseline) |
| Survival of new entries (1949 train -> 1965 test), LSA | AUC 0.69 vs definition length 0.68, CI includes 0 | experimental (earlier run) |
| Survival, sentence embeddings (final) | AUC 0.716 vs definition length 0.681, CI of difference [0.027, 0.043]; test base rate 0.81 vs train 0.52 so calibration not claimed | promoted (small gain) |
| O*NET 20.1 -> 25.1 -> 31.0 titles | 'new' titles mostly curation; rule inconclusive (CI vs null includes 0) | inconclusive; needs job postings |
| Protocol deviation | VALIDATION_PROTOCOL named the SOC 2010->2018 revision / Autor new-title data; the full Autor package (>1 TB, confidential Census) is unavailable, so DOT editions from the same authors' dataset were used; SOC-revision backtest remains the V3 Phase 9 result | recorded |

Lesson recorded: a cluster-level result that depends on the embedding is fragile; the cluster ranking is no longer treated as validated. Emerging specialties remain excluded from career recommendations.
