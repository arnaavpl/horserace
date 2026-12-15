"""The one Plotly template, the line style of every forecast, and the event markers.

Importing this module makes the template the default for every new figure. In the app, always call
st.plotly_chart(fig, theme=None): otherwise Streamlit replaces these styles with its own.
Charts have no title; the page puts a source caption under each one instead.
"""
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

from src.config import FERN, W
from src.data import ROOT
from src.evaluation import cumulative_gap

PRICE_TICKS = [2, 3, 5, 10, 20, 30]  # USD/MMBtu
EVENTS_CSV = ROOT / "docs" / "events.csv"
BACKGROUND, TEXT, GRID = "#F7F5F0", "#1C1C1C", "#E2DED5"
AMBER, DARK_AMBER, SLATE = "#C8820A", "#7A4B00", "#5B6770"

# Models are solid amber shades; benchmarks are slate, dashed (primary) or dotted (secondary).
# Use as: go.Scatter(..., line=LINES["ols"])
LINES = {
    "ols": {"color": AMBER, "dash": "solid"},
    "arima": {"color": DARK_AMBER, "dash": "solid"},
    "garch": {"color": AMBER, "dash": "solid"},
    "zero": {"color": SLATE, "dash": "dash"},
    "rollmean": {"color": SLATE, "dash": "dot"},
    "roll21": {"color": SLATE, "dash": "dash"},
    "ewma": {"color": SLATE, "dash": "dot"},
}


def _template():
    """Build the template: IBM Plex Sans, light grid, shared hover box, tight margins."""
    axis = {"gridcolor": GRID, "linecolor": SLATE, "zerolinecolor": SLATE, "zerolinewidth": 1,
            "ticks": "outside", "title": {"font": {"size": 13}}, "tickcolor": SLATE, "automargin": True}
    return go.layout.Template(
        layout={
            "font": {"family": "IBM Plex Sans, sans-serif", "size": 13, "color": TEXT},
            "paper_bgcolor": BACKGROUND, "plot_bgcolor": BACKGROUND,
            "colorway": [AMBER, DARK_AMBER, SLATE],
            "hovermode": "x unified", "hoverlabel": {"bgcolor": BACKGROUND, "bordercolor": SLATE},
            "margin": {"l": 48, "r": 12, "t": 28, "b": 36},
            "legend": {"orientation": "h", "x": 0, "y": 1.01, "yanchor": "bottom"},
            "xaxis": {**axis, "showgrid": False}, "yaxis": axis,
        },
        data={"scatter": [go.Scatter(line={"width": 1.5})]},
    )


pio.templates["horserace"] = _template()
pio.templates.default = "horserace"


def add_events(fig, labels=True):
    """Draw a thin vertical line for each event in docs/events.csv, labelled unless labels=False. Returns fig.

    Call it after adding the data: events outside the dates plotted are skipped, so they never stretch the axis.
    """
    dates = [pd.to_datetime(pd.Series(trace.x)) for trace in fig.data if trace.x is not None and len(trace.x)]
    if not dates:
        raise ValueError("add the data to the figure before calling add_events")
    first, last = min(d.min() for d in dates), max(d.max() for d in dates)
    for event in pd.read_csv(EVENTS_CSV, parse_dates=["date"]).itertuples():
        if first <= event.date <= last:
            fig.add_shape(type="line", x0=event.date, x1=event.date, y0=0, y1=1, yref="paper",
                          layer="below", line={"color": SLATE, "width": 0.75})
            if not labels:
                continue
            fig.add_annotation(x=event.date, y=1, yref="paper", text=event.event, textangle=-90, showarrow=False,
                               xanchor="right", yanchor="top", font={"size": 10, "color": SLATE})
    return fig


def _line(fig, x, y, name, style, width=2):
    """Add one named line in a style from LINES."""
    fig.add_scatter(x=x, y=y, name=name, mode="lines", line={**style, "width": width})


def _finish(fig, y_title, height, labels=True):
    """Set the y-axis title (with units) and height in px, then add the event lines."""
    fig.update_layout(height=height, yaxis_title=y_title, yaxis_hoverformat=".2f", xaxis_hoverformat="%d %b %Y")
    return add_events(fig, labels)


def price_fig(price):
    """Henry Hub price in USD/MMBtu on a log scale."""
    fig = go.Figure()
    _line(fig, price.index, price, "Henry Hub", {"color": TEXT}, 1.5)
    fig.update_yaxes(type="log", tickvals=PRICE_TICKS, ticktext=[str(p) for p in PRICE_TICKS])
    return _finish(fig, "USD per MMBtu, log scale", 380)


