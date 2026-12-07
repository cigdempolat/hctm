"""Task-level AI exposure, rolled up to occupations.

Data: Eloundou, Manning, Mishkin and Rock (2023), "GPTs are GPTs" — every O*NET task labeled
  exposure   E0 = no exposure, E1 = an LLM alone cuts task time by half or more,
             E2 = exposed only with extra tools/agents built on the LLM
  automation T0..T4 = how much of the task could run without a human (0, 25, 50, 75, 100%)
and BLS OEWS May 2021 employment and wages.

Over time a task saves hours when it is
  feasible  (E1 now; E2 once AI agents handle long tasks — timed from Step 3's intelligence clock)
  adopted   (organizations actually reorganize around it — a diffusion curve calibrated to the
             measured share of US work hours saved by gen AI)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

EXPOSURE_COL = "gpt4_exposure"


def load_tasks(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path, sep="\t", index_col=0)
    d = d.rename(columns={"O*NET-SOC Code": "onet_soc", "Task ID": "task_id", "Task": "task",
                          "Task Type": "task_type", "Title": "title"})
    d["soc"] = d["onet_soc"].str[:7]
    d["weight"] = np.where(d["task_type"].eq("Core"), 2.0, 1.0)
    d["exposure"] = d[EXPOSURE_COL]
    d["auto_degree"] = d["automation"].astype(float)
    return d[["onet_soc", "soc", "title", "task_id", "task", "task_type", "weight", "exposure", "auto_degree"]]


def load_oews(path: Path) -> pd.DataFrame:
    b = pd.read_csv(path, thousands=",", encoding="utf-8-sig", dtype={"OCC_CODE": str})
    b = b[b["O_GROUP"].eq("detailed")].copy()
    for c in ("TOT_EMP", "A_MEDIAN", "A_MEAN"):
        b[c] = pd.to_numeric(b[c].astype(str).str.replace(",", "", regex=False), errors="coerce")
    b = b.rename(columns={"OCC_CODE": "soc", "OCC_TITLE": "occupation", "TOT_EMP": "employment",
                          "A_MEDIAN": "median_wage", "A_MEAN": "mean_wage"})
    b["major_group"] = b["soc"].str[:2]
    return b[["soc", "occupation", "major_group", "employment", "median_wage", "mean_wage"]]


def task_saving(tasks: pd.DataFrame, intensity: float = 0.0) -> np.ndarray:
    """Share of a task's time saved once AI is fully applied to it.
    Exposed tasks save at least 50% (the E1 definition); `intensity` in [0,1] moves the saving
    up toward the task's automation degree (an agent doing most of it)."""
    exposed = tasks["exposure"].isin(["E1", "E2"]).to_numpy()
    upper = np.maximum(0.5, tasks["auto_degree"].to_numpy())
    return np.where(exposed, 0.5 + intensity * (upper - 0.5), 0.0)


def occupation_exposure(tasks: pd.DataFrame, oews: pd.DataFrame) -> pd.DataFrame:
    """Static exposure profile per occupation (weights: core tasks count double)."""
    t = tasks.copy()
    t["e1"] = t["exposure"].eq("E1") * t["weight"]
    t["e2"] = t["exposure"].eq("E2") * t["weight"]
    t["auto_w"] = t["auto_degree"] * t["weight"]
    g = t.groupby("soc").agg(w=("weight", "sum"), e1=("e1", "sum"), e2=("e2", "sum"),
                             auto=("auto_w", "sum"), n_tasks=("task_id", "count"), onet_title=("title", "first"))
    g["share_e1"] = g["e1"] / g["w"]
    g["share_e2"] = g["e2"] / g["w"]
    g["share_exposed"] = g["share_e1"] + g["share_e2"]
    g["auto_degree"] = g["auto"] / g["w"]
    out = oews.merge(g[["onet_title", "n_tasks", "share_e1", "share_e2", "share_exposed", "auto_degree"]],
                     left_on="soc", right_index=True, how="inner")
    return out.dropna(subset=["employment"]).reset_index(drop=True)


def occupation_savings_components(tasks: pd.DataFrame, soc_order: list[str], intensity: float) -> tuple[np.ndarray, np.ndarray]:
    """Per occupation: potential hours-saved share from E1 tasks and from E2 tasks."""
    t = tasks[tasks["soc"].isin(soc_order)].copy()
    t["s"] = task_saving(t, intensity) * t["weight"]
    w = t.groupby("soc")["weight"].sum()
    s1 = t[t["exposure"].eq("E1")].groupby("soc")["s"].sum().reindex(soc_order).fillna(0) / w.reindex(soc_order)
    s2 = t[t["exposure"].eq("E2")].groupby("soc")["s"].sum().reindex(soc_order).fillna(0) / w.reindex(soc_order)
    return s1.to_numpy(), s2.to_numpy()


def logistic(t, center, width):
    return 1.0 / (1.0 + np.exp(-(np.asarray(t, float) - center) / width))


def adoption_curve(t, t50, diffusion_years):
    """Logistic diffusion with 10%->90% taking `diffusion_years`."""
    r = np.log(81) / diffusion_years
    return 1.0 / (1.0 + np.exp(-r * (np.asarray(t, float) - t50)))


def calibrate_t50(target_saving: float, t_obs: float, agg_potential: float, diffusion_years: float) -> float:
    """Pick the adoption midpoint so that economy-wide realized saving at t_obs equals the measured value.
    agg_potential = employment-weighted saving if every feasible task were fully adopted at t_obs."""
    p = np.clip(target_saving / agg_potential, 1e-4, 0.9999)
    r = np.log(81) / diffusion_years
    return float(t_obs + np.log(1 / p - 1) / r)
