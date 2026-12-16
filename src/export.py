"""Report pack, part 1: print-theme figures F1-F11 as PNG at 2x in out/figures/.

Run: python -m src.export   (this also builds the tables, numbers, slides and README; see src/export_tables.py
and src/export_slides.py). Every number comes from the saved cache and src.evaluation; this file only draws.
Units as in the app: returns in %, variances in %^2, QLIKE without a unit.
"""
import json
import textwrap

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from statsmodels.tsa.stattools import acf

from src import plots
from src.config import P_DEFAULT, P_MAX
from src.data import ROOT, load
from src.engine import load_cache, load_order, slice_eval
from src.evaluation import cumulative_gap

FIG_DIR = ROOT / "out" / "figures"
NAMES = {"ols": "OLS", "arima": "ARIMA", "garch": "GARCH", "zero": "Zero forecast", "rollmean": "Rolling mean",
         "roll21": "21-day variance", "ewma": "EWMA 0.94"}
# dark-theme colour -> print colour (white background, dark text; model colours darkened so that they read on white)
PRINT = {plots.BACKGROUND: "#FFFFFF", plots.PAGE: "#FFFFFF", plots.GRID: "#E5E7EB", plots.TEXT: "#111827",
         plots.MUTED: "#4B5563", plots.EDGE: "#6B7280", "#F2DC4B": "#B7791F", "#C58CFF": "#7C3AED",
         "#FF5FA8": "#C2185B", "#3BA3FF": "#1D6FB8", "#FF8A3D": "#C2570C", "#2FD08A": "#0E8F5F",
         plots.FONT: "Arial, Helvetica, sans-serif"}
# (file, caption suggestion) in report order; export_tables.write_readme prints them
FIGURES = [
    ("F01_hh_price_events", "Henry Hub spot price (USD/MMBtu, log scale), 2016-2026, with numbered market events."),
    ("F02_returns", "Daily percent log returns of Henry Hub, WTI oil and the US dollar index (scales differ by panel)."),
    ("F03_acf", "Autocorrelation of Henry Hub returns (left) and squared returns (right), lags 1-20, with 95% bands."),
    ("F04_design_timeline", ("Out-of-sample design: ARIMA order chosen on data to 2023-08-09, then a rolling 1,000-day "
                            "window; evaluation window of 820 targets, 680 by default.")),
    ("F05_forecast_vs_realised", "Return forecasts against realised returns, last 120 evaluation days, 1 day ahead."),
    ("F06_cum_squared_gap_h1", ("Cumulative squared-error differential, 1 day ahead. A rising line means the first "
                               "model is behind the second.")),
    ("F07_cum_absolute_gap_h1", "Cumulative absolute-error differential, 1 day ahead, same pairs as F06."),
    ("F08_variance_forecasts", ("Variance forecasts (GARCH, 21-day, EWMA 0.94) against squared returns, 1 day ahead, "
                               "log scale.")),
    ("F09_cum_qlike_gap_h1", ("Cumulative QLIKE differential of GARCH against both benchmarks, 1 day ahead; shaded: "
                             "Winter Storm Fern window.")),
    ("F10a_cum_squared_gap_h5", "As F06 for the 5-day horizon."),
    ("F10b_cum_qlike_gap_h5", "As F09 for the 5-day horizon."),
    ("F11_pipeline", "Data and evaluation pipeline from the pinned FRED snapshot to the app and reproduce.py."),
]


def _print(fig, height=None, width=1100):
    """Copy of fig in the print theme: white background, dark text, darker model colours, no web fonts."""
    text = fig.to_json()
    for dark, light in PRINT.items():
        text = text.replace(dark, light)
    out = go.Figure(json.loads(text))
    return out.update_layout(width=width, height=height or fig.layout.height or 480)


def _save(fig, name, height=None):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    _print(fig, height).write_image(FIG_DIR / f"{name}.png", scale=2)


