"""Dynamic staffing patterns: within-sector occupation shares over time (OEWS sector tables 2021, 2022, 2023, 2025).

Model: log share drift d_oj = lambda x (log s_oj,b - log s_oj,a) / (b - a), shrunk toward 0 by lambda in [0, 1];
shares re-normalised within each sector. lambda is chosen on an inner split (2021->2022 predicts 2023) and the
model is tested out of sample (2022->2023 drift predicts 2025) against static 2023 shares and sector-average drift.
Promotion rule (VALIDATION_PROTOCOL): used in the baseline only if its 2025 error beats static shares with a
bootstrap 95% CI excluding zero. Class E (estimated here); the 2025 test includes early generative-AI years, so a
promoted drift could carry some AI effect - reported as a limitation."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

YEARS = (2021, 2022, 2023, 2025)
FLOOR = 1.0  # jobs; avoid log(0) for cells that appear/disappear


def load(proc: Path, sectors: list[str], socs: list[str]) -> dict[int, pd.DataFrame]:
    out = {}
    for y in YEARS:
        d = pd.read_csv(proc / f"oews_sector_{y}.csv", dtype={"sector": str})
        out[y] = d.pivot_table(index="soc", columns="sector", values="employment", aggfunc="sum").reindex(
            index=socs, columns=sectors).fillna(0.0)
    return out


def shares(E: pd.DataFrame) -> pd.DataFrame:
    return (E + FLOOR) / (E + FLOOR).sum(axis=0)


def drift(Ea: pd.DataFrame, Eb: pd.DataFrame, ya: int, yb: int) -> pd.DataFrame:
    return (np.log(shares(Eb)) - np.log(shares(Ea))) / (yb - ya)


def project(Eb: pd.DataFrame, d: pd.DataFrame, years: float, lam: float) -> pd.DataFrame:
    s = shares(Eb) * np.exp(lam * d * years)
    return s / s.sum(axis=0)


def error(pred_share: pd.DataFrame, E_true: pd.DataFrame) -> np.ndarray:
    """Per-cell absolute employment error when predicted shares are applied to the true sector totals."""
    tot = E_true.sum(axis=0)
    return np.abs(pred_share * tot - E_true).to_numpy()


def _drift_variant(Ea: pd.DataFrame, Eb: pd.DataFrame, ya: int, yb: int, kind: str) -> pd.DataFrame:
    """kind: cell (raw), cell_big (cells >= MIN_CELL jobs in both years, clipped), occupation (national share drift
    applied in every sector), major_group (cell drift averaged within SOC major group and sector)."""
    d = drift(Ea, Eb, ya, yb)
    if kind == "cell":
        return d
    if kind == "cell_big":
        ok = (Ea >= MIN_CELL) & (Eb >= MIN_CELL)
        return d.where(ok, 0.0).clip(-CLIP, CLIP)
    if kind == "occupation":
        na, nb = Ea.sum(axis=1) + FLOOR, Eb.sum(axis=1) + FLOOR
        do = (np.log(nb / nb.sum()) - np.log(na / na.sum())) / (yb - ya)
        do = do.where((Ea.sum(axis=1) >= MIN_CELL) & (Eb.sum(axis=1) >= MIN_CELL), 0.0).clip(-CLIP, CLIP)
        return pd.DataFrame(np.repeat(do.to_numpy()[:, None], Ea.shape[1], 1), index=Ea.index, columns=Ea.columns)
    if kind == "major_group":
        ok = (Ea >= MIN_CELL) & (Eb >= MIN_CELL)
        w = Eb.where(ok, 0.0)
        grp = Ea.index.str[:2]
        num = (d.where(ok, 0.0) * w).groupby(grp).transform("sum")
        den = w.groupby(grp).transform("sum")
        return (num / den.replace(0, np.nan)).fillna(0.0).clip(-CLIP, CLIP)
    raise ValueError(kind)


# Drift windows start in 2022: 2021 is COVID-depressed for leisure and hospitality (bartenders +56% 2021->2025),
# so a 2021 start would extrapolate the recovery. lambda is still chosen on 2021->2022 => 2023 (the only earlier pair).
START = 2022
KINDS = ("cell", "cell_big", "occupation", "major_group")
MIN_CELL, CLIP = 1000.0, 0.15


def backtest(E: dict[int, pd.DataFrame], n_boot: int = 1000, seed: int = 0) -> dict:
    lams = np.linspace(0, 1, 21)
    tot23, tot25 = E[2023].to_numpy().sum(), E[2025].to_numpy().sum()
    models, lam_by, inner_by = {"static_2023": shares(E[2023])}, {"static_2023": 0.0}, {}
    for k in KINDS:
        d_in = _drift_variant(E[2021], E[2022], 2021, 2022, k)
        inner = np.array([error(project(E[2022], d_in, 1, l), E[2023]).sum() for l in lams]) / tot23
        lam = float(lams[int(np.argmin(inner))])
        inner_by[k], lam_by[k] = inner, lam
        models[k] = project(E[2023], _drift_variant(E[START], E[2023], START, 2023, k), 2, lam)
    err = {k: error(v, E[2025]).sum(axis=1) for k, v in models.items()}
    rng = np.random.default_rng(seed)
    n = len(err["static_2023"])
    idx = [rng.integers(0, n, n) for _ in range(n_boot)]
    rows = []
    for k, e in err.items():
        r = {"model": k, "lambda": lam_by[k], "abs_error_share_of_jobs": float(e.sum() / tot25)}
        if k != "static_2023":
            a = np.array([(err["static_2023"][i].sum() - e[i].sum()) / tot25 for i in idx])
            r.update({"improvement_vs_static": float((err["static_2023"].sum() - e.sum()) / tot25),
                      "ci_low": float(np.quantile(a, 0.025)), "ci_high": float(np.quantile(a, 0.975))})
        rows.append(r)
    tab = pd.DataFrame(rows)
    cand = tab.dropna(subset=["ci_low"]).sort_values("abs_error_share_of_jobs").iloc[0]
    promoted = bool(cand["ci_low"] > 0 and cand["lambda"] > 0)
    return {"table": tab, "lambda": float(cand["lambda"]) if promoted else 0.0, "promoted": promoted,
            "promoted_model": cand["model"] if promoted else "static_2023",
            "inner_errors": {k: dict(zip(lams.round(2).tolist(), v.round(5).tolist())) for k, v in inner_by.items()}}


def shift_path(E: dict[int, pd.DataFrame], years: np.ndarray, lam: float, model: str) -> np.ndarray:
    """(T, no, ns) multipliers on 2025 staffing for the chosen model (1 = static). Drift from 2021->2025 (all data)."""
    if model == "static_2023" or lam == 0:
        return np.ones((len(years),) + E[2025].shape)
    d = _drift_variant(E[START], E[2025], START, 2025, model).to_numpy()
    return np.stack([np.exp(lam * d * (y - 2025)) for y in years])
