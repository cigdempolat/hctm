# Phase 25 validation log (Observatory V4)

| Check | Result | Status |
|---|---|---|
| Ten decision pages render at 2030 and 2035 | AppTest, 20 page-horizon combinations, no exceptions | pass |
| Decision summary on every page that has an insight | what changed, why, who benefits, who is vulnerable, opportunities, feasible actions, assumptions; text comes only from Phase 23 insight records (every number traced) | pass |
| No composite score shown as a probability | banned phrases absent on all pages; V3 narrative lines that give percent chances for a person are hidden | pass |
| Unvalidated content labelled | emerging occupations, opportunity records (market size unknown), macro and occupation outlooks carry status and warnings | pass |
| Recommendations status lowered | provenance now `partial`: feasibility validated; regret ranking and outcomes after a move are not | changed |
| Career navigator | example profiles by default; own-profile mode runs the Phase 21 engine live (about 10 s) | works |

## Limits
- The live simulator stays in the V3 app (`app/observatory.py`); V4 links to it.
- Career navigator in own-profile mode needs the raw data on the machine.
- No visual or usability testing with real users has been done; tests check that pages render and state their limits.
- Decision summaries for scenario comparison show the bottleneck insight; aggregate numbers are in the tables beneath.
