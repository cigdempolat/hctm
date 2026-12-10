"""Relationship validation for the knowledge graph.

Structural (must pass): referential integrity, relation endpoint types, required provenance fields, allowed
evidence/validation vocab, duplicate edges, value ranges.
Empirical (reported, never forced):
  crosswalk_titles     title-token overlap of exact vs broad matches in the ESCO-O*NET crosswalk (exact should be higher)
  staffing_totals      OEWS industry 'employs' edges vs OEWS national totals by occupation
  related_vs_random    do O*NET 'related_to' occupation pairs share more ESCO skills (via same_as) than random pairs? AUC"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.kg import resolve as RS
from hctm.kg.schema import EVIDENCE, NODE_TYPES, RELATIONS, VALIDATION

RANGES = {"requires_skill": (0, 5), "typical_education": (0, 100), "employs": (0, 1e8), "buys_from": (0, 10),
          "served_by": (0, 1), "exposed_to": (0, 1), "same_as": (0, 1), "uses_technology": (0, 1)}


def structural(nodes: pd.DataFrame, edges: pd.DataFrame) -> dict:
    ntype = nodes.set_index("id")["type"]
    out = {"unknown_node_types": int((~nodes["type"].isin(NODE_TYPES)).sum()),
           "duplicate_node_ids": int(nodes["id"].duplicated().sum()),
           "unknown_relations": int((~edges["relation"].isin(RELATIONS)).sum()),
           "dangling_src": int((~edges["src"].isin(ntype.index)).sum()),
           "dangling_dst": int((~edges["dst"].isin(ntype.index)).sum())}
    st, dt = edges["src"].map(ntype), edges["dst"].map(ntype)
    exp_s = edges["relation"].map({k: v[0] for k, v in RELATIONS.items()})
    exp_d = edges["relation"].map({k: v[1] for k, v in RELATIONS.items()})
    out["wrong_endpoint_types"] = int(((st != exp_s) | (dt != exp_d)).sum())
    out["missing_source_or_date"] = int(((edges["source"] == "") | (edges["source_date"] == "")).sum())
    out["unknown_evidence"] = int((~edges["evidence"].isin(EVIDENCE)).sum())
    out["unknown_validation"] = int((~edges["validation_status"].isin(VALIDATION)).sum())
    out["duplicate_edges"] = int(edges.duplicated(["src", "dst", "relation", "scenario_dependency"]).sum())
    bad = 0
    for r, (lo, hi) in RANGES.items():
        v = edges.loc[edges["relation"] == r, "value"].dropna()
        bad += int(((v < lo) | (v > hi)).sum())
    out["values_out_of_range"] = bad
    out["passed"] = all(v == 0 for v in out.values())
    return out


def crosswalk_titles(xw: pd.DataFrame) -> pd.DataFrame:
    xw = xw.copy()
    xw["jaccard"] = [RS.token_jaccard(a, b) for a, b in zip(xw["O*NET Title"], xw["ESCO or ISCO Title"])]
    return xw.groupby("Type of Match")["jaccard"].agg(["count", "mean", "median"]).reset_index()


def staffing_totals(root, edges: pd.DataFrame) -> dict:
    nat = pd.read_csv(root / "data" / "raw" / "processed" / "oews_national_2025.csv").dropna(subset=["employment"])
    nat = nat.assign(id=RS.occ_id(nat["soc"]).values).set_index("id")["employment"]
    s = edges[edges["relation"] == "employs"].groupby("dst")["value"].sum()
    j = pd.concat([s.rename("sum_industries"), nat.rename("national")], axis=1, join="inner")
    rel = (j["sum_industries"] / j["national"] - 1).abs()
    return {"occupations": int(len(j)), "median_abs_rel_diff": float(rel.median()), "share_within_5pct": float((rel <= 0.05).mean()),
            "total_ratio": float(j["sum_industries"].sum() / j["national"].sum())}


def related_vs_random(edges: pd.DataFrame, n_random: int = 20000, seed: int = 0) -> dict:
    from sklearn.metrics import roc_auc_score
    same = edges[(edges["relation"] == "same_as") & (edges["value"] >= 0.75)]
    req = edges[(edges["relation"] == "requires_skill") & edges["src"].str.startswith("esco:") & (edges["value"] == 1.0)]
    skills = req.groupby("src")["dst"].agg(set)
    occ_sk = same.assign(sk=same["dst"].map(skills)).dropna(subset=["sk"]).groupby("src")["sk"].agg(lambda s: set().union(*s))
    rel = edges[(edges["relation"] == "related_to")]
    rel = rel[rel["src"].isin(occ_sk.index) & rel["dst"].isin(occ_sk.index)]
    jac = lambda a, b: len(a & b) / max(len(a | b), 1)
    pos = np.array([jac(occ_sk[a], occ_sk[b]) for a, b in zip(rel["src"], rel["dst"])])
    rng = np.random.default_rng(seed)
    ids = occ_sk.index.to_numpy()
    a, b = rng.choice(ids, n_random), rng.choice(ids, n_random)
    keep = a != b
    neg = np.array([jac(occ_sk[x], occ_sk[y]) for x, y in zip(a[keep], b[keep])])
    y = np.r_[np.ones(len(pos)), np.zeros(len(neg))]
    return {"pairs_related": int(len(pos)), "pairs_random": int(len(neg)), "mean_jaccard_related": float(pos.mean()),
            "mean_jaccard_random": float(neg.mean()), "auc": float(roc_auc_score(y, np.r_[pos, neg]))}


def coverage(nodes: pd.DataFrame, edges: pd.DataFrame) -> pd.DataFrame:
    n = nodes["type"].value_counts().reindex(NODE_TYPES).fillna(0).astype(int)
    rel = edges["relation"].value_counts().reindex(list(RELATIONS)).fillna(0).astype(int)
    rows = [{"kind": "node", "name": k, "count": int(v), "status": "populated" if v else "interface only (no traceable data yet)"} for k, v in n.items()]
    rows += [{"kind": "relation", "name": k, "count": int(v), "status": "populated" if v else "interface only (no traceable data yet)"} for k, v in rel.items()]
    return pd.DataFrame(rows)
