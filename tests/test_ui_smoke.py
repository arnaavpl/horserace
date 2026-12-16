"""Smoke test: the app and each of its 8 pages open with no exception."""
import pytest
from streamlit.testing.v1 import AppTest

from src.data import ROOT

PAGES = ["views.race_card", "views.race_replay", "views.data", "views.models", "views.mean_race", "views.volatility_race",
         "views.method", "game_page.beat_the_model"]


@pytest.mark.parametrize("page", PAGES)
def test_page_opens_without_exception(page):
    module = page.split(".")[0]
    app = AppTest.from_string(f"from src import ui, {module}\n{page}(ui.context())", default_timeout=60).run()
    assert not app.exception
    assert app.title, "every page has a title"


def test_whole_app_opens_on_the_race_card():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