def _footnote(fig, text, lines):
    """Add a wrapped note under the chart (the key to the numbered events) and make room for it."""
    fig.add_annotation(xref="paper", yref="paper", x=0, y=0, yshift=-62, xanchor="left", yanchor="top", showarrow=False,
                       text="<br>".join(textwrap.wrap(text, 150)), align="left", font={"size": 12, "color": plots.MUTED})
    fig.update_layout(margin_b=62 + 18 * lines, height=fig.layout.height + 18 * lines)
    return fig


def f1(df, **_):
    fig = plots.price_fig(df["hh_price"])
    return _footnote(fig, plots.flag_key(fig), 3)


def f2(df, **_):
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.06)
    for row, (col, name, asset) in enumerate((("r_hh", "Henry Hub", "hh"), ("r_wti", "WTI oil", "wti"),
                                              ("r_usd", "US dollar index", "usd")), 1):
        fig.add_trace(plots.returns_fig(df[col], name, asset).data[0], row=row, col=1)
        fig.update_yaxes(title_text=f"{name}, %", row=row, col=1)
    fig.update_xaxes(title_text="Date", row=3, col=1)
    fig.update_layout(height=860, showlegend=False, margin_t=72)
    return _footnote(plots.add_events(fig), plots.flag_key(fig), 3)


def f3(df, **_):
    x = df["r_hh"].dropna()
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, subplot_titles=("Returns", "Squared returns (%²)"))
    for col, series in enumerate((x, x**2), 1):
        fig.add_bar(x=list(range(1, 21)), y=acf(series, nlags=20)[1:], marker_color=plots.ASSET_COLOURS["hh"], row=1, col=col)
        for sign in (1, -1):  # 95% band for white noise: 1.96 / sqrt(n)
            fig.add_hline(y=sign * 1.96 / np.sqrt(len(x)), line={"color": plots.EDGE, "dash": "dash", "width": 1}, row=1, col=col)
        fig.update_xaxes(title_text="Lag (trading days)", row=1, col=col)
    return fig.update_layout(height=420, showlegend=False, yaxis_title="Autocorrelation", margin_t=40, margin_b=56)


def f4(df, cache, order, **_):
    fig = plots.timeline_fig(df.index, order, slice_eval(cache, P_MAX)[1])
    start = slice_eval(cache, P_DEFAULT)[1]["target_date"].iloc[0]
    fig.add_vline(x=start, line={"color": plots.TEXT, "dash": "dash", "width": 1})
    fig.add_annotation(x=start, y=0.2, yref="paper", text=" default P = 680 starts here", showarrow=False, xanchor="left",
                       yanchor="bottom", bgcolor=plots.BACKGROUND, font={"size": 12, "color": plots.TEXT})
    return fig.update_layout(margin_t=70)


def f5(part, **_):
    return plots.forecast_fig(part, NAMES)


def f6(part, **_):
    return plots.mean_gap_fig(part, NAMES)


def f7(part, **_):
    fig = go.Figure()
    for model, bench, style in (("ols", "zero", plots.LINES["ols"]), ("arima", "zero", plots.LINES["arima"]),
                                ("ols", "arima", {"color": plots.MUTED, "dash": "dashdot"})):
        plots._line(fig, part["target_date"], cumulative_gap(part, model, bench, "mae"),
                    f"{NAMES[model]} vs {NAMES[bench]}", style)
    return plots._finish(fig, "Absolute-error gap, % (up = model behind)", 380, " %")


def f8(part, **_):
    fig = go.Figure()
    fig.add_bar(x=part["target_date"], y=part["y2"], name="Squared return", marker={"color": plots.MUTED, "line_width": 0},
                opacity=0.4)
    for model in ("garch", "roll21", "ewma"):
        plots._line(fig, part["target_date"], part[model], NAMES[model], plots.LINES[model])
    fig.update_yaxes(type="log")
    return plots._finish(fig, "%² per day, log scale", 380, " %²")


