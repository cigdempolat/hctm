"""Phase 6 runner: civilization modules and a simulated 24-hour day in 2030 for household profiles.

Narratives are generated only from the structured outputs (`profiles_2030.json`); every sentence carries a tag:
[data] observed, [model] simulation output, [assumption] a stated assumption, [illustrative] fictional framing.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

from hctm.civilization import modules as C  # noqa: E402
from hctm.config import Paths  # noqa: E402
from hctm.economy import phase4 as P4  # noqa: E402
from hctm.economy import sfc  # noqa: E402
from hctm.labor_v2.phase3 import YEARS, load_inputs, run_mc  # noqa: E402

# Illustrative composite households (fictional names). soc None = not in the labor force.
PROFILES = [
    {"id": "maya", "name": "Maya", "age": 27, "soc": "43-4051", "role": "customer service representative", "income": "30k_70k"},
    {"id": "daniel", "name": "Daniel", "age": 41, "soc": "29-1141", "role": "registered nurse", "income": "over_100k"},
    {"id": "priya", "name": "Priya", "age": 35, "soc": "15-1252", "role": "software developer", "income": "over_100k"},
    {"id": "marcus", "name": "Marcus", "age": 52, "soc": "53-3032", "role": "long-haul truck driver", "income": "30k_70k"},
    {"id": "linda", "name": "Linda", "age": 47, "soc": "43-3031", "role": "bookkeeping clerk", "income": "30k_70k"},
    {"id": "rosa", "name": "Rosa", "age": 33, "soc": "35-2014", "role": "restaurant cook", "income": "under_30k"},
    {"id": "walter", "name": "Walter", "age": 71, "soc": None, "role": "retiree", "income": "under_30k"},
    {"id": "jayden", "name": "Jayden", "age": 17, "soc": None, "role": "high school student", "income": "30k_70k"},
]
PEW_AGE = lambda a: "18-29" if a < 30 else "30-49" if a < 50 else "50-64" if a < 65 else "65+"  # noqa: E731
U0 = 0.042   # baseline unemployment, as in Phase 4 [X]
SHOW = ["sleep", "personal_care", "eating", "work", "education", "household", "purchasing", "care_household",
        "care_nonhousehold", "civic", "leisure", "phone_mail", "other"]
LABEL = {"sleep": "sleep", "personal_care": "personal care", "eating": "eating", "work": "paid work",
         "education": "learning / job search", "household": "housework", "purchasing": "shopping & errands",
         "care_household": "caring for family", "care_nonhousehold": "helping others", "civic": "civic & religious",
         "leisure": "leisure & sport", "phone_mail": "calls, mail, email", "other": "other"}


def load_catalog(paths: Paths) -> dict:
    return yaml.safe_load((paths.root / "data" / "catalog" / "civilization_parameters.yaml").read_text(encoding="utf-8"))


def simulate_profile(p: dict, cat: dict, draws: list, base: pd.DataFrame, ai_use_2030: pd.DataFrame,
                     rng, shorter_week: bool = False) -> dict:
    sleep_share = cat["time_use_2025"]["sleep_share_of_personal_care"]["value"]
    ft = cat["time_use_2025"]["workday_hours_full_time"]["value"]
    base_day = C.baseline_day(cat, p["age"])
    hs = cat["home_time_savings"]
    mult = C.access_multiplier(cat, p["income"])
    use = np.clip(ai_use_2030[PEW_AGE(max(p["age"], 18))].to_numpy() * mult, 0, 0.98)
    days, probs = [], {"same_job": [], "other_job": [], "unemployed": []}
    S_job = []
    for i, d in enumerate(draws):
        sv = {a: rng.uniform(*hs[a]) for a in ("purchasing", "phone_mail", "household", "education")}
        u = use[i % len(use)]
        if p["soc"] is None:
            states = [(1.0, base_day)]
        else:
            k = base.index.get_loc(p["soc"])
            y = d["years"][2030]
            dem = y["demand"][k]
            S = y["S_ai"][k] + y["S_rb"][k]
            S_job.append(S)
            rho = d["params"]["new_work"]
            disp = max(0.0, 1 - dem)
            p_un = min(1.0, U0 + disp * (1 - rho))
            p_other = disp * rho
            p_same = max(0.0, 1 - p_un - p_other)
            for k2, v in (("same_job", p_same), ("other_job", p_other), ("unemployed", p_un)):
                probs[k2].append(v)
            hours = ft * (1 - 0.5 * S * (1 - rho)) if shorter_week else ft
            wd = C.workday(base_day, hours)
            states = [(p_same + p_other, wd), (p_un, C.displaced_day(wd, cat["displaced_time"]["job_search_training"]))]
        exp = sum(w * ((1 - u) * day + u * C.apply_ai_at_home(day, sv)) for w, day in states)
        days.append(C.split_sleep(exp, sleep_share))
    D = pd.DataFrame(days)
    out = {"profile": p, "hours_2030_mean": D.mean()[SHOW].to_dict(), "hours_2030_p10": D.quantile(0.1)[SHOW].to_dict(),
           "hours_2030_p90": D.quantile(0.9)[SHOW].to_dict(), "ai_use_prob": float(np.mean(use)),
           "ai_use_range": [float(np.quantile(use, 0.1)), float(np.quantile(use, 0.9))]}
    b = C.split_sleep(C.workday(base_day, ft) if p["soc"] else base_day, sleep_share)
    out["hours_2025"] = b[SHOW].to_dict()
    if p["soc"]:
        out.update({k: float(np.mean(v)) for k, v in probs.items()})
        out["job_task_hours_automated_pct"] = float(np.median(S_job) * 100)
        out["occupation"] = str(base.loc[p["soc"], "occupation"])
        out["wage"] = float(base.loc[p["soc"], "mean_wage"])
    return out


def schedule(hours: dict, worker: bool) -> list[tuple[str, str, str]]:
    """Order the model's hours into clock blocks starting 06:30 (ordering is illustrative)."""
    h = dict(hours)
    order = [("personal_care", 1.0), ("eating", 0.3)]
    if worker and h["work"] > 0.5:
        order += [("work", 0.5), ("eating", 0.4), ("work", 0.5), ("education", 1.0)]
    else:
        order += [("education", 0.6), ("work", 0.5), ("eating", 0.4), ("education", 0.4), ("work", 0.5)]
    order += [("purchasing", 1.0), ("household", 1.0), ("care_household", 1.0), ("care_nonhousehold", 1.0),
              ("civic", 1.0), ("phone_mail", 1.0), ("other", 1.0), ("eating", 0.3), ("leisure", 1.0)]
    t, blocks = 6.5, []
    for act, frac in order:
        dur = h[act] * frac
        if dur < 0.05:
            continue
        blocks.append((act, t, dur))
        t += dur
    blocks.append(("sleep", t, h["sleep"]))
    fmt = lambda x: f"{int(x % 24):02d}:{int(round((x % 1) * 60)) % 60:02d}"  # noqa: E731
    merged = []
    for act, s, dur in blocks:
        if merged and merged[-1][0] == act:
            merged[-1] = (act, merged[-1][1], merged[-1][2] + dur)
        else:
            merged.append((act, s, dur))
    return [(fmt(s), fmt(s + dur), LABEL[a]) for a, s, dur in merged]


