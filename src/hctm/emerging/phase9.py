"""Phase 9 runner: emerging work candidates from O*NET 31.0 text signals (historical validation pending data)."""
from __future__ import annotations

import datetime as dt
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from hctm.config import Paths
from hctm.emerging import candidates as C
from hctm.emerging import engine as E


def _zip(paths: Paths) -> Path:
    return next(p for p in (paths.raw / "manual").glob("*.zip") if any(n.endswith("emerging_tasks.csv") for n in zipfile.ZipFile(p).namelist()))


def load_skills(z: zipfile.ZipFile) -> pd.DataFrame:
    parts = [pd.read_csv(z.open(next(n for n in z.namelist() if n.endswith(f)))) for f in
             ("essential_skills.csv", "transferable_skills.csv", "knowledge.csv")]
    s = pd.concat(parts)
    return s[s["Scale ID"] == "IM"]


def tech_examples(soft: pd.DataFrame, socs: list[str], terms: list[str], k: int = 5) -> str:
    """Hot technologies most over-represented in the host occupations relative to all occupations (min 2 hosts)."""
    hot = soft[soft["Hot Technology"] == "Y"].assign(soc=lambda d: d["O*NET-SOC Code"].str[:7])
    n_all, n_h = hot["soc"].nunique(), max(len(set(socs)), 1)
    share_h = hot[hot["soc"].isin(socs)].groupby("Workplace Example")["soc"].nunique() / n_h
    share_a = hot.groupby("Workplace Example")["soc"].nunique() / n_all
    cnt = hot[hot["soc"].isin(socs)].groupby("Workplace Example")["soc"].nunique()
    lift = (share_h / share_a.reindex(share_h.index))[cnt >= 2]
    return ", ".join(lift.sort_values(ascending=False).head(k).index)


