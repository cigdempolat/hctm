# V4 Phase 18: emerging occupation discovery V2 (draft PR into v2-dev)
`src/hctm/emerging_v2/` (parse, embed, labels, clusters, backtest, survival, modern, run, report), CLI
`python -m hctm phase18 [--embedder sbert|lsa]`. Historical labels from five DOT editions (1939-1991) separating new
work from renames and rewording; leakage-free cluster tracking; rolling-origin backtest with frequency, growth,
past-emergence, V3-novelty and permutation baselines; survival model; O*NET 2015-2026 check; observed table of where
new titles appear now. Result: only the simple past-emergence rule validates (on DOT); learned models are experimental;
emerging specialties are not admitted to career recommendations. Do not merge without approval.
