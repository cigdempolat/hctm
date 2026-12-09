"""O*NET skill, knowledge, technology and education data for three vintages (20.1 Oct 2015, 25.1 Nov 2020,
31.0 2026). Skills keep the same 35 element IDs across vintages (31.0 splits them into 'essential' 2.A and
'transferable' 2.B files); knowledge has 33 areas. Values are aggregated from O*NET-SOC (8-digit) to SOC
detailed occupations (7 characters) by mean."""
from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

RL_YEARS = {1: 0, 2: 0, 3: 1, 4: 1, 5: 2, 6: 4, 7: 5, 8: 6, 9: 7, 10: 8, 11: 9, 12: 11}  # X: years after high school


def _csv(z: zipfile.ZipFile, name: str) -> pd.DataFrame:
    return pd.read_csv(z.open(next(n for n in z.namelist() if n.endswith("/" + name))))


def _xl(z: zipfile.ZipFile, name: str) -> pd.DataFrame:
    return pd.read_excel(z.open(next(n for n in z.namelist() if n.endswith("/" + name))))


def _wide(d: pd.DataFrame, scale: str) -> pd.DataFrame:
    d = d[d["Scale ID"] == scale].copy()
    d["soc"] = d["O*NET-SOC Code"].str[:7]
    return d.groupby(["soc", "Element ID"])["Data Value"].mean().unstack()


def element_names(manual: Path) -> dict[str, str]:
    """Element ID -> 'ID name' using O*NET 31.0 names (older vintages renamed a few, e.g. Clerical -> Administrative)."""
    z = zipfile.ZipFile(manual / "db_31_0_csv.zip")
    d = pd.concat([_csv(z, "essential_skills.csv"), _csv(z, "transferable_skills.csv"), _csv(z, "knowledge.csv")])
    n = d.drop_duplicates("Element ID").set_index("Element ID")["Element Name"]
    return {k: f"{k} {v}" for k, v in n.items()}


def profiles(manual: Path, version: str) -> dict[str, pd.DataFrame]:
    """Return {'IM': soc x element importance (1-5), 'LV': soc x element level (0-7)} for skills + knowledge,
    columns 'ID name' with 31.0 names, matched across vintages by element ID."""
    if version == "31.0":
        z = zipfile.ZipFile(manual / "db_31_0_csv.zip")
        d = pd.concat([_csv(z, "essential_skills.csv"), _csv(z, "transferable_skills.csv"), _csv(z, "knowledge.csv")])
    else:
        tag = version.replace(".", "_")
        z = zipfile.ZipFile(manual / f"db_{tag}_excel.zip")
        d = pd.concat([_xl(z, "Skills.xlsx"), _xl(z, "Knowledge.xlsx")])
    nm = element_names(manual)
    return {k: _wide(d, k).rename(columns=nm) for k in ("IM", "LV")}


def education_years(manual: Path) -> pd.Series:
    """Expected years of post-secondary education required (O*NET 31.0 RL distribution x RL_YEARS, X mapping)."""
    z = zipfile.ZipFile(manual / "db_31_0_csv.zip")
    e = _csv(z, "education.csv")
    e = e[e["Scale ID"] == "RL"].copy()
    e["soc"] = e["O*NET-SOC Code"].str[:7]
    e["years"] = e["Category"].astype(int).map(RL_YEARS)
    e["w"] = pd.to_numeric(e["Data Value"], errors="coerce").fillna(0)
    g = e.groupby(["O*NET-SOC Code", "soc"]).apply(lambda x: np.average(x["years"], weights=x["w"]) if x["w"].sum() > 0 else np.nan,
                                                   include_groups=False)
    return g.groupby(level="soc").mean().rename("education_years")


def technologies(manual: Path, version: str) -> pd.DataFrame:
    """soc, technology (commodity/element title), example, hot flag."""
    if version == "31.0":
        d = _csv(zipfile.ZipFile(manual / "db_31_0_csv.zip"), "software_skills.csv")
        d = d.rename(columns={"Element Name": "technology", "Workplace Example": "example"})
    else:
        d = _xl(zipfile.ZipFile(manual / f"db_{version.replace('.', '_')}_excel.zip"), "Technology Skills.xlsx")
        d = d.rename(columns={"Commodity Title": "technology", "Example": "example"})
    d["soc"] = d["O*NET-SOC Code"].str[:7]
    d["hot"] = d["Hot Technology"].eq("Y")
    return d[["soc", "technology", "example", "hot"]]


def tasks(manual: Path) -> pd.DataFrame:
    d = _csv(zipfile.ZipFile(manual / "db_31_0_csv.zip"), "task_statements.csv")
    d["soc"] = d["O*NET-SOC Code"].str[:7]
    return d.rename(columns={"Task ID": "task_id", "Task": "task"})[["soc", "task_id", "task"]]
