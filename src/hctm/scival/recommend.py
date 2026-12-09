"""Recommendation feasibility and robustness.

Feasibility: for each origin occupation (Census level, del Rio-Chanona CPS mobility network), are the top-k
recommended destinations (most similar, excluding self) ones that people actually move to? precision@k against
baselines: random destination (base rate), random destination in the same major group, closest median wage.
Robustness: (a) stability of the Pareto front and labelled pathways across HCTM scenarios (each scenario's draws
alone); (b) viable-set overlap when the threshold moves between the 85th and 95th percentiles; (c) top-10 overlap
when the four similarity weights are perturbed (Dirichlet(4,4,4,4))."""
from __future__ import annotations

import numpy as np
import pandas as pd


def precision_at_k(S: pd.DataFrame, A: np.ndarray, labs: pd.DataFrame, k: int = 10, seed: int = 0) -> dict:
    ids = list(S.index)
    a = A[np.ix_(ids, ids)] > 0
    np.fill_diagonal(a, False)
    s = S.to_numpy().copy()
    np.fill_diagonal(s, -np.inf)
    L = labs.set_index("id").loc[ids]
    cls, wage = L["classification"].to_numpy(), np.log(L["median_earnings"].to_numpy())
    rng = np.random.default_rng(seed)
    p_sim, p_grp, p_wage = [], [], []
    for i in range(len(ids)):
        top = np.argsort(-s[i])[:k]
        p_sim.append(a[i, top].mean())
        same = np.where((cls == cls[i]) & (np.arange(len(ids)) != i))[0]
        if len(same) >= k:
            p_grp.append(a[i, rng.choice(same, k, replace=False)].mean())
        wd = np.abs(wage - wage[i])
        wd[i] = np.inf
        p_wage.append(a[i, np.argsort(wd)[:k]].mean())
    off = ~np.eye(len(ids), dtype=bool)
    return {"k": k, "precision_similarity": float(np.mean(p_sim)), "precision_same_group_random": float(np.mean(p_grp)),
            "precision_wage_proximity": float(np.mean(p_wage)), "base_rate": float(a[off].mean())}


def jaccard(a, b) -> float:
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 1.0


def scenario_stability(w, profiles: dict, scen_S: dict) -> pd.DataFrame:
    from hctm.recommend import engine as EN
    rows = []
    for name, p in profiles.items():
        base = EN.recommend(w, p)
        for sc, S in scen_S.items():
            w2 = EN.World(**{**w.__dict__, "S": S})
            r = EN.recommend(w2, p)
            same = sum(base["pathways"].get(k) == r["pathways"].get(k) for k in base["pathways"])
            rows.append({"profile": name, "scenario_only": sc, "front_jaccard": jaccard(base["front"].index, r["front"].index),
                         "pathways_same": f"{same}/{len(base['pathways'])}"})
    return pd.DataFrame(rows)


def threshold_sensitivity(W: pd.DataFrame, origins: list[str]) -> pd.DataFrame:
    v = W.to_numpy()[~np.eye(len(W), dtype=bool)]
    t85, t90, t95 = np.quantile(v, [0.85, 0.90, 0.95])
    rows = []
    for o in origins:
        s = W.loc[o].drop(o)
        rows.append({"origin": o, "viable_85": int((s >= t85).sum()), "viable_90": int((s >= t90).sum()),
                     "viable_95": int((s >= t95).sum()),
                     "jaccard_90_vs_85": jaccard(s[s >= t90].index, s[s >= t85].index)})
    return pd.DataFrame(rows)


def weight_sensitivity(feats: dict, socs, origins: list[str], n: int = 30, seed: int = 0) -> pd.DataFrame:
    from hctm.recommend import similarity as SIM
    keep = pd.Index(socs)
    for f in feats.values():
        keep = keep.intersection(f.index)
    parts = {k: SIM.cosine(feats[k].loc[keep]) for k in SIM.PARTS}
    base = sum(0.25 * parts[k] for k in parts)
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n):
        wts = rng.dirichlet([4, 4, 4, 4])
        W = sum(wv * parts[k] for wv, k in zip(wts, parts))
        for o in origins:
            if o in keep:
                rows.append({"origin": o, "top10_overlap": len(set(base.loc[o].drop(o).nlargest(10).index) &
                                                               set(W.loc[o].drop(o).nlargest(10).index)) / 10})
    return pd.DataFrame(rows).groupby("origin")["top10_overlap"].agg(["mean", "min"]).reset_index()
