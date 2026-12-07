"""Calibration of the multi-sector stock-flow model (msfc) from BEA 2025 Use/Make, OEWS 2025 and Phase 4 inputs."""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.config import Paths
from hctm.economy import msfc
from hctm.economy import phase4 as P4
from hctm.labor_v2 import model as M
from hctm.labor_v2.phase3 import SECTORS, YEARS


def final_demand_by_sector(use_final: pd.DataFrame, make: pd.DataFrame, col: str) -> np.ndarray:
    f = use_final.set_index("code")[col]
    share = (make / make.sum(axis=0).replace(0, np.nan)).fillna(0.0).reindex(columns=f.index, fill_value=0.0)
    ind = share @ f
    return ind.groupby(ind.index.map(M.bea_sector)).sum().reindex(SECTORS).fillna(0.0).to_numpy()


def build(paths: Paths, inp: dict) -> msfc.MCalib:
    proc = paths.raw / "processed"
    use_ind = pd.read_csv(proc / "bea_use_industry_2025.csv")
    use_fin = pd.read_csv(proc / "bea_use_final_2025.csv")
    make = pd.read_csv(proc / "bea_make_2025.csv", index_col=0)
    comp = {k: final_demand_by_sector(use_fin, make, k) for k in ("pce", "investment", "government", "exports", "imports")}
    g = use_ind.assign(sector=use_ind["code"].map(M.bea_sector)).groupby("sector")[["compensation", "taxes", "gross_output"]].sum()
    g = g.reindex(SECTORS).fillna(0.0)
    L = inp["Ls"].to_numpy()
    c0, i0, g0 = comp["pce"], comp["investment"], comp["government"]
    nx0 = comp["exports"] + comp["imports"]
    x0 = L @ (c0 + i0 + g0 + nx0)
    go = g["gross_output"].replace(0, np.nan).to_numpy()
    l = np.nan_to_num(g["compensation"].to_numpy() / go)
    t = np.nan_to_num(g["taxes"].to_numpy() / go)
    staff = inp["staff"].to_numpy()
    w = inp["base"]["mean_wage"].fillna(inp["base"]["mean_wage"].median()).to_numpy() / 1e6
    scale = float((l * x0).sum() / (staff.sum(axis=1) * w).sum())         # wage bill = BEA compensation in 2025
    c4, qmap = P4.calib(paths, inp["base"])
    emp = staff.sum() * np.array([inp["base"][int(y)].sum() for y in YEARS]) / inp["base"][2025].sum()
    return msfc.MCalib(L=L, x0=x0, l=l, t=t, c0=c0, i0=i0, g0=g0, nx0=nx0, staff=staff, wage0=w * scale, qmap=qmap,
                       equity_q=c4.equity_q, emp_path=emp, years=YEARS.astype(float))
