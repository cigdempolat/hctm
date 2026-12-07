"""Phase 9: Emerging Occupation Prediction Engine (text side).

Pipeline (all deterministic given the inputs):
  load_corpus        O*NET task statements (dated) + emerging tasks (dated, New/Revision)
  Embedder           TF-IDF (word 1-2 grams) + truncated SVD (latent semantic analysis); cosine geometry.
                     Interface: fit(texts) -> self, transform(texts) -> L2-normalized matrix. Other backends
                     (sentence-transformers) can be plugged in where model weights are available.
  dedupe             drop near-duplicates (cosine >= 0.9) keeping the earliest
  novelty            1 - max cosine to the existing task statements of all occupations (excluding the task's own
                     statement if it is a revision); "new work" vs "existing work in a new place"
  term_bursts        smoothed log ratio of term document frequency in recently dated vs older tasks
  cluster            agglomerative clustering (average linkage, cosine distance threshold)
  stability          mean best-match Jaccard of clusters under bootstrap resampling of tasks
Units: cosine similarity in [-1, 1]; novelty in [0, 2] (in practice [0, 1]); dates as decimal years.
"""
from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer, TfidfVectorizer

TECH_TERMS = r"\b(?:ai|artificial intelligence|machine learning|generative|chatbot|algorithm|automat\w*|robot\w*|drone\w*|" \
             r"uncrewed|autonomous|digital|software|data|cyber\w*|cloud|electric vehicle\w*|battery|batteries|solar|" \
             r"virtual|telehealth|telemedicine|online|app|apps|3d|sensors?|blockchain|crypto\w*)\b"


def _date(s: pd.Series) -> pd.Series:
    d = pd.to_datetime(s, format="%m/%Y", errors="coerce")
    return d.dt.year + (d.dt.month - 1) / 12


