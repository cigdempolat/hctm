"""Scenario x horizon x group days. Inputs on one common basis (scenario, horizon, mechanism, Phase 16 vintage):
  * labour-market composition: unemployment rate from the Phase 16 unified model (shared draws), applied to the labour force of the
    baseline group shares (participation, age structure and the FT/PT split held at their 2023-24 values; ageing is NOT modelled);
  * technology channel (2030 only): Phase 9b conditional simulation of time saved in home production, applied as a percent change in
    each activity of every group, freed minutes re-spent across discretionary activities in proportion to their size (X). No 2035
    inputs exist for adoption or time savings, so 2035 shows composition effects only.
Work time of employed people is held at the observed group mean (no model of hours reduction exists); AI hours saved at work are
assumed to show up as displacement (Phase 16), not as shorter days."""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.life.groups import GROUPS

DISC = ["household", "purchasing", "care_household", "care_nonhousehold", "education", "eating", "civic", "leisure", "phone_mail", "other"]
U0 = 0.0411   # Phase 16 2025 starting unemployment (complete network, reports/phase16/mobility_aggregate.csv)


def shares(base: pd.Series, u: float) -> pd.Series:
    emp = base["employed_full_time"] + base["employed_part_time"]
    lf = emp + base["unemployed"]
    s = base.copy()
    s["unemployed"] = u * lf
    e_new = lf - s["unemployed"]
    for g in ("employed_full_time", "employed_part_time"):
        s[g] = base[g] / emp * e_new
    return s


def apply_tech(day: pd.Series, pct: pd.Series) -> pd.Series:
    new = day * (1 + pct.reindex(day.index).fillna(0.0))
    resid = 1440 - new.sum()
    w = day[DISC] / day[DISC].sum()
    new[DISC] = new[DISC] + resid * w
    return new


def simulate(gdays: pd.DataFrame, gshares: pd.Series, dec: pd.DataFrame, tech_pct: dict[str, pd.Series], horizons=(2030, 2035)) -> pd.DataFrame:
    rows = []
    for r in dec.itertuples():
        if r.horizon not in horizons:
            continue
        u = r.unemployment_median / 100
        sh = shares(gshares, u)
        for tkey, pct in tech_pct.items():
            if r.horizon != 2030 and tkey != "none":
                continue
            days = gdays.copy()
            if tkey != "none":
                days = days.apply(lambda d: apply_tech(d, pct), axis=1)
            pop = (days.mul(sh, axis=0)).sum() / sh.sum()
            for g in GROUPS:
                rows.append({"horizon": r.horizon, "scenario": r.scenario, "mechanism": r.mechanism, "tech": tkey, "group": g, "share": sh[g], **days.loc[g].to_dict()})
            rows.append({"horizon": r.horizon, "scenario": r.scenario, "mechanism": r.mechanism, "tech": tkey, "group": "population", "share": sh.sum(), **pop.to_dict()})
    return pd.DataFrame(rows)
