# Phase 12 implementation plan: personalized recommendation engine

| Brief item | Implementation | Status |
|---|---|---|
| Profiles: employees, students, entrepreneurs, institutions, policymakers | `recommend/engine.Profile`, examples in `reports/phase12/examples/` | done |
| Multi-objective optimization, Pareto-efficient pathways | `engine.pareto`, `engine.recommend` (demand, wage ratio, fit, skill gap, education gap) + 4 labelled pathways | done |
| Demand, income, fit, transition cost, learning time, geography, uncertainty, robustness | HCTM scenario draws + BLS; OEWS wages; Nesta similarity / RIASEC; O*NET gaps; education gap [X]; geography accepted but not applied (no state data) | done except geography |
| Transitions, transferable skills, gaps, 90-day and 1-year plans, alternatives, business opportunities, risk explanations | `run.report_employee` and siblings | done |
| LLM only for extraction/explanation | no LLM in scoring; explanations templated from numbers | done |
| No invented salaries, costs, job availability | OEWS medians only; costs and openings not estimated | done |
| Privacy / data minimization | profile holds no identifiers, nothing stored; test checks fields | done |
| Reuse established methods | Nesta combined similarity and viable/desirable/safe rules; validated on del Rio-Chanona mobility network | done |

Command: `python -m hctm phase12`; one profile: `python -m hctm recommend --occupation 43-6014`
(students: `--kind student --interests IS --education-years 0`).
