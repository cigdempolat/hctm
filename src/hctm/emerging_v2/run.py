"""Phase 18 runner: labels, cluster tracking, rolling-origin backtest, survival, modern O*NET check, forward table."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from hctm.emerging_v2 import backtest as BT
from hctm.emerging_v2 import clusters as CL
from hctm.emerging_v2 import labels as LB
from hctm.emerging_v2 import modern as MD
from hctm.emerging_v2 import parse as PA
from hctm.emerging_v2 import survival as SV
from hctm.emerging_v2.embed import Embedder

MODERN_TECH = r"\b(ai|artificial intelligence|machine learning|ml|data scien\w*|data engineer\w*|cloud|cyber\w*|drone|uav|" \
              r"solar|wind turbine|electric vehicle|ev|battery|robot\w*|automation|blockchain|devops|telehealth|genetic|" \
              r"genomic\w*|3d print\w*|additive|iot|analytics|digital)\b"


def run(root: Path, emb_kind: str = "auto", n_boot: int = 2000) -> dict:
    out = root / "reports" / "phase18"
    out.mkdir(parents=True, exist_ok=True)
    d = PA.load(root / "data" / "raw" / "manual" / "dataverse_files.zip")
    dd = d[d.defined]
    emb = Embedder(emb_kind).fit(dd["definition"].tolist())
    V = emb.encode(dd["definition"].tolist())
    df, info = LB.label(d, emb, 0.10, V_cache=V)
    df = df[df.defined]
    counts = df.groupby(["edition", "status"]).size().unstack(fill_value=0)
    counts.to_csv(out / "dot_label_counts.csv")
    ex = pd.concat([g.sample(min(40, len(g)), random_state=0) for _, g in df[df.status == "new"].groupby("edition")])
    ex[["edition", "title", "industry", "code", "sim_prev", "survives"]].to_csv(out / "dot_new_examples.csv", index=False)
    fits = BT.fits(df, emb_kind)
    data = BT.dataset(df, emb_kind, fits_=fits)
    data.to_csv(out / "dot_cluster_dataset.csv", index=False)
    r = BT.run(data, n_boot=n_boot)
    r["table"].to_csv(out / "dot_backtest.csv", index=False)
    mean = r["table"].groupby("method")[["precision_at_20", "spearman", "auc_top_quintile"]].mean()
    mean.to_csv(out / "dot_backtest_mean.csv")
    # does the best simple rule (past emergence) beat null / frequency / V3 novelty? bootstrap over clusters
    P = r["preds"]
    rng = np.random.default_rng(1)
    host_ci = {}
    for other in ("permutation_null", "frequency", "v3_text_novelty"):
        diffs = []
        for _ in range(n_boot):
            vals = []
            for o in P.origin.unique():
                g = P[P.origin == o]
                cl = rng.choice(g["cluster"].unique(), g["cluster"].nunique())
                a = g[g.method == "host_past_emergence"].set_index("cluster").loc[cl]
                b = g[g.method == other].set_index("cluster").loc[cl]
                vals.append(BT._prec(a["score"].to_numpy(), a["y"].to_numpy()) - BT._prec(b["score"].to_numpy(), b["y"].to_numpy()))
            diffs.append(np.mean(vals))
        host_ci[other] = (float(np.quantile(diffs, .025)), float(np.quantile(diffs, .975)))
    # label sensitivity (tau quantile), same cluster fits
    sens = []
    for q in (0.05, 0.10, 0.20):
        dq, iq = LB.label(d, emb, q, V_cache=V)
        dq = dq[dq.defined]
        rq = BT.run(BT.dataset(dq, emb_kind, fits_=fits), n_boot=50)
        m = rq["table"].groupby("method")["precision_at_20"].mean()
        sens.append({"tau_quantile": q, "tau": iq["tau"], **m.round(3).to_dict()})
    pd.DataFrame(sens).to_csv(out / "dot_label_sensitivity.csv", index=False)
    # HDBSCAN check (brief's preferred clustering) at each origin
    hd = []
    for o in PA.EDITIONS[:-1]:
        f = CL.fit(df, o, emb_kind, method="hdbscan")
        hd.append({"origin": o, "clusters": f["n_clusters"], "noise_share": f["noise_share"]})
    pd.DataFrame(hd).to_csv(out / "hdbscan_check.csv", index=False)
    sv = SV.run(df, n_boot=n_boot)
    # modern O*NET title vintages
    t = MD.label(MD.titles(root / "data" / "raw" / "manual"))
    t.groupby(["vintage", "status"]).size().unstack(fill_value=0).to_csv(out / "onet_title_counts.csv")
    mb = MD.backtest(t, n_boot=n_boot)
    mb["table"].to_csv(out / "onet_backtest.csv", index=False)
    fw = forward(root, t)
    fw.to_csv(out / "emerging_hosts_2026.csv", index=False)
    summary = {"embedder": emb.name, "tau": info["tau"], "n_gender_renames": info["n_gender_renames"],
               "dot_ci_models_vs_best_baseline": r["ci"], "dot_best_baseline": r["best_baseline"], "dot_promoted_models": r["promoted"],
               "dot_host_rule_ci": host_ci, "survival": {k: v for k, v in sv.items() if k != "coef"}, "survival_coef": {k: float(v) for k, v in sv["coef"].items()},
               "onet_host_ci": mb["ci_host_vs"]}
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float), encoding="utf-8")
    return {"summary": summary, "counts": counts, "mean": mean, "sens": pd.DataFrame(sens), "hd": pd.DataFrame(hd), "onet": mb["table"], "forward": fw}


def forward(root: Path, t: pd.DataFrame) -> pd.DataFrame:
    """Observed 2020->2026 new titles by host occupation (data), technology-linked share (data), ranked by the
    past-emergence rule; annotated with Phase 16 demand (model) and O*NET hot-technology count (data)."""
    new = t[(t.vintage == "31.0") & (t.status == "new")].copy()
    new["tech"] = new["norm"].str.contains(MODERN_TECH, regex=True)
    g = new.groupby("soc").agg(new_titles_2026=("t", "size"), tech_titles=("tech", "sum"),
                               examples=("t", lambda s: "; ".join(s.head(6))),
                               tech_examples=("t", lambda s: "; ".join(s[new.loc[s.index, "tech"]].head(6))))
    allt = t[t.vintage == "31.0"].groupby("soc").size()
    g["titles_2026"] = g.index.map(allt)
    g["new_share"] = g["new_titles_2026"] / g["titles_2026"]
    occ = root / "reports" / "phase16" / "occupation_outlook.csv"
    if occ.exists():
        o = pd.read_csv(occ, dtype={"soc": str})
        o = o[(o.horizon == 2030) & (o.mechanism == "with_new_tasks")].set_index("soc")
        g = g.join(o[["occupation", "emp_2025", "wage", "change_median_pct", "vs_no_ai_median_pct", "category"]], how="left")
    from hctm.skills import load as SL
    tech = SL.technologies(root / "data" / "raw" / "manual", "31.0")
    g["hot_technologies"] = g.index.map(tech[tech.hot].groupby("soc").size()).fillna(0).astype(int)
    g = g.sort_values("new_titles_2026", ascending=False).reset_index()
    g["rank_past_emergence"] = np.arange(1, len(g) + 1)
    return g
