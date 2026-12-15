"""WTI negative-price handling: NaN returns, imputed lags, flag rows."""
import pandas as pd
import pytest

from src.data import RAW_DIR, load_panel


@pytest.fixture(scope="module")
def df():
    return load_panel()


def test_negative_wti_price_in_raw_file():
    wti = pd.read_csv(RAW_DIR / "DCOILWTICO.csv", na_values=["."], index_col=0, parse_dates=True).iloc[:, 0]
    assert wti.loc["2020-04-20"] == -36.98


def test_panel_keeps_negative_wti_price_and_ends_on_2026_11_30(df):
    assert df.loc["2020-04-20", "wti_price"] == -36.98
    assert df.index[-1] == pd.Timestamp("2026-11-30")


def test_wti_return_nan_exactly_on_the_two_gap_dates(df):
    nan_dates = list(df.index[df["r_wti"].isna()])
    assert nan_dates == [pd.Timestamp("2020-04-20"), pd.Timestamp("2020-04-21")]


def test_lag_imputed_zero_and_flagged_on_the_two_following_rows(df):
    flagged = list(df.index[df["wti_gap_flag"] == 1])
    assert flagged == [pd.Timestamp("2020-04-21"), pd.Timestamp("2020-04-22")]
    assert (df.loc[flagged, "x_wti"] == 0).all()
    assert df["x_wti"].notna().all()


def test_no_unflagged_wti_return_below_minus_50_percent(df):
    assert (df["r_wti"].dropna() > -50).all()  # NaN gap dates are not "below -50"
    assert (df.loc[df["wti_gap_flag"] == 0, "x_wti"] > -50).all()
