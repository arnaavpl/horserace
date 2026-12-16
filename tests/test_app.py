"""The app's pages run without errors, and the Race card shows the same numbers as reproduce.py."""
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import reproduce
from src import engine, evaluation, ui, views
from src.data import ROOT

TITLES = {"race_card": "Can a model beat doing nothing?"}  # other titles are the page's name
PAGES = ["race_card", "race_replay", "data", "models", "mean_race", "volatility_race", "method"]
SETTINGS = [{}, {"P": 250, "h": 5, "var_bench": "ewma"}, {"P": 820, "h": 5, "drop_fern": True}]


def run_page(name, settings):
    """Run one page with the given sidebar values."""
    page = AppTest.from_string(f"from src import ui, views\nviews.{name}(ui.context())", default_timeout=60)
    for key, value in settings.items():
        page.session_state[key] = value
    return page.run()


def test_race_card_equals_reproduce_exactly():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()  # opens on the Race card at P=680, h=1
    assert not app.exception and app.title[0].value == TITLES["race_card"]
    expected = reproduce.all_results(engine.load_cache(), 680)["Full sample", 1]
    dm = expected["dm"]
    shown = pd.concat([table.value for table in app.dataframe], ignore_index=True)
    assert len(app.dataframe) == 2 and len(shown) == len(dm) == 10
    code = {name: key for key, name in {**ui.NAMES, "arima_rival": "ARIMA (rival)"}.items()}
    loss_code = {name: key for key, name in ui.LOSSES.items()}
    for i, row in shown.iterrows():  # both tables list the comparisons in the same order
        model, benchmark = code[row["Model"]], code[row["Benchmark"]].removesuffix("_rival")
        loss = loss_code[row["Loss"]]
        assert (model, benchmark) == (dm.loc[i, "model"], dm.loc[i, "benchmark"])
        assert row["DM\\*"] == dm.loc[i, "dm_star"] and row["p-value"] == dm.loc[i, "p_value"]
        losses = expected["mean_race" if i < 6 else "variance_race"][loss]
        assert (row["Model loss"], row["Benchmark loss"]) == (losses[model], losses[benchmark])
        assert row["Significant at 5%"] == ("yes" if dm.loc[i, "p_value"] < 0.05 else "no")
        ratios = expected["ratios"].set_index(["model", "benchmark", "loss"])
        if benchmark != "arima":  # reproduce.py prints no ratio for OLS against ARIMA
            assert (row["Ratio"], row["Reading"]) == tuple(ratios.loc[(model, benchmark, loss), ["ratio", "label"]])


@pytest.mark.parametrize("settings", SETTINGS)
@pytest.mark.parametrize("name", PAGES)
def test_every_page_runs(name, settings):
    page = run_page(name, settings)
    assert not page.exception and not page.error
    assert page.title[0].value == TITLES.get(name, name.replace("_", " ").capitalize())


def test_missing_cache_shows_the_rebuild_command(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "CACHE_DIR", tmp_path)
    ui.cached_cache.clear()
    page = run_page("race_card", {})
    assert not page.exception and not page.dataframe
    assert "missing or out of date" in page.error[0].value
    assert page.code[0].value == "python -m src.engine --build-cache"


@pytest.mark.parametrize("ratio, p, starts", [
    (0.9, 0.01, "GARCH beats EWMA 0.94 on QLIKE only: "), (0.9, 0.05, "GARCH does not beat EWMA 0.94: "),
    (1.1, 0.01, "GARCH does not beat EWMA 0.94: ")])
def test_a_win_is_claimed_only_if_better_and_significant(ratio, p, starts):
    row = {"model": "garch", "benchmark": "ewma", "loss": "qlike", "ratio": ratio, "p_value": p}
    assert ui.verdict(pd.DataFrame([row]), "garch", "ewma").startswith(starts)


@pytest.mark.parametrize("settings, race1, race2", [
    ({}, "The zero forecast wins", "No significant winner"),
    ({"P": 250}, "No significant winner", "No significant winner"),
    ({"P": 250, "var_bench": "ewma"}, "No significant winner", "GARCH beats EWMA 0.94 on QLIKE only"),
    ({"P": 500}, "The zero forecast beats ARIMA on MAE only", "No significant winner"),
    ({"h": 5}, "The zero forecast beats OLS on RMSE only", "No significant winner"),
    ({"drop_fern": True}, "The zero forecast wins", "No significant winner")])
def test_headlines_follow_the_settings(settings, race1, race2):
    page = run_page("race_card", settings)
    assert [h.value for h in page.header] == [race1, race2]


def test_race_card_text_names_the_selected_benchmark():
    for code, name, nothing in (("roll21", "the 21-day variance", "and the last 21 days' volatility."),
                                ("ewma", "EWMA 0.94", "counts recent days most (EWMA 0.94).")):
        page = run_page("race_card", {"var_bench": code})
        subtitle = page.main.markdown[0].value
        assert subtitle.startswith("Doing nothing means forecasting no change in the price (a zero return) and ")
        assert subtitle.endswith(nothing)
        assert any(f"GARCH vs {name}: smallest p-value" in m.value for m in page.markdown)


