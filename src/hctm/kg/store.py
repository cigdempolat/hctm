"""Versioned storage and queries. Each build is written to data/kg/<version>/ (parquet, not committed: rebuilt from
registered sources) with a committed manifest (counts, hashes, sources, validation) so versions can be compared."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

KG = Path("data") / "kg"


def _hash(df: pd.DataFrame) -> str:
    return hashlib.sha256(pd.util.hash_pandas_object(df, index=False).values.tobytes()).hexdigest()[:16]


def save(root: Path, nodes: pd.DataFrame, edges: pd.DataFrame, report: dict, version: str | None = None) -> Path:
    version = version or datetime.now(timezone.utc).strftime("%Y.%m.%d")
    d = root / KG / version
    d.mkdir(parents=True, exist_ok=True)
    nodes.to_parquet(d / "nodes.parquet", index=False)
    edges.to_parquet(d / "edges.parquet", index=False)
    man = {"version": version, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "nodes": int(len(nodes)), "edges": int(len(edges)), "nodes_hash": _hash(nodes), "edges_hash": _hash(edges),
           "sources": edges.groupby(["source", "source_date"]).size().reset_index(name="edges").to_dict("records"),
           "report": report}
    (root / KG / f"manifest_{version}.json").write_text(json.dumps(man, indent=1, default=float), encoding="utf-8")
    return d


def load(root: Path, version: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    if version is None:
        version = sorted(p.name for p in (root / KG).iterdir() if p.is_dir())[-1]
    d = root / KG / version
    return pd.read_parquet(d / "nodes.parquet"), pd.read_parquet(d / "edges.parquet")


def neighbors(nodes: pd.DataFrame, edges: pd.DataFrame, node: str, relation: str | None = None, direction: str = "out") -> pd.DataFrame:
    e = edges[edges["src" if direction == "out" else "dst"] == node]
    if relation:
        e = e[e["relation"] == relation]
    other = "dst" if direction == "out" else "src"
    return e.merge(nodes[["id", "type", "label"]], left_on=other, right_on="id", how="left")


def occupation_profile(nodes: pd.DataFrame, edges: pd.DataFrame, soc: str) -> dict:
    """Everything the graph knows about one SOC occupation, each item with its evidence fields."""
    oid = f"occ:{soc}"
    esco = neighbors(nodes, edges, oid, "same_as")
    esco_sk = pd.concat([neighbors(nodes, edges, e, "requires_skill") for e in esco["dst"]]) if len(esco) else pd.DataFrame()
    return {"occupation": nodes.loc[nodes["id"] == oid, "label"].tolist(),
            "onet_skills": neighbors(nodes, edges, oid, "requires_skill").sort_values("value", ascending=False),
            "esco_matches": esco, "esco_skills": esco_sk,
            "technologies": neighbors(nodes, edges, oid, "uses_technology"),
            "industries": neighbors(nodes, edges, oid, "employs", "in").sort_values("value", ascending=False),
            "education": neighbors(nodes, edges, oid, "typical_education"),
            "related": neighbors(nodes, edges, oid, "related_to"),
            "ai_demand_effect": neighbors(nodes, edges, oid, "changes_demand", "in"),
            "regulation": neighbors(nodes, edges, oid, "subject_to")}
