"""Prospective validation registry: predictions frozen now, with a resolution date, data source and success rule.
Each entry is hashed so later edits are detectable; evaluate() marks entries pending until their date and data."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

import pandas as pd
import yaml


def entry_hash(e: dict) -> str:
    keep = {k: e[k] for k in sorted(e) if k not in ("hash", "status", "outcome")}
    return hashlib.sha256(json.dumps(keep, sort_keys=True, default=str).encode()).hexdigest()[:16]


def build(root: Path, vintage: str) -> list[dict]:
    R = root / "reports"
    cap = pd.read_csv(R / "phase2" / "capability_forecast.csv")
    c27 = cap[(cap["t"] > 2027.5) & (cap["t"] < 2028)].iloc[0]
    cand = pd.read_csv(R / "phase9" / "candidates.csv")
    top = cand[cand["part_of"].isna()].head(3)["label"].tolist()
    bn = pd.read_csv(R / "phase10" / "bottlenecks_measured.csv")
    e = bn[(bn["resource"] == "energy") & (bn["case"] == "BLS + HCTM AI median")].iloc[0]
    sk = pd.read_csv(R / "phase11" / "skill_metrics.csv")
    gain = sk.sort_values("rel_ai_effect_median_pp", ascending=False).head(5)["Element ID"].str.split(" ", n=1).str[1].tolist()
    lose = sk.sort_values("rel_ai_effect_median_pp").head(5)["Element ID"].str.split(" ", n=1).str[1].tolist()
    eco = pd.read_csv(R / "phase8" / "economy_2030.csv").query("scenario == 'base' and policy == 'status_quo' and ai_investment == True").iloc[0]
    reg = [
        {"id": "P1_capability_2027", "component": "AI capability (Phase 2)", "made": str(date.today()), "vintage": vintage,
         "prediction": f"METR 50% time horizon of the best model released by end-2027: median {c27['median_hours']:.0f} h, 80% interval {c27['p10_hours']:.0f}-{c27['p90_hours']:.0f} h",
         "resolve_after": "2028-03-31", "data": "METR time-horizon updates (eval-analysis-public)",
         "success": "observed value inside the 80% interval; also score CRPS against the ensemble"},
        {"id": "P2_emerging_occupations", "component": "Emerging occupations (Phase 9)", "made": str(date.today()), "vintage": vintage,
         "prediction": f"Top candidates {top} gain a dedicated SOC 2028 code, O*NET occupation or a named BLS occupation by 2029",
         "resolve_after": "2029-12-31", "data": "SOC 2028 final structure; O*NET releases; OEWS",
         "success": "precision of the top 3 (share recognized); record misses (new SOC 2028 occupations not flagged) for recall"},
        {"id": "P3_energy_bottleneck", "component": "Bottlenecks (Phase 10)", "made": str(date.today()), "vintage": vintage,
         "prediction": f"Electric power real output grows faster 2025-2030 than its 90th-percentile sustained rate ({100*e['capacity_cagr_p90']:.1f}%/yr); required {100*e['required_cagr']:.1f}%/yr",
         "resolve_after": "2031-12-31", "data": "BLS EP industry output (2030 vintage) or BEA GDP by industry",
         "success": "realized 2025-30 real CAGR of NAICS 2211 vs 2.0%/yr; also check price growth > economy-wide (scarcity)"},
        {"id": "P4_skill_shares", "component": "Skills (Phase 11)", "made": str(date.today()), "vintage": vintage,
         "prediction": f"Employment-weighted importance share rises 2025-2030 for {gain} and falls for {lose}",
         "resolve_after": "2031-06-30", "data": "OEWS May 2030 with O*NET 31.0 profiles held fixed",
         "success": "sign accuracy over the 10 elements >= 7/10 (binomial p < 0.2 vs coin flip); report all 68 rank correlation"},
        {"id": "P5_macro_2030", "component": "Economy (Phase 8, conditional)", "made": str(date.today()), "vintage": vintage,
         "prediction": f"Conditional on the base AI scenario: employment {eco['jobs_change_m']:+.1f}M vs the BLS-based reference (80% range {eco['jobs_p10_m']:+.1f} to {eco['jobs_p90_m']:+.1f}M)",
         "resolve_after": "2031-06-30", "data": "CES/CPS 2030; BLS 2025-35 path; HCTM scenario tracking (Phase 13)",
         "success": "evaluated only if the realized AI-adoption path stays within the base scenario band; otherwise re-run conditional on observed adoption"},
    ]
    for r in reg:
        r["status"] = "pending"
        r["hash"] = entry_hash(r)
    return reg


def save(root: Path, reg: list[dict]) -> Path:
    p = root / "forecasts" / "prospective_registry.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        old = yaml.safe_load(open(p)) or []
        known = {e["id"] for e in old}
        reg = old + [e for e in reg if e["id"] not in known]       # never rewrite a registered prediction
    p.write_text(yaml.safe_dump(reg, sort_keys=False, width=120))
    return p


def evaluate(root: Path, today: date | None = None) -> pd.DataFrame:
    today = today or date.today()
    reg = yaml.safe_load(open(root / "forecasts" / "prospective_registry.yaml")) or []
    rows = []
    for e in reg:
        intact = entry_hash(e) == e["hash"]
        due = today >= date.fromisoformat(e["resolve_after"])
        rows.append({"id": e["id"], "component": e["component"], "resolve_after": e["resolve_after"], "intact": intact,
                     "status": e.get("status") if not due else ("due: evaluate" if e.get("status") == "pending" else e.get("status"))})
    return pd.DataFrame(rows)
