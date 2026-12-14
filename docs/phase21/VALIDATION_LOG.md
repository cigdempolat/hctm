# Phase 21 validation log

| Check | Result | Status |
|---|---|---|
| Feasibility vs observed moves (CPS network, 441 Census occupations, leave-one-family-out) | logistic (similarity, group, wage change, destination size, job-zone gap): AUC 0.80, p@10 0.85; similarity only 0.67 / 0.65; same group 0.67 / 0.66; destination size 0.75 / 0.74; wage proximity 0.56 / 0.40. AUC gain vs similarity 0.136 [0.131, 0.141]; vs size 0.050 [0.047, 0.054] | promoted as feasibility feature |
| Similarity as hard filter | no longer used; it is one feature | design change |
| Outcomes after moves (wage/employment) | no panel data in the repository | **not evaluated** |
| Declining-occupation rule | 0 violations across 6 example profiles; threshold -2% (set after seeing a -7% secretary example; reasoning, not tuned) | pass |
| Learning plans | from ESCO requirements and prerequisite links; no durations; O*NET level gaps not converted to time | pass |
| Emerging specialties | not offered (no Phase 18 model promoted) | by design |
| Entrepreneurship | outcomes unknown; Phase 20 records matched by skill overlap | unvalidated |
| Scenario regret | computed on a user-weighted rank utility; preference aggregation, not a forecast | documented |

Limitations: feasibility at Census level (small SOCs inherit their bucket); destination size dominates the model; ESCO prerequisite direction is the official 'related skill is essential/optional for the original skill' interpretation; geography not applied.