def load_corpus(onet_zip: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    z = zipfile.ZipFile(onet_zip)
    pick = lambda end: next(n for n in z.namelist() if n.endswith(end))  # noqa: E731
    ts = pd.read_csv(z.open(pick("task_statements.csv")))
    ts = ts.rename(columns={"O*NET-SOC Code": "onet_soc", "Task ID": "task_id", "Task": "text", "Task Type": "task_type"})
    ts["t"] = _date(ts["Date"])
    ts["soc"] = ts["onet_soc"].str[:7]
    em = pd.read_csv(z.open(pick("emerging_tasks.csv")))
    em = em.rename(columns={"O*NET-SOC Code": "onet_soc", "Task": "text", "Category": "category",
                            "Original Task ID": "original_task_id", "Domain Source": "source"})
    em["t"] = _date(em["Date"])
    em["soc"] = em["onet_soc"].str[:7]
    em["em_id"] = np.arange(len(em))
    return ts[["task_id", "onet_soc", "soc", "Title", "text", "task_type", "t"]], \
        em[["em_id", "onet_soc", "soc", "Title", "text", "category", "original_task_id", "t", "source"]]


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", str(text).lower()).strip()


@dataclass
class Embedder:
    dim: int = 200
    seed: int = 0

    def fit(self, texts) -> "Embedder":
        self.tfidf = TfidfVectorizer(ngram_range=(1, 2), min_df=2, stop_words="english", sublinear_tf=True)
        X = self.tfidf.fit_transform([normalize(t) for t in texts])
        self.svd = TruncatedSVD(n_components=min(self.dim, X.shape[1] - 1), random_state=self.seed).fit(X)
        return self

    def transform(self, texts) -> np.ndarray:
        Z = self.svd.transform(self.tfidf.transform([normalize(t) for t in texts]))
        return Z / np.maximum(np.linalg.norm(Z, axis=1, keepdims=True), 1e-12)


def dedupe(df: pd.DataFrame, Z: np.ndarray, thr: float = 0.9) -> np.ndarray:
    """Boolean keep-mask: drop an item if an earlier (by date, then position) item has cosine >= thr."""
    order = np.lexsort((np.arange(len(df)), df["t"].fillna(9999).to_numpy()))
    keep = np.ones(len(df), bool)
    S = Z @ Z.T
    seen = []
    for i in order:
        if seen and S[i, seen].max() >= thr:
            keep[i] = False
        else:
            seen.append(i)
    return keep


def novelty(em: pd.DataFrame, Zem: np.ndarray, ts: pd.DataFrame, Zts: np.ndarray) -> pd.DataFrame:
    """Nearest existing task statement (any occupation) and novelty = 1 - cosine. For revisions, the task's own
    original statement is excluded so a reworded task is compared with everything else."""
    S = Zem @ Zts.T
    own = em["original_task_id"].to_numpy()
    ids = ts["task_id"].to_numpy()
    for i, o in enumerate(own):
        if pd.notna(o):
            S[i, ids == int(o)] = -1
    j = S.argmax(axis=1)
    out = pd.DataFrame({"em_id": em["em_id"].to_numpy(), "nearest_task_id": ids[j], "nearest_soc": ts["soc"].to_numpy()[j],
                        "nearest_title": ts["Title"].to_numpy()[j], "nearest_text": ts["text"].to_numpy()[j],
                        "max_cos": S[np.arange(len(j)), j]})
    out["novelty"] = 1 - out["max_cos"]
    out["same_occupation_nearest"] = out["nearest_soc"].to_numpy() == em["soc"].to_numpy()
    return out


def term_bursts(recent: list[str], older: list[str], min_recent: int = 3, alpha: float = 1.0) -> pd.DataFrame:
    """Terms (1-2 grams) over-represented in recent texts. score = log((r + a)/(R + a V)) - log((o + a)/(O + a V))."""
    cv = CountVectorizer(ngram_range=(1, 2), stop_words=list(ENGLISH_STOP_WORDS), binary=True, min_df=1)
    X = cv.fit_transform([normalize(t) for t in recent + older])
    r = np.asarray(X[: len(recent)].sum(axis=0)).ravel()
    o = np.asarray(X[len(recent):].sum(axis=0)).ravel()
    V = len(r)
    R, O = len(recent), len(older)
    score = np.log((r + alpha) / (R + alpha * 2)) - np.log((o + alpha) / (O + alpha * 2))
    t = pd.DataFrame({"term": cv.get_feature_names_out(), "recent_docs": r, "older_docs": o, "burst": score})
    t["tech_term"] = t["term"].str.contains(TECH_TERMS, regex=True)
    return t[t["recent_docs"] >= min_recent].sort_values("burst", ascending=False).reset_index(drop=True)


def cluster(Z: np.ndarray, threshold: float = 0.6) -> np.ndarray:
    if len(Z) < 2:
        return np.zeros(len(Z), int)
    return AgglomerativeClustering(n_clusters=None, metric="cosine", linkage="average",
                                   distance_threshold=threshold).fit_predict(Z)


def stability(Z: np.ndarray, labels: np.ndarray, threshold: float, n_boot: int = 30, seed: int = 0) -> pd.Series:
    """Per-cluster mean best-match Jaccard under bootstrap resampling (1 = perfectly stable)."""
    rng = np.random.default_rng(seed)
    clusters = {c: set(np.where(labels == c)[0]) for c in np.unique(labels)}
    scores = {c: [] for c in clusters}
    for _ in range(n_boot):
        idx = np.unique(rng.integers(0, len(Z), len(Z)))
        lb = cluster(Z[idx], threshold)
        boot = [set(idx[lb == k]) for k in np.unique(lb)]
        for c, members in clusters.items():
            m = members & set(idx)
            if not m:
                continue
            scores[c].append(max(len(m & b) / len(m | b) for b in boot))
    return pd.Series({c: float(np.mean(v)) if v else np.nan for c, v in scores.items()})


def top_terms(texts: list[str], k: int = 5) -> str:
    cv = CountVectorizer(stop_words=list(ENGLISH_STOP_WORDS) + ["use", "using", "including", "related", "work", "ensure"],
                         ngram_range=(1, 2))
    try:
        X = cv.fit_transform([normalize(t) for t in texts])
    except ValueError:
        return ""
    s = np.asarray(X.sum(axis=0)).ravel()
    terms = cv.get_feature_names_out()
    order = np.argsort(-s)
    out = []
    for i in order:
        if len(out) >= k:
            break
        if not any(terms[i] in o or o in terms[i] for o in out):
            out.append(terms[i])
    return ", ".join(out)