def run(paths: Paths, dim: int = 200, quick: bool = False, write: bool = True) -> dict:
    out = paths.root / "reports" / "phase9" if write else Path("/tmp/phase9_scratch")
    (out / "vintages").mkdir(parents=True, exist_ok=True)
    zp = _zip(paths)
    z = zipfile.ZipFile(zp)
    ts, em = E.load_corpus(zp)
    emb = E.Embedder(dim).fit(list(ts["text"]) + list(em["text"]))
    Zt, Ze = emb.transform(ts["text"]), emb.transform(em["text"])
    nv = E.novelty(em, Ze, ts, Zt)
    em = em.merge(nv, on="em_id")
    keep = E.dedupe(em, Ze)
    em["duplicate"] = ~keep
    thr = C.new_work_threshold(Zt)
    em["new_work"] = (em["category"] == "New") & (em["novelty"] >= thr) & keep
    em.to_csv(out / "emerging_tasks_scored.csv", index=False)
    # bursting terms: recent (2024+) task statements and new emerging tasks vs task statements dated before 2020
    recent = pd.concat([ts[ts["t"] >= 2024][["text"]], em[(em["t"] >= 2024) & (em["category"] == "New")][["text"]]])
    older = ts[ts["t"] < 2020]
    bursts = E.term_bursts(recent["text"].tolist(), older["text"].tolist(), min_recent=4)
    bursts.to_csv(out / "term_bursts.csv", index=False)
    texts = pd.concat([ts.assign(kind="statement", novelty=np.nan)[["soc", "Title", "text", "t", "kind", "novelty"]],
                       em.assign(kind="emerging")[["soc", "Title", "text", "t", "kind", "novelty"]]], ignore_index=True)
    texts["norm"] = texts["text"].map(E.normalize)
    proc = paths.raw / "processed"
    from hctm.labor_v2.phase3 import load_inputs
    inp = load_inputs(paths)
    occ_v3 = pd.read_csv(paths.root / "reports" / "phase8" / "tasks_occupations_2030.csv", dtype={"soc": str})
    hosts = C.host_table(paths, pd.read_csv(proc / "ep_occupation.csv"), inp["tasks"], pd.read_csv(proc / "onet_work_context.csv"), occ_v3)
    wage_med = float(hosts["median_wage"].median())
    sec = pd.read_csv(proc / "oews_sector_2025.csv", dtype={"sector": str})
    rows = []
    for g in C.topic_groups(bursts, recent["text"].tolist()):
        ev = C.evidence_rows(texts[(texts["t"] >= 2024) | (texts["kind"] == "emerging")], g)
        # require spread across >= 2 major SOC groups and at least one emerging task: a burst confined to one
        # family, or seen only in routinely re-reviewed statements, mostly reflects O*NET's update schedule
        if ev["soc"].str[:2].nunique() < 2 or (ev["kind"] == "emerging").sum() < 1:
            continue
        rows.append({"route": "topic", "label": " / ".join(g[:3]), "terms": g, "evidence": ev, **C.features(ev, hosts, wage_med)})
    nw = em[em["new_work"]].reset_index(drop=True)
    if len(nw) > 1:
        lab = E.cluster(Ze[nw["em_id"].to_numpy()], threshold=0.75)
        stab = E.stability(Ze[nw["em_id"].to_numpy()], lab, 0.75, n_boot=10 if quick else 30)
        for c in np.unique(lab):
            m = nw[lab == c]
            if m["soc"].nunique() < 2 or len(m) < 3:
                continue
            ev = texts[(texts["kind"] == "emerging") & texts["text"].isin(m["text"])]
            rows.append({"route": "semantic", "label": E.top_terms(m["text"].tolist(), 4), "terms": [],
                         "evidence": ev, "stability": float(stab[c]), **C.features(ev, hosts, wage_med)})
    cands = pd.DataFrame(rows)
    cands["index"] = C.index(cands)
    cands = cands.sort_values("index", ascending=False).reset_index(drop=True)
    # a semantic cluster whose evidence lies mostly inside a higher-ranked topic is reported as part of that topic
    cands["part_of"] = ""
    for i in range(len(cands)):
        ti = set(cands.loc[i, "evidence"]["text"])
        for j in range(i):
            if cands.loc[j, "part_of"]:
                continue
            if len(ti & set(cands.loc[j, "evidence"]["text"])) >= 0.5 * len(ti):
                cands.loc[i, "part_of"] = cands.loc[j, "label"]
                break
    skills = load_skills(z)
    soft = pd.read_csv(z.open(next(n for n in z.namelist() if n.endswith("software_skills.csv"))))
    reports = []
    for i, r in cands.iterrows():
        ev = r["evidence"]
        hs = ev["soc"].value_counts()
        top_hosts = [f"{hosts.loc[s, 'occupation'] if s in hosts.index else s} ({n})" for s, n in hs.head(5).items()]
        sh = sec[sec["soc"].isin(hs.index)].groupby("sector_title")["employment"].sum().sort_values(ascending=False)
        g = hosts.reindex(hs.index)["growth"]
        reports.append({"rank": i + 1, "route": r["route"], "label": r["label"], "part_of": r["part_of"],
                        "index": round(float(r["index"]), 3),
                        **{f: round(float(r[f]), 3) for f in C.FEATURES}, "ai_saved_2030_pct": round(float(r["ai_saved_2030"]), 2),
                        "stability": r.get("stability", np.nan), "n_evidence": r["n_evidence"], "n_emerging": r["n_emerging"],
                        "host_occupations": "; ".join(top_hosts),
                        "industries": "; ".join(sh.head(3).index),
                        "distinctive_skills_knowledge": C.distinctive_skills(skills, list(hs.index[:8])),
                        "hot_technologies_in_hosts": tech_examples(soft, list(hs.index[:8]), r["terms"]),
                        "demand_outlook": f"hosts BLS 2025-35: {g.min() * 100:+.0f}% to {g.max() * 100:+.0f}%" if g.notna().any() else "n/a",
                        "evidence_examples": " | ".join(ev.sort_values("t", ascending=False)["text"].head(3)),
                        "evidence_dates": f"{ev['t'].min():.1f}-{ev['t'].max():.1f}",
                        "uncertainty": "low evidence" if r["n_evidence"] < 5 else ("moderate" if r["n_evidence"] < 15 else "broader evidence"),
                        "emergence_window": "not estimated: needs SOC 2010/2018 history (unvalidated)"})
    rep = pd.DataFrame(reports)
    rep.to_csv(out / "candidates.csv", index=False)
    vintage = dt.date.today().isoformat()
    rep.assign(vintage=vintage, onet_version="31.0").to_csv(out / "vintages" / f"candidates_{vintage}.csv", index=False)
    summary = {"n_statements": int(len(ts)), "n_emerging": int(len(em)), "duplicates": int((~keep).sum()),
               "new_work_threshold": thr, "n_new_work": int(em["new_work"].sum()),
               "new_vs_existing_work": {"new_work": int(em["new_work"].sum()),
                                        "existing_work_new_place": int(((em["category"] == "New") & ~em["new_work"] & keep).sum()),
                                        "revisions": int((em["category"] == "Revision").sum())},
               "ai_terms_in_statements": {t: int(ts["text"].str.lower().str.contains(t).sum()) for t in
                                          ("artificial intelligence", "machine learning", "generative", "chatbot")},
               "n_candidates": int(len(rep)), "vintage": vintage}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=float), encoding="utf-8")
    return {"candidates": rep, "summary": summary, "bursts": bursts}


