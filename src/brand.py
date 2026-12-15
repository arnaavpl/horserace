"""The site's drawings and HTML: masthead, asset glyphs, racetrack and game scoreboard, shown with st.html.

Nothing is calculated here: values arrive finished from src.data, src.evaluation and src.game. st.html removes inline
<svg>, so each drawing is embedded as an image (see `image`). Sizes, type and motion are in static/app.css.
"""
import base64
from html import escape

import numpy as np

from src.plots import ASSET_COLOURS, BACKGROUND, RUNNER_NUMBERS

TICKER = "#0F1A22"  # background of the ticker
ON_DARK = {"hh": "#8DB8FF", "wti": "#DDA6EE", "usd": "#74D6D0"}  # asset colours, lightened for dark backgrounds
MODEL_ON_DARK = {"ols": "#F2B33D", "arima": "#D99A4E", "rollmean": "#AEBBC4", "garch": "#F2B33D"}
ASSETS = {"hh": ("Henry Hub gas", "USD per MMBtu"), "wti": ("WTI oil", "USD per barrel"),
          "usd": ("US dollar index", "")}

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
# Seven-segment digits on a 40 x 76 grid: the shape of each segment, and the segments lit for each digit
SEGMENTS = {"a": "M8 4h24l-5 6H13z", "b": "M35 7l-6 5v19l6 5z", "c": "M35 40l-6 5v19l6 5z", "d": "M8 72h24l-5-6H13z",
            "e": "M5 40l6 5v19l-6 5z", "f": "M5 7l6 5v19l-6 5z", "g": "M9 38l4-3.5h14l4 3.5-4 3.5H13z"}
LIT = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc",
       "8": "abcdefg", "9": "abcdfg"}


def image(svg, css_class="", alt=""):
    """An <img> tag holding an SVG drawing. An empty alt marks it as decoration for screen readers."""
    svg = svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    data = base64.b64encode(svg.encode()).decode()
    return f'<img class="{css_class}" alt="{alt}" src="data:image/svg+xml;base64,{data}">'


def glyph(asset, size=34, dark=False):
    """The asset's symbol: flame (gas), barrel (oil) or banknote (dollar). Always shown beside the asset's name."""
    ink, hole = (ON_DARK[asset], TICKER) if dark else (ASSET_COLOURS[asset], BACKGROUND)
    shape = GLYPHS[asset].replace("INK", ink).replace("HOLE", hole)
    return image(f'<svg viewBox="0 0 48 48" width="{size}" height="{size}">{shape}</svg>', "glyph")


def signed(value, decimals):
    """A number with its sign and a true minus."""
    return f"{value:+,.{decimals}f}".replace("-", "−")


def price_path(prices, width=1200, height=150, points=230):
    """SVG path of a price series, scaled to its own lowest and highest value.

    Each point is the most extreme price of about 12 trading days, so that one-day spikes stay visible.
    """
    blocks = np.array_split(prices.dropna().to_numpy(), points)
    kept = np.array([b[np.argmax(np.abs(b - np.median(b)))] for b in blocks])
    y = height - 4 - (kept - kept.min()) / (kept.max() - kept.min()) * (height - 8)
    x = np.linspace(0, width, points)
    curve = "".join(f"Q{x[i]:.0f} {y[i]:.1f} {(x[i] + x[i + 1]) / 2:.1f} {(y[i] + y[i + 1]) / 2:.1f}"
                    for i in range(1, points - 1))
    return f"M{x[0]:.0f} {y[0]:.1f}{curve}L{x[-1]:.0f} {y[-1]:.1f}"


def _quote(df, asset):
    """One ticker entry: name, last price and last daily log return in %."""
    name, unit = ASSETS[asset]
    change = df[f"r_{asset}"].iloc[-1]
    shape = "M0 8L5 0L10 8z" if change > 0 else "M0 0L5 8L10 0z" if change < 0 else "M0 3h10v2H0z"
    arrow = image(f'<svg viewBox="0 0 10 8" width="10" height="8"><path d="{shape}" fill="{BACKGROUND}"/></svg>')
    return (f'<li>{glyph(asset, dark=True)}<div><span class="name">{name}<span class="unit">{unit and f", {unit}"}</span></span>'
            f'<span class="value">{df[f"{asset}_price"].iloc[-1]:.2f}</span>'
            f'<span class="change">{arrow} {signed(change, 2)}%</span></div></li>')


