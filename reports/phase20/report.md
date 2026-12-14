# Phase 20: business opportunity records

Records are falsifiable hypotheses built from the Phase 17 graph, OEWS, BDS, Phase 10 and Phase 16 outputs. They are listed with their evidence; no score, probability or ranking by attractiveness is produced (nothing here is validated well enough for that).

- Records: 103 (task_substitution: 74, household_time: 21, emerging_activity_signal: 8).
- Field status counts: {'unknown': 684, 'derived': 481, 'sourced': 148, 'hypothesis': 95, 'model_output': 74, 'assumption': 63}.
- Market size, revenue, profitability and customer-acquisition cost are `unknown` in every record (no source). `exposed_labor_comp_busd` is a labour-cost upper bound (jobs x wage x exposed task share), not a market size.
- Audit: passed (no invented market fields; every non-unknown field has a source).

## Largest labour-substitution records (by exposed labour cost)

| Industry | Occupation | Exposed labour cost, $B | Regulated flag |
|---|---|---|---|
| Health Care and Social Assistance | 29-1141 | 111.5 | flagged (derived) |
| Professional, Scientific, and Technical Services | 15-1252 | 91.3 | no flag; legal review |
| Retail Trade | 41-2031 | 49.7 | no flag; legal review |
| Information | 15-1252 | 45.4 | no flag; legal review |
| Wholesale Trade | 41-4012 | 40.3 | no flag; legal review |
| Professional, Scientific, and Technical Services | 23-1011 | 35.9 | flagged (derived) |
| Health Care and Social Assistance | 29-1229 | 30.6 | flagged (derived) |
| Educational Services | 25-2021 | 30.4 | flagged (derived) |
| Finance and Insurance | 41-3031 | 30.3 | no flag; legal review |
| Health Care and Social Assistance | 43-6013 | 28.8 | no flag; legal review |
| Retail Trade | 11-1021 | 28.2 | flagged (derived) |
| Professional, Scientific, and Technical Services | 11-1021 | 27.9 | flagged (derived) |

## Historical check of the growth layer (Census BDS, sector level)

Expanding-window origins 1992-2018 (27), 5-year-ahead employment CAGR by NAICS sector. Features use only data up to the origin; models are fit only on origins whose target window had closed.

| Model | MAE, pp | Mean Spearman | MAE gain vs mean, pp [95% CI] | MAE gain vs momentum, pp [95% CI] |
|---|---|---|---|---|
| births + momentum (OLS) | 1.65 | 0.41 | 0.05 [-0.25, 0.30] | 0.34 [0.16, 0.56] |
| entry + momentum (OLS) | 1.64 | 0.43 | 0.06 [-0.25, 0.30] | 0.36 [0.15, 0.57] |
| expanding mean | 1.70 |  |  | 0.30 [-0.13, 0.79] |
| lagged growth (momentum) | 1.99 | 0.42 | -0.30 [-0.81, 0.15] |  |

Result: firm-entry and business-birth rates do **not** improve on the expanding mean (confidence intervals include zero); they only fix the damage that raw momentum does. The growth layer therefore stays the BLS/Phase 16 projection and no business-formation score is used.

## What cannot be validated

- Emergence of new markets: BDS has no product or market dimension and BFS applications are county totals without sector, so no historical test of 'new market discovery' is possible. Emerging-activity records are signals only and unvalidated.
- Task-substitution records are hypotheses about services; whether anyone would pay, at what price, is unknown.
- Regulatory flags come from O*NET work context and ESCO, not legal sources; legal review is required before acting.
