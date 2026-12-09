"""Technology adoption: accuracy against baselines and calibration on held-out technology families.

Leave-one-family-out conformal: for a forecast of family F made at origin o, the interval correction q is the 80%
finite-sample quantile of nonconformity scores max(lo - y, y - hi) of raw forecasts from *other* families whose
outcome year (origin + horizon) <= o - information available at the origin. Coverage on F tests whether
uncertainty learned on other families transfers to a new family."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import binomtest


def held_out_family(cf: pd.DataFrame, alpha: float = 0.2, min_cal: int = 10) -> pd.DataFrame:
    raw = cf[cf["method"] == "raw"].copy()
    raw["score"] = np.maximum(raw["lo"] - raw["actual"], raw["actual"] - raw["hi"])
    raw["resolved"] = raw["origin"] + raw["horizon"]
    rows = []
    for _, r in raw.iterrows():
        cal = raw[(raw["model"] == r["model"]) & (raw["horizon"] == r["horizon"]) & (raw["family"] != r["family"]) &
                  (raw["resolved"] <= r["origin"])]["score"].to_numpy()
        if len(cal) < min_cal:
            continue
        n = len(cal)
        q = np.quantile(cal, min(1.0, np.ceil((n + 1) * (1 - alpha)) / n), method="higher")
        lo, hi = r["lo"] - q, r["hi"] + q
        rows.append({"model": r["model"], "horizon": r["horizon"], "family": r["family"], "origin": r["origin"],
                     "covered_raw": r["lo"] <= r["actual"] <= r["hi"], "covered_lofo": lo <= r["actual"] <= hi,
                     "width_lofo": hi - lo, "abs_error": abs(r["point"] - r["actual"])})
    return pd.DataFrame(rows)


def summarize_lofo(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (m, fam), g in d.groupby(["model", "family"]):
        k, n = int(g["covered_lofo"].sum()), len(g)
        rows.append({"model": m, "held_out_family": fam, "n": n, "coverage_raw": g["covered_raw"].mean(), "coverage_lofo": k / n,
                     "p_value_vs_80": binomtest(k, n, 0.8).pvalue, "mae": g["abs_error"].mean()})
    return pd.DataFrame(rows)


def accuracy_vs_baselines(cf: pd.DataFrame) -> pd.DataFrame:
    raw = cf[cf["method"] == "raw"].copy()
    raw["ae"] = (raw["point"] - raw["actual"]).abs()
    key = ["technology", "origin", "horizon"]
    common = raw.groupby(key)["model"].nunique()
    common = common[common == raw["model"].nunique()].index
    r = raw.set_index(key).loc[common].reset_index()
    t = r.pivot_table(index=["family", "horizon"], columns="model", values="ae", aggfunc="mean")
    t["best"] = t.idxmin(axis=1)
    return t.reset_index()
