# Phase 15 implementation plan - Future Observatory

| Brief item | Page in `app/observatory.py` | Source |
|---|---|---|
| 1 Civilization transition dashboard | Outlook 2030-2035 (+ Today) | phase15 macro/sector outlook (msfc, 3 scenarios x 2 mechanisms) |
| 2 Future of work | Future of work | phase15 occupation_outlook (BLS path x (1 - hours saved)) |
| 3 Emerging occupations | Future of work > New kinds of work | phase9 candidates (failed backtest, warned) |
| 4 Emerging industries / business | Emerging industries | phase10 opportunity explorer + cards |
| 5 Future skill intelligence | Skills | phase15 skills_2030/2035 (Phase 11 metrics at each horizon) |
| 6 Personalized career navigator | Your direction | Phase 12 engine (live) |
| 7 Life in 2030 and 2035 | A day in 2030 / 2035 | `observatory.narrative` from saved outputs, tagged |
| 8 Interactive scenario simulator | Scenario simulator | live msfc run, 2025-2035 bands |
| 9 Research evidence and methodology | Evidence & methodology | Phase 14 scorecard, model card, registries |
| 10 Historical forecast revisions | Forecast revisions | Phase 13 vintages, revisions, drift; prospective registry |
| Extra (owner request) | Resources: abundance vs limits | Phase 6/9b/10 outputs |

Every forecast block calls `provenance()` -> data cutoff, scenario, mechanism, uncertainty, validation status
(`observatory/provenance.py`, statuses copied from the Phase 14 scorecard).
