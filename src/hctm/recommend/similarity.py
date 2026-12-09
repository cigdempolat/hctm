"""Occupation similarity, reusing Nesta's Mapping Career Causeways design (MIT): a combined similarity
    W = 0.25 skills + 0.25 knowledge + 0.25 work activities + 0.25 work context
built here from O*NET 31.0 importance vectors (Nesta used ESCO essential/optional skills for the first two parts;
HCTM uses O*NET skills and knowledge because the engine is SOC-based). Each part is the cosine similarity of
the occupations' standardized importance vectors, rescaled to [0, 1].
Transition filters follow Nesta: viable = similarity above a threshold and job-zone difference <= 1; desirable =
viable and median wage ratio >= 0.75. Nesta's absolute thresholds (0.30 / 0.40) belong to their similarity
scale, so HCTM sets them at the same *percentiles* of its own pairwise distribution (X) and validates the result
against observed occupational mobility (del Rio-Chanona et al. network, CPS transitions)."""
from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

PARTS = {"skills": 0.25, "knowledge": 0.25, "activities": 0.25, "context": 0.25}


def _im(z: zipfile.ZipFile, name: str, scale: str = "IM") -> pd.DataFrame:
    d = pd.read_csv(z.open(f"db_31_0_csv/{name}"), usecols=["O*NET-SOC Code", "Element ID", "Scale ID", "Data Value"])
    d = d[d["Scale ID"] == scale]
    d["soc"] = d["O*NET-SOC Code"].str[:7]
    return d.groupby(["soc", "Element ID"])["Data Value"].mean().unstack()


def features(manual: Path) -> dict[str, pd.DataFrame]:
    z = zipfile.ZipFile(manual / "db_31_0_csv.zip")
    sk = pd.concat([_im(z, "essential_skills.csv"), _im(z, "transferable_skills.csv")], axis=1)
    return {"skills": sk, "knowledge": _im(z, "knowledge.csv"), "activities": _im(z, "work_activities.csv"),
            "context": _im(z, "work_context.csv", "CX")}


def job_zones(manual: Path) -> pd.Series:
    z = zipfile.ZipFile(manual / "db_31_0_csv.zip")
    d = pd.read_csv(z.open("db_31_0_csv/job_zones.csv"))
    d["soc"] = d["O*NET-SOC Code"].str[:7]
    return d.groupby("soc")["Job Zone"].mean().round()


def cosine(X: pd.DataFrame) -> pd.DataFrame:
    Z = (X - X.mean()) / X.std().replace(0, 1)
    Z = Z.fillna(0).to_numpy()
    Z = Z / np.maximum(np.linalg.norm(Z, axis=1, keepdims=True), 1e-12)
    return pd.DataFrame((Z @ Z.T + 1) / 2, index=X.index, columns=X.index)


def combined(feats: dict[str, pd.DataFrame], socs) -> pd.DataFrame:
    socs = pd.Index(socs)
    for f in feats.values():
        socs = socs.intersection(f.index)
    W = sum(w * cosine(feats[k].loc[socs]) for k, w in PARTS.items())
    return W


def thresholds(W: pd.DataFrame, viable_pct: float = 0.90, high_pct: float = 0.95) -> tuple[float, float]:
    v = W.to_numpy()[~np.eye(len(W), dtype=bool)]
    return float(np.quantile(v, viable_pct)), float(np.quantile(v, high_pct))
