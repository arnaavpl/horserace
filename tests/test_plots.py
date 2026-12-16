"""The chart template and event markers, and the theme's font files."""
import tomllib

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import pytest
import streamlit  # noqa: F401 (loaded before src.plots, as in app.py, because it also sets a default chart template)

from src import engine, plots, views
from src.data import ROOT
from src.evaluation import cumulative_gap
from src.ui import NAMES


def test_template_is_the_default():
    assert pio.templates.default == "horserace"
    layout = go.Figure().layout.template.layout
    assert layout.hovermode == "x unified"
    assert layout.font.family.startswith("Geist")


def test_benchmarks_are_muted_and_never_solid():
    for name in ("zero", "rollmean", "roll21", "ewma"):
        assert plots.LINES[name]["color"] == "#8B95A5" and plots.LINES[name]["dash"] != "solid"
    for name in ("ols", "arima", "garch"):
        assert plots.LINES[name]["color"] != "#8B95A5" and plots.LINES[name]["dash"] == "solid"


def test_add_events_marks_only_events_inside_the_dates_plotted():
    days = pd.bdate_range("2024-01-12", "2026-11-30")  # starts exactly on an event
    fig = plots.add_events(go.Figure(go.Scatter(x=days, y=[0] * len(days))))
    assert [a.text for a in fig.layout.annotations] == ["<b>5</b>", "<b>6</b>", "<b>7</b>"]
    assert plots.flag_key(fig) == "Flags: 5 January 2024 cold snap, 6 January 2025 cold snap, 7 Winter Storm Fern."
    assert [str(s.x0)[:10] for s in fig.layout.shapes if s.ysizemode != "pixel"] == ["2024-01-12", "2025-01-17", "2026-01-23"]
    with pytest.raises(ValueError, match="add the data"):
        plots.add_events(go.Figure())


def test_every_font_in_the_theme_exists():
    config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert config["server"]["enableStaticServing"] is True
    assert len(config["theme"]["fontFaces"]) == 4
    for face in config["theme"]["fontFaces"]:
        assert (ROOT / face["url"].removeprefix("app/")).is_file()


@pytest.mark.parametrize("P, h, drop_fern", [(680, 1, False), (250, 5, False), (820, 1, True)])
@pytest.mark.parametrize("var_bench", ["roll21", "ewma"])
@pytest.mark.parametrize("race", list(views.RACES))
def test_replay_positions_equal_the_cumulative_totals(race, var_bench, P, h, drop_fern):
    runners, benchmark, measure, _ = views.race_setup(race, var_bench)
    part = engine.slice_eval(engine.load_cache(), P, drop_fern)[h]
    fig = plots.replay_fig(part, NAMES, runners, benchmark, measure, "lead")
    assert len(fig.frames) == len(fig.layout.sliders[0].steps) == 60
    assert fig.layout.sliders[0].steps[-1].label == f"{part['target_date'].iloc[-1]:%d %b %Y}"
    for lane, runner in enumerate(runners):
        total = cumulative_gap(part, runner, benchmark, measure)
        assert fig.frames[-1].data[lane].x[1] == -total.iloc[-1]  # ahead means a smaller total loss
        assert fig.frames[0].data[lane].x[1] == -total.iloc[0]
        assert fig.data[lane].line.color == plots.LINES[runner]["color"]
        assert fig.data[lane].text[1] == f"<b>{plots.RUNNER_NUMBERS[runner]}</b>"


def test_replay_names_each_event_as_it_passes_and_skips_excluded_days():
    def shown(drop_fern):
        part = engine.slice_eval(engine.load_cache(), 680, drop_fern)[1]
        fig = plots.replay_fig(part, NAMES, ["ols"], "zero", "rmse", "lead")
        texts = [(frame.data[-1].text[0], pd.to_datetime(step.label))
                 for frame, step in zip(fig.frames, fig.layout.sliders[0].steps, strict=True)]
        return {name: min(d for text, d in texts if text == name) for name, _ in texts if name != " "}
    events = pd.read_csv(plots.EVENTS_CSV, parse_dates=["date"]).set_index("event")["date"]
    full = shown(False)
    assert "Winter Storm Fern" in full and "Winter Storm Fern" not in shown(True)
    for name, first_shown in full.items():
        assert 0 <= (first_shown - events[name]).days <= 25  # never early, at most one frame late


def test_replay_shows_each_lead_and_the_verdict_only_on_the_last_day():
    part = engine.slice_eval(engine.load_cache(), 680, False)[1]
    verdicts = {"ols": "behind but not significant", "arima": "significantly behind"}
    fig = plots.replay_fig(part, NAMES, list(verdicts), "zero", "rmse", "lead", verdicts)
    first, last = fig.frames[0].data[2].text, fig.frames[-1].data[2].text
    assert all("significant" not in text for text in first)
    for text, runner in zip(last, verdicts, strict=True):
        lead = -cumulative_gap(part, runner, "zero", "rmse").iloc[-1]
        assert f"{lead:+,.1f}".replace("-", "−") in text and verdicts[runner] in text
