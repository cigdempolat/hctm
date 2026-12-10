# V4 implementation plan

Order is binding: 16 → (17 in parallel with 16's validation) → 18-21 only after 16 passes its accounting gate.
One branch for V4 (`v4-future-intelligence`); one commit series per phase; draft PR into `v2-dev` per phase.

| Phase | Deliverable | Acceptance criteria | Data needed (status) |
|---|---|---|---|
| 16 Unified occupational demand | `unified/` package, CLI `phase16`, vintage, downstream switch | (a) Σocc jobs = Σsector jobs = aggregate jobs, every draw/year, rel. error < 1e-9; (b) decomposition components sum to the total change (< 1e-6); (c) no-AI run reproduces BLS aggregate path; (d) staffing drift promoted only if it beats static shares in the 2021→2023 ⇒ 2025 backtest; (e) comparison table vs V3 shortcut and BLS reference; (f) skills/careers/Observatory read the unified file | OEWS sector 2021-2025 (have), BEA IO (have), BLS EP (have) |
| 17 Knowledge graph | `kg/` schema + loader + validation, seeded from existing traceable tables (O*NET, BLS, BEA, Phase 10 bottlenecks, literature review) | every edge has source, date, strength, uncertainty, scenario dependency, status; entity resolution tests; no edge without a source | O*NET/ESCO/BLS (have/optional ESCO); LLM extraction only with cited passages |
| 18 Emerging occupations V2 | signals pipeline, embeddings, temporal clusters, survival model | beats frequency, growth, host-occupation and permutation baselines out of sample, else labelled experimental | Autor et al. *New Frontiers* replication data (**download needed**), job postings (**not available** — open data options listed), patents (PatentsView, optional) |
| 19 Skills V2 | hierarchical taxonomy O*NET → ESCO, skill intensity over O*NET vintages, forecast vs static/momentum | beats static and momentum baselines on held-out O*NET vintage; specific competencies | ESCO (**download**), O*NET 20.1/25.1/31.0 (have) |
| 20 Markets & business | opportunity records (customer, problem, service, evidence, capital, competition, TRL, regulation) | every field sourced or 'unknown'; historical emergence check where BDS/BFS allow | BDS/BFS (have), regulation sources (optional) |
| 21 Careers V2 | transition graph incl. stay/adapt/multi-step/emerging/leadership/entrepreneurship; user weights; scenario regret | feasible paths only; declining occupations never labelled stability without justification; learning plans from prerequisites | Phase 16 output; credential/licensing table (O*NET job zones + state licensing, optional) |
| 22 Life simulation | household time + budget model per scenario/horizon, employed/displaced/self-employed/retired | 24 h and budget identities hold; 2035 only where inputs exist | ATUS, CEX (have) |
| 23 Insights | engine answering the 9 questions from saved outputs only | every number traceable (test parses statements and finds source cell) | — |
| 24 Validation | protocol in VALIDATION_PROTOCOL.md applied to 16-23 | CIs on improvements; failures preserved | historical vintages (partly have) |
| 25 Observatory V4 | 10 decision pages | displays what/why/who/opportunity/actions/assumptions/confidence/unknowns | — |

## Phase 16 detailed steps
1. Expose occupation × sector jobs from `msfc` (no behaviour change; V3 outputs must stay identical).
2. Shared draw set per scenario (seed recorded in the vintage manifest).
3. Additive decomposition by sequential substitution: no-AI → +displacement (labor coefficient S, output fixed) →
   +new tasks (ρ) → +price-induced demand (output with prices, no AI investment) → +AI investment demand (new
   activity) ; IO spillover split = output change minus own-sector final-demand change.
4. Staffing drift: within-sector log-share trend from OEWS 2021-2023, tested on 2025; shrinkage; promoted only if it wins.
5. Mobility: occupation demand change → network model → occupation unemployment (Census crosswalk from 9b).
6. Infrastructure-constrained variant (class X).
7. Outputs + vintage; switch Observatory, skills and careers demand to the unified file; compare with V3.