def narrative(r: dict, ctx: dict) -> str:
    p, h = r["profile"], r["hours_2030_mean"]
    b = r["hours_2025"]
    lines = [f"### {p['name']}, {p['age']} — {p['role']}",
             f"[illustrative] {p['name']} is a fictional composite; every number below comes from the simulation tables."]
    if p["soc"]:
        lines.append(f"[model] Chance of still working as a {p['role']} at the end of 2030 (base scenario): "
                     f"{r['same_job']:.0%}; moved to another job: {r['other_job']:.0%}; unemployed: {r['unemployed']:.0%}.")
        lines.append(f"[model] AI and robots handle about {r['job_task_hours_automated_pct']:.0f}% of this occupation's "
                     f"task hours. Under current policy the workday stays {b['work']:.1f} h; firms take the saving as "
                     f"output or fewer staff. With a shorter-week policy it would be about {ctx['shorter'][p['id']]:.1f} h.")
        q = ctx["quintile"](r["wage"])
        lines.append(f"[model] Real disposable income of this pay fifth (Q{q}) vs a no-AI 2030: "
                     f"{ctx['income'][q]:+.1f}% (status quo policy; {ctx['income_ubi'][q]:+.1f}% with a profit-funded UBI).")
    elif p["role"] == "retiree":
        lines.append(f"[model] Not in the labor model. Benefits are fixed in dollars, so lower prices "
                     f"({ctx['price_level']:+.1f}% by 2030) raise their real value by about {-ctx['price_level']:.1f}%.")
    else:
        lines.append(f"[data] Teen use of ChatGPT for schoolwork rose from 13% (2023) to 26% (2024); "
                     f"[model+assumption] it reaches {ctx['student_ai']:.0%} by 2030 (ceiling 60–95% assumed).")
    lines.append(f"[model+assumption] Chance of using AI chatbots by 2030: {r['ai_use_prob']:.0%} "
                 f"(from Pew age trends, adjusted for home-internet access by income). An AI user saves an assumed "
                 f"5–30% of shopping, errand and email time; in this model it goes to leisure.")
    if p["income"] in ("under_30k", "30k_70k"):
        e = ctx["electricity"]
        lines.append(f"[data+assumption] Data centers could use {e['data_center_share_2030_pct']:.1f}% of US power by 2030 "
                     f"(LBNL); with an assumed price response this adds about {e['price_change_pct']:.0f}% to electricity "
                     f"prices, roughly {e['budget_hit_low_income_pct']:.1f}% of a lower-income budget.")
    if p["age"] >= 65:
        hh = ctx["health"]
        lines.append(f"[model] Health care: aging raises demand per person by about {hh['aging_demand_growth_pct']:.1f}% "
                     f"by 2030; AI lowers health prices about {-hh['health_price_change_pct']:.1f}%.")
    diff = {k: h[k] - b[k] for k in SHOW}
    up = max(diff, key=diff.get)
    down = min(diff, key=diff.get)
    lines.append(f"[model] Average 2030 day (averaged over the chance of job loss and of using AI): sleep {h['sleep']:.1f} h, paid work {h['work']:.1f} h, leisure "
                 f"{h['leisure']:.1f} h, housework {h['household']:.1f} h. Biggest change vs 2025: {LABEL[up]} "
                 f"{diff[up]:+.2f} h, {LABEL[down]} {diff[down]:+.2f} h.")
    sch = schedule(h, bool(p["soc"]))
    lines.append("[illustrative] One way the hours could fall on the clock: " +
                 "; ".join(f"{a}–{z} {lab}" for a, z, lab in sch) + ".")
    return "\n\n".join(lines)


