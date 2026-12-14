"""Validated skill-demand forecasting (VALIDATION_PROTOCOL, Phase 19).

Elements (161 O*NET skills, knowledge, abilities, work activities). Test: origin 2020 (O*NET 25.1, OEWS 2020)
-> target change 2020->2025 (31.0, OEWS 2025). Training (for the learned model): origin 2015 (20.1) -> 2020 (25.1).
Forecasts: static (0), momentum (previous 5-year total change), half momentum, composition momentum, a ridge model on
origin-time features that exist at both origins (level, wage association, transferability, dispersion, composition
momentum), and an equal-weight rank average of momentum and ridge (weights fixed before testing).
Technologies (Level 3, O*NET Technology Skills): target change in log(1 + number of occupations listing the
technology) 25.1 -> 31.0; predictors at 25.1: frequency, momentum (20.1 -> 25.1), O*NET 'hot' flag (job-posting
frequency), occupational diversity, user wage; plus a fixed equal-weight rank average of hot and momentum.
AI substitution / complementarity are not in the backtest: the exposure labels date from 2023, after the 2020 origin."""
from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from hctm.kg.resolve import norm_tech
from hctm.skills.metrics import wcorr


def element_features(W: pd.DataFrame, e: pd.Series, lw: pd.Series, D: pd.Series, comp_mom: pd.Series) -> pd.DataFrame:
    ok = lw.reindex(W.index).notna() & (e > 0)
    f = pd.DataFrame(index=W.columns)
    f["level"] = D
    f["wage_assoc"] = [wcorr(W.loc[ok, c].to_numpy(), lw.reindex(W.index)[ok].to_numpy(), e[ok].to_numpy()) for c in W.columns]
    f["transferability"] = ((W >= 0.5).mul(e, axis=0).sum() / e.sum())
    f["dispersion"] = W.std()
    f["comp_mom"] = comp_mom
    return f


def _boot(a: np.ndarray, b: np.ndarray, y: np.ndarray, n: int, rng) -> tuple[float, float]:
    d = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        d.append(spearmanr(a[i], y[i]).correlation - spearmanr(b[i], y[i]).correlation)
    return float(np.quantile(d, .025)), float(np.quantile(d, .975))


def elements(h: dict, T: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> dict:
    W = {v: ((x - 1) / 4).clip(0, 1) for v, x in h["IM"].items()}
    e = h["emp"]
    lw15, lw20 = np.log(h["wage"][2015]), np.log(h["wage"][2020])
    FA = element_features(W["20.1"], e[2015], lw15, T["D2015_v20"], T["comp_mom_pre_A"])
    FB = element_features(W["25.1"], e[2020], lw20, T["D2020_v25"], T["dA_comp"] * 3 / 5)   # same 3-year span as at origin A
    ridge = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 30))).fit(FA, T["dA_total"])
    y = T["dB_total"].to_numpy()
    pred = {"static": np.zeros(len(y)), "momentum": T["dA_total"].to_numpy(), "half_momentum": 0.5 * T["dA_total"].to_numpy(),
            "composition_momentum": T["dA_comp"].to_numpy(), "ridge_origin_features": ridge.predict(FB)}
    rk = lambda a: (rankdata(a) - 0.5) / len(a)
    pred["rank_avg_momentum_ridge"] = (rk(pred["momentum"]) + rk(pred["ridge_origin_features"])) / 2 * np.std(y) * 2 - np.std(y)
    rows = []
    for k, p in pred.items():
        rows.append({"method": k, "spearman": np.nan if np.allclose(p, 0) else spearmanr(p, y).correlation,
                     "mae": float(np.abs(p - y).mean()) if k != "rank_avg_momentum_ridge" else np.nan,
                     "top20_precision": len(set(np.argsort(-p)[:20]) & set(np.argsort(-y)[:20])) / 20 if not np.allclose(p, 0) else np.nan})
    res = pd.DataFrame(rows)
    rng = np.random.default_rng(seed)
    ci = {f"{a}_vs_{b}": _boot(pred[a], pred[b], y, n_boot, rng) for a, b in
          [("momentum", "composition_momentum"), ("rank_avg_momentum_ridge", "momentum"), ("ridge_origin_features", "momentum")]}
    nul = []
    for _ in range(n_boot):
        nul.append(spearmanr(rng.permutation(pred["momentum"]), y).correlation)
    ci["momentum_vs_permutation_p95"] = float(np.quantile(nul, .95))
    mae_static, mae_mom = np.abs(y).mean(), np.abs(pred["half_momentum"] - y).mean()
    coef = dict(zip(FA.columns, ridge[-1].coef_.round(4)))
    return {"table": res, "ci": ci, "pred": pd.DataFrame(pred, index=T.index).assign(realized=y), "ridge_coef": coef,
            "mae_static": float(mae_static), "mae_half_momentum": float(mae_mom), "FB": FB}


