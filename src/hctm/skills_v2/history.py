"""Skill demand history on one occupation frame (SOC 2018, 6-digit).

Elements: O*NET skills, knowledge, abilities and generalised work activities (importance scale), vintages
20.1 (2015, SOC 2010 -> mapped to 2018 with the BLS crosswalk, averaged), 25.1 (2020) and 31.0 (2026).
Employment: OEWS 2012/2015 (SOC 2010, split equally across 2018 codes), 2020, 2025.
Demand index D_s(y, v) = sum_o e_o(y) w_os(v) / sum_o e_o(y), w = (importance - 1) / 4.
Change over a period = composition part (employment shift, profiles fixed) + intensity part (profile revision,
employment fixed at the end year): an exact split."""
from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from hctm.emerging.backtest import load_crosswalk, oews_old

XL = {"skills": "Skills.xlsx", "knowledge": "Knowledge.xlsx", "abilities": "Abilities.xlsx", "activities": "Work Activities.xlsx"}
CSV = {"skills": ["essential_skills.csv", "transferable_skills.csv"], "knowledge": ["knowledge.csv"], "abilities": ["abilities.csv"],
       "activities": ["work_activities.csv"]}
VINT_YEAR = {"20.1": 2015, "25.1": 2020, "31.0": 2025}


def _wide(d: pd.DataFrame) -> pd.DataFrame:
    d = d[d["Scale ID"] == "IM"].copy()
    d["soc"] = d["O*NET-SOC Code"].str[:7]
    return d.groupby(["soc", "Element ID"])["Data Value"].mean().unstack()


def profiles(man: Path, version: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Importance (occupation x element) and an element table (id, name, domain)."""
    parts, names = [], []
    if version == "31.0":
        z = zipfile.ZipFile(man / "db_31_0_csv.zip")
        for dom, fs in CSV.items():
            for f in fs:
                d = pd.read_csv(z.open(f"db_31_0_csv/{f}"))
                parts.append(_wide(d))
                names.append(d.drop_duplicates("Element ID")[["Element ID", "Element Name"]].assign(domain=dom))
    else:
        z = zipfile.ZipFile(man / f"db_{version.replace('.', '_')}_excel.zip")
        for dom, f in XL.items():
            d = pd.read_excel(z.open(f"db_{version.replace('.', '_')}_excel/{f}"))
            parts.append(_wide(d))
            names.append(d.drop_duplicates("Element ID")[["Element ID", "Element Name"]].assign(domain=dom))
    IM = pd.concat(parts, axis=1)
    IM = IM.loc[:, ~IM.columns.duplicated()]
    el = pd.concat(names).drop_duplicates("Element ID").set_index("Element ID")
    return IM, el


def to_2018(IM10: pd.DataFrame, cw: pd.DataFrame) -> pd.DataFrame:
    m = cw[["old_code", "new_code"]].drop_duplicates()
    m = m[m["old_code"].isin(IM10.index)]
    out = IM10.loc[m["old_code"]].set_axis(m["new_code"].to_numpy()).groupby(level=0).mean()
    return out


def emp_to_2018(e10: pd.Series, cw: pd.DataFrame) -> pd.Series:
    m = cw[["old_code", "new_code"]].drop_duplicates()
    k = m.groupby("old_code")["new_code"].transform("size")
    m = m.assign(e=m["old_code"].map(e10) / k).dropna()
    return m.groupby("new_code")["e"].sum()


def load_all(root: Path) -> dict:
    man = root / "data" / "raw" / "manual"
    proc = root / "data" / "raw" / "processed"
    cw = load_crosswalk(man / "soc_2010_to_2018_crosswalk.xlsx")
    IM, els = {}, []
    for v in VINT_YEAR:
        p, el = profiles(man, v)
        IM[v] = to_2018(p, cw) if v == "20.1" else p
        els.append(el)
    el = pd.concat(els)
    el = el[~el.index.duplicated(keep="last")]
    emp, wage = {}, {}
    for y in (2012, 2015):
        o = oews_old(man, y).dropna(subset=["emp"]).drop_duplicates("soc").set_index("soc")
        emp[y] = emp_to_2018(o["emp"], cw)
        wage[y] = (np.log(o["wage"]).pipe(lambda s: emp_to_2018(s * 0 + 1, cw) * 0) if False else None)
    for y in (2020, 2025):
        o = pd.read_csv(proc / f"oews_national_{y}.csv").dropna(subset=["employment"]).drop_duplicates("soc").set_index("soc")
        emp[y] = o["employment"]
        wage[y] = o["median_wage"]
    o15 = oews_old(man, 2015).dropna().drop_duplicates("soc").set_index("soc")
    m = cw[["old_code", "new_code"]].drop_duplicates()
    wage[2015] = m.assign(w=m["old_code"].map(o15["wage"])).dropna().groupby("new_code")["w"].mean()
    common_el = sorted(set.intersection(*(set(x.columns) for x in IM.values())))
    frame = sorted(set.intersection(*(set(x.index) for x in IM.values()), *(set(e.index) for e in emp.values())))
    return {"IM": {v: x.loc[frame, common_el] for v, x in IM.items()}, "emp": {y: e.reindex(frame).fillna(0) for y, e in emp.items()},
            "wage": wage, "elements": el.loc[common_el], "frame": frame}


def demand(W: pd.DataFrame, e: pd.Series) -> pd.Series:
    return (W.T @ e) / e.sum()


def table(h: dict) -> pd.DataFrame:
    W = {v: ((x - 1) / 4).clip(0, 1) for v, x in h["IM"].items()}
    e = h["emp"]
    out = pd.DataFrame(index=W["31.0"].columns)
    out["D2012_v20"] = demand(W["20.1"], e[2012])
    out["D2015_v20"] = demand(W["20.1"], e[2015])
    out["D2020_v20"] = demand(W["20.1"], e[2020])
    out["D2020_v25"] = demand(W["25.1"], e[2020])
    out["D2025_v25"] = demand(W["25.1"], e[2025])
    out["D2025_v31"] = demand(W["31.0"], e[2025])
    out["dA_total"] = out["D2020_v25"] - out["D2015_v20"]
    out["dA_comp"] = out["D2020_v20"] - out["D2015_v20"]
    out["dA_int"] = out["D2020_v25"] - out["D2020_v20"]
    out["dB_total"] = out["D2025_v31"] - out["D2020_v25"]
    out["dB_comp"] = out["D2025_v25"] - out["D2020_v25"]
    out["dB_int"] = out["D2025_v31"] - out["D2025_v25"]
    out["comp_mom_pre_A"] = out["D2015_v20"] - out["D2012_v20"]
    return out.join(h["elements"])
