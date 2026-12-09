# Phase 10: emerging industry and business opportunity engine

Generated from saved outputs in `reports/phase10/`. Tags: [data] observed, [L] official projection, [model] HCTM
conditional simulation, [assumption]. New industry formation is modeled independently of job destruction: demand
comes from AI investment, price and income effects in the multi-sector SFC model (Phase 8.3), household needs
(Phase 9b) and BLS projections - never as a share of displaced jobs.

## 1. HCTM AI delta by sector, 2030 (real output vs no-AI run) [model]

3 scenarios x 2 mechanisms (demand-only; reinstatement rho ~ U(0.3, 0.8), H) x 20 draws.

| | ai_delta_median_pct | ai_delta_p10_pct | ai_delta_p90_pct | share_draws_positive | slow_demand_only | fast_reinstatement |
|---|---|---|---|---|---|---|
| Agriculture | 2.05 | 0.07 | 6.62 | 0.91 | 0.03 | 6.46 |
| Mining | 1.89 | 0.22 | 5.54 | 0.95 | 0.19 | 5.48 |
| Utilities | 0.53 | -0.55 | 2.29 | 0.72 | -0.36 | 2.41 |
| Construction | 3.04 | 0.63 | 8.25 | 1.00 | 0.61 | 8.35 |
| Manufacturing | 2.49 | 0.33 | 7.40 | 0.96 | 0.28 | 7.25 |
| Wholesale | 1.07 | 0.07 | 3.13 | 0.93 | 0.02 | 3.15 |
| Retail | 0.61 | -0.34 | 2.15 | 0.79 | -0.29 | 2.34 |
| Transportation | 1.14 | 0.04 | 3.18 | 0.91 | 0.00 | 3.21 |
| Information | 2.19 | 0.35 | 6.70 | 0.97 | 0.29 | 6.33 |
| Finance | 0.92 | -0.04 | 2.77 | 0.86 | -0.03 | 2.59 |
| Real estate | -0.09 | -1.25 | 1.23 | 0.43 | -0.87 | 1.44 |
| Professional services | 1.66 | 0.29 | 4.73 | 0.97 | 0.28 | 4.70 |
| Management | 1.33 | 0.08 | 3.77 | 0.93 | 0.05 | 3.78 |
| Admin and support | 1.16 | 0.06 | 3.07 | 0.93 | 0.04 | 3.10 |
| Education | 1.19 | 0.18 | 2.86 | 0.96 | 0.19 | 2.51 |
| Health and social assistance | 1.04 | 0.03 | 2.62 | 0.90 | 0.06 | 2.46 |
| Arts and recreation | 0.77 | -0.21 | 2.45 | 0.82 | -0.20 | 2.51 |
| Accommodation and food | 0.74 | -0.25 | 2.44 | 0.79 | -0.23 | 2.41 |
| Other services | 0.94 | -0.08 | 2.70 | 0.87 | -0.06 | 2.54 |
| Government | 0.33 | 0.04 | 0.83 | 0.95 | 0.03 | 0.77 |

Every sector except real estate grows in most draws: AI lowers prices, raising real demand, and AI investment
pulls construction, manufacturing and information. Utilities, retail and food services turn negative in the slow,
demand-only cases. These are output effects; the jobs effect is negative in most sectors (Phase 8).

## 2. Scarcity and bottlenecks [data]/[L]/[model]

Pressure = required real growth (BLS 2025-35 + HCTM AI delta) / supply capacity (90th-percentile rolling 10-year
real output CAGR of the supplying industries, 1997-2025). Labor: BLS 2025-35 projected employment growth / OEWS
2019-25 realized growth.

