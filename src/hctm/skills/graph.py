"""Knowledge graph as node and edge tables (portable: CSV, loadable into networkx/Neo4j/pandas).

Nodes: skill/knowledge (68), occupation (SOC), task (O*NET 31.0), industry (20 BEA sectors), technology (O*NET
31.0 software/technology examples), ESCO occupation (via Nesta's O*NET-ESCO crosswalk, CC BY 4.0 / MIT).
Edges: occupation-skill (importance, level), occupation-task, occupation-industry (share of the occupation's
employment in the sector, OEWS 2025 staffing), occupation-technology (hot flag), occupation-ESCO (crosswalk
confidence). Occupation attributes: employment 2025, BLS 2035, median wage, education years, AI hours saved 2030."""
from __future__ import annotations

import pandas as pd


def build(IM: pd.DataFrame, LV: pd.DataFrame, occ: pd.DataFrame, tasks: pd.DataFrame, staff: pd.DataFrame,
          tech: pd.DataFrame, esco: pd.DataFrame, sector_names: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    nodes = [pd.DataFrame({"id": "occ:" + occ.index, "type": "occupation", "label": occ["occupation"],
                           **{c: occ[c] for c in occ.columns if c != "occupation"}})]
    nodes.append(pd.DataFrame({"id": "skill:" + IM.columns.str.split(" ").str[0], "type": "skill",
                               "label": IM.columns.str.split(" ", n=1).str[1],
                               "kind": ["knowledge" if c.startswith("2.C") else "skill" for c in IM.columns]}))
    nodes.append(pd.DataFrame({"id": "task:" + tasks["task_id"].astype(str), "type": "task", "label": tasks["task"]}))
    nodes.append(pd.DataFrame({"id": [f"ind:{s}" for s in staff.columns], "type": "industry",
                               "label": [sector_names.get(s, s) for s in staff.columns]}))
    techs = tech.drop_duplicates("example")
    nodes.append(pd.DataFrame({"id": "tech:" + techs["example"], "type": "technology", "label": techs["example"],
                               "kind": techs["technology"]}))
    ez = esco.drop_duplicates("concept_uri")
    nodes.append(pd.DataFrame({"id": "esco:" + ez["concept_uri"], "type": "esco_occupation", "label": ez["esco_occupation"]}))
    e1 = IM.stack().rename("importance").reset_index().rename(columns={"level_1": "key", "key": "key"})
    e1.columns = ["soc", "key", "importance"]
    lv = LV.stack().rename("level").reset_index()
    lv.columns = ["soc", "key", "level"]
    e1 = e1.merge(lv, on=["soc", "key"], how="left")
    edges = [pd.DataFrame({"source": "occ:" + e1["soc"], "target": "skill:" + e1["key"].str.split(" ").str[0],
                           "type": "requires", "weight": e1["importance"], "level": e1["level"]})]
    edges.append(pd.DataFrame({"source": "occ:" + tasks["soc"], "target": "task:" + tasks["task_id"].astype(str), "type": "performs"}))
    sh = staff.div(staff.sum(axis=1), axis=0).stack().rename("weight").reset_index()
    sh.columns = ["soc", "sector", "weight"]
    sh = sh[sh["weight"] > 0.01]
    edges.append(pd.DataFrame({"source": "occ:" + sh["soc"], "target": "ind:" + sh["sector"], "type": "employed_in", "weight": sh["weight"]}))
    edges.append(pd.DataFrame({"source": "occ:" + tech["soc"], "target": "tech:" + tech["example"], "type": "uses",
                               "hot": tech["hot"]}))
    es = esco.assign(soc=esco["onet_code"].str[:7])
    edges.append(pd.DataFrame({"source": "occ:" + es["soc"], "target": "esco:" + es["concept_uri"], "type": "esco_match",
                               "weight": es["confidence"]}))
    N, E = pd.concat(nodes, ignore_index=True), pd.concat(edges, ignore_index=True)
    E = E[E["source"].isin(N["id"]) & E["target"].isin(N["id"])].drop_duplicates(["source", "target", "type"])
    return N, E
