"""Phase 9: historical occupational emergence and backtests (runs when the SOC crosswalks, older OEWS files and
older O*NET releases are in data/raw/manual/; until then the backtest is marked unvalidated).

  classify_crosswalk  SOC 2010 -> 2018 (or 2000 -> 2010) crosswalk: for each new-vintage code,
                      unchanged (same code and title, one-to-one), renamed (one-to-one, new code or title),
                      split (one old code -> several new codes), carved_from_residual (mapped from an "All Other"
                      residual code: work that had no home before - the closest thing to a new occupation),
                      merged (several old codes -> one new code)
  emergence_backtest  given candidate signals dated before the new SOC (e.g. O*NET 20.1 emerging tasks, 2015),
                      match each signal to new-vintage occupations by text similarity of titles/descriptions;
                      precision@k, recall over carved/split occupations, and lead time (SOC year - signal date)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.emerging import engine as E


def classify_crosswalk(cw: pd.DataFrame, old_code: str, old_title: str, new_code: str, new_title: str) -> pd.DataFrame:
    d = cw[[old_code, old_title, new_code, new_title]].dropna().astype(str)
    d.columns = ["old_code", "old_title", "new_code", "new_title"]
    n_new_per_old = d.groupby("old_code")["new_code"].nunique()
    n_old_per_new = d.groupby("new_code")["old_code"].nunique()
    rows = []
    for code, g in d.groupby("new_code"):
        olds = g["old_code"].unique()
        from_residual = g["old_title"].str.contains(r"all other", case=False).any()
        if len(olds) > 1:
            kind = "merged"
        elif from_residual and n_new_per_old[olds[0]] > 1:
            kind = "carved_from_residual"
        elif n_new_per_old[olds[0]] > 1:
            kind = "split"
        elif g["old_code"].iloc[0] == code and E.normalize(g["old_title"].iloc[0]) == E.normalize(g["new_title"].iloc[0]):
            kind = "unchanged"
        else:
            kind = "renamed"
        rows.append({"new_code": code, "new_title": g["new_title"].iloc[0], "kind": kind,
                     "old_codes": ";".join(olds), "old_titles": ";".join(g["old_title"].unique()),
                     "n_old": int(n_old_per_new[code])})
    return pd.DataFrame(rows)


def emergence_backtest(signals: pd.DataFrame, new_occ: pd.DataFrame, soc_year: float, emb: E.Embedder,
                       k: int = 20, sim_thr: float = 0.35) -> dict:
    """signals: columns label, text (evidence joined), first_date, rank. new_occ: classify_crosswalk output plus
    optional 'description'. A signal 'hits' a new occupation if cosine(signal text, title+description) >= sim_thr."""
    targets = new_occ[new_occ["kind"].isin(["carved_from_residual", "split"])].copy()
    ttext = (targets["new_title"] + " " + targets.get("description", pd.Series("", index=targets.index)).fillna("")).tolist()
    Zs, Zt = emb.transform(signals["text"].tolist()), emb.transform(ttext)
    S = Zs @ Zt.T
    hit = S >= sim_thr
    top = signals.sort_values("rank").head(k).index
    prec = float(hit[signals.index.get_indexer(top)].any(axis=1).mean()) if len(top) else np.nan
    recall = float(hit.any(axis=0).mean()) if len(targets) else np.nan
    lead = []
    for j in range(len(targets)):
        i = np.where(hit[:, j])[0]
        if len(i):
            lead.append(soc_year - signals["first_date"].to_numpy()[i].min())
    matches = [{"new_occupation": targets["new_title"].iloc[j], "best_signal": signals["label"].iloc[int(S[:, j].argmax())],
                "cosine": float(S[:, j].max())} for j in range(len(targets))]
    return {"precision_at_k": prec, "recall": recall, "median_lead_years": float(np.median(lead)) if lead else np.nan,
            "n_targets": int(len(targets)), "n_signals": int(len(signals)), "matches": pd.DataFrame(matches)}
