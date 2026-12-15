"""Every loss, ratio and test in the project. app.py and reproduce.py compute no metric themselves.

Units: returns (y) and mean forecasts are in %; variance forecasts (s2) and y^2 are in %^2.
"""

import numpy as np
import pandas as pd
from scipy import stats

from src.config import FERN

MEAN_MEASURES = ["rmse", "mae"]
VARIANCE_MEASURES = ["variance_rmse", "qlike"]
MEAN_PAIRS = [("ols", "zero"), ("arima", "zero"), ("ols", "arima")]  # (model, benchmark)
# The DM test works on daily losses, so its tables name the daily loss behind each average
DM_LOSS_NAMES = {"rmse": "squared", "mae": "absolute", "variance_rmse": "squared_variance", "qlike": "qlike"}


def qlike(y, s2):
    """QLIKE loss for each day: ln(s2) + y^2 / s2. y is the return in %, s2 the variance forecast in %^2."""
    return np.log(s2) + np.square(y) / s2


def rmse(y, forecast):
    """Root mean squared error of a mean forecast, in %. Large misses count extra."""
    return np.sqrt(np.mean(np.square(y - forecast)))


def mae(y, forecast):
    """Mean absolute error of a mean forecast, in %: the average size of a miss."""
    return np.mean(np.abs(y - forecast))


def variance_rmse(y, s2):
    """RMSE of a variance forecast s2 against the squared return y^2, in %^2."""
    return rmse(np.square(y), s2)


def loss_ratio(model_loss, benchmark_loss):
    """Return (model / benchmark, wording). Above 1 means the model's loss is larger, so it is worse."""
    ratio = model_loss / benchmark_loss
    if ratio > 1:
        return ratio, "worse than benchmark"
    if ratio < 1:
        return ratio, "better than benchmark"
    return ratio, "equal to benchmark"


def scored_days(actual, forecast):
    """True for days that count in the hit rate: the price moved and the forecast is not exactly 0."""
    return (actual != 0) & (forecast != 0)


def direction_hit_rate(actual, forecast):
    """Share (0 to 1) of scored days on which the forecast has the same sign as the actual return."""
    keep = scored_days(actual, forecast)
    return np.mean(np.sign(actual[keep]) == np.sign(forecast[keep]))


def long_run_variance(d, h):
    """Newey-West variance of d with Bartlett weights and h-1 lags, in squared units of d.

    Forecasts h days ahead overlap, so each day's loss gap is related to the previous h-1 days' gaps.
    """
    P = len(d)
    gap = d - np.mean(d)
    total = np.sum(gap * gap) / P
    for k in range(1, h):
        autocovariance = np.sum(gap[k:] * gap[:-k]) / P
        total += 2 * (1 - k / h) * autocovariance
    return total


def dm_test(d, h):
    """Diebold-Mariano test on daily loss gaps d = model loss - benchmark loss, for h-day-ahead forecasts.

    Returns dm (plain statistic), hln (small-sample factor), dm_star (dm * hln) and the two-sided p_value
    from a t distribution with P-1 degrees of freedom. Negative dm_star means the model did better.
    """
    d = np.asarray(d, dtype=float)
    P = len(d)
    dm = np.mean(d) / np.sqrt(long_run_variance(d, h) / P)
    hln = np.sqrt((P + 1 - 2 * h + h * (h - 1) / P) / P)
    dm_star = dm * hln
    p_value = 2 * stats.t.sf(abs(dm_star), df=P - 1)
    return {"dm": dm, "hln": hln, "dm_star": dm_star, "p_value": p_value}


def daily_loss(measure, y, forecast):
    """Each day's loss, the input to the DM test. Units: rmse %^2, mae %, variance_rmse %^4, qlike none."""
    if measure == "rmse":
        return np.square(y - forecast)
    if measure == "mae":
        return np.abs(y - forecast)
    if measure == "variance_rmse":
        return np.square(np.square(y) - forecast)
    return qlike(y, forecast)


def cumulative_gap(cache_slice, model, benchmark, measure):
    """Running total of daily loss gaps (model - benchmark), in daily_loss units. Falling means the model is winning."""
    y = cache_slice["y"]
    return (daily_loss(measure, y, cache_slice[model]) - daily_loss(measure, y, cache_slice[benchmark])).cumsum()


def average_loss(measure, y, forecast):
    """One number for the whole sample: RMSE, MAE, variance-RMSE, or the mean of daily QLIKE."""
    if measure == "qlike":
        return np.mean(qlike(y, forecast))
    return {"rmse": rmse, "mae": mae, "variance_rmse": variance_rmse}[measure](y, forecast)


