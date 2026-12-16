"""Shared parts of the app: loading, sidebar, table formatting and verdict sentences.

No metric is calculated here. Every loss, ratio and p-value arrives finished from src.evaluation.
"""
from types import SimpleNamespace

import pandas as pd
import streamlit as st

from src import brand, diagnostics
from src.config import END, FERN, HORIZONS, P_DEFAULT, P_MAX, P_MIN, TRIM
from src.data import ROOT, load, no_price_days
from src.engine import load_cache, load_order, slice_eval

ALPHA = 0.05  # significance level used in every table and verdict
GREEN, RED = "#2F6B4A", "#9B3A32"  # text of a significant win or loss; never used in charts
NAMES = {"ols": "OLS", "arima": "ARIMA", "garch": "GARCH", "zero": "Zero forecast", "rollmean": "Rolling mean",
         "roll21": "21-day variance", "ewma": "EWMA 0.94"}
IN_TEXT = {**NAMES, "zero": "the zero forecast", "rollmean": "the rolling mean", "roll21": "the 21-day variance"}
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


def page_header(title, ctx, subtitle=None):
    """Page title, an optional one-line subtitle, and one line stating the active settings."""
    st.title(title, anchor=False)
    if subtitle:
        with st.container(key="subtitle"):
            st.markdown(subtitle)
    days = ctx.part["target_date"]
    sample = "full sample"
    if ctx.drop_fern:
        sample = (f"excluding Winter Storm Fern ({FERN[0]} to {FERN[1]}). The Diebold-Mariano test treats the "
                  "remaining days as consecutive")
    caption(f"{len(days)} evaluation days, {days.iloc[0].date()} to {days.iloc[-1].date()}, "
            f"{horizon_text(ctx.h)}, {sample}.")


def section(number, label, title, asset=None):
    """A section heading with a numbered plate, or an asset's glyph, and a short label above it."""
    with st.container(gap=None):
        st.html(brand.kicker(number, label, asset))
        st.header(title, anchor=False)


def caption(text):
    """Small slate text under a title, chart or table. st.caption is not used: its grey is too faint to read easily."""
    st.markdown(f":small[:gray[{text}]]")


def p_text(p):
    """A p-value with 3 decimals, or <0.001."""
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def p_phrase(p):
    """'p = 0.034' or 'p <0.001'."""
    return f"p {p_text(p)}" if p < 0.001 else f"p = {p_text(p)}"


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
        if len(style.data.columns) > 5:
            st.html('<p class="swipe">Swipe the table sideways to see every column.</p>')  # phones only, see app.css
        for note in notes:
            caption(note)


def _clause(row):
    """One loss measure in words, e.g. 'its MAE is 2.4% higher (p = 0.034, significantly worse)'."""
    side = "lower" if row["ratio"] < 1 else "higher"
    size = "" if row["loss"] == "qlike" else f"{abs(row['ratio'] - 1):.1%} "  # a % of a log-based loss misleads
    verdict = f"significantly {'better' if row['ratio'] < 1 else 'worse'}" if is_significant(row) else "not significant"
    return f"its {LOSS_IN_TEXT[row['loss']]} is {size}{side} ({p_phrase(row['p_value'])}, {verdict})"


def standing_text(row):
    """A row of src.evaluation.standings in words. Being ahead or behind is 'significant' only if p < 0.05."""
    if pd.isna(row["p_value"]):
        return "benchmark"
    side = "ahead" if row["lead"] > 0 else "behind"
    return f"significantly {side}" if is_significant(row) else f"{side} but not significant"


def standings_table(table, lead_title):
    """Style src.evaluation.standings as the final standings of the Race replay. lead_title states the units."""
    verdicts = table.apply(standing_text, axis=1)
    show = pd.DataFrame({"Place": range(1, len(table) + 1), "Forecast": table["model"].map(NAMES),
                         "Verdict": verdicts, lead_title: table["lead"], "DM\\*": table["dm_star"],
                         "p-value": table["p_value"]})
    colours = verdicts.map({"significantly ahead": f"color: {GREEN}", "significantly behind": f"color: {RED}"}).fillna("")
    style = show.style.format({lead_title: "{:,.1f}", "DM\\*": "{:.2f}", "p-value": p_text}, na_rep="–")
    return style.apply(lambda _: colours, subset=["Verdict"])


def hit_rates(table):
    """Style src.evaluation.hit_rate_table."""
    hits = table.rename(index=NAMES).rename_axis("Forecast").reset_index()
    hits = hits[["Forecast", "hit_rate", "share_up", "n_scored", "n_zero_return"]]
    hits.columns = ["Forecast", "Hit rate", "Always guess up", "Days scored", "Zero-return days left out"]
    return hits.style.format({"Hit rate": "{:.1%}", "Always guess up": "{:.1%}"})


