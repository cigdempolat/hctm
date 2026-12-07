"""Productivity J-curve test.

Brynjolfsson, Rock and Syverson argue that general-purpose technologies (GPTs) first depress
or flatten measured productivity growth while firms invest in reorganizing, and only later
lift it. We check the US record: average annual growth of labor productivity and TFP in
windows before and after each GPT reached 50% of households.

This is a descriptive event study, not causal: wars, the Great Depression and oil shocks
overlap these windows. Treat it as a sanity check of the pattern.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

WINDOWS = [(-10, 0, "10 yrs before"), (0, 10, "first 10 yrs after"), (10, 20, "10–20 yrs after")]


def growth_series(df: pd.DataFrame, entity: str, col: str) -> pd.Series:
    s = df[df["Entity"] == entity].set_index("Year")[col].dropna().sort_index()
    return (np.log(s).diff() * 100).dropna()  # % per year


def window_means(growth: pd.Series, event_year: float, windows=WINDOWS) -> list[dict]:
    out = []
    for a, b, label in windows:
        lo, hi = event_year + a, event_year + b
        w = growth[(growth.index >= lo) & (growth.index < hi)]
        out.append({"window": label, "from": int(round(lo)), "to": int(round(hi)) - 1,
                    "years_covered": int(len(w)), "avg_growth_pct": float(w.mean()) if len(w) else None})
    return out


def jcurve_table(prod: pd.DataFrame, events: dict[str, float], entity: str = "United States") -> pd.DataFrame:
    """events: {gpt name: year it hit 50%}. Returns long table of window averages."""
    cols = {
        "Labor productivity": next(c for c in prod.columns if c.startswith("Labor productivity")),
        "TFP": next(c for c in prod.columns if c.startswith("Total Factor Productivity")),
    }
    rows = []
    for metric, col in cols.items():
        g = growth_series(prod, entity, col)
        for gpt, yr in events.items():
            for w in window_means(g, yr):
                rows.append({"gpt": gpt, "year_50": round(yr, 1), "metric": metric} | w)
    return pd.DataFrame(rows)