def run(paths: Paths, n: int = 200, quick: bool = False) -> dict:
    out = paths.root / "reports" / "phase6"
    out.mkdir(parents=True, exist_ok=True)
    n = 60 if quick else n
    rng = np.random.default_rng(6)
    cat = load_catalog(paths)
    inp = load_inputs(paths)
    base = inp["base"]
    draws = run_mc(inp, n=n, scenarios=("base",), seed=61)["base"]
    occ = pd.read_csv(paths.root / "reports" / "phase3" / "occupations_2030_base.csv", dtype={"soc": str})
    ep = pd.read_csv(paths.raw / "processed" / "ep_occupation.csv", dtype={"soc": str})
    sectors = pd.read_csv(paths.root / "reports" / "phase3" / "sectors_2030.csv", header=[0, 1], index_col=0)
    p4 = pd.read_csv(paths.root / "reports" / "phase4" / "results.csv")
    ceil = rng.uniform(0.85, 0.98, n)
    # modules
    use30 = C.ai_use_by_age(cat, 2030.0, ceil)
    use25 = C.ai_use_by_age(cat, 2025.1, ceil)
    social = pd.DataFrame({"2025": use25.median(), "2030 median": use30.median(), "2030 p10": use30.quantile(0.1),
                           "2030 p90": use30.quantile(0.9)}) * 100
    edu = C.jobs_by_education(occ, ep)
    student = C.student_ai_use(cat, 2030.0, rng.uniform(0.6, 0.95, n))
    hl = C.health(cat, occ, float(sectors[("price_change_pct", "base")].get("62", 0.0)), rng)
    elec = {s: C.electricity(cat, s, rng) for s in ("slow", "base", "fast")}
    # wealth: Phase 4 economy, base scenario
    c, qmap = P4.calib(paths, base)
    T = len(YEARS)
    z = lambda m: {"S": np.zeros((m, T)), "S_q": np.zeros((m, T, 5)), "wage_q_change": np.zeros((m, T, 5)),  # noqa: E731
                   "rho": np.zeros(m), "pass_through": np.zeros(m)}
    b0 = sfc.run(c, **z(1))
    kw = dict(G_real=b0["G_real_solved"], k_mpc=b0["k_mpc"])
    pth = P4.draws_to_paths(draws, base, qmap)
    runs = {"no_ai": sfc.run(c, **z(len(draws)), **kw)}
    for pol in sfc.POLICIES:
        runs[pol] = sfc.run(c, **pth, policy=pol, **kw)
    t30 = int(np.where(YEARS == 2030)[0][0])
    wealth = pd.concat([C.wealth_summary({"2025": runs["no_ai"]}, 0, c.equity_q),
                        C.wealth_summary(runs, t30, c.equity_q)], ignore_index=True)
    # profiles
    b30 = p4[(p4["year"] == 2030) & (p4["scenario"] == "base")].set_index("policy")
    srt = base.sort_values("mean_wage")
    cuts = srt["mean_wage"].to_numpy()[np.searchsorted((srt["employment"].cumsum() / srt["employment"].sum()).to_numpy(),
                                                       [0.2, 0.4, 0.6, 0.8])]
    ctx = {"income": {k: b30.loc["status_quo", f"real_income_q{k}_pct"] for k in range(1, 6)},
           "income_ubi": {k: b30.loc["ubi", f"real_income_q{k}_pct"] for k in range(1, 6)},
           "price_level": float(b30.loc["status_quo", "price_level_pct"]),
           "quintile": lambda w: int(np.searchsorted(cuts, w) + 1), "electricity": elec["base"], "health": hl,
           "student_ai": float(np.median(student))}
    profs = [simulate_profile(p, cat, draws, base, use30, rng) for p in PROFILES]
    ctx["shorter"] = {p["id"]: simulate_profile(p, cat, draws, base, use30, np.random.default_rng(6),
                                                shorter_week=True)["hours_2030_mean"]["work"]
                      / max(1e-9, 1 - (lambda r: r.get("unemployed", 0))(profs[i]))
                      for i, p in enumerate(PROFILES) if p["soc"]}
    # save structured outputs first; narratives read only from them
    hours = pd.DataFrame([{"profile": r["profile"]["id"], "year": y, **r[key]} for r in profs
                          for y, key in ((2025, "hours_2025"), (2030, "hours_2030_mean"))])
    hours.to_csv(out / "profile_hours.csv", index=False)
    (out / "profiles_2030.json").write_text(json.dumps(profs, indent=2, default=float), encoding="utf-8")
    social.round(1).to_csv(out / "ai_use_by_age.csv")
    edu.to_csv(out / "education_jobs.csv", index=False)
    wealth.to_csv(out / "wealth.csv", index=False)
    mods = {"health": hl, "electricity": elec, "student_ai_use_2030": {"median": float(np.median(student)),
            "p10": float(np.quantile(student, 0.1)), "p90": float(np.quantile(student, 0.9))}}
    (out / "modules.json").write_text(json.dumps(mods, indent=2, default=float), encoding="utf-8")
    stored = json.loads((out / "profiles_2030.json").read_text(encoding="utf-8"))
    stories = [narrative(r, ctx) for r in stored]
    chart(out, hours)
    report(out, social, edu, student, hl, elec, wealth, stories)
    return {"profiles": profs, "health": hl, "electricity": elec, "wealth": wealth, "education": edu, "social": social}


