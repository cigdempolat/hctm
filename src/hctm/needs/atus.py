"""ATUS 2003-2024 microdata (Activity Summary file): time-use history, leisure Engel curves, hindcast.

Categories follow the BLS published tables (travel is assigned to the activity it serves; mail and e-mail are moved
from household management to 'phone_mail'), so the 2024 figures can be checked against the BLS release.

Leisure Engel curves (after Aguiar, Bils, Charles & Hurst 2021, JPE): the marginal share beta_k of total time T spent
on activity k is the slope of a_k on T across demographic-day cells with year fixed effects (cell means reduce the
single-day diary noise). Because the a_k sum to T, the betas sum to 1. Elasticity eps_k = beta_k * mean(T) / mean(a_k).
This is an approximation of their method (they also instrument total leisure); it is labelled E (estimated here).

Hindcast (no leakage): Engel shares are estimated on 2003-2007 only; given the observed change in the total between
2003-07 and 2015-19, each rule predicts the change in every component; scored against the observed changes.
Rules: 'none' (no change), 'proportional' (HCTM default: change split by base shares), 'engel' (marginal shares),
'trend_2003_07' (each component's 2003-07 linear trend extrapolated; baseline).
"""
from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

BROAD = {  # tier-1 code -> HCTM category
    "01": "personal_care", "02": "household", "03": "care_household", "04": "care_nonhousehold", "05": "work",
    "06": "education", "07": "purchasing", "08": "purchasing", "09": "purchasing", "10": "purchasing",
    "11": "eating", "12": "leisure", "13": "leisure", "14": "civic", "15": "civic", "16": "phone_mail",
    "50": "other",
}
MAIL = ("020903", "020904", "020905")
LEISURE = {  # 6-digit prefix -> leisure sub-activity (checked in order; first match wins)
    "120303": "tv", "120304": "tv", "120307": "games", "120308": "computer_leisure", "120312": "reading",
    "120301": "relaxing", "1201": "socializing", "1202": "socializing", "13": "sports", "1204": "events",
    "1812": "leisure_travel", "1813": "leisure_travel",
}
DEMOG = ["TESEX", "agegrp", "edu", "weekend"]


def load(zip_path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(zip_path) as z:
        name = next(n for n in z.namelist() if n.endswith(".dat"))
        df = pd.read_csv(z.open(name), low_memory=False)
    act = [c for c in df.columns if c.startswith("t") and c[1:].isdigit()]
    df[act] = df[act].astype("float32")
    df["w"] = np.where(df["TUYEAR"] == 2020, df["TU20FWGT"], df["TUFNWGTP"])
    df = df[df["w"] > 0].copy()
    df["agegrp"] = pd.cut(df["TEAGE"], [14, 24, 34, 44, 54, 64, 74, 120], labels=False)
    df["edu"] = pd.cut(df["PEEDUCA"], [0, 38, 39, 42, 50], labels=False)   # <HS, HS, some college, BA+
    df["weekend"] = df["TUDIARYDAY"].isin([1, 7]).astype(int)
    return df


def categorize(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (broad minutes per person-day, leisure sub-activity minutes)."""
    act = [c for c in df.columns if c.startswith("t") and c[1:].isdigit()]
    broad = pd.DataFrame(0.0, index=df.index, columns=sorted(set(BROAD.values())))
    sub = pd.DataFrame(0.0, index=df.index, columns=sorted(set(LEISURE.values()) | {"other_leisure"}))
    for c in act:
        code = c[1:]
        t1 = code[:2] if code[:2] != "18" else code[2:4]
        cat = "phone_mail" if code in MAIL else BROAD.get(t1, "other")
        broad[cat] += df[c]
        if cat == "leisure":
            k = next((v for p, v in LEISURE.items() if code.startswith(p)), "other_leisure")
            sub[k] += df[c]
    return broad, sub


def annual(df: pd.DataFrame, parts: pd.DataFrame) -> pd.DataFrame:
    w = df["w"]
    return parts.mul(w, axis=0).groupby(df["TUYEAR"]).sum().div(w.groupby(df["TUYEAR"]).sum(), axis=0)


def cells(df: pd.DataFrame, parts: pd.DataFrame, years) -> pd.DataFrame:
    m = df["TUYEAR"].isin(years)
    d = parts[m].mul(df.loc[m, "w"], axis=0)
    keys = [df.loc[m, k] for k in DEMOG + ["TUYEAR"]]
    num = d.groupby(keys).sum()
    den = df.loc[m, "w"].groupby(keys).sum()
    out = num.div(den, axis=0)
    out["cell_w"] = den
    return out.reset_index()


def engel(c: pd.DataFrame, comps: list[str]) -> pd.DataFrame:
    """Weighted cell regression a_k = alpha_year + beta_k T + e; returns beta, mean share, elasticity."""
    T = c[comps].sum(axis=1).to_numpy()
    Y = pd.get_dummies(c["TUYEAR"].astype(int), prefix="y", dtype=float).to_numpy()
    X = np.column_stack([Y, T])
    W = np.sqrt(c["cell_w"].to_numpy() / c["cell_w"].mean())
    rows = []
    for k in comps:
        b = np.linalg.lstsq(X * W[:, None], c[k].to_numpy() * W, rcond=None)[0]
        mT = np.average(T, weights=c["cell_w"])
        ma = np.average(c[k], weights=c["cell_w"])
        rows.append({"activity": k, "beta": b[-1], "mean_minutes": ma, "elasticity": b[-1] * mT / ma if ma > 0 else np.nan})
    return pd.DataFrame(rows).set_index("activity")


def hindcast(ann: pd.DataFrame, comps: list[str], beta: pd.Series, a=(2003, 2007), b=(2015, 2019)) -> pd.DataFrame:
    A = ann.loc[a[0]:a[1], comps].mean()
    B = ann.loc[b[0]:b[1], comps].mean()
    dT = B.sum() - A.sum()
    yrs = np.arange(a[0], a[1] + 1)
    slope = pd.Series({k: np.polyfit(yrs, ann.loc[a[0]:a[1], k].to_numpy(), 1)[0] for k in comps})
    gap = (b[0] + b[1]) / 2 - (a[0] + a[1]) / 2
    pred = pd.DataFrame({"observed": B - A, "none": 0.0, "proportional": dT * A / A.sum(),
                         "engel": dT * beta.reindex(comps) / beta.reindex(comps).sum(),
                         "trend_2003_07": slope * gap})
    return pred


def score(pred: pd.DataFrame) -> pd.Series:
    return pd.Series({r: float(np.sqrt(((pred[r] - pred["observed"]) ** 2).mean())) for r in pred.columns if r != "observed"})
