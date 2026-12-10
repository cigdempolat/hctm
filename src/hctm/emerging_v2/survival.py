"""Persistence of new work: does a genuinely new DOT entry at edition t still exist at t+1 (title or near-identical
definition)? Distinguishes durable new work from transient titles. Logistic model trained on 1949 entries
(-> 1965), tested on 1965 entries (-> 1977). 1977 -> 1991 survival is 96% in the transcribed groups (too few
failures to test). Baselines: constant (AUC 0.5) and definition length alone."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from hctm.emerging_v2.clusters import TECH


def entry_features(df: pd.DataFrame) -> pd.DataFrame:
    x = pd.DataFrame(index=df.index)
    x["log_def_len"] = np.log1p(df["definition"].str.len())
    x["tech_term"] = df["definition"].str.contains(TECH, case=False, regex=True).astype(float)
    x["any_industry"] = df["industry"].str.contains("any ind", case=False).astype(float)
    x["n_industries"] = df["industry"].str.count(";") + 1
    x["sim_prev"] = df["sim_prev"]
    x["has_code"] = (df["code"] != "").astype(float)
    return x


def run(df: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> dict:
    new = df[(df.status == "new") & df.survives.notna()]
    tr, te = new[new.edition == 1949], new[new.edition == 1965]
    X, Xt = entry_features(tr), entry_features(te)
    m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(X, tr["survives"])
    p = m.predict_proba(Xt)[:, 1]
    y = te["survives"].to_numpy()
    auc = roc_auc_score(y, p)
    auc_len = roc_auc_score(y, Xt["log_def_len"])
    rng = np.random.default_rng(seed)
    b = []
    for _ in range(n_boot):
        i = rng.integers(0, len(y), len(y))
        if 0 < y[i].sum() < len(i):
            b.append(roc_auc_score(y[i], p[i]) - roc_auc_score(y[i], Xt["log_def_len"].to_numpy()[i]))
    coef = dict(zip(X.columns, m[-1].coef_[0].round(3)))
    return {"n_train": len(tr), "n_test": len(te), "base_rate_train": float(tr["survives"].mean()), "base_rate_test": float(y.mean()),
            "auc_model": float(auc), "auc_def_length": float(auc_len), "diff_ci": (float(np.quantile(b, .025)), float(np.quantile(b, .975))),
            "coef": coef, "promoted": bool(np.quantile(b, .025) > 0 and auc > 0.5)}
