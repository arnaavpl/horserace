"""Data alignment tests: anchors, Henry Hub calendar, manifest tamper check."""
import shutil

import pandas as pd
import pytest

from src.data import MANIFEST, RAW_DIR, TRIM, load_panel

COLUMNS = ["hh_price", "wti_price", "usd_price", "r_hh", "r_wti", "r_usd",
           "x_wti", "x_usd", "x_hh", "wti_gap_flag", "y2"]


@pytest.fixture(scope="module")
def df():
    return load_panel()


def test_columns_and_no_unexpected_nan(df):
    assert list(df.columns) == COLUMNS
    assert df.drop(columns="r_wti").isna().sum().sum() == 0
    assert df.index.is_monotonic_increasing
    assert df.index[0] == pd.Timestamp(TRIM)


def test_henry_hub_anchors(df):
    assert df.loc["2021-02-17", "hh_price"] == 23.86
    assert df.loc["2026-01-23", "hh_price"] == 30.72


def test_us_holidays_kept_because_hh_traded(df):
    assert pd.Timestamp("2024-11-11") in df.index
    assert pd.Timestamp("2025-10-13") in df.index


def test_row_count_equals_hh_observations():
    hh = pd.read_csv(RAW_DIR / "DHHNGSP.csv", na_values=["."], index_col=0, parse_dates=True).iloc[:, 0]
    assert len(load_panel()) == hh.dropna().loc[TRIM:].shape[0]


def test_lagged_regressors_are_previous_row_returns(df):
    assert df["x_hh"].iloc[1:].equals(df["r_hh"].shift(1).iloc[1:])
    assert df["x_usd"].iloc[1:].equals(df["r_usd"].shift(1).iloc[1:])


def test_manifest_tamper_raises(tmp_path):
    raw = tmp_path / "raw"
    shutil.copytree(RAW_DIR, raw)
    load_panel(raw, MANIFEST)  # untouched copy passes
    with open(raw / "DHHNGSP.csv", "ab") as f:
        f.write(b"2026-12-01,1.00\n")
    with pytest.raises(ValueError, match="SHA-256"):
        load_panel(raw, MANIFEST)


def test_arima_selection_window_ends_before_first_forecast_origin(df):
    from src.diagnostics import H_MAX, P_MAX, select_arima_order

    res = select_arima_order(df)
    first_origin = len(df) - P_MAX - H_MAX
    assert res["last_used_idx"] < first_origin
    assert pd.Timestamp(res["last_used_date"]) < df.index[first_origin]
    assert res["cutoff_idx"] == first_origin


def test_arima_order_ignores_evaluation_rows(df):
    from src.diagnostics import select_arima_order, selection_cutoff

    perturbed = df.copy()
    perturbed.iloc[selection_cutoff(len(df)):, perturbed.columns.get_loc("r_hh")] += 50.0
    assert select_arima_order(perturbed)["order"] == select_arima_order(df)["order"]


def test_diagnostics_run_and_kurtosis_is_excess(df):
    from src.diagnostics import (
        adf_table,
        arch_lm_table,
        gjr_garch,
        ljung_box_table,
        summary_stats,
    )

    s = summary_stats(df)
    assert (s["excess_kurtosis"] > 0).all()
    assert len(adf_table(df)) == 3 and len(ljung_box_table(df)) == 12 and len(arch_lm_table(df)) == 6
    g = gjr_garch(df)
    assert len(g) == 1 and 0 < g["alpha_plus_beta"].iloc[0] < 1.5
    assert abs(g["persistence"].iloc[0] - (g["alpha_plus_beta"].iloc[0] + g["gamma"].iloc[0] / 2)) < 1e-12
