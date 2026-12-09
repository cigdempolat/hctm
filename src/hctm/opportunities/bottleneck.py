"""Scarcity and bottleneck model over nine resources.

Measured resources use one rule: pressure = required real growth / supply capacity, where required growth =
BLS 2025-35 projected CAGR (L) + HCTM's 2030 AI delta spread over 5 years (model, median and p90 of draws), and
capacity = the supplying industries' 90th-percentile rolling 10-year real output CAGR, 1997-2025 (O).
pressure > 1: the scenario asks for faster growth than the industry has sustained in its good decades.
Labor uses SOC major groups (OEWS 2019-25 realized CAGR as capacity; SOC 2018 only, to avoid the 2010->2018
break). Attention and distribution are trend indicators, not capacity ratios. Trust, land and regulation have no
data in the repository: interface only, status 'unvalidated', with the sources that would measure them.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

RESOURCES = {
    # resource: (EP industry title keywords or NAICS prefixes, HCTM sector)
    "energy": ({"naics": ["2211"]}, "22"),
    "infrastructure": ({"naics": ["23"]}, "23"),
    "compute (intelligence supply)": ({"naics": ["513, 516, 517, 518, 519", "518", "334"]}, "51"),
}
LABOR_GROUPS = {"47": "construction and extraction", "49": "installation, maintenance and repair",
                "31": "healthcare support", "29": "healthcare practitioners", "53": "transportation and material moving"}
UNVALIDATED = {
    "trust": "FTC Consumer Sentinel fraud/identity reports; NIST/industry deepfake incident counts; survey trust indices",
    "land": "FHFA land price indexes (Davis et al.); data-center site and interconnection queues (LBNL)",
    "regulation": "Mercatus RegData industry regulatory restrictions by NAICS; state occupational licensing data",
}


def _pick(ind: pd.DataFrame, naics: list[str]) -> pd.DataFrame:
    m = ind["naics"].apply(lambda s: any(str(s).startswith(p) for p in naics))
    return ind[m]


def industry_pressure(ind: pd.DataFrame, deltas: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for res, (sel, sec) in RESOURCES.items():
        g = _pick(ind, sel["naics"])
        w = g["output_2025_musd"]
        bls = float(np.average(g["bls_real_cagr_2025_35"], weights=w))
        cap = float(np.average(g["capacity_cagr_p90"], weights=w))
        hist = float(np.average(g["real_cagr_2015_2025"], weights=w))
        d = deltas.loc[sec]
        for lab, dpct in (("median", d["ai_delta_median_pct"]), ("p90", d["ai_delta_p90_pct"])):
            req = (1 + bls) * (1 + dpct / 100) ** (1 / 5) - 1
            rows.append({"resource": res, "case": f"BLS + HCTM AI {lab}", "industries": "; ".join(g["title"].str[:40]),
                         "required_cagr": req, "capacity_cagr_p90": cap, "realized_cagr_2015_25": hist,
                         "pressure": req / cap if cap > 0 else np.nan, "status": "measured"})
    return pd.DataFrame(rows)


def labor_pressure(groups: pd.DataFrame, ep_occ: pd.DataFrame) -> pd.DataFrame:
    rows = []
    s = ep_occ.set_index("soc")
    tot = s.loc["00-0000"]
    lf = (tot["emp_proj_k"] / tot["emp_base_k"]) ** 0.1 - 1
    for g, name in LABOR_GROUPS.items():
        r = s.loc[f"{g}-0000"]
        req = (r["emp_proj_k"] / r["emp_base_k"]) ** 0.1 - 1
        real = (groups.loc[g, 2025] / groups.loc[g, 2019]) ** (1 / 6) - 1
        rows.append({"resource": f"physical/care labor: {name}", "case": "BLS 2025-35", "required_cagr": req,
                     "capacity_cagr_p90": real, "realized_cagr_2015_25": np.nan, "total_jobs_cagr": lf,
                     "pressure": req / real if real > 0 else np.nan, "status": "measured (capacity = OEWS 2019-25 CAGR)"})
    return pd.DataFrame(rows)


def attention(ind: pd.DataFrame, real_hist: pd.DataFrame, atus_leisure_hours: pd.Series) -> dict:
    """Real output of media/content/recreation industries per hour of leisure (ATUS), 2003 -> 2024."""
    ids = ind[ind["naics"].str.startswith(("512", "513", "516", "519", "711", "713"))]["ep"]
    real = real_hist.loc[real_hist.index.intersection(ids)].sum()
    a, b = 2003, 2024
    ratio = (real[b] / atus_leisure_hours[b]) / (real[a] / atus_leisure_hours[a])
    return {"resource": "attention", "content_real_output_cagr": (real[b] / real[a]) ** (1 / (b - a)) - 1,
            "leisure_hours_cagr": (atus_leisure_hours[b] / atus_leisure_hours[a]) ** (1 / (b - a)) - 1,
            "content_per_leisure_hour_x": ratio, "status": "measured trend (supply of attention fixed, content growing)"}


def distribution(bfs: pd.DataFrame, bds: pd.DataFrame) -> dict:
    """Business applications (BFS) per existing establishment (BDS, all sectors): competition for customers."""
    tot = bds.groupby("year")["estabs"].sum()
    a = bfs.set_index("year")["business_applications"]
    yrs = sorted(set(a.index) & set(tot.index))
    r = a[yrs] / tot[yrs]
    return {"resource": "distribution / customer access", "applications_per_estab_first": float(r.iloc[0]),
            "applications_per_estab_last": float(r.iloc[-1]), "years": f"{yrs[0]}-{yrs[-1]}",
            "change_x": float(r.iloc[-1] / r.iloc[0]), "status": "measured trend"}


def intelligence(scale_note: str) -> dict:
    return {"resource": "intelligence (AI capability)", "status": "abundant - see Phase 2/3 capability and cost trends",
            "note": scale_note}
