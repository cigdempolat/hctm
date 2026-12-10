# Phase 17 report - evidence and opportunity knowledge graph (version 2026.12.10)

46,202 nodes, 253,750 edges, built only from registered sources (O*NET 31.0, ESCO 1.2.1, ESCO-O*NET crosswalk,
OEWS 2025, BEA 2025 total requirements, Eloundou et al. exposure labels, HCTM catalogs and model outputs). Every edge
carries source, date, evidence class, strength, uncertainty, scenario dependency and validation status. Stored in
`data/kg/2026.12.10/` (parquet, rebuilt by `python -m hctm phase17`); manifest committed in `data/kg/manifest_2026.12.10.json`.
No LLM was used; `kg/evidence.py` defines the only place one may be plugged in (verbatim-quote and no-invented-number checks).

## Structural validation (must pass)
| unknown_node_types | duplicate_node_ids | unknown_relations | dangling_src | dangling_dst | wrong_endpoint_types | missing_source_or_date | unknown_evidence | unknown_validation | duplicate_edges | values_out_of_range | passed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | True |

## Empirical relationship checks
- **Staffing edges vs national totals:** 830 occupations; median absolute difference 0.38%,
  91% within 5%, total ratio 0.998 (gap = OEWS suppressed industry cells).
- **Related occupations share ESCO skills:** O*NET related pairs (via the ESCO crosswalk) share 0.111 of
  essential ESCO skills vs 0.012 for random pairs; AUC 0.85 over 11,148 pairs.
  Two independent taxonomies agree, which validates the crosswalk links and the relatedness edges jointly.
- **Crosswalk title overlap** (exact matches should overlap more than broad ones):
| Type of Match | count | mean | median |
|---|---|---|---|
| broadMatch | 1993 | 0.055 | 0.000 |
| closeMatch | 1386 | 0.057 | 0.000 |
| exactMatch | 498 | 0.157 | 0.143 |
| narrowMatch | 200 | 0.047 | 0.000 |

## Coverage (what is populated and what is only an interface)
| kind | name | count | status |
|---|---|---|---|
| node | technology | 8748 | populated |
| node | capability | 1 | populated |
| node | activity | 0 | interface only (no traceable data yet) |
| node | need | 8 | populated |
| node | bottleneck | 8 | populated |
| node | product | 0 | interface only (no traceable data yet) |
| node | industry | 20 | populated |
| node | occupation | 3918 | populated |
| node | task | 18838 | populated |
| node | skill | 14647 | populated |
| node | regulation | 2 | populated |
| node | education | 12 | populated |
| relation | performs | 18838 | populated |
| relation | requires_skill | 142390 | populated |
| relation | uses_technology | 29416 | populated |
| relation | typical_education | 1754 | populated |
| relation | related_to | 15944 | populated |
| relation | same_as | 4077 | populated |
| relation | employs | 7963 | populated |
| relation | buys_from | 185 | populated |
| relation | served_by | 20 | populated |
| relation | time_saved_by | 21 | populated |
| relation | exposed_to | 10515 | populated |
| relation | broader | 20819 | populated |
| relation | subject_to | 264 | populated |
| relation | constrains | 2 | populated |
| relation | changes_demand | 1542 | populated |
| relation | enables | 0 | interface only (no traceable data yet) |
| relation | produces | 0 | interface only (no traceable data yet) |

Gaps, stated plainly: *product*/*activity* nodes and *produces*/*enables* edges have no traceable source yet (Phase 20
will add opportunity records); US licensing is represented only by an O*NET-derived flag and EU regulated
professions (ESCO), not by a legal database; need->industry and need->technology links are catalog assumptions (X/H).

## Evidence classes by relation
| relation | evidence | validation_status | edges |
|---|---|---|---|
| broader | official_classification | not_applicable | 20819 |
| buys_from | official_statistics | not_applicable | 185 |
| changes_demand | model_output | partially_validated | 1542 |
| constrains | model_output | partially_validated | 2 |
| employs | official_statistics | not_applicable | 7963 |
| exposed_to | peer_reviewed | partially_validated | 10515 |
| performs | official_classification | not_applicable | 18838 |
| related_to | official_classification | not_applicable | 15944 |
| requires_skill | official_classification | not_applicable | 126051 |
| requires_skill | official_statistics | not_applicable | 16339 |
| same_as | official_classification | validated | 4077 |
| served_by | assumption | unvalidated | 20 |
| subject_to | derived | unvalidated | 248 |
| subject_to | official_classification | not_applicable | 16 |
| time_saved_by | hypothesis | unvalidated | 21 |
| typical_education | official_statistics | not_applicable | 1754 |
| uses_technology | official_classification | not_applicable | 29416 |

## Example query: occupation profile, Software Developers (15-1252)
- O*NET skills (importance >= 3): 20; ESCO matches: industrial mobile devices software developer, database developer, mobile application developer, user interface developer, embedded systems software developer;
  ESCO essential/optional skills reachable: 1069
- Technologies: 429 (hot: 152)
- Top industries by jobs: Professional, Scientific, and Technical Services, Information, Finance and Insurance
- AI demand effect 2030 (Phase 16): demand_only -5.6%; with_new_tasks -1.1%
