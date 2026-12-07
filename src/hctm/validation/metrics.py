"""Forecast scoring rules used in all validation (Phase 2 / 7).

All functions take arrays of equal length; NaN entries are skipped.
"""
from __future__ import annotations

import numpy as np


def mae(pred, actual) -> float:
    e = np.abs(np.asarray(pred, float) - np.asarray(actual, float))
    return float(np.nanmean(e))


def mase(pred, actual, naive_pred) -> float:
    """MAE scaled by the MAE of a naive forecast on the same targets (<1 beats naive)."""
    return mae(pred, actual) / mae(naive_pred, actual)


def crps_sample(samples, actual: float) -> float:
    """Continuous ranked probability score from forecast samples (lower is better; same units as the target).
    CRPS = E|X - y| - 0.5 E|X - X'|"""
    x = np.sort(np.asarray(samples, float))
    x = x[np.isfinite(x)]
    if len(x) == 0 or not np.isfinite(actual):
        return np.nan
    n = len(x)
    term1 = np.mean(np.abs(x - actual))
    # E|X - X'| for sorted samples: 2/n^2 * sum_i (2i - n - 1) x_i
    term2 = 2.0 * np.sum((2 * np.arange(1, n + 1) - n - 1) * x) / (n * n)
    return float(term1 - 0.5 * term2)


def coverage(lo, hi, actual) -> float:
    lo, hi, a = (np.asarray(v, float) for v in (lo, hi, actual))
    ok = np.isfinite(a)
    return float(np.mean((a[ok] >= lo[ok]) & (a[ok] <= hi[ok])))


def brier(prob, outcome) -> float:
    p, o = np.asarray(prob, float), np.asarray(outcome, float)
    return float(np.nanmean((p - o) ** 2))


def pit(samples, actual: float) -> float:
    """Probability integral transform: share of forecast samples below the outcome (uniform if calibrated)."""
    x = np.asarray(samples, float)
    return float(np.mean(x < actual))
