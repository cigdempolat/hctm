"""Difference-in-differences / event study: did more AI-exposed occupations change employment after ChatGPT?

Model (occupation o, year t, weights = 2022 employment):
    log y_ot = a_o + g_{group(o),t} + sum_{k != 2022} b_k (x_o x 1[t = k]) + e_ot
  a_o           occupation fixed effect (level differences)
  g_{group,t}   SOC major group x year effects (sector-wide shocks such as COVID or rates hit whole groups)
  x_o           AI exposure, standardized (mean 0, sd 1 across occupations, employment-weighted)
  b_k           effect of one sd more exposure in year k relative to 2022 (the last pre-ChatGPT May survey)
Identification assumes exposed and less-exposed occupations in the same major group would have kept parallel
trends; b_2019..b_2021 test that (pre-trends). Uncertainty: occupation-cluster bootstrap. Inference also via a
permutation test (exposure shuffled within major groups).
Data caveats: OEWS May 2021-2025 national totals are rebuilt from industry files; SOC codes are kept only if present
in all years (balanced panel); OEWS is not designed as a panel, year-to-year noise is large for small occupations.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

REF = 2022


def panel(emp_by_year: dict[int, pd.Series], exposure: pd.Series, min_emp: float = 1000, outcome: str = "log_emp",
          wage_by_year: dict[int, pd.Series] | None = None) -> pd.DataFrame:
    e = pd.concat(emp_by_year, axis=1)
    e = e[(e > min_emp).all(axis=1)]
    keep = e.index.intersection(exposure.dropna().index)
    e = e.loc[keep]
    long = e.stack().rename("emp").reset_index()
    long.columns = ["soc", "year", "emp"]
    if wage_by_year is not None:
        w = pd.concat(wage_by_year, axis=1).loc[keep].stack().rename("wage").reset_index()
        w.columns = ["soc", "year", "wage"]
        long = long.merge(w, on=["soc", "year"], how="left")
    long["y"] = np.log(long["emp"]) if outcome == "log_emp" else np.log(long["wage"])
    w0 = e[REF]
    x = exposure.loc[keep]
    mu = np.average(x, weights=w0)
    sd = np.sqrt(np.average((x - mu) ** 2, weights=w0))
    long["x"] = long["soc"].map((x - mu) / sd)
    long["w"] = long["soc"].map(w0)
    long["group"] = long["soc"].str[:2]
    return long.dropna(subset=["y"])


def _demean(df: pd.DataFrame, cols: list[str], w: np.ndarray, iters: int = 50) -> np.ndarray:
    """Weighted within-transformation for two-way fixed effects (occupation, group x year) by alternating projections."""
    M = df[cols].to_numpy(float).copy()
    codes = [pd.factorize(df["soc"])[0], pd.factorize(df["group"] + "_" + df["year"].astype(str))[0]]
    wsum = [np.bincount(g, weights=w) for g in codes]
    for _ in range(iters):
        prev = M.copy()
        for g, ws in zip(codes, wsum):
            for j in range(M.shape[1]):
                M[:, j] -= (np.bincount(g, weights=M[:, j] * w, minlength=len(ws)) / ws)[g]
        if np.max(np.abs(M - prev)) < 1e-10:
            break
    return M


def event_study(df: pd.DataFrame, trend: bool = False, group_year: bool = True, controls: list[str] | None = None,
                ref: int = REF) -> pd.Series:
    """trend=True adds an exposure-specific linear trend x_o (t - ref) and drops the first year (needed for
    identification): the b_k then measure breaks from each exposure level's own pre-ref trend line.
    group_year=False uses plain year effects instead of major-group x year effects.
    controls: occupation-level, time-invariant columns of df (e.g. 2022 industry staffing shares, wage level),
    each interacted with year dummies (Phase 8.8 alternative controls). ref: reference year (placebo tests)."""
    years = sorted(y for y in df["year"].unique() if y != ref)
    if trend:
        years = years[1:]
    d = df.copy()
    if not group_year:
        d["group"] = "all"
    cols = []
    if trend:
        d["trend"] = d["x"] * (d["year"] - ref)
        cols.append("trend")
    ctrl = []
    for z in controls or []:
        for k in years:
            d[f"c_{z}_{k}"] = d[z] * (d["year"] == k)
            ctrl.append(f"c_{z}_{k}")
    cols = ctrl + cols
    for k in years:
        d[f"b{k}"] = d["x"] * (d["year"] == k)
        cols.append(f"b{k}")
    w = d["w"].to_numpy(float)
    M = _demean(d, ["y"] + cols, w)
    y, X = M[:, 0], M[:, 1:]
    sw = np.sqrt(w)
    beta = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0][len(ctrl):]
    return pd.Series(beta[1:] if trend else beta, index=years)


def bootstrap(df: pd.DataFrame, n: int = 200, seed: int = 0, **kw) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    socs = df["soc"].unique()
    groups = {s: g for s, g in df.groupby("soc")}
    out = []
    for b in range(n):
        pick = rng.choice(socs, len(socs))
        parts = []
        for i, s in enumerate(pick):
            g = groups[s].copy()
            g["soc"] = f"{s}_{i}"
            parts.append(g)
        out.append(event_study(pd.concat(parts, ignore_index=True), **kw))
    return pd.DataFrame(out)


def permutation(df: pd.DataFrame, n: int = 200, seed: int = 1, **kw) -> pd.DataFrame:
    """Shuffle exposure across occupations within major groups; returns the null distribution of b_k."""
    rng = np.random.default_rng(seed)
    occ = df.drop_duplicates("soc")[["soc", "group", "x"]]
    out = []
    for _ in range(n):
        sh = occ.copy()
        sh["x"] = sh.groupby("group")["x"].transform(lambda v: rng.permutation(v.to_numpy()))
        out.append(event_study(df.drop(columns="x").merge(sh[["soc", "x"]], on="soc"), **kw))
    return pd.DataFrame(out)


def summarize(beta: pd.Series, boot: pd.DataFrame, perm: pd.DataFrame | None = None) -> pd.DataFrame:
    t = pd.DataFrame({"beta": beta, "se": boot.std(), "ci_low": boot.quantile(0.025), "ci_high": boot.quantile(0.975)})
    if perm is not None:
        t["perm_p"] = [(np.abs(perm[k]) >= abs(beta[k])).mean() for k in beta.index]
    return t


def pretrend_test(beta: pd.Series, boot: pd.DataFrame, ref: int = REF) -> dict:
    """Wald test that all pre-reference coefficients are zero, using the bootstrap covariance."""
    pre = [k for k in beta.index if k < ref]
    if not pre:
        return {"years": [], "wald": float("nan"), "df": 0, "p": float("nan")}
    b = beta[pre].to_numpy()
    V = np.atleast_2d(np.cov(boot[pre].to_numpy().T))
    stat = float(b @ np.linalg.pinv(V) @ b)
    from scipy.stats import chi2
    return {"years": pre, "wald": stat, "df": len(pre), "p": float(1 - chi2.cdf(stat, len(pre)))}
