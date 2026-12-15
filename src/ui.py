"""Shared parts of the app: loading, sidebar, table formatting and verdict sentences.

No metric is calculated here. Every loss, ratio and p-value arrives finished from src.evaluation.
"""
from types import SimpleNamespace

import pandas as pd
import streamlit as st

from src import diagnostics
from src.config import END, FERN, HORIZONS, P_DEFAULT, P_MAX, P_MIN, TRIM
from src.data import ROOT, load, no_price_days
from src.engine import load_cache, load_order, slice_eval

ALPHA = 0.05  # significance level used in every table and verdict
GREEN, RED = "#2F6B4A", "#9B3A32"  # text of a significant win or loss; never used in charts
NAMES = {"ols": "OLS", "arima": "ARIMA", "garch": "GARCH", "zero": "Zero forecast", "rollmean": "Rolling mean",
         "roll21": "21-day variance", "ewma": "EWMA 0.94"}
IN_TEXT = {**NAMES, "zero": "the zero forecast", "roll21": "the 21-day variance"}
LOSSES = {"rmse": "RMSE (%)", "mae": "MAE (%)", "variance_rmse": "Variance-RMSE (%²)", "qlike": "QLIKE (no unit)"}
LOSS_IN_TEXT = {"rmse": "RMSE", "mae": "MAE", "variance_rmse": "variance-RMSE", "qlike": "QLIKE"}
SERIES = {"r_hh": "Henry Hub", "r_wti": "WTI oil", "r_usd": "US dollar index"}
SOURCE = (f"Data: FRED DHHNGSP, DCOILWTICO, DTWEXBGS; sample {TRIM} to {END}; "
          "snapshot hashes in data/manifest.json")

cached_cache = st.cache_data(show_spinner=False)(load_cache)
cached_panel = st.cache_data(show_spinner=False)(load)
cached_no_price_days = st.cache_data(show_spinner=False)(no_price_days)


@st.cache_data(show_spinner="Running the diagnostic tests")
def diagnostic_tables():
    """The four descriptive tables on the Models page. They do not depend on any sidebar setting."""
    df = load()
    return {"adf": diagnostics.adf_table(df), "ljung_box": diagnostics.ljung_box_table(df),
            "arch_lm": diagnostics.arch_lm_table(df), "gjr": diagnostics.gjr_garch(df)}


def load_or_stop(loader, message, command):
    """Return loader(). If a file is missing, altered or out of date, show what to run and stop the page."""
    try:
        return loader()
    except (OSError, ValueError, KeyError):
        st.error(f"{message} In the project folder, run the command below, then reload this page.")
        st.code(command, language=None)
        st.stop()


def load_inputs():
    """Everything the pages read from disk, as a namespace. Nothing here fits a model."""
    return SimpleNamespace(
        df=load_or_stop(cached_panel, "The price files in data/raw are missing or do not match data/manifest.json.",
                        "git checkout -- data"),
        order=load_or_stop(load_order, "The saved ARIMA order is missing or unreadable.", "python -m src.diagnostics"),
        stats=load_or_stop(lambda: pd.read_csv(ROOT / "out" / "summary_stats.csv", index_col=0),
                           "The summary statistics file is missing.", "python -m src.diagnostics"),
        cache=load_or_stop(cached_cache, "The saved forecasts are missing or out of date.",
                           "python -m src.engine --build-cache"),
    )


def sidebar():
    """Draw the four controls shown on every page and return their values."""
    with st.sidebar:
        return {
            "P": st.slider("Evaluation days", P_MIN, P_MAX, P_DEFAULT, step=10, key="P"),
            "h": st.radio("Forecast horizon", HORIZONS, key="h", horizontal=True,
                          format_func=lambda h: "1 day" if h == 1 else f"{h} days"),
            "var_bench": st.selectbox("Variance benchmark", ["roll21", "ewma"], key="var_bench",
                                      format_func={"roll21": "Rolling 21-day", "ewma": "EWMA 0.94"}.get),
            "drop_fern": st.toggle("Exclude Winter Storm Fern (sensitivity)", key="drop_fern"),
        }


def context():
    """Inputs, sidebar values and the selected evaluation days (`part`), passed to every page."""
    inputs, chosen = load_inputs(), sidebar()
    part = slice_eval(inputs.cache, chosen["P"], chosen["drop_fern"])[chosen["h"]]
    return SimpleNamespace(**vars(inputs), **chosen, part=part)


