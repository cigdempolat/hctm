"""Phase 8.2: reference (no-AI) scenarios for the labor model, and baseline uncertainty.

What the published BLS 2025-35 projection already contains (sources in data/catalog/counterfactuals.yaml):
  - technology, including AI, treated like past technologies: productivity "in line with historical patterns";
  - occupation-specific adjustments only where research gives clear expectations, applied conservatively; the
    February 2025 Monthly Labor Review case studies name AI-related reductions for claims adjusters, auto damage
    appraisers, credit analysts, paralegals and lawyers (adjustment sizes not published);
  - full employment in the target year (employment ~ labor force minus frictional unemployment).
So R1 is not a "no-AI" world: it embeds historical-rate technology change and some AI judgments.

References (same total employment path as BLS unless stated, so they differ only in occupational structure):
  R1 bls_published      BLS 2025-35 occupational growth, linear in time
  R2 bls_no_named_ai    R1, but the five occupations with documented AI reductions get the employment-weighted
                        growth of the rest of their SOC major group [X: size of BLS adjustment unknown]
  R3 fixed_structure    every occupation grows at the BLS total rate (2025 shares held)
  R4 trend_2019_2025    each occupation's 2019-25 log-linear trend in employment share, rescaled to the BLS total
  R5 trend_2019_2022    as R4 but 2019-22 only (before ChatGPT; includes the pandemic years)
Baseline uncertainty = per-occupation range across R1-R5, and the AI effect is reported against each.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NAMED_AI_REDUCTIONS = ["13-1031", "13-1032", "13-2041", "23-2011", "23-1011"]
REFERENCES = ["bls_published", "bls_no_named_ai", "fixed_structure", "trend_2019_2025", "trend_2019_2022"]


def _paths(oews: pd.DataFrame, growth: pd.Series, years) -> pd.DataFrame:
    o = oews.set_index("soc").copy()
    o["growth_10y"] = growth.reindex(o.index)
    cols = {int(y): o["employment"] * (1 + o["growth_10y"] * (y - 2025) / 10) for y in years}
    return pd.concat([o[["occupation", "employment", "mean_wage", "growth_10y"]], pd.DataFrame(cols)], axis=1)


def bls_growth(ep: pd.DataFrame, oews: pd.DataFrame) -> tuple[pd.Series, float]:
    e = ep[ep["type"].eq("Line item")].set_index("soc")
    g = e["emp_proj_k"] / e["emp_base_k"] - 1
    tot = ep[ep["soc"] == "00-0000"].iloc[0]
    g_tot = float(tot["emp_proj_k"] / tot["emp_base_k"] - 1)
    return g.reindex(oews["soc"]).fillna(g_tot).set_axis(oews["soc"].to_numpy()), g_tot


def rescale_to_total(growth: pd.Series, emp: pd.Series, g_tot: float) -> pd.Series:
    """Shift growth rates additively so employment-weighted growth equals g_tot (keeps relative structure)."""
    cur = float(np.average(growth, weights=emp))
    return (growth + (g_tot - cur)).clip(lower=-0.95)


def share_trend_growth(emp_by_year: dict[int, pd.Series], socs, start: int, end: int, g_tot: float,
                       emp0: pd.Series) -> pd.Series:
    """10-year growth implied by extrapolating each occupation's log employment-share trend over [start, end]."""
    d = pd.concat({y: emp_by_year[y] for y in range(start, end + 1) if y in emp_by_year}, axis=1).reindex(socs)
    share = d / d.sum()
    ys = np.array(share.columns, float)
    slope = pd.Series(np.nan, index=socs)
    ok = share.notna().all(axis=1) & (share > 0).all(axis=1)
    X = ys - ys.mean()
    L = np.log(share[ok].to_numpy())
    slope[ok] = (L - L.mean(axis=1, keepdims=True)) @ X / (X @ X)
    slope = slope.fillna(0.0).clip(-0.15, 0.15)            # cap at +-15%/yr share drift [X]
    rel = np.exp(slope * 10)                               # share multiplier over 10 years
    g = (1 + g_tot) * rel / np.average(rel, weights=emp0.reindex(socs).fillna(0)) - 1
    return g


def build(oews: pd.DataFrame, ep: pd.DataFrame, emp_by_year: dict[int, pd.Series], years) -> dict[str, pd.DataFrame]:
    g1, g_tot = bls_growth(ep, oews)
    emp = oews.set_index("soc")["employment"]
    socs = emp.index
    major = pd.Series(socs.str[:2], index=socs)
    g2 = g1.copy()
    for soc in NAMED_AI_REDUCTIONS:
        if soc in g2.index:
            peers = major[(major == soc[:2]) & (~major.index.isin(NAMED_AI_REDUCTIONS))].index
            g2[soc] = float(np.average(g1[peers], weights=emp[peers])) if len(peers) and emp[peers].sum() > 0 else g_tot
    refs = {"bls_published": g1, "bls_no_named_ai": g2,
            "fixed_structure": pd.Series(g_tot, index=socs),
            "trend_2019_2025": share_trend_growth(emp_by_year, socs, 2019, 2025, g_tot, emp),
            "trend_2019_2022": share_trend_growth(emp_by_year, socs, 2019, 2022, g_tot, emp)}
    return {k: _paths(oews, v, years) for k, v in refs.items()}


def baseline_spread(refs: dict[str, pd.DataFrame], year: int) -> pd.DataFrame:
    """Per-occupation range of reference employment in `year`, as % of 2025 employment."""
    m = pd.DataFrame({k: (v[year] / v["employment"] - 1) * 100 for k, v in refs.items()})
    out = refs["bls_published"][["occupation", "employment"]].copy()
    out = out.join(m)
    out["range_pp"] = m.max(axis=1) - m.min(axis=1)
    return out
