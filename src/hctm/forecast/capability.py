"""Separate four quantities that v1 lumped into one 'capability' number (Phase 2.3):

  capability    50% time horizon: task length (human minutes) completed half the time
  reliability   80% time horizon, and the ratio h80/h50 (how far reliable work lags capability)
  supervision   expected human minutes per delegated task of length L:
                    review_share * L  (a human checks every output)            [assumption, class X]
                  + (1 - p(L)) * L    (failed attempts are redone by a human)  [from the fitted success curve]
  cost          dollars per SUCCESSFUL task = mean generation cost per attempt / success rate,
                compared with the human cost of the same tasks. METR's public file reports generation cost
                for only two early models (GPT-4 0314, o1-preview), so this is an illustration, not a trend.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from hctm.forecast.metr import _nll


def fit_success_curve(minutes, success, weight=None) -> tuple[float, float]:
    """Weighted logistic regression of success on log2(minutes). Returns (a, b), b < 0."""
    x = np.log2(np.asarray(minutes, float))
    y = np.asarray(success, float)
    w = np.ones_like(y) if weight is None else np.asarray(weight, float)
    res = minimize(_nll, x0=[1.0, -0.5], args=(x, y, w), method="L-BFGS-B", bounds=[(-50, 50), (-10, -1e-4)])
    return float(res.x[0]), float(res.x[1])


def horizon_at(a: float, b: float, p: float) -> float:
    """Task length (minutes) where predicted success = p."""
    return float(2 ** ((np.log(p / (1 - p)) - a) / b))


def success_prob(a: float, b: float, minutes) -> np.ndarray:
    return 1 / (1 + np.exp(-(a + b * np.log2(np.asarray(minutes, float)))))


def supervision_minutes(a: float, b: float, task_minutes: float, review_share: float) -> float:
    p = float(success_prob(a, b, task_minutes))
    return review_share * task_minutes + (1 - p) * task_minutes


def capability_table(runs: pd.DataFrame, release: dict, review_share: float = 0.2,
                     task_lengths=(60, 480, 2400)) -> pd.DataFrame:
    rows = []
    for model, g in runs.groupby("model"):
        a, b = fit_success_curve(g["human_minutes"], g["score_binarized"], g["invsqrt_task_weight"])
        h50, h80 = horizon_at(a, b, 0.5), horizon_at(a, b, 0.8)
        row = {"model": model, "release": release.get(model) or release.get(f"{model} (Inspect)"),
               "h50_min": h50, "h80_min": h80, "h80_over_h50": h80 / h50}
        for L in task_lengths:
            row[f"p_success_{L}min"] = float(success_prob(a, b, L))
            row[f"human_minutes_per_{L}min_task"] = supervision_minutes(a, b, L, review_share)
            row[f"time_saved_share_{L}min"] = 1 - row[f"human_minutes_per_{L}min_task"] / L
        rows.append(row)
    out = pd.DataFrame(rows)
    out["release"] = pd.to_datetime(out["release"])
    return out.sort_values("release")


def cost_per_success(runs_full: pd.DataFrame, buckets=(0, 15, 60, 240, 1e9)) -> pd.DataFrame:
    """Only for models whose runs report a generation cost."""
    d = runs_full[runs_full["generation_cost"] > 0].copy()
    if d.empty:
        return pd.DataFrame()
    d["length_bucket"] = pd.cut(d["human_minutes"], list(buckets), right=False,
                                labels=["<15 min", "15-60 min", "1-4 h", "4 h+"])
    g = d.groupby(["model", "length_bucket"], observed=True).agg(
        attempts=("generation_cost", "size"), success_rate=("score_binarized", "mean"),
        ai_cost_per_attempt=("generation_cost", "mean"), human_cost=("human_cost", "mean")).reset_index()
    g["ai_cost_per_success"] = g["ai_cost_per_attempt"] / g["success_rate"].where(g["success_rate"] > 0)
    g["ai_over_human_cost"] = g["ai_cost_per_success"] / g["human_cost"]
    return g
