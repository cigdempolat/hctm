"""Historical check of the industry-growth layer with Census BDS (sector level, 1978-2023).
Expanding-window origins; features use only data <= origin; the model for origin t is fit only on origins whose
5-year target window closed by t. Baselines: expanding mean; lagged 5-year growth (momentum).
Metrics: MAE of 5-year employment CAGR, mean cross-sector Spearman per origin; block bootstrap over origin years.
Business births are used because new-firm formation is the only 'market emergence' signal BDS carries at this level;
BDS has no product or market dimension, so emergence of NEW markets cannot be validated here (stated in the report)."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

H = 5
FIRST_ORIGIN = 1992
SEED = 20


def panel(bds: pd.DataFrame) -> pd.DataFrame:
    d = bds.copy()
    d["sector"] = d["sector"].astype(str)
    d = d[d.sector != "99"].sort_values(["sector", "year"])
    d["emp"] = pd.to_numeric(d["emp"], errors="coerce")
    return d


def features(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for s, g in d.groupby("sector"):
        g = g.set_index("year")
        for t in g.index:
            if t - H not in g.index or t - 2 not in g.index:
                continue
            e = g["emp"]
            rows.append({"sector": s, "origin": t,
                         "lag_growth": (e[t] / e[t - H]) ** (1 / H) - 1,
                         "entry": g.loc[t - 2:t, "estabs_entry_rate"].mean() / 100,
                         "births_jc": g.loc[t - 2:t, "job_creation_rate_births"].mean() / 100,
                         "target": (e[t + H] / e[t]) ** (1 / H) - 1 if t + H in g.index else np.nan})
    return pd.DataFrame(rows)


def _ols(X: np.ndarray, y: np.ndarray, lam: float = 1e-3):
    mu, sd = X.mean(0), X.std(0) + 1e-12
    Z = (X - mu) / sd
    A = np.c_[np.ones(len(Z)), Z]
    b = np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ y)
    return lambda Xn: np.c_[np.ones(len(Xn)), (Xn - mu) / sd] @ b


def run(bds: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return _run(bds)


def _run(bds: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    f = features(panel(bds))
    origins = sorted(o for o in f.origin.unique() if o >= FIRST_ORIGIN and f[f.origin == o].target.notna().all())
    models = {"expanding mean": [], "lagged growth (momentum)": [], "births + momentum (OLS)": [], "entry + momentum (OLS)": []}
    out = []
    for t in origins:
        te = f[f.origin == t].copy()
        tr = f[(f.origin + H <= t) & f.target.notna()]
        if len(tr) < 60:
            continue
        pred = {"expanding mean": np.full(len(te), tr.target.mean()), "lagged growth (momentum)": te.lag_growth.values}
        for nm, cols in (("births + momentum (OLS)", ["lag_growth", "births_jc"]), ("entry + momentum (OLS)", ["lag_growth", "entry"])):
            pred[nm] = _ols(tr[cols].values, tr.target.values)(te[cols].values)
        for nm, p in pred.items():
            rho = spearmanr(p, te.target).correlation if np.std(p) > 0 else np.nan
            out.append({"origin": t, "model": nm, "mae_pp": 100 * np.abs(p - te.target.values).mean(), "spearman": rho})
    r = pd.DataFrame(out)
    rng = np.random.default_rng(SEED)
    # block bootstrap over origin years (blocks of 5 to respect overlap of the 5-year targets)
    piv = r.pivot(index="origin", columns="model", values="mae_pp")
    spv = r.pivot(index="origin", columns="model", values="spearman")
    n = len(piv)
    rows = []
    for nm in piv.columns:
        row = {"model": nm, "mae_pp": piv[nm].mean(), "spearman": spv[nm].mean()}
        for base in ("expanding mean", "lagged growth (momentum)"):
            if nm == base:
                continue
            d = (piv[base] - piv[nm]).values
            ds = (spv[nm] - spv[base]).values
            bs, bss = [], []
            for _ in range(2000):
                idx = np.concatenate([np.arange(s, s + 5) % n for s in rng.integers(0, n, int(np.ceil(n / 5)))])[:n]
                bs.append(np.nanmean(d[idx])); bss.append(np.nanmean(ds[idx]))
            k = "mean" if base.startswith("exp") else "momentum"
            row[f"mae_gain_vs_{k}_pp"] = float(np.nanmean(d)); row[f"mae_gain_vs_{k}_lo"], row[f"mae_gain_vs_{k}_hi"] = np.nanpercentile(bs, [2.5, 97.5])
            row[f"spearman_gain_vs_{k}"] = float(np.nanmean(ds)); row[f"spearman_gain_vs_{k}_lo"], row[f"spearman_gain_vs_{k}_hi"] = np.nanpercentile(bss, [2.5, 97.5])
        rows.append(row)
    s = pd.DataFrame(rows)
    meta = {"origins": [int(origins[0]), int(origins[-1])], "n_origins": len(origins), "horizon": H}
    return s, r, meta
