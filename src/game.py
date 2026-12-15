"""Rules of the "Beat the model" game: drawing rounds, calls, points and the leaderboard file. No model is run.

A round is one origin date from the saved 1-day-ahead forecasts. The player sees Henry Hub data up to the origin and
calls the next trading day's direction and volatility regime. Returns are in %, variance forecasts in %^2.
"""
import re

import numpy as np
import pandas as pd
from scipy import stats

from src.data import ROOT
from src.plots import EVENTS_CSV

ROUNDS = 10
HISTORY_DAYS = 60  # prices and returns shown to the player
REGIME_DAYS = 250  # days before the origin that define the regimes
STORM_DAYS = 10  # storm mode: trading days on each side of an event
REGIMES = ["Calm", "Normal", "Wild"]
PLAYERS = {"you": "You", "ols": "OLS", "arima": "ARIMA", "rollmean": "Benchmark (rolling mean)", "garch": "GARCH"}
LEADERBOARD = ROOT / "out" / "leaderboard.csv"
LEADERBOARD_COLUMNS = ["date", "name", "points", "models_beaten", "mode"]


def storm_days(part, calendar):
    """Rows of part whose target date is an event in docs/events.csv or within 10 trading days of one."""
    near = set()
    for date in pd.read_csv(EVENTS_CSV, parse_dates=["date"])["date"]:
        i = calendar.get_loc(date)
        near.update(calendar[max(i - STORM_DAYS, 0):i + STORM_DAYS + 1])
    return part[part["target_date"].isin(near)]


def draw_origins(part, seed):
    """Ten different random origin dates from part, in date order so that no chart shows the answer to a later round."""
    rows = np.random.default_rng(seed).choice(len(part), ROUNDS, replace=False)
    return list(part["origin_date"].iloc[np.sort(rows)])


def history(df, origin):
    """The 60 Henry Hub prices (USD/MMBtu) and returns (%) up to and including the origin. Nothing later."""
    return df.loc[:origin, ["hh_price", "r_hh"]].tail(HISTORY_DAYS)


def thresholds(r_hh, origin):
    """The two terciles of the absolute return (%) over the 250 trading days before the origin."""
    past = r_hh[r_hh.index < origin].tail(REGIME_DAYS).abs()
    return tuple(past.quantile([1 / 3, 2 / 3]))


def regime(size, limits):
    """Calm, Normal or Wild for an absolute return in %."""
    return REGIMES[int(size > limits[0]) + int(size > limits[1])]


def regime_probabilities(variance, limits):
    """Probabilities of Calm, Normal and Wild if the return is normal with mean 0 and this variance forecast (%^2).

    The normal is an approximation: GARCH is fitted with t errors, but the cache does not store the degrees of freedom.
    """
    calm, up_to_normal = (2 * stats.norm.cdf(limit / np.sqrt(variance)) - 1 for limit in limits)
    return calm, up_to_normal - calm, 1 - up_to_normal


def likeliest_regime(variance, limits):
    """The regime with the highest probability under a variance forecast in %^2: GARCH's call."""
    return REGIMES[int(np.argmax(regime_probabilities(variance, limits)))]


def direction(value):
    """Up or Down from the sign of a return or a forecast; None if it is exactly 0."""
    return None if value == 0 else "Up" if value > 0 else "Down"


def play_round(row, limits, your_calls):
    """(actual, calls) for one round, each call being (direction, regime) with None where there is no call.

    row: one row of the saved forecasts. GARCH calls its most likely regime.
    """
    actual = (direction(row["y"]), regime(abs(row["y"]), limits))
    calls = {"you": tuple(your_calls), **{m: (direction(row[m]), None) for m in ("ols", "arima", "rollmean")},
             "garch": (None, likeliest_regime(row["garch"], limits))}
    return actual, calls


def points(actual, call):
    """(direction point, regime point): 1 for a correct call, else 0. An unchanged price gives nobody a direction point."""
    return tuple(int(said is not None and said == truth) for said, truth in zip(call, actual, strict=True))


def streaks(scored):
    """(current, best) run of consecutive rounds with at least one point. scored: one True or False per round."""
    current = best = 0
    for hit in scored:
        current = current + 1 if hit else 0
        best = max(best, current)
    return current, best


def scoreboard(rounds):
    """Points and streaks of every player. rounds: list of play_round results. NaN where a player makes no such call."""
    rows = {}
    for player in PLAYERS:
        won = [points(actual, calls[player]) for actual, calls in rounds]
        current, best = streaks([sum(p) > 0 for p in won])
        rows[player] = {"direction": np.nan if player == "garch" else sum(p[0] for p in won),
                        "regime": sum(p[1] for p in won) if player in ("you", "garch") else np.nan,
                        "points": sum(map(sum, won)), "current_streak": current, "best_streak": best}
    return pd.DataFrame.from_dict(rows, orient="index")


def models_beaten(board):
    """How many of the 4 models the player beat like for like: direction, or regime for GARCH. A tie is not a win."""
    you = board.loc["you"]
    wins = [you["direction"] > board.loc[m, "direction"] for m in ("ols", "arima", "rollmean")]
    return sum(wins) + int(you["regime"] > board.loc["garch", "regime"])


def clean_name(name):
    """Letters, digits, spaces, hyphens and apostrophes only, at most 20 characters, so it is safe in a table or CSV."""
    return re.sub(r"[^\w '-]|_", "", name).strip(" '-")[:20].strip()


def save_score(name, score, beaten, mode):
    """Add one finished match to out/leaderboard.csv, creating the file if it is missing."""
    LEADERBOARD.parent.mkdir(parents=True, exist_ok=True)
    row = pd.DataFrame([[f"{pd.Timestamp.now():%Y-%m-%d}", name, score, beaten, mode]], columns=LEADERBOARD_COLUMNS)
    row.to_csv(LEADERBOARD, mode="a", header=not LEADERBOARD.exists(), index=False, encoding="utf-8")


def top_scores(n=10):
    """The n best matches in out/leaderboard.csv; on equal points and models beaten, the earlier match comes first."""
    if not LEADERBOARD.exists():
        return pd.DataFrame(columns=LEADERBOARD_COLUMNS)
    table = pd.read_csv(LEADERBOARD, dtype={"name": str}, keep_default_na=False, encoding="utf-8")
    if list(table.columns) != LEADERBOARD_COLUMNS:
        raise ValueError(f"unexpected columns in {LEADERBOARD.name}")
    return table.sort_values(["points", "models_beaten"], ascending=False, kind="stable").head(n).reset_index(drop=True)
