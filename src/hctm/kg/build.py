"""Builds the knowledge graph from traceable sources already in the repository. Each builder returns
(nodes, edges) DataFrames with the schema fields; nothing is typed in by hand except the mapping files that are
themselves classed X/H in data/catalog (and are labelled so on every edge)."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from hctm.kg import resolve as RS

ONET = "db_31_0_csv.zip"
ESCO = "ESCO dataset - v1.2.1 - classification - en - csv.zip"
XWALK = "ONET_(Occupations)_0_updated.csv"
ONET_DATE, ESCO_DATE = "2026-11", "2025-12"


def _n(ids, typ, labels, source, attrs=None):
    return pd.DataFrame({"id": list(ids), "type": typ, "label": list(labels), "source": source,
                         "attrs": np.asarray(attrs) if isinstance(attrs, (pd.Series, list, np.ndarray)) else (attrs if attrs is not None else "")})


def _e(src, dst, rel, value=np.nan, unit="", source="", date="", evidence="derived", strength="", unc="",
       scen="none", val="not_applicable"):
    n = len(src)
    # positional values only: pandas Series keep their own index, which would silently misalign rows
    v = lambda x: np.asarray(x) if isinstance(x, (pd.Series, pd.Index, list, np.ndarray)) else x
    return pd.DataFrame({"src": np.asarray(list(src)), "dst": np.asarray(list(dst)), "relation": rel, "value": v(value), "unit": v(unit),
                         "source": v(source), "source_date": v(date), "evidence": v(evidence), "strength": v(strength),
                         "uncertainty": v(unc), "scenario_dependency": v(scen), "validation_status": v(val)}, index=range(n))


def _onet(man: Path, f: str) -> pd.DataFrame:
    return pd.read_csv(zipfile.ZipFile(man / ONET).open(f"db_31_0_csv/{f}"))


# ------------------------------------------------------------------ O*NET: occupations, tasks, skills, technology, education
def onet(man: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    occ = _onet(man, "occupation_data.csv")
    occ["soc"] = occ["O*NET-SOC Code"].str[:7]
    o = occ.drop_duplicates("soc")
    nodes = [_n(RS.occ_id(o["soc"]), "occupation", o["Title"], "O*NET 31.0 / SOC 2018")]
    src = "O*NET 31.0 database"
    # tasks (core and supplemental)
    ts = _onet(man, "task_statements.csv")
    ts["soc"] = ts["O*NET-SOC Code"].str[:7]
    ts = ts.drop_duplicates("Task ID")
    nodes.append(_n("task:" + ts["Task ID"].astype(str), "task", ts["Task"], src, ts["Task Type"].fillna("")))
    edges = [_e(RS.occ_id(ts["soc"]), "task:" + ts["Task ID"].astype(str), "performs", unit="", source=src, date=ONET_DATE,
                evidence="official_classification", strength=ts["Task Type"].fillna(""), val="not_applicable")]
    # skills + knowledge (importance)
    for f in ("essential_skills.csv", "transferable_skills.csv", "knowledge.csv"):
        d = _onet(man, f)
        d = d[d["Scale ID"] == "IM"].assign(soc=lambda x: x["O*NET-SOC Code"].str[:7])
        g = d.groupby(["soc", "Element ID", "Element Name"], as_index=False)["Data Value"].mean()
        nodes.append(_n("skill:onet:" + g.drop_duplicates("Element ID")["Element ID"], "skill",
                        g.drop_duplicates("Element ID")["Element Name"], src, "onet_" + f.split(".")[0]))
        g = g[g["Data Value"] >= 3]
        edges.append(_e(RS.occ_id(g["soc"]), "skill:onet:" + g["Element ID"], "requires_skill", g["Data Value"], "importance 1-5",
                        src, ONET_DATE, "official_statistics", "importance>=3", "survey SE in O*NET", val="not_applicable"))
    # technology
    t = _onet(man, "software_skills.csv").assign(soc=lambda x: x["O*NET-SOC Code"].str[:7])
    t["tech_id"] = RS.tech_id(t["Workplace Example"])
    tn = t.drop_duplicates("tech_id")
    nodes.append(_n(tn["tech_id"], "technology", tn["Workplace Example"], src, "class=" + tn["Element Name"].astype(str)))
    te = t.groupby(["soc", "tech_id"], as_index=False).agg(hot=("Hot Technology", lambda s: (s == "Y").any()))
    edges.append(_e(RS.occ_id(te["soc"]), te["tech_id"], "uses_technology", te["hot"].astype(float), "hot technology flag",
                    src, ONET_DATE, "official_classification", np.where(te["hot"], "hot", ""), val="not_applicable"))
    # education
    ed = _onet(man, "education.csv")
    ed = ed[ed["Scale ID"] == "RL"].assign(soc=lambda x: x["O*NET-SOC Code"].str[:7])
    cats = _onet(man, "education_categories.csv")
    cats = cats[cats["Scale ID"] == "RL"].set_index("Category")["Category Description"]
    g = ed.groupby(["soc", "Category"], as_index=False)["Data Value"].mean()
    g = g[g["Data Value"] >= 10]
    nodes.append(_n("edu:" + cats.index.astype(int).astype(str), "education", cats.values, src))
    edges.append(_e(RS.occ_id(g["soc"]), "edu:" + g["Category"].astype(int).astype(str), "typical_education", g["Data Value"], "% of incumbents",
                    src, ONET_DATE, "official_statistics", "share>=10%", val="not_applicable"))
    # related occupations
    r = _onet(man, "related_occupations.csv")
    r = r.assign(a=r["O*NET-SOC Code"].str[:7], b=r["Related O*NET-SOC Code"].str[:7])
    r = r[r.a != r.b].drop_duplicates(["a", "b"])
    edges.append(_e(RS.occ_id(r["a"]), RS.occ_id(r["b"]), "related_to", r["Index"], "rank", src, ONET_DATE,
                    "official_classification", r["Relatedness Tier"], val="not_applicable"))
    return pd.concat(nodes), pd.concat(edges)


# ------------------------------------------------------------------ ESCO + crosswalk + EU regulated professions
def esco(man: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    z = zipfile.ZipFile(man / ESCO)
    oc = pd.read_csv(z.open("occupations_en.csv"))
    sk = pd.read_csv(z.open("skills_en.csv"))
    rel = pd.read_csv(z.open("occupationSkillRelations_en.csv"))
    br = pd.read_csv(z.open("broaderRelationsSkillPillar_en.csv"))
    src = "ESCO v1.2.1 (European Commission)"
    nodes = [_n(RS.esco_id(oc["conceptUri"]), "occupation", oc["preferredLabel"], src, "isco=" + oc["iscoGroup"].astype(str)),
             _n(RS.esco_id(sk["conceptUri"]), "skill", sk["preferredLabel"], src, sk["skillType"].fillna("") + ";reuse=" + sk["reuseLevel"].fillna(""))]
    # skill groups appear as broader targets
    grp = br[~br["broaderUri"].isin(sk["conceptUri"])].drop_duplicates("broaderUri")
    nodes.append(_n(RS.esco_id(grp["broaderUri"]), "skill", grp["broaderLabel"], src, "skill_group"))
    grp2 = br[~br["conceptUri"].isin(sk["conceptUri"]) & ~br["conceptUri"].isin(grp["broaderUri"])].drop_duplicates("conceptUri")
    nodes.append(_n(RS.esco_id(grp2["conceptUri"]), "skill", grp2["conceptLabel"], src, "skill_group"))
    edges = [_e(RS.esco_id(rel["occupationUri"]), RS.esco_id(rel["skillUri"]), "requires_skill", np.where(rel["relationType"] == "essential", 1.0, 0.5),
                "1 essential / 0.5 optional", src, ESCO_DATE, "official_classification", rel["relationType"], val="not_applicable"),
             _e(RS.esco_id(br["conceptUri"]), RS.esco_id(br["broaderUri"]), "broader", source=src, date=ESCO_DATE,
                evidence="official_classification", val="not_applicable")]
    reg = oc[oc["regulatedProfessionNote"].notna() & ~oc["regulatedProfessionNote"].astype(str).str.contains("unregulated", case=False)]
    if len(reg):
        nodes.append(_n(["reg:eu_regulated_profession"], "regulation", ["Regulated profession in at least one EU member state"],
                        "ESCO regulatedProfessionNote / EU Regulated Professions Database"))
        edges.append(_e(RS.esco_id(reg["conceptUri"]), ["reg:eu_regulated_profession"] * len(reg), "subject_to", source=src, date=ESCO_DATE,
                        evidence="official_classification", strength="EU scope (not US licensing)", val="not_applicable"))
    xw = RS.crosswalk(man / XWALK)
    live = set(oc["conceptUri"])
    xw["in_esco_1_2_1"] = xw["esco_uri"].isin(live)          # crosswalk is v1.1; deprecated ESCO concepts are reported, not linked
    xw = xw[xw["in_esco_1_2_1"]].sort_values("match_value", ascending=False).drop_duplicates(["soc", "esco_uri"])
    edges.append(_e(RS.occ_id(xw["soc"]), RS.esco_id(xw["esco_uri"]), "same_as", xw["match_value"], "1 exact / 0.75 close / 0.5 broad-narrow",
                    "ESCO-O*NET crosswalk v1 (ESCO Secretariat + US DOL/ETA, Sep-2022)", "2022-09", "official_classification",
                    xw["Type of Match"], val="validated"))
    return pd.concat(nodes), pd.concat(edges), xw


# ------------------------------------------------------------------ industries: OEWS staffing, BEA input-output
def industries(root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    proc = root / "data" / "raw" / "processed"
    sec = pd.read_csv(proc / "oews_sector_2025.csv", dtype={"sector": str})
    names = sec.drop_duplicates("sector").set_index("sector")["sector_title"]
    nodes = [_n(RS.ind_id(names.index), "industry", names.values, "NAICS 2022 sectors (OEWS)")]
    nat = pd.read_csv(proc / "oews_national_2025.csv").drop_duplicates("soc")
    nodes.append(_n(RS.occ_id(nat["soc"]), "occupation", nat["occupation"], "BLS OEWS 2025 (SOC 2018; no O*NET profile if O*NET lacks it)"))
    s = sec[sec["employment"] > 0]
    edges = [_e(RS.ind_id(s["sector"]), RS.occ_id(s["soc"]), "employs", s["employment"], "jobs", "BLS OEWS May 2025 (industry-specific)",
                "2026-03", "official_statistics", unc="OEWS relative standard errors", val="not_applicable")]
    L = pd.read_csv(proc / "bea_total_requirements_2025.csv", index_col=0)
    from hctm.labor_v2 import model as M
    # aggregate BEA industries to sectors: mean requirement of a sector's industries on another sector
    Ls = L.copy()
    Ls.index = [M.bea_sector(c) for c in Ls.index]
    Ls.columns = [M.bea_sector(c) for c in Ls.columns]
    Ls = Ls.groupby(level=0).sum().T.groupby(level=0).mean()      # rows: buyer sector, cols: supplier sector
    st = Ls.stack().reset_index()
    st.columns = ["buyer", "supplier", "v"]
    st = st[(st.buyer != st.supplier) & (st.v >= 0.02) & st.buyer.isin(names.index) & st.supplier.isin(names.index)]
    edges.append(_e(RS.ind_id(st["buyer"]), RS.ind_id(st["supplier"]), "buys_from", st["v"], "$ supplier output per $ buyer final demand",
                    "BEA total requirements 2025 (summary)", "2025", "official_statistics", ">=0.02", val="not_applicable"))
    return pd.concat(nodes), pd.concat(edges)


# ------------------------------------------------------------------ human needs, technologies that save household time
def needs(root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    cat = yaml.safe_load((root / "data" / "catalog" / "human_needs.yaml").read_text())
    nodes, edges = [], []
    for k, d in cat["domains"].items():
        nodes.append(_n([f"need:{k}"], "need", [k.replace("_", " ")], "data/catalog/human_needs.yaml (Phase 9b)"))
        sec = d.get("sectors", {}) or {}
        if sec:
            edges.append(_e([f"need:{k}"] * len(sec), RS.ind_id(list(sec)), "served_by", list(sec.values()), "share of sector PCE",
                            "human_needs.yaml", "2026-12", "assumption", "X mapping", val="unvalidated"))
        drv = d.get("drivers", []) or []
        if drv:
            nodes.append(_n(RS.tech_id(drv), "technology", drv, "human_needs.yaml drivers"))
            edges.append(_e([f"need:{k}"] * len(drv), RS.tech_id(drv), "time_saved_by", source="human_needs.yaml", date="2026-12",
                            evidence="hypothesis", strength="H", scen="adoption scenario", val="unvalidated"))
    return (pd.concat(nodes), pd.concat(edges)) if edges else (pd.concat(nodes), pd.DataFrame())


# ------------------------------------------------------------------ capability / exposure, regulated tasks
def capability(root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    t = pd.read_csv(sorted((root / "data" / "catalog" / "task_capability").glob("v*.csv.gz"))[-1])
    t = t.drop_duplicates("task_id")
    fc = pd.read_csv(root / "reports" / "phase2" / "capability_forecast.csv")
    r30 = fc.iloc[(fc["t"] - 2030).abs().argmin()]
    nodes = [_n(["cap:llm_text"], "capability", ["LLM text and code capability (task horizon)"], "METR runs; Phase 2 ensemble",
                f"median_hours_2030={r30['median_hours']:.0f};p10={r30['p10_hours']:.0f};p90={r30['p90_hours']:.0f}"),
             _n(["tech:generative_ai"], "technology", ["Generative AI (LLMs) and robots"], "HCTM scenario technology")]
    ex = t[t["exposure"].isin(["E1", "E2"])]
    edges = [_e("task:" + ex["task_id"].astype(str), ["cap:llm_text"] * len(ex), "exposed_to", np.where(ex["exposure"] == "E1", 1.0, 0.5),
                "1 direct (E1) / 0.5 with tools (E2)", "Eloundou, Manning, Mishkin & Rock (2024) Science 384:1306", "2023",
                "peer_reviewed", ex["exposure"], "label noise (GPT-4 and human annotators)", val="partially_validated")]
    rg = t[t["regulated"].astype(bool)]
    if len(rg):
        nodes.append(_n(["reg:us_licensed_or_high_consequence"], "regulation",
                         ["Task in a licensed or high-consequence context (derived from O*NET work context)"], "HCTM task_capability v2026.12"))
        occ = rg.drop_duplicates("soc")
        edges.append(_e(RS.occ_id(occ["soc"]), ["reg:us_licensed_or_high_consequence"] * len(occ), "subject_to", source="task_capability v2026.12 'regulated' flag",
                        date="2026-12", evidence="derived", strength="derived flag, not a legal source", val="unvalidated"))
    return pd.concat(nodes), pd.concat(edges)


# ------------------------------------------------------------------ model outputs: bottlenecks, Phase 16 demand effects
def model_outputs(root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    nodes, edges = [], []
    bm = root / "reports" / "phase10" / "bottlenecks_measured.csv"
    if bm.exists():
        b = pd.read_csv(bm)
        g = b.groupby("resource")["pressure"].agg(["min", "max"]).reset_index()
        nodes.append(_n("bottleneck:" + g["resource"].str.replace(" ", "_"), "bottleneck", g["resource"], "Phase 10 bottlenecks_measured.csv",
                        "pressure=" + g["min"].round(2).astype(str) + "-" + g["max"].round(2).astype(str)))
        ind = {"energy": "22", "compute (intelligence supply)": "51"}
        g = g[g["resource"].isin(ind)]
        edges.append(_e("bottleneck:" + g["resource"].str.replace(" ", "_"), RS.ind_id(g["resource"].map(ind)), "constrains", g["min"],
                        "required growth / historical p90 capacity growth", "HCTM Phase 10 (BLS EP, BEA)", "2026-12", "model_output",
                        np.where(g["min"] > 1, "binding", "not binding"), (g["max"] - g["min"]).round(2).astype(str), "AI scenario", "partially_validated"))
    oc = root / "reports" / "phase16" / "occupation_outlook.csv"
    if oc.exists():
        o = pd.read_csv(oc, dtype={"soc": str})
        o = o[(o.horizon == 2030)]
        for mech, g in o.groupby("mechanism"):
            edges.append(_e(["tech:generative_ai"] * len(g), RS.occ_id(g["soc"]), "changes_demand", g["vs_no_ai_median_pct"], "% jobs vs no-AI path, 2030",
                            "HCTM Phase 16 unified model (vintage 2026-12-10_v4_phase16)", "2026-12-10", "model_output", g["category"],
                            "80% range in reports/phase16/occupation_outlook.csv", f"pooled scenarios; mechanism={mech}",
                            "partially_validated"))
    return (pd.concat(nodes) if nodes else pd.DataFrame()), (pd.concat(edges) if edges else pd.DataFrame())


def build(root: Path) -> dict:
    man = root / "data" / "raw" / "manual"
    parts = {"onet": onet(man), "industries": industries(root), "needs": needs(root), "capability": capability(root),
             "model": model_outputs(root)}
    es = esco(man)
    parts["esco"] = es[:2]
    nodes = pd.concat([p[0] for p in parts.values() if len(p[0])], ignore_index=True)
    edges = pd.concat([p[1] for p in parts.values() if len(p[1])], ignore_index=True)
    nodes = nodes.drop_duplicates("id", keep="first").reset_index(drop=True)
    nodes["attrs"] = nodes["attrs"].fillna("").astype(str)
    edges["value"] = pd.to_numeric(edges["value"], errors="coerce")
    for c in ("unit", "source", "source_date", "evidence", "strength", "uncertainty", "scenario_dependency", "validation_status"):
        edges[c] = edges[c].fillna("").astype(str)
    return {"nodes": nodes, "edges": edges, "crosswalk": es[2], "parts": {k: (len(v[0]), len(v[1])) for k, v in parts.items()}}
