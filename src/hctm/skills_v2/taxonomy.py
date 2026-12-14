"""Hierarchical skill taxonomy (three levels) from O*NET 31.0 and ESCO 1.2.1, with prerequisite links.

Level 1 foundational capabilities : O*NET abilities, O*NET basic ('essential') skills, ESCO transversal skills
Level 2 professional competencies : O*NET cross-functional ('transferable') skills, knowledge, generalised work
                                    activities; ESCO cross-sector skills
Level 3 specific technical skills : O*NET Technology Skills (named software/technologies, with 'hot' and 'in demand'
                                    flags from job postings); ESCO sector- and occupation-specific skills
Links: ESCO skill->skill 'essential'/'optional' relations (prerequisite-type, official), ESCO broader hierarchy, and
derived O*NET Level-2 -> Level-3 associations (which technologies are used where an element matters; class 'derived')."""
from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ESCO = "ESCO dataset - v1.2.1 - classification - en - csv.zip"


def build(man: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = []
    z = zipfile.ZipFile(man / "db_31_0_csv.zip")
    for f, lvl, kind in [("abilities.csv", 1, "O*NET ability"), ("essential_skills.csv", 1, "O*NET basic skill"),
                         ("transferable_skills.csv", 2, "O*NET cross-functional skill"), ("knowledge.csv", 2, "O*NET knowledge"),
                         ("work_activities.csv", 2, "O*NET work activity")]:
        d = pd.read_csv(z.open(f"db_31_0_csv/{f}")).drop_duplicates("Element ID")
        rows.append(pd.DataFrame({"id": "onet:" + d["Element ID"], "label": d["Element Name"], "level": lvl, "kind": kind, "source": "O*NET 31.0"}))
    t = pd.read_csv(z.open("db_31_0_csv/software_skills.csv"))
    g = t.groupby("Workplace Example").agg(cls=("Element Name", "first"), hot=("Hot Technology", lambda s: (s == "Y").any()),
                                            in_demand=("In Demand", lambda s: (s == "Y").any()), occupations=("O*NET-SOC Code", "nunique")).reset_index()
    rows.append(pd.DataFrame({"id": "tech:" + g["Workplace Example"], "label": g["Workplace Example"], "level": 3, "kind": "O*NET technology (" + g["cls"] + ")",
                              "source": "O*NET 31.0 Technology Skills", "hot": g["hot"], "in_demand": g["in_demand"], "occupations": g["occupations"]}))
    e = zipfile.ZipFile(man / ESCO)
    sk = pd.read_csv(e.open("skills_en.csv"))
    tv = set(pd.read_csv(e.open("transversalSkillsCollection_en.csv"))["conceptUri"])
    lvl = np.where(sk["conceptUri"].isin(tv) | (sk["reuseLevel"] == "transversal"), 1,
                   np.where(sk["reuseLevel"] == "cross-sector", 2, 3))
    rows.append(pd.DataFrame({"id": "esco:" + sk["conceptUri"].str.rsplit("/", n=1).str[-1], "label": sk["preferredLabel"], "level": lvl,
                              "kind": "ESCO " + sk["skillType"].fillna("") + " (" + sk["reuseLevel"].fillna("unspecified") + ")", "source": "ESCO 1.2.1"}))
    tax = pd.concat(rows, ignore_index=True)
    rel = pd.read_csv(e.open("skillSkillRelations_en.csv"))
    links = pd.DataFrame({"src": "esco:" + rel["originalSkillUri"].str.rsplit("/", n=1).str[-1],
                          "dst": "esco:" + rel["relatedSkillUri"].str.rsplit("/", n=1).str[-1],
                          "relation": rel["relationType"], "source": "ESCO 1.2.1 skillSkillRelations", "evidence": "official_classification"})
    return tax, links


def element_tech_links(W: pd.DataFrame, e: pd.Series, tech31: pd.DataFrame, names: pd.Series, top: int = 8,
                       min_occ: int = 5, max_reach: float = 0.25) -> pd.DataFrame:
    """For each O*NET element: technologies whose users rely on it most (employment-weighted mean importance of the
    element among occupations listing the technology, minus its overall mean). Ubiquitous tools (listed by > 25% of
    occupations, e.g. office suites, email) are excluded so the result is a specific competency, not generic software."""
    X = pd.crosstab(tech31["tech"], tech31["soc"]).reindex(columns=W.index, fill_value=0).clip(upper=1)
    reach = X.sum(1)
    X = X[(reach >= min_occ) & (reach <= max_reach * len(W))]
    ew = X.mul(e.reindex(W.index).fillna(0).to_numpy(), axis=1)
    m = (ew @ W) / ew.sum(1).to_numpy()[:, None]
    lift = m - (W.mul(e.reindex(W.index).fillna(0), axis=0).sum() / e.reindex(W.index).fillna(0).sum())
    label = tech31.drop_duplicates("tech").set_index("tech")["ex"]
    out = []
    for el in W.columns:
        s = lift[el].nlargest(top)
        out.append(pd.DataFrame({"element": el, "element_name": names.get(el, el), "tech": s.index, "technology": label.reindex(s.index).to_numpy(),
                                 "lift": s.to_numpy(), "occupations": reach.reindex(s.index).to_numpy()}))
    return pd.concat(out, ignore_index=True)
