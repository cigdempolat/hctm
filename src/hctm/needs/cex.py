"""Engel (total-expenditure) elasticities from the BLS Consumer Expenditure Survey income-quintile tables.

Table 1101 gives mean annual spending by item for the five income quintiles. For each item k:
    log s_kqy = a_ky + e_k * log X_qy + u     (q quintile, y year, X total expenditure; year fixed effects)
estimated on 5 quintiles x the available years. Cross-sectional Engel curves (Prais & Houthakker tradition): they
mix income with household size, age and tastes that differ by quintile; a per-person variant divides spending by
average persons per consumer unit. Class E (estimated here). Not causal; standard errors from the 15-point fit.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

Q = ["all", "q1", "q2", "q3", "q4", "q5"]


def read_table(path: Path) -> pd.DataFrame:
    x = pd.read_excel(path, header=None)
    year = int(re.findall(r"(\d{4})", str(x.iloc[0, 0]))[-1])
    rows, item = [], None
    for _, r in x.iterrows():
        lab = str(r.iloc[0]).strip()
        if lab in ("Mean", "Share", "SE", "RSE") and item is not None:
            if lab == "Mean":
                vals = pd.to_numeric(r.iloc[1:7], errors="coerce").to_numpy()
                rows.append([item, *vals])
        elif lab not in ("nan", ""):
            item = lab
    df = pd.DataFrame(rows, columns=["item", *Q]).drop_duplicates("item", keep="first")
    df["year"] = year
    return df


def people(path: Path) -> pd.Series:
    x = pd.read_excel(path, header=None)
    r = x[x.iloc[:, 0].astype(str).str.strip() == "People"].iloc[0]
    return pd.Series(pd.to_numeric(r.iloc[1:7], errors="coerce").to_numpy(), index=Q)


def elasticities(paths: list[Path], per_person: bool = False) -> pd.DataFrame:
    tabs = []
    for p in paths:
        t = read_table(p)
        if per_person:
            n = people(p)
            t[Q] = t[Q] / n.to_numpy()
        tabs.append(t)
    d = pd.concat(tabs)
    tot = d[d["item"] == "Average annual expenditures"].set_index("year")[Q[1:]]
    out = []
    for item, g in d.groupby("item"):
        g = g.set_index("year")[Q[1:]]
        if len(g) < 2 or (g <= 0).any().any() or g.isna().any().any():
            continue
        yrs = g.index.intersection(tot.index)
        y = np.log(g.loc[yrs].to_numpy().ravel())
        x = np.log(tot.loc[yrs].to_numpy().ravel())
        fe = np.kron(np.eye(len(yrs)), np.ones((5, 1)))
        X = np.column_stack([fe, x])
        b, res, *_ = np.linalg.lstsq(X, y, rcond=None)
        e = y - X @ b
        s2 = e @ e / max(len(y) - X.shape[1], 1)
        se = float(np.sqrt(s2 * np.linalg.inv(X.T @ X)[-1, -1]))
        share = float((g.loc[yrs, Q[1:]].sum(axis=1) / tot.loc[yrs].sum(axis=1)).mean())
        out.append({"item": item, "elasticity": b[-1], "se": se, "budget_share": share, "n_years": len(yrs)})
    return pd.DataFrame(out).set_index("item").sort_values("elasticity")
