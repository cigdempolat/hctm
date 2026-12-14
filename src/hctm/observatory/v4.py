"""Observatory V4 helpers: decision panels come only from Phase 23 insight records (every number traced to a saved output);
production/experimental labels come from the Phase 24 registry."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

PANEL = [("What changed", ["what_is_changing", "when"]), ("Why", ["why"]), ("Who benefits", ["who_benefits"]), ("Who is vulnerable", ["who_is_vulnerable"]),
         ("Opportunities", ["opportunities"]), ("Feasible actions", ["what_people_should_do"]), ("Assumptions that matter and what could invalidate this", ["what_could_invalidate_it"])]
TAG_LABEL = {"model": "model", "assumption": "assumption", "data": "data", "illustrative": "illustrative"}
BANNED = ("probability of", "% chance", "likelihood score", "attractiveness")      # composite scores are never shown as probabilities


def insights(root: Path) -> dict:
    p = root / "reports/phase23/insights.json"
    return {i["id"]: i for i in json.loads(p.read_text(encoding="utf-8"))} if p.exists() else {}


def panel(root: Path, insight_id: str) -> list[tuple[str, list[tuple[str, str]]]]:
    i = insights(root).get(insight_id)
    if i is None:
        return []
    out = []
    for head, keys in PANEL:
        rows = [(x["tag"], x["text"]) for k in keys for x in i["answers"][k]]
        out.append((head, rows))
    return out


def evidence_files(root: Path, insight_id: str) -> list[dict]:
    i = insights(root).get(insight_id)
    return i["answers"]["evidence"] if i else []


def eligibility(root: Path) -> pd.DataFrame:
    p = root / "reports/phase24/model_registry.csv"
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def label_for(root: Path, component_contains: str) -> str:
    d = eligibility(root)
    if d.empty:
        return "not assessed"
    g = d[d.component.str.contains(component_contains, regex=False)]
    if g.empty:
        return "not assessed"
    return "has a model that beat its baseline" if g.outperforms.any() else "no model beat its baseline (experimental)"
