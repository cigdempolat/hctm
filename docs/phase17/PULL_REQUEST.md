# V4 Phase 17: evidence and opportunity knowledge graph (draft PR into v2-dev)
`src/hctm/kg/` (schema, resolve, build, validate, evidence, store, run), CLI `python -m hctm phase17`.
46k nodes / ~250k edges from registered sources, each edge with source, date, evidence class, strength, uncertainty,
scenario dependency and validation status; versioned (data/kg/<version>/, manifest committed). Structural validation
passes; two empirical relationship checks pass; gaps listed in reports/phase17/report.md. Do not merge without approval.
