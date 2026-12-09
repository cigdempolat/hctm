"""Model drift detection: as realized outcomes arrive, are forecast errors still consistent with the stated
uncertainty? Two-sided CUSUM on standardized errors z = Phi^-1(PIT) (k = 0.5, h = 4; Page 1954), plus rolling
empirical coverage of 80% intervals with a binomial test against the nominal rate."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import binomtest, norm


def cusum(z: np.ndarray, k: float = 0.5, h: float = 4.0) -> pd.DataFrame:
    sp = sm = 0.0
    rows = []
    for i, x in enumerate(z):
        sp, sm = max(0.0, sp + x - k), min(0.0, sm + x + k)
        rows.append({"i": i, "z": x, "cusum_pos": sp, "cusum_neg": sm, "alarm": sp > h or -sm > h})
        if sp > h or -sm > h:
            sp = sm = 0.0
    return pd.DataFrame(rows)


def from_pit(pit: pd.Series) -> np.ndarray:
    return norm.ppf(np.clip(pit.to_numpy(), 1e-3, 1 - 1e-3))


def coverage_test(covered: pd.Series, nominal: float = 0.8) -> dict:
    n, k = int(covered.notna().sum()), int(covered.sum())
    return {"n": n, "coverage": k / n if n else np.nan, "p_value": binomtest(k, n, nominal).pvalue if n else np.nan}


def capability(root) -> tuple[pd.DataFrame, pd.DataFrame]:
    d = pd.read_csv(root / "reports" / "phase2" / "capability_rolling_origin.csv").sort_values("target_t")
    rows, alarms = [], []
    for m, g in d.groupby("model"):
        c = cusum(from_pit(g["pit"]))
        c["target_t"] = g["target_t"].to_numpy()
        rows.append({"model": m, **coverage_test(g["covered_80"].astype(bool)), "cusum_alarms": int(c["alarm"].sum()),
                     "first_alarm_t": float(c.loc[c["alarm"], "target_t"].min()) if c["alarm"].any() else np.nan,
                     "mean_z": float(c["z"].mean())})
        alarms.append(c.assign(model=m))
    return pd.DataFrame(rows), pd.concat(alarms)


def adoption(root, method: str = "conformal") -> pd.DataFrame:
    d = pd.read_csv(root / "reports" / "phase8" / "calibration_forecasts.csv")
    d = d[d["method"] == method].copy()
    d["covered"] = (d["actual"] >= d["lo"]) & (d["actual"] <= d["hi"])
    d["decade"] = (d["origin"] // 10) * 10
    rows = []
    for (m, dec), g in d.groupby(["model", "decade"]):
        rows.append({"model": m, "origin_decade": int(dec), **coverage_test(g["covered"])})
    return pd.DataFrame(rows)
