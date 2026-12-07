"""Rolling-origin and leave-one-family-out validation of adoption forecasts (Phase 2.2, 2.6; Phase 7 metrics).

At each origin year, every model sees only data up to that year and forecasts each technology's household
share 5 and 10 years ahead. Models compared:

  hierarchical   hierarchical Bayesian model (hier_adoption), refit at each origin
  v1_bayes       v1 method: per-technology logistic, prior from the speed trend of earlier technologies
  logistic_fit   per-technology least-squares logistic (no pooling), residual noise
  last_value     naive: share stays where it is (random walk)
  linear_5y      naive: straight line through the last 5 years, clipped to 0-100

Scores: MAE (percentage points), MASE (vs last_value), CRPS, 80% interval coverage.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.analysis import hier_adoption as H
from hctm.analysis.adoption import fit_all, fit_logistic, logistic, reliable, speed_trend
from hctm.forecast.clocks import _logistic, fit_adoption_posterior
from hctm.validation import metrics as M

ORIGINS = (1960, 1975, 1990, 2000, 2008)
HORIZONS = (5, 10)


def _targets(adoption, value_col, tech_map, origin):
    """(tech, target_year, actual) pairs: technologies with >=3 points by the origin and an observation
    near origin + h (within 1 year)."""
    rows = []
    for tech, g in adoption.groupby("Entity"):
        if (tech_map.get(tech) or {}).get("scope") != "household":
            continue
        past = g[g["Year"] <= origin]
        if len(past) < 3:
            continue
        for h in HORIZONS:
            fut = g[(g["Year"] - (origin + h)).abs() <= 1]
            if len(fut):
                r = fut.iloc[(fut["Year"] - (origin + h)).abs().argmin()]
                rows.append((tech, h, float(r["Year"]), float(r[value_col])))
    return rows


def _samples_v1(g, value_col, origin, earlier, years, n=1000, rng=None):
    rng = rng or np.random.default_rng(0)
    t, y = g["Year"].to_numpy(float), g[value_col].to_numpy(float)
    m = t <= origin
    tr = speed_trend(earlier, n_boot=200, predict_t10=origin - 5) if len(earlier) >= 4 else {
        "predicted_diffusion_years": 20.0, "predicted_diffusion_years_pi90": [8.0, 50.0]}
    post = fit_adoption_posterior(t[m], y[m], rng, 40_000, (max(y[m].max(), 30), 100), (origin - 40, origin + 40),
                                  tr["predicted_diffusion_years"], tr["predicted_diffusion_years_pi90"], 3.0)
    idx = rng.choice(len(post), n, p=post["w"].to_numpy())
    mu = _logistic(np.asarray(years)[None, :], post["K"].to_numpy()[idx, None], post["t50"].to_numpy()[idx, None],
                   post["D"].to_numpy()[idx, None])
    return np.clip(mu + rng.normal(0, 3.0, mu.shape), 0, 100)


def _samples_logistic(g, value_col, origin, years, n=1000, rng=None):
    rng = rng or np.random.default_rng(0)
    t, y = g["Year"].to_numpy(float), g[value_col].to_numpy(float)
    m = t <= origin
    f = fit_logistic(t[m], y[m]) if m.sum() >= 6 else None
    if f is None:
        return None
    resid = y[m] - logistic(t[m], f.K, f.r, f.t0)
    sd = max(float(np.std(resid)), 1.0)
    mu = logistic(np.asarray(years, float), f.K, f.r, f.t0)
    return np.clip(mu[None, :] + rng.normal(0, sd, (n, len(years))) * np.sqrt(1 + (np.asarray(years) - origin) / 5), 0, 100)


def _samples_naive(g, value_col, origin, years, kind, n=1000, rng=None):
    rng = rng or np.random.default_rng(0)
    p = g[g["Year"] <= origin].sort_values("Year")
    t, y = p["Year"].to_numpy(float), p[value_col].to_numpy(float)
    steps = np.diff(y) / np.maximum(np.diff(t), 1e-9)
    sd = max(float(np.std(steps)) if len(steps) > 1 else 2.0, 0.5)
    h = np.asarray(years, float) - t[-1]
    if kind == "last_value":
        mu = np.full(len(years), y[-1])
    else:
        k = t >= t[-1] - 5
        b = np.polyfit(t[k], y[k], 1) if k.sum() >= 2 else np.polyfit(t, y, 1)
        mu = np.polyval(b, np.asarray(years, float))
    return np.clip(mu[None, :] + rng.normal(0, 1, (n, len(years))) * sd * np.sqrt(np.maximum(h, 1))[None, :], 0, 100)


def rolling_origin(adoption, value_col, tech_map, origins=ORIGINS, hb_kwargs=None, seed=0):
    rng = np.random.default_rng(seed)
    hb_kwargs = hb_kwargs or {}
    rows, fits = [], {}
    for origin in origins:
        targets = _targets(adoption, value_col, tech_map, origin)
        if not targets:
            continue
        d = H.prepare(adoption, value_col, tech_map, max_year=origin)
        hb = H.fit(d, **hb_kwargs)
        fits[origin] = hb
        earlier = reliable(fit_all(adoption[adoption["Year"] <= origin], tech_map, value_col))
        earlier = earlier[(earlier["max_share"] >= 50) & (earlier["t10"] < origin - 5)]
        for tech, h, yr, actual in targets:
            g = adoption[adoption["Entity"] == tech].sort_values("Year")
            preds = {}
            if tech in hb["techs"]:
                preds["hierarchical"] = H.predict_share(hb, tech, [yr], n=1000, seed=int(rng.integers(1e9)))[:, 0]
            preds["v1_bayes"] = _samples_v1(g, value_col, origin, earlier[earlier["technology"] != tech], [yr], rng=rng)[:, 0]
            s = _samples_logistic(g, value_col, origin, [yr], rng=rng)
            if s is not None:
                preds["logistic_fit"] = s[:, 0]
            preds["last_value"] = _samples_naive(g, value_col, origin, [yr], "last_value", rng=rng)[:, 0]
            preds["linear_5y"] = _samples_naive(g, value_col, origin, [yr], "linear", rng=rng)[:, 0]
            for model, smp in preds.items():
                rows.append({"origin": origin, "horizon": h, "technology": tech,
                             "family": (tech_map.get(tech) or {}).get("group"), "target_year": yr, "actual": actual,
                             "model": model, "median": float(np.median(smp)), "p10": float(np.quantile(smp, 0.1)),
                             "p90": float(np.quantile(smp, 0.9)), "crps": M.crps_sample(smp, actual),
                             "pit": M.pit(smp, actual)})
    return pd.DataFrame(rows), fits


def score(df: pd.DataFrame) -> pd.DataFrame:
    """Score only forecasts every model made (same targets for all models)."""
    key = ["origin", "horizon", "technology"]
    common = df.groupby(key)["model"].nunique()
    full = common[common == df["model"].nunique()].index
    d = df.set_index(key).loc[full].reset_index()
    base = d[d["model"] == "last_value"].set_index(key)["median"]
    out = []
    for (model, h), g in d.groupby(["model", "horizon"]):
        gi = g.set_index(key)
        out.append({"model": model, "horizon": h, "n": len(g),
                    "MAE_pp": M.mae(g["median"], g["actual"]),
                    "MASE_vs_last_value": M.mase(gi["median"], gi["actual"], base.loc[gi.index]),
                    "CRPS_pp": float(g["crps"].mean()),
                    "coverage_80": M.coverage(g["p10"], g["p90"], g["actual"])})
    return pd.DataFrame(out).sort_values(["horizon", "CRPS_pp"])


def recalibration(df: pd.DataFrame, model: str = "hierarchical") -> dict:
    """Interval recalibration by cross-fitting: estimate a spread multiplier s on odd-indexed origins that gives
    80% coverage, apply it to even-indexed origins (and vice versa). Reports coverage before and after on
    held-out origins only, so the fix is not graded on its own training data."""
    d = df[df["model"] == model].copy()
    origins = sorted(d["origin"].unique())
    if len(origins) < 2:
        return {}
    folds = {o: i % 2 for i, o in enumerate(origins)}
    d["fold"] = d["origin"].map(folds)

    def cov(g, s):
        lo = g["median"] - s * (g["median"] - g["p10"])
        hi = g["median"] + s * (g["p90"] - g["median"])
        return M.coverage(lo, hi, g["actual"])

    def solve(g):
        grid = np.linspace(0.5, 6, 111)
        c = np.array([cov(g, s) for s in grid])
        return float(grid[np.argmin(np.abs(c - 0.8))])

    res = {"before": M.coverage(d["p10"], d["p90"], d["actual"])}
    held = []
    for f in (0, 1):
        s = solve(d[d["fold"] != f])
        held.append((s, cov(d[d["fold"] == f], s), int((d["fold"] == f).sum())))
    res["multipliers"] = [h[0] for h in held]
    res["after_heldout"] = float(sum(c * n for _, c, n in held) / sum(n for *_, n in held))
    res["multiplier_all"] = solve(d)
    return res


def leave_one_family_out(adoption, value_col, tech_map, hb_kwargs=None) -> pd.DataFrame:
    """For each family, fit the hierarchical model WITHOUT that family and predict the diffusion time of its
    technologies as a brand-new family; compare with the v1 approach (speed-trend regression without the family).
    Truth: per-technology logistic fits on full data (reliable fits only)."""
    hb_kwargs = hb_kwargs or {}
    fits = fit_all(adoption, tech_map, value_col)
    truth = reliable(fits).set_index("technology")
    d_all = H.prepare(adoption, value_col, tech_map)
    rows = []
    for fam in sorted(d_all["family"].unique()):
        test = [t for t in truth.index if (tech_map.get(t) or {}).get("group") == fam]
        if not test:
            continue
        hb = H.fit(d_all[d_all["family"] != fam], **hb_kwargs)
        tr_df = truth[~truth.index.isin(test)].reset_index()
        for t in test:
            t0 = float(truth.loc[t, "t0"])
            D_hb = H.new_technology_D(hb, t0, family=None, n=2000)
            tr = speed_trend(tr_df, n_boot=300, predict_t10=float(truth.loc[t, "t10"]))
            lo, hi = tr["predicted_diffusion_years_pi90"]
            actual = float(truth.loc[t, "diffusion_years"])
            rows.append({"family": fam, "technology": t, "actual_D": actual,
                         "hb_median": float(np.median(D_hb)), "hb_p10": float(np.quantile(D_hb, 0.1)),
                         "hb_p90": float(np.quantile(D_hb, 0.9)), "hb_crps": M.crps_sample(D_hb, actual),
                         "v1_median": tr["predicted_diffusion_years"], "v1_p05": lo, "v1_p95": hi})
    return pd.DataFrame(rows)
