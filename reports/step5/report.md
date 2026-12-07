# Step 5: Household and business simulation

10,000 simulated US households × 30 Monte Carlo runs × 3 scenarios × 5 policies, 2026–2035.
Each household has an occupation, wage and wealth matched to US data; each year AI (Step 4) and robots cut
the hours occupations need, firms lay off accordingly, savings flow to consumers (lower prices) and owners
(profits), displaced workers find new work at a pay cut, and scarce goods (housing, energy) get pricier.
Income changes are the AI effect only, against 2026 levels (no other economic growth).

## Real income change by 2030 (base scenario, median household in each group)

| Policy                 |   Lowest 20% |   Middle 20% |   Top 20% | Lose >5%   | Unemployed (AI)   |   Gini | Labor share   |
|:-----------------------|-------------:|-------------:|----------:|:-----------|:------------------|-------:|:--------------|
| Status quo             |         -0.6 |          0.6 |       1.4 | 8%         | 2.7%              |  0.502 | 51.3%         |
| AI dividend (UBI)      |          1.7 |          1   |       1.4 | 8%         | 2.7%              |  0.498 | 51.6%         |
| Shorter work week      |         -0.5 |          0.2 |       0.6 | 4%         | 1.4%              |  0.496 | 52.1%         |
| Citizen ownership fund |         -0.2 |          0.5 |       1.2 | 8%         | 2.7%              |  0.5   | 51.6%         |
| Retraining             |         -0.8 |          0.4 |       1.2 | 7%         | 2.0%              |  0.499 | 51.7%         |

## By 2035 (base scenario)

| Policy                 |   Lowest 20% |   Middle 20% |   Top 20% | Lose >5%   | Unemployed (AI)   |   Gini | Labor share   |
|:-----------------------|-------------:|-------------:|----------:|:-----------|:------------------|-------:|:--------------|
| Status quo             |         -1.2 |          0.6 |       2.5 | 14%        | 2.3%              |  0.509 | 50.6%         |
| AI dividend (UBI)      |          3.1 |          1.9 |       2.4 | 14%        | 2.3%              |  0.5   | 51.2%         |
| Shorter work week      |         -1   |          0.3 |       1.1 | 8%         | 1.2%              |  0.5   | 51.8%         |
| Citizen ownership fund |          0.2 |          0.9 |       2.1 | 14%        | 2.3%              |  0.504 | 51.2%         |
| Retraining             |         -1.4 |          0.4 |       2.2 | 12%        | 1.5%              |  0.505 | 51.1%         |

![Income by quintile](income_by_quintile.png)

## By 2035, fast scenario

| Policy                 |   Lowest 20% |   Middle 20% |   Top 20% | Lose >5%   | Unemployed (AI)   |   Gini | Labor share   |
|:-----------------------|-------------:|-------------:|----------:|:-----------|:------------------|-------:|:--------------|
| Status quo             |         -2.6 |         -0.8 |       3.2 | 21%        | 5.2%              |  0.523 | 48.8%         |
| AI dividend (UBI)      |          3.8 |          2.1 |       3   | 21%        | 5.2%              |  0.509 | 49.7%         |
| Shorter work week      |         -2.1 |         -0.1 |       1.4 | 12%        | 2.7%              |  0.508 | 50.9%         |
| Citizen ownership fund |         -0.6 |          0.3 |       2.4 | 22%        | 5.2%              |  0.516 | 49.7%         |
| Retraining             |         -3.1 |         -1.2 |       2.6 | 18%        | 2.9%              |  0.515 | 49.9%         |

## Value migration (base scenario, 2035 vs 2026)

shelter +12.4%, food -9.2%, energy +10.1%, medical -4.5%, goods -9.2%, services -7.2%.

![Value migration](value_migration.png)

![Unemployment](unemployment.png)

Starting income Gini (wages + capital income): 0.490.

## Caveats

- Policies are stylized; financing beyond the taxes named, behavioral responses and politics are not modeled.
- Basket shifts by income group, scarcity factors and robot reach are assumptions (see `data/catalog/society_parameters.yaml`).
- No general economic growth, interest-rate or asset-price feedback; capital gains from AI profits flow as income.