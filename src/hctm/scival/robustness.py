"""Ranking robustness of descriptive composites (Phase 10 attractiveness, Phase 11 durable value): recompute with
Dirichlet(2,...) random component weights and report top-k overlap and Spearman with the equal-weight ranking."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr


def composite(df: pd.DataFrame, cols: list[str], k: int = 20, n: int = 200, seed: int = 0) -> dict:
    R = np.column_stack([df[c].rank(pct=True).to_numpy() for c in cols])
    base = R.mean(1)
    top = set(np.argsort(-base)[:k])
    rng = np.random.default_rng(seed)
    ov, rho = [], []
    for _ in range(n):
        s = R @ rng.dirichlet([2.0] * len(cols))
        ov.append(len(top & set(np.argsort(-s)[:k])) / k)
        rho.append(spearmanr(base, s).correlation)
    return {"k": k, "top_k_overlap_mean": float(np.mean(ov)), "top_k_overlap_p10": float(np.quantile(ov, 0.1)),
            "spearman_mean": float(np.mean(rho)), "spearman_p10": float(np.quantile(rho, 0.1))}
