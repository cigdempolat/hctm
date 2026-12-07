"""Phase 8.8: robustness of the AI-exposure event study.

  placebo_year       pretend treatment happened earlier (reference 2020, sample 2019-2022): a real AI effect
                     cannot appear before ChatGPT, so non-zero "effects" signal confounding or noise
  alternative ctrls  2022 industry staffing shares (BEA-style sectors from OEWS) x year; 2019 wage level x year
  relative magnitude bounds (Rambachan and Roth 2023, "relative magnitudes" restriction): after the reference
                     year, the violation of parallel trends may change per year by up to M times the largest
                     year-to-year change seen before it. Identified set for b_k (k years after the reference):
                     [b_k - M x Dmax x k, b_k + M x Dmax x k], widened by the bootstrap 95% interval.
                     breakdown M = the smallest M whose set includes 0.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.causal import did


def pre_max_change(beta: pd.Series, ref: int = did.REF) -> float:
    pre = beta[[k for k in beta.index if k < ref]].copy()
    pre[ref] = 0.0
    pre = pre.sort_index()
    return float(np.max(np.abs(np.diff(pre.to_numpy())))) if len(pre) > 1 else 0.0


def relative_magnitude_bounds(beta: pd.Series, boot: pd.DataFrame, year: int, Ms=(0, 0.5, 1, 1.5, 2),
                              ref: int = did.REF) -> tuple[pd.DataFrame, float]:
    dmax = pre_max_change(beta, ref)
    k = year - ref
    lo_ci, hi_ci = boot[year].quantile(0.025), boot[year].quantile(0.975)
    rows = [{"M": M, "lower": lo_ci - M * dmax * k, "upper": hi_ci + M * dmax * k} for M in Ms]
    t = pd.DataFrame(rows)
    t["includes_zero"] = (t["lower"] <= 0) & (t["upper"] >= 0)
    if lo_ci <= 0 <= hi_ci:
        breakdown = 0.0
    else:
        gap = hi_ci if hi_ci < 0 else lo_ci
        breakdown = float(abs(gap) / (dmax * k)) if dmax > 0 else float("inf")
    return t, breakdown


def add_controls(df: pd.DataFrame, Z: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    cols = list(Z.columns)
    return df.merge(Z, left_on="soc", right_index=True, how="left").fillna({c: 0.0 for c in cols}), cols


def sector_shares(sector_table: pd.DataFrame, top: int = 8) -> pd.DataFrame:
    """Occupation x sector staffing shares (2022), largest `top` sectors (one omitted implicitly)."""
    p = sector_table.pivot_table(index="soc", columns="sector", values="employment", aggfunc="sum").fillna(0)
    sh = p.div(p.sum(axis=1), axis=0)
    keep = p.sum().sort_values(ascending=False).index[:top]
    return sh[keep].add_prefix("sec_")
