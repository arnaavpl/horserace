"""The "Beat the model" game: no later data, regimes from past days only, correct points, and the leaderboard file."""
import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src import engine, game, plots
from src.data import load

DF = load()
PART = engine.slice_eval(engine.load_cache(), 680)[1]


@pytest.fixture(autouse=True)
def board_file(tmp_path, monkeypatch):
    """Keep every test away from the real leaderboard."""
    monkeypatch.setattr(game, "LEADERBOARD", tmp_path / "out" / "leaderboard.csv")
    return game.LEADERBOARD


def altered_after(origin, include_origin=False):
    """A copy of the data in which everything after the origin (or from it on) is nonsense."""
    changed = DF.copy()
    changed.loc[(DF.index >= origin) if include_origin else (DF.index > origin), :] = 999.0
    return changed


@pytest.mark.parametrize("origin", [PART["origin_date"].iloc[i] for i in (0, 300, -1)])
def test_chart_never_includes_data_after_the_origin(origin):
    past = game.history(DF, origin)
    assert len(past) == 60 and past.index[-1] == origin
    fig = plots.game_fig(past)
    assert len(fig.data) == 2 and all(len(t.x) == 60 and pd.Timestamp(max(t.x)) == origin for t in fig.data)
    assert fig.to_json() == plots.game_fig(game.history(altered_after(origin), origin)).to_json()


def test_reveal_adds_exactly_the_next_day():
    row = PART.iloc[100]
    past = game.history(DF, row["origin_date"])
    price = DF.loc[row["target_date"], "hh_price"]
    before, after = plots.game_fig(past), plots.game_fig(past, (row["target_date"], price, row["y"]))
    assert [len(t.x) for t in after.data] == [60, 60, 2, 1]
    assert after.data[2].y[1] == price and after.data[3].y[0] == DF.loc[row["target_date"], "r_hh"]
    assert before.layout.xaxis.range == after.layout.xaxis.range


def test_thresholds_use_only_the_250_days_before_the_origin():
    origin = PART["origin_date"].iloc[300]
    limits = game.thresholds(DF["r_hh"], origin)
    assert limits == game.thresholds(altered_after(origin, include_origin=True)["r_hh"], origin)
    i = DF.index.get_loc(origin)
    assert limits == pytest.approx(np.quantile(DF["r_hh"].iloc[i - 250:i].abs(), [1 / 3, 2 / 3]))


def test_regime_and_direction():
    assert [game.regime(x, (1.0, 3.0)) for x in (0, 1.0, 1.1, 3.0, 3.1)] == ["Calm", "Calm", "Normal", "Normal", "Wild"]
    assert [game.direction(x) for x in (2.0, -0.1, 0.0)] == ["Up", "Down", None]


def test_garch_calls_its_most_likely_regime():
    # sd 2, limits 1 and 3: P(|z| <= 0.5) = 0.3829 and P(|z| <= 1.5) = 0.8664 from a normal table
    assert game.regime_probabilities(4.0, (1.0, 3.0)) == pytest.approx((0.3829, 0.4835, 0.1336), abs=1e-4)
    # sd 1, 2 and 4: the 68% within 1, then the middle 48%, then the 45% beyond 3
    assert [game.likeliest_regime(v, (1.0, 3.0)) for v in (1.0, 4.0, 16.0)] == ["Calm", "Normal", "Wild"]
    row = {"y": 2.0, "ols": 0.1, "arima": 0.1, "rollmean": 0.1, "garch": 10.0}  # sd 3.16 is above 3, yet Normal is likeliest
    assert game.play_round(row, (1.0, 3.0), ("Up", "Calm"))[1]["garch"] == (None, "Normal")


def test_scoring_on_a_hand_example():
    limits = (1.0, 3.0)
    rows = [{"y": 2.0, "ols": 0.1, "arima": -0.1, "rollmean": 0.1, "garch": 4.0},  # Up, Normal; GARCH sd 2 = Normal
            {"y": -5.0, "ols": 0.1, "arima": -0.1, "rollmean": 0.1, "garch": 4.0},  # Down, Wild
            {"y": 0.0, "ols": 0.1, "arima": -0.1, "rollmean": 0.1, "garch": 16.0},  # no change, Calm
            {"y": 0.5, "ols": 0.1, "arima": -0.1, "rollmean": 0.0, "garch": 0.25}]  # Up, Calm; rolling mean no call
    yours = [("Up", "Normal"), ("Down", "Calm"), ("Up", "Wild"), ("Down", "Calm")]
    board = game.scoreboard([game.play_round(r, limits, c) for r, c in zip(rows, yours, strict=True)])
    nan = float("nan")
    expected = {"you": [2, 2, 4, 1, 2], "ols": [2, nan, 2, 1, 1], "arima": [1, nan, 1, 0, 1],
                "rollmean": [1, nan, 1, 0, 1], "garch": [nan, 2, 2, 1, 1]}
    for player, numbers in expected.items():
        assert list(board.loc[player]) == pytest.approx(numbers, nan_ok=True), player
    assert game.models_beaten(board) == 2  # ARIMA and the rolling mean; OLS and GARCH are ties