# ------------------------------------------------------------------ technologies (Level 3)
def tech_tables(man: Path, frame: list[str], cw: pd.DataFrame) -> dict[str, pd.DataFrame]:
    out = {}
    z = zipfile.ZipFile(man / "db_20_1_excel.zip")
    d = pd.read_excel(z.open("db_20_1_excel/Tools and Technology.xlsx"))
    d = d[d["T2 Type"] == "Technology"].rename(columns={"T2 Example": "ex"})
    d["soc10"] = d["O*NET-SOC Code"].str[:7]
    m = cw[["old_code", "new_code"]].drop_duplicates()
    d = d.merge(m, left_on="soc10", right_on="old_code").rename(columns={"new_code": "soc"})
    d["hot"] = False
    out["20.1"] = d
    z = zipfile.ZipFile(man / "db_25_1_excel.zip")
    d = pd.read_excel(z.open("db_25_1_excel/Technology Skills.xlsx")).rename(columns={"Example": "ex"})
    d["soc"], d["hot"] = d["O*NET-SOC Code"].str[:7], d["Hot Technology"].eq("Y")
    out["25.1"] = d
    z = zipfile.ZipFile(man / "db_31_0_csv.zip")
    d = pd.read_csv(z.open("db_31_0_csv/software_skills.csv")).rename(columns={"Workplace Example": "ex"})
    d["soc"], d["hot"] = d["O*NET-SOC Code"].str[:7], d["Hot Technology"].eq("Y")
    d["in_demand"] = d["In Demand"].eq("Y")
    out["31.0"] = d
    fr = set(frame)
    for v in out:
        out[v]["tech"] = out[v]["ex"].map(norm_tech)
        out[v] = out[v][out[v]["soc"].isin(fr)]
    # entity resolution across vintages: O*NET 31.0 dropped vendor prefixes ('Adobe Systems Adobe Photoshop' ->
    # 'Adobe Photoshop'); map older names to the 31.0 name whose tokens they contain as a suffix
    ref = sorted(set(out["31.0"]["tech"]), key=lambda x: -len(x))
    for v in ("20.1", "25.1"):
        mp = harmonise(sorted(set(out[v]["tech"])), ref)
        out[v]["tech"] = out[v]["tech"].map(lambda t: mp.get(t, t))
    return out


def harmonise(names: list[str], ref: list[str]) -> dict[str, str]:
    """old normalised name -> 31.0 normalised name if the 31.0 tokens are a suffix of the old tokens (longest match);
    exact matches map to themselves. Single-token suffixes must be >= 4 characters to avoid generic collisions."""
    refset = set(ref)
    by_last: dict[str, list[list[str]]] = {}
    for r in ref:
        tk = r.split("_")
        by_last.setdefault(tk[-1], []).append(tk)
    mp = {}
    for n in names:
        if n in refset:
            continue
        tk = n.split("_")
        best = None
        for cand in by_last.get(tk[-1], []):
            k = len(cand)
            if k < len(tk) and tk[-k:] == cand and (k > 1 or len(cand[0]) >= 4):
                if best is None or k > len(best):
                    best = cand
        if best is not None:
            mp[n] = "_".join(best)
    return mp


def technologies(tt: dict, wage20: pd.Series, n_boot: int = 2000, seed: int = 0) -> dict:
    reach = {v: d.groupby("tech")["soc"].nunique() for v, d in tt.items()}
    t = pd.DataFrame({"r20": reach["20.1"], "r25": reach["25.1"], "r31": reach["31.0"]}).fillna(0)
    t = t[t["r25"] > 0]
    t["y"] = np.log1p(t["r31"]) - np.log1p(t["r25"])
    t["momentum"] = np.log1p(t["r25"]) - np.log1p(t["r20"])
    t["hot25"] = tt["25.1"].groupby("tech")["hot"].any().reindex(t.index).fillna(False).astype(float)
    t["groups25"] = tt["25.1"].assign(g=tt["25.1"]["soc"].str[:2]).groupby("tech")["g"].nunique().reindex(t.index)
    t["user_wage"] = tt["25.1"].assign(w=tt["25.1"]["soc"].map(wage20)).groupby("tech")["w"].mean().reindex(t.index)
    t["label"] = tt["25.1"].drop_duplicates("tech").set_index("tech")["ex"].reindex(t.index)
    y = t["y"].to_numpy()
    rk = lambda a: (rankdata(a) - 0.5) / len(a)
    pred = {"frequency": np.log1p(t["r25"]).to_numpy(), "momentum": t["momentum"].to_numpy(), "hot_flag": t["hot25"].to_numpy(),
            "diversity": t["groups25"].to_numpy(float), "user_wage": t["user_wage"].fillna(t["user_wage"].median()).to_numpy(),
            "rank_avg_hot_momentum": (rk(t["hot25"]) + rk(t["momentum"])) / 2}
    rng = np.random.default_rng(seed)
    rows = []
    for k, p in pred.items():
        top = np.argsort(-p, kind="stable")[:50]
        rows.append({"method": k, "spearman": spearmanr(p, y).correlation, "mean_y_top50": float(y[top].mean()),
                     "share_growing_top50": float((y[top] > 0).mean())})
    res = pd.DataFrame(rows)
    nul = [spearmanr(rng.permutation(pred["frequency"]), y).correlation for _ in range(n_boot)]
    ci = {f"{a}_vs_{b}": _boot(pred[a], pred[b], y, n_boot, rng) for a, b in
          [("hot_flag", "frequency"), ("rank_avg_hot_momentum", "frequency"), ("rank_avg_hot_momentum", "hot_flag"), ("momentum", "frequency")]}
    ci["permutation_p95"] = float(np.quantile(nul, .95))
    ci["base_rate_growing"] = float((y > 0).mean())
    return {"table": res, "ci": ci, "techs": t}
