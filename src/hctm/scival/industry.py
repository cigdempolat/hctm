"""Industry formation and growth backtests (as of 2015): EP real output growth ranks (Phase 10) with named misses,
and sector establishment formation (BDS): does the 2011-15 net establishment growth or 2015 entry rate predict
2015-23 net establishment growth? Baseline: no differences across sectors."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr


def growth_misses(rows: pd.DataFrame, titles: pd.Series, signal: str = "long_run_1997_2015") -> tuple[pd.DataFrame, pd.DataFrame]:
    r = rows.join(titles)
    pred_top = r[signal] >= r[signal].quantile(0.8)
    real_top = r["realized_2015_25"] >= r["realized_2015_25"].quantile(0.8)
    fp = r[pred_top & (r["realized_2015_25"] < r["realized_2015_25"].median())].sort_values(signal, ascending=False)
    fn = r[real_top & (r[signal] < r[signal].median())].sort_values("realized_2015_25", ascending=False)
    return fp, fn


def formation(bds: pd.DataFrame) -> dict:
    b = bds[bds["sector"] != "99"].pivot_table(index="sector", columns="year", values="estabs", aggfunc="sum")
    e = bds.pivot_table(index="sector", columns="year", values="estabs_entry_rate", aggfunc="mean")
    real = (b[2023] / b[2015]) ** (1 / 8) - 1
    mom = (b[2015] / b[2011]) ** (1 / 4) - 1
    ent = e[2015].reindex(real.index)
    return {"n_sectors": int(len(real)), "spearman_momentum_2011_15": float(spearmanr(mom, real).correlation),
            "spearman_entry_rate_2015": float(spearmanr(ent, real).correlation),
            "mae_momentum_pp": float(100 * (mom - real).abs().mean()), "mae_mean_baseline_pp": float(100 * (mom.mean() - real).abs().mean())}
