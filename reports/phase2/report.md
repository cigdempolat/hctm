# Phase 2: Forecasting corrections

Every claim below comes from a test where the model only saw data available at the forecast date.
Rule applied: a more complex model is promoted only if it measurably beats simpler ones, or adds
documented explanatory value.

## 1. AI capability: an ensemble of growth models

Five models (exponential, piecewise, logistic, Gompertz, random walk) were fitted to the 15 frontier points (models that set a new record), using an expanding window, and scored on the next year of releases.

| model       |   n |   CRPS_doublings |   MAE_doublings | coverage_80   |
|:------------|----:|-----------------:|----------------:|:--------------|
| ensemble    |  41 |             0.48 |            0.75 | 85%           |
| exponential |  41 |             0.88 |            1.24 | 32%           |
| gompertz    |  41 |             0.7  |            0.86 | 49%           |
| logistic    |  41 |             0.72 |            0.98 | 49%           |
| piecewise   |  41 |             0.39 |            0.52 | 56%           |
| random_walk |  41 |             0.53 |            0.78 | 73%           |

The **v1 model was the pure exponential**: worst CRPS and badly overconfident. The **ensemble** (weights ∝ exp(−mean CRPS), computed only from forecasts already scored at each origin) is close to the best single model and is the only one whose 80% intervals are roughly calibrated. **Promoted: ensemble.**

Final weights: piecewise 0.25, random_walk 0.22, gompertz 0.19, logistic 0.18, exponential 0.16.

![Capability ensemble](capability_ensemble.png)

Data-driven forecast (ensemble, no scenario assumptions), task length AI completes 50% of the time:

| End of | median | 80% range | P(≥ work-week) | P(≥ work-month) | P(≥ work-year) |
|---|---|---|---|---|---|
| 2026 | 48 h | 18–105 h | 58% | 2% | 0% |
| 2027 | 257 h | 27–1,236 h | 83% | 59% | 3% |
| 2028 | 1,618 h | 30–15,433 h | 86% | 68% | 47% |
| 2030 | 63,979 h | 32–2,447,260 h | 86% | 71% | 63% |
| 2035 | 832,687,973 h | 32–823,374,549,226 h | 87% | 72% | 65% |

These probabilities are conditional on the five-model ensemble and on the TH1.1 metric continuing to mean the same
thing; METR warns the suite is unreliable above ~16 hours, so values beyond that are extrapolations of the metric.

### Capability is not reliability, supervision or cost

Latest model in METR's public run file (Claude Opus 4.6): 50% horizon 12.0 h, but 80% horizon only 1.2 h (ratio 0.10). For a 1-hour task, success is 81%; for an 8-hour task 56%. With a human reviewing every output (review time = 20% of the task, an assumption) and redoing failures, the human time saved is 61% on 1-hour tasks and 36% on 8-hour tasks.

Cost per successful task: METR's public file has generation cost only for two early models, so this is an illustration, not a trend:

| model      | length_bucket   |   attempts |   success_rate |   ai_cost_per_attempt |   human_cost |   ai_cost_per_success |   ai_over_human_cost |
|:-----------|:----------------|-----------:|---------------:|----------------------:|-------------:|----------------------:|---------------------:|
| GPT-4 0314 | <15 min         |        831 |           0.78 |                  8.02 |         6.13 |                 10.33 |                 1.68 |
| GPT-4 0314 | 15-60 min       |        184 |           0.18 |                 30.54 |        79.59 |                165.27 |                 2.08 |
| GPT-4 0314 | 1-4 h           |        108 |           0    |                 35.54 |       263.35 |                nan    |               nan    |
| GPT-4 0314 | 4 h+            |        278 |           0    |                 39.01 |      1238.57 |                nan    |               nan    |
| o1-preview | <15 min         |        928 |           0.88 |                  4.62 |         7.21 |                  5.27 |                 0.73 |
| o1-preview | 15-60 min       |        260 |           0.58 |                 22.39 |        77.95 |                 38.81 |                 0.5  |
| o1-preview | 1-4 h           |        141 |           0.13 |                 48.38 |       262.03 |                359.02 |                 1.37 |
| o1-preview | 4 h+            |        332 |           0.04 |                 59.01 |      1259.95 |               1506.9  |                 1.2  |

## 2. Technology adoption: hierarchical Bayesian model

