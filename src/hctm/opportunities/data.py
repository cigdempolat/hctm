"""Industry panel for Phase 10: BLS EP industry output/employment history and projections (176 industries),
BDS business dynamics by sector, BEA 2025 cost structure by sector.

EP series numbers (inferred from the files' magnitudes and the BLS layout; checked: series 1 / series 2 * 100 =
series 3 for every row): 1 nominal output $M, 2 real output (chained 2017 $M), 3 output price index (2017=100),
4 employment (thousand jobs), 5 hours (millions). EP separates state/local government schools and hospitals
(sectors 171-172), so its jobs per $ of output do not have the OEWS/BEA scope mismatch found in Phase 9b.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from hctm.labor_v2 import model as M

NONMARKET = set(range(169, 177))   # government and nonemployment industries: excluded from opportunities


def stubs(proc: Path) -> pd.DataFrame:
    s = pd.read_excel(proc / "ep_industry_SectorPlan2035.xlsx", "Stubs")
    s.columns = ["ep", "summary", "naics", "title"]
    s = s[pd.to_numeric(s["ep"], errors="coerce").between(1, 176)].copy()
    s["ep"] = s["ep"].astype(int)
    s["naics"] = s["naics"].astype(str)
    s["sector"] = s.apply(lambda r: _sector(r["naics"], r["ep"]), axis=1)
    return s[["ep", "naics", "title", "sector"]]


def _sector(naics: str, ep: int) -> str:
    if ep in NONMARKET or naics.strip() in ("—", "-", "nan"):
        return "99"
    n2 = naics.split(",")[0].strip()[:2]
    for k in ("31", "32", "33"):
        if n2 == k:
            return "31-33"
    if n2 in ("44", "45"):
        return "44-45"
    if n2 in ("48", "49"):
        return "48-49" if not naics.startswith("491") else "99"
    return n2


def series(proc: Path, f: str, sid: int) -> pd.DataFrame:
    d = pd.read_csv(proc / f)
    d = d[d["SERIESNUMBER"] == sid].drop(columns="SERIESNUMBER").set_index("SECTORNUMBER")
    d.columns = d.columns.astype(int)
    return d


def cagr(df: pd.DataFrame, a: int, b: int) -> pd.Series:
    return (df[b] / df[a]) ** (1 / (b - a)) - 1


def rolling_capacity(real: pd.DataFrame, window: int = 10, q: float = 0.9) -> pd.Series:
    """90th percentile of the industry's own rolling `window`-year real output CAGR, 1997-2025: the growth it has
    sustained in good decades (supply-capacity proxy)."""
    yrs = sorted(real.columns)
    g = pd.DataFrame({y: (real[y] / real[y - window]) ** (1 / window) - 1 for y in yrs if y - window in yrs})
    return g.quantile(q, axis=1)


def industries(proc: Path) -> pd.DataFrame:
    s = stubs(proc).set_index("ep")
    nom, real = series(proc, "ep_industry_ind2025.csv", 1), series(proc, "ep_industry_ind2025.csv", 2)
    pr = series(proc, "ep_industry_proj2035.csv", 2)
    emp = series(proc, "ep_industry_emp2025.csv", 4)
    emp_p = series(proc, "ep_industry_proj2035.csv", 4)
    t = s.copy()
    t["output_2025_musd"] = nom[2025]
    t["real_cagr_1997_2025"] = cagr(real, 1997, 2025)
    t["real_cagr_2015_2025"] = cagr(real, 2015, 2025)
    t["bls_real_cagr_2025_35"] = (pr[2035] / pr[2025]) ** 0.1 - 1
    t["capacity_cagr_p90"] = rolling_capacity(real)
    t["jobs_2025_k"] = emp[2025]
    t["bls_jobs_2035_k"] = emp_p[2035]
    t["jobs_per_musd"] = 1e3 * emp[2025] / nom[2025]
    t["price_cagr_2015_2025"] = cagr(series(proc, "ep_industry_ind2025.csv", 3), 2015, 2025)
    return t.reset_index()


def bds_sector(proc: Path, years=(2019, 2023)) -> pd.DataFrame:
    b = pd.read_csv(proc / "bds_sector.csv", dtype={"sector": str})
    b = b[b["year"].between(*years)]
    g = b.groupby("sector")[["estabs_entry_rate", "estabs_exit_rate", "job_creation_rate_births"]].mean()
    first = b[b["year"] == years[0]].set_index("sector")["estabs"]
    last = b[b["year"] == years[1]].set_index("sector")["estabs"]
    g["estab_cagr"] = (last / first) ** (1 / (years[1] - years[0])) - 1
    g["churn"] = g["estabs_entry_rate"] + g["estabs_exit_rate"]
    return g.rename(index=lambda s: s.replace("-", "-"))


def bea_costs(proc: Path) -> pd.DataFrame:
    u = pd.read_csv(proc / "bea_use_industry_2025.csv")
    u["sector"] = u["code"].map(M.bea_sector)
    g = u.groupby("sector")[["compensation", "gos", "value_added", "gross_output", "intermediate"]].sum()
    return pd.DataFrame({"margin_proxy": g["gos"] / g["gross_output"], "labor_cost_share": g["compensation"] / g["gross_output"],
                         "input_cost_share": g["intermediate"] / g["gross_output"], "capital_share_va": g["gos"] / g["value_added"]})


def occupation_groups(proc: Path, manual: Path) -> pd.DataFrame:
    """OEWS employment by SOC major group, 2012-2025 (2012-18 from the manual OEWS zips, SOC 2010; 2019-25
    processed, SOC 2018; major groups are comparable across the two)."""
    from hctm.emerging.backtest import oews_old
    rows = {}
    for y in range(2012, 2019):
        z = manual / f"oesm{y % 100}nat.zip"
        if z.exists():
            d = oews_old(manual, y)
            rows[y] = d.groupby(d["soc"].str[:2])["emp"].sum()
    for y in range(2019, 2026):
        f = proc / f"oews_national_{y}.csv"
        if f.exists():
            d = pd.read_csv(f, dtype={"soc": str})
            rows[y] = d.groupby(d["soc"].str[:2])["employment"].sum()
    return pd.DataFrame(rows)
