"""Reproduce METR's 50% time horizon from their public run-level data, then fit the trend.

Method (following METR's published approach, simplified):
  For each model, fit a weighted logistic regression of task success on log2(human minutes).
  The 50% time horizon is the task length where predicted success = 50%.
  Uncertainty: bootstrap over task families.
Then regress log2(horizon) on release date; the doubling time is 1 / slope.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.optimize import minimize


def load_runs(path: Path) -> pd.DataFrame:
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            rows.append({k: r.get(k) for k in ("task_id", "task_family", "alias", "score_binarized",
                                                 "human_minutes", "invsqrt_task_weight")})
    df = pd.DataFrame(rows)
    df = df[(df["alias"] != "human") & df["human_minutes"].gt(0)].dropna(subset=["score_binarized"])
    df["model"] = df["alias"].str.replace(" (Inspect)", "", regex=False)
    return df


def load_release_dates(path: Path) -> dict[str, date]:
    d = yaml.safe_load(Path(path).read_text(encoding="utf-8"))["date"]
    return {k: (v if isinstance(v, date) else date.fromisoformat(str(v))) for k, v in d.items()}


def _nll(params, x, y, w, l2=1e-3):
    a, b = params
    z = a + b * x
    p = 1.0 / (1.0 + np.exp(-z))
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return -np.sum(w * (y * np.log(p) + (1 - y) * np.log(1 - p))) / w.sum() + l2 * b * b


def fit_horizon(minutes: np.ndarray, success: np.ndarray, weight: np.ndarray | None = None) -> float:
    """50% time horizon in minutes. Success should fall as tasks get longer (b < 0)."""
    x = np.log2(np.asarray(minutes, float))
    y = np.asarray(success, float)
    w = np.ones_like(y) if weight is None else np.asarray(weight, float)
    res = minimize(_nll, x0=[1.0, -0.5], args=(x, y, w), method="L-BFGS-B",
                   bounds=[(-50, 50), (-10, -1e-4)])
    a, b = res.x
    return float(2 ** (-a / b))


def horizons_by_model(runs: pd.DataFrame, n_boot: int = 200, seed: int = 0) -> pd.DataFrame:
    """Point estimate and bootstrap (over task families) 10/50/90 percentiles per model."""
    rng = np.random.default_rng(seed)
    out = []
    for model, g in runs.groupby("model"):
        point = fit_horizon(g["human_minutes"], g["score_binarized"], g["invsqrt_task_weight"])
        fams = g["task_family"].unique()
        by_fam = {f: idx for f, idx in g.groupby("task_family").groups.items()}
        boots = []
        for _ in range(n_boot):
            pick = rng.choice(fams, len(fams), replace=True)
            idx = np.concatenate([by_fam[f] for f in pick])
            s = g.loc[idx]
            boots.append(fit_horizon(s["human_minutes"], s["score_binarized"], s["invsqrt_task_weight"]))
        q10, q90 = np.quantile(boots, [0.1, 0.9])
        out.append({"model": model, "horizon_min": point, "horizon_p10": float(q10), "horizon_p90": float(q90),
                    "n_runs": len(g), "success_rate": float(g["score_binarized"].mean()), "boot": boots})
    return pd.DataFrame(out)


def doubling_trend(h: pd.DataFrame, since: str | None = None, n_boot: int = 2000, seed: int = 0) -> dict:
    """Fit log2(horizon) ~ years. Bootstrap over models and over each model's horizon uncertainty."""
    d = h.dropna(subset=["release"]).copy()
    if since:
        d = d[d["release"] >= pd.Timestamp(since)]
    t = (d["release"] - pd.Timestamp("2020-01-01")).dt.days.to_numpy() / 365.25
    y = np.log2(d["horizon_min"].to_numpy())
    slope, icpt = np.polyfit(t, y, 1)
    rng = np.random.default_rng(seed)
    boots = d["boot"].tolist()
    slopes = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(t), len(t))
        if np.ptp(t[idx]) == 0:
            continue
        yy = np.array([np.log2(rng.choice(boots[i])) for i in idx])
        slopes.append(np.polyfit(t[idx], yy, 1)[0])
    slopes = np.array(slopes)
    dm = 12.0 / slopes
    return {
        "n_models": int(len(d)),
        "since": since,
        "doubling_months": float(12.0 / slope),
        "doubling_months_ci90": [float(np.quantile(dm, 0.05)), float(np.quantile(dm, 0.95))],
        "doubling_months_samples": dm.tolist(),
        "intercept_log2_min_at_2020": float(icpt),
        "slope_doublings_per_year": float(slope),
        "latest_model": d.sort_values("release").iloc[-1]["model"],
        "latest_horizon_min": float(d.sort_values("release").iloc[-1]["horizon_min"]),
        "latest_release": str(d["release"].max().date()),
    }


def run_metr(runs_path: Path, dates_path: Path, n_boot: int = 200) -> tuple[pd.DataFrame, dict, dict]:
    runs = load_runs(runs_path)
    rd = load_release_dates(dates_path)
    h = horizons_by_model(runs, n_boot=n_boot)
    h["release"] = pd.to_datetime(h["model"].map(lambda m: rd.get(m) or rd.get(f"{m} (Inspect)")))
    full = doubling_trend(h)
    recent = doubling_trend(h, since="2024-01-01")
    return h, full, recent


def horizons_with_external(runs_path: Path, dates_path: Path, external: list, n_boot: int = 200, seed: int = 3):
    """Our reproduction of TH1.1 horizons plus same-suite published measurements (audit C1/C2).
    Returns (h, full_trend, recent_trend)."""
    h, full, recent = run_metr(runs_path, dates_path, n_boot=n_boot)
    h["source"] = "reproduced from METR runs"
    rng = np.random.default_rng(seed)
    rows = []
    for e in external or []:
        lo, hi = (x * 60 for x in e["ci95_hours"])
        sd = np.log(hi / lo) / (2 * 1.96)
        boot = np.exp(rng.normal(np.log(e["horizon_min"]), sd, n_boot)).tolist()
        rows.append({"model": e["model"], "horizon_min": float(e["horizon_min"]),
                     "horizon_p10": float(np.quantile(boot, 0.1)), "horizon_p90": float(np.quantile(boot, 0.9)),
                     "n_runs": 0, "success_rate": np.nan, "boot": boot,
                     "release": pd.Timestamp(str(e["release"])), "source": "external (published)"})
    if rows:
        h = pd.concat([h, pd.DataFrame(rows)], ignore_index=True)
        recent = doubling_trend(h, since="2024-01-01")
        full = doubling_trend(h)
    return h, full, recent
