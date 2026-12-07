"""Phase 6 civilization modules. Each is a small, documented function calibrated to observed data in
data/catalog/civilization_parameters.yaml and driven by Phase 3 (labor) and Phase 4 (economy) outputs.

  social_adaptation  AI chatbot use by age and access (Pew 2024/2026), two-point logistic per age group
  time_use           24-hour allocation by age (ATUS 2025) and how AI, job loss and policy change it
  education          job prospects by typical entry education (BLS EP x Phase 3), student AI use
  health             aging demand (Census), spending share (CMS), AI price and capacity effects (Phase 3)
  resources          data-center electricity share (LBNL) -> household electricity price pressure
  wealth             income and wealth concentration across pay fifths (Phase 4 stock-flow model)
Units: hours per day, percent, shares in [0, 1].
"""
from __future__ import annotations

import numpy as np
import pandas as pd

ACTS = ["personal_care", "eating", "household", "purchasing", "care_household", "care_nonhousehold", "work",
        "education", "civic", "leisure", "phone_mail", "other"]


# ------------------------------------------------------------------ social adaptation
def two_point_logistic(t1: float, y1: float, t2: float, y2: float, ceiling: float) -> tuple[float, float]:
    """Logistic y = c / (1 + exp(-r (t - t50))) through two points: returns (r, t50). y in [0, 1]."""
    l1, l2 = np.log(y1 / (ceiling - y1)), np.log(y2 / (ceiling - y2))
    r = (l2 - l1) / (t2 - t1)
    return float(r), float(t1 - l1 / r)


def logistic(t, ceiling, r, t50):
    return ceiling / (1 + np.exp(-r * (np.asarray(t, float) - t50)))


def ai_use_by_age(cat: dict, year: float, ceilings: np.ndarray) -> pd.DataFrame:
    """Share of adults using AI chatbots in `year`, per age group, for each ceiling draw. Observed points are
    survey dates in Feb of each year (t = year + 0.1)."""
    d = cat["ai_chatbot_use_by_age"]
    y0, y1 = d["years"]
    rows = {}
    for g in ("18-29", "30-49", "50-64", "65+"):
        a, b = d[g][0] / 100, d[g][1] / 100
        vals = []
        for c in ceilings:
            r, t50 = two_point_logistic(y0 + 0.1, a, y1 + 0.1, b, c)
            vals.append(logistic(year, c, r, t50))
        rows[g] = np.array(vals)
    return pd.DataFrame(rows)


def access_multiplier(cat: dict, income_band: str) -> float:
    """Relative AI use for an income band, proxied by home-broadband access relative to all adults [X]."""
    b = cat["home_broadband_by_income_2025"]
    return b[income_band] / b["all"]


# ------------------------------------------------------------------ time use
def age_group(age: int) -> str:
    for lo, hi, g in ((15, 19, "15-19"), (20, 24, "20-24"), (25, 34, "25-34"), (35, 44, "35-44"), (45, 54, "45-54"),
                      (55, 64, "55-64"), (65, 74, "65-74")):
        if lo <= age <= hi:
            return g
    return "75+"


def baseline_day(cat: dict, age: int) -> pd.Series:
    return pd.Series(cat["time_use_2025"]["by_age"][age_group(age)], index=ACTS, dtype=float)


def workday(base: pd.Series, work_hours: float) -> pd.Series:
    """A working day: work set to `work_hours`; personal care kept; all other activities rescaled so the day is 24 h.
    (ATUS age averages mix workdays and other days; this keeps their relative mix.) [X]"""
    d = base.copy()
    other = [a for a in ACTS if a not in ("personal_care", "work")]
    free = 24 - d["personal_care"] - work_hours
    d[other] = d[other] / d[other].sum() * free
    d["work"] = work_hours
    return d


def apply_ai_at_home(day: pd.Series, savings: dict) -> pd.Series:
    """Time saved on home tasks by an AI user moves to leisure (savings: activity -> share saved) [X]."""
    d = day.copy()
    for act, s in savings.items():
        cut = d[act] * s
        d[act] -= cut
        d["leisure"] += cut
    return d