def chart(out, hours):
    ids = hours["profile"].unique()
    fig, ax = plt.subplots(figsize=(11, 6))
    cmap = plt.get_cmap("tab20")
    yl = []
    for i, pid in enumerate(ids):
        for j, y in enumerate((2025, 2030)):
            row = hours[(hours["profile"] == pid) & (hours["year"] == y)].iloc[0]
            left = 0.0
            ypos = i * 2.6 + j
            for k, a in enumerate(SHOW):
                ax.barh(ypos, row[a], left=left, color=cmap(k), label=LABEL[a] if (i == 0 and j == 0) else None)
                left += row[a]
            yl.append((ypos, f"{pid} {y}"))
    ax.set_yticks([p for p, _ in yl], [s for _, s in yl], fontsize=7)
    ax.set_xlim(0, 24)
    ax.set_xlabel("Hours in an average day (workers: a workday)")
    ax.legend(ncol=4, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.08))
    ax.set_title("24-hour day, 2025 (ATUS) vs 2030 (model, base scenario)")
    fig.tight_layout()
    fig.savefig(out / "day_2030.png", dpi=150)
    plt.close(fig)


def report(out, social, edu, student, hl, elec, wealth, stories):
    e = elec["base"]
    w = wealth.set_index("run")
    lines = [
        "# Phase 6: Civilization modules and a day in 2030", "",
        "Base scenario unless stated. Tags: [data] observed, [model] simulation output, [assumption] stated "
        "assumption, [illustrative] fictional framing. Sources and classes: `data/catalog/civilization_parameters.yaml`.", "",
        "## Social adaptation: who uses AI", "",
        "[data] Pew: adults who use AI chatbots, 2024 → 2026: 18–29 55→66%, 30–49 41→61%, 50–64 25→42%, 65+ 12→23%. "
        "[model] Two-point logistic per age group, ceiling 85–98% [assumption]:", "",
        social.round(0).to_markdown(), "",
        "[data] Home broadband ranges from 54% (income under $30k) to 94% (over $100k); used as an access multiplier "
        "on AI use [assumption].", "",
        "## Education: which credentials hold up", "",
        "[model] Jobs by typical entry education (BLS), 2025→end-2030, % change:", "",
        edu.round(1).to_markdown(index=False), "",
        f"[data] Teens using ChatGPT for schoolwork: 13% (2023), 26% (2024). [model] 2030: {np.median(student):.0%} "
        f"(80%: {np.quantile(student, 0.1):.0%}–{np.quantile(student, 0.9):.0%}).", "",
        "## Health care", "",
        f"- [data] Health spending 18.0% of GDP (2024); [data] 65+ share 18.9% (2025) → about 20% (2030).",
        f"- [model] Aging alone raises care demand per person by {hl['aging_demand_growth_pct']:.1f}% by 2030 "
        f"(range {hl['aging_demand_growth_range'][0]:.1f}–{hl['aging_demand_growth_range'][1]:.1f}%).",
        f"- [model] Health workforce ({hl['health_workers_2025_m']:.1f}M): BLS projects {hl['health_staff_growth_no_ai_pct']:+.1f}% "
        f"by 2030; AI and robots add the equivalent of {hl['health_ai_hours_saved_pct']:.1f}% more hours. Capacity gap vs "
        f"aging demand: {hl['capacity_gap_no_ai_pct']:+.1f} points without AI, {hl['capacity_gap_with_ai_pct']:+.1f} with AI "
        "(negative = capacity grows faster than demand).",
        f"- [model] Health prices {hl['health_price_change_pct']:+.1f}%: spending share 2030 {hl['no_ai_spending_share_2030']:.1f}% "
        f"of GDP without AI (CMS path) vs {hl['ai_spending_share_2030']:.1f}% with AI for the same care.", "",
        "## Resources: electricity", "",
        "| Scenario | Data-center share of US power 2030 | Added demand vs 2023 | Price pressure (80%) | Lower-income budget | Higher-income budget |",
        "|---|---|---|---|---|---|",
        *[f"| {s} | {v['data_center_share_2030_pct']:.1f}% | +{v['added_demand_pct']:.1f}% | +{v['price_change_pct']:.1f}% "
          f"({v['price_change_range'][0]:.1f}–{v['price_change_range'][1]:.1f}) | {v['budget_hit_low_income_pct']:.2f}% | "
          f"{v['budget_hit_high_income_pct']:.2f}% |" for s, v in elec.items()], "",
        "[data] LBNL: 4.4% (2023); 11.8% (9.5–15.3%) by 2030. Price response and budget shares are assumptions.", "",
        "## Wealth distribution (Phase 4 economy, 2030)", "",
        w.round(3).to_markdown(), "",
        f"[model] Without new policy the top fifth's share of wealth is {w.loc['status_quo', 'wealth_top_fifth_share']:.1%} "
        f"vs {w.loc['no_ai', 'wealth_top_fifth_share']:.1%} without AI. Inequality here is between pay fifths only.", "",
        "## A day in 2030", "",
        "![Day](day_2030.png)", "",
        *stories, "",
        "## Limits", "",
        "- Time use comes from ATUS age averages (all days, workers and non-workers mixed); workdays are rebuilt by "
        "rescaling. No commute, weekday/weekend or parent detail.",
        "- Home time savings from AI, the electricity price response and budget shares are assumptions (ranges given).",
        "- Profiles are fictional composites; their odds come from their occupation's average, not from individual traits.",
        "- Retirees and students are outside the labor and stock-flow models; only price and access channels apply.",
        f"- Electricity uses one scenario mapping (slow = low end of LBNL range, fast = high end).",
    ]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
