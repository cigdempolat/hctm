# Phase 4: Stock-flow consistent economy

Fixes audit C5: every flow has a payer and a receiver; stocks change only through flows. Identities are checked every year in every simulation (largest error: 8.5e-10 of GDP).

## Calibration (BEA 2025 Use table, OEWS 2025)

GDP $30.9T; compensation 50.9%, operating surplus 42.2%, production taxes 6.8%; consumption 67.6%, investment 18.0%, government 17.4%, net exports -3.0%.

Wage-bill share by worker pay fifth (OEWS): 10%, 13%, 16%, 23%, 38%. Equity ownership (assumption from Fed wealth shares): 10%, 11%, 14%, 18%, 47%.

No-AI run: government spending is solved so that employment follows the BLS 2025–35 projection; every AI run keeps that same real spending path, so the differences are caused by AI.

## Economy in 2030 (status quo policy, vs no-AI)

| Scenario | Real GDP | Jobs | Unemployment (80% range) | Labor share | Price level | Gov. debt / GDP |
|---|---|---|---|---|---|---|
| slow | +0.5% | -1.2% | 5.3% (3.9–7.0) | 50.2% | -1.4% | 130% |
| base | +0.2% | -3.1% | 7.2% (5.4–9.1) | 49.4% | -1.6% | 132% |
| fast | -0.1% | -5.5% | 9.4% (7.3–12.1) | 48.3% | -1.9% | 133% |

No-AI unemployment rate: 4.2%.

![Macro paths](macro_paths.png)

## Policies (base scenario, 2030): real disposable income vs no-AI, by worker pay fifth

| Policy | Q1 | Q2 | Q3 | Q4 | Q5 | Unemployment | Debt / GDP | Fund owns |
|---|---|---|---|---|---|---|---|---|
| status_quo | +1.0% | +0.4% | +0.2% | -0.4% | -0.2% | 7.2% | 132% | 0.0% |
| ubi | +2.7% | +2.1% | +1.7% | +0.9% | +0.5% | 6.3% | 129% | 0.0% |
| citizen_fund | +0.7% | +0.1% | -0.3% | -0.9% | -1.1% | 7.5% | 133% | 0.7% |
| retraining | +1.0% | +0.4% | +0.2% | -0.4% | -0.2% | 7.0% | 131% | 0.0% |
| shorter_week | +1.3% | +0.9% | +0.7% | +0.2% | +0.2% | 5.3% | 130% | 0.0% |

Policies are funded inside the model: UBI and retraining by a levy on profits above the 2025 profit share, paid to the government; the citizen fund receives the levy, buys shares from households at market value, and pays out only the dividends and interest it actually earns (v1's 5% return from nowhere is gone).

## v1 vs v2

- v1 Step 5 had money leaks (retraining tax with no spending, fund returns with no source, profits paid by fixed 2026 wealth). v2 closes all accounts and tests that they balance.
- v2 adds feedback v1 lacked: lower wages and job losses cut spending, which cuts output and jobs further; lower prices raise real incomes; deficits build debt.
- The old Step 5 model (after Phase 1 fixes; base, status quo, 2030) gave real income -0.4% for the bottom fifth and +1.2% for the top (income fifths, not pay fifths). Phase 4 reverses the sign: lower prices and fixed social transfers protect the bottom, while the top loses from weaker demand and a lower stock-market income share once output feedback is included.
- v1 results are kept in `reports/v1_baseline/step5` for comparison.

## Limits

- Households are grouped by worker pay fifth; non-working households (retirees) are not modeled separately.
- Equity ownership, consumption propensities, tax rates, interest rate and starting debt levels are assumptions (`sfc.Calib`, class X). Consumption is scaled to match BEA 2025 spending.
- One aggregate output good; sector detail stays in Phase 3. No monetary policy reaction (interest rate fixed).
- Net exports are a fixed share of GDP.
- Prices are in 2025 dollars with no general inflation, so debt/GDP rises in every run (including no-AI); read debt as a difference between runs, not a level forecast.