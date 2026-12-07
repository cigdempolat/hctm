"""Variance-based (Sobol) sensitivity analysis.

Sampling: two Sobol quasi-random matrices A, B (N x D) on the unit cube, mapped to parameter ranges; AB_i = A with
column i from B. Estimators (Saltelli et al. 2010):
    first order  S_i  = mean(f(B) (f(AB_i) - f(A))) / Var(f)      share of variance explained by x_i alone
    total        ST_i = mean((f(A) - f(AB_i))^2) / (2 Var(f))     share involving x_i, including interactions
Bootstrap over rows gives confidence intervals. Cost: N (D + 2) model runs.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import qmc


def sample(bounds: dict, n: int, seed: int = 0) -> dict:
    names = list(bounds)
    d = len(names)
    U = qmc.Sobol(2 * d, scramble=True, seed=seed).random(n)
    lo = np.array([bounds[k][0] for k in names])
    hi = np.array([bounds[k][1] for k in names])
    A, B = lo + U[:, :d] * (hi - lo), lo + U[:, d:] * (hi - lo)
    AB = []
    for i in range(d):
        m = A.copy()
        m[:, i] = B[:, i]
        AB.append(m)
    return {"names": names, "A": A, "B": B, "AB": AB}


def stacked(s: dict) -> np.ndarray:
    """All parameter rows to evaluate, in the order A, B, AB_1..AB_D."""
    return np.vstack([s["A"], s["B"], *s["AB"]])


def indices(s: dict, y: np.ndarray, n_boot: int = 500, seed: int = 0) -> pd.DataFrame:
    n, d = len(s["A"]), len(s["names"])
    fA, fB = y[:n], y[n:2 * n]
    fAB = y[2 * n:].reshape(d, n)

    def est(idx):
        a, b, ab = fA[idx], fB[idx], fAB[:, idx]
        v = np.var(np.r_[a, b])
        return (np.mean(b * (ab - a), axis=1) / v, 0.5 * np.mean((a - ab) ** 2, axis=1) / v)
    S1, ST = est(np.arange(n))
    rng = np.random.default_rng(seed)
    bs = [est(rng.integers(0, n, n)) for _ in range(n_boot)]
    b1, bt = np.array([x[0] for x in bs]), np.array([x[1] for x in bs])
    return pd.DataFrame({"S1": S1, "S1_low": np.quantile(b1, 0.025, axis=0), "S1_high": np.quantile(b1, 0.975, axis=0),
                         "ST": ST, "ST_low": np.quantile(bt, 0.025, axis=0), "ST_high": np.quantile(bt, 0.975, axis=0)},
                        index=s["names"]).sort_values("ST", ascending=False)


def ishigami(X: np.ndarray, a: float = 7.0, b: float = 0.1) -> np.ndarray:
    """Standard test function with known indices: S1 = (0.314, 0.442, 0), ST = (0.558, 0.442, 0.244)."""
    return np.sin(X[:, 0]) + a * np.sin(X[:, 1]) ** 2 + b * X[:, 2] ** 4 * np.sin(X[:, 0])