def displaced_day(day: pd.Series, search_hours: float) -> pd.Series:
    """Former work hours: `search_hours` to job search and training (education), the rest spread over non-work,
    non-personal-care activities in proportion to the person's own day [X]."""
    d = day.copy()
    w = d["work"]
    d["work"] = 0.0
    d["education"] += min(search_hours, w)
    rest = w - min(search_hours, w)
    other = [a for a in ACTS if a not in ("personal_care", "work")]
    d[other] += rest * d[other] / d[other].sum()
    return d


def split_sleep(day: pd.Series, sleep_share: float) -> pd.Series:
    d = day.copy()
    d["sleep"] = d["personal_care"] * sleep_share
    d["personal_care"] = d["personal_care"] - d["sleep"]
    return d


# ------------------------------------------------------------------ education
def jobs_by_education(occ: pd.DataFrame, ep: pd.DataFrame) -> pd.DataFrame:
    """Employment-weighted 2025-30 job prospects by typical entry education (Phase 3 base, end-2030)."""
    e = ep[ep["type"] == "Line item"][["soc", "education"]]
    d = occ.merge(e, on="soc", how="inner")
    order = ["No formal educational credential", "High school diploma or equivalent", "Some college, no degree",
             "Postsecondary nondegree award", "Associate's degree", "Bachelor's degree", "Master's degree",
             "Doctoral or professional degree"]

    def wavg(g, col):
        return np.average(g[col], weights=g["employment"])
    rows = []
    for lvl, g in d.groupby("education"):
        rows.append({"education": lvl, "workers_2025_m": g["employment"].sum() / 1e6,
                     "no_ai_growth_pct": wavg(g, "baseline_change_pct"), "ai_hours_saved_pct": wavg(g, "ai_hours_saved_pct"),
                     "robot_hours_saved_pct": wavg(g, "robot_hours_saved_pct"), "ai_effect_pct": wavg(g, "ai_effect_jobs_pct"),
                     "net_pct": wavg(g, "baseline_change_pct") + wavg(g, "ai_effect_jobs_pct")})
    t = pd.DataFrame(rows)
    t["order"] = t["education"].map({k: i for i, k in enumerate(order)})
    return t.sort_values("order").drop(columns="order").reset_index(drop=True)


def student_ai_use(cat: dict, year: float, ceilings: np.ndarray) -> np.ndarray:
    d = cat["teen_chatgpt_schoolwork"]
    (t1, t2), (a, b) = d["years"], d["values"]
    out = []
    for c in ceilings:
        r, t50 = two_point_logistic(t1 + 0.8, a / 100, t2 + 0.8, b / 100, c)   # surveys in Sep-Oct
        out.append(logistic(year, c, r, t50))
    return np.array(out)


# ------------------------------------------------------------------ health
def health(cat: dict, occ: pd.DataFrame, sector_dp_62: float, rng, n: int = 2000) -> dict:
    """Health demand, spending share and staffing in 2030.
    demand index (per person) = (1 - s65) + s65 x ratio,   ratio ~ U(spending_ratio_65_plus)
    no-AI spending share 2030 = linear path from 18.0% (2024) to the CMS 20.3% (2033) projection
    with AI (same care volume) = no-AI share x (1 + sector-62 price change from Phase 3)
    staffing: demand growth from aging vs BLS-projected growth of health occupations (SOC 29, 31) plus AI hours saved."""
    h = cat["health"]
    s25, s30 = h["share_65_plus_2025"]["value"] / 100, h["share_65_plus_2030"]["value"] / 100
    ratio = rng.uniform(*h["spending_ratio_65_plus"]["range"], n)
    aging = ((1 - s30) + s30 * ratio) / ((1 - s25) + s25 * ratio) - 1
    a, b = h["nhe_share_gdp_2024"]["value"], h["nhe_share_gdp_2033_projected"]["value"]
    share30 = a + (b - a) * (2030 - 2024) / (2033 - 2024)
    hc = occ[occ["soc"].str[:2].isin(["29", "31"])]
    w = hc["employment"]
    labor_growth = float(np.average(hc["baseline_change_pct"], weights=w))
    ai_saved = float(np.average(hc["ai_hours_saved_pct"] + hc["robot_hours_saved_pct"], weights=w))
    return {"aging_demand_growth_pct": float(np.median(aging) * 100),
            "aging_demand_growth_range": [float(np.quantile(aging, 0.1) * 100), float(np.quantile(aging, 0.9) * 100)],
            "no_ai_spending_share_2030": share30, "ai_spending_share_2030": share30 * (1 + sector_dp_62 / 100),
            "health_price_change_pct": sector_dp_62, "health_workers_2025_m": float(w.sum() / 1e6),
            "health_staff_growth_no_ai_pct": labor_growth, "health_ai_hours_saved_pct": ai_saved,
            "capacity_gap_no_ai_pct": float(np.median(aging) * 100 - labor_growth),
            "capacity_gap_with_ai_pct": float(np.median(aging) * 100 - labor_growth - ai_saved)}


