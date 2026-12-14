"""Hindcasts (no leakage). ATUS 2019 -> 2023: population day predicted from 2019 group days and 2023 group SHARES (the model's exogenous
input) vs last value (2019 population day). CEX 2023/24 -> 2025: category spending of each income quintile predicted from the quintile's
2024 spending and its 2025 total expenditure, with Engel elasticities estimated on 2023-2024 only, vs proportional growth and last value
(levels). Metrics: MAE of minutes per day; MAE of budget shares in percentage points."""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.life import budget as B
from hctm.life import groups as G


def atus(df, broad, a=2019, b=2023, n_boot=2000, seed=22) -> tuple[pd.DataFrame, dict]:
    ga, sa = G.group_days(df, broad, [a])
    gb, sb = G.group_days(df, broad, [b])
    wa = df[df.TUYEAR == a]; wb = df[df.TUYEAR == b]
    pop = lambda y: (broad[(df.TUYEAR == y) & (df.TEAGE >= 15)].mul(df.loc[(df.TUYEAR == y) & (df.TEAGE >= 15), "w"], axis=0).sum() / df.loc[(df.TUYEAR == y) & (df.TEAGE >= 15), "w"].sum())
    actual = pop(b)
    last = pop(a)
    comp = (ga.mul(sb, axis=0)).sum() / sb.sum()
    err = pd.DataFrame({"actual_2023": actual, "last_value_2019": last, "composition_model": comp})
    err["abs_err_last"] = (err.last_value_2019 - err.actual_2023).abs(); err["abs_err_model"] = (err.composition_model - err.actual_2023).abs()
    # bootstrap over person-days in 2023 for the MAE difference (target noise); the 2019 inputs are held fixed
    idx = np.where((df.TUYEAR == b) & (df.TEAGE >= 15))[0]
    rng = np.random.default_rng(seed)
    d = []
    W = df.w.to_numpy(); Bm = broad.to_numpy(); grp = df.group.to_numpy()
    glist = G.GROUPS
    for _ in range(n_boot):
        s = rng.choice(idx, len(idx))
        w = W[s]; act = (Bm[s] * w[:, None]).sum(0) / w.sum()
        sh = np.array([w[grp[s] == g].sum() for g in glist]) / w.sum()
        cm = (ga.to_numpy() * sh[:, None]).sum(0) / sh.sum()
        d.append(np.abs(last.to_numpy() - act).mean() - np.abs(cm - act).mean())
    out = {"mae_last_value_min": float(err.abs_err_last.mean()), "mae_composition_min": float(err.abs_err_model.mean()),
           "gain_min": float(err.abs_err_last.mean() - err.abs_err_model.mean()), "gain_ci": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]}
    return err, out


def cex(root) -> tuple[pd.DataFrame, dict]:
    tabs = B.tables(root)
    if not {2023, 2024, 2025} <= set(tabs):
        return pd.DataFrame(), {"status": "needs CEX 2023-2025 tables"}
    eps = B.elasticities_from({y: tabs[y] for y in (2023, 2024)})
    rows = []
    for q in B.Q:
        prev, true = B.spend(tabs[2024], q), B.spend(tabs[2025], q)
        for name, pred in (("last value (levels)", prev * (true.sum() / prev.sum()) * 0 + prev), ("proportional", B.predict(prev, true.sum(), None)), ("Engel (2023-24)", B.predict(prev, true.sum(), eps))):
            ps = pred / pred.sum(); ts = true / true.sum()
            rows.append({"quintile": q, "model": name, "mae_share_pp": float(100 * (ps - ts).abs().mean()), "mae_spend_usd": float((pred - true).abs().mean())})
    r = pd.DataFrame(rows)
    sm = r.groupby("model")[["mae_share_pp", "mae_spend_usd"]].mean()
    return r, {"summary": sm.to_dict("index"), "elasticities_2023_24": eps.to_dict()}
