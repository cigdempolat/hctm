# V4 architecture

## Principle
One forecast object per vintage. Every downstream module (skills, careers, opportunities, life simulation, insights,
Observatory) reads it; none recomputes demand on its own draws.

```
                 shared draw set (scenario × draw, saved once per vintage)
                                   │
        capability ─ adoption ─ task feasibility ─► S_occ, wage, pass-through, elasticity, AI investment
                                   │
                  ┌────────────────┴─────────────────┐
     unified.demand (Phase 16)                 infrastructure constraint (Phase 10 → class X switch)
     msfc multi-sector SFC + dynamic staffing
       jobs[draw, year, occ, sector]
       decomposition: displacement │ new tasks │ demand (price) │ new activity (AI investment) │ IO spillover │ staffing drift
       reconciliation: Σocc = Σsector = aggregate, every draw
       mobility: network model fed with unified demand → occupation unemployment
                  │
     forecasts/vintages/<date>_v4_*/unified_occupations.parquet  (+ manifest, hashes)
                  │
  ┌───────────┬───┴────────┬─────────────┬───────────────┬───────────────┐
 skills V2   careers V2   opportunities  life sim (22)   insights (23) ─► Observatory V4 (25)
 (19)        (21)         (20)
                  ▲
 evidence knowledge graph (17): technology → capability → feasible activity → need → product → industry
                                → occupation → task → skill → regulation → education, every edge with source,
                                date, strength, uncertainty, scenario dependency, validation status
 emerging occupations V2 (18): signals → embeddings → temporal clusters → survival / viability; enters careers
                                and graph only if it beats baselines (24)
```

## Baselines kept side by side
- **BLS reference**: BLS 2024-34 occupational projections (class L), shown as a reference, never mixed with HCTM AI effects.
- **Technology-neutral baseline**: sector output path (no-AI msfc run, calibrated to BLS aggregate jobs) × 2025
  staffing (× estimated staffing drift where it passes its backtest). HCTM AI counterfactuals are differences from
  this baseline, so BLS technology assumptions are not counted twice.
- **V3 shortcut**: BLS × (1 − S), kept as a comparison model.

## Packages
`src/hctm/unified/` (16) · `src/hctm/kg/` (17) · `src/hctm/emerging_v2/` (18) · `src/hctm/skills_v2/` (19) ·
`src/hctm/markets/` (20) · `src/hctm/careers/` (21) · `src/hctm/life/` (22) · `src/hctm/insights/` (23) ·
`src/hctm/scival_v4/` (24) · `app/observatory_v4.py` (25). V3 packages stay untouched and importable.