# ------------------------------------------------------------------ resources
def electricity(cat: dict, scenario: str, rng, n: int = 2000) -> dict:
    """Extra US electricity demand from data centers, 2023 -> 2030, and household price pressure.
    With non-data-center demand N and data-center share s: D = s / (1 - s) N.  Added demand relative to 2023 total
    = (D30 - D23) / (N + D23), non-DC demand growing at g (X, 0-1%/yr). Price change = elasticity x added demand."""
    r = cat["resources"]
    s23 = r["data_center_share_us_electricity_2023"]["value"] / 100
    lo, hi = r["data_center_share_2030"]["range"]
    s30 = {"slow": lo, "base": r["data_center_share_2030"]["central"], "fast": hi}[scenario] / 100
    g = rng.uniform(0.0, 0.01, n)
    N30 = (1 + g) ** 7
    d23, d30 = s23 / (1 - s23), s30 / (1 - s30) * N30
    added = (d30 - d23) / (1 + d23)
    el = rng.uniform(*r["price_elasticity_to_demand_growth"]["range"], n)
    price = el * added
    shares = r["electricity_share_of_household_spending"]
    return {"data_center_share_2030_pct": s30 * 100, "added_demand_pct": float(np.median(added) * 100),
            "price_change_pct": float(np.median(price) * 100),
            "price_change_range": [float(np.quantile(price, 0.1) * 100), float(np.quantile(price, 0.9) * 100)],
            "budget_hit_low_income_pct": float(np.median(price) * shares["low_income"]),
            "budget_hit_high_income_pct": float(np.median(price) * shares["high_income"])}


# ------------------------------------------------------------------ wealth
def group_gini(x: np.ndarray) -> float:
    """Gini across equal-size groups (between-group inequality only)."""
    x = np.sort(np.asarray(x, float))
    n = len(x)
    return float((2 * np.arange(1, n + 1) - n - 1) @ x / (n * x.sum()))


def wealth_summary(runs: dict, t: int, equity_q: np.ndarray) -> pd.DataFrame:
    """runs: policy -> sfc output (first entry 'no_ai'). Income: real disposable income by pay fifth.
    Wealth: financial assets + market value of directly held equity (dividends x 25)."""
    rows = []
    for name, r in runs.items():
        yd = r["YDreal_q"][:, t, :].mean(axis=0)
        eq_val = (r["Div"][:, t] * 25.0 * (1 - r["phi"][:, t])).mean()
        w = r["FA_q"][:, t, :].mean(axis=0) + eq_val * equity_q
        rows.append({"run": name, "income_gini_5groups": group_gini(yd), "income_top_fifth_share": yd[-1] / yd.sum(),
                     "wealth_top_fifth_share": w[-1] / w.sum(), "wealth_bottom_two_fifths_share": w[:2].sum() / w.sum(),
                     "fund_owns_pct": float(r["phi"][:, t].mean() * 100)})
    return pd.DataFrame(rows)
