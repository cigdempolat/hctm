"""Phase 8.1: new work from independently formed economic activity (replaces new work = rho x displaced).

Channels, each converted to jobs through observed sector labor intensity and the BEA input-output structure:
  1 AI investment         incremental data-center construction (Census anchor) plus equipment and software per
                          construction dollar (assumptions), domestic share only
  2 new AI products       net new final demand for AI-enabled products and services (speculative hypothesis, % GDP)
  3 existing industries   expansion from lower prices (Phase 3 industry layer; unchanged)
  4 business formation    who employs the new jobs (new vs existing firms, self-employment) is a status split of
                          the same jobs, never added on top (BFS/BDS calibration pending -> unvalidated)
Jobs from a final-demand change dF (sector, $M): output dx = L dF; jobs_s = dx_s x jobs_per_$M_s(t) x (1 - S_s(t));
occupations by the sector's 2025 staffing mix. Stocks vs flows: displaced workers who take these jobs are
transfers (flows) and do not change the stock; net employment change = sum of channel job stocks - displacement.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.labor_v2 import model as M


def sector_intensity(use_industry: pd.DataFrame, sector_staff: pd.DataFrame, sectors: list[str]) -> pd.Series:
    """Jobs per $M of gross output by sector, 2025 (OEWS sector employment / BEA gross output)."""
    u = use_industry.assign(sector=use_industry["code"].map(M.bea_sector)).groupby("sector")["gross_output"].sum()
    e = sector_staff.groupby("sector")["employment"].sum()
    return (e.reindex(sectors) / u.reindex(sectors)).fillna(0.0)


PUBLIC_MIX_SECTORS = ("61", "62")   # OEWS puts state/local government schools and hospitals in these sectors


def sector_intensity_private(use_industry: pd.DataFrame, sector_staff: pd.DataFrame, sectors: list[str]) -> pd.Series:
    """Jobs per $M of gross output, correcting the public/private mismatch in sectors 61 and 62: OEWS counts
    state/local government school and hospital staff there, BEA gross output does not (it books them in
    government). For those sectors, jobs = BEA compensation / OEWS mean wage / (median compensation-per-wage-bill
    ratio of the other private sectors, which absorbs benefits). Found in Phase 9b; v3 Phase 8.1 used the
    uncorrected sector_intensity (education intensity 27.7 vs about 5.7 corrected) [E]."""
    base = sector_intensity(use_industry, sector_staff, sectors)
    u = use_industry.assign(sector=use_industry["code"].map(M.bea_sector)).groupby("sector")[["compensation", "gross_output"]].sum()
    st = sector_staff.assign(bill=sector_staff["employment"] * sector_staff["mean_wage"]).groupby("sector")[["bill", "employment"]].sum()
    comp_jobs = u["compensation"] * 1e6 / (st["bill"] / st["employment"])
    ratio = (comp_jobs / st["employment"]).reindex(sectors)
    others = [s for s in sectors if s not in PUBLIC_MIX_SECTORS and s != "99"]
    k = float(ratio[others].median())
    out = base.copy()
    for s in PUBLIC_MIX_SECTORS:
        if s in out.index:
            out[s] = comp_jobs[s] / k / u.loc[s, "gross_output"]
    return out


def investment_demand(par: dict, scen: str, years: np.ndarray, rng, growth: float | None = None,
                      u: tuple | None = None) -> dict[str, np.ndarray]:
    """$M per year of incremental AI investment by type (construction, equipment, software), domestic only."""
    a, x = par["anchors"], par["assumptions"]
    base = x["incremental_base_year_rate"]["value"]
    r26 = a["data_center_construction_2026_oct_rate"]["value"]
    growth = {"slow": -0.15, "base": 0.0, "fast": 0.20}[scen] if growth is None else growth
    cons = np.array([0.0 if y < 2026 else (r26 - base) if y <= 2026 else max(r26 * (1 + growth) ** (y - 2026) - base, 0)
                     for y in years]) * 1e3          # $M
    q = u if u is not None else rng.random(3)
    lerp = lambda r, v: r[0] + v * (r[1] - r[0])  # noqa: E731
    eq = cons * lerp(x["equipment_per_construction_dollar"]["range"], q[0]) * lerp(x["domestic_share_equipment"]["range"], q[1])
    sw = cons * lerp(x["software_services_per_construction_dollar"]["range"], q[2])
    return {"construction": cons, "equipment": eq, "software": sw}


def new_products_demand(par: dict, scen: str, years: np.ndarray, gdp0_musd: float, rng) -> np.ndarray:
    lo, hi = par["assumptions"]["new_ai_products_share_gdp_2030"][scen]
    share30 = rng.uniform(lo, hi) / 100
    ramp = np.clip((years - 2025) / 5, 0, None)          # linear ramp from 0 in 2025 to the 2030 share
    return gdp0_musd * share30 * ramp


def to_sector_demand(inv: dict, prod: np.ndarray, par: dict, sectors: list[str]) -> np.ndarray:
    """(T, n_sectors) final demand change in $M."""
    mix = par["assumptions"]
    T = len(prod)
    F = np.zeros((T, len(sectors)))
    idx = {s: i for i, s in enumerate(sectors)}
    for kind, amount in inv.items():
        for s, w in mix["investment_sector_mix"][kind].items():
            F[:, idx[s]] += amount * w
    for s, w in mix["new_products_sector_mix"].items():
        if s in idx:
            F[:, idx[s]] += prod * w
    return F


def jobs_from_demand(F: np.ndarray, Ls: np.ndarray, intensity: np.ndarray, S_sec: np.ndarray, years: np.ndarray,
                     g_prod: float, staff_share_by_sector: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """F (T, n_sec) $M -> (jobs by sector (T, n_sec), jobs by occupation (T, n_occ)).
    staff_share_by_sector: (n_occ, n_sec) column-normalized occupation mix of each sector."""
    dx = F @ Ls.T                                          # output by sector
    decay = (1 + g_prod) ** -(years - 2025)
    js = dx * intensity[None, :] * decay[:, None] * (1 - S_sec)
    jo = js @ staff_share_by_sector.T
    return js, jo
