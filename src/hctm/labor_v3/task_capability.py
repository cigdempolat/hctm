"""Phase 8.5 / 8.6: versioned task-capability framework with task-specific feasibility.

Each task (O*NET task statement) carries traceable attributes; each stage is a separate function:
  technical exposure   Eloundou et al. label E0/E1/E2 (GPT-4 rater) [L]
  physical             keyword rule on non-exposed tasks (Phase 3) [X]
  domain complexity    O*NET Job Zone of the occupation (1-5) [O]
  reliability need     O*NET Work Context "Consequence of Error" (1-5, occupation mean) [O]
  regulatory friction  licensed/regulated occupation proxy: SOC 29-1 practitioners, 23-1 lawyers/judges, 25-2
                       K-12 teachers, 33 protective service, 53-2 air transportation, or Work Context "Health and
                       Safety of Other Workers" >= 4 [X proxy]
  human contact        Work Context face-to-face / dealing with the public (reported, not used as a gate) [O]
Stages at time t:
  feasibility   P(reliable horizon(t) >= required horizon of the task)
                reliable horizon = h50(t) x ratio(p_req), ratio(p) = R80 ^ (logit p / logit 0.8), R80 = median
                h80/h50 across METR-measured models [E, Phase 2]; p_req = logistic(a + b (CoE - 1)) [X];
                required horizon ~ LogNormal(log m_JZ, sigma_task), m_JZ by job zone [X]
  cost / integration gate   assumed non-binding for exposed knowledge tasks (two cost points only) -> unvalidated
  supervision    time saved = s x (1 - review_share) on feasible exposed tasks [X, review share 0.2 from Phase 2]
  regulation     adoption clock shifted later by a delay for regulated occupations [X]
  adoption, productivity, displacement: as in Phase 3, applied to the task-level saving.
Versioning: the table is written to data/catalog/task_capability/<version>.csv with a CHANGELOG row; updates go
through `apply_evidence`, which refuses changes without a source and date.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

REGULATED_PREFIX = ("29-1", "23-1", "25-2", "33-", "53-2")
JZ_MEDIAN_MIN = {1: 10.0, 2: 20.0, 3: 45.0, 4: 90.0, 5: 180.0}       # [X] median task length by job zone
SIGMA_TASK = 1.0                                                     # [X] log-sd of task length within zone
P_REQ_A, P_REQ_B = 0.5, 1.0                                          # [X] p_req = logistic(a + b (CoE - 1))
REVIEW_SHARE = 0.2                                                   # [X] Phase 2 supervision assumption


def build_table(tasks: pd.DataFrame, job_zones: pd.DataFrame, work_context: pd.DataFrame,
                bls_exposure: pd.DataFrame | None, version: str) -> pd.DataFrame:
    t = tasks[["task_id", "onet_soc", "soc", "Task", "exposure", "physical", "weight"]].copy()
    jz = job_zones.rename(columns={"O*NET-SOC Code": "onet_soc", "Job Zone": "job_zone"})[["onet_soc", "job_zone"]]
    wc = work_context.rename(columns={"O*NET-SOC Code": "onet_soc"})
    t = t.merge(jz, on="onet_soc", how="left").merge(wc, on="onet_soc", how="left")
    # fall back to the SOC-6 mean when the detailed O*NET code has no rating
    for c in ["job_zone", "consequence_of_error", "safety_of_others", "face_to_face", "deal_with_public",
              "outdoors", "walking", "use_hands"]:
        if c in t:
            t[c] = t[c].fillna(t.groupby("soc")[c].transform("mean"))
    t["job_zone_imputed"] = t["job_zone"].isna()
    t["job_zone"] = t["job_zone"].fillna(3).round().clip(1, 5).astype(int)
    t["consequence_of_error"] = t["consequence_of_error"].fillna(3.0)
    t["regulated"] = t["soc"].str.startswith(REGULATED_PREFIX) | (t["safety_of_others"].fillna(0) >= 4)
    if bls_exposure is not None:
        t = t.merge(bls_exposure[["soc", "bls_ai_exposure"]], on="soc", how="left")
    t["version"] = version
    t["evidence"] = "eloundou2023;onet31.0_job_zones;onet31.0_work_context;bls_ai_exposure_2025"
    return t


def save_version(table: pd.DataFrame, folder: Path, version: str, note: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / f"{version}.csv.gz"
    table.to_csv(p, index=False)
    log = folder / "CHANGELOG.csv"
    row = pd.DataFrame([{"version": version, "date": dt.date.today().isoformat(), "rows": len(table), "note": note}])
    row.to_csv(log, mode="a", header=not log.exists(), index=False)
    return p


def apply_evidence(table: pd.DataFrame, task_ids, field: str, value, source: str, date: str, new_version: str) -> pd.DataFrame:
    """Change one field for some tasks, only with a traceable source; returns a new version of the table."""
    if not source or not date:
        raise ValueError("an update needs a source and a date")
    t = table.copy()
    m = t["task_id"].isin(list(task_ids))
    t.loc[m, field] = value
    t.loc[m, "evidence"] = t.loc[m, "evidence"] + f";{source}@{date}"
    t["version"] = new_version
    return t


def p_required(coe: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-(P_REQ_A + P_REQ_B * (np.asarray(coe, float) - 1))))


def reliability_ratio(p: np.ndarray, r80: float) -> np.ndarray:
    """h_p / h50 implied by a logistic success curve: R80 ^ (logit p / logit 0.8)."""
    lg = np.log(p / (1 - p))
    return r80 ** (lg / np.log(4.0))


def feasibility(table: pd.DataFrame, log_h50_min: np.ndarray, r80: float) -> np.ndarray:
    """(n_tasks, T): P(reliable horizon >= required task horizon), given one capability path log h50(t) in minutes."""
    mu_r = np.log(table["job_zone"].map(JZ_MEDIAN_MIN).to_numpy())
    ratio = reliability_ratio(p_required(table["consequence_of_error"].to_numpy()), r80)
    eff = log_h50_min[None, :] + np.log(ratio)[:, None]
    return norm.cdf((eff - mu_r[:, None]) / SIGMA_TASK)


def capability_path(fc: pd.DataFrame, years: np.ndarray, u: float) -> np.ndarray:
    """log h50 (minutes) at the end of each year for quantile u of the Phase 2 ensemble (log-normal through
    p10/median/p90; comonotone across years). Years before the first forecast use the first value."""
    t = fc["t"].to_numpy()
    med = np.log(fc["median_hours"].to_numpy() * 60)
    sd = (np.log(fc["p90_hours"].to_numpy()) - np.log(fc["p10_hours"].to_numpy())) / (2 * 1.2816)
    z = norm.ppf(np.clip(u, 1e-4, 1 - 1e-4))
    path = med + sd * z
    return np.interp(years + 11 / 12, t, path)


def occupation_saving(table: pd.DataFrame, feas: np.ndarray, adopt: np.ndarray, s_ai: float, years: np.ndarray,
                      reg_delay: float, socs: pd.Index) -> pd.DataFrame:
    """(T x occupations) share of task time saved by AI. adopt: adoption level by year (aggregate curve); regulated
    occupations use the curve shifted later by reg_delay years. Weights: task time shares within occupation."""
    w = table["weight"] / table.groupby("soc")["weight"].transform("sum")
    exposed = table["exposure"].isin(["E1", "E2"]).to_numpy()
    shifted = np.interp(years - reg_delay, years, adopt, left=0.0)
    a = np.where(table["regulated"].to_numpy()[:, None], shifted[None, :], adopt[None, :])
    contrib = (w.to_numpy() * exposed)[:, None] * feas * a * s_ai * (1 - REVIEW_SHARE)
    df = pd.DataFrame(contrib, columns=years)
    df["soc"] = table["soc"].to_numpy()
    return df.groupby("soc").sum().reindex(socs).fillna(0.0).T
