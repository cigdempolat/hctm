"""Temporal occupational cluster tracking. At origin edition t the embedder is fitted on definitions of editions <= t
only, edition t is clustered (HDBSCAN on a 50-d projection; noise points join the nearest cluster centroid), and
earlier/later editions are assigned to the nearest centroid, so clusters are followed through time without using
future text to define them."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import HDBSCAN
from sklearn.decomposition import PCA
from sklearn.preprocessing import normalize

from hctm.emerging_v2.embed import Embedder, max_sim

TECH = r"\b(electronic|computer|automatic|numerical[- ]control|tape[- ]control|plastic|synthetic|laser|nuclear|radar|" \
       r"television|data[- ]processing|program|semiconductor|transistor|digital|x-ray|radio|diesel|air-conditioning)\w*"


def fit(df: pd.DataFrame, origin: int, emb_kind: str = "auto", min_cluster_size: int = 12, seed: int = 0,
        method: str = "kmeans", per_cluster: int = 40) -> dict:
    """method 'hdbscan' (leaf selection) or 'kmeans' (spherical k-means, k = entries / per_cluster). With the LSA
    fallback, HDBSCAN labels 76-83% of entries as noise and finds 37-51 clusters (VALIDATION_LOG), too coarse for
    ranking; k-means is therefore the default until sentence embeddings are available, and HDBSCAN is re-tested then."""
    hist = df[df.edition <= origin]
    emb = Embedder(emb_kind, seed=seed).fit(hist["definition"].tolist())
    cur = df[df.edition == origin]
    X = emb.encode(cur["definition"].tolist())
    Z = normalize(PCA(50, random_state=seed).fit_transform(X)) if X.shape[1] > 50 else X
    if method == "hdbscan":
        # 'leaf' selection: the finest stable clusters (excess-of-mass selection merges almost everything here)
        lab = HDBSCAN(min_cluster_size=min_cluster_size, min_samples=5, cluster_selection_method="leaf").fit_predict(Z)
    else:
        from sklearn.cluster import KMeans
        lab = KMeans(max(10, len(cur) // per_cluster), n_init=3, random_state=seed).fit_predict(Z)
    noise = float((lab == -1).mean())
    ids = sorted(set(lab) - {-1})
    C = normalize(np.vstack([X[lab == k].mean(0) for k in ids]))
    _, nearest = max_sim(X, C)
    lab = np.where(lab == -1, np.array(ids)[nearest], lab)
    remap = {k: i for i, k in enumerate(ids)}
    lab = np.array([remap[k] for k in lab])
    C = normalize(np.vstack([X[lab == k].mean(0) for k in range(len(ids))]))
    return {"emb": emb, "C": C, "origin": origin, "labels": pd.Series(lab, index=cur.index), "n_clusters": len(ids),
            "noise_share": noise}


def assign(fit_: dict, rows: pd.DataFrame) -> pd.Series:
    if not len(rows):
        return pd.Series(dtype=int)
    _, a = max_sim(fit_["emb"].encode(rows["definition"].tolist()), fit_["C"])
    return pd.Series(a, index=rows.index)


def features(df: pd.DataFrame, f: dict, editions: tuple) -> pd.DataFrame:
    """Cluster features at origin t (only editions <= t used)."""
    t = f["origin"]
    i = editions.index(t)
    k = f["n_clusters"]
    cur = df[df.edition == t].assign(c=f["labels"])
    out = pd.DataFrame(index=range(k))
    out["size"] = cur.groupby("c").size().reindex(out.index, fill_value=0)
    out["new_t"] = cur[cur.status == "new"].groupby("c").size().reindex(out.index, fill_value=0)
    out["new_share_t"] = out["new_t"] / out["size"].clip(lower=1)
    out["industry_diversity"] = cur.groupby("c")["industry"].nunique().reindex(out.index, fill_value=0) / out["size"].clip(lower=1)
    out["n_industries"] = cur.groupby("c")["industry"].nunique().reindex(out.index, fill_value=0)
    out["tech_share"] = cur["definition"].str.contains(TECH, case=False, regex=True).groupby(cur["c"]).mean().reindex(out.index, fill_value=0)
    Xc = f["emb"].encode(cur["definition"].tolist())
    if i >= 1:
        prev = df[df.edition == editions[i - 1]]
        a = assign(f, prev)
        out["size_prev"] = a.value_counts().reindex(out.index, fill_value=0)
        Xp = f["emb"].encode(prev["definition"].tolist())
        cp = pd.DataFrame(Xp).groupby(a.to_numpy()).mean()
        cc = pd.DataFrame(Xc).groupby(cur["c"].to_numpy()).mean()
        num = (cc * cp.reindex(cc.index)).sum(1)
        den = np.linalg.norm(cc, axis=1) * np.linalg.norm(cp.reindex(cc.index).fillna(0), axis=1)
        out["drift"] = (1 - num / np.where(den > 0, den, np.nan)).reindex(out.index).fillna(1.0)
    else:
        out["size_prev"], out["drift"] = np.nan, np.nan
    out["growth"] = np.log((out["size"] + 1) / (out["size_prev"] + 1))
    if i >= 2:
        pp = df[df.edition == editions[i - 2]]
        sp = assign(f, pp).value_counts().reindex(out.index, fill_value=0)
        out["accel"] = out["growth"] - np.log((out["size_prev"] + 1) / (sp + 1))
    else:
        out["accel"] = np.nan
    out["log_size"] = np.log1p(out["size"])
    return out


def target(df: pd.DataFrame, f: dict, nxt: int, restrict_major: list | None = None) -> pd.Series:
    rows = df[(df.edition == nxt) & (df.status == "new")]
    if restrict_major:
        rows = rows[rows["major"].isin(restrict_major)]
    return assign(f, rows).value_counts().reindex(range(f["n_clusters"]), fill_value=0)
