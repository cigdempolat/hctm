# Step 3: The four clocks — AI and robotics forecasting (v2)

All probabilities below are **conditional on a scenario**. Scenario weights are assumptions, so no
unconditional probability is reported (audit C3).

## Intelligence clock: one measurement suite (TH1.1)

Our reproduction of METR's public run data (23,235 runs) plus 1 same-suite published measurement(s) (Claude Mythos Preview (early)) gives a 50% horizon doubling every **3.4 months** since 2024 (90% CI 3.0–3.8). For comparison only: METR's combined TH1.1+TH2 estimate is 3.61 months (95% CI 2.08–4.94); it is not mixed into the projection.

Starting level (trend value at December 2026): **67 hours**, with 0.43 doublings of model-to-model scatter as its uncertainty. Scenarios then bend the trend (slow: doubling time grows 50–200% a year; base: roughly steady; fast: shrinks 10–40% a year).

Caution: TH1.1 becomes unreliable above about 16 hours (METR), so horizons beyond that are extrapolations of the metric.

![METR horizons](metr_horizons.png)

## Four clocks to 2035

![Four clocks](four_clocks.png)

### December 2030, by scenario

| Milestone task length (50% success) | slow | base | fast |
|---|---|---|---|
| work-day | 100% | 100% | 100% |
| work-week | 100% | 100% | 100% |
| work-month | 100% | 100% | 100% |
| work-year | 41% | 100% | 100% |

- Today's AI capability costs 519× less (80% range 57–6,717×, pooled over scenarios)
- 6.8M industrial robots in operation (6.3–7.3M)
- 79% of US adults 18–64 use gen AI (70–87%)
- 11% of US work hours are AI-assisted (8–14%)

## Milestones (base scenario)

![Milestones](milestones.png)

| Milestone                                  | Median year   | 80% range           | Chance by end-2030   |
|:-------------------------------------------|:--------------|:--------------------|:---------------------|
| AI agent: 1 work-week task (40h) at 50%    | 2026.9        | 2026.9 – 2026.9     | 100%                 |
| AI agent: 1 work-month task (167h) at 50%  | 2027.3        | 2027.2 – 2027.5     | 100%                 |
| AI agent: 1 work-year task (2,000h) at 50% | 2028.3        | 2028.2 – 2028.6     | 100%                 |
| AI cost of today's capability falls 100x   | 2029.4        | 2028.7 – 2032.0     | 84%                  |
| AI cost of today's capability falls 1000x  | 2031.8        | 2029.8 – after 2035 | 36%                  |
| Industrial robot stock reaches 7.5M        | 2032.0        | 2031.0 – 2034.0     | 3%                   |
| Humanoid robots: commercial inflection     | 2032.3        | 2030.4 – 2034.3     | 19%                  |
| 25% of US work hours AI-assisted           | after 2035    | 2034.8 – after 2035 | 0%                   |

Chance by end-2030, by scenario:

| milestone                                  | slow   | base   | fast   |
|:-------------------------------------------|:-------|:-------|:-------|
| 25% of US work hours AI-assisted           | 0%     | 0%     | 0%     |
| AI agent: 1 work-month task (167h) at 50%  | 100%   | 100%   | 100%   |
| AI agent: 1 work-week task (40h) at 50%    | 100%   | 100%   | 100%   |
| AI agent: 1 work-year task (2,000h) at 50% | 41%    | 100%   | 100%   |
| AI cost of today's capability falls 1000x  | 18%    | 36%    | 58%    |
| AI cost of today's capability falls 100x   | 69%    | 84%    | 93%    |
| Humanoid robots: commercial inflection     | 1%     | 19%    | 56%    |
| Industrial robot stock reaches 7.5M        | 0%     | 3%     | 15%    |

## The mismatch

In 88% of paths, 25% of US work hours are not AI-assisted by 2035 (censored). Where both milestones are reached, the gap between AI handling a work-week task and that level of use is 7.0 years (80% range 5.7–7.8).

## Data-driven alternative (Phase 2 ensemble, no scenario assumptions)

Five growth models weighted by rolling-origin skill (see `reports/phase2/report.md`). Unlike the scenario
paths above, this includes models in which growth saturates.

| End of | P(≥ work-week) | P(≥ work-month) | P(≥ work-year) |
|---|---|---|---|
| 2027 | 83% | 59% | 3% |
| 2028 | 86% | 68% | 47% |
| 2030 | 86% | 71% | 63% |

## Caveats

- METR's horizon measures mostly software and research tasks; it is not general intelligence.
- Parameter classes (observed, estimated, literature, assumption, scenario) are in `docs/parameter_registry.csv`.
- Societal curves are fitted to 9 quarters of survey data with a historical prior from Step 2.
- Monte Carlo draws: 20,000; effective posterior samples: breadth 356, depth 1,619.