"""Occupational mobility under the unified demand shock (del Rio-Chanona et al. 2021 network model, Phase 9b adapter).

The shock fed to the network is the unified model's relative demand change by occupation (AI run vs no-AI run at
2030, median over the shared draws): p_o = 1 - D_ai,o / D_noai,o (negative = demand rises). Their model keeps total
labour demand constant (a reallocation), so it answers 'where do displaced workers get stuck', while the aggregate
level comes from the SFC model. Reported: occupation unemployment with the empirical mobility network vs a complete
network (no frictions), and long-term unemployment share."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from hctm.transitions import network as NW


def run(root: Path, scen: str = "base", mech: str = "with_new_tasks", horizon: int = 2030) -> dict:
    z = np.load(root / "reports" / "phase16" / "unified_draws.npz")
    hi = list(z["horizons"]).index(horizon)
    ratio = np.median(z[f"{scen}_{mech}"][:, hi] / z[f"{scen}_no_ai"][:, hi], axis=0)
    df = pd.DataFrame({"soc": z["socs"], "employment": z["emp_2025"], "shock_pct": 100 * (1 - ratio)})
    occ = pd.read_csv(root / "reports" / "phase16" / "occupation_outlook.csv").drop_duplicates("soc").set_index("soc")["occupation"]
    df["occupation"] = df["soc"].map(occ)
    r = NW.hctm_shock(root, df, col="shock_pct", years=float(horizon - 2025))
    return r