def returns_fig(returns, name, height=240, labels=True):
    """One daily return series in %. labels=False draws the event lines without names, for small panels."""
    fig = go.Figure()
    _line(fig, returns.index, returns, name, {"color": TEXT}, 1)
    return _finish(fig, f"{name} return, %", height, labels)


def forecast_fig(part, names, days=120):
    """Realised returns and mean forecasts in %. Opens on the last `days` rows, with the y-axis fitted to them."""
    fig = go.Figure()
    _line(fig, part["target_date"], part["y"], "Realised", {"color": TEXT}, 1)
    for model in ("ols", "arima", "zero"):
        _line(fig, part["target_date"], part[model], names[model], LINES[model])
    last = part.tail(days)
    values = last[["y", "ols", "arima"]]
    low, high = values.min().min(), values.max().max()
    pad = 0.05 * (high - low)
    fig.update_xaxes(range=[last["target_date"].iloc[0], last["target_date"].iloc[-1]])
    fig.update_yaxes(range=[low - pad, high + pad])
    return _finish(fig, "Daily return, %", 380)


def _shade_fern(fig):
    """Shade the pre-registered Winter Storm Fern window."""
    fig.add_vrect(x0=FERN[0], x1=FERN[1], fillcolor=SLATE, opacity=0.12, line_width=0, layer="below")
    fig.add_annotation(x=FERN[0], y=0, yref="paper", text="Fern window", showarrow=False, xanchor="right",
                       yanchor="bottom", font={"size": 10, "color": SLATE})


def mean_gap_fig(part, names):
    """Running total of squared-error gaps in %^2 for the three pairs in the mean race."""
    rival = {"color": TEXT, "dash": "dashdot"}
    fig = go.Figure()
    for model, benchmark, style in (("ols", "zero", LINES["ols"]), ("arima", "zero", LINES["arima"]),
                                    ("ols", "arima", rival)):
        _line(fig, part["target_date"], cumulative_gap(part, model, benchmark, "rmse"),
              f"{names[model]} vs {names[benchmark]}", style)
    return _finish(fig, "Cumulative squared-error gap, %²", 380)


def qlike_gap_fig(part, names, benchmarks):
    """Running total of QLIKE gaps for GARCH against each benchmark, with the Fern window shaded."""
    fig = go.Figure()
    for benchmark in benchmarks:
        _line(fig, part["target_date"], cumulative_gap(part, "garch", benchmark, "qlike"),
              f"GARCH vs {names[benchmark]}", {"color": AMBER, "dash": LINES[benchmark]["dash"]})
    _shade_fern(fig)
    return _finish(fig, "Cumulative QLIKE gap", 380)


def volatility_fig(part, names, benchmarks):
    """Forecast volatility (square root of the variance forecast) over absolute returns, all in % per day."""
    fig = go.Figure()
    fig.add_bar(x=part["target_date"], y=part["y"].abs(), name="Absolute return", marker={"color": SLATE, "line_width": 0},
                opacity=0.4)
    for model in ("garch", *benchmarks):
        _line(fig, part["target_date"], part[model] ** 0.5, names[model], LINES[model])
    return _finish(fig, "% per day", 380)


def timeline_fig(dates, order, part):
    """Which dates each step uses. dates: every trading day; order: cache/order.json; part: evaluation days."""
    first, last = (dates.get_loc(part["origin_date"].iloc[i]) for i in (0, -1))
    rows = [("Evaluation days", part["target_date"].iloc[0], part["target_date"].iloc[-1], TEXT),
            ("Estimation window, last forecast", dates[last - W + 1], dates[last], AMBER),
            ("Estimation window, first forecast", dates[first - W + 1], dates[first], AMBER),
            ("ARIMA order selection", dates[0], pd.Timestamp(order["last_used_date"]), SLATE)]
    fig = go.Figure()
    for name, start, end, colour in rows:
        fig.add_scatter(x=[start, end], y=[name, name], mode="lines", line={"color": colour, "width": 14},
                        showlegend=False, hovertemplate="%{x|%d %b %Y}<extra></extra>")
    fig.update_layout(hovermode="closest")
    fig.update_yaxes(range=[-0.6, 7.5])  # the empty space above the bars holds the event labels
    return _finish(fig, None, 320)
