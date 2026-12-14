"""Phase 19 runner: taxonomy, history, backtests, 2030 outlook (validated part + scenario part), obsolescence."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from hctm.emerging.backtest import load_crosswalk
from hctm.skills_v2 import forecast as F
from hctm.skills_v2 import history as H
from hctm.skills_v2 import taxonomy as TX


def ai_effect(root: Path, W31: pd.DataFrame, horizon: int = 2030) -> pd.DataFrame:
    """Scenario-conditioned AI effect on element demand from the Phase 16 unified draws (pooled scenarios and
    mechanisms): employment-weighted element demand in the AI run vs the no-AI run of the same draw. Unvalidated
    (no historical analogue; exposure labels post-date any usable origin)."""
    from hctm.unified import api as UA
    if not UA.available(root):
        return pd.DataFrame()
    z = np.load(root / UA.FILE)
    socs = list(W31.index)
    dd = UA.demand_draws(root, socs, horizon)
    e25 = pd.Series(z["emp_2025"], index=z["socs"]).reindex(socs).fillna(0).to_numpy()
    A = np.vstack(list(dd["ai"].values()))
    N = np.vstack(list(dd["no_ai"].values()))
    ok = ~np.isnan(A).any(0)
    Wv = W31.to_numpy()[ok]
    da = (A[:, ok] * e25[ok]) @ Wv
    dn = (N[:, ok] * e25[ok]) @ Wv
    ef = 100 * (da / dn - 1)
    rel = ef - (100 * (A[:, ok] * e25[ok]).sum(1) / (N[:, ok] * e25[ok]).sum(1) - 100)[:, None]
    return pd.DataFrame({"ai_effect_median_pct": np.median(ef, 0), "ai_effect_p10_pct": np.quantile(ef, .1, 0), "ai_effect_p90_pct": np.quantile(ef, .9, 0),
                         "ai_relative_pp_median": np.median(rel, 0), "ai_relative_pp_p10": np.quantile(rel, .1, 0), "ai_relative_pp_p90": np.quantile(rel, .9, 0)},
                        index=W31.columns)


def run(root: Path, n_boot: int = 2000) -> dict:
    out = root / "reports" / "phase19"
    out.mkdir(parents=True, exist_ok=True)
    man = root / "data" / "raw" / "manual"
    tax, links = TX.build(man)
    tax.to_csv(out / "taxonomy.csv.gz", index=False)
    links.to_csv(out / "esco_skill_prerequisites.csv.gz", index=False)
    h = H.load_all(root)
    T = H.table(h)
    T.to_csv(out / "element_demand_history.csv")
    # within-occupation intensity change (25.1 -> 31.0), largest moves
    d = (h["IM"]["31.0"] - h["IM"]["25.1"]).stack().rename("importance_change").reset_index()
    d.columns = ["soc", "element", "importance_change"]
    d["element_name"] = d["element"].map(h["elements"]["Element Name"])
    d.reindex(d["importance_change"].abs().sort_values(ascending=False).index).head(3000).to_csv(out / "within_occupation_changes_top.csv", index=False)
    el = F.elements(h, T, n_boot)
    el["table"].to_csv(out / "element_backtest.csv", index=False)
    el["pred"].to_csv(out / "element_backtest_predictions.csv")
    rng = np.random.default_rng(3)
    y, p = el["pred"]["realized"].to_numpy(), el["pred"]["half_momentum"].to_numpy()
    mae_d = []
    for _ in range(n_boot):
        i = rng.integers(0, len(y), len(y))
        mae_d.append(np.abs(y[i]).mean() - np.abs(p[i] - y[i]).mean())
    el["ci"]["mae_static_minus_half_momentum"] = (float(np.quantile(mae_d, .025)), float(np.quantile(mae_d, .975)))
    cw = load_crosswalk(man / "soc_2010_to_2018_crosswalk.xlsx")
    tt = F.tech_tables(man, h["frame"], cw)
    te = F.technologies(tt, h["wage"][2020], n_boot)
    te["table"].to_csv(out / "technology_backtest.csv", index=False)
    # ---- outlook to 2030 (validated rule: half momentum for elements, momentum for technologies)
    W31 = ((h["IM"]["31.0"] - 1) / 4).clip(0, 1)
    fc = pd.DataFrame({"element_name": T["Element Name"], "domain": T["domain"], "D2025": T["D2025_v31"],
                       "change_2015_20": T["dA_total"], "change_2020_25": T["dB_total"],
                       "forecast_change_2025_30": 0.5 * T["dB_total"]})
    fc["level"] = np.where(fc["domain"].eq("abilities") | fc.index.str.startswith("2.A"), 1, 2)
    ai = ai_effect(root, W31)
    fc = fc.join(ai)
    fc["obsolescence_signal"] = (T["dA_total"] < 0) & (T["dB_total"] < 0) & (fc.get("ai_relative_pp_median", 0) < 0)
    fc.sort_values("forecast_change_2025_30", ascending=False).to_csv(out / "element_outlook_2030.csv")
    tx = te["techs"].copy()
    hot31 = tt["31.0"].groupby("tech").agg(hot31=("hot", "any"), in_demand31=("in_demand", "any"), r31=("soc", "nunique"), label31=("ex", "first"))
    allt = hot31.join(tx[["r20", "r25", "label"]], how="outer")
    allt["momentum_25_31"] = np.log1p(allt["r31"].fillna(0)) - np.log1p(allt["r25"].fillna(0))
    allt["status"] = np.where(allt["r31"].isna(), "dropped by 2026", np.where(allt["r25"].isna(), "new since 2020", "listed both"))
    allt["specific"] = allt["r31"].fillna(0) <= 0.25 * len(h["frame"])
    allt["label"] = allt["label31"].fillna(allt["label"])
    allt.sort_values(["in_demand31", "momentum_25_31"], ascending=False).to_csv(out / "technology_outlook.csv")
    t31 = tt["31.0"]
    links_el = TX.element_tech_links(W31, h["emp"][2025], t31, h["elements"]["Element Name"])
    links_el.to_csv(out / "element_specific_competencies.csv", index=False)
    summary = {"elements": int(len(T)), "occupations_frame": len(h["frame"]), "element_ci": el["ci"], "element_ridge_coef": {k: float(v) for k, v in el["ridge_coef"].items()},
               "technology_ci": te["ci"], "taxonomy_counts": tax.groupby(["level", "source"]).size().reset_index(name="n").to_dict("records"),
               "esco_prerequisite_links": int(len(links)), "promoted": {"elements": "half_momentum", "technologies": "momentum"},
               "promotion_basis": {"elements": "momentum Spearman 0.51 > permutation p95, beats composition momentum (CI>0); half momentum beats static in MAE (CI)",
                                   "technologies": "momentum Spearman 0.18 > permutation p95, beats frequency (CI>0); weak"}}
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float), encoding="utf-8")
    return {"summary": summary, "el": el, "te": te, "fc": fc, "techs": allt, "links": links_el, "tax": tax}
