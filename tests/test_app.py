"""The app's pages run without errors, and the Race card shows the same numbers as reproduce.py."""
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import reproduce
from src import engine, ui
from src.data import ROOT

PAGES = ["race_card", "data", "models", "mean_race", "volatility_race", "method"]
SETTINGS = [{}, {"P": 250, "h": 5, "var_bench": "ewma"}, {"P": 820, "h": 5, "drop_fern": True}]


def run_page(name, settings):
    """Run one page with the given sidebar values."""
    page = AppTest.from_string(f"from src import ui, views\nviews.{name}(ui.context())", default_timeout=60)
    for key, value in settings.items():
        page.session_state[key] = value
    return page.run()


def test_race_card_equals_reproduce_exactly():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()  # opens on the Race card at P=680, h=1
    assert not app.exception and app.title[0].value == "Race card"
    expected = reproduce.all_results(engine.load_cache(), 680)["Full sample", 1]
    dm = expected["dm"]
    shown = pd.concat([table.value for table in app.table], ignore_index=True)
    assert len(app.table) == 2 and len(shown) == len(dm) == 10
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
    assert page.title[0].value.lower().replace(" ", "_") == name


def test_missing_cache_shows_the_rebuild_command(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "CACHE_DIR", tmp_path)
    ui.cached_cache.clear()
    page = run_page("race_card", {})
    assert not page.exception and not page.table
    assert "missing or out of date" in page.error[0].value
    assert page.code[0].value == "python -m src.engine --build-cache"


@pytest.mark.parametrize("ratio, p, starts", [
    (0.9, 0.01, "GARCH beats EWMA 0.94 on QLIKE only: "), (0.9, 0.05, "GARCH does not beat EWMA 0.94: "),
    (1.1, 0.01, "GARCH does not beat EWMA 0.94: ")])
def test_a_win_is_claimed_only_if_better_and_significant(ratio, p, starts):
    row = {"model": "garch", "benchmark": "ewma", "loss": "qlike", "ratio": ratio, "p_value": p}
    assert ui.verdict(pd.DataFrame([row]), "garch", "ewma").startswith(starts)
