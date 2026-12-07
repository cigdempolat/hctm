"""Phase 8.10: copula sampling, structural switches."""
import numpy as np
import pytest
from scipy.stats import spearmanr

from hctm.sensitivity import structural as ST


def test_copula_marginals_uniform_and_correlated():
    names = list(ST.BOUNDS)
    U = ST.copula_uniforms(20000, names, ST.CORR, np.random.default_rng(0))
    assert np.allclose(U.mean(axis=0), 0.5, atol=0.01) and U.min() >= 0 and U.max() <= 1
    r = spearmanr(U[:, names.index("u_ww")], U[:, names.index("inv_growth")]).correlation
    assert r == pytest.approx(0.48, abs=0.03)          # Spearman of a Gaussian copula with rho 0.5
    assert abs(spearmanr(U[:, names.index("robot_D")], U[:, names.index("u_ww")]).correlation) < 0.03


def test_values_within_bounds():
    names = list(ST.BOUNDS)
    X = ST.to_values(np.random.default_rng(1).random((100, len(names))), names)
    for j, k in enumerate(names):
        assert X[:, j].min() >= ST.BOUNDS[k][0] and X[:, j].max() <= ST.BOUNDS[k][1]
