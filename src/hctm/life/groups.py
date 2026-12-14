"""ATUS person-days by labour-market group: employed full-time, employed part-time, unemployed (layoff or looking), retired (proxy: not in
the labour force, age 65+), other not in the labour force (students, carers, disabled, ...). Self-employed workers are NOT identifiable in the
ATUS Activity Summary file (class of worker needs the CPS linkage), so that group is reported as unavailable, not imputed.
Unemployed time is kept apart from leisure: an unemployed person's leisure is not the same as an employed person's leisure."""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.needs import atus as AT

GROUPS = ["employed_full_time", "employed_part_time", "unemployed", "retired_proxy", "other_not_in_labour_force"]
UNAVAILABLE = {"self_employed": "class of worker is not in the ATUS Activity Summary file (needs the ATUS-CPS linkage); not imputed"}


def assign(df: pd.DataFrame) -> pd.Series:
    g = pd.Series("other_not_in_labour_force", index=df.index)
    emp = df.TELFS.isin([1, 2])
    g[emp & (df.TRDPFTPT == 1)] = "employed_full_time"
    g[emp & (df.TRDPFTPT != 1)] = "employed_part_time"
    g[df.TELFS.isin([3, 4])] = "unemployed"
    g[(df.TELFS == 5) & (df.TEAGE >= 65)] = "retired_proxy"
    return g


def prepare(zip_path) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = AT.load(zip_path)
    broad, sub = AT.categorize(df)
    df = df[["TUYEAR", "TELFS", "TRDPFTPT", "TEAGE", "w"]].copy()
    df["group"] = assign(df)
    return df, broad


def group_days(df: pd.DataFrame, broad: pd.DataFrame, years) -> tuple[pd.DataFrame, pd.Series]:
    m = df.TUYEAR.isin(years) & (df.TEAGE >= 15)
    w = df.loc[m, "w"]
    b = broad[m]
    days = b.mul(w, axis=0).groupby(df.loc[m, "group"]).sum().div(w.groupby(df.loc[m, "group"]).sum(), axis=0)
    shares = w.groupby(df.loc[m, "group"]).sum() / w.sum()
    return days.reindex(GROUPS), shares.reindex(GROUPS)


def identity_error(days: pd.DataFrame) -> float:
    return float((days.sum(axis=1) - 1440).abs().max())
