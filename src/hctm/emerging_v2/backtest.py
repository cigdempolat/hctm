"""Rolling-origin backtest of cluster-level emergence prediction (VALIDATION_PROTOCOL, Phase 18).

Unit: occupational cluster at origin edition t. Target: number of genuinely new entries (labels.py) appearing in the
cluster in edition t+1 (1977->1991 restricted to major groups 6-9, the transcribed part of 1991).
Primary metric (fixed before results): precision@20 against the 20 clusters with most new entries; secondary:
Spearman, AUC for 'top-quintile emergence'. Baselines: frequency (size), growth, host (new entries at t, i.e. past
emergence), V3-style text novelty (centroid drift), permutation null. Model: Poisson GLM and Poisson gradient
boosting trained only on earlier transitions. Bootstrap CI (clusters) for model minus best baseline; promoted only if
the CI excludes zero in the pooled test transitions."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from hctm.emerging_v2 import clusters as CL
from hctm.emerging_v2.parse import EDITIONS

FEATS = ["log_size", "new_share_t", "industry_diversity", "n_industries", "tech_share", "growth", "drift", "accel"]
K = 20


def fits(df: pd.DataFrame, emb_kind: str = "auto", seed: int = 0, method: str = "kmeans") -> dict:
    """Cluster fits per origin; they depend on text only, not on labels, so label sensitivity reuses them."""
    return {o: CL.fit(df, o, emb_kind, seed=seed, method=method) for o in EDITIONS[:-1]}


def dataset(df: pd.DataFrame, emb_kind: str = "auto", seed: int = 0, method: str = "kmeans", fits_: dict | None = None) -> pd.DataFrame:
    fits_ = fits_ or fits(df, emb_kind, seed, method)
    rows = []
    for i, o in enumerate(EDITIONS[:-1]):
        f = fits_[o]
        X = CL.features(df, f, EDITIONS)
        nxt = EDITIONS[i + 1]
        maj = list("6789") if nxt == 1991 else None
        X["y"] = CL.target(df, f, nxt, maj)
        if maj:   # keep clusters mostly made of groups 6-9 at 1977
            share = df[df.edition == o].assign(c=f["labels"]).groupby("c")["major"].apply(lambda m: m.isin(maj).mean())
            X = X[share.reindex(X.index).fillna(0) >= 0.5]
        X["origin"], X["n_clusters"], X["embedder"] = o, f["n_clusters"], f["emb"].name
        rows.append(X.reset_index(names="cluster"))
    return pd.concat(rows, ignore_index=True)


def _prec(score, y, k=K):
    top_true = set(np.argsort(-y, kind="stable")[:k])
    top_pred = set(np.argsort(-score, kind="stable")[:k])
    return len(top_true & top_pred) / k


def _metrics(score, y):
    q = np.quantile(y, 0.8)
    lab = (y > q).astype(int) if (y > q).any() else (y >= q).astype(int)
    auc = roc_auc_score(lab, score) if 0 < lab.sum() < len(lab) else np.nan
    return {"precision_at_20": _prec(score, y), "spearman": spearmanr(score, y).correlation, "auc_top_quintile": auc}


def baselines(X: pd.DataFrame, rng) -> dict:
    return {"frequency": X["size"].to_numpy(float), "growth": X["growth"].fillna(0).to_numpy(),
            "host_past_emergence": X["new_t"].to_numpy(float), "v3_text_novelty": X["drift"].fillna(0).to_numpy(),
            "permutation_null": rng.permutation(len(X)).astype(float)}


def models() -> dict:
    return {"poisson_glm": make_pipeline(StandardScaler(), PoissonRegressor(alpha=1.0, max_iter=1000)),
            "poisson_gbm": HistGradientBoostingRegressor(loss="poisson", max_depth=3, learning_rate=0.05, max_iter=200, random_state=0)}


def run(data: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    rows, preds = [], []
    test_origins = [o for o in EDITIONS[1:-1] if o in set(data.origin)]
    for o in test_origins:
        tr, te = data[data.origin < o], data[data.origin == o]
        Xtr, Xte = tr[FEATS].fillna(0).to_numpy(), te[FEATS].fillna(0).to_numpy()
        # rate target with size exposure: model y/size, then multiply back (Poisson with exposure)
        ytr = tr["y"].to_numpy(float)
        y = te["y"].to_numpy(float)
        scores = baselines(te, rng)
        for name, m in models().items():
            m.fit(Xtr, ytr / tr["size"].clip(lower=1), **({"poissonregressor__sample_weight": tr["size"].clip(lower=1)} if name == "poisson_glm" else {"sample_weight": tr["size"].clip(lower=1)}))
            scores[name] = m.predict(Xte) * te["size"].clip(lower=1).to_numpy()
        for name, s in scores.items():
            rows.append({"origin": o, "target_edition": EDITIONS[EDITIONS.index(o) + 1], "method": name, "n_clusters": len(te), **_metrics(s, y)})
            preds.append(pd.DataFrame({"origin": o, "cluster": te["cluster"].to_numpy(), "method": name, "score": s, "y": y}))
    res = pd.DataFrame(rows)
    P = pd.concat(preds, ignore_index=True)
    # bootstrap: pooled precision@20 averaged over test origins, model minus best baseline (by point estimate)
    base_names = ["frequency", "growth", "host_past_emergence", "v3_text_novelty"]
    mean = res.groupby("method")["precision_at_20"].mean()
    best_base = mean[base_names].idxmax()
    ci = {}
    for mname in models():
        diffs = []
        for _ in range(n_boot):
            vals = []
            for o in test_origins:
                g = P[P.origin == o]
                idx = rng.integers(0, g["cluster"].nunique(), g["cluster"].nunique())
                cl = np.sort(g["cluster"].unique())[idx]
                a = g[g.method == mname].set_index("cluster").loc[cl]
                b = g[g.method == best_base].set_index("cluster").loc[cl]
                vals.append(_prec(a["score"].to_numpy(), a["y"].to_numpy()) - _prec(b["score"].to_numpy(), b["y"].to_numpy()))
            diffs.append(np.mean(vals))
        d = np.array(diffs)
        ci[mname] = {"vs": best_base, "diff_point": float(mean[mname] - mean[best_base]), "ci_low": float(np.quantile(d, .025)),
                     "ci_high": float(np.quantile(d, .975))}
    promoted = [m for m, c in ci.items() if c["ci_low"] > 0]
    return {"table": res, "preds": P, "ci": ci, "best_baseline": best_base, "promoted": promoted}