def compare(cache_slice, h, model, benchmark, measure):
    """One result row: model against benchmark on one measure, with both losses, ratio, wording and DM test."""
    y = cache_slice["y"]
    model_loss = average_loss(measure, y, cache_slice[model])
    benchmark_loss = average_loss(measure, y, cache_slice[benchmark])
    ratio, label = loss_ratio(model_loss, benchmark_loss)
    d = daily_loss(measure, y, cache_slice[model]) - daily_loss(measure, y, cache_slice[benchmark])
    test = dm_test(d, h)
    return {
        "model": model,
        "benchmark": benchmark,
        "loss": measure,
        "model_loss": model_loss,
        "benchmark_loss": benchmark_loss,
        "ratio": ratio,
        "label": label,
        "dm_star": test["dm_star"],
        "p_value": test["p_value"],
    }


def compare_all(cache_slice, h, pairs, measures):
    """Table with one `compare` row for every pair and measure."""
    return pd.DataFrame([compare(cache_slice, h, *pair, measure) for pair in pairs for measure in measures])


def standings(cache_slice, h, runners, benchmark, measure):
    """Finishing order of one race: final lead over the benchmark, with the DM test behind it.

    lead is minus the last value of cumulative_gap, in daily_loss units, so a positive lead means a smaller total
    loss. The benchmark has its own row, with lead 0 and no test.
    """
    rows = [{"model": benchmark, "lead": 0.0, "dm_star": np.nan, "p_value": np.nan}]
    for runner in runners:
        test = compare(cache_slice, h, runner, benchmark, measure)
        rows.append({"model": runner, "lead": -cumulative_gap(cache_slice, runner, benchmark, measure).iloc[-1],
                     "dm_star": test["dm_star"], "p_value": test["p_value"]})
    return pd.DataFrame(rows).sort_values("lead", ascending=False, ignore_index=True)


def loss_table(cache_slice, models, measures):
    """Average losses: one row per model, one column per measure."""
    y = cache_slice["y"]
    rows = {m: [average_loss(measure, y, cache_slice[m]) for measure in measures] for m in models}
    return pd.DataFrame.from_dict(rows, orient="index", columns=measures)


def hit_rate_table(cache_slice):
    """Direction results per model. share_up is the hit rate of always guessing "up" on the same scored days."""
    y = cache_slice["y"]
    rows = {}
    for model in ("ols", "arima", "rollmean"):
        keep = scored_days(y, cache_slice[model])
        rows[model] = {
            "hit_rate": direction_hit_rate(y, cache_slice[model]),
            "n_scored": int(keep.sum()),
            "n_zero_return": int((y == 0).sum()),
            "share_up": np.mean(y[keep] > 0),
        }
    return pd.DataFrame.from_dict(rows, orient="index")


def summarise(slice_df, h, drop_fern):
    """Every table in spec section 5 for horizon h, as a dict. drop_fern removes the Winter Storm Fern targets."""
    if drop_fern:
        slice_df = slice_df[~slice_df["target_date"].between(*map(pd.Timestamp, FERN))]
    pairs = pd.concat(
        [
            compare_all(slice_df, h, MEAN_PAIRS, MEAN_MEASURES),
            compare_all(slice_df, h, [("garch", "roll21"), ("garch", "ewma")], VARIANCE_MEASURES),
        ],
        ignore_index=True,
    )
    against_benchmark = pairs[pairs["benchmark"] != "arima"]  # OLS vs ARIMA is a DM test only
    out = {
        "P": len(slice_df),
        "mean_race": loss_table(slice_df, ["ols", "arima", "zero", "rollmean"], MEAN_MEASURES),
        "variance_race": loss_table(slice_df, ["garch", "roll21", "ewma"], VARIANCE_MEASURES),
        "ratios": against_benchmark[["model", "benchmark", "loss", "ratio", "label"]],
        "dm": pairs.replace({"loss": DM_LOSS_NAMES})[["model", "benchmark", "loss", "dm_star", "p_value"]],
    }
    if h == 1:
        out["hit_rate"] = hit_rate_table(slice_df)
    return out


def scoreboard(cache_slice, h, var_bench):
    """The two headline tables for horizon h: {"mean": ..., "variance": ...}, one row per comparison.

    GARCH is always compared with both variance benchmarks; var_bench ("roll21" or "ewma") is listed first.
    """
    other = {"roll21": "ewma", "ewma": "roll21"}
    if var_bench not in other:
        raise ValueError(f'var_bench must be "roll21" or "ewma", got {var_bench!r}')
    variance_pairs = [("garch", var_bench), ("garch", other[var_bench])]
    return {
        "mean": compare_all(cache_slice, h, MEAN_PAIRS, MEAN_MEASURES),
        "variance": compare_all(cache_slice, h, variance_pairs, VARIANCE_MEASURES),
    }
