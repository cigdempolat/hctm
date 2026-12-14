"""Eight analyses over saved outputs; each returns a DataFrame that run.py saves under reports/phase23."""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 23
COMP = ["displacement_m", "new_tasks_m", "product_demand_direct_m", "product_demand_spillover_m", "new_activity_direct_m", "new_activity_spillover_m"]


def scenario_comparison(root: Path) -> pd.DataFrame:
    d = pd.read_csv(root / "reports/phase16/decomposition_aggregate.csv")
    rows = []
    for (h, m), g in d.groupby(["horizon", "mechanism"]):
        t = g.set_index("scenario")
        rows.append({"horizon": h, "mechanism": m, "total_slow_m": t.loc["slow", "total_m_median"], "total_base_m": t.loc["base", "total_m_median"], "total_fast_m": t.loc["fast", "total_m_median"],
                     "total_spread_m": t.total_m_median.max() - t.total_m_median.min(), "u_slow": t.loc["slow", "unemployment_median"], "u_base": t.loc["base", "unemployment_median"],
                     "u_fast": t.loc["fast", "unemployment_median"], "u_spread_pp": t.unemployment_median.max() - t.unemployment_median.min(),
                     "fast_below_slow_unemployment": bool(t.loc["fast", "unemployment_median"] < t.loc["slow", "unemployment_median"])})
    return pd.DataFrame(rows)


def decomposition(root: Path) -> pd.DataFrame:
    d = pd.read_csv(root / "reports/phase16/decomposition_aggregate.csv")
    out = d[["horizon", "scenario", "mechanism", "total_m_median"]].copy()
    for c in COMP:
        out[c] = d[f"{c[:-2]}_m_median"] if f"{c[:-2]}_m_median" in d else d[f"{c}_median"]
    out["sum_of_component_medians_m"] = out[COMP].sum(axis=1)       # medians do not add: the exact telescoping holds draw by draw
    out["median_gap_m"] = out["total_m_median"] - out["sum_of_component_medians_m"]
    out["largest_positive"] = out[COMP].idxmax(axis=1)
    out["largest_negative"] = out[COMP].idxmin(axis=1)
    return out


# ---- change points -----------------------------------------------------------------------------------------------------------------
def _stat(x: np.ndarray) -> tuple[float, int]:
    n = len(x); best, bt = 0.0, 0
    for t in range(3, n - 2):
        a, b = x[:t], x[t:]
        sp = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (n - 2)) + 1e-12
        s = abs(a.mean() - b.mean()) / (sp * np.sqrt(1 / len(a) + 1 / len(b)))
        if s > best: best, bt = s, t
    return best, bt


def _ar1(x: np.ndarray) -> float:
    z = x - x.mean()
    return float(np.clip((z[1:] @ z[:-1]) / (z[:-1] @ z[:-1] + 1e-12), -0.9, 0.9))


def changepoint(x: np.ndarray, n_sim: int = 1000, rng=None) -> dict:
    """Single mean-shift change point; p-value against an AR(1) null with the series' own autocorrelation (serial correlation inflates naive t tests)."""
    rng = rng or np.random.default_rng(SEED)
    s, t = _stat(x)
    res = np.r_[x[:t] - x[:t].mean(), x[t:] - x[t:].mean()]
    p1 = _ar1(res); p1 = p1 + (1 + 3 * max(p1, 0)) / len(x)            # Kendall small-sample bias correction (split residuals understate persistence)
    p2 = _ar1(x - x.mean())                                            # single-mean residuals overstate persistence when a shift exists
    phi = float(np.clip((p1 + p2) / 2, -0.9, 0.9)); sd = 0.5 * x.std(ddof=1) + 0.5 * res.std(ddof=2)   # blend chosen by synthetic calibration (docs/phase23)
    innov = sd * np.sqrt(1 - phi ** 2)
    null = []
    for _ in range(n_sim):
        e = rng.normal(0, innov, len(x)); y = np.zeros(len(x)); y[0] = rng.normal(0, sd)
        for i in range(1, len(x)): y[i] = phi * y[i - 1] + e[i]
        null.append(_stat(y)[0])
    return {"stat": s, "idx": t, "p": float((1 + np.sum(np.array(null) >= s)) / (n_sim + 1)), "phi": phi}


def bh(p: np.ndarray) -> np.ndarray:
    n = len(p); o = np.argsort(p); q = np.empty(n); prev = 1.0
    for rank, i in zip(range(n, 0, -1), o[::-1]):
        prev = min(prev, p[i] * n / rank); q[i] = prev
    return q


