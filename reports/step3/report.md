# Step 3: The four clocks — AI and robotics forecasting

## Intelligence clock: reproducing METR's time horizons

From METR's public run-level data (Time Horizon 1.1, 23,235 runs, 20 models), the 50% time horizon doubles every **3.4 months** for models since 2024 (90% CI 3.1–3.8); 4.0 months across all models since GPT-4. METR's own November 2026 estimate on its harder combined suite is 3.61 months (95% CI 2.08–4.94), so our reproduction agrees.

The projection starts from METR's latest measured frontier level (Claude Mythos (early evaluation): about 17 hours at 50% success) and uses METR's published doubling time for that suite, with each scenario bending the trend (slow: doubling time grows 50–200% a year; base: roughly steady; fast: shrinks 10–40% a year).

![METR horizons](metr_horizons.png)

## Four clocks to 2035

![Four clocks](four_clocks.png)

### What December 2030 looks like (median, 80% range)

- AI agents (50% success) handle tasks of: a work-day with 100% chance, a work-week with 100% chance, a work-month with 95% chance, a work-year with 76% chance. Pure trend extrapolation gives absurd hour counts by 2030, so we report chances of crossing human-scale milestones instead; METR's task suites also top out around 200 hours.
- Today's AI capability costs **517× less** (58–6,813×)
- **6.8M** industrial robots in operation (6.3–7.4M)
- **80%** of US adults 18–64 use gen AI (71–87%)
- **12%** of US work hours are AI-assisted (8–16%)

## Milestones

![Milestones](milestones.png)

| Milestone                                  | Median year   | 80% range           | Chance by end-2030   |
|:-------------------------------------------|:--------------|:--------------------|:---------------------|
| AI agent: 1 work-week task (40h) at 50%    | 2027.3        | 2027.1 – 2027.6     | 100%                 |
| AI agent: 1 work-month task (167h) at 50%  | 2028.0        | 2027.7 – 2029.0     | 95%                  |
| AI agent: 1 work-year task (2,000h) at 50% | 2029.2        | 2028.4 – after 2035 | 76%                  |
| AI cost of today's capability falls 100x   | 2029.4        | 2028.7 – 2032.4     | 83%                  |
| AI cost of today's capability falls 1000x  | 2031.8        | 2029.8 – after 2035 | 37%                  |
| Industrial robot stock reaches 7.5M        | 2032.0        | 2031.0 – 2035.0     | 5%                   |
| Humanoid robots: commercial inflection     | 2032.3        | 2030.0 – 2034.7     | 24%                  |
| 25% of US work hours AI-assisted           | after 2035    | 2033.7 – after 2035 | 0%                   |

Chance by end-2030, by scenario:

| milestone                                  | slow   | base   | fast   |
|:-------------------------------------------|:-------|:-------|:-------|
| 25% of US work hours AI-assisted           | 0%     | 0%     | 0%     |
| AI agent: 1 work-month task (167h) at 50%  | 79%    | 100%   | 100%   |
| AI agent: 1 work-week task (40h) at 50%    | 100%   | 100%   | 100%   |
| AI agent: 1 work-year task (2,000h) at 50% | 8%     | 99%    | 100%   |
| AI cost of today's capability falls 1000x  | 19%    | 35%    | 57%    |
| AI cost of today's capability falls 100x   | 70%    | 84%    | 93%    |
| Humanoid robots: commercial inflection     | 1%     | 19%    | 56%    |
| Industrial robot stock reaches 7.5M        | 0%     | 3%     | 16%    |

## The mismatch

Years between AI handling a work-week task and 25% of US work hours being AI-assisted: median **8.2 years** (80% range 6.3–8.4; where 25% isn't reached by 2035 the gap is counted to mid-2035, so these are lower bounds). That gap — capability far ahead of organizational use — is where the disruption and the opportunity sit.

## Caveats

- METR's horizon measures mostly software and research tasks; it is not general intelligence.
- The economic, physical and scenario ranges are priors from published estimates (see `data/catalog/clock_parameters.yaml`).
- Societal curves are fitted to 9 quarters of survey data with a historical prior from Step 2.
- Monte Carlo draws: 20,000; effective posterior samples: breadth 583, depth 623.