def sensitivity(paths: Paths, dims=(100, 200, 300)) -> pd.DataFrame:
    """Top-5 candidate labels under different embedding dimensions (robustness of the ranking)."""
    rows = []
    for d in dims:
        c = run(paths, dim=d, quick=True, write=False)["candidates"]
        top = c[c["part_of"] == ""].head(5)["label"].tolist()
        rows.append({"dim": d, "top5": " | ".join(top), "n_candidates": len(c)})
    return pd.DataFrame(rows)


def write_report(paths: Paths, res: dict, sens: pd.DataFrame) -> None:
    out = paths.root / "reports" / "phase9"
    s, c, b = res["summary"], res["candidates"], res["bursts"]
    main = c[c["part_of"] == ""]
    lines = ["# Phase 9: Emerging occupation engine (first vintage)", "",
             f"Vintage {s['vintage']}, O*NET 31.0. Text embeddings: TF-IDF + SVD (pretrained sentence models could not be "
             "downloaded in the build environment). Historical backtest: **unvalidated** until the SOC crosswalks, "
             "OEWS 2012–2018 and O*NET 20.1/25.0 files are added.", "",
             "## What O*NET's newest data say", "",
             f"- {s['n_emerging']} emerging tasks (O*NET marks them New or Revision; dated 2019–2026); {s['duplicates']} "
             "near-duplicates removed.",
             f"- New work vs existing work in a new place: {s['new_vs_existing_work']['new_work']} new tasks are far from any "
             f"existing task statement (novelty ≥ {s['new_work_threshold']:.2f}, the 75th percentile of how unusual ordinary "
             f"tasks are); {s['new_vs_existing_work']['existing_work_new_place']} restate work that already exists in another "
             f"occupation; {s['new_vs_existing_work']['revisions']} are revisions.",
             "- O*NET task statements barely mention AI: " + ", ".join(f"'{k}' {v}" for k, v in s["ai_terms_in_statements"].items()) +
             " of 18,838 statements. Occupational databases lag the technology; AI-related new work will not show up "
             "here until O*NET re-surveys occupations, so this source alone under-detects AI occupations.",
             "- Strongest burst: drones / uncrewed aircraft (no uses in statements dated before 2020; 50+ new tasks "
             "across 50+ occupations: construction, surveying, agriculture, forestry, fire, inspection, logistics).", "",
             "## Candidates (Emerging Occupation Index = mean of 8 standardized features; a ranking, not a probability)", "",
             main[["rank", "route", "label", "index", "novelty", "breadth", "recency", "demand_growth", "viability",
                   "complementarity", "tech_dependency", "ai_saved_2030_pct", "n_evidence"]].round(2).to_markdown(index=False), "",
             "Sub-clusters folded into a higher-ranked topic are listed in candidates.csv (column part_of).", ""]
    for _, r in main.head(5).iterrows():
        lines += [f"### {r['rank']}. {r['label']}", "",
                  f"- Hosts: {r['host_occupations']}", f"- Industries: {r['industries']}",
                  f"- Distinctive skills/knowledge of hosts: {r['distinctive_skills_knowledge']}",
                  f"- Hot technologies over-represented in hosts: {r['hot_technologies_in_hosts']}",
                  f"- Demand outlook: {r['demand_outlook']}; AI hours saved in hosts by 2030 (Phase 8, base): {r['ai_saved_2030_pct']:.1f}%",
                  f"- Evidence ({r['n_evidence']} tasks, {r['evidence_dates']}): {r['evidence_examples']}",
                  f"- Uncertainty: {r['uncertainty']}. Emergence window: {r['emergence_window']}", ""]
    lines += ["## Robustness (embedding dimension)", "", sens.to_markdown(index=False), "",
              "## Known biases and limits", "",
              "- O*NET re-reviews occupations on a cycle; recently dated statements reflect which occupations were "
              "reviewed, not only new work. Topics confined to one SOC family or seen only in re-reviewed statements "
              "are dropped; version-to-version comparison (needs older O*NET releases) is the proper fix.",
              "- Health-care terms (vital, interventions, family members) rank because many health occupations were "
              "re-surveyed recently; treat them as review-cycle artifacts until the historical comparison exists.",
              "- Job postings, patents, research and business-activity text are not available here (licensing/network); "
              "their interfaces are listed in data/catalog/emerging_signal_sources.yaml as unvalidated.",
              "- Index weights are equal by assumption; they will be learned from 2010/2018 SOC emergence when available.",
              "- Every run saves a dated vintage (reports/phase9/vintages/) for prospective scoring."]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
