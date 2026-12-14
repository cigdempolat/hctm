"""Recommendation evaluation across scenarios (MODELLED outcomes; no panel data exists for realised outcomes after a move).
For a stratified sample of origin occupations, compare policies for choosing one destination from the feasible set on outcomes that are not the
minimax objective itself: worst-scenario demand change, wage ratio, feasibility. CIs by bootstrap over origins."""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.careers_v2 import engine as EN

SEED = 24


def sample_origins(ctx, n: int = 80) -> list[str]:
    o = ctx.occ[(ctx.ok) & (ctx.occ["emp_2025"] >= 50000)]
    rng = np.random.default_rng(SEED)
    return sorted(rng.choice(o.index.to_numpy(), size=min(n, len(o)), replace=False).tolist())


def policy_rows(df: pd.DataFrame, rng) -> dict:
    ok = df[(df.path_type.isin(["adjacent", "multi_step", "leadership"])) & df.feasible & df.robust_rank.notna()].copy()
    if ok.empty:
        return {}
    ok["worst_demand"] = ok[["demand_slow_pct", "demand_base_pct", "demand_fast_pct"]].min(axis=1)
    pol = {"minimax regret": ok.sort_values("robust_rank").iloc[0], "highest feasibility": ok.sort_values("feasibility", ascending=False).iloc[0],
           "highest wage": ok.sort_values("wage_ratio", ascending=False).iloc[0], "random feasible": ok.iloc[rng.integers(len(ok))]}
    out = {k: dict(worst_demand=float(v.worst_demand), wage_ratio=float(v.wage_ratio), feasibility=float(v.feasibility), edu_gap=float(v.edu_gap_years),
                   stable=bool(str(v.stability_label).startswith("stable"))) for k, v in pol.items()}
    st = df[df.path_type == "stay"]
    if len(st):
        s = st.iloc[0]
        out["stay"] = dict(worst_demand=float(min(s.demand_slow_pct, s.demand_base_pct, s.demand_fast_pct)), wage_ratio=1.0, feasibility=1.0, edu_gap=0.0, stable=bool(str(s.stability_label).startswith("stable")))
    return out


def evaluate(ctx, origins: list[str], n_boot: int = 2000) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(SEED)
    rows = []
    for o in origins:
        try:
            df = EN.pathways(ctx, EN.Profile2(o))
        except KeyError:
            continue
        for pol, m in policy_rows(df, rng).items():
            rows.append(dict(origin=o, policy=pol, **m))
    d = pd.DataFrame(rows)
    piv = lambda c: d.pivot(index="origin", columns="policy", values=c)
    res = []
    for metric in ("worst_demand", "wage_ratio", "feasibility", "edu_gap"):
        P = piv(metric)
        for base in ("stay", "highest feasibility", "highest wage", "random feasible"):
            if base not in P: continue
            diff = (P["minimax regret"] - P[base]).dropna().to_numpy()
            bs = np.array([rng.choice(diff, len(diff)).mean() for _ in range(n_boot)])
            res.append(dict(metric=metric, vs=base, n_origins=len(diff), mean_difference=diff.mean(), ci_low=np.percentile(bs, 2.5), ci_high=np.percentile(bs, 97.5)))
    stable = d.groupby("policy").stable.mean().rename("share_stable_label").reset_index()
    return d, pd.DataFrame(res), stable
