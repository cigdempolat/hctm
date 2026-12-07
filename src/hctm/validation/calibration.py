"""Phase 8.4: forecast calibration with nested rolling-origin validation.

Input: stored rolling-origin forecasts (median, p10, p90, actual) for adoption shares (reports/phase7).
For each test origin o and horizon h, the calibration set holds only forecasts of the same horizon whose target year
is <= o (already observed at o) — nested, no leakage. Methods for the 80% interval / predictive distribution:
  raw            the model's own p10-p90 and quantile-based CRPS
  conformal      split conformal: median +- q(|y - median|), q = ceil((n+1)0.8)/n empirical quantile, pooled
  conformal_fam  family-aware (Mondrian) conformal: same-family residuals when >= MIN_FAM, else pooled
  scaled_conf    locally adaptive conformal: score |y - median| / half-width(raw), interval median +- q x half-width
  bootstrap      residual bootstrap: predictive samples median + resampled signed residuals (family-aware as
                 above); gives CRPS, Brier and a bias correction
Shares are clipped to [0, 100]. Scores: coverage, mean width, interval score (Gneiting-Raftery, alpha 0.2), CRPS,
MAE (of the method's point forecast), MASE vs last value, Brier for P(share >= 50) where the share was < 50 at origin.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.validation import metrics as Mt

ALPHA = 0.2
MIN_FAM = 8
METHODS = ["raw", "conformal", "conformal_fam", "scaled_conf", "bootstrap"]


def conformal_q(scores: np.ndarray, level: float = 1 - ALPHA) -> float:
    s = np.sort(np.asarray(scores, float))
    n = len(s)
    if n == 0:
        return np.nan
    k = int(np.ceil((n + 1) * level))
    return float(s[min(k, n) - 1])


def interval_score(lo, hi, y, alpha=ALPHA):
    lo, hi, y = map(np.asarray, (lo, hi, y))
    return (hi - lo) + 2 / alpha * (lo - y) * (y < lo) + 2 / alpha * (y - hi) * (y > hi)


def _crps_from_quantiles(med, p10, p90, y, n=400):
    """CRPS of a piecewise-linear distribution through (p10, med, p90) with linear tails (as stored in Phase 2)."""
    u = (np.arange(n) + 0.5) / n
    lo = p10 - 1.5 * max(med - p10, 1e-6)
    hi = p90 + 1.5 * max(p90 - med, 1e-6)
    x = np.interp(u, [0, 0.1, 0.5, 0.9, 1.0], [lo, p10, med, p90, hi])
    return Mt.crps_sample(np.clip(x, 0, 100), y)


def _resid_pool(cal: pd.DataFrame, fam: str, signed: bool, scaled: bool = False) -> np.ndarray:
    r = cal["actual"] - cal["median"]
    if scaled:
        r = r.abs() / np.maximum((cal["p90"] - cal["p10"]) / 2, 0.5)
    elif not signed:
        r = r.abs()
    f = r[cal["family"] == fam]
    return (f if len(f) >= MIN_FAM else r).to_numpy()


def evaluate(fc: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for (model, h), g in fc.groupby(["model", "horizon"]):
        for o in sorted(g["origin"].unique()):
            cal = g[g["target_year"] <= o]
            test = g[g["origin"] == o]
            if len(cal) < 10:
                continue
            q_pool = conformal_q((cal["actual"] - cal["median"]).abs())
            for _, r in test.iterrows():
                med, p10, p90, y, fam = r["median"], r["p10"], r["p90"], r["actual"], r["family"]
                rf = _resid_pool(cal, fam, signed=False)
                qf = conformal_q(rf)
                qs = conformal_q(_resid_pool(cal, fam, signed=False, scaled=True))
                hw = max((p90 - p10) / 2, 0.5)
                boot = np.clip(med + rng.choice(_resid_pool(cal, fam, signed=True), 400), 0, 100)
                ivs = {"raw": (p10, p90), "conformal": (med - q_pool, med + q_pool), "conformal_fam": (med - qf, med + qf),
                       "scaled_conf": (med - qs * hw, med + qs * hw),
                       "bootstrap": tuple(np.quantile(boot, [0.1, 0.9]))}
                for m, (lo, hi) in ivs.items():
                    lo, hi = max(lo, 0.0), min(hi, 100.0)
                    if m == "raw":
                        crps, point, p50 = r["crps"], med, r.get("p_ge_50", np.nan)
                    elif m == "bootstrap":
                        crps, point, p50 = Mt.crps_sample(boot, y), float(np.median(boot)), float(np.mean(boot >= 50))
                    else:   # symmetric interval -> uniform-tail distribution consistent with the interval
                        crps = _crps_from_quantiles(med, lo, hi, y)
                        point = med
                        p50 = float(np.clip(0.5 + (med - 50) / max(hi - lo, 1e-6) * 0.8, 0, 1))
                    rows.append({"model": model, "horizon": h, "origin": o, "technology": r["technology"], "family": fam,
                                 "method": m, "lo": lo, "hi": hi, "actual": y, "point": point, "crps": crps,
                                 "p_ge_50": p50, "share_at_origin": r["share_at_origin"], "n_cal": len(cal)})
    return pd.DataFrame(rows)


def score(ev: pd.DataFrame, naive: pd.DataFrame) -> pd.DataFrame:
    key = ["horizon", "origin", "technology"]
    nv = naive.set_index(key)["median"]
    out = []
    for (model, h, m), g in ev.groupby(["model", "horizon", "method"]):
        gi = g.set_index(key)
        b = g[g["share_at_origin"] < 50]
        out.append({"model": model, "horizon": h, "method": m, "n": len(g),
                    "coverage_80": Mt.coverage(g["lo"], g["hi"], g["actual"]), "width": float((g["hi"] - g["lo"]).mean()),
                    "interval_score": float(interval_score(g["lo"], g["hi"], g["actual"]).mean()),
                    "CRPS": float(g["crps"].mean()), "MAE": Mt.mae(g["point"], g["actual"]),
                    "MASE": Mt.mase(gi["point"], gi["actual"], nv.reindex(gi.index)),
                    "brier_50": Mt.brier(b["p_ge_50"], (b["actual"] >= 50).astype(float)) if len(b) else np.nan})
    return pd.DataFrame(out)
