"""Day-in-life narratives built only from saved structured outputs. Every sentence carries one tag:
[data] observed, [model] model output, [assumption] scenario assumption, [illustrative] connective storytelling."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def _h(x: float) -> str:
    return f"{int(x)}h{int(round((x - int(x)) * 60)):02d}"


def profiles(root: Path) -> list[dict]:
    return json.load(open(root / "reports" / "phase6" / "profiles_2030.json"))


def day(root: Path, pid: str, horizon: int, scenario: str = "base", mechanism: str = "with_new_tasks") -> list[tuple[str, str]]:
    p = next(x for x in profiles(root) if x["profile"]["id"] == pid)
    pr, out = p["profile"], []
    v4 = root / "reports" / "phase16" / "occupation_outlook.csv"
    occ = pd.read_csv(v4 if v4.exists() else root / "reports" / "phase15" / "occupation_outlook.csv", dtype={"soc": str})
    mac = pd.read_csv(root / "reports" / "phase15" / "macro_outlook.csv")
    res = pd.read_csv(root / "reports" / "phase15" / "resources.csv")
    age = pr["age"] + (horizon - 2025)
    out.append(("illustrative", f"{pr['name']} is {age} in {horizon}."))
    if horizon == 2030:
        h, h0 = p["hours_2030_mean"], p.get("hours_2025", {})
        work = h.get("work", 0)
        out.append(("model", f"On an average day {pr['name']} works {_h(work)} (vs {_h(h0.get('work', work))} in 2025), sleeps {_h(h['sleep'])} "
                             f"and has {_h(h.get('leisure', 0))} of leisure."))
        out.append(("model", f"Chance of using AI tools regularly: {p['ai_use_prob']*100:.0f}% "
                             f"(range {p['ai_use_range'][0]*100:.0f}-{p['ai_use_range'][1]*100:.0f}%)."))
        if "same_job" in p:
            out.append(("model", f"Job in 2030: {p['same_job']*100:.0f}% chance in the same job ({p['occupation']}), {p['other_job']*100:.0f}% in another job, "
                                 f"{p['unemployed']*100:.0f}% unemployed; about {p['job_task_hours_automated_pct']:.0f}% of work task-hours done by AI or robots."))
    if pr.get("soc"):
        r = occ[(occ.soc == pr["soc"]) & (occ.horizon == horizon) & (occ.mechanism == mechanism)]
        if len(r):
            r = r.iloc[0]
            out.append(("model", f"Jobs in this occupation by {horizon}: {r['change_median_pct']:+.0f}% vs 2025 "
                                 f"(80% range {r['change_p10_pct']:+.0f}% to {r['change_p90_pct']:+.0f}%), category '{r['category']}'."))
            out.append(("assumption", f"Mechanism: {mechanism.replace('_', ' ')}; all scenarios pooled."))
    u = mac[(mac.horizon == horizon) & (mac.scenario == scenario) & (mac.mechanism == mechanism) & (mac.metric == "unemployment_rate")].iloc[0]
    out.append(("model", f"National unemployment in this {scenario} scenario: {u['median']:.1f}% ({u['p10']:.1f}-{u['p90']:.1f}%)."))
    e = res[(res.resource == "energy") & res.metric.str.contains("price")]
    if len(e) and horizon == 2030:
        out.append(("model", f"Electricity bills are about {e.iloc[0]['value'].split(' ')[0]}% higher than without data-center demand."))
    ft = res[res.resource == "free time"]
    if len(ft) and horizon == 2030:
        out.append(("model", f"The average person gains {ft.iloc[0]['value'].split(' ')[0].lstrip('+')} minutes of leisure a day as AI takes over errands and paperwork."))
    if horizon == 2035:
        out.append(("illustrative", "2035 daily hours are not modelled (Phase 6 stops at 2030); the lines above are the only model numbers for 2035."))
    return out
