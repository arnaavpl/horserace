"""Tests for src/models.py: finite outputs, positive variances, h=5 differs from h=1."""

import json
from pathlib import Path

import numpy as np
import pytest

from src import models
from src.data import load

END = "2023-08-09"
ORDER = tuple(json.loads((Path(__file__).parents[1] / "cache" / "order.json").read_text())["order"])


@pytest.fixture(scope="module")
def window():
    """The 1000 rows ending 2023-08-09, plus the full history up to that date."""
    hist = load().loc[:END]
    return hist.tail(1000), hist


@pytest.fixture(scope="module")
def forecasts(window):
    train, hist = window
    return {
        "ols": models.ols_direct(train),
        "arima": models.arima_iterated(train["r_hh"], ORDER),
        "garch": models.garch_var(train["r_hh"]),
        "zero": {"f": models.zero(), "status": "ok"},
        "rollmean": {"f": models.rolling_mean(train["r_hh"]), "status": "ok"},
        "roll21": {"f": models.rolling_var21(train["r_hh"]), "status": "ok"},
        "ewma": {"f": models.ewma_var(hist["r_hh"]), "status": "ok"},
    }


def test_outputs_finite_and_ok(forecasts):
    for name, res in forecasts.items():
        assert res["status"] == "ok", name
        assert set(res["f"]) == {1, 5}, name
        assert all(np.isfinite(v) for v in res["f"].values()), name


def test_variances_positive(forecasts):
    for name in ["garch", "roll21", "ewma"]:
        assert all(v > 0 for v in forecasts[name]["f"].values()), name


def test_h5_differs_from_h1(forecasts):
    for name in ["arima", "garch"]:
        assert forecasts[name]["f"][5] != forecasts[name]["f"][1], name


def test_warm_start_and_bad_start_fallback(window):
    train, _ = window
    first = models.garch_var(train["r_hh"])
    warm = models.garch_var(train["r_hh"], start_params=first["params"])
    assert warm["status"] == "ok"
    bad = models.garch_var(train["r_hh"], start_params=np.array([np.nan] * 5))
    assert bad["status"] in ("default_start", "failed")
    assert bad["status"] != "ok"
