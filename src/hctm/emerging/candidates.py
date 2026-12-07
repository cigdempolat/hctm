"""Phase 9: candidate emerging work clusters, their evidence, features and the Emerging Occupation Index.

Two routes to candidates (both kept, labeled by route):
  topic     bursting terms (recent vs older O*NET task text) grouped by document co-occurrence; evidence = recently
            dated task statements and emerging tasks that contain the topic's terms, across occupations
  semantic  agglomerative clusters of emerging tasks classed as new work (novelty above the 75th percentile of the
            novelty that ordinary existing tasks have relative to each other)
Features (each reported separately; direction: higher = more "emerging"):
  novelty            mean novelty of the candidate's emerging tasks (0 if none)
  breadth            number of distinct host occupations
  recency            share of evidence dated 2025 or later
  persistence        number of distinct O*NET update dates in the evidence (signal repeats over time)
  demand_growth      BLS 2025-35 growth of host occupations, weighted by evidence count
  viability          BLS median wage of hosts relative to the all-occupation median (log ratio)
  complementarity    host share of task time not exposed to AI (Eloundou E0) x face-to-face work context (0-1)
  tech_dependency    share of evidence mentioning technology terms
  (reported, not in the index) ai_saved_2030: Phase 8 v3 AI hours saved in hosts, base scenario
Emerging Occupation Index = mean of the eight standardized features, equal weights [assumption]. It ranks
candidates; it is not a probability that an occupation will emerge.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.emerging import engine as E

FEATURES = ["novelty", "breadth", "recency", "persistence", "demand_growth", "viability", "complementarity", "tech_dependency"]


def new_work_threshold(Zts: np.ndarray, sample: int = 3000, seed: int = 0, q: float = 0.75) -> float:
    """q-quantile of leave-one-out novelty of existing task statements (how unusual ordinary tasks are)."""
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(Zts), min(sample, len(Zts)), replace=False)
    S = Zts[idx] @ Zts.T
    S[np.arange(len(idx)), idx] = -1
    return float(np.quantile(1 - S.max(axis=1), q))


def stem(term: str) -> str:
    """Crude plural folding so 'drone' and 'drones' group together."""
    return " ".join(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in term.split())


def topic_groups(bursts: pd.DataFrame, docs: list[str], top: int = 40, min_overlap: float = 0.5,
                 max_older: int = 1) -> list[list[str]]:
    """Group bursting terms (few or no older uses) whose document sets overlap by >= min_overlap (on the smaller
    set) or that share a plural-folded form."""
    cand = bursts[(bursts["older_docs"] <= max_older)].head(top)["term"].tolist()
    norm = [E.normalize(d) for d in docs]
    sets = {t: {i for i, d in enumerate(norm) if f" {t} " in f" {d} "} for t in cand}
    groups: list[list[str]] = []
    for t in cand:
        for g in groups:
            ref = set.union(*(sets[x] for x in g))
            st = set(stem(t).split())
            if any(st & set(stem(x).split()) for x in g) or \
                    (sets[t] and ref and len(sets[t] & ref) / min(len(sets[t]), len(ref)) >= min_overlap):
                g.append(t)
                break
        else:
            groups.append([t])
    return groups


def host_table(paths, ep: pd.DataFrame, tasks: pd.DataFrame, wc: pd.DataFrame, occ_v3: pd.DataFrame | None) -> pd.DataFrame:
    e = ep[ep["type"] == "Line item"].set_index("soc")
    h = pd.DataFrame({"growth": e["emp_proj_k"] / e["emp_base_k"] - 1, "median_wage": e["median_wage"],
                      "occupation": e["occupation"], "education": e.get("education")})
    w = tasks["weight"] / tasks.groupby("soc")["weight"].transform("sum")
    h["e0_share"] = (w * (tasks["exposure"] == "E0")).groupby(tasks["soc"]).sum().reindex(h.index)
    f2f = wc.assign(soc=wc["O*NET-SOC Code"].str[:7]).groupby("soc")["face_to_face"].mean()
    h["face_to_face"] = ((f2f - 1) / 4).reindex(h.index)
    if occ_v3 is not None:
        h["ai_saved_2030"] = occ_v3.set_index("soc")["ai_saved_v3_pct"].reindex(h.index)
    return h


def distinctive_skills(skills: pd.DataFrame, socs: list[str], k: int = 6) -> str:
    """Skills whose importance in the host occupations most exceeds their average importance across all occupations."""
    s = skills.assign(soc=skills["O*NET-SOC Code"].str[:7])
    lift = s[s["soc"].isin(socs)].groupby("Element Name")["Data Value"].mean() - s.groupby("Element Name")["Data Value"].mean()
    return ", ".join(lift.sort_values(ascending=False).head(k).index)


def evidence_rows(texts: pd.DataFrame, terms: list[str]) -> pd.DataFrame:
    pat = "|".join(rf"\b{t}\b" for t in terms)
    return texts[texts["norm"].str.contains(pat, regex=True)]


def features(ev: pd.DataFrame, hosts: pd.DataFrame, wage_median: float) -> dict:
    h = hosts.reindex(ev["soc"].unique())
    cnt = ev["soc"].value_counts().reindex(h.index).fillna(0)
    wts = cnt / max(cnt.sum(), 1)
    nov = ev.loc[ev["kind"] == "emerging", "novelty"]
    return {"novelty": float(nov.mean()) if len(nov) else 0.0, "breadth": int(ev["soc"].nunique()),
            "recency": float((ev["t"] >= 2025).mean()), "persistence": int(ev["t"].round(2).nunique()),
            "demand_growth": float(np.nansum(wts * h["growth"].fillna(0))),
            "viability": float(np.log(np.nansum(wts * h["median_wage"].fillna(wage_median)) / wage_median)),
            "complementarity": float(np.nansum(wts * (h["e0_share"].fillna(0) * h["face_to_face"].fillna(0.5)))),
            "tech_dependency": float(ev["norm"].str.contains(E.TECH_TERMS, regex=True).mean()),
            "ai_saved_2030": float(np.nansum(wts * h["ai_saved_2030"].fillna(0))) if "ai_saved_2030" in h else np.nan,
            "n_evidence": int(len(ev)), "n_emerging": int((ev["kind"] == "emerging").sum())}


def index(cands: pd.DataFrame, weights: dict | None = None) -> pd.Series:
    w = weights or {f: 1.0 for f in FEATURES}
    Z = (cands[FEATURES] - cands[FEATURES].mean()) / cands[FEATURES].std(ddof=0).replace(0, 1)
    return (Z * pd.Series(w)).sum(axis=1) / sum(w.values())
