"""Phase 8.9: historical selection bias in technology diffusion.

v1/v2 diffusion speeds were estimated from technologies that succeeded. Here every household technology series is
classified and timed, with censoring and a competing outcome:
  start (t0)   first year the share reaches 10% (linear interpolation; many series begin at 10%); series whose first observation is
               above 15% are left-truncated and cannot be timed (listed, excluded from timing)
  event        share reaches 50%: time T = year(50%) - t0
  competing    "stalled below 50%": the share peaked below 50% and was >= 5 points below its peak at the last
               observation, or it stayed within 3 points of its peak for the last 10+ years
  censored     still below 50% and still rising at the last observation: T > last year - t0
Estimators (all from this file's data only):
  Kaplan-Meier for reaching 50% (competing outcomes treated as censored, i.e. "if it had continued")
  Aalen-Johansen cumulative incidence (competing outcome removes the technology from the at-risk set for good)
  Weibull time-to-event fitted by maximum likelihood with right-censoring
  naive median: event times only (what a survivors-only analysis would report)
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize

START, EVENT, TRUNC = 10.0, 50.0, 15.0


def _cross(years: np.ndarray, vals: np.ndarray, level: float) -> float | None:
    for i in range(1, len(vals)):
        if vals[i - 1] < level <= vals[i]:
            return float(years[i - 1] + (level - vals[i - 1]) / (vals[i] - vals[i - 1]) * (years[i] - years[i - 1]))
    return None


def classify(adoption: pd.DataFrame, value_col: str, tech_map: dict) -> pd.DataFrame:
    rows = []
    for tech, g in adoption.sort_values("Year").groupby("Entity"):
        meta = tech_map.get(tech) or {}
        if meta.get("scope") != "household":
            continue
        g = g.dropna(subset=[value_col])
        y, v = g["Year"].to_numpy(float), g[value_col].to_numpy(float)
        if len(v) < 3:
            continue
        row = {"technology": tech, "family": meta.get("group"), "first_year": y[0], "last_year": y[-1],
               "first_share": v[0], "peak_share": v.max(), "last_share": v[-1]}
        if v[0] > TRUNC:
            row.update(status="left_truncated", t0=np.nan, time=np.nan)
            rows.append(row)
            continue
        t0 = y[0] if v[0] >= START else _cross(y, v, START)
        if t0 is None:
            row.update(status="never_reached_start", t0=np.nan, time=np.nan)
            rows.append(row)
            continue
        t50 = _cross(y, v, EVENT) if v.max() >= EVENT else None
        if t50 is not None:
            row.update(status="reached", t0=t0, time=t50 - t0)
        else:
            peak_year = y[v.argmax()]
            declined = v[-1] <= v.max() - 5
            flat = (y[-1] - peak_year >= 10) or (y[-1] - y[v >= v.max() - 3].min() >= 10)
            row.update(status="stalled_below_50" if (declined or flat) else "censored", t0=t0,
                       time=(peak_year if declined else y[-1]) - t0)
        rows.append(row)
    return pd.DataFrame(rows)


def kaplan_meier(time: np.ndarray, event: np.ndarray) -> pd.DataFrame:
    """event 1 = reached; 0 = censored. Returns S(t) and F(t) = 1 - S(t) at event times."""
    order = np.argsort(time)
    t, e = time[order], event[order]
    at_risk, S, out = len(t), 1.0, []
    for tt in np.unique(t):
        d = int(((t == tt) & (e == 1)).sum())
        c = int((t == tt).sum())
        if d:
            S *= 1 - d / at_risk
            out.append({"t": tt, "S": S, "F": 1 - S, "at_risk": at_risk})
        at_risk -= c
    return pd.DataFrame(out)


def cumulative_incidence(time: np.ndarray, cause: np.ndarray) -> pd.DataFrame:
    """Aalen-Johansen. cause: 1 reached, 2 stalled (competing), 0 censored."""
    order = np.argsort(time)
    t, c = time[order], cause[order]
    at_risk, S, F1, F2, out = len(t), 1.0, 0.0, 0.0, []
    for tt in np.unique(t):
        here = t == tt
        d1, d2 = int((here & (c == 1)).sum()), int((here & (c == 2)).sum())
        if d1 or d2:
            F1 += S * d1 / at_risk
            F2 += S * d2 / at_risk
            S *= 1 - (d1 + d2) / at_risk
            out.append({"t": tt, "cif_reached": F1, "cif_stalled": F2, "at_risk": at_risk})
        at_risk -= int(here.sum())
    return pd.DataFrame(out)


def weibull_fit(time: np.ndarray, event: np.ndarray) -> dict:
    """Right-censored Weibull MLE: S(t) = exp(-(t/lam)^k). Returns k, lam, median."""
    t = np.maximum(time, 0.25)

    def nll(p):
        k, lam = np.exp(p)
        z = (t / lam) ** k
        return -np.sum(event * (np.log(k / lam) + (k - 1) * np.log(t / lam)) - z)
    r = minimize(nll, x0=np.log([2.0, np.median(t)]), method="Nelder-Mead", options={"xatol": 1e-8, "fatol": 1e-10, "maxiter": 5000})
    k, lam = np.exp(r.x)
    return {"k": float(k), "lam": float(lam), "median": float(lam * np.log(2) ** (1 / k)), "converged": bool(r.success)}


def weibull_aft(time: np.ndarray, event: np.ndarray, x: np.ndarray) -> dict:
    """Weibull accelerated failure time with right-censoring: log lam = a + b x (x = start year - 1950, decades)."""
    t = np.maximum(time, 0.25)

    def nll(p):
        k = np.exp(p[0])
        lam = np.exp(p[1] + p[2] * x)
        z = (t / lam) ** k
        return -np.sum(event * (np.log(k / lam) + (k - 1) * np.log(t / lam)) - z)
    r = minimize(nll, x0=[np.log(1.5), np.log(np.median(t)), 0.0], method="Nelder-Mead",
                 options={"xatol": 1e-9, "fatol": 1e-11, "maxiter": 20000})
    k, a, b = np.exp(r.x[0]), r.x[1], r.x[2]
    return {"k": float(k), "a": float(a), "b_per_decade": float(b), "converged": bool(r.success),
            "median_at": lambda x0: float(np.exp(a + b * x0) * np.log(2) ** (1 / k))}


def naive_trend(time: np.ndarray, x: np.ndarray) -> dict:
    """Survivors-only regression of log time on start decade (what an analysis without censoring reports)."""
    b, a = np.polyfit(x, np.log(time), 1)
    return {"a": float(a), "b_per_decade": float(b), "median_at": lambda x0: float(np.exp(a + b * x0))}


def analyse(adoption: pd.DataFrame, value_col: str, tech_map: dict) -> dict:
    cl = classify(adoption, value_col, tech_map)
    timed = cl[cl["status"].isin(["reached", "censored", "stalled_below_50"])].copy()
    ev = (timed["status"] == "reached").astype(int).to_numpy()
    cause = timed["status"].map({"reached": 1, "stalled_below_50": 2, "censored": 0}).to_numpy()
    km = kaplan_meier(timed["time"].to_numpy(), ev)
    cif = cumulative_incidence(timed["time"].to_numpy(), cause)
    wb = weibull_fit(timed["time"].to_numpy(), ev)
    naive = float(timed.loc[timed["status"] == "reached", "time"].median())
    km_med = float(km.loc[km["S"] <= 0.5, "t"].min()) if (km["S"] <= 0.5).any() else float("nan")
    x = ((timed["t0"] - 1950) / 10).to_numpy()
    aft = weibull_aft(timed["time"].to_numpy(), ev, x)
    nv = naive_trend(timed.loc[ev == 1, "time"].to_numpy(), x[ev == 1])
    x27 = (2027 - 1950) / 10
    trend = {"censoring_aware_median_2027": aft["median_at"](x27), "survivors_only_median_2027": nv["median_at"](x27),
             "aft_b_per_decade": aft["b_per_decade"], "naive_b_per_decade": nv["b_per_decade"], "aft_converged": aft["converged"]}
    return {"classified": cl, "km": km, "cif": cif, "weibull": wb, "naive_median_years": naive, "trend": trend,
            "km_median_years": km_med, "share_never_reach_50": float(1 - cif["cif_reached"].iloc[-1]) if len(cif) else float("nan"),
            "counts": cl["status"].value_counts().to_dict()}
