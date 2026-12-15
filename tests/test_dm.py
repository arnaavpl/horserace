"""Tests for the Diebold-Mariano test in src/evaluation.py (answer key: docs/spec.md section 3.1).

dm_test(d, h) takes the loss differences d = L_model - L_bench and returns a dict with
dm (before the HLN correction), hln (the correction factor), dm_star (= dm * hln) and p_value.
"""

import numpy as np
import pytest
import statsmodels.api as sm
from scipy import stats

from src import evaluation

D = np.array([0.5, -0.2, 0.3, 0.1, -0.4, 0.6, 0.2, -0.1, 0.4, 0.0])


@pytest.mark.parametrize(
    "h, dm, dm_star, p_value",
    [(1, 1.4564, 1.3817, 0.2004), (2, 2.1390, 1.8150, 0.1029)],
)
def test_dm_matches_answer_key(h, dm, dm_star, p_value):
    out = evaluation.dm_test(D, h)
    assert out["dm"] == pytest.approx(dm, abs=5e-5)
    assert out["dm_star"] == pytest.approx(dm_star, abs=5e-5)
    assert out["p_value"] == pytest.approx(p_value, abs=5e-5)


@pytest.mark.parametrize("h", [1, 2, 5])
def test_dm_before_hln_matches_statsmodels_hac(h):
    d = np.random.default_rng(0).normal(0.1, 1.0, 200)
    fit = sm.OLS(d, np.ones(len(d))).fit(
        cov_type="HAC", cov_kwds={"maxlags": h - 1, "kernel": "bartlett", "use_correction": False}
    )
    assert evaluation.dm_test(d, h)["dm"] == pytest.approx(fit.tvalues[0], rel=0, abs=1e-8)


@pytest.mark.parametrize("h", [1, 2, 5])
def test_hln_factor_formula(h):
    P = len(D)
    out = evaluation.dm_test(D, h)
    expected = np.sqrt((P + 1 - 2 * h + h * (h - 1) / P) / P)
    assert out["hln"] == pytest.approx(expected, rel=1e-12)
    assert out["dm_star"] == pytest.approx(out["dm"] * expected, rel=1e-12)


@pytest.mark.parametrize("h", [1, 2])
def test_p_value_is_two_sided_t_with_P_minus_1_df(h):
    out = evaluation.dm_test(D, h)
    assert out["p_value"] == pytest.approx(2 * stats.t.sf(abs(out["dm_star"]), df=len(D) - 1), rel=1e-12)


def test_swapping_model_and_benchmark_flips_sign_but_not_p_value():
    """Catches a one-sided p-value and a reversed d = model - benchmark."""
    out, swapped = evaluation.dm_test(D, 2), evaluation.dm_test(-D, 2)
    assert out["dm_star"] > 0  # positive mean difference = model loses more
    assert swapped["dm_star"] == pytest.approx(-out["dm_star"], rel=1e-12)
    assert swapped["p_value"] == pytest.approx(out["p_value"], rel=1e-12)
