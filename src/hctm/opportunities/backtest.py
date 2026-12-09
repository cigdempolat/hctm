"""Backtest of the growth component (no leakage): rank industries as of 2015 using only 1997-2015 EP history and
compare with realized real output growth 2015-2025 (EP 2025 vintage; note data revisions are not vintage-pure).
Signals: momentum 2010-15, momentum 2005-15, long-run 1997-2015; baselines: equal growth (no ranking information,
MAE only) and the all-industry mean. Metrics: Spearman rank correlation, MAE of CAGR, top-quintile precision."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr


def run(real: pd.DataFrame, ids) -> tuple[pd.DataFrame, pd.DataFrame]:
    r = real.loc[real.index.intersection(ids)]
    r = r[(r[[1997, 2005, 2010, 2015, 2025]] > 0).all(axis=1)]
    c = lambda a, b: (r[b] / r[a]) ** (1 / (b - a)) - 1
    target = c(2015, 2025)
    sig = pd.DataFrame({"momentum_2010_15": c(2010, 2015), "momentum_2005_15": c(2005, 2015),
                        "long_run_1997_2015": c(1997, 2015)})
    sig["shrunk_2005_15"] = 0.5 * sig["momentum_2005_15"] + 0.5 * sig["momentum_2005_15"].mean()
    rows = []
    q = target >= target.quantile(0.8)
    for k in sig:
        p = sig[k]
        top = p >= p.quantile(0.8)
        rows.append({"signal": k, "spearman": spearmanr(p, target).correlation, "mae_pp": 100 * (p - target).abs().mean(),
                     "top_quintile_precision": float((top & q).sum() / top.sum())})
    m = sig["momentum_2005_15"].mean()
    rows.append({"signal": "baseline: all-industry mean 2005-15", "spearman": np.nan, "mae_pp": 100 * (m - target).abs().mean(),
                 "top_quintile_precision": 0.2})
    return pd.DataFrame(rows), sig.assign(realized_2015_25=target)