def horizon_text(h):
    """'1 day ahead' or '5 days ahead'."""
    return f"{h} day{'s' if h > 1 else ''} ahead"


def page_header(title, ctx):
    """Page title and one line stating the active settings."""
    st.title(title, anchor=False)
    days = ctx.part["target_date"]
    sample = "full sample"
    if ctx.drop_fern:
        sample = (f"excluding Winter Storm Fern ({FERN[0]} to {FERN[1]}). The Diebold-Mariano test treats the "
                  "remaining days as consecutive")
    caption(f"{len(days)} evaluation days, {days.iloc[0].date()} to {days.iloc[-1].date()}, "
            f"{horizon_text(ctx.h)}, {sample}.")


def caption(text):
    """Small slate text under a title, chart or table. st.caption is not used: its grey is too faint to read easily."""
    st.markdown(f":small[:gray[{text}]]")


def p_text(p):
    """A p-value with 3 decimals, or <0.001."""
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def is_significant(row):
    """True if the two-sided Diebold-Mariano p-value is below 5%."""
    return row["p_value"] < ALPHA


def scoreboard_table(board):
    """Style one table from src.evaluation.scoreboard. Cells keep full precision; only the display is rounded."""
    yes = board.apply(is_significant, axis=1)
    show = pd.DataFrame({
        "Model": board["model"].map(NAMES),
        "Benchmark": board["benchmark"].map({**NAMES, "arima": "ARIMA (rival)"}),
        "Loss": board["loss"].map(LOSSES),
        "Model loss": board["model_loss"], "Benchmark loss": board["benchmark_loss"], "Ratio": board["ratio"],
        "Reading": board["label"], "DM\\*": board["dm_star"], "p-value": board["p_value"],
        "Significant at 5%": yes.map({True: "yes", False: "no"}),
    })
    colours = board["dm_star"].lt(0).map({True: f"color: {GREEN}", False: f"color: {RED}"}).where(yes, "")
    large = board.index[board["loss"] == "variance_rmse"]
    style = show.style.format({"Model loss": "{:.3f}", "Benchmark loss": "{:.3f}", "Ratio": "{:.3f}",
                               "DM\\*": "{:.2f}", "p-value": p_text})
    style = style.format("{:,.1f}", subset=pd.IndexSlice[large, ["Model loss", "Benchmark loss"]])
    return style.apply(lambda _: colours, subset=["Reading", "Significant at 5%"])


def show_table(style, *notes):
    """Show a styled table with its captions close below. Headers of number columns are aligned right, like the numbers."""
    right = [{"selector": f"th.col{i}", "props": "text-align: right !important"}
             for i, dtype in enumerate(style.data.dtypes) if pd.api.types.is_numeric_dtype(dtype)]
    with st.container(gap="xsmall"):
        st.table(style.set_table_styles(right), border="horizontal", width="content")
        for note in notes:
            caption(note)


def _clause(row):
    """One loss measure in words, e.g. 'its MAE is 2.4% higher (p = 0.034, significantly worse)'."""
    side = "lower" if row["ratio"] < 1 else "higher"
    size = "" if row["loss"] == "qlike" else f"{abs(row['ratio'] - 1):.1%} "  # a % of a log-based loss misleads
    p = p_text(row["p_value"])
    p = f"p {p}" if p.startswith("<") else f"p = {p}"
    verdict = f"significantly {'better' if row['ratio'] < 1 else 'worse'}" if is_significant(row) else "not significant"
    return f"its {LOSS_IN_TEXT[row['loss']]} is {size}{side} ({p}, {verdict})"


def verdict(board, model, benchmark):
    """One sentence on model against benchmark. It says 'beats' only where the ratio is below 1 and p < 0.05."""
    rows = board[(board["model"] == model) & (board["benchmark"] == benchmark)].to_dict("records")
    wins = [LOSS_IN_TEXT[r["loss"]] for r in rows if r["ratio"] < 1 and is_significant(r)]
    claim = "beats" if wins else "does not beat"
    only = f" on {wins[0]} only" if len(wins) == 1 else ""
    return f"{NAMES[model]} {claim} {IN_TEXT[benchmark]}{only}: {' and '.join(_clause(r) for r in rows)}."