def change_points(root: Path, n_sim: int = 1000) -> pd.DataFrame:
    rows = []
    a = pd.read_csv(root / "reports/phase9b/atus_hours_by_category_2003_2024.csv").set_index("TUYEAR")
    rng = np.random.default_rng(SEED)
    for c in a.columns:
        x = a[c].to_numpy(); r = changepoint(x, n_sim, rng)
        rows.append({"series": f"ATUS hours/day: {c}", "source": "reports/phase9b/atus_hours_by_category_2003_2024.csv", "n": len(x), "year": int(a.index[r["idx"]]),
                     "before_mean": x[:r["idx"]].mean(), "after_mean": x[r["idx"]:].mean(), "stat": r["stat"], "p": r["p"], "phi": r["phi"]})
    b = pd.read_csv(root / "data/raw/manual/bds2023_sec.csv"); b["sector"] = b.sector.astype(str)
    for s, g in b[b.sector != "99"].groupby("sector"):
        g = g.sort_values("year"); x = np.diff(np.log(g.emp.to_numpy())); yrs = g.year.to_numpy()[1:]
        r = changepoint(x, n_sim, rng)
        rows.append({"series": f"BDS employment growth: NAICS {s}", "source": "data/raw/manual/bds2023_sec.csv", "n": len(x), "year": int(yrs[r["idx"]]),
                     "before_mean": x[:r["idx"]].mean(), "after_mean": x[r["idx"]:].mean(), "stat": r["stat"], "p": r["p"], "phi": r["phi"]})
    d = pd.DataFrame(rows)
    d["q_bh"] = bh(d.p.to_numpy())
    d["significant_fdr10"] = d.q_bh < 0.10
    return d


