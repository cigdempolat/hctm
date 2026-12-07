# Research limitations and unresolved questions

## Audit status (docs/audit/AUDIT_v1.md)
| Finding | Status |
|---|---|
| C1–C4 | fixed (Phase 1–2) |
| C5 money leaks | fixed: stock-flow consistent model with identity tests (Phase 4) |
| H1 survivor bias in diffusion | partly: hierarchical pooling; failed technologies still absent from the data |
| H2 duplicates | fixed |
| H3 uncertainty lost between steps | fixed for capability → labor → economy (joint draws); clocks report still uses its own draws |
| H4 outdated labor data | fixed (OEWS 2025, O*NET 2025, BLS EP 2025–35, BEA 2025) |
| H5 task duration | partly: frequency × importance × relevance; O*NET has no durations |
| H6 exposure = time saved | fixed: exposure, feasibility, adoption, productivity, displacement separated |
| H7 demand elasticities | partly: BEA labor shares and supply chains observed; price elasticity and pass-through still assumed |
| H8 no-AI baseline | fixed (BLS projections) |
| H9, H10 inconsistent gains, rehiring | fixed in the economy model (demand-determined employment); occupational destinations still aggregate |
| M1 scenario mechanics | labeled S/X; Sobol analysis for the labor and economy outputs |
| M2 cost clock | open: only two cost-per-success points |
| M3, M5–M7, M10 | fixed |
| M4 adoption ceilings and noise | partly: posterior predictive check; holdout shows over-prediction of 2026 |
| M8 J-curve | descriptive only; AI effect handled by the Phase 5 event study |
| M9 re-verification | partly: middle wealth shares and basket shifts remain approximate |
| L1 | fixed; L2 partly (accounting and regression tests; no golden-number tests); L3 fixed (seed stability); L4 open (documented) |

## Main limitations
1. **No ground truth for the future.** Only adoption and capability models can be backtested. Labor, economy and
   daily-life results are conditional scenarios.
2. **Short AI series.** Survey measures of AI use start in 2024; the adoption fit over-predicts the 2026 plateau.
3. **Exposure labels are from 2023** and describe what models could do then.
4. **Causal evidence is fragile.** The 2025 employment effect ranges from 0% to −4.3% per sd of exposure,
   depending on whether the 2019–22 boom in exposed jobs would have continued.
5. **Largest open inputs** (Sobol): how much new work AI creates, when AI handles work-week tasks, and how much
   demand rises when prices fall.
6. **Economy model simplifications:** one good, fixed interest rate, no inflation, households grouped by worker
   pay fifth (retirees not modeled), stock ownership by pay fifth assumed.
7. **Daily life:** ATUS averages mix workdays and other days; home time savings, electricity price response and
   budget shares are assumptions; household profiles are fictional composites.
8. **Historical families:** firm technologies (tractors, robots) have few published points; tractor 1954 includes
   garden tractors.

## Unresolved questions
- How fast does AI create new tasks and occupations (reinstatement)? This drives most of the job uncertainty.
- Will the TH1.1 task-horizon metric keep its meaning beyond ~16 hours?
- How much of the 2023–25 slowdown in exposed occupations is AI vs the end of the pandemic tech boom?
- How will electricity supply respond to data-center demand (price vs new capacity)?
- How will AI ownership be distributed (who holds the equity of AI-intensive firms)?