def significance_note(table):
    """Why a bigger gap can be 'not significant' and a smaller one 'significant', if that happens in these standings.

    table comes from src.evaluation.standings. Otherwise returns a one-line reminder.
    """
    behind = table[table["lead"] < 0]
    noisy, steady = behind[behind["p_value"] >= ALPHA], behind[behind["p_value"] < ALPHA]
    if noisy.empty or steady.empty or noisy["lead"].min() >= steady["lead"].max():
        return "A lead during the race is not a significant win unless its p-value is below 0.05."
    far, near = noisy.loc[noisy["lead"].idxmin()], steady.loc[steady["lead"].idxmax()]
    return (f"Why is {IN_TEXT[far['model']]} further behind but not significantly, while {IN_TEXT[near['model']]} is closer but "
            "significantly behind? The Diebold-Mariano test asks whether a gap is consistent day after day, not just how "
            "big it is. A big gap built on a few extreme spike days is noisy, so the test cannot rule out luck, while a "
            "small gap that appears almost every day is reliable.")


def race_headline(board, models, benchmark):
    """(headline, explanation) for models against one benchmark, from rows of src.evaluation.scoreboard.

    A side wins only on differences with p < 0.05. The benchmark simply 'wins' only if every model is significantly
    worse on some loss and none is significantly better; otherwise the headline names the model or the loss.
    """
    rows = board[board["model"].isin(models) & (board["benchmark"] == benchmark)].to_dict("records")
    found = [r for r in rows if is_significant(r)]
    better, worse = [r for r in found if r["ratio"] < 1], [r for r in found if r["ratio"] > 1]
    rival, field = IN_TEXT[benchmark], " and ".join(NAMES[m] for m in models)
    if not found:
        low = min(rows, key=lambda r: r["p_value"])
        where = LOSS_IN_TEXT[low["loss"]] if len(models) == 1 else f"{NAMES[low['model']]}, {LOSS_IN_TEXT[low['loss']]}"
        return "no significant winner", f"{field} vs {rival}: smallest p-value {p_text(low['p_value'])} ({where})."
    parts = [f"Significantly {word}: " + ", ".join(f"{NAMES[r['model']]} on {LOSS_IN_TEXT[r['loss']]} ({p_phrase(r['p_value'])})"
                                                   for r in group) + "."
             for word, group in (("better", better), ("worse", worse)) if group]
    note = " ".join(parts) + (" Nothing else is significant." if len(found) < len(rows) else "")
    if better and worse:
        return "a split result", note
    named = " and ".join(NAMES[m] for m in models if any(r["model"] == m for r in found))
    losses = {r["loss"] for r in found}
    only = f" on {LOSS_IN_TEXT[losses.pop()]} only" if len(losses) == 1 else ""
    if better:
        return f"{named} beat{'' if ' and ' in named else 's'} {rival}{only}", note
    if len({r["model"] for r in worse}) == len(models):
        return f"{rival} wins", note
    return f"{rival} beats {named}{only}", note


def headlines(board, ctx):
    """The headline of each race on the Race card, as (headline, explanation) pairs."""
    pairs = [race_headline(board["mean"], ["ols", "arima"], "zero"),
             race_headline(board["variance"], ["garch"], ctx.var_bench)]
    return [(headline[0].upper() + headline[1:], why) for headline, why in pairs]


def mean_lanes(board):
    """Racetrack lanes for Race 1: each model's RMSE and MAE in % above or below the zero forecast's."""
    lanes = []
    for row in board[board["benchmark"] == "zero"].to_dict("records"):
        lead = 100 * (1 - row["ratio"])
        lanes.append({"model": row["model"], "label": f"{NAMES[row['model']]}, {LOSS_IN_TEXT[row['loss']]}", "lead": lead,
                      "shown": f"{abs(lead):.1f}% {'lower' if lead > 0 else 'higher'}",
                      "verdict": standing_text({**row, "lead": lead})})
    return lanes


def variance_lanes(table):
    """Racetrack lanes for Race 2, from src.evaluation.standings: the total QLIKE lead over the benchmark."""
    return [{"model": row["model"], "label": NAMES[row["model"]], "lead": row["lead"],
             "shown": brand.signed(row["lead"], 1), "verdict": standing_text(row)}
            for row in table[table["p_value"].notna()].to_dict("records")]


def nothing_text(var_bench):
    """What 'doing nothing' means on the Race card, for the variance benchmark selected in the sidebar."""
    calm = {"roll21": "the last 21 days' volatility",
            "ewma": "a running average of past volatility that counts recent days most (EWMA 0.94)"}[var_bench]
    return f"Doing nothing means forecasting no change in the price (a zero return) and {calm}."


def verdict(board, model, benchmark):
    """One sentence on model against benchmark. It says 'beats' only where the ratio is below 1 and p < 0.05."""
    rows = board[(board["model"] == model) & (board["benchmark"] == benchmark)].to_dict("records")
    wins = [LOSS_IN_TEXT[r["loss"]] for r in rows if r["ratio"] < 1 and is_significant(r)]
    claim = "beats" if wins else "does not beat"
    only = f" on {wins[0]} only" if len(wins) == 1 else ""
    return f"{NAMES[model]} {claim} {IN_TEXT[benchmark]}{only}: {' and '.join(_clause(r) for r in rows)}."
