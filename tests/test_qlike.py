"""Tests for the losses, loss ratios, hit rate and summary tables in src/evaluation.py.

Units: y and mean forecasts are returns in %; s2 (variance forecasts) and y^2 are in %^2.
"""

import numpy as np
import pandas as pd
import pytest

from src import evaluation


# QLIKE = ln(s2) + y^2 / s2, where y is the return (not its square)
@pytest.mark.parametrize("y, s2, expected", [(2, 4, 2.386294), (0, 4, 1.386294), (3, 1.5, 6.405465)])
def test_qlike_matches_answer_key(y, s2, expected):
    assert evaluation.qlike(y, s2) == pytest.approx(expected, abs=1e-6)


def test_qlike_is_per_day_and_finite_on_zero_return_days():
    out = evaluation.qlike(np.array([2.0, 0.0, 3.0]), np.array([4.0, 4.0, 1.5]))
    assert np.isfinite(out).all()
    assert out == pytest.approx([2.386294, 1.386294, 6.405465], abs=1e-6)


def test_rmse_and_mae_on_hand_example():
    # errors are 3 and -4: RMSE = sqrt((9 + 16) / 2), MAE = (3 + 4) / 2
    y, f = np.array([4.0, 1.0]), np.array([1.0, 5.0])
    assert evaluation.rmse(y, f) == pytest.approx(np.sqrt(12.5))
    assert evaluation.mae(y, f) == pytest.approx(3.5)


def test_variance_rmse_compares_forecast_with_squared_return():
    # errors s2 - y^2 are 4 - 1 = 3 and 0 - 4 = -4, so the answer is sqrt((9 + 16) / 2)
    assert evaluation.variance_rmse(np.array([1.0, 2.0]), np.array([4.0, 0.0])) == pytest.approx(np.sqrt(12.5))


# loss_ratio(model, benchmark) returns (ratio, label)
def test_loss_ratio_above_one_is_worse_than_benchmark():
    ratio, label = evaluation.loss_ratio(3.0, 2.0)
    assert ratio == pytest.approx(1.5)
    assert label == "worse than benchmark"


def test_loss_ratio_below_one_is_better_than_benchmark():
    ratio, label = evaluation.loss_ratio(1.0, 2.0)
    assert ratio == pytest.approx(0.5)
    assert label == "better than benchmark"


def test_loss_ratio_of_exactly_one_is_a_tie():
    assert evaluation.loss_ratio(2.0, 2.0) == (1.0, "equal to benchmark")


# direction_hit_rate(actual, forecast) returns a share between 0 and 1
def test_hit_rate_is_share_of_matching_signs():
    actual = np.array([1.0, -2.0, 3.0, -4.0])
    forecast = np.array([0.1, -0.1, -0.1, -0.1])  # hit, hit, miss, hit
    assert evaluation.direction_hit_rate(actual, forecast) == pytest.approx(3 / 4)


def test_hit_rate_skips_forecasts_of_exactly_zero():
    actual = np.array([1.0, -2.0, 3.0, -4.0])
    forecast = np.array([0.1, 0.0, -0.1, 0.0])  # hit, skipped, miss, skipped
    assert evaluation.direction_hit_rate(actual, forecast) == pytest.approx(1 / 2)


def test_hit_rate_skips_days_with_zero_return():
    """Spec section 3: a day with no price change has no direction to call."""
    actual = np.array([1.0, 0.0, -3.0, 4.0])
    forecast = np.array([0.1, 0.1, 0.1, 0.1])  # hit, skipped, miss, hit
    assert evaluation.direction_hit_rate(actual, forecast) == pytest.approx(2 / 3)


# summarise(slice_df, h, drop_fern) returns a dict of tables (plan task E4)
@pytest.fixture
def forecasts():
    """60 synthetic targets, 2026-01-01 to 2026-03-25 (business days), in the cache's column layout."""
    rng = np.random.default_rng(1)
    n = 60
    df = pd.DataFrame({"target_date": pd.bdate_range("2026-01-01", periods=n), "y": rng.normal(0, 3, n)})
    df["y2"] = df["y"] ** 2
    df["zero"] = 0.0
    for col in ("ols", "arima", "rollmean"):
        df[col] = rng.normal(0, 1, n)
    for col in ("garch", "roll21", "ewma"):
        df[col] = rng.uniform(5, 15, n)
    return df


def test_summarise_returns_every_table_in_spec_section_5(forecasts):
    out = evaluation.summarise(forecasts, h=1, drop_fern=False)
    assert out["P"] == 60
    assert list(out["mean_race"].index) == ["ols", "arima", "zero", "rollmean"]
    assert list(out["mean_race"].columns) == ["rmse", "mae"]
    assert list(out["variance_race"].index) == ["garch", "roll21", "ewma"]
    assert list(out["variance_race"].columns) == ["variance_rmse", "qlike"]
    assert list(out["ratios"].columns) == ["model", "benchmark", "loss", "ratio", "label"]
    assert list(out["dm"].columns) == ["model", "benchmark", "loss", "dm_star", "p_value"]
    assert list(out["hit_rate"].index) == ["ols", "arima", "rollmean"]
    assert list(out["hit_rate"].columns) == ["hit_rate", "n_scored", "n_zero_return", "share_up"]