def changepoint_check(n_rep: int = 200, n: int = 22, shift_sd: float = 2.0, phi: float = 0.5, n_sim: int = 200) -> dict:
    """Synthetic check: false-positive rate with no break and power with a mid-series shift (AR(1) noise)."""
    rng = np.random.default_rng(SEED + 1)
    def series(shift):
        e = rng.normal(size=n); y = np.zeros(n)
        for i in range(1, n): y[i] = phi * y[i - 1] + e[i]
        y = y / y.std(); y[n // 2:] += shift
        return y
    fp = np.mean([changepoint(series(0.0), n_sim, rng)["p"] < 0.05 for _ in range(n_rep)])
    pw = np.mean([changepoint(series(shift_sd), n_sim, rng)["p"] < 0.05 for _ in range(n_rep)])
    return {"n": n, "ar1_phi": phi, "shift_sd": shift_sd, "false_positive_rate_at_5pct": float(fp), "power_at_5pct": float(pw), "reps": n_rep}


# ---- sensitivity, bottlenecks, opportunities, explanations ------------------------------------------------------------------------------
def sensitivity(root: Path) -> pd.DataFrame:
    rows = []
    for tag, f in (("unemployment_rate", "structural_sobol_unemployment_rate"), ("jobs_change_m", "structural_sobol_jobs_change_m"), ("q1_income_pct", "structural_sobol_q1_income_pct")):
        d = pd.read_csv(root / f"reports/phase8/{f}.csv").rename(columns={"Unnamed: 0": "assumption"})
        d["output"] = tag; d["source"] = f"reports/phase8/{f}.csv"; d["rank_by_total_effect"] = d.ST.rank(ascending=False).astype(int)
        rows.append(d)
    s = pd.concat(rows)
    sc = pd.read_csv(root / "reports/phase16/scenario_comparison.csv") if False else None
    return s


def mechanism_sensitivity(root: Path) -> pd.DataFrame:
    d = pd.read_csv(root / "reports/phase16/decomposition_aggregate.csv")
    p = d.pivot_table(index=["horizon", "scenario"], columns="mechanism", values=["total_m_median", "unemployment_median"]).reset_index()
    p.columns = ["horizon", "scenario", "total_demand_only_m", "total_with_new_tasks_m", "u_demand_only", "u_with_new_tasks"]
    p["reinstatement_effect_m"] = p.total_with_new_tasks_m - p.total_demand_only_m
    p["reinstatement_effect_u_pp"] = p.u_with_new_tasks - p.u_demand_only
    return p


def bottlenecks(root: Path) -> pd.DataFrame:
    b = pd.read_csv(root / "reports/phase10/bottlenecks_measured.csv")
    b["binding"] = b.pressure > 1.0
    b["source"] = "reports/phase10/bottlenecks_measured.csv"
    ic = pd.read_csv(root / "reports/phase16/infrastructure_constrained.csv")
    u = ic[ic.variant == "unconstrained"].set_index(["scenario", "horizon", "mechanism"])
    ic = ic[ic.variant != "unconstrained"].copy()
    ic["jobs_lost_to_constraint_m"] = [u.loc[(r.scenario, r.horizon, r.mechanism), "total_m"] - r.total_m for r in ic.itertuples()]
    ic["unemployment_added_pp"] = [r.unemployment - u.loc[(r.scenario, r.horizon, r.mechanism), "unemployment"] for r in ic.itertuples()]
    return b, ic


def opportunities(root: Path) -> pd.DataFrame:
    recs = pd.read_csv(root / "reports/phase20/opportunity_records.csv")
    t = recs[recs.kind == "task_substitution"].copy()
    ev = t.evidence.apply(lambda s: eval(s) if isinstance(s, str) else {})
    t["occupation"] = ev.apply(lambda e: e.get("occupation", ""))
    t["soc"] = t.occupation.str[4:]
    t["labor_cost_busd"] = t.exposed_labor_comp_busd.astype(float)
    o = pd.read_csv(root / "reports/phase16/occupation_outlook.csv")
    o = o[(o.horizon == 2030) & (o.scenario == "pooled") & (o.mechanism == "with_new_tasks")].set_index("soc")
    t["occupation_jobs_vs_no_ai_pct"] = t.soc.map(o.vs_no_ai_median_pct)
    t["occupation_title"] = t.soc.map(o.occupation)
    t["industry"] = t.id.str.split(":").str[1]
    bn = bottlenecks(root)[0]
    t["energy_pressure_binding"] = bool(bn[(bn.resource == "energy")].pressure.max() > 1.0)
    t["market_size"] = t.market_size
    return t[["id", "industry", "soc", "occupation_title", "labor_cost_busd", "occupation_jobs_vs_no_ai_pct", "proposed_service", "target_customer", "validation_status", "market_size", "energy_pressure_binding"]].sort_values("labor_cost_busd", ascending=False)


def explanations(root: Path, k: int = 3) -> pd.DataFrame:
    p = pd.read_csv(root / "reports/phase21/pathways_examples.csv")
    rows = []
    for name, g in p.groupby("profile"):
        ok = g[g.feasible & g.robust_rank.notna()]
        for kind in ("adjacent", "multi_step", "leadership"):
            t = ok[ok.path_type == kind].sort_values("robust_rank").head(1)
            if t.empty: continue
            r = t.iloc[0]
            pct = lambda c, asc=True: float((ok[c] <= r[c]).mean()) if asc else float((ok[c] >= r[c]).mean())
            rows.append({"profile": name, "path_type": kind, "soc": r.soc, "title": r.title, "via": r.via, "max_regret": r.max_regret,
                         "wage_ratio": r.wage_ratio, "wage_pct_among_feasible": pct("wage_ratio"), "demand_slow_pct": r.demand_slow_pct, "demand_fast_pct": r.demand_fast_pct,
                         "worst_scenario_demand_pct": min(r.demand_slow_pct, r.demand_base_pct, r.demand_fast_pct), "demand_pct_among_feasible": pct("demand_base_pct"),
                         "feasibility": r.feasibility, "feasibility_pct_among_feasible": pct("feasibility"), "edu_gap_years": r.edu_gap_years, "stability_label": r.stability_label})
        st = g[g.path_type == "stay"]
        if len(st):
            s = st.iloc[0]
            rows.append({"profile": name, "path_type": "stay", "soc": s.soc, "title": s.title, "via": None, "max_regret": s.max_regret, "wage_ratio": 1.0, "wage_pct_among_feasible": np.nan,
                         "demand_slow_pct": s.demand_slow_pct, "demand_fast_pct": s.demand_fast_pct, "worst_scenario_demand_pct": min(s.demand_slow_pct, s.demand_base_pct, s.demand_fast_pct),
                         "demand_pct_among_feasible": np.nan, "feasibility": 1.0, "feasibility_pct_among_feasible": np.nan, "edu_gap_years": 0.0, "stability_label": s.stability_label})
    return pd.DataFrame(rows)


# ---- evidence retrieval ---------------------------------------------------------------------------------------------------------------
def evidence_index(root: Path) -> pd.DataFrame:
    from hctm.observatory import provenance as P
    rows = []
    for fam in P.FAMILY:
        c = P.card(fam, root)
        rows.append({"kind": "provenance", "key": fam, "status": c["validation_status"], "text": f"{c['forecast']}. {c['validation']}. {c['type']}", "source": "src/hctm/observatory/provenance.py"})
    for f in sorted((root / "docs").glob("phase*/VALIDATION_LOG.md")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith("|") and not line.startswith("|---") and not line.lower().startswith("| check"):
                cells = [c.strip() for c in line.strip("|").split("|")]
                if len(cells) >= 3:
                    rows.append({"kind": "validation_row", "key": f"{f.parent.name}: {cells[0][:60]}", "status": cells[-1][:60], "text": " ".join(cells), "source": str(f.relative_to(root))})
    return pd.DataFrame(rows)


def retrieve(idx: pd.DataFrame, query: str, k: int = 5) -> pd.DataFrame:
    from sklearn.feature_extraction.text import TfidfVectorizer
    v = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True).fit(idx.text.tolist() + [query])
    s = (v.transform(idx.text) @ v.transform([query]).T).toarray().ravel()
    o = np.argsort(-s)[:k]
    return idx.iloc[o].assign(score=s[o])


def sector_jobs_named(root: Path) -> pd.DataFrame:
    from hctm.needs.run import SECTOR_NAMES
    d = pd.read_csv(root / "reports/phase16/sector_jobs.csv", dtype={"sector": str})
    d["sector_name"] = d.sector.map(SECTOR_NAMES)
    return d
