# Audit of V3 Phases 9-15 (2026-12-10)

Method: brief item vs delivered code/output; re-ran key computations; checked the 14 scientific principles
(no fabrication, parameter classes, no leakage, baselines, negative findings kept, tags). Full test suite: 209 pass.

## Scorecard

| Phase | Asked (V3 brief) | Delivered | Verdict |
|---|---|---|---|
| 9 / 9b | Emerging-occupation engine, literature benchmark, human-needs engine, network transitions | Engine + 2015-18 backtest, needs engine (time -> spending -> IO, budget closes), del Rio-Chanona network with Census crosswalk, literature review | Built. **Emergence detection fails its backtest** (recall 0.16 vs null 0.17) - kept visible and flagged |
| 10 | Industries & business opportunities, bottlenecks | Opportunity explorer, cards, measured bottlenecks (energy 1.48-1.66 the only one > 1) | Built; industry growth validated (Spearman 0.50) |
| 11 | Skill intelligence | Skill metrics, graph, validation | Premia validated (0.79); **momentum fails** (0.08) - dashboard ranks durability, not momentum |
| 12 | Personalized recommendations | Pareto engine for employees/students/policymakers/institutions | Validated (precision@10 0.65 vs 0.56 best baseline); geography accepted but not applied |
| 13 | Continuous intelligence | Schedules, quality (28/28), change detection, vintages, revisions, drift, CI workflow | Built; the workflow runs only after the branch is pushed and merged where GitHub schedules it |
| 14 | Independent validation | Scorecard, model card, prospective registry (P1-P5, hashed) | Built; macro remains unvalidated (no historical analogue) |
| 15 | Streamlit Observatory, 10 sections, provenance on every forecast | `app/observatory.py` 11 pages, provenance cards, tagged narratives, 2030 + 2035 outlooks | Built; AppTest on all pages x 2 horizons |

## Issues found in this audit and what was done

| # | Issue | Severity | Action |
|---|---|---|---|
| A1 | Phase 15 first build used 20 draws: base-scenario job median moved by ~1.5M between seeds | High (headline number) | **Fixed**: 200 draws; demand-only medians now stable to <0.1M; residual with-new-tasks spread (~0.6M) is real reinstatement uncertainty, stated in report |
| A2 | Phase 8 table reports **means** (-8.9M jobs, base 2030); Observatory reports **medians** (-6.9M). Distribution is left-skewed | Medium (looks like a contradiction) | Explained in Phase 15 report; recommendation: switch the Phase 13 headline metric to the median in the next vintage |
| A3 | Per-scenario 'with new tasks' column used a shortcut factor 0.45 = 1 - E[rho] | Medium (undocumented constant) | **Fixed**: uses each scenario's own draws |
| A4 | Today page initially contained two statements not read from files | High (principle 1) | **Fixed**: every Today sentence is generated from saved outputs |
| A5 | `docs/DATA_PROVENANCE.md` / `ASSUMPTION_REGISTRY.md` not regenerated since Phase 8 | Medium | **Fixed**: regenerated; Phase 15 thresholds and draw count registered as class X |
| A6 | Phase 8 reports suspected stale after the NAICS 61/62 intensity fix | Checked | Re-ran `part_economy`: identical output -> not stale for the economy table |
| A7 | Possible double counting of BLS's own AI assumptions (BLS path x (1 - HCTM hours saved)) | Medium | Open; disclosed in Model Card, Phase 10-12 logs, Observatory provenance ('combination unvalidated'). Fix needs BLS's occupation-level AI adjustments, if BLS publishes them, to back them out |
| A8 | Hours saved convert one-for-one to jobs in occupation/skill/recommendation layers | Medium | Bounded: Observatory shows both mechanisms (no new tasks / 30-80% become new tasks) |
| A9 | 'Significantly more' occupations are 100% BLS-trend driven; no occupation-level channel for AI-created demand | Medium (scientific gap) | Kept as negative finding; dashboard shows a 'main driver' column. Fix: map sector output gains from the macro model back to occupations via staffing matrices |
| A10 | 2035 daily life not modelled (Phase 6 time-use stops at 2030) | Low | Narrative says so; extend Phase 6 to 2035 later |
| A11 | Geography not applied anywhere | Low | Needs state OEWS (optional download list) |
| A12 | Phase 9b reads `new_work_threshold` from summary.json | Checked | Key exists and is written by `emerging/phase9.py`; OK |
| A13 | Skill-ranking weight sensitivity | Checked | Phase 14: top-10 overlap 0.67 (p10 0.30) - moderate; dashboard shows components, not only the composite |

## Principle check
No fabricated data found in Phases 9-15 outputs; all parameters registered with a class; backtests use as-of data
only; every new model compared with baselines; failed components (emergence, skill momentum) are kept and labelled
in the app. Macro simulations are labelled 'conditional simulation (not a prediction)' everywhere they appear.

## Recommended next fixes (in order)
1. Occupation-level AI demand channel (A9) - biggest gap in 'jobs that will grow because of AI'.
2. Back out BLS AI adjustments (A7).
3. Extend time-use to 2035 (A10). 4. Trigger the continuous workflow on a schedule. 5. State-level OEWS for geography.
