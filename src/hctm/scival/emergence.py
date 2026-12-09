"""Occupational emergence: precision, recall, lead time and named negative examples from the 2015 -> 2018 backtest
(signals from O*NET 20.1 only)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def negatives(bt: dict, k: int = 20, sim_thr: float = 0.35) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    sig, cls, emb = bt["signals"], bt["classified"], bt["emb"]
    tg = cls[cls["kind"].isin(["carved_from_residual", "split"])].reset_index(drop=True)
    S = emb.transform(sig["text"].tolist()) @ emb.transform(tg["new_title"].tolist()).T
    hit = S >= sim_thr
    top = sig.sort_values("rank").head(k)
    fp = top[~hit[top.index].any(axis=1)][["label", "size", "novelty", "first_date"]]          # flagged, no new occupation
    tp = top[hit[top.index].any(axis=1)].copy()
    tp["matched"] = [", ".join(tg["new_title"][hit[i]].head(3)) for i in tp.index]
    miss = tg[~hit.any(axis=0)][["new_code", "new_title", "kind"]]                              # new occupation, no signal
    return tp[["label", "matched", "first_date"]], fp, miss
