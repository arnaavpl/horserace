"""The one Plotly template, the line style of every forecast, and the event markers.

Importing this module makes the template the default for every new figure. In the app, always call
st.plotly_chart(fig, theme=None, config=PLOTLY_CONFIG): otherwise Streamlit replaces these styles with its own.
Charts have no title; the page puts a source caption under each one instead.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots

from src.config import FERN, W
from src.data import ROOT
from src.evaluation import cumulative_gap

REPLAY_FRAMES = 60
EVENT_FRAMES = 5  # an event name stays on screen for this many frames, about one second
PRICE_TICKS = [2, 3, 5, 10, 20, 30]  # USD/MMBtu
EVENTS_CSV = ROOT / "docs" / "events.csv"
PLOTLY_CONFIG = {"displayModeBar": False}
BACKGROUND, TEXT, GRID, MUTED = "#121821", "#E6EAF0", "#1F2937", "#8B95A5"  # panel, text, gridlines, axis text
PAGE, EDGE = "#0B0F14", "#667387"  # page and text on bright runners; edges of controls and lane borders
WIN, LOSS = "#22C55E", "#EF4444"  # only beside the word "significantly", never as a line colour
FONT = "Geist Data, Geist, sans-serif"  # Geist with Geist Mono digits, see .streamlit/config.toml
ASSET_COLOURS = {"hh": "#3BA3FF", "wti": "#FF8A3D", "usd": "#2FD08A"}  # gas, oil, dollar; never used for a model
MODEL_COLOURS = {"ols": "#F2DC4B", "arima": "#C58CFF", "garch": "#FF5FA8"}  # never used for an asset
RUNNER_NUMBERS = {"ols": 1, "arima": 2, "rollmean": 3, "garch": 4, "ewma": 5, "roll21": 6}  # in the races

# Models are solid in their own colour; benchmarks are muted, dashed (primary) or dotted (secondary).
# Use as: go.Scatter(..., line=LINES["ols"])
LINES = {
    **{model: {"color": colour, "dash": "solid"} for model, colour in MODEL_COLOURS.items()},
    **{bench: {"color": MUTED, "dash": "dash"} for bench in ("zero", "roll21")},  # primary benchmarks
    **{bench: {"color": MUTED, "dash": "dot"} for bench in ("rollmean", "ewma")},  # secondary benchmarks
}


def _template():  # Geist, dark panel, shared hover box, tight margins
    axis = {"gridcolor": GRID, "linecolor": GRID, "zerolinecolor": EDGE, "zerolinewidth": 1, "ticks": "",
            "tickfont": {"color": MUTED}, "title": {"font": {"size": 13, "color": MUTED}}, "automargin": True}
    layout = {"font": {"family": FONT, "size": 13, "color": TEXT}, "paper_bgcolor": BACKGROUND, "plot_bgcolor": BACKGROUND,
              "colorway": [*MODEL_COLOURS.values(), MUTED], "margin": {"l": 48, "r": 12, "t": 28, "b": 56},
              "hovermode": "x unified", "hoverlabel": {"bgcolor": PAGE, "bordercolor": EDGE, "font": {"color": TEXT}},
              "legend": {"orientation": "h", "x": 0, "y": 1.01, "yanchor": "bottom"},
              "xaxis": {**axis, "showgrid": False}, "yaxis": {**axis, "tickformat": ","}}
    return go.layout.Template(layout=layout, data={"scatter": [go.Scatter(line={"width": 2})]})


pio.templates["horserace"] = _template()
pio.templates.default = "horserace"


def add_events(fig):
    """Plant a numbered flag for each event in docs/events.csv, with its name on hover. Returns fig.

    An event keeps its number (its row in the file) on every chart; `flag_key` lists the names. The flags stand above
    the plot at two heights, 20 px apart, so they cover neither the data nor each other. Call this after adding the data:
    events outside the dates plotted are skipped, so they never stretch the axis.
    """
    dates = [pd.to_datetime(pd.Series(trace.x)) for trace in fig.data if trace.x is not None and len(trace.x)]
    if not dates:
        raise ValueError("add the data to the figure before calling add_events")
    first, last = min(d.min() for d in dates), max(d.max() for d in dates)
    for number, event in enumerate(pd.read_csv(EVENTS_CSV, parse_dates=["date"]).itertuples(), 1):
        if first <= event.date <= last:
            fig.add_shape(type="line", x0=event.date, x1=event.date, y0=0, y1=1, yref="paper",
                          layer="below", line={"color": EDGE, "width": 1})
            raised = 0 if number % 2 else 20
            if raised:  # the rest of the pole, above the plot
                fig.add_shape(type="line", x0=event.date, x1=event.date, yref="paper", ysizemode="pixel", yanchor=1, y0=0,
                              y1=raised, line={"color": EDGE, "width": 1})
            fig.add_annotation(x=event.date, y=1, yref="paper", yshift=raised, text=f"<b>{number}</b>",
                               hovertext=f"{event.event}, {event.date:%d %b %Y}", showarrow=False, xanchor="left",
                               yanchor="bottom", bgcolor=EDGE, borderpad=2, width=12, font={"size": 12, "color": "#FFFFFF"})
    return fig


def flag_key(fig):
    """'Flags: 1 ..., 2 ...' for the events drawn on a chart, or "" if there are none."""
    flags = [f"{a.text[3:-4]} {a.hovertext.rsplit(',', 1)[0]}" for a in fig.layout.annotations if a.hovertext]
    return f"Flags: {', '.join(flags)}." if flags else ""


def _line(fig, x, y, name, style, width=2):
    """Add one named line in a style from LINES."""
    fig.add_scatter(x=x, y=y, name=name, mode="lines", line={**style, "width": width})


def _finish(fig, y_title, height, unit=None):
    """Set the y-axis title (with units) and plot height in px, then add the event flags, with the legend above them."""
    legend = any(trace.showlegend is not False for trace in fig.data) and len(fig.data) > 1
    fig.update_layout(height=height + 64, margin_t=72 if legend else 48, legend_y=1 + 46 / (height - 64),
                      yaxis_title=y_title, xaxis_title="Date", yaxis_hoverformat=".2f", xaxis_hoverformat="%d %b %Y")
    if unit is not None:  # hover shows the value with 2 decimals and its unit
        fig.update_traces(hovertemplate=f"%{{y:.2f}}{unit}")
    return add_events(fig)


def price_fig(price):
    """Henry Hub price in USD/MMBtu on a log scale."""
    fig = go.Figure()
    _line(fig, price.index, price, "Henry Hub", {"color": ASSET_COLOURS["hh"]})
    fig.update_yaxes(type="log", tickvals=PRICE_TICKS, ticktext=[str(p) for p in PRICE_TICKS])
    return _finish(fig, "USD per MMBtu, log scale", 380, " USD per MMBtu")


def returns_fig(returns, name, asset, height=260):
    """One daily return series in %, in the identity colour of its asset ("hh", "wti" or "usd")."""
    fig = go.Figure()
    _line(fig, returns.index, returns, name, {"color": ASSET_COLOURS[asset]}, 1)
    return _finish(fig, f"{name} return, %", height, "%")


def forecast_fig(part, names, days=120):
    """Realised returns and mean forecasts in %. Opens on the last `days` rows, with the y-axis fitted to them."""
    fig = go.Figure()
    _line(fig, part["target_date"], part["y"], "Realised", {"color": TEXT}, 1)
    for model in ("ols", "arima", "zero"):
        _line(fig, part["target_date"], part[model], names[model], LINES[model])
    last = part.tail(days)
    values = last[["y", "ols", "arima"]].to_numpy()
    low, high = values.min(), values.max()
    pad = 0.05 * (high - low)
    fig.update_xaxes(range=[last["target_date"].iloc[0], last["target_date"].iloc[-1]])
    fig.update_yaxes(range=[low - pad, high + pad])
    return _finish(fig, "Daily return, %", 380, "%")


def _shade_fern(fig):
    """Shade the pre-registered Winter Storm Fern window."""
    fig.add_vrect(x0=FERN[0], x1=FERN[1], fillcolor=MUTED, opacity=0.15, line_width=0, layer="below")
    fig.add_annotation(x=FERN[0], y=0, yref="paper", text="Fern window", showarrow=False, xanchor="right", yanchor="bottom", font={"size": 12, "color": MUTED})


def mean_gap_fig(part, names):
    """Running total of squared-error gaps in %^2 for the three pairs in the mean race."""
    fig = go.Figure()
    for model, benchmark, style in (("ols", "zero", LINES["ols"]), ("arima", "zero", LINES["arima"]),
                                    ("ols", "arima", {"color": MUTED, "dash": "dashdot"})):
        _line(fig, part["target_date"], cumulative_gap(part, model, benchmark, "rmse"),
              f"{names[model]} vs {names[benchmark]}", style)
    return _finish(fig, "Squared-error gap, %² (up = model behind)", 380, " %²")


def qlike_gap_fig(part, names, benchmarks):
    """Running total of QLIKE gaps for GARCH against each benchmark, with the Fern window shaded."""
    fig = go.Figure()
    for benchmark in benchmarks:
        _line(fig, part["target_date"], cumulative_gap(part, "garch", benchmark, "qlike"),
              f"GARCH vs {names[benchmark]}", {"color": MODEL_COLOURS["garch"], "dash": LINES[benchmark]["dash"]})
    _shade_fern(fig)
    return _finish(fig, "QLIKE gap, no unit (up = model behind)", 380, " QLIKE")


def volatility_fig(part, names, benchmarks):
    """Forecast volatility (square root of the variance forecast) over absolute returns, all in % per day."""
    fig = go.Figure()
    fig.add_bar(x=part["target_date"], y=part["y"].abs(), name="Absolute return", marker={"color": MUTED, "line_width": 0}, opacity=0.4)
    for model in ("garch", *benchmarks):
        _line(fig, part["target_date"], part[model] ** 0.5, names[model], LINES[model])
    return _finish(fig, "% per day", 380, "% per day")


def _replay_events(dates, stops):
    """The event name to show in each frame. An event outside the days raced is never shown.

    Frames without an event hold a space: Plotly would remove an empty label, then make its return fly in from a corner.
    """
    shown = [" "] * len(stops)
    for event in pd.read_csv(EVENTS_CSV, parse_dates=["date"]).itertuples():
        day = np.flatnonzero(dates == event.date)
        if len(day):  # from the first frame on or after the event
            first = int(np.searchsorted(stops, day[0]))
            shown[first:first + EVENT_FRAMES] = [event.event] * len(shown[first:first + EVENT_FRAMES])
    return shown


def _replay_controls(names, dates):
    """Play and Pause buttons and the date slider. names: frame names; dates: the date each frame shows."""
    def step(ms):  # one animation step of ms milliseconds
        return {"frame": {"duration": ms, "redraw": False}, "transition": {"duration": ms, "easing": "linear"},
                "mode": "immediate", "fromcurrent": True}
    buttons = [{"label": "Play", "method": "animate", "args": [None, step(200)]},
               {"label": "Pause", "method": "animate", "args": [[None], step(0)]}]
    steps = [{"label": f"{date:%d %b %Y}", "method": "animate", "args": [[name], step(0)]}
             for name, date in zip(names, dates, strict=True)]
    menu = {"type": "buttons", "direction": "right", "showactive": False, "buttons": buttons, "x": 0, "xanchor": "left",
            "y": -0.3, "yanchor": "top", "pad": {"t": 0, "r": 0}, "bgcolor": BACKGROUND, "bordercolor": EDGE,
            "font": {"size": 14, "color": TEXT}}  # rounded into pills in static/app.css
    slider = {"steps": steps, "x": 0, "len": 1, "y": -0.5, "yanchor": "top", "pad": {"t": 0}, "ticklen": 0, "minorticklen": 0,
              "currentvalue": {"prefix": "Date: ", "font": {"color": TEXT, "size": 13}}, "bordercolor": EDGE, "bgcolor": MUTED,
              "font": {"color": BACKGROUND, "size": 1}, "activebgcolor": TEXT}  # size 1: the 60 date labels would overlap
    return {"updatemenus": [menu], "sliders": [slider]}


def _track(fig, names, runners, benchmark):
    """Dark lanes with thin lane lines, a chequered finish line named after the benchmark, and the runners' names."""
    top, bottom = -0.6, len(runners) - 0.6
    for lane, runner in enumerate(runners):
        fig.add_shape(type="rect", xref="paper", x0=0, x1=1, y0=lane - 0.6, y1=lane + 0.4, layer="below",
                      fillcolor=PAGE, line={"color": GRID, "width": 1})
        fig.add_annotation(xref="paper", x=0, xanchor="left", xshift=12, y=lane - 0.32, text=f"<b>{names[runner]}</b>",
                           showarrow=False, font={"size": 14, "color": TEXT})
    for rail in (top, bottom):
        fig.add_shape(type="line", xref="paper", x0=0, x1=1, y0=rail, y1=rail, line={"color": EDGE, "width": 2})
    post, step = {"type": "path", "xsizemode": "pixel", "xanchor": 0, "layer": "below", "line_width": 0}, 0.125  # x: px
    squares = "".join(f"M{left},{y}L{left + 10},{y}L{left + 10},{y + step}L{left},{y + step}Z"
                      for i in range(round(len(runners) / step)) for left, y in [(-10 if i % 2 else 0, top + i * step)])
    fig.add_shape(path=f"M-10,{top}L10,{top}L10,{bottom}L-10,{bottom}Z", fillcolor=TEXT, **post)
    fig.add_shape(path=squares, fillcolor=PAGE, **post)
    fig.add_annotation(x=0, y=top, yanchor="bottom", text=names[benchmark], showarrow=False, font={"color": MUTED})


