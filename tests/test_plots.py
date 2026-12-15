"""The chart template and event markers, and the theme's font files."""
import tomllib

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import pytest

from src import plots
from src.data import ROOT


def test_template_is_the_default():
    assert pio.templates.default == "horserace"
    layout = go.Figure().layout.template.layout
    assert layout.hovermode == "x unified"
    assert layout.font.family.startswith("IBM Plex Sans")


def test_benchmarks_are_slate_and_never_solid():
    for name in ("zero", "rollmean", "roll21", "ewma"):
        assert plots.LINES[name]["color"] == "#5B6770" and plots.LINES[name]["dash"] != "solid"
    for name in ("ols", "arima", "garch"):
        assert plots.LINES[name]["color"] != "#5B6770" and plots.LINES[name]["dash"] == "solid"


def test_add_events_marks_only_events_inside_the_dates_plotted():
    days = pd.bdate_range("2024-01-12", "2026-11-30")  # starts exactly on an event
    fig = plots.add_events(go.Figure(go.Scatter(x=days, y=[0] * len(days))))
    labels = [a.text for a in fig.layout.annotations]
    assert labels == ["January 2024 cold snap", "January 2025 cold snap", "Winter Storm Fern"]
    assert [str(s.x0)[:10] for s in fig.layout.shapes] == ["2024-01-12", "2025-01-17", "2026-01-23"]
    with pytest.raises(ValueError, match="add the data"):
        plots.add_events(go.Figure())


def test_every_font_in_the_theme_exists():
    config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert config["server"]["enableStaticServing"] is True
    assert len(config["theme"]["fontFaces"]) == 4
    for face in config["theme"]["fontFaces"]:
        assert (ROOT / face["url"].removeprefix("app/")).is_file()
