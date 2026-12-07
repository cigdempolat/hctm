"""Classify a candidate economic activity as novel, renamed, hype or unresolved.

Rules (evidence-gated; Gartner-style hype-cycle shapes are not used because their empirical support is weak,
Dedehayir & Steinert 2016, TFSC 108:28-41):
  renamed     max cosine to an existing occupation/task >= renamed_similarity (Phase 9 near-duplicate threshold),
              or the SOC crosswalk calls the change 'renamed'
  hype        attention evidence (news, search, funding, mentions) without any employment or demand evidence
              (short evidence spans alone give 'unresolved', not 'hype')
  novel       novelty >= the new-work threshold AND evidence spans >= min_persistence_years AND >= min_independent
              sources AND employment or demand evidence (an occupation, task statements, establishments, spending)
  unresolved  everything else (the honest default: most candidates sit here until more vintages arrive)
Base rate for context: of O*NET 20.1 (2015) emerging 'New' tasks, 56% became task statements by 25.1 (2020),
30% stayed 'emerging', 14% vanished (Phase 9 backtest). Text novelty did not predict which (AUC ~0.5).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Evidence:
    novelty: float                 # 1 - max cosine to existing task statements
    max_similarity_existing: float # max cosine of the activity's title/description to existing occupations
    persistence_years: float       # span of dated evidence
    n_sources: int                 # independent source types (O*NET, BLS, BFS, job ads, patents ...)
    employment_evidence: bool
    demand_evidence: bool
    attention_evidence: bool = False
    crosswalk_kind: str | None = None


def classify(ev: Evidence, new_work_threshold: float, rules: dict) -> tuple[str, str]:
    if ev.crosswalk_kind == "renamed" or ev.max_similarity_existing >= rules["renamed_similarity"]:
        return "renamed", f"similarity {ev.max_similarity_existing:.2f} to existing work"
    if ev.attention_evidence and not (ev.employment_evidence or ev.demand_evidence):
        return "hype", "attention without employment or demand evidence"
    if (ev.novelty >= new_work_threshold and ev.persistence_years >= rules["min_persistence_years"]
            and ev.n_sources >= rules["min_independent_sources"] and (ev.employment_evidence or ev.demand_evidence)):
        return "novel", "new task content, persistent, multi-source, with employment or demand evidence"
    missing = [n for n, ok in [("novelty", ev.novelty >= new_work_threshold),
                               ("persistence", ev.persistence_years >= rules["min_persistence_years"]),
                               ("sources", ev.n_sources >= rules["min_independent_sources"]),
                               ("employment/demand", ev.employment_evidence or ev.demand_evidence)] if not ok]
    return "unresolved", "missing: " + ", ".join(missing)
