"""Validation of occupation similarity against observed mobility: the del Rio-Chanona et al. occupational mobility
network (transition probabilities estimated from CPS job switches, 464 Census occupations). SOC similarities are
aggregated to Census occupations through the Census 2010 code list + BLS crosswalk (employment-weighted mean).
Metrics: AUC for 'any observed transition' (off-diagonal), Spearman with transition probability among observed
pairs, lift of the viable set; baselines: same SOC major group, absolute log-wage difference."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score


def census_level(W: pd.DataFrame, cmap: pd.DataFrame, emp: pd.Series) -> tuple[pd.DataFrame, list[int]]:
    m = cmap.dropna(subset=["soc2018"])
    m = m[m["soc2018"].isin(W.index)].drop_duplicates(["id", "soc2018"])
    m["w"] = emp.reindex(m["soc2018"]).fillna(1.0).to_numpy()
    ids = sorted(m["id"].unique())
    P = np.zeros((len(ids), len(W)))
    pos = {s: i for i, s in enumerate(W.index)}
    for k, i in enumerate(ids):
        g = m[m["id"] == i]
        for s, w in zip(g["soc2018"], g["w"]):
            P[k, pos[s]] += w
    P = P / P.sum(axis=1, keepdims=True)
    S = P @ W.to_numpy() @ P.T
    return pd.DataFrame(S, index=ids, columns=ids), ids


def evaluate(S: pd.DataFrame, A: np.ndarray, labs: pd.DataFrame, thr_viable_pct: float = 0.90) -> dict:
    ids = list(S.index)
    a = A[np.ix_(ids, ids)]
    off = ~np.eye(len(ids), dtype=bool)
    y = (a[off] > 0).astype(int)
    s = S.to_numpy()[off]
    cls = labs.set_index("id").loc[ids, "classification"].to_numpy()
    same = (cls[:, None] == cls[None, :])[off].astype(float)
    lw = np.log(labs.set_index("id").loc[ids, "median_earnings"].to_numpy())
    wdiff = -np.abs(lw[:, None] - lw[None, :])[off]
    pos = y == 1
    thr = np.quantile(s, thr_viable_pct)
    viable = s >= thr
    return {"n_occ": len(ids), "share_pairs_observed": float(y.mean()),
            "auc_similarity": float(roc_auc_score(y, s)), "auc_same_major_group": float(roc_auc_score(y, same)),
            "auc_wage_proximity": float(roc_auc_score(y, wdiff)),
            "auc_similarity_plus_group": float(roc_auc_score(y, s + 0.05 * same)),
            "spearman_prob_given_observed": float(spearmanr(s[pos], a[off][pos]).correlation),
            "observed_rate_viable": float(y[viable].mean()), "observed_rate_not_viable": float(y[~viable].mean()),
            "share_of_flow_in_viable": float(a[off][viable].sum() / a[off].sum())}


def ablation(feats: dict, socs, cmap, emp, A, labs) -> pd.DataFrame:
    from hctm.recommend import similarity as SIM
    rows = []
    variants = {k: {k: 1.0} for k in SIM.PARTS} | {"combined (Nesta weights)": SIM.PARTS}
    for name, wts in variants.items():
        keep = pd.Index(socs)
        for f in feats.values():
            keep = keep.intersection(f.index)
        W = sum(w * SIM.cosine(feats[k].loc[keep]) for k, w in wts.items()) / sum(wts.values())
        S, _ = census_level(W, cmap, emp)
        r = evaluate(S, A, labs)
        rows.append({"similarity": name, "auc": r["auc_similarity"], "spearman_observed": r["spearman_prob_given_observed"],
                     "share_of_flow_in_top10pct": r["share_of_flow_in_viable"]})
    return pd.DataFrame(rows).set_index("similarity")
