"""Meaningful-change detection for time series (versus routine fluctuation).

New observation: robust z = (change - median past change) / (1.4826 * MAD of past changes), using log changes for
positive series; meaningful if |z| >= z_crit (default 3.5, Iglewicz-Hoaglin). Revision: a value already held
changed by more than rel_tol (default 0.5%) between two vintages of the same series.
Validated by replaying history: the detector should flag known shocks (2009 recession, 2020 pandemic) and few
routine years."""
from __future__ import annotations

import numpy as np
import pandas as pd


def robust_z(history: pd.Series, new_value: float, log: bool = True, min_n: int = 6) -> float:
    h = history.dropna()
    if len(h) < min_n:
        return np.nan
    x = np.log(h) if log and (h > 0).all() and new_value > 0 else h
    d = np.diff(x.to_numpy())
    step = (np.log(new_value) if log and (h > 0).all() and new_value > 0 else new_value) - x.iloc[-1]
    med, mad = np.median(d), np.median(np.abs(d - np.median(d)))
    return float((step - med) / (1.4826 * mad)) if mad > 0 else np.nan


def replay(series: pd.Series, z_crit: float = 3.5, min_n: int = 6, log: bool = True) -> pd.DataFrame:
    """Feed a series one observation at a time; return z and the meaningful flag for each new point."""
    s = series.dropna().sort_index()
    rows = []
    for i in range(min_n, len(s)):
        z = robust_z(s.iloc[:i], s.iloc[i], log=log, min_n=min_n)
        rows.append({"period": s.index[i], "value": s.iloc[i], "z": z, "meaningful": bool(abs(z) >= z_crit) if np.isfinite(z) else False})
    return pd.DataFrame(rows)


def revisions(old: pd.Series, new: pd.Series, rel_tol: float = 0.005) -> pd.DataFrame:
    common = old.index.intersection(new.index)
    d = pd.DataFrame({"old": old[common], "new": new[common]})
    d["rel_change"] = d["new"] / d["old"] - 1
    d["meaningful"] = d["rel_change"].abs() > rel_tol
    added = new.index.difference(old.index)
    return d, list(added)