| | required_cagr | capacity_cagr_p90 | pressure |
|---|---|---|---|
| ('energy', 'BLS + HCTM AI median') | 2.99 | 2.01 | 1.48 |
| ('energy', 'BLS + HCTM AI p90') | 3.35 | 2.01 | 1.66 |
| ('infrastructure', 'BLS + HCTM AI median') | 1.78 | 2.88 | 0.62 |
| ('infrastructure', 'BLS + HCTM AI p90') | 2.79 | 2.88 | 0.97 |
| ('compute (intelligence supply)', 'BLS + HCTM AI median') | 3.55 | 8.60 | 0.41 |
| ('compute (intelligence supply)', 'BLS + HCTM AI p90') | 4.45 | 8.60 | 0.52 |
| ('physical/care labor: construction and extraction', 'BLS 2025-35') | 0.50 | 0.61 | 0.82 |
| ('physical/care labor: installation, maintenance and repair', 'BLS 2025-35') | 0.53 | 1.06 | 0.50 |
| ('physical/care labor: healthcare support', 'BLS 2025-35') | 1.26 | 3.25 | 0.39 |
| ('physical/care labor: healthcare practitioners', 'BLS 2025-35') | 0.77 | 2.07 | 0.37 |
| ('physical/care labor: transportation and material moving', 'BLS 2025-35') | 0.42 | 1.45 | 0.29 |

- Attention: real output of content and recreation industries grew 4.7% a year
  (2003-24) while leisure hours changed -0.04% a year: 2.66x more real
  content per leisure hour. Attention is the fixed factor. [data]
- Distribution / customer access: business applications per existing establishment went from
  0.373 to 0.730 (2005-2023, 1.96x): more entrants competing for
  the same customers. [data]
- Intelligence: abundant (METR 50% task horizon doubling every 3.4 months since 2024 (reports/step3); cost per successful task is not yet a validated trend (reports/phase2)).
- Trust, land, regulation: **unvalidated** (no data in the repository); sources listed in `bottlenecks_other.json`.

Reading: electric power is the clear bottleneck - BLS already projects it to grow faster than its best decades since
1997, and the AI delta adds more (pressure 1.48-1.66). Construction stays within its record unless the AI
delta is at its high end; compute grows fast but well within its own record. Healthcare support and trades labor are projected to
grow, but slower than in 2019-25, so labor pressure there is below 1 on this measure - the projection, not the
measure, may be the weak link.

## 3. Opportunity explorer: attractiveness vs profitability profile [data]/[L]/[model]

168 market industries. Attractiveness = equal-weight percentile ranks of size, BLS growth, long-run growth
1997-2025, HCTM AI delta and robustness (descriptive, not a probability). Profitability is shown separately through sector proxies and is
**not** forecast. Profiles: {'less attractive, higher-margin': 49, 'attractive, higher-margin, lower-churn': 36, 'less attractive, lower-margin': 35, 'attractive, mixed profitability': 25, 'attractive but crowded': 23}.

Top 15 by attractiveness:

