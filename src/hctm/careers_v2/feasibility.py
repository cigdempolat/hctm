"""Is a move feasible? Observed CPS job-switch network (del Rio-Chanona et al.), Census-occupation level. Similarity is one FEATURE among
others (group, wage change, destination size, job zone gap) in a logistic model; evaluation is leave-one-family-out (family = origin's
Census major classification), so an origin is never scored by a model trained on its own family. Feasibility (observed transitions)
is evaluated here; outcomes (wage/employment after the move) are NOT available in this repository and are not evaluated.
Baselines: similarity only, same group, wage proximity, destination size (base rate)."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

K = 10
SEED = 21


def aggregate(cmap: pd.DataFrame, W_index: pd.Index, emp: pd.Series, ids: list[int]) -> np.ndarray:
    """Row-stochastic employment-weighted map census id -> SOC (same construction as recommend.validate.census_level)."""
    m = cmap.dropna(subset=["soc2018"])
    m = m[m["soc2018"].isin(W_index)].drop_duplicates(["id", "soc2018"])
    m["w"] = emp.reindex(m["soc2018"]).fillna(1.0).to_numpy()
    pos = {s: i for i, s in enumerate(W_index)}
    P = np.zeros((len(ids), len(W_index)))
    for k, i in enumerate(ids):
        g = m[m["id"] == i]
        for s, w in zip(g["soc2018"], g["w"]):
            P[k, pos[s]] += w
    return P / P.sum(axis=1, keepdims=True)


def pair_features(W: pd.DataFrame, P: np.ndarray, ids, labs: pd.DataFrame, jz: np.ndarray, emp: np.ndarray):
    n = len(ids)
    S = P @ W.to_numpy() @ P.T
    L = labs.set_index("id").loc[ids]
    cls = L["classification"].to_numpy()
    lw = np.log(L["median_earnings"].to_numpy())
    jzc = P @ jz
    size = np.log(P @ emp + 1)
    F = {"sim": S, "same_group": (cls[:, None] == cls[None, :]).astype(float), "dlogwage": lw[None, :] - lw[:, None],
         "abs_dlogwage": np.abs(lw[None, :] - lw[:, None]), "dest_logsize": np.tile(size[None, :], (n, 1)), "dzone": jzc[None, :] - jzc[:, None]}
    return F, cls


def _prec_at_k(score, y, k=K):
    o = np.argsort(-score)[:k]
    return y[o].mean()


def evaluate(F: dict, A: np.ndarray, ids, cls, n_boot: int = 2000):
    n = len(ids)
    a = A[np.ix_(ids, ids)].copy()
    np.fill_diagonal(a, 0)
    Y = (a > 0).astype(int)
    off = ~np.eye(n, dtype=bool)
    feats = ["sim", "same_group", "dlogwage", "abs_dlogwage", "dest_logsize", "dzone"]
    X = np.stack([F[f] for f in feats], -1)
    scores = {k: np.full((n, n), np.nan) for k in ("logistic (all features)", "similarity only", "same group", "wage proximity", "destination size (base rate)")}
    for fam in np.unique(cls):
        te = cls == fam
        tr = ~te
        Xtr = X[tr][:, :, :][:, :, :]
        m = off[tr]
        xt = X[tr][m]; yt = Y[tr][m]
        mu, sd = xt.mean(0), xt.std(0) + 1e-9
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            lr = LogisticRegression(C=1.0, max_iter=500).fit((xt - mu) / sd, yt)
        for i in np.where(te)[0]:
            scores["logistic (all features)"][i] = lr.decision_function((X[i] - mu) / sd)
    scores["similarity only"] = F["sim"]; scores["same group"] = F["same_group"] + 1e-6 * F["sim"]
    scores["wage proximity"] = -F["abs_dlogwage"]; scores["destination size (base rate)"] = F["dest_logsize"]
    rows, per = [], {}
    for k, S in scores.items():
        aucs, pk = [], []
        for i in range(n):
            mk = off[i]
            if Y[i][mk].sum() in (0, mk.sum()):
                aucs.append(np.nan); pk.append(np.nan); continue
            aucs.append(roc_auc_score(Y[i][mk], S[i][mk])); pk.append(_prec_at_k(np.where(mk, S[i], -np.inf), Y[i]))
        per[k] = (np.array(aucs), np.array(pk))
        rows.append({"model": k, "mean_auc_per_origin": np.nanmean(aucs), f"precision_at_{K}": np.nanmean(pk)})
    res = pd.DataFrame(rows)
    rng = np.random.default_rng(SEED)
    base_rate = float(Y[off].mean())
    ok = ~np.isnan(per["similarity only"][0])
    for k in per:
        for metric, j in (("auc", 0), ("p10", 1)):
            for b in ("similarity only", "destination size (base rate)"):
                if k == b: continue
                d = (per[k][j] - per[b][j])[ok]
                bs = [np.mean(rng.choice(d, len(d))) for _ in range(n_boot)]
                tag = "sim" if b.startswith("sim") else "size"
                res.loc[res.model == k, f"{metric}_gain_vs_{tag}"] = d.mean()
                res.loc[res.model == k, f"{metric}_gain_vs_{tag}_lo"] = np.percentile(bs, 2.5)
                res.loc[res.model == k, f"{metric}_gain_vs_{tag}_hi"] = np.percentile(bs, 97.5)
    return res, {"n_occupations": n, "share_pairs_observed": base_rate, "origins_scored": int(ok.sum())}
