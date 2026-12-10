"""Ex-post labels: which entries of edition t+1 are genuinely new work.

  known          title (normalised, incl. alternate and cross-reference titles) existed in an earlier edition
  renamed_gender title differs only by gendered wording (1977 DOT neutralisation: FOREMAN -> SUPERVISOR, -MAN -> WORKER)
  reworded       new title, but its definition is as similar to an earlier definition as a known rename is
                 (similarity >= tau; tau = 10th percentile of the definition similarity of gender-renamed pairs:
                 calibrated on administrative renames, not chosen by hand)
  new            none of the above
Persistence: a 'new' entry at t+1 'survives' if its title or a definition with similarity >= tau appears at t+2."""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm.emerging_v2.embed import Embedder, max_sim
from hctm.emerging_v2.parse import EDITIONS


def _titles_upto(d: pd.DataFrame, ed: int, col: str) -> set:
    prev = d[d.edition < ed]
    s = set(prev[col])
    if col == "norm":
        from hctm.emerging_v2.parse import norm_title
        for alts in prev["alt_titles"]:
            s.update(norm_title(a) for a in alts)
    return s


def label(d: pd.DataFrame, emb: Embedder | None = None, q: float = 0.10, V_cache: np.ndarray | None = None) -> tuple[pd.DataFrame, dict]:
    d = d.copy()
    df = d[d.defined].copy()
    if V_cache is not None:
        V = V_cache
    else:
        if emb is None:
            emb = Embedder("auto").fit(df["definition"].tolist())
        V = emb.encode(df["definition"].tolist())
    df["_row"] = np.arange(len(df))
    df["status"], df["sim_prev"] = "first_edition", np.nan
    taus = {}
    for ed in EDITIONS[1:]:
        cur = df[df.edition == ed]
        prev = df[df.edition < ed]
        known = cur["norm"].isin(_titles_upto(d, ed, "norm"))
        gn = ~known & cur["norm_gn"].isin(set(d[d.edition < ed]["norm_gn"]))
        s, _ = max_sim(V[cur["_row"].to_numpy()], V[prev["_row"].to_numpy()])
        df.loc[cur.index, "sim_prev"] = s
        df.loc[cur.index, "status"] = np.where(known, "known", np.where(gn, "renamed_gender", "candidate"))
        taus[ed] = None
    gender = df[df.status == "renamed_gender"]
    tau = float(np.quantile(gender["sim_prev"], q)) if len(gender) >= 30 else float(np.quantile(df[df.status == "known"]["sim_prev"], q))
    cand = df.status == "candidate"
    df.loc[cand, "status"] = np.where(df.loc[cand, "sim_prev"] >= tau, "reworded", "new")
    # persistence of new entries into the next edition (title or near-identical definition)
    df["survives"] = np.nan
    for i, ed in enumerate(EDITIONS[1:-1], start=1):
        nxt = df[df.edition == EDITIONS[i + 1]]
        new = df[(df.edition == ed) & (df.status == "new")]
        if EDITIONS[i + 1] == 1991:        # 1991 transcription covers major groups 6-9 only
            new = new[new["major"].isin(list("6789"))]
        if not len(new):
            continue
        s, _ = max_sim(V[new["_row"].to_numpy()], V[nxt["_row"].to_numpy()])
        df.loc[new.index, "survives"] = (new["norm"].isin(set(nxt["norm"])) | (s >= tau)).astype(float)
    info = {"embedder": emb.name if emb is not None else "cached", "tau": tau, "tau_quantile": q, "n_gender_renames": int(len(gender)),
            "status_counts": df.groupby(["edition", "status"]).size().unstack(fill_value=0).to_dict("index")}
    return df.drop(columns="_row"), {"V": V, "emb": emb, **info}
