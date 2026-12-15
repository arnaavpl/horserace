"""The one Plotly template, the line style of every forecast, and the event markers.

Importing this module makes the template the default for every new figure. In the app, always call
st.plotly_chart(fig, theme=None): otherwise Streamlit replaces these styles with its own.
Charts have no title; the page puts a source caption under each one instead.
"""
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

from src.data import ROOT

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
            "ticks": "outside", "tickcolor": SLATE, "automargin": True}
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


def add_events(fig):
    """Draw a thin labelled vertical line for each event in docs/events.csv. Returns fig.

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
            fig.add_annotation(x=event.date, y=1, yref="paper", text=event.event, textangle=-90, showarrow=False,
                               xanchor="right", yanchor="top", font={"size": 10, "color": SLATE})
    return fig