def _lead_text(leads, verdicts, space):
    """Each lane's lead, with a true minus (0.0, never −0.0); the verdict only once the race is over. space: end padding."""
    tone = {"significantly ahead": WIN, "significantly behind": LOSS}
    return [space + f"<b>{f'{lead:+,.1f}' if round(lead, 1) else '0.0'}</b>".replace("-", "−") + (f'  <span style="color:{tone.get(verdicts[r], MUTED)}">'
            f'{verdicts[r]}</span>' if verdicts else "") + space for r, lead in leads.items()]


def replay_fig(part, names, runners, benchmark, measure, x_title, verdicts=None):
    """Animated race: one lane per runner, placed at its lead over the benchmark (minus cumulative_gap) at each date.

    x_title must state the units of the lead. The last frame is the last evaluation day, so it shows the final standings.
    verdicts: runner -> final verdict in words, shown in each lane in the last frame only.
    """
    leads = pd.DataFrame({r: -cumulative_gap(part, r, benchmark, measure) for r in runners})
    dates = part["target_date"].reset_index(drop=True)
    stops = np.linspace(0, len(part) - 1, REPLAY_FRAMES).round().astype(int)
    events = _replay_events(dates, stops)
    unit = x_title.rsplit(", ", 1)[-1].replace("no unit", "QLIKE")  # hover shows the lead with its unit
    low, high = min(leads.min().min(), 0), max(leads.max().max(), 0)
    lo, hi = 1.08 * low - 0.08 * high, 1.08 * high - 0.08 * low  # 8% of the range beyond the leaders
    lo = min(lo, -hi * 7 / 13)  # the finish line stays 35% from the left, clear of the lane names
    hi = max(hi, -lo * 3 / 17)  # and 15% from the right, so its label fits
    left = hi < 0.5 * (hi - lo)  # the finish line is right of centre: the leads go on the left

    def traces(i):
        lanes = []
        for lane, r in enumerate(runners):
            lanes.append(go.Scatter(
                x=[0, leads[r].iloc[stops[i]]], y=[lane, lane], name=names[r], mode="lines+markers+text", showlegend=False,
                line={**LINES[r], "width": 5}, hovertemplate=f"%{{x:,.1f}} {unit}", text=[" ", f"<b>{RUNNER_NUMBERS[r]}</b>"],
                marker={"size": [0, 30], "color": LINES[r]["color"], "opacity": 1, "line": {"color": PAGE, "width": [0, 2]}},
                textposition="middle center", textfont={"size": 15, "color": PAGE}))
        last = verdicts if i == REPLAY_FRAMES - 1 else None
        lanes.append(go.Scatter(x=[lo if left else hi] * len(runners), mode="text", hoverinfo="skip",
                                y=[lane + 0.28 for lane in range(len(runners))], cliponaxis=False, showlegend=False,
                                text=_lead_text(leads.iloc[stops[i]], last, "&nbsp;" * 3),
                                textposition="middle right" if left else "middle left", textfont={"size": 13, "color": TEXT}))
        return [*lanes, go.Scatter(x=[lo], y=[-0.85], mode="text", text=[events[i]], hoverinfo="skip",
                                   textposition="middle right", textfont={"color": TEXT, "size": 15}, showlegend=False)]

    labels = [str(i) for i in range(REPLAY_FRAMES)]
    fig = go.Figure(traces(0), frames=[go.Frame(data=traces(i), name=name) for i, name in enumerate(labels)])
    _track(fig, names, runners, benchmark)
    fig.update_xaxes(range=[lo, hi], title=x_title, tickformat=",", showgrid=False, zeroline=False)
    fig.update_yaxes(range=[len(runners) - 0.55, -1.1], showticklabels=False, ticks="", showgrid=False, zeroline=False)
    return fig.update_layout(height=520, hovermode="closest", margin_l=2, **_replay_controls(labels, dates.iloc[stops]))