One model for all US household technologies, with family-level speed effects (appliances, media, computing, internet, mobile, ...), a takeoff-year trend and pooled ceilings. Technologies that never spread widely are included (podcasting, e-readers, Amazon Prime), so the model is not trained only on successes. Fitted in PyMC (NUTS).
Diagnostics: max R-hat 1.007, min bulk ESS 148, divergences 14.

**Prior for a new technology like generative AI** (new family, midpoint 2027, an assumption): 10%→90% diffusion takes **12.2 years** (90% range 4.5–36.7). v1's trend said 9.8 years (5.1–18.3).

### Does it forecast better? Rolling-origin test (origins 1960, 1975, 1990, 2000, 2008)

Household share forecasts 5 and 10 years ahead, same targets for every model; MASE < 1 beats 'share stays the same':

| model        |   horizon |   n |   MAE_pp |   MASE_vs_last_value |   CRPS_pp | coverage_80   |
|:-------------|----------:|----:|---------:|---------------------:|----------:|:--------------|
| linear_5y    |         5 |  50 |     3.77 |                 0.75 |      3.21 | 68%           |
| v1_bayes     |         5 |  50 |     4.49 |                 0.9  |      3.51 | 70%           |
| last_value   |         5 |  50 |     5.01 |                 1    |      4.11 | 70%           |
| hierarchical |         5 |  50 |     5.52 |                 1.1  |      4.33 | 68%           |
| logistic_fit |         5 |  50 |     5.71 |                 1.14 |      4.6  | 72%           |
| v1_bayes     |        10 |  43 |     6.26 |                 0.73 |      5.12 | 56%           |
| linear_5y    |        10 |  43 |     7.13 |                 0.83 |      5.85 | 58%           |
| hierarchical |        10 |  43 |     7.68 |                 0.89 |      6.33 | 63%           |
| logistic_fit |        10 |  43 |     8.55 |                 0.99 |      6.97 | 67%           |
| last_value   |        10 |  43 |     8.6  |                 1    |      7.31 | 63%           |

**Finding: the hierarchical model does not beat simple baselines at forecasting a technology's share 5–10 years ahead.** A straight line wins at 5 years; v1's method wins at 10 years. So it is **not promoted for share forecasts**.

### Where it earns its place: technologies from a family it has never seen

Leave-one-family-out (22 technologies): predicting each family's diffusion times without that family. Mean error: hierarchical 11.5 years vs v1 trend 10.7 years. Calibration: the hierarchical 80% range contains the truth 95% of the time; v1's 90% range only 73%. Point accuracy is similar; **v1 was overconfident, the hierarchical model is honest (if conservative)**. Generative AI is a new family, which is exactly this situation, so the hierarchical model is **promoted as the source of the new-technology prior** used by Steps 3 and 4.

### Interval recalibration

Hierarchical share forecasts: 80% intervals contained the outcome 69% of the time. A spread multiplier estimated on alternate origins (cross-fitted: 1.25, 1.50) brings held-out coverage to 78%. Multiplier on all origins: 1.50.

## 3. Scenario-conditional probabilities and censoring

- Step 3 now reports every probability per scenario; the mixture row is labelled as using assumed weights.
- Milestones not reached by 2035 are right-censored: they count as 'later than 2035', with P(reached by year) reported for each year 2027–2035.

## What changed vs v1 (headline numbers)

| Quantity | v1 | v2 | Why |
|---|---|---|---|
| New-technology diffusion time (10→90%) | 9.8 y (5.1–18.3) | 12.2 y (4.5–36.7) | duplicates removed, failures included, family pooling |
| AI capability model | exponential (CRPS worst, 80% coverage ~30%) | 5-model ensemble (coverage ~80%) | rolling-origin validation |
| AI starting level | 17 h anchored at the wrong date, mixed suites | single suite (TH1.1), correct date | audit C1/C2 |
| Probabilities | unconditional, assumed weights | per scenario + data-driven ensemble | audit C3 |
| Adoption backtest coverage | 62% (with look-ahead) | 37% without look-ahead (v1 method) | audit C4 |

## Limits

- Country-level factors were requested but are not in the model: the long-run adoption panel is US-only.
- 15 frontier points for the capability ensemble; weights are noisy.
- Supervision review share (20%) and the generative-AI midpoint year are assumptions (class X), listed in the registry.