def test_racetrack_shows_the_scoreboard():
    board = evaluation.scoreboard(engine.slice_eval(engine.load_cache(), 680)[1], 1, "roll21")["mean"]
    lanes = ui.mean_lanes(board)
    assert [(x["label"], x["shown"], x["verdict"]) for x in lanes] == [
        ("OLS, RMSE", "3.0% higher", "behind but not significant"), ("OLS, MAE", "2.4% higher", "significantly behind"),
        ("ARIMA, RMSE", "2.7% higher", "behind but not significant"), ("ARIMA, MAE", "4.7% higher", "significantly behind")]
    track = next(h.value for h in run_page("race_card", {}).html if 'class="track"' in h.value)
    for lane in lanes:
        assert f"{lane['shown']} <small>{lane['verdict']}</small>" in track


def headline_for(*results):
    """race_headline for OLS and ARIMA against zero. results: (model, loss, ratio, p) tuples."""
    rows = [{"model": m, "benchmark": "zero", "loss": loss, "ratio": ratio, "p_value": p} for m, loss, ratio, p in results]
    return ui.race_headline(pd.DataFrame(rows), ["ols", "arima"], "zero")[0]


def test_headline_never_claims_a_win_without_significance():
    assert headline_for(("ols", "mae", 0.5, 0.05), ("arima", "mae", 2.0, 0.05)) == "no significant winner"
    assert headline_for(("ols", "mae", 0.9, 0.01), ("arima", "mae", 1.1, 0.01)) == "a split result"
    assert headline_for(("ols", "mae", 0.9, 0.01), ("arima", "rmse", 0.9, 0.01)) == "OLS and ARIMA beat the zero forecast"
    assert headline_for(("ols", "mae", 1.1, 0.01), ("arima", "rmse", 1.1, 0.01)) == "the zero forecast wins"


@pytest.mark.parametrize("lead, p, words", [
    (5, 0.2, "ahead but not significant"), (5, 0.01, "significantly ahead"), (-5, 0.05, "behind but not significant"),
    (-5, 0.01, "significantly behind"), (0, float("nan"), "benchmark")])
def test_standing_in_words(lead, p, words):
    assert ui.standing_text({"lead": lead, "p_value": p}) == words


@pytest.mark.parametrize("race", list(views.RACES))
@pytest.mark.parametrize("var_bench", ["roll21", "ewma"])
@pytest.mark.parametrize("settings", [{}, {"P": 250, "h": 5}, {"P": 820, "h": 5, "drop_fern": True}])
def test_replay_table_equals_evaluation(race, var_bench, settings):
    page = run_page("race_replay", {**settings, "race": race, "var_bench": var_bench})
    other = {"roll21": "ewma", "ewma": "roll21"}[var_bench]
    runners, benchmark = (["garch", other], var_bench) if "QLIKE" in race else (["ols", "arima", "rollmean"], "zero")
    measure = "qlike" if "QLIKE" in race else "mae" if "absolute" in race else "rmse"
    assert views.race_setup(race, var_bench)[:3] == (runners, benchmark, measure)
    h = settings.get("h", 1)
    part = engine.slice_eval(engine.load_cache(), settings.get("P", 680), settings.get("drop_fern", False))[h]
    expected = evaluation.standings(part, h, runners, benchmark, measure)
    shown = page.dataframe[0].value
    assert list(shown["Forecast"]) == [ui.NAMES[m] for m in expected["model"]]
    assert list(shown.iloc[:, 3]) == list(expected["lead"])
    pd.testing.assert_series_equal(shown["p-value"], expected["p_value"], check_names=False)
    named = any(f"The benchmark is {ui.IN_TEXT[benchmark]}" in m.value for m in page.markdown)
    assert named == ("QLIKE" in race)


WHY, REMINDER = "Why is ", "A lead during the race is not a significant win"


@pytest.mark.parametrize("rows, starts", [
    ([("ols", -500, 0.2), ("rollmean", -9, 0.01)], "Why is OLS further behind but not significantly, while the rolling mean"),
    ([("ols", -9, 0.2), ("rollmean", -500, 0.01)], REMINDER),  # the bigger gap is the significant one: no puzzle
    ([("ols", -500, 0.2), ("rollmean", -9, 0.05)], REMINDER),  # nothing is significant
    ([("ols", -500, 0.01), ("rollmean", -9, 0.01)], REMINDER),
    ([("ols", 500, 0.2), ("rollmean", -9, 0.01)], REMINDER)])  # ahead, not behind
def test_significance_note_explains_only_when_needed(rows, starts):
    table = pd.DataFrame([*rows, ("zero", 0, float("nan"))], columns=["model", "lead", "p_value"])
    assert ui.significance_note(table).startswith(starts)


@pytest.mark.parametrize("race, starts", [("Race 1: returns, squared loss", WHY), ("Race 2: variance, QLIKE", REMINDER)])
def test_replay_page_shows_the_right_note(race, starts):
    page = run_page("race_replay", {"race": race})
    shown = [m.value.removeprefix(":small[:gray[") for m in page.markdown]
    assert [text.startswith(starts) for text in shown].count(True) == 1
    assert not any(text.startswith(REMINDER if starts == WHY else WHY) for text in shown)
