"""The top bar, ticker, glyphs and racetrack show the frozen data, and their colours are readable."""
import base64
import re
import tomllib

import pytest
import streamlit  # noqa: F401 (loaded before src.plots, as in app.py, because it also sets a default chart template)

from src import brand, game, plots
from src.data import ROOT, load

THEME = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]


def contrast(a, b):
    """WCAG contrast ratio of two #RRGGBB colours."""
    def light(colour):
        parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        parts = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]
    high, low = sorted((light(a), light(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def drawings(html):
    """The SVG source of every embedded drawing."""
    return [base64.b64decode(x).decode() for x in re.findall(r'base64,([^"]+)', html)]


def test_ticker_shows_the_last_frozen_prices_and_returns():
    df = load()
    html = brand.ticker(df)
    assert "Henry Hub <b>Horserace</b>" in brand.top_bar() and "30 Nov 2026" in html
    for asset in ("hh", "wti", "usd"):
        assert f'{df[f"{asset}_price"].iloc[-1]:.2f}' in html
        assert f"{brand.signed(df[f'r_{asset}'].iloc[-1], 2)}%" in html


def test_drawings_are_embedded_because_streamlit_removes_inline_svg():
    html = brand.top_bar() + brand.ticker(load()) + "".join(brand.glyph(a) for a in brand.ASSETS)
    assert "<svg" not in html and "http" not in html
    assert len(drawings(html)) == 13 and all(d.startswith("<svg xmlns=") for d in drawings(html))


def test_scoreboard_shows_the_scores_as_text():
    call = {"you": ("Up", "Wild"), "ols": ("Up", None), "arima": ("Down", None), "rollmean": ("Up", None),
            "garch": (None, "Wild")}
    html = brand.arcade(game.scoreboard([(("Up", "Wild"), call)]), [2], "Round 1 of 10", 10, True)
    assert "<p>Your score</p><b>2</b>" in html and 'class="arcade storm"' in html
    assert '<li class="ols">OLS<b>1</b>' in html and '<li class="arima">ARIMA<b>0</b>' in html


def test_text_colours_meet_wcag_aa():
    for colour in [*plots.ASSET_COLOURS.values(), *plots.MODEL_COLOURS.values(), plots.TEXT, plots.MUTED, brand.GREEN, brand.RED]:
        for dark in (plots.PAGE, plots.BACKGROUND, "#0E141B", brand.STORM):  # page, panel, sidebar, Storm mode
            assert contrast(colour, dark) >= 4.5, (colour, dark)
    for style in plots.LINES.values():  # numbers on the runners
        assert contrast(plots.PAGE, style["color"]) >= 4.5
    assert contrast("#FFFFFF", plots.EDGE) >= 4.5  # numbers on the event flags
    assert contrast(THEME["primaryColor"], THEME["secondaryBackgroundColor"]) >= 4.5
    assert contrast(THEME["dataframeHeaderTextColor"], THEME["dataframeHeaderBackgroundColor"]) >= 4.5


def test_control_edges_meet_wcag_aa():
    for dark in (plots.PAGE, plots.BACKGROUND, "#0E141B", brand.STORM):
        assert contrast(plots.EDGE, dark) >= 3


def test_theme_stylesheet_and_drawings_share_one_palette():
    css = (ROOT / "static" / "app.css").read_text(encoding="utf-8")
    for name, colour in {"page": plots.PAGE, "panel": plots.BACKGROUND, "line": plots.GRID, "edge": plots.EDGE, "text": plots.TEXT,
                         "muted": plots.MUTED, "win": brand.GREEN, "loss": brand.RED, "storm": brand.STORM,
                         "side": THEME["sidebar"]["backgroundColor"], **plots.MODEL_COLOURS}.items():
        assert f"--{name}: {colour};" in css
    assert (THEME["backgroundColor"], THEME["secondaryBackgroundColor"]) == (plots.PAGE, plots.BACKGROUND)
    assert (THEME["textColor"], THEME["grayTextColor"], THEME["borderColor"]) == (plots.TEXT, plots.MUTED, plots.GRID)


def test_asset_colours_are_never_model_or_benchmark_colours():
    assert not set(plots.ASSET_COLOURS.values()) & {style["color"] for style in plots.LINES.values()}


def test_stylesheet_keeps_to_its_limits():
    css = (ROOT / "static" / "app.css").read_text(encoding="utf-8")
    assert len(css.splitlines()) <= 250 and "url(" not in css and "@import" not in css
    assert css.count("animation:") == 1  # the only animation sits inside the reduced-motion guard
    assert css.index("@media (prefers-reduced-motion: no-preference)") < css.index("animation:")


@pytest.mark.parametrize("leads", [(0.0, 0.0), (-3.0, 2.0), (1.0, 5.0)])
def test_runners_stay_on_the_right_side_of_the_post(leads):
    lanes = [{"model": m, "label": m, "lead": x, "shown": "", "verdict": ""}
             for m, x in zip(("ols", "arima"), leads, strict=True)]
    html = brand.track(lanes, "Zero forecast")
    post = float(re.search(r'class="post" style="left:([\d.]+)%', html)[1])
    for lead, at in zip(leads, re.findall(r'class="runner \w+" style="left:([\d.]+)%', html), strict=True):
        assert 0 < float(at) < 100 and (float(at) > post) == (lead > 0) and (float(at) < post) == (lead < 0)
