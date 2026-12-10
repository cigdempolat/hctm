# Phase 17 validation log

| Check | Result | Status |
|---|---|---|
| Structural (types, endpoints, provenance fields, vocab, duplicates, ranges) | 0 violations | pass |
| **Bug found by validation**: edge builder realigned pandas Series by index, scrambling values (staffing sums off by a median 89%) | fixed: positional arrays; regression test added | fixed |
| Staffing edges vs OEWS national totals | median abs. diff 0.4%, 91% within 5%, total ratio 0.998 | pass |
| O*NET related pairs vs random pairs, shared ESCO essential skills | Jaccard 0.111 vs 0.012, AUC 0.85 | pass (two independent sources agree) |
| ESCO-O*NET crosswalk title overlap | exact 0.16 > close 0.06 ≈ broad 0.06 ≈ narrow 0.05 | consistent |
| Crosswalk v1.1 concepts missing from ESCO 1.2.1 | dropped and counted (not re-linked by guessing) | recorded |
| Product / activity nodes, produces / enables edges | no traceable source yet | interface only |
| LLM extraction | not used; interface enforces verbatim quotes and rejects invented numbers (tests) | n/a |
