"""Downstream outputs rebuilt on the unified forecast (skills at 2030/2035) and compared with V3."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from hctm.config import Paths
from hctm.unified import api as UA


def skills(paths: Paths, horizon: int) -> pd.DataFrame:
    from hctm.skills import load as SL
    from hctm.skills import metrics as MT
    from hctm.skills.run import occupations
    man = paths.root / "data" / "raw" / "manual"
    p31 = SL.profiles(man, "31.0")
    occ = occupations(paths)
    if horizon == 2035:
        occ["emp_2035_bls"] = occ["emp_2025"] * (occ["emp_2035_bls"] / occ["emp_2025"]) ** 2
    u = UA.demand_draws(paths.root, list(occ.index), horizon)
    S = UA.hours_saved(paths.root, list(occ.index), horizon)   # same draws: substitution/complementarity metrics
    m = MT.rank_summary(MT.compute(p31["IM"], p31["LV"], occ, S, SL.education_years(man), unified=u))
    m.columns = [c.replace("_2030", "_horizon") for c in m.columns]
    m.insert(0, "horizon", horizon)
    return m


def build(paths: Paths) -> pd.DataFrame:
    out = paths.root / "reports" / "phase16"
    rows = []
    for h in (2030, 2035):
        m = skills(paths, h)
        m.to_csv(out / f"skills_{h}.csv")
        v3 = pd.read_csv(paths.root / "reports" / "phase15" / f"skills_{h}.csv", index_col=0)
        j = m.join(v3[["rel_ai_effect_median_pp", "durable_value"]], rsuffix="_v3")
        rows.append({"horizon": h, "spearman_rel_ai_effect_v4_v3": spearmanr(j["rel_ai_effect_median_pp"], j["rel_ai_effect_median_pp_v3"]).correlation,
                     "spearman_durable_v4_v3": spearmanr(j["durable_value"], j["durable_value_v3"]).correlation,
                     "top10_overlap_durable": len(set(j.nlargest(10, "durable_value").index) & set(j.nlargest(10, "durable_value_v3").index)) / 10})
    t = pd.DataFrame(rows)
    t.to_csv(out / "skills_comparison_v3.csv", index=False)
    return t
