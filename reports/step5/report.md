# Step 5: Household and business simulation

10,000 simulated US households × 30 Monte Carlo runs × 3 scenarios × 5 policies, 2026–2035.
Each household has an occupation, wage and wealth matched to US data; each year AI (Step 4) and robots cut
the hours occupations need, firms lay off accordingly, savings flow to consumers (lower prices) and owners
(profits), displaced workers find new work at a pay cut, and scarce goods (housing, energy) get pricier.
Income changes are the AI effect only, against 2026 levels (no other economic growth).

## Real income change by 2030 (base scenario, median household in each group)

| Policy                 |   Lowest 20% |   Middle 20% |   Top 20% | Lose >5%   | Unemployed (AI)   |   Gini | Labor share   |
|:-----------------------|-------------:|-------------:|----------:|:-----------|:------------------|-------:|:--------------|
| Status quo             |         -0.4 |          0.6 |       1.2 | 6%         | 1.9%              |  0.499 | 51.8%         |
| AI dividend (UBI)      |          1.3 |          0.9 |       1.2 | 6%         | 1.9%              |  0.496 | 52.0%         |
| Shorter work week      |         -0.4 |          0.1 |       0.5 | 3%         | 0.9%              |  0.495 | 52.4%         |
| Citizen ownership fund |         -0.1 |          0.5 |       1   | 6%         | 1.9%              |  0.498 | 52.0%         |
| Retraining             |         -0.6 |          0.4 |       1   | 6%         | 1.4%              |  0.497 | 52.0%         |

## By 2035 (base scenario)

| Policy                 |   Lowest 20% |   Middle 20% |   Top 20% | Lose >5%   | Unemployed (AI)   |   Gini | Labor share   |
|:-----------------------|-------------:|-------------:|----------:|:-----------|:------------------|-------:|:--------------|
| Status quo             |         -0.7 |          1   |       2.2 | 11%        | 2.1%              |  0.504 | 51.2%         |
| AI dividend (UBI)      |          2.6 |          1.7 |       2.1 | 11%        | 2.1%              |  0.498 | 51.6%         |
| Shorter work week      |         -0.7 |          0.2 |       0.9 | 6%         | 1.0%              |  0.498 | 52.0%         |
| Citizen ownership fund |          0.4 |          1.1 |       1.9 | 11%        | 2.1%              |  0.501 | 51.6%         |
| Retraining             |         -0.9 |          0.8 |       2   | 9%         | 1.6%              |  0.501 | 51.5%         |

![Income by quintile](income_by_quintile.png)

## By 2035, fast scenario

| Policy                 |   Lowest 20% |   Middle 20% |   Top 20% | Lose >5%   | Unemployed (AI)   |   Gini | Labor share   |
|:-----------------------|-------------:|-------------:|----------:|:-----------|:------------------|-------:|:--------------|
| Status quo             |         -1.7 |          0.1 |       2.5 | 15%        | 4.1%              |  0.514 | 50.1%         |
| AI dividend (UBI)      |          2.7 |          1.8 |       2.4 | 15%        | 4.1%              |  0.504 | 50.7%         |
| Shorter work week      |         -1.6 |         -0.1 |       0.8 | 8%         | 2.0%              |  0.502 | 51.5%         |
| Citizen ownership fund |         -0.2 |          0.5 |       2.1 | 16%        | 4.1%              |  0.509 | 50.7%         |
| Retraining             |         -2   |         -0.2 |       2.1 | 13%        | 2.9%              |  0.508 | 50.7%         |

## Value migration (base scenario, 2035 vs 2026)

shelter +9.2%, food -8.5%, energy +10.1%, medical -3.0%, goods -8.5%, services -4.8%.

![Value migration](value_migration.png)

![Unemployment](unemployment.png)

Starting income Gini (wages + capital income): 0.490.

## Caveats

- Policies are stylized; financing beyond the taxes named, behavioral responses and politics are not modeled.
- Basket shifts by income group, scarcity factors and robot reach are assumptions (see `data/catalog/society_parameters.yaml`).
- No general economic growth, interest-rate or asset-price feedback; capital gains from AI profits flow as income.