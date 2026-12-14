"""Prospective registrations (hashed, never rewritten), failure extraction from validation logs, structural-uncertainty summary."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from hctm.scival import prospective as PR


def new_predictions(root: Path, vintage: str = "2026-12-14_v4_phase24") -> list[dict]:
    R = root / "reports"
    d = pd.read_csv(R / "phase16/decomposition_aggregate.csv")
    r = d[(d.horizon == 2030) & (d.scenario == "base") & (d.mechanism == "with_new_tasks")].iloc[0]
    b = pd.read_csv(root / "data/raw/manual/bds2023_sec.csv"); b["sector"] = b.sector.astype(str)
    fc = {}
    for s, g in b[b.sector != "99"].groupby("sector"):
        g = g.sort_values("year"); e = g.set_index("year").emp
        yrs = [y for y in e.index if y + 5 in e.index]
        fc[s] = float(np.mean([(e[y + 5] / e[y]) ** (1 / 5) - 1 for y in yrs]) * 100)
    top = sorted(fc, key=fc.get, reverse=True)[:3]; bot = sorted(fc, key=fc.get)[:3]
    el = pd.read_csv(R / "phase19/element_outlook_2030.csv").sort_values("forecast_change_2025_30", ascending=False)
    up, dn = el.element_name.head(5).tolist(), el.element_name.tail(5).tolist()
    reg = [
        {"id": "P7_unemployment_2030", "component": "Unified occupational model aggregate (V4 Phase 16, conditional)", "made": str(date.today()), "vintage": vintage,
         "prediction": f"Conditional on the base AI scenario with new tasks, 2030 unemployment rate is {r.unemployment_median:.2f}% (10th to 90th percentile {r.unemployment_p10:.2f} to {r.unemployment_p90:.2f}%) in the model's closed economy",
         "resolve_after": "2031-06-30", "data": "BLS CPS annual average 2030", "success": "evaluate only if realised AI adoption stays within the base band; report whether the realised rate is inside the interval; macro model is unvalidated so no skill is claimed"},
        {"id": "P8_bds_sector_growth_2028", "component": "Sector growth baseline (V4 Phase 20, expanding mean)", "made": str(date.today()), "vintage": vintage,
         "prediction": f"BDS 5-year employment CAGR 2023 to 2028 is highest for NAICS sectors {top} and lowest for {bot} (expanding-mean baseline; the learned models did not beat it)",
         "resolve_after": "2030-12-31", "data": "Census BDS 2028 release", "success": "Spearman of baseline forecast vs realised by sector with bootstrap CI; MAE vs last-5-year growth"},
        {"id": "P9_skill_elements_2030", "component": "Skill element outlook (V4 Phase 19, half momentum)", "made": str(date.today()), "vintage": vintage,
         "prediction": f"Employment-weighted importance rises 2025 to 2030 for {up} and falls for {dn}",
         "resolve_after": "2031-06-30", "data": "OEWS May 2030 with O*NET profiles held fixed", "success": "sign accuracy at least 7 of 10; Spearman over all elements vs half-momentum and static baselines"},
    ]
    for e in reg:
        e["status"] = "pending"; e["hash"] = PR.entry_hash(e)
    return reg


def register(root: Path) -> pd.DataFrame:
    PR.save(root, new_predictions(root))
    return PR.evaluate(root)


KEY = re.compile(r"not |fail|negative|reject|exclud|inconclusive|unvalidated|flag|worse|weak|did not|no (?:significant|detectable)|noise|limitation|cannot|unavailable|upper bound", re.I)


def failures(root: Path) -> pd.DataFrame:
    rows = []
    for f in sorted((root / "docs").glob("*/VALIDATION_LOG.md")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith("|") and not line.startswith("|---") and not line.lower().startswith("| check"):
                c = [x.strip() for x in line.strip("|").split("|")]
                if len(c) >= 2 and KEY.search(" ".join(c)):
                    rows.append({"log": str(f.relative_to(root)), "item": c[0], "detail": " | ".join(c[1:])})
    return pd.DataFrame(rows).drop_duplicates()


def structural(root: Path) -> pd.DataFrame:
    s = pd.read_csv(root / "reports/phase23/sensitivity.csv")
    t = s[s.rank_by_total_effect <= 3][["output", "assumption", "ST", "ST_low", "ST_high", "rank_by_total_effect"]].copy()
    m = pd.read_csv(root / "reports/phase23/mechanism_sensitivity.csv")
    t2 = m[m.scenario == "base"].assign(output="jobs: with vs without new tasks (m)", assumption="reinstatement mechanism", ST=m[m.scenario == "base"].reinstatement_effect_m, ST_low=np.nan, ST_high=np.nan, rank_by_total_effect=np.nan)[["output", "assumption", "ST", "ST_low", "ST_high", "rank_by_total_effect"]]
    t2["horizon"] = m[m.scenario == "base"].horizon.to_numpy(); t["horizon"] = np.nan
    return pd.concat([t, t2], ignore_index=True)
