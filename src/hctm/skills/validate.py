"""Historical validation of skill demand, wage premia and technology signals (no leakage for forecasts).

A  skill-intensity forecast: as of 2015 (O*NET 20.1 profiles, OEWS 2012/2015 employment) predict the 2015->2025
   change in employment-weighted mean importance (composition only; profiles held at 2015). 2025 employment (SOC
   2018) is mapped to SOC 2010 codes with the BLS crosswalk, split equally where a code maps to several (X).
   Forecasts: no change; momentum (2012-15 change x 10/3); half momentum. Metrics: Spearman, MAE.
B  wage-premium stability: employment-weighted correlation of importance with log wage, 2015 (20.1, OEWS 2015)
   vs 2025 (31.0, OEWS 2025); and whether 2015 high-premium elements gained intensity by 2025.
C  O*NET revisions: within-occupation change in importance 20.1 -> 31.0 for occupations whose SOC code exists in
   both taxonomies.
D  hot technologies: technologies flagged 'hot' in O*NET 25.1 (2020; from job postings) vs not - share still
   listed in 31.0 and change in the number of occupations listing them.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from hctm.skills.metrics import wcorr, weights


def map_2025_to_2010(emp25: pd.Series, cw: pd.DataFrame) -> pd.Series:
    rows = []
    for new, g in cw.groupby("new_code"):
        if new in emp25.index:
            olds = g["old_code"].unique()
            for o in olds:
                rows.append((o, emp25[new] / len(olds)))
    return pd.DataFrame(rows, columns=["soc", "emp"]).groupby("soc")["emp"].sum()


def intensity(W: pd.DataFrame, emp: pd.Series) -> pd.Series:
    s = W.index.intersection(emp.index)
    e = emp.loc[s]
    return (W.loc[s].T @ e) / e.sum()


def skill_forecast(IM15: pd.DataFrame, e12: pd.Series, e15: pd.Series, e25_2010: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame]:
    W = weights(IM15).fillna(0)
    common = W.index.intersection(e12.index).intersection(e15.index).intersection(e25_2010.index)
    i12, i15, i25 = intensity(W, e12[common]), intensity(W, e15[common]), intensity(W, e25_2010[common])
    real = i25 - i15
    f = pd.DataFrame({"none": 0.0 * real, "momentum": (i15 - i12) * 10 / 3, "half_momentum": (i15 - i12) * 5 / 3, "realized": real})
    rows = []
    for k in ("none", "momentum", "half_momentum"):
        rows.append({"forecast": k, "spearman": np.nan if k == "none" else spearmanr(f[k], real).correlation,
                     "mae_x1000": 1000 * (f[k] - real).abs().mean(), "n_occupations": len(common)})
    return pd.DataFrame(rows), f


def premium(IM: pd.DataFrame, wage: pd.Series, emp: pd.Series) -> pd.Series:
    s = IM.index.intersection(wage.dropna().index).intersection(emp.index)
    W, lw, e = weights(IM.loc[s]).fillna(0), np.log(wage[s].to_numpy()), emp[s].to_numpy()
    return pd.Series({k: wcorr(W[k].to_numpy(), lw, e) for k in W.columns})


def revisions(IM15: pd.DataFrame, IM31: pd.DataFrame) -> pd.Series:
    s = IM15.index.intersection(IM31.index)
    return (IM31.loc[s] - IM15.loc[s]).mean().sort_values()


def hot_tech(t25: pd.DataFrame, t31: pd.DataFrame) -> pd.DataFrame:
    a = t25.groupby("example").agg(n25=("soc", "nunique"), hot=("hot", "any"))
    b = t31.groupby("example")["soc"].nunique().rename("n31")
    d = a.join(b).fillna({"n31": 0})
    d["still_listed"] = d["n31"] > 0
    d["log_growth"] = np.log((d["n31"] + 1) / (d["n25"] + 1))
    g = d.groupby("hot").agg(n=("n25", "size"), still_listed=("still_listed", "mean"), median_log_growth=("log_growth", "median"),
                             mean_log_growth=("log_growth", "mean"))
    return g
