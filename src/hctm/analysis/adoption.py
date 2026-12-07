"""Technology adoption curves.

For each technology we fit a logistic curve  share(t) = K / (1 + exp(-r (t - t0)))
and derive:
  * diffusion_years  = time from 10% to 90% of its ceiling K  (= ln(81) / r)
  * t10              = year it reached 10% of K (the "takeoff")
  * year_50          = first year the observed data crosses 50% of households (interpolated)

Then we ask whether newer technologies spread faster: regress log(diffusion_years) on t10.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

LN81 = math.log(81.0)
LN9 = math.log(9.0)


def logistic(t, K, r, t0):
    return K / (1.0 + np.exp(-r * (t - t0)))


@dataclass
class Fit:
    technology: str
    K: float
    r: float
    t0: float
    r2: float
    n: int
    first_year: int
    last_year: int

    @property
    def diffusion_years(self) -> float:
        return LN81 / self.r

    @property
    def t10(self) -> float:
        return self.t0 - LN9 / self.r

    @property
    def t90(self) -> float:
        return self.t0 + LN9 / self.r


def fit_logistic(years: np.ndarray, share: np.ndarray, technology: str = "") -> Fit | None:
    """Fit a logistic curve. Returns None if the series doesn't show a usable S-curve."""
    years = np.asarray(years, dtype=float)
    share = np.asarray(share, dtype=float)
    ok = ~np.isnan(share)
    years, share = years[ok], share[ok]
    if len(years) < 6 or share.max() - share.min() < 30:
        return None
    k0 = min(100.0, max(share.max() * 1.05, 1.0))
    mid = years[np.argmin(np.abs(share - share.max() / 2))]
    p0 = [k0, 0.2, mid]
    lo = [share.max() * 0.95, 0.005, years.min() - 60]
    hi = [100.0, 3.0, years.max() + 60]
    if lo[0] >= hi[0]:
        lo[0] = hi[0] - 1e-6
    try:
        params, _ = curve_fit(logistic, years, share, p0=p0, bounds=(lo, hi), maxfev=20000)
    except (RuntimeError, ValueError):
        return None
    pred = logistic(years, *params)
    ss_res = float(np.sum((share - pred) ** 2))
    ss_tot = float(np.sum((share - share.mean()) ** 2)) or 1e-9
    K, r, t0 = (float(x) for x in params)
    return Fit(technology, K, r, t0, 1 - ss_res / ss_tot, len(years), int(years.min()), int(years.max()))


def crossing_year(years, share, level: float = 50.0) -> float | None:
    """First year the series reaches `level`, linearly interpolated. None if it never does
    or already starts above it (crossing not observed)."""
    s = pd.Series(np.asarray(share, dtype=float), index=np.asarray(years, dtype=float)).dropna().sort_index()
    if s.empty or s.iloc[0] >= level:
        return None
    above = s[s >= level]
    if above.empty:
        return None
    y1 = above.index[0]
    prev = s[s.index < y1]
    y0, v0, v1 = prev.index[-1], prev.iloc[-1], s.loc[y1]
    return float(y0 + (level - v0) * (y1 - y0) / (v1 - v0))


def fit_all(df: pd.DataFrame, tech_map: dict, value_col: str) -> pd.DataFrame:
    """One row per technology with fit parameters and derived timings."""
    rows = []
    for tech, g in df.groupby("Entity"):
        meta = tech_map.get(tech, {}) or {}
        if meta.get("scope") in ("exclude", "duplicate"):
            continue
        g = g.sort_values("Year")
        f = fit_logistic(g["Year"].values, g[value_col].values, tech)
        rows.append({
            "technology": tech,
            "group": meta.get("group"),
            "revolution": meta.get("revolution"),
            "scope": meta.get("scope", "unknown"),
            "n_obs": len(g),
            "first_year": int(g["Year"].min()),
            "last_year": int(g["Year"].max()),
            "max_share": float(g[value_col].max()),
            "year_50": crossing_year(g["Year"].values, g[value_col].values, 50.0),
            "fitted": f is not None,
            "K": f.K if f else None,
            "r": f.r if f else None,
            "t0": f.t0 if f else None,
            "t10": f.t10 if f else None,
            "t90": f.t90 if f else None,
            "diffusion_years": f.diffusion_years if f else None,
            "r2": f.r2 if f else None,
        })
    return pd.DataFrame(rows)


def reliable(fits: pd.DataFrame, min_r2: float = 0.9) -> pd.DataFrame:
    """Fits good enough for cross-technology comparison: household scope, good fit,
    and the takeoff (t10) inside or near the observed window so it isn't pure extrapolation."""
    f = fits[fits["fitted"] & (fits["scope"] == "household") & (fits["r2"] >= min_r2)].copy()
    f = f[(f["t10"] >= f["first_year"] - 10) & (f["diffusion_years"] < 150)]
    return f


def speed_trend(fits: pd.DataFrame, n_boot: int = 2000, seed: int = 0, predict_t10: float = 2023.0) -> dict:
    """Regress log(diffusion_years) on takeoff year t10, with bootstrap CIs.

    Returns slope per decade (as % change in diffusion time), and a predicted diffusion time
    for a technology taking off in `predict_t10` (e.g. generative AI) with a 90% interval
    that includes residual scatter.
    """
    x = fits["t10"].to_numpy(float)
    y = np.log(fits["diffusion_years"].to_numpy(float))
    if len(x) < 4:
        raise ValueError("need at least 4 technologies")
    rng = np.random.default_rng(seed)
    b1, b0 = np.polyfit(x, y, 1)
    resid = y - (b0 + b1 * x)
    slopes, preds = [], []
    for _ in range(n_boot):
        idx = rng.integers(0, len(x), len(x))
        if np.ptp(x[idx]) == 0:
            continue
        s1, s0 = np.polyfit(x[idx], y[idx], 1)
        slopes.append(s1)
        preds.append(s0 + s1 * predict_t10 + rng.choice(resid))
    slopes = np.array(slopes)
    preds = np.exp(np.array(preds))
    pct_per_decade = lambda s: (math.exp(10 * s) - 1) * 100  # noqa: E731
    return {
        "n": len(x),
        "slope_log_per_year": float(b1),
        "pct_change_per_decade": pct_per_decade(b1),
        "pct_change_per_decade_ci90": [pct_per_decade(np.quantile(slopes, 0.05)), pct_per_decade(np.quantile(slopes, 0.95))],
        "predict_t10": predict_t10,
        "predicted_diffusion_years": float(math.exp(b0 + b1 * predict_t10)),
        "predicted_diffusion_years_pi90": [float(np.quantile(preds, 0.05)), float(np.quantile(preds, 0.95))],
        "r2": float(1 - np.sum(resid ** 2) / np.sum((y - y.mean()) ** 2)),
    }


def aligned_panel(df: pd.DataFrame, fits: pd.DataFrame, value_col: str) -> pd.DataFrame:
    """Observed adoption with years re-based so 0 = the year each technology hit 50% of households."""
    ref = fits.dropna(subset=["year_50"]).set_index("technology")["year_50"]
    ref = ref[fits.set_index("technology").loc[ref.index, "scope"] == "household"]
    d = df[df["Entity"].isin(ref.index)].copy()
    d["years_from_50"] = d["Year"] - d["Entity"].map(ref)
    return d.rename(columns={"Entity": "technology", value_col: "share"})[["technology", "Year", "years_from_50", "share"]]
