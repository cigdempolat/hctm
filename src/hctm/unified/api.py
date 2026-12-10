"""Read-only access to the unified occupational forecast for downstream modules (skills, careers, Observatory).
All modules read the same saved draws (reports/phase16/unified_draws.npz), so every page uses one forecast."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from hctm.unified.model import MECHANISMS, SCENARIOS

FILE = Path("reports") / "phase16" / "unified_draws.npz"


def available(root: Path) -> bool:
    return (root / FILE).exists()


def demand_draws(root: Path, socs, horizon: int = 2030, mechanisms=MECHANISMS, scenarios=SCENARIOS) -> dict:
    """{'ai': {scen: (n_draws x n_mech, len(socs)) jobs ratio vs 2025}, 'no_ai': {...}}; unknown SOCs -> NaN."""
    z = np.load(root / FILE)
    idx = {s: i for i, s in enumerate(z["socs"])}
    cols = np.array([idx.get(s, -1) for s in socs])
    hi = list(z["horizons"]).index(horizon)
    e25 = z["emp_2025"]

    def pick(a):
        r = a[:, hi, :] / e25[None, :]
        out = np.full((r.shape[0], len(cols)), np.nan)
        out[:, cols >= 0] = r[:, cols[cols >= 0]]
        return out
    ai = {s: np.vstack([pick(z[f"{s}_{m}"]) for m in mechanisms]) for s in scenarios}
    no = {s: np.vstack([pick(z[f"{s}_no_ai"]) for _ in mechanisms]) for s in scenarios}
    return {"ai": ai, "no_ai": no}


def hours_saved(root: Path, socs, horizon: int = 2030, scenarios=SCENARIOS) -> dict:
    """{scen: (n, len(socs))} AI + robot hours-saved share from the same shared draws; unknown SOCs -> 0."""
    z = np.load(root / FILE)
    idx = {s: i for i, s in enumerate(z["socs"])}
    cols = np.array([idx.get(s, -1) for s in socs])
    hi = list(z["horizons"]).index(horizon)
    out = {}
    for sc in scenarios:
        a = z[f"{sc}_S"][:, hi, :]
        o = np.zeros((a.shape[0], len(cols)))
        o[:, cols >= 0] = a[:, cols[cols >= 0]]
        out[sc] = o
    return out
