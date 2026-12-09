"""Phase 9 historical validation: could O*NET signals dated 2015 have anticipated the 2018 SOC restructuring?

Vintage discipline (no temporal leakage): every predictor uses only O*NET 20.1 (Oct 2015) and OEWS 2012-2015.
Outcomes come from the SOC 2010 -> 2018 crosswalk (published Nov 2017), OEWS 2019-2025 and O*NET 25.1 (Nov 2020).

  A  restructuring backtest  label each SOC 2010 detailed code 1 if 2018 split it or carved a new code out of it
                             (a residual 'All Other' code giving birth to a named occupation); rank by 2015 signals;
                             report AUC per signal and for a cross-validated logistic combination, against baselines.
  B  text-match backtest     cluster 2015 new-work emerging tasks; match clusters to new 2018 titles (history.py).
  C  persistence (hype test) did 2015 emerging tasks become ordinary task statements by O*NET 25.1, stay
                             'emerging', or vanish? Base rates and what predicts incorporation.
  D  ex-post growth          employment growth 2019-2025 of carved/split 2018 codes versus all other codes.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold

from hctm.emerging import engine as E
from hctm.emerging import history as H


def _xl(zp: Path, name: str) -> pd.DataFrame:
    z = zipfile.ZipFile(zp)
    return pd.read_excel(z.open(next(n for n in z.namelist() if n.endswith(name))))


def load_onet_excel(zp: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    ts = _xl(zp, "Task Statements.xlsx").rename(columns={"O*NET-SOC Code": "onet_soc", "Task ID": "task_id", "Task": "text"})
    em = _xl(zp, "Emerging Tasks.xlsx").rename(columns={"O*NET-SOC Code": "onet_soc", "Task": "text", "Category": "category",
                                                        "Original Task ID": "original_task_id", "Write-in Total": "write_ins"})
    occ = _xl(zp, "Occupation Data.xlsx").rename(columns={"O*NET-SOC Code": "onet_soc"})
    for d in (ts, em, occ):
        d["soc"] = d["onet_soc"].str[:7]
    for d in (ts, em):
        d["t"] = E._date(d["Date"])
    em["em_id"] = np.arange(len(em))
    return ts, em, occ


def load_crosswalk(path: Path) -> pd.DataFrame:
    raw = pd.read_excel(path, header=None)
    h = raw.index[raw.iloc[:, 0].astype(str).str.contains("2010 SOC Code", na=False)][0]
    cw = raw.iloc[h + 1:, :4].copy()
    cw.columns = ["old_code", "old_title", "new_code", "new_title"]
    return cw.dropna(subset=["old_code", "new_code"])


def oews_old(manual: Path, year: int) -> pd.DataFrame:
    zp = manual / f"oesm{year % 100}nat.zip"
    z = zipfile.ZipFile(zp)
    d = pd.read_excel(z.open(next(n for n in z.namelist() if "national" in n.lower())))
    d.columns = [c.upper() for c in d.columns]
    d = d[d["OCC_GROUP"].astype(str).str.lower() == "detailed"]
    return pd.DataFrame({"soc": d["OCC_CODE"].astype(str), "emp": pd.to_numeric(d["TOT_EMP"], errors="coerce"),
                         "wage": pd.to_numeric(d["A_MEDIAN"], errors="coerce")})


def restructuring_labels(cls: pd.DataFrame, cw: pd.DataFrame) -> pd.DataFrame:
    """Per SOC 2010 code: restructured = 1 if any 2018 code derived from it is split or carved_from_residual."""
    ev = cls[cls["kind"].isin(["split", "carved_from_residual"])]
    hit = set(c for s in ev["old_codes"] for c in s.split(";"))
    old = cw.drop_duplicates("old_code")[["old_code", "old_title"]].rename(columns={"old_code": "soc"})
    old["restructured"] = old["soc"].isin(hit).astype(int)
    old["residual"] = old["old_title"].str.contains("all other", case=False).astype(int)
    return old


def signals_2015(ts: pd.DataFrame, em: pd.DataFrame, occ: pd.DataFrame, emb: E.Embedder) -> pd.DataFrame:
    Zt, Ze = emb.transform(ts["text"]), emb.transform(em["text"])
    nv = E.novelty(em, Ze, ts, Zt)
    em = em.merge(nv, on="em_id")
    new = em[em["category"] == "New"]
    g = pd.DataFrame(index=sorted(set(ts["soc"]) | set(occ["soc"])))
    g["n_emerging_new"] = new.groupby("soc").size()
    g["n_emerging_rev"] = em[em["category"] != "New"].groupby("soc").size()
    g["max_novelty"] = new.groupby("soc")["novelty"].max()
    g["write_ins"] = new.groupby("soc")["write_ins"].sum()
    # O*NET 'new and emerging' detail: extra O*NET-SOC codes (.01, .02 ...) under one SOC code
    g["n_onet_detail"] = occ[~occ["onet_soc"].str.endswith(".00")].groupby("soc").size()
    g["n_tasks"] = ts.groupby("soc").size()
    g = g.fillna(0)
    g["emerging_share"] = g["n_emerging_new"] / g["n_tasks"].clip(lower=1)
    return g.rename_axis("soc").reset_index()


def auc_table(df: pd.DataFrame, y: str, feats: list[str], n_boot: int = 500, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for f in feats:
        x, t = df[f].to_numpy(float), df[y].to_numpy()
        a = roc_auc_score(t, x)
        bs = []
        for _ in range(n_boot):
            i = rng.integers(0, len(t), len(t))
            if t[i].min() != t[i].max():
                bs.append(roc_auc_score(t[i], x[i]))
        rows.append({"signal": f, "auc": a, "lo": np.percentile(bs, 2.5), "hi": np.percentile(bs, 97.5)})
    return pd.DataFrame(rows)


def cv_logit(df: pd.DataFrame, y: str, feats: list[str], seed: int = 0) -> dict:
    X = df[feats].to_numpy(float)
    X = (X - X.mean(0)) / X.std(0).clip(min=1e-9)
    t = df[y].to_numpy()
    aucs, coefs = [], []
    for tr, te in RepeatedStratifiedKFold(n_splits=5, n_repeats=20, random_state=seed).split(X, t):
        m = LogisticRegression(C=0.5, max_iter=2000).fit(X[tr], t[tr])
        aucs.append(roc_auc_score(t[te], m.predict_proba(X[te])[:, 1]))
        coefs.append(m.coef_[0])
    return {"auc_mean": float(np.mean(aucs)), "auc_sd": float(np.std(aucs)),
            "coef": dict(zip(feats, np.mean(coefs, 0).round(3)))}


def persistence(ts25: pd.DataFrame, em25: pd.DataFrame, em15: pd.DataFrame, emb: E.Embedder, thr: float = 0.8) -> pd.DataFrame:
    """Fate of each 2015 'New' emerging task by O*NET 25.1: incorporated (a 25.1 task statement in the same SOC with
    cosine >= thr), still_emerging (a 25.1 emerging task, cosine >= thr), else not_retained."""
    new = em15[em15["category"] == "New"].copy()
    Zn = emb.transform(new["text"])
    Zt, Ze = emb.transform(ts25["text"]), emb.transform(em25["text"])
    fate, best = [], []
    for i, soc in enumerate(new["soc"]):
        mt = (ts25["soc"] == soc).to_numpy()
        st = float((Zt[mt] @ Zn[i]).max()) if mt.any() else 0.0
        se = float((Ze @ Zn[i]).max()) if len(Ze) else 0.0
        fate.append("incorporated" if st >= thr else "still_emerging" if se >= thr else "not_retained")
        best.append(st)
    new["fate_2020"], new["best_cos_2020"] = fate, best
    return new


def run(root: Path, write: bool = True) -> dict:
    man = root / "data" / "raw" / "manual"
    out = root / "reports" / "phase9" / "backtest"
    out.mkdir(parents=True, exist_ok=True)
    ts15, em15, occ15 = load_onet_excel(man / "db_20_1_excel.zip")
    ts25, em25, _ = load_onet_excel(man / "db_25_1_excel.zip")
    # the embedder is fit on 2015 text only (outcome-period text never shapes the 2015 signals)
    emb = E.Embedder(200).fit(list(ts15["text"]) + list(em15["text"]))
    cw = load_crosswalk(man / "soc_2010_to_2018_crosswalk.xlsx")
    cls = H.classify_crosswalk(cw, "old_code", "old_title", "new_code", "new_title")
    kinds = cls["kind"].value_counts().to_dict()
    lab = restructuring_labels(cls, cw)
    sig = signals_2015(ts15, em15, occ15, emb)
    e12, e15 = oews_old(man, 2012), oews_old(man, 2015)
    base = e15.merge(e12, on="soc", suffixes=("", "_12"))
    base["growth_12_15"] = np.log(base["emp"] / base["emp_12"])
    base["log_emp_15"] = np.log(base["emp"])
    df = lab.merge(sig, on="soc", how="left").merge(base[["soc", "growth_12_15", "log_emp_15", "wage"]], on="soc", how="left")
    feats_sig = ["n_emerging_new", "emerging_share", "max_novelty", "write_ins", "n_onet_detail", "n_emerging_rev"]
    feats_base = ["residual", "growth_12_15", "log_emp_15"]
    d = df.dropna(subset=feats_base).fillna({f: 0 for f in feats_sig})
    auc = auc_table(d, "restructured", feats_sig + feats_base)
    m_base = cv_logit(d, "restructured", feats_base)
    m_sig = cv_logit(d, "restructured", ["n_onet_detail", "n_emerging_new", "max_novelty"])
    m_all = cv_logit(d, "restructured", feats_base + ["n_onet_detail", "n_emerging_new", "max_novelty"])
    # B: text match from new-work clusters to new 2018 titles
    Zt, Ze = emb.transform(ts15["text"]), emb.transform(em15["text"])
    nv = E.novelty(em15, Ze, ts15, Zt)
    em = em15.merge(nv, on="em_id")
    from hctm.emerging import candidates as C
    thr_nw = C.new_work_threshold(Zt)
    nw = em[(em["category"] == "New") & (em["novelty"] >= thr_nw)].reset_index(drop=True)
    labs = E.cluster(Ze[nw["em_id"].to_numpy()], threshold=0.75)
    sigs = []
    for c in np.unique(labs):
        g = nw[labs == c]
        sigs.append({"label": g["text"].iloc[0][:80], "text": " ".join(g["text"]), "first_date": float(g["t"].min()),
                     "size": len(g), "novelty": float(g["novelty"].mean())})
    sigs = pd.DataFrame(sigs)
    sigs["rank"] = (-(sigs["size"] * sigs["novelty"])).rank(method="first")
    sigs = sigs.sort_values("rank").reset_index(drop=True)
    tm = H.emergence_backtest(sigs, cls, 2018.0, emb, k=20)
    # null: same matching against randomly permuted 2018 titles drawn from unchanged codes
    rng = np.random.default_rng(0)
    unch = cls[cls["kind"] == "unchanged"]
    null_recall = []
    for _ in range(50):
        fake = cls[cls["kind"].isin(["split", "carved_from_residual"])].copy()
        fake["new_title"] = unch["new_title"].sample(len(fake), random_state=int(rng.integers(1e9))).to_numpy()
        null_recall.append(H.emergence_backtest(sigs, fake, 2018.0, emb, k=20)["recall"])
    # C: persistence
    per = persistence(ts25, em25, em15, emb)
    fate = per["fate_2020"].value_counts(normalize=True).round(3).to_dict()
    per_new = per.merge(nv, on="em_id", how="left")
    inc = (per_new["fate_2020"] == "incorporated").astype(int)
    pers_auc = {f: float(roc_auc_score(inc, per_new[f].fillna(0))) for f in ["novelty", "write_ins"] if inc.nunique() > 1}
    # D: ex-post growth of new 2018 codes
    o19 = pd.read_csv(root / "data" / "raw" / "processed" / "oews_national_2019.csv", dtype={"soc": str})
    o25 = pd.read_csv(root / "data" / "raw" / "processed" / "oews_national_2025.csv", dtype={"soc": str})
    gr = o19[["soc", "employment"]].merge(o25[["soc", "employment"]], on="soc", suffixes=("_19", "_25"))
    gr["g"] = np.log(gr["employment_25"] / gr["employment_19"])
    gr = gr.merge(cls.rename(columns={"new_code": "soc"})[["soc", "kind"]], on="soc", how="left")
    post = gr.groupby(gr["kind"].fillna("not_in_crosswalk"))["g"].agg(["count", "median", "mean"]).round(3)
    res = {"crosswalk_kinds": kinds, "n_old_codes": int(len(d)), "n_restructured": int(d["restructured"].sum()),
           "auc": auc, "cv_baseline": m_base, "cv_signals": m_sig, "cv_combined": m_all,
           "text_match": {k: v for k, v in tm.items() if k != "matches"}, "text_match_matches": tm["matches"],
           "text_match_null_recall": (float(np.mean(null_recall)), float(np.percentile(null_recall, 95))),
           "persistence_shares": fate, "persistence_auc": pers_auc, "n_new_2015": int(len(per)),
           "post_growth": post, "signals": sigs, "panel": d, "persistence_rows": per, "emb": emb, "classified": cls}
    if write:
        d.to_csv(out / "restructuring_panel.csv", index=False)
        auc.to_csv(out / "auc.csv", index=False)
        tm["matches"].to_csv(out / "text_matches.csv", index=False)
        per[["soc", "Title", "text", "write_ins", "fate_2020", "best_cos_2020"]].to_csv(out / "persistence_2015_to_2020.csv", index=False)
        post.to_csv(out / "post2018_growth.csv")
        cls.to_csv(out / "soc2010_2018_classified.csv", index=False)
    return res
