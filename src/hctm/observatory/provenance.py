"""Provenance card for every forecast shown in the Observatory: data cutoff, scenario assumptions,
uncertainty, evidence class and validation status (from the Phase 14 scorecard, never hand-edited)."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

# forecast family -> (Phase 14 component, how its validation is read)
FAMILY = {
    "capability": ("capability ensemble", "85% interval coverage on held-out METR points; 2 CUSUM drift alarms"),
    "adoption": ("adoption curves", "5-year MAE 4.9 pp (linear) - hierarchical model 6.9 pp; held-out coverage 82% after conformal"),
    "macro": ("macro SFC model", "UNVALIDATED - no historical episode of comparable AI substitution exists"),
    "occupations": ("occupation outlook (V4 unified model)", "accounting exact (occupations = sectors = total, every draw); staffing drift beat static shares out of sample (2025); occupational levels not yet validated against realised data (prospective P6)"),
    "emergence": ("emerging occupations (V4 Phase 18)", "past-emergence ranking NOT validated on the primary metric once sentence embeddings are used (precision@20 0.13 = null; an earlier LSA run had 0.28, so not robust); positive rank correlation only; learned models not promoted; survival model small gain over definition length; inconclusive on O*NET 2015-2026; V3 text novelty failed twice"),
    "industries": ("industry growth", "Spearman 0.50 out of sample; top-quintile precision 0.35; sector formation 0.67"),
    "skills": ("skill outlook (V4 Phase 19)", "competency momentum validated 2020-25 (Spearman 0.51, beats composition-only momentum and 'no change'); technology adoption momentum weak (0.19) but above null; AI effects by skill unvalidated"),
    "recommendations": ("career recommendations (V4 Phase 21)", "move feasibility validated leave-one-family-out (AUC 0.80 vs similarity 0.67 and destination size 0.75, CIs above zero; precision@10 0.85); scenario regret ranking and outcomes after a move are not validated (no panel data)"),
    "resources": ("resources", "measured trends for energy, infrastructure, attention, distribution; others unvalidated or no data"),
    "narrative": ("daily-life narrative", "ILLUSTRATIVE - generated from model outputs, not a measurement"),
}
STATUS = {"capability": "validated", "adoption": "validated", "macro": "unvalidated", "occupations": "partial",
          "emergence": "unvalidated", "industries": "validated", "skills": "partial", "recommendations": "partial",
          "resources": "partial", "narrative": "illustrative"}
SCENARIOS = {"slow": "AI capability grows at the slow end of the Phase 2 ensemble; adoption follows the lower adoption curve",
             "base": "median capability trend; median adoption curve",
             "fast": "fast end of the capability ensemble; upper adoption curve"}
MECHANISMS = {"demand_only": "hours saved by AI reduce labor demand; no new tasks are created (pessimistic bound)",
              "with_new_tasks": "30-80% of saved hours become new tasks (Acemoglu-Restrepo reinstatement; class H hypothesis)"}


def data_cutoff(root: Path) -> str:
    log = root / "data" / "vintages" / "ingest_log.jsonl"
    if log.exists():
        lines = [json.loads(x) for x in log.read_text().splitlines() if x.strip()]
        dates = [x.get("date") or x.get("ingested_at", "")[:10] for x in lines]
        dates = [d for d in dates if d]
        if dates:
            return max(dates)
    g = pd.read_csv(root / "data" / "snapshots" / "fred_genai_adoption.csv")
    return str(g.iloc[-1, 0])


def card(family: str, root: Path, scenario: str | None = None, mechanism: str | None = None, uncertainty: str = "") -> dict:
    comp, val = FAMILY[family]
    return {"forecast": comp, "data_cutoff": data_cutoff(root), "scenario": SCENARIOS.get(scenario, "all scenarios pooled") if scenario else "n/a",
            "mechanism": MECHANISMS.get(mechanism, "") if mechanism else "", "uncertainty": uncertainty,
            "validation_status": STATUS[family], "validation": val,
            "type": "illustrative narrative" if family == "narrative" else "conditional simulation (not a prediction)"
            if family in ("macro", "occupations", "resources") else "forecast with measured track record"
            if STATUS[family] == "validated" else "exploratory model output"}