def f9(part, **_):
    return plots.qlike_gap_fig(part, NAMES, ["roll21", "ewma"])


def f11(**_):
    """Boxes and arrows, drawn in the first row left to right and in the second right to left."""
    boxes = [("FRED snapshot", "3 CSV files, downloaded<br>15 Dec 2026"), ("SHA-256 check", "data/manifest.json;<br>stops on any change"),
             ("src/data.py", "Henry Hub calendar, ffill ≤ 3,<br>log returns, lag 1"),
             ("Rolling engine", "src/engine.py; window 1,000,<br>refit at every origin"),
             ("Saved forecasts", "cache/*.parquet<br>820 targets, h = 1 and 5"),
             ("src/evaluation.py", "losses, ratios and<br>Diebold-Mariano test"),
             ("app.py and reproduce.py", "show the results;<br>compute no metric")]
    spots = [(0.5, 1.5), (1.5, 1.5), (2.5, 1.5), (3.5, 1.5), (3.5, 0.5), (2.5, 0.5), (1.5, 0.5)]
    fig = go.Figure()
    for i, ((title, body), (x, y)) in enumerate(zip(boxes, spots, strict=True)):
        fig.add_shape(type="rect", x0=x - 0.42, x1=x + 0.42, y0=y - 0.3, y1=y + 0.3, line={"color": plots.TEXT, "width": 1.5},
                      fillcolor=plots.BACKGROUND)
        fig.add_annotation(x=x, y=y, text=f"<b>{title}</b><br>{body}", showarrow=False, font={"size": 13, "color": plots.TEXT})
        if i:
            px, py = spots[i - 1]
            dx, dy = np.sign(x - px), np.sign(y - py)  # the arrow runs from the edge of the last box to the edge of this one
            start, end = ((px + 0.42 * dx, y), (x - 0.42 * dx, y)) if dy == 0 else ((x, py + 0.3 * dy), (x, y - 0.3 * dy))
            fig.add_annotation(x=end[0], y=end[1], ax=start[0], ay=start[1], xref="x", yref="y", axref="x", ayref="y",
                               showarrow=True, arrowhead=3, arrowwidth=1.5, arrowcolor=plots.TEXT, text="")
    fig.update_xaxes(range=[0, 4], visible=False)
    fig.update_yaxes(range=[0, 2], visible=False)
    return fig.update_layout(height=440, margin={"l": 10, "r": 10, "t": 10, "b": 10}, showlegend=False)


def build_figures():
    """Draw and save every figure; returns the list of file names written."""
    df, cache, order = load(), load_cache(), load_order()
    p1, p5 = slice_eval(cache, P_DEFAULT)[1], slice_eval(cache, P_DEFAULT)[5]
    plan = [("F01_hh_price_events", f1, {}), ("F02_returns", f2, {}), ("F03_acf", f3, {}), ("F04_design_timeline", f4, {}),
            ("F05_forecast_vs_realised", f5, {"part": p1}), ("F06_cum_squared_gap_h1", f6, {"part": p1}),
            ("F07_cum_absolute_gap_h1", f7, {"part": p1}), ("F08_variance_forecasts", f8, {"part": p1}),
            ("F09_cum_qlike_gap_h1", f9, {"part": p1}), ("F10a_cum_squared_gap_h5", f6, {"part": p5}),
            ("F10b_cum_qlike_gap_h5", f9, {"part": p5}), ("F11_pipeline", f11, {})]
    for name, draw, extra in plan:
        _save(draw(df=df, cache=cache, order=order, **extra), name)
        print("saved", name)
    return [name for name, *_ in plan]


def main():
    """Figures, tables, numbers, slides and the README of the report pack."""
    from src import (  # imported here: they import this module's names
        export_slides,
        export_tables,
    )
    build_figures()
    export_tables.build_tables()
    export_slides.build_slides()
    export_tables.write_readme()


if __name__ == "__main__":
    main()