def test_summarise_covers_every_pair_and_loss(forecasts):
    out = evaluation.summarise(forecasts, h=1, drop_fern=False)
    mean_pairs = [("ols", "zero"), ("arima", "zero")]
    var_pairs = [("garch", "roll21"), ("garch", "ewma")]
    expected_ratios = {(*p, loss) for p in mean_pairs for loss in ("rmse", "mae")}
    expected_ratios |= {(*p, loss) for p in var_pairs for loss in ("variance_rmse", "qlike")}
    expected_dm = {(*p, loss) for p in [*mean_pairs, ("ols", "arima")] for loss in ("squared", "absolute")}
    expected_dm |= {(*p, loss) for p in var_pairs for loss in ("squared_variance", "qlike")}
    key = ["model", "benchmark", "loss"]
    assert set(out["ratios"][key].itertuples(index=False, name=None)) == expected_ratios
    assert set(out["dm"][key].itertuples(index=False, name=None)) == expected_dm


def test_summarise_numbers_match_hand_calculation(forecasts):
    out = evaluation.summarise(forecasts, h=5, drop_fern=False)
    err = forecasts["y"] - forecasts["ols"]
    assert out["mean_race"].loc["ols", "rmse"] == pytest.approx(np.sqrt((err**2).mean()))
    assert out["mean_race"].loc["ols", "mae"] == pytest.approx(err.abs().mean())
    dm = out["dm"].set_index(["model", "benchmark", "loss"])
    d = err**2 - forecasts["y"] ** 2  # OLS loss minus zero-forecast loss
    assert dm.loc[("ols", "zero", "squared"), "dm_star"] == pytest.approx(evaluation.dm_test(d, 5)["dm_star"])


def test_summarise_gives_no_hit_rate_beyond_one_day(forecasts):
    assert "hit_rate" not in evaluation.summarise(forecasts, h=5, drop_fern=False)


def test_summarise_drop_fern_removes_the_storm_target_dates(forecasts):
    # 2026-01-20 to 2026-02-06 holds 14 business days
    assert evaluation.summarise(forecasts, h=1, drop_fern=True)["P"] == 60 - 14


# scoreboard(cache_slice, h, var_bench) returns {"mean": table, "variance": table}
def test_scoreboard_rows_and_columns(forecasts):
    out = evaluation.scoreboard(forecasts, h=1, var_bench="roll21")
    columns = ["model", "benchmark", "loss", "model_loss", "benchmark_loss", "ratio", "label", "dm_star", "p_value"]
    assert list(out["mean"].columns) == columns
    assert list(out["variance"].columns) == columns
    key = ["model", "benchmark", "loss"]
    pairs = [("ols", "zero"), ("arima", "zero"), ("ols", "arima")]
    expected = [(*pair, loss) for pair in pairs for loss in ("rmse", "mae")]
    assert list(out["mean"][key].itertuples(index=False, name=None)) == expected


@pytest.mark.parametrize("var_bench, order", [("roll21", ["roll21", "ewma"]), ("ewma", ["ewma", "roll21"])])
def test_scoreboard_shows_both_variance_benchmarks_chosen_one_first(forecasts, var_bench, order):
    table = evaluation.scoreboard(forecasts, h=1, var_bench=var_bench)["variance"]
    assert list(table["benchmark"].unique()) == order
    assert set(table["model"]) == {"garch"}


def test_scoreboard_rejects_unknown_variance_benchmark(forecasts):
    with pytest.raises(ValueError, match="var_bench"):
        evaluation.scoreboard(forecasts, h=1, var_bench="zero")


@pytest.mark.parametrize("h", [1, 5])
def test_scoreboard_agrees_with_direct_calculation(forecasts, h):
    table = evaluation.scoreboard(forecasts, h, var_bench="roll21")["variance"]
    row = table.set_index(["benchmark", "loss"]).loc[("ewma", "qlike")]
    garch = np.log(forecasts["garch"]) + forecasts["y2"] / forecasts["garch"]
    ewma = np.log(forecasts["ewma"]) + forecasts["y2"] / forecasts["ewma"]
    expected = evaluation.dm_test(garch - ewma, h)
    assert row["ratio"] == pytest.approx(garch.mean() / ewma.mean())
    assert row["label"] == ("worse than benchmark" if garch.mean() > ewma.mean() else "better than benchmark")
    assert row["dm_star"] == pytest.approx(expected["dm_star"])
    assert row["p_value"] == pytest.approx(expected["p_value"])


def test_cumulative_gap_adds_up_daily_loss_gaps():
    part = pd.DataFrame({"y": [1.0, -2.0, 3.0], "ols": [0.0, -1.0, 1.0], "zero": [0.0, 0.0, 0.0]})
    # squared errors: ols 1, 1, 4; zero 1, 4, 9; gaps 0, -3, -5
    assert list(evaluation.cumulative_gap(part, "ols", "zero", "rmse")) == [0.0, -3.0, -8.0]


# standings(cache_slice, h, runners, benchmark, measure): the finishing order of the Race replay
@pytest.mark.parametrize("runners, benchmark, measure", [
    (["ols", "arima"], "zero", "rmse"), (["ols", "arima"], "zero", "mae"), (["garch", "ewma"], "roll21", "qlike")])
def test_standings_rank_by_final_lead_with_the_benchmark_at_zero(forecasts, runners, benchmark, measure):
    table = evaluation.standings(forecasts, 1, runners, benchmark, measure).set_index("model")
    assert set(table.index) == {*runners, benchmark}
    assert table["lead"].is_monotonic_decreasing
    assert table.loc[benchmark, "lead"] == 0 and np.isnan(table.loc[benchmark, "p_value"])
    y = forecasts["y"]
    for runner in runners:
        d = evaluation.daily_loss(measure, y, forecasts[runner]) - evaluation.daily_loss(measure, y, forecasts[benchmark])
        expected = evaluation.dm_test(d, 1)
        assert table.loc[runner, "lead"] == pytest.approx(-d.sum())  # ahead means a smaller total loss
        assert table.loc[runner, "dm_star"] == pytest.approx(expected["dm_star"])
        assert table.loc[runner, "p_value"] == pytest.approx(expected["p_value"])
