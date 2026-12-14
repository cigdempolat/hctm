"""Phase 21 engine: pathway set (stay, adapt, adjacent, multi-step, leadership, entrepreneurship; emerging specialties NOT admitted because no
Phase 18 model passed promotion) evaluated under slow/base/fast scenarios (Phase 16 shared draws). Similarity is only a feature of the
feasibility model (Phase 21 validation). User weights express preferences; the utility is a rank aggregation, not a prediction or probability.
Regret_s(i) = max_j U_s(j) - U_s(i) over the feasible occupation pathways; the 'robust' choice minimises max regret."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

SCEN = ("slow", "base", "fast")
DECLINE_PCT = -2.0       # a median fall of more than 2% in jobs over 5 years is not "stable"; set after seeing a -7% secretary example, not tuned on outcomes
SIGNIFICANT_PCT = -10.0  # Phase 16 'significantly less'
GROW_PCT = 5.0
N_ADJ, N_MID, N_LEAD = 25, 12, 25


@dataclass
class Profile2:
    occupation: str
    income_floor_usd: float | None = None
    max_training_years: float | None = None
    min_wage_ratio: float = 0.75            # destination median wage / current median wage (Nesta "desirable" rule); user-adjustable
    runway_months: float | None = None      # accepted; income during training is unknown, so only reported
    weights: dict = field(default_factory=lambda: {"income": 1.0, "demand": 1.0, "downside": 1.0, "feasibility": 1.0, "training": 1.0})
    include_entrepreneurship: bool = True
    region: str | None = None               # not applied (no state-level data)


class Context:
    def __init__(self, w, draws, feas, plan, outlook, records, kg_skills, soc2census):
        self.w, self.plan, self.records, self.kg_skills = w, plan, records, kg_skills
        self.feas, self.soc2census = feas, soc2census
        occ = w.occ.copy()
        ok = np.ones(len(occ), bool)
        d = {}
        for s in SCEN:
            a = (draws[s] - 1) * 100
            ok &= ~np.isnan(a).any(0)
            d[s] = a
        self.ok = pd.Series(ok, index=occ.index)
        self.med = pd.DataFrame({s: np.nanmedian(d[s], 0) for s in SCEN}, index=occ.index)
        self.p10 = pd.DataFrame({s: np.nanpercentile(d[s], 10, 0) for s in SCEN}, index=occ.index)
        self.occ = occ
        o = outlook[(outlook.horizon == 2030) & (outlook.mechanism == "with_new_tasks")].set_index("soc")
        self.driver = o["main_driver"].to_dict(); self.bls = o["bls_reference_pct"].to_dict(); self.category = o["category"].to_dict()

    def feasibility_pct(self, a: str, b: str) -> float:
        return self.feas(a, b)

    def outlook(self, soc: str) -> str:
        m = self.med.loc[soc]
        if m.min() <= SIGNIFICANT_PCT:
            return "significantly declining"
        if m.median() <= DECLINE_PCT:
            return "declining"
        if m.min() <= DECLINE_PCT:
            return "mixed (declining in at least one scenario)"
        return "growing" if m.min() >= GROW_PCT else "stable"


def _row(ctx: Context, p: Profile2, kind: str, soc: str, via: str | None = None, hops_feas: float | None = None) -> dict:
    o = ctx.occ.loc[soc]; me = ctx.occ.loc[p.occupation]
    gap = max(0.0, float(o.edu_years) - float(me.edu_years))
    lab = ctx.outlook(soc)
    declining = ctx.med.loc[soc].min() <= DECLINE_PCT
    row = {"path_type": kind, "soc": soc, "title": o.occupation, "via": via, "wage": float(o.wage), "wage_ratio": float(o.wage / me.wage),
           "edu_gap_years": gap, "licensed": f"occ:{soc}" in ctx.plan.licensed,
           "feasibility": ctx.feasibility_pct(p.occupation, soc) if hops_feas is None else hops_feas}
    for s in SCEN:
        row[f"demand_{s}_pct"] = float(ctx.med.loc[soc, s]); row[f"downside_{s}_pct"] = float(ctx.p10.loc[soc, s])
    row["outlook"] = lab
    row["stability_label"] = "not stable: declining in at least one scenario" if declining else "stable or growing"
    row["justification"] = (f"Phase 16 driver: {ctx.driver.get(soc, 'n/a')}; BLS reference {ctx.bls.get(soc, float('nan')):.1f}% vs HCTM base {row['demand_base_pct']:.1f}%" if declining else "")
    reasons = []
    if p.income_floor_usd is not None and o.wage < p.income_floor_usd:
        reasons.append(f"median wage ${o.wage:,.0f} below income floor")
    if p.max_training_years is not None and gap > p.max_training_years:
        reasons.append(f"needs ~{gap:.1f} y more formal education than allowed")
    if o.wage / me.wage < p.min_wage_ratio:
        reasons.append(f"wage ratio {o.wage / me.wage:.2f} below your minimum {p.min_wage_ratio}")
    row["feasible"] = not reasons; row["infeasible_reason"] = "; ".join(reasons)
    return row


def pathways(ctx: Context, p: Profile2) -> pd.DataFrame:
    me = p.occupation
    if me not in ctx.occ.index:
        raise KeyError(f"{me} not covered")
    cand = [s for s in ctx.occ.index if ctx.ok[s] and s != me]
    fe = pd.Series({s: ctx.feasibility_pct(me, s) for s in cand}).sort_values(ascending=False)
    rows = []
    if ctx.ok[me]:
        rows.append(_row(ctx, p, "stay", me, hops_feas=1.0))
        rows.append(_row(ctx, p, "adapt", me, hops_feas=1.0))
    adj = list(fe.index[:N_ADJ])
    rows += [_row(ctx, p, "adjacent", s) for s in adj]
    lead = [s for s in fe.index if s.startswith("11-")][:N_LEAD]
    rows += [_row(ctx, p, "leadership", s) for s in lead if ctx.occ.loc[s, "wage"] >= ctx.occ.loc[me, "wage"]]
    seen = set(adj)
    for b in adj[:N_MID]:
        fb = pd.Series({s: ctx.feasibility_pct(b, s) for s in cand if s not in seen and s != b}).sort_values(ascending=False)
        for c in fb.index[:3]:
            rows.append(_row(ctx, p, "multi_step", c, via=b, hops_feas=min(float(fe[b]), float(fb[c]))))
    df = pd.DataFrame(rows).drop_duplicates(["path_type", "soc"])
    df = _utilities(df, p)
    return df


def _utilities(df: pd.DataFrame, p: Profile2) -> pd.DataFrame:
    ok = df[df.feasible].copy()
    if ok.empty:
        return df.assign(max_regret=np.nan, mean_regret=np.nan, robust_rank=np.nan)
    r = lambda s, asc=True: s.rank(pct=True, ascending=asc)
    W = p.weights
    U = {}
    for s in SCEN:
        U[s] = (W["income"] * r(ok.wage_ratio) + W["demand"] * r(ok[f"demand_{s}_pct"]) + W["downside"] * r(ok[f"downside_{s}_pct"])
                + W["feasibility"] * r(ok.feasibility) + W["training"] * r(ok.edu_gap_years, False))
    Ud = pd.DataFrame(U)
    reg = Ud.max(0) - Ud
    ok["utility_slow"], ok["utility_base"], ok["utility_fast"] = Ud["slow"], Ud["base"], Ud["fast"]
    ok["max_regret"] = reg.max(1); ok["mean_regret"] = reg.mean(1)
    ok["robust_rank"] = ok.max_regret.rank(method="first")
    out = df.merge(ok[["path_type", "soc", "utility_slow", "utility_base", "utility_fast", "max_regret", "mean_regret", "robust_rank"]], on=["path_type", "soc"], how="left")
    return out


def check_rules(df: pd.DataFrame) -> list[str]:
    """Hard rules: declining occupations never carry a stability label, and any recommendation of one needs a justification."""
    bad = []
    for r in df.itertuples():
        declining = min(r.demand_slow_pct, r.demand_base_pct, r.demand_fast_pct) <= DECLINE_PCT
        if declining and r.stability_label == "stable or growing":
            bad.append(f"{r.soc} labelled stable while declining")
        if declining and not r.justification:
            bad.append(f"{r.soc} declining without justification")
    return bad


def adapt_actions(ctx: Context, p: Profile2, elem: pd.DataFrame, n: int = 5) -> list[dict]:
    """Within-occupation adaptation: rising competencies (Phase 19, validated momentum) the occupation already uses at above-median level."""
    lv = ctx.w.LV.loc[p.occupation]
    e = elem.copy()
    e["id"] = e["Element ID"].astype(str)
    e = e[e.id.isin(lv.index)]
    e["user_level"] = e.id.map(lv)
    e = e[e.user_level >= lv.median()].sort_values("forecast_change_2025_30", ascending=False).head(n)
    return [{"competency": r.element_name, "forecast_change_2025_30": float(r.forecast_change_2025_30)} for r in e.itertuples()]


def entrepreneurship(ctx: Context, p: Profile2, recs: list[dict], R, k: int = 3) -> list[dict]:
    sk = ctx.kg_skills(p.occupation)
    m = R.match([r for r in recs if r["kind"] == "task_substitution"], sk)
    out = []
    for r in m.head(k).itertuples():
        rec = next(x for x in recs if x["id"] == r.id)
        out.append({"record": r.id, "skill_overlap": float(r.skill_overlap), "service": rec["proposed_service"]["value"],
                    "customer": rec["target_customer"]["value"], "outcomes": "unknown (no validated outcome model; market size, revenue and cost not estimated)"})
    return out
