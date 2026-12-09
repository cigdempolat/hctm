"""Industry opportunity explorer: market attractiveness and business-profitability profile kept separate.

Attractiveness (descriptive rank composite, equal weights of percentile ranks; not a probability):
  size (2025 output), BLS projected real growth 2025-35 (L), long-run real growth 1997-2025 (O; the best growth
  signal in the Phase 10 backtest), HCTM AI delta 2030 (model, sector median), robustness (share of HCTM draws - 3 scenarios x 2 mechanisms - in which the sector grows).
Profitability / competition profile (sector-level proxies, no revenue or margin forecasts):
  margin proxy = gross operating surplus / gross output (BEA 2025), capital share of value added (capital-intensity
  proxy; no capital stock data), churn = establishment entry + exit rate (BDS 2019-23), net establishment growth,
  labor intensity = jobs per $M (EP 2025), price trend 2015-25 (EP).
Quadrants use medians across industries: attractiveness above/below median x margin proxy above/below median and
churn above/below median ('crowded' = high churn and below-median margin).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def table(ind: pd.DataFrame, deltas: pd.DataFrame, bds: pd.DataFrame, costs: pd.DataFrame) -> pd.DataFrame:
    t = ind[ind["sector"] != "99"].copy()
    t = t.join(deltas[["ai_delta_median_pct", "ai_delta_p10_pct", "ai_delta_p90_pct", "share_draws_positive"]], on="sector")
    t = t.join(bds[["estabs_entry_rate", "estabs_exit_rate", "churn", "estab_cagr"]], on="sector")
    t = t.join(costs, on="sector")
    pr = lambda s: s.rank(pct=True)
    t["attractiveness"] = (pr(np.log(t["output_2025_musd"])) + pr(t["bls_real_cagr_2025_35"]) +
                           pr(t["real_cagr_1997_2025"]) + pr(t["ai_delta_median_pct"]) + pr(t["share_draws_positive"])) / 5
    hi_a = t["attractiveness"] >= t["attractiveness"].median()
    hi_m = t["margin_proxy"] >= t["margin_proxy"].median()
    hi_c = t["churn"] >= t["churn"].median()
    t["profile"] = np.select([hi_a & hi_m & ~hi_c, hi_a & ~hi_m & hi_c, hi_a, ~hi_a & hi_m],
                             ["attractive, higher-margin, lower-churn", "attractive but crowded",
                              "attractive, mixed profitability", "less attractive, higher-margin"],
                             "less attractive, lower-margin")
    return t.sort_values("attractiveness", ascending=False)