def test_origins_are_distinct_in_date_order_and_fixed_by_the_seed():
    origins = game.draw_origins(PART, 7)
    assert len(set(origins)) == 10 and origins == sorted(origins) and set(origins) <= set(PART["origin_date"])
    assert origins == game.draw_origins(PART, 7) != game.draw_origins(PART, 8)


def test_storm_mode_keeps_only_days_near_an_event():
    stormy = game.storm_days(PART, DF.index)
    position = DF.index.get_loc
    events = [position(d) for d in pd.read_csv(plots.EVENTS_CSV, parse_dates=["date"])["date"]]
    assert len(stormy) == 42  # January 2025 and Fern: 10 days before, the day itself, 10 days after
    assert all(min(abs(position(d) - e) for e in events) <= 10 for d in stormy["target_date"])


def test_leaderboard_is_created_written_and_read(board_file):
    assert game.top_scores().empty and not board_file.exists()
    for name, score, beaten in (("Ann", 9, 1), ("NA", 12, 3), ("007", 9, 2), ("Zoë", 9, 1)):
        game.save_score(name, score, beaten, "Normal")
    assert board_file.read_text(encoding="utf-8").count("date,name") == 1
    assert list(game.top_scores()["name"]) == ["NA", "007", "Ann", "Zoë"]  # ties: earlier match first
    assert list(game.top_scores()["points"]) == [12, 9, 9, 9]
    for i in range(12):
        game.save_score(f"P{i}", i, 0, "Storm")
    assert len(game.top_scores()) == 10


@pytest.mark.parametrize("typed, kept", [("  Ann-Marie ", "Ann-Marie"), ("=1+1", "11"), ("<b>**x**</b>", "bxb"),
                                         ("- _a,b_", "ab"), ("***", "")])
def test_names_are_made_safe(typed, kept):
    assert game.clean_name(typed) == kept


def button(page, label):
    return next(b for b in page.button if b.label == label)


def panel(page):
    """The HTML of the scoreboard panel."""
    return next(h.value for h in page.html if 'class="arcade' in h.value)


def test_a_whole_match_in_the_app(board_file):
    page = AppTest.from_string("from src import game_page, ui\ngame_page.beat_the_model(ui.context())",
                               default_timeout=60).run()
    assert button(page, "Reveal").disabled
    for number in range(1, 11):
        assert f"Round {number} of 10" in panel(page)
        for control, call in zip(page.main.segmented_control, ("Up", "Wild"), strict=True):
            control.set_value(call)
        page.run()
        button(page, "Reveal").click().run()
        assert not page.exception and page.dataframe[0].value["Player"].iloc[-1] == "Zero forecast"
        button(page, "See the result" if number == 10 else "Next round").click().run()
    match = page.session_state["match"]
    rows = PART.set_index("origin_date").loc[match["origins"]]
    up = int((rows["y"] > 0).sum())
    wild = sum(abs(r["y"]) > game.thresholds(DF["r_hh"], o)[1] for o, r in rows.iterrows())
    assert any(f"You scored {up + wild} of 20 points: {up} for direction and {wild} for regime" in m.value
               for m in page.markdown)
    assert "Match over" in panel(page) and f"<p>Your score</p><b>{up + wild}</b>" in panel(page)
    page.text_input[0].input("Tester")
    button(page, "Save score").click().run()
    assert not page.exception and not page.text_input  # a match can be saved only once
    assert list(pd.read_csv(board_file)["name"]) == ["Tester"]
    button(page, "New match").click().run()
    assert "Round 1 of 10" in panel(page)
    assert page.session_state["match"]["origins"] != match["origins"]


def test_storm_mode_is_off_when_too_few_days_remain():
    page = AppTest.from_string("from src import game_page, ui\ngame_page.beat_the_model(ui.context())", default_timeout=60)
    page.session_state["P"], page.session_state["drop_fern"] = 250, True
    page.run()
    assert not page.exception and page.main.toggle[0].disabled
    assert any("Storm mode needs at least 10" in m.value for m in page.markdown)