def game_fig(past, reveal=None):
    """Price (USD/MMBtu) above daily returns (%) for one round of the game, with no event lines, as they would be hints.

    past: from src.game.history, ending at the origin. reveal: (date, price, return) of the next day, once called.
    """
    bar_width = 0.8 * 24 * 3600 * 1000  # 0.8 of a day, in milliseconds; a single bar would otherwise be a hairline
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.65, 0.35], vertical_spacing=0.06)
    _line(fig, past.index, past["hh_price"], "Price", {"color": ASSET_COLOURS["hh"]}, 2.5)
    fig.add_bar(x=past.index, y=past["r_hh"], name="Return", width=bar_width, marker={"color": MUTED, "line_width": 0}, row=2, col=1)
    if reveal:
        date, price, change = reveal
        fig.add_scatter(x=[past.index[-1], date], y=[past["hh_price"].iloc[-1], price], name="Next day", mode="lines+markers",
                        line={"color": TEXT, "dash": "dot", "width": 2}, marker={"size": [0, 10], "color": TEXT, "opacity": 1}, row=1, col=1)
        fig.add_bar(x=[date], y=[change], name="Next day", width=bar_width, marker={"color": TEXT, "line_width": 0}, row=2, col=1)
    # the same empty week on the right before and after the reveal, so the axis gives nothing away
    fig.update_xaxes(range=[past.index[0] - pd.Timedelta(days=1), past.index[-1] + pd.Timedelta(days=7)])
    fig.update_traces(hovertemplate="%{y:.2f} USD per MMBtu", selector={"type": "scatter"})  # units and decimals on hover
    fig.update_traces(hovertemplate="%{y:.2f}%", selector={"type": "bar"})
    return fig.update_layout(height=320, showlegend=False, barmode="overlay", yaxis_title="USD per MMBtu", yaxis2_title="Return, %",
                             xaxis2_title="Date", yaxis_hoverformat=".2f", yaxis2_hoverformat=".2f",
                             xaxis_hoverformat="%d %b %Y", xaxis2_hoverformat="%d %b %Y")