| | sector | output_2025_bn | bls_growth_pct | ai_delta_median_pct | share_draws_positive | margin_proxy | churn | attractiveness | profile |
|---|---|---|---|---|---|---|---|---|---|
| Software publishers | 51 | 581.80 | 4.03 | 2.19 | 0.97 | 37.00 | 22.65 | 0.88 | attractive, mixed profitability |
| Computing infrastructure providers, data processing, web hosting, and related services | 51 | 459.40 | 4.23 | 2.19 | 0.97 | 37.00 | 22.65 | 0.87 | attractive, mixed profitability |
| Computer systems design and related services | 54 | 778.20 | 3.40 | 1.66 | 0.97 | 20.00 | 23.67 | 0.86 | attractive, mixed profitability |
| Miscellaneous information services (5131, 516, 519) | 51 | 848.90 | 2.52 | 2.19 | 0.97 | 37.00 | 22.65 | 0.84 | attractive, mixed profitability |
| Telecommunications | 51 | 727.60 | 2.86 | 2.19 | 0.97 | 37.00 | 22.65 | 0.83 | attractive, mixed profitability |
| Management, scientific, and technical consulting services | 54 | 526.10 | 2.84 | 1.66 | 0.97 | 20.00 | 23.67 | 0.82 | attractive, mixed profitability |
| Scientific research and development services | 54 | 505.30 | 3.12 | 1.66 | 0.97 | 20.00 | 23.67 | 0.82 | attractive, mixed profitability |
| Advertising, public relations, and related services | 54 | 230.10 | 2.67 | 1.66 | 0.97 | 20.00 | 23.67 | 0.77 | attractive, mixed profitability |
| Motion picture and video industries | 51 | 177.00 | 2.70 | 2.19 | 0.97 | 37.00 | 22.65 | 0.75 | attractive, mixed profitability |
| Semiconductor and other electronic component manufacturing | 31-33 | 139.30 | 2.51 | 2.49 | 0.96 | 19.00 | 14.06 | 0.75 | attractive, higher-margin, lower-churn |
| Pharmaceutical and medicine manufacturing | 31-33 | 349.50 | 2.98 | 2.49 | 0.96 | 19.00 | 14.06 | 0.73 | attractive, higher-margin, lower-churn |
| Architectural, engineering, and related services | 54 | 525.10 | 2.25 | 1.66 | 0.97 | 20.00 | 23.67 | 0.73 | attractive, mixed profitability |
| Construction | 23 | 2542.50 | 1.17 | 3.04 | 1.00 | 18.00 | 24.10 | 0.73 | attractive but crowded |
| Communications equipment manufacturing | 31-33 | 51.30 | 2.69 | 2.49 | 0.96 | 19.00 | 14.06 | 0.71 | attractive, higher-margin, lower-churn |
| Dairy product manufacturing | 31-33 | 171.10 | 2.60 | 2.49 | 0.96 | 19.00 | 14.06 | 0.71 | attractive, higher-margin, lower-churn |

Opportunity cards (no revenue or margin estimates): `reports/phase10/cards/` (12 industries).

### Complementary demand and household needs

Sectors pulled by AI even without the reinstatement hypothesis (base scenario, demand-only median > 0):
Construction (+2.8%), Manufacturing (+2.1%), Information (+1.9%), Agriculture (+1.6%), Mining (+1.5%), Professional services (+1.4%), Management (+0.9%), Wholesale (+0.8%), Admin and support (+0.8%), Transportation (+0.8%), Education (+0.5%).
These are complements: AI investment (data centers, equipment, software) and lower prices raise their real demand.
Household-need domains with growing 2030 demand (Phase 9b, median): eating (+13.1 $bn), leisure_media (+8.9 $bn), civic_social (+1.0 $bn).
Technology-enabled activity signals from Phase 9 (e.g. drone operations) are candidates, not markets: none yet has
independent employment or demand evidence (Phase 9b classifier).

Within a sector, industries share the sector's HCTM delta and profitability proxies, so rankings within a sector
are driven by size and growth.

## 4. Backtest of the growth signal (as of 2015 -> realized 2015-25) [data]

| | spearman | mae_pp | top_quintile_precision |
|---|---|---|---|
| momentum_2010_15 | 0.31 | 2.85 | 0.38 |
| momentum_2005_15 | 0.42 | 2.46 | 0.41 |
| long_run_1997_2015 | 0.50 | 2.17 | 0.35 |
| shrunk_2005_15 | 0.42 | 2.15 | 0.41 |
| baseline: all-industry mean 2005-15 | nan | 2.37 | 0.20 |

Best rank signal: long_run_1997_2015 (Spearman 0.50); lowest error: shrunk_2005_15 (2.15 pp). Past growth carries some information about which industries grow next, but errors are large relative to typical growth rates - the explorer's growth inputs are rankings, not forecasts.

## 5. Limitations

- Sector-level HCTM deltas are applied to all industries in a sector; BLS projections are industry-level.
- Profitability proxies are sector averages (GOS includes proprietors' income and capital consumption); no capital
  stock, customer acquisition, regulatory or firm-level data.
- Trust, land and regulation are unmeasured; bottleneck capacity is a historical analogy, not a supply model.
- BLS projections embed BLS's own AI assumptions; adding the HCTM delta may double count part of them.
- The backtest uses the 2025 data vintage (revised history), not real-time 2015 data.
