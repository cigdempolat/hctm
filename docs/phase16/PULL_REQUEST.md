# V4 Phase 16: unified occupational demand model (draft PR into v2-dev)

Replaces BLS x (1 - hours saved) as the primary occupational forecast with occupation x sector jobs from the
multi-sector SFC model on one shared draw set, with an exact decomposition (displacement, new tasks, product demand,
AI investment, supply-chain spillovers), a technology-neutral baseline calibrated to BLS aggregate and industry
growth, a backtested within-sector staffing drift, a mobility network run, an electricity-constrained variant, a
forecast vintage and a prospective registry entry. Skills, careers and the Observatory read the unified draws.
V3 outputs are unchanged. Do not merge without owner approval. See reports/phase16/report.md.
