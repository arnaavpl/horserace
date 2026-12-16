"""The site's drawings and HTML: top bar, ticker, asset glyphs, racetrack and game scoreboard, shown with st.html.

Nothing is calculated here: values arrive finished from src.data, src.evaluation and src.game. st.html removes inline
<svg>, so each drawing is embedded as an image (see `image`). Sizes, type and motion are in static/app.css.
"""
import base64
from html import escape

import numpy as np
import streamlit as st

from src.plots import ASSET_COLOURS, BACKGROUND, MUTED, RUNNER_NUMBERS, TEXT

GREEN, RED = "#22C55E", "#EF4444"  # always beside the word "significant" or a signed change, never alone
STORM = "#2A1418"  # scoreboard background in Storm mode
SPARK_DAYS = 60  # trading days in each ticker sparkline
ASSETS = {"hh": ("HH", "Henry Hub gas", "USD/MMBtu"), "wti": ("WTI", "WTI oil", "USD/barrel"),
          "usd": ("USD", "US dollar index", "index")}

# Original shapes on a 48-unit grid. INK is the asset colour, HOLE the background showing through
GLYPHS = {
    "hh": '<path d="M24 3c3 8 13 14 13 27a13 13 0 0 1-26 0c0-6 3-9 5-13 1 4 3 5 4 6 2-6 1-13 4-20z" fill="INK"/>'
          '<path d="M24 26c2 4 6 6 6 11a6 6 0 0 1-12 0c0-4 4-6 6-11z" fill="HOLE"/>',
    "wti": '<path d="M11 8c0-3 26-3 26 0 4 10 4 22 0 32 0 3-26 3-26 0-4-10-4-22 0-32z" fill="INK"/>'
           '<path d="M10 15.5c8 2 20 2 28 0M10 32.5c8 2 20 2 28 0" fill="none" stroke="HOLE" stroke-width="2.5"/>'
           '<path d="M24 17.5c2.5 4 4 5 4 7.5a4 4 0 0 1-8 0c0-2.5 1.5-3.5 4-7.5z" fill="HOLE"/>',
    "usd": '<path d="M3 11h42v26H3z" fill="INK"/><circle cx="24" cy="24" r="10" fill="HOLE"/>'
           '<path d="M28.5 20c-1-2-8-3-8 1 0 4 8 2 8 6 0 4-8 3-9 .5M24 15.5v17" fill="none" stroke="INK" stroke-width="2.6"/>'
           '<path d="M8 16h4M36 32h4" stroke="HOLE" stroke-width="2.5"/>',
}


def image(svg, css_class="", alt=""):
    """An <img> tag holding an SVG drawing. An empty alt marks it as decoration for screen readers."""
    svg = svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    data = base64.b64encode(svg.encode()).decode()
    return f'<img class="{css_class}" alt="{alt}" src="data:image/svg+xml;base64,{data}">'


def glyph(asset, size=20):
    """The asset's symbol: flame (gas), barrel (oil) or banknote (dollar). Always shown beside the asset's name."""
    shape = GLYPHS[asset].replace("INK", ASSET_COLOURS[asset]).replace("HOLE", BACKGROUND)
    return image(f'<svg viewBox="0 0 48 48" width="{size}" height="{size}">{shape}</svg>', "glyph")


def signed(value, decimals):
    """A number with its sign and a true minus."""
    return f"{value:+,.{decimals}f}".replace("-", "−")


def top_bar():
    """The mark (three lanes ending at a chequered post) and the wordmark."""
    lanes = "".join(f'<path d="M2 {y}H{x}" stroke="{TEXT}" stroke-width="3" stroke-linecap="round"/>'
                    f'<circle cx="{x}" cy="{y}" r="3" fill="{TEXT}"/>' for x, y in ((14, 6), (9, 14), (12, 22)))
    post = "".join(f'<path d="M{20 + 3 * (i % 2)} {2 + 3 * i}h3v3h-3z" fill="{TEXT}"/>' for i in range(8))
    mark = image(f'<svg viewBox="0 0 28 28" width="28" height="28">{lanes}{post}</svg>', "mark")
    return f'<div class="topbar" role="banner">{mark}<span class="wordmark">The Henry Hub <b>Horserace</b></span></div>'


def sparkline(prices, colour, width=96, height=28):
    """A small line of the last SPARK_DAYS prices, scaled to its own lowest and highest value."""
    kept = prices.dropna().to_numpy()[-SPARK_DAYS:]
    y = height - 3 - (kept - kept.min()) / ((kept.max() - kept.min()) or 1) * (height - 6)
    points = " ".join(f"{a:.1f},{b:.1f}" for a, b in zip(np.linspace(1, width - 1, len(kept)), y, strict=True))
    return image(f'<svg viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
                 f'preserveAspectRatio="none"><polyline points="{points}" '
                 f'fill="none" stroke="{colour}" stroke-width="1.5" stroke-linejoin="round" '
                 'vector-effect="non-scaling-stroke"/></svg>', "spark")


