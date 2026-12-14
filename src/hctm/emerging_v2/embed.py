"""Pluggable text embedder. 'sbert' = sentence-transformers model (preferred; needs the model files, which this
environment cannot download from huggingface.co yet); 'lsa' = TF-IDF (words, 1-2 grams) + truncated SVD, fitted on
the corpus passed to fit() (fallback, documented as such in every output)."""
from __future__ import annotations

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize


class Embedder:
    _sbert_failed = False
    _cache: dict = {}      # model -> {text: vector}; the backtest re-encodes the same definitions per fold
    def __init__(self, kind: str = "auto", dim: int = 200, model: str = "sentence-transformers/all-MiniLM-L6-v2", seed: int = 0):
        self.kind, self.dim, self.model_name, self.seed = kind, dim, model, seed
        self._m = None
        if kind == "auto" and Embedder._sbert_failed:
            kind = self.kind = "lsa"
        from pathlib import Path
        local = Path("data/raw/manual/all-MiniLM-L6-v2")      # user-supplied copy (huggingface.co is blocked in the workspace)
        if local.exists() and model.endswith("all-MiniLM-L6-v2"):
            model = self.model_name = str(local)
        if kind in ("auto", "sbert"):
            try:
                from sentence_transformers import SentenceTransformer
                self._m = SentenceTransformer(model, device="cpu")
                self.kind = "sbert"
            except Exception:
                if kind == "sbert":
                    raise
                Embedder._sbert_failed = True
                self.kind = "lsa"

    def fit(self, texts: list[str]) -> "Embedder":
        if self.kind == "lsa":
            self.tf = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_df=0.5, sublinear_tf=True, stop_words="english")
            X = self.tf.fit_transform(texts)
            self.svd = TruncatedSVD(min(self.dim, X.shape[1] - 1), random_state=self.seed).fit(X)
        return self

    def encode(self, texts: list[str]) -> np.ndarray:
        if self.kind == "sbert":
            texts = list(texts)
            cache = Embedder._cache.setdefault(self.model_name, {})
            todo = list(dict.fromkeys(t for t in texts if t not in cache))
            if todo:
                order = np.argsort([len(t) for t in todo])      # length-sorted batches: far less padding on CPU
                todo = [todo[i] for i in order]
                M = self._m.encode(todo, batch_size=128, normalize_embeddings=True, show_progress_bar=False)
                cache.update(zip(todo, M))
            return np.vstack([cache[t] for t in texts])
        return normalize(self.svd.transform(self.tf.transform(texts)))

    @property
    def name(self) -> str:
        return f"sbert:{self.model_name.split(chr(47))[-1]}" if self.kind == "sbert" else f"lsa:tfidf12+svd{self.dim}"


def max_sim(A: np.ndarray, B: np.ndarray, chunk: int = 2000) -> tuple[np.ndarray, np.ndarray]:
    """For each row of A: max cosine similarity to rows of B and its argmax (both inputs L2-normalised)."""
    best, arg = np.full(len(A), -1.0), np.zeros(len(A), int)
    for i in range(0, len(A), chunk):
        S = A[i:i + chunk] @ B.T
        arg[i:i + chunk] = S.argmax(1)
        best[i:i + chunk] = S.max(1)
    return best, arg
