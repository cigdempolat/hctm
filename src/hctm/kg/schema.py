"""Graph schema: node types, allowed relations, evidence fields. Every edge must carry the EDGE_FIELDS."""
from __future__ import annotations

NODE_TYPES = ("technology", "capability", "activity", "need", "bottleneck", "product", "industry", "occupation",
              "task", "skill", "regulation", "education")

# relation -> (source type, target type, meaning)
RELATIONS = {
    "performs": ("occupation", "task", "occupation performs task (O*NET task statement; value = task weight)"),
    "requires_skill": ("occupation", "skill", "occupation needs skill/knowledge (O*NET importance >= 3, or ESCO essential/optional)"),
    "uses_technology": ("occupation", "technology", "technology used on the job (O*NET Technology Skills; hot = in-demand flag)"),
    "typical_education": ("occupation", "education", "share of incumbents at an education level (O*NET education RL)"),
    "related_to": ("occupation", "occupation", "O*NET related occupation (official relatedness tier)"),
    "same_as": ("occupation", "occupation", "entity resolution across taxonomies (ESCO-O*NET official crosswalk)"),
    "employs": ("industry", "occupation", "jobs of the occupation in the industry (OEWS 2025)"),
    "buys_from": ("industry", "industry", "input requirement per $ of final demand (BEA total requirements)"),
    "served_by": ("need", "industry", "share of the industry's household spending that serves the need (X mapping)"),
    "time_saved_by": ("need", "technology", "technology expected to save household time in this need (H)"),
    "exposed_to": ("task", "capability", "task exposure to LLM capability (Eloundou et al. 2023 labels)"),
    "broader": ("skill", "skill", "skill hierarchy (ESCO broader relation)"),
    "subject_to": ("occupation", "regulation", "occupation is a regulated profession / task carries licensing (ESCO note; O*NET-derived flag)"),
    "constrains": ("bottleneck", "industry", "resource constraint on an industry's growth (Phase 10 measured pressure)"),
    "changes_demand": ("technology", "occupation", "simulated change in occupational jobs vs no-AI path (Phase 16, scenario-dependent)"),
    "enables": ("capability", "activity", "capability makes an activity feasible (model forecast)"),
    "produces": ("industry", "product", "industry produces product/service"),
}

EVIDENCE = ("official_statistics", "official_classification", "official_projection", "peer_reviewed", "model_output",
            "assumption", "hypothesis", "derived")
VALIDATION = ("validated", "partially_validated", "unvalidated", "failed", "not_applicable")
EDGE_FIELDS = ("src", "dst", "relation", "value", "unit", "source", "source_date", "evidence", "strength",
               "uncertainty", "scenario_dependency", "validation_status")
NODE_FIELDS = ("id", "type", "label", "source", "attrs")