def _quote(df, asset):
    """One ticker chip: code, last price, last daily log return in % and the sparkline."""
    code, name, unit = ASSETS[asset]
    change = df[f"r_{asset}"].iloc[-1]
    way, colour, shape = (("up", GREEN, "M0 8L5 0L10 8z") if change > 0 else ("down", RED, "M0 0L5 8L10 0z") if change < 0
                          else ("flat", MUTED, "M0 3h10v2H0z"))
    arrow = image(f'<svg viewBox="0 0 10 8" width="10" height="8"><path d="{shape}" fill="{colour}"/></svg>')
    return (f'<li>{glyph(asset)}<span class="code" title="{name}">{code}<small>{unit}</small></span>'
            f'<span class="value">{df[f"{asset}_price"].iloc[-1]:.2f}</span>'
            f'<span class="change {way}">{arrow} {signed(change, 2)}%</span>'
            f'{sparkline(df[f"{asset}_price"], ASSET_COLOURS[asset])}</li>')


def ticker(df):
    """The quote row. df: the frame from src.data.load. Changes are daily percent log returns."""
    last = df.index[-1]
    return (f'<div class="ticker"><p>Close <b>{last.day} {last:%b %Y}</b><small>change: 1-day log return · line: {SPARK_DAYS} days'
            f'</small></p><ul>{"".join(_quote(df, a) for a in ASSETS)}</ul></div>')


def label(text, asset=None):
    """The small uppercase label at the top of a panel, with the asset's glyph if there is one."""
    return f'<p class="label">{glyph(asset, 16) if asset else ""}{escape(text)}</p>'


def track(lanes, benchmark):
    """A still racetrack with a chequered finish line at the benchmark.

    lanes: dicts with model, label, lead (position; above 0 is ahead), shown (the lead as text) and verdict.
    """
    low, high = min(0, *(x["lead"] for x in lanes)), max(0, *(x["lead"] for x in lanes))
    pad = 0.14 * ((high - low) or 1)
    post = 100 * (pad - low) / (high - low + 2 * pad)
    rows = ""
    for lane in lanes:
        at = 100 * (lane["lead"] - low + pad) / (high - low + 2 * pad)
        tone = {"significantly ahead": " win", "significantly behind": " loss"}.get(lane["verdict"], "")
        rows += (f'<div class="lane"><span class="who">{lane["label"]}</span><div class="run">'
                 f'<i class="post" style="left:{post:.2f}%"></i><i class="trail {lane["model"]}" '
                 f'style="left:{min(at, post):.2f}%;width:{abs(at - post):.2f}%"></i>'
                 f'<b class="runner {lane["model"]}" style="left:{at:.2f}%">{RUNNER_NUMBERS[lane["model"]]}</b></div>'
                 f'<span class="lead{tone}">{lane["shown"]} <small>{lane["verdict"]}</small></span></div>')
    return (f'<div class="track">{rows}<div class="finish"><span style="left:clamp(56px,{post:.2f}%,calc(100% - 56px))">'
            f'{benchmark}</span></div></div>')


def arcade(board, won, status, rounds, storm):
    """The game's scoreboard panel. board: src.game.scoreboard; won: the player's points (0 to 2) in each round played."""
    you = board.loc["you"]
    pips = "".join(f'<i class="won{won[i]}"></i>' if i < len(won) else "<i></i>" for i in range(rounds))

    def rivals(column, models):
        cells = "".join(f'<li class="{m}">{name}<b>{int(board.loc[m, column])}</b></li>' for m, name in models.items())
        return (f'<div class="rivals"><p>{column.capitalize()} points</p><ul><li>You<b>{int(you[column])}</b></li>'
                f'{cells}</ul></div>')
    head = (f'<div class="arcade{" storm" if storm else ""}"><div class="status"><b>{status}</b>'
            f'<span class="pips">{pips}</span><em>{"Storm" if storm else "Normal"} mode</em></div>')
    if not won:  # nothing played yet: a prompt instead of nine zeros
        return head + "<p class=\"first\">Make your first call below: up or down, and how big.</p></div>"
    return (head + '<div class="scores">'
            f'<div class="you"><p>Your score</p><b>{int(you["points"])}</b><em>of {2 * len(won)} points</em></div>'
            f'<div class="you streak"><p>Streak</p><b>{int(you["current_streak"])}</b>'
            f'<em>best {int(you["best_streak"])}</em></div>'
            + rivals("direction", {"ols": "OLS", "arima": "ARIMA", "rollmean": "Rolling mean"})
            + rivals("regime", {"garch": "GARCH"}) + "</div></div>")


def equation(name, formula):
    """Show one LaTeX formula in a box keyed eq_<name>, which static/app.css scrolls sideways and left-aligns on a phone."""
    with st.container(key=f"eq_{name}"):
        st.latex(formula)