def timeline_fig(dates, order, part):
    """Which dates each step uses. dates: every trading day; order: cache/order.json; part: evaluation days."""
    first, last = (dates.get_loc(part["origin_date"].iloc[i]) for i in (0, -1))
    rows = [("Evaluation days", part["target_date"].iloc[0], part["target_date"].iloc[-1], TEXT),
            ("Estimation window, last forecast", dates[last - W + 1], dates[last], MUTED),
            ("Estimation window, first forecast", dates[first - W + 1], dates[first], MUTED),
            ("ARIMA order selection", dates[0], pd.Timestamp(order["last_used_date"]), EDGE)]
    fig = go.Figure()
    for name, start, end, colour in rows:
        fig.add_scatter(x=[start, end], y=[name, name], mode="lines", line={"color": colour, "width": 14},
                        showlegend=False, hovertemplate="%{x|%d %b %Y}<extra></extra>")
        fig.add_annotation(xref="paper", x=0, xanchor="left", y=name, yshift=20, text=name, showarrow=False,
                           bgcolor=BACKGROUND)  # above its bar, which leaves the full width to the dates on a phone
    fig.update_layout(hovermode="closest", margin_l=2, yaxis={"range": [-0.5, 3.8], "showticklabels": False, "showgrid": False})
    return _finish(fig, None, 290)
