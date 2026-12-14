"""Household budget accounting from the CEX income-quintile tables (2023-2025): major spending categories sum to total expenditure
(residual category 'other' closes the identity). Income effects use Engel elasticities estimated on earlier years only when hindcasting.
No income model exists in HCTM for displaced households, so income changes are a SWEEP (parameter grid), never a point forecast."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from hctm.needs import cex as CX

MAJOR = ["Food", "Housing", "Apparel and services", "Transportation", "Healthcare", "Entertainment", "Personal care products and services",
         "Education", "Tobacco products and smoking supplies", "Alcoholic beverages"]
Q = ["q1", "q2", "q3", "q4", "q5"]


def tables(root: Path, years=(2023, 2024, 2025)):
    out = {}
    for y in years:
        p = root / "data/raw/manual" / f"cu-income-quintiles-before-taxes-{y}.xlsx"
        if p.exists():
            out[y] = CX.read_table(p).set_index("item")
    return out


def spend(t: pd.DataFrame, q: str) -> pd.Series:
    tot = float(t.loc["Average annual expenditures", q])
    s = pd.Series({k: float(t.loc[k, q]) for k in MAJOR if k in t.index})
    s["other"] = tot - s.sum()
    return s


def elasticities_from(tabs: dict) -> pd.Series:
    d = []
    for y, t in tabs.items():
        r = t.reset_index()
        r["year"] = y
        d.append(r)
    d = pd.concat(d)
    tot = d[d["item"] == "Average annual expenditures"].set_index("year")[Q]
    out = {}
    yrs = sorted(tabs)
    for item in MAJOR:
        g = d[d["item"] == item].set_index("year")[Q].loc[yrs]
        y = np.log(g.to_numpy().ravel()); x = np.log(tot.loc[yrs].to_numpy().ravel())
        fe = np.kron(np.eye(len(yrs)), np.ones((5, 1)))
        b = np.linalg.lstsq(np.column_stack([fe, x]), y, rcond=None)[0]
        out[item] = b[-1]
    return pd.Series(out)


def predict(prev: pd.Series, total_new: float, eps: pd.Series | None) -> pd.Series:
    """Spending by category after total expenditure moves from prev.sum() to total_new. eps=None: proportional (every item grows alike)."""
    ratio = total_new / prev.sum()
    new = prev.copy()
    for k in prev.index:
        e = 1.0 if (eps is None or k not in eps.index) else float(eps[k])
        new[k] = prev[k] * ratio ** e
    new["other"] = prev["other"] * ratio ** 1.0 if "other" in prev.index else 0
    return new * (total_new / new.sum())      # close the identity exactly


def income_elasticity_of_expenditure(tabs: dict) -> float:
    rows = []
    for y, t in tabs.items():
        for q in Q:
            rows.append((y, q, np.log(float(t.loc["Income before taxes", q])), np.log(float(t.loc["Average annual expenditures", q]))))
    d = pd.DataFrame(rows, columns=["y", "q", "li", "lx"])
    yrs = sorted(d.y.unique())
    fe = np.column_stack([(d.y == y).astype(float) for y in yrs])
    b = np.linalg.lstsq(np.column_stack([fe, d.li]), d.lx, rcond=None)[0]
    return float(b[-1])


def sweep(t25: pd.Series | pd.DataFrame, tabs: dict, eps: pd.Series, eta: float, grid=(-0.5, -0.3, -0.1, 0.0)) -> pd.DataFrame:
    t = tabs[max(tabs)]
    rows = []
    for q in Q:
        base = spend(t, q)
        for d in grid:
            tot_new = base.sum() * (1 + d) ** eta
            new = predict(base, tot_new, eps)
            for k in base.index:
                rows.append({"quintile": q, "income_change": d, "category": k, "spend_base": base[k], "spend_new": new[k],
                             "share_base": base[k] / base.sum(), "share_new": new[k] / new.sum(), "total_new": tot_new})
    return pd.DataFrame(rows)
