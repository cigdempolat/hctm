"""Contemporary emergence from O*NET title vintages (20.1 = 2015, 25.1 = 2020, 31.0 = 2026).

Titles: O*NET alternate titles + sample of reported titles per O*NET-SOC occupation (sources include job postings and
employer surveys). A title is new in a vintage if its normalised form appears nowhere in earlier vintages and it is
not a near-duplicate spelling (character 3-5-gram cosine >= 0.9 to an earlier title; X). Units: host occupations
(O*NET-SOC, 2019 taxonomy in 25.1 and 31.0). Backtest: origin 25.1 -> target 31.0 with the same metric and baselines
as the DOT backtest; forecast: origin 31.0 ranking for the next vintage, annotated with Phase 16 demand and O*NET hot
technologies (annotations are not part of the validated ranking)."""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from hctm.emerging_v2.embed import max_sim

VINTAGES = ("20.1", "25.1", "31.0")


def _norm(t: str) -> str:
    s = re.sub(r"\(.*?\)", " ", str(t).lower())
    s = re.sub(r"[^a-z0-9+#/ ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def titles(man: Path) -> pd.DataFrame:
    rows = []
    for v in VINTAGES:
        if v == "31.0":
            z = zipfile.ZipFile(man / "db_31_0_csv.zip")
            a = pd.read_csv(z.open("db_31_0_csv/job_titles.csv")).rename(columns={"Job Title": "t"})
            b = pd.read_csv(z.open("db_31_0_csv/sample_of_reported_titles.csv")).rename(columns={"Reported Job Title": "t"})
        else:
            z = zipfile.ZipFile(man / f"db_{v.replace('.', '_')}_excel.zip")
            pre = f"db_{v.replace('.', '_')}_excel/"
            a = pd.read_excel(z.open(pre + "Alternate Titles.xlsx")).rename(columns={"Alternate Title": "t"})
            b = pd.read_excel(z.open(pre + "Sample of Reported Titles.xlsx")).rename(columns={"Reported Job Title": "t"})
        d = pd.concat([a[["O*NET-SOC Code", "t"]], b[["O*NET-SOC Code", "t"]]]).dropna()
        d["vintage"], d["norm"] = v, d["t"].map(_norm)
        rows.append(d.drop_duplicates(["O*NET-SOC Code", "norm"]))
    d = pd.concat(rows, ignore_index=True).rename(columns={"O*NET-SOC Code": "onet_soc"})
    d["soc"] = d["onet_soc"].str[:7]
    return d


def label(d: pd.DataFrame, dup: float = 0.9) -> pd.DataFrame:
    d = d.copy()
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True).fit(d["norm"].unique())
    d["status"] = "first_vintage"
    for i, v in enumerate(VINTAGES[1:], start=1):
        prev = set(d[d.vintage.isin(VINTAGES[:i])]["norm"])
        cur = d[d.vintage == v]
        new = ~cur["norm"].isin(prev)
        pv = sorted(prev)
        from sklearn.preprocessing import normalize
        A, B = normalize(vec.transform(cur.loc[new, "norm"])), normalize(vec.transform(pv)).T.tocsc()
        s = np.concatenate([np.asarray((A[i:i + 2000] @ B).max(axis=1).todense()).ravel() for i in range(0, A.shape[0], 2000)]) if A.shape[0] else np.array([])
        st = pd.Series("known", index=cur.index)
        st[new[new].index] = np.where(s >= dup, "spelling_variant", "new")
        d.loc[cur.index, "status"] = st
    return d


def host_table(d: pd.DataFrame, origin: str) -> pd.DataFrame:
    i = VINTAGES.index(origin)
    cur = d[d.vintage == origin]
    out = cur.groupby("onet_soc").agg(size=("norm", "size"), new_t=("status", lambda s: (s == "new").sum()))
    if i >= 1:
        prev = d[d.vintage == VINTAGES[i - 1]].groupby("soc").size()
        out["size_prev"] = out.index.str[:7].map(prev).fillna(0).to_numpy()
        out["growth"] = np.log((out["size"] + 1) / (out["size_prev"] + 1))
    out["new_share_t"] = out["new_t"] / out["size"]
    if i + 1 < len(VINTAGES):
        nxt = d[(d.vintage == VINTAGES[i + 1]) & (d.status == "new")].groupby("onet_soc").size()
        out["y"] = out.index.map(nxt).fillna(0).to_numpy()
    return out


def backtest(d: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> dict:
    from hctm.emerging_v2.backtest import _metrics, _prec
    t = host_table(d, "25.1")
    rng = np.random.default_rng(seed)
    y = t["y"].to_numpy(float)
    scores = {"frequency": t["size"].to_numpy(float), "growth": t["growth"].to_numpy(), "host_past_emergence": t["new_t"].to_numpy(float),
              "past_emergence_share": t["new_share_t"].to_numpy(), "permutation_null": rng.permutation(len(t)).astype(float)}
    rows = [{"method": k, "n_hosts": len(t), **_metrics(v, y)} for k, v in scores.items()]
    res = pd.DataFrame(rows)
    # bootstrap CI: host past emergence vs frequency and vs null
    ci = {}
    for other in ("frequency", "permutation_null", "growth"):
        diffs = []
        for _ in range(n_boot):
            idx = rng.integers(0, len(t), len(t))
            diffs.append(_prec(scores["host_past_emergence"][idx], y[idx]) - _prec(scores[other][idx], y[idx]))
        ci[other] = (float(np.quantile(diffs, .025)), float(np.quantile(diffs, .975)))
    return {"table": res, "ci_host_vs": ci}
