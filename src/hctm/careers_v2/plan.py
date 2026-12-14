"""Learning plans from validated prerequisites, not from O*NET level gaps. For a move from occupation A to B:
missing = ESCO skills the crosswalked ESCO occupation(s) of B need (essential 1.0, optional 0.5) that A's ESCO occupation(s) do not have.
Each missing skill is expanded through ESCO skill-skill prerequisite links (the related skill is essential/optional for the original skill;
interpretation of the official relation, depth 2) and sequenced in layers: a skill is learnable once all its missing prerequisites are
done. No durations are produced (no source). Formal education is reported only as the O*NET-modal required education category.
Specific technologies come from O*NET Technology Skills of B that A's occupation lacks, ordered by Phase 19 momentum (ubiquitous tools excluded)."""
from __future__ import annotations

import numpy as np
import pandas as pd

MAX_SKILLS = 12


class PlanData:
    def __init__(self, nd, ed, prereq, tech_outlook, edu_dist=None):
        self.label = nd.set_index("id").label.to_dict()
        same = ed[ed.relation == "same_as"]
        self.esco_of = same.groupby("src").dst.apply(list).to_dict()
        req = ed[(ed.relation == "requires_skill") & ed.src.str.startswith("esco:") & ed.dst.str.startswith("esco:")]
        self.req = {s: dict(zip(g.dst, g.value)) for s, g in req.groupby("src")}
        self.prereq = {s: list(g.dst) for s, g in prereq.groupby("src")}
        self.prereq_kind = {(r.src, r.dst): r.relation for r in prereq.itertuples()}
        tech = ed[ed.relation == "uses_technology"]
        self.tech_of = tech.groupby("src").dst.apply(set).to_dict()
        self.tech_mom = {"tech:" + str(r.tech): r.momentum_25_31 for r in tech_outlook[tech_outlook.specific == True].itertuples()}  # noqa: E712
        self.licensed = set(ed[ed.relation == "subject_to"].src)
        self.edu_dist = edu_dist

    def esco_skills(self, soc: str) -> dict:
        out = {}
        for e in self.esco_of.get(f"occ:{soc}", []):
            for k, v in self.req.get(e, {}).items():
                out[k] = max(out.get(k, 0), v)
        return out


def learning_plan(pd_: PlanData, src: str, dst: str) -> dict:
    have = pd_.esco_skills(src)
    need = pd_.esco_skills(dst)
    if not need:
        return {"status": "no ESCO crosswalk for the destination occupation", "stages": [], "technologies": [], "licensed": f"occ:{dst}" in pd_.licensed}
    missing = {k: v for k, v in need.items() if k not in have}
    ranked = sorted(missing, key=lambda k: -missing[k])[:MAX_SKILLS]
    universe = set(ranked)
    # depth-2 prerequisite closure of the missing skills that the user does not already have
    for _ in range(2):
        for s in list(universe):
            for p in pd_.prereq.get(s, []):
                if p not in have:
                    universe.add(p)
    stages, done, rest = [], set(have), set(universe)
    for _ in range(6):
        ready = [s for s in rest if all((p in done) or (p not in rest) for p in pd_.prereq.get(s, []))]
        if not ready:
            break
        ready = sorted(ready, key=lambda k: (-missing.get(k, 0), pd_.label.get(k, k)))
        stages.append([{"skill": pd_.label.get(s, s), "needed_for_destination": s in missing, "weight": missing.get(s, 0.0),
                        "prerequisites_required": [pd_.label.get(p, p) for p in pd_.prereq.get(s, []) if p in universe]} for s in ready])
        done |= set(ready); rest -= set(ready)
    techs = sorted(pd_.tech_of.get(f"occ:{dst}", set()) - pd_.tech_of.get(f"occ:{src}", set()), key=lambda t: -pd_.tech_mom.get(t, -9))
    techs = [pd_.label.get(t, t) for t in techs if t in pd_.tech_mom][:6]
    edu = None
    if pd_.edu_dist is not None and dst in pd_.edu_dist.index:
        e = pd_.edu_dist.loc[dst].sort_values(ascending=False)
        edu = [(k, round(float(v), 1)) for k, v in e.head(2).items()]
    return {"status": "ok", "missing_skills": len(missing), "shared_skills": len(set(need) & set(have)), "stages": stages, "technologies": techs,
            "typical_education": edu, "licensed": f"occ:{dst}" in pd_.licensed, "duration": "unknown (no source; not derived from O*NET level gaps)"}
