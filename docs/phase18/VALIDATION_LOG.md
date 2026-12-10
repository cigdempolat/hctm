# Phase 18 validation log

| Check | Result | Status |
|---|---|---|
| Sentence embeddings | huggingface.co blocked (cloud and device); LSA fallback used; switch is automatic | pending owner network setting |
| HDBSCAN (leaf) on LSA | 76-83% noise, 37-76 clusters per edition | not used; k-means (entries/40) instead; re-test with sentence embeddings |
| Label calibration | tau = 10th pct of definition similarity of 620 gender-neutral 1977 renames (0.676) | data-driven |
| Label sensitivity (tau q 0.05/0.10/0.20) | ranking of methods unchanged | robust |
| DOT rolling origin (1949->65, 1965->77, 1977->91[groups 6-9]) | past-emergence rule p@20 0.28 vs null 0.03, frequency 0.15, V3 novelty 0.05; CIs vs each exclude 0 | validated (simple rule) |
| Poisson GLM / GBM (size, growth, acceleration, industry diversity, tech terms, drift, past emergence) | do not beat the rule (CI includes 0, point estimate lower) | experimental, not promoted |
| V3 text novelty (centroid drift) | ~ chance (p@20 0.05) | failed (second time; kept as baseline) |
| Survival of new entries (1949 train -> 1965 test) | AUC 0.69 vs definition length 0.68, CI includes 0 | experimental |
| O*NET 20.1 -> 25.1 -> 31.0 titles | 'new' titles mostly curation; rule inconclusive (CI vs null includes 0) | inconclusive; needs job postings |
| Protocol deviation | VALIDATION_PROTOCOL named the SOC 2010->2018 revision / Autor new-title data; the full Autor package (>1 TB, confidential Census) is unavailable, so DOT editions from the same authors' dataset were used; SOC-revision backtest remains the V3 Phase 9 result | recorded |
