"""Phase 22 runner."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from hctm.life import budget as B
from hctm.life import groups as G
from hctm.life import hindcast as HC
from hctm.life import scenario as SC


def run(root: Path, n_boot: int = 2000) -> dict:
    out = root / "reports/phase22"; out.mkdir(parents=True, exist_ok=True)
    df, broad = G.prepare(root / "data/raw/manual/atussum-0324.zip")
    gd, gs = G.group_days(df, broad, [2023, 2024])
    gd.to_csv(out / "group_days_2023_24.csv"); gs.rename("share").to_csv(out / "group_shares_2023_24.csv")
    hist = pd.concat({y: G.group_days(df, broad, [y])[0] for y in (2019, 2021, 2022, 2023, 2024)}, names=["year"])
    hist.to_csv(out / "group_days_by_year.csv")
    ident = G.identity_error(gd)
    dec = pd.read_csv(root / "reports/phase16/decomposition_aggregate.csv")
    t = pd.read_csv(root / "reports/phase9b/time_use_change_2030_minutes.csv", index_col=0)
    base_pop = (gd.mul(gs, axis=0)).sum() / gs.sum()
    tech = {"none": pd.Series(0.0, index=base_pop.index)}
    for k in ("median", "p5", "p95"):
        tech[f"tech_{k}"] = (t[k] / base_pop.reindex(t.index)).fillna(0.0)
    sim = SC.simulate(gd, gs, dec, tech)
    sim.to_csv(out / "life_days_scenarios.csv", index=False)
    acts = [c for c in sim.columns if c not in ("horizon", "scenario", "mechanism", "tech", "group", "share")]
    sim_id = float((sim[acts].sum(axis=1) - 1440).abs().max())
    shr_id = float((sim[sim.group != "population"].groupby(["horizon", "scenario", "mechanism", "tech"]).share.sum() - gs.sum()).abs().max())
    err, atus = HC.atus(df, broad, n_boot=n_boot); err.to_csv(out / "hindcast_atus_2019_2023.csv")
    cr, cexs = HC.cex(root); cr.to_csv(out / "hindcast_cex_2024_2025.csv", index=False)
    tabs = B.tables(root)
    eps = B.elasticities_from(tabs); eta = B.income_elasticity_of_expenditure(tabs)
    sw = B.sweep(None, tabs, eps, eta); sw.to_csv(out / "budget_income_sweep.csv", index=False)
    sw_id = float(sw.groupby(["quintile", "income_change"]).apply(lambda g: abs(g.spend_new.sum() - g.total_new.iloc[0]), include_groups=False).max())
    summ = {"identity_24h_group_days_max_abs_min": ident, "identity_24h_scenario_days_max_abs_min": sim_id, "identity_shares_max_abs": shr_id,
            "identity_budget_max_abs_usd": sw_id, "atus_hindcast": atus, "cex_hindcast": cexs, "income_elasticity_of_expenditure": eta,
            "unavailable_groups": G.UNAVAILABLE, "tech_channel_horizons": [2030], "u0": SC.U0,
            "not_modelled": ["ageing and participation", "hours reduction for employed workers", "income of displaced households", "healthcare and education outcomes beyond time and spending",
                             "2035 technology time savings (no inputs)", "self-employed people"]}
    (out / "summary.json").write_text(json.dumps(summ, indent=1, default=float), encoding="utf-8")
    return {"summ": summ, "sim": sim, "gd": gd, "gs": gs, "sw": sw, "cr": cr, "err": err}