def masthead(df):
    """Site name, the three real price paths and the ticker. df: the frame from src.data.load."""
    lines = "".join(f'<path d="{price_path(df[f"{a}_price"])}" stroke="{ON_DARK[a]}" fill="none" stroke-width="2.5" '
                    'stroke-linejoin="round" vector-effect="non-scaling-stroke"/>' for a in ("usd", "wti", "hh"))
    band = image(f'<svg viewBox="0 0 1200 150" preserveAspectRatio="none" width="1200" height="150">{lines}</svg>', "band")
    last = df.index[-1]
    return (f'<div class="mast" role="banner"><p class="site">The Henry Hub Horserace</p>{band}'
            f'<p class="years"><span>{df.index[0].year}</span><span class="what">gas, oil and dollar prices, each on its own '
            f'scale</span><span>{last.year}</span></p><div class="ticker"><p>Snapshot <br>{last.day} {last:%b %Y}</p>'
            f'<ul>{"".join(_quote(df, a) for a in ASSETS)}</ul></div></div>')


def kicker(number, text, asset=None):
    """The small line above a section heading: its number, or an asset's glyph, and a short label."""
    mark = glyph(asset) if asset else f"<b>{number}</b>"
    return f'<p class="kicker {asset or ""}">{mark}{escape(text)}</p>'


def track(lanes, benchmark):
    """A still racetrack with a chequered post at the benchmark.

    lanes: dicts with model, label, lead (position; above 0 is ahead), shown (the lead as text) and verdict.
    """
    low, high = min(0, *(x["lead"] for x in lanes)), max(0, *(x["lead"] for x in lanes))
    pad = 0.14 * ((high - low) or 1)
    post = 100 * (pad - low) / (high - low + 2 * pad)
    rows = ""
    for lane in lanes:
        at = 100 * (lane["lead"] - low + pad) / (high - low + 2 * pad)
        rows += (f'<div class="lane"><span class="who">{lane["label"]}</span><div class="run">'
                 f'<i class="post" style="left:{post:.2f}%"></i><i class="trail {lane["model"]}" '
                 f'style="left:{min(at, post):.2f}%;width:{abs(at - post):.2f}%"></i>'
                 f'<b class="runner {lane["model"]}" style="left:{at:.2f}%">{RUNNER_NUMBERS[lane["model"]]}</b></div>'
                 f'<span class="lead">{lane["shown"]} <small>{lane["verdict"]}</small></span></div>')
    return (f'<div class="track">{rows}<div class="finish"><span style="left:clamp(56px,{post:.2f}%,calc(100% - 56px))">'
            f'{benchmark}</span></div></div>')


def digits(number, height, colour=BACKGROUND):
    """A whole number as two seven-segment digits."""
    cells = ""
    for i, digit in enumerate(f"{int(number):2d}"):
        paint = {k: f'fill="{colour}"' if k in LIT.get(digit, "") else 'fill="#FFF" fill-opacity=".09"' for k in SEGMENTS}
        cells += f'<g transform="translate({44 * i} 0)">' + "".join(
            f'<path d="{SEGMENTS[k]}" {paint[k]}/>' for k in SEGMENTS) + "</g>"
    return image(f'<svg viewBox="0 0 84 76" width="{84 * height / 76:.0f}" height="{height}">{cells}</svg>', "digits",
                 str(int(number)))


def _weather():
    """Still rain and a lightning bolt for Storm mode."""
    drops = "".join(f'<path d="M{x * 41 % 1200} {x * 67 % 400}l-9 26" stroke="{ON_DARK["hh"]}" '
                    f'stroke-opacity="{0.1 + 0.05 * (x % 4):.2f}" stroke-width="2"/>' for x in range(130))
    bolt = f'<svg viewBox="0 0 40 60"><path d="M24 0L4 34h13L12 60 36 22H22z" fill="{ON_DARK["wti"]}"/></svg>'
    return (image(f'<svg viewBox="0 0 1200 400" preserveAspectRatio="xMidYMid slice">{drops}</svg>', "rain")
            + image(bolt, "bolt"))


def arcade(board, won, status, rounds, storm):
    """The game's scoreboard panel. board: src.game.scoreboard; won: the player's points (0 to 2) in each round played."""
    you = board.loc["you"]
    pips = "".join(f'<i class="won{won[i]}"></i>' if i < len(won) else "<i></i>" for i in range(rounds))

    def rivals(column, models):
        cells = "".join(f'<li>{name}{digits(board.loc[m, column], 44, MODEL_ON_DARK[m])}</li>' for m, name in models.items())
        return (f'<div class="rivals"><p>{column.capitalize()} <span>you {int(you[column])}</span></p>'
                f'<ul>{cells}</ul></div>')
    return (f'<div class="arcade{" storm" if storm else ""}">{_weather() if storm else ""}<div class="status"><b>{status}</b>'
            f'<span class="pips">{pips}</span><em>{"Storm" if storm else "Normal"} mode</em></div><div class="scores">'
            f'<div>You{digits(you["points"], 112)}<em>of {2 * len(won)} points</em></div>'
            f'<div>Streak{digits(you["current_streak"], 64)}<em>best {int(you["best_streak"])}</em></div>'
            + rivals("direction", {"ols": "OLS", "arima": "ARIMA", "rollmean": "Rolling mean"})
            + rivals("regime", {"garch": "GARCH"}) + "</div></div>")
