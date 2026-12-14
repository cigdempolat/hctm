# Phase 20 validation log

| Check | Result | Status |
|---|---|---|
| Field audit | 103 records; market size, revenue, profitability, CAC unknown in all; every non-unknown field has a source | pass |
| Records built | 74 labour-substitution, 21 household-time, 8 emerging-activity signals | hypotheses, unvalidated |
| Growth layer vs BDS (origins 1992-2018, 5-yr CAGR by sector) | births+momentum MAE 1.65 pp, entry+momentum 1.64, mean 1.70, momentum 1.99. Gain vs mean 0.05 / 0.06 pp, CI [-0.25, 0.30] | **not promoted** (no gain over mean) |
| Raw momentum | worse than the mean (MAE 1.99); business formation repairs it (CI of gain over momentum excludes 0) but only to mean level | recorded |
| New-market emergence | BDS has no product dimension; BFS is county totals only | **cannot be validated**; signals only |
| Leakage test | features unchanged when post-origin data are altered | pass |
| Market-size proxy | exposed labour cost is a labour-cost upper bound, labelled as such | not a market size |

Negative findings kept: business-formation signals add nothing to sector growth forecasts; records carry no score.
