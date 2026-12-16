"""The frame every page shares: header, panel, caption and the friendly error state. Nothing is calculated here."""
import re
from contextlib import contextmanager

import streamlit as st

from src import brand
from src.config import FERN


def horizon_text(h):  # '1 day ahead' or '5 days ahead'
    return f"{h} day{'s' if h > 1 else ''} ahead"


def caption(text):
    """Small muted text under a title, chart or table. st.caption is not used: its grey is too faint to read easily."""
    st.markdown(f":small[:gray[{text}]]")


def load_or_stop(loader, message, command):
    """Return loader(). If a file is missing, altered or out of date, explain what to run, hide the details and stop."""
    try:
        return loader()
    except (OSError, ValueError, KeyError) as error:
        st.error(f"{message} The app itself is fine; a saved file needs rebuilding. In the project folder, run the "
                 "command below, then reload this page.")
        st.code(command, language=None)
        with st.expander("Technical details"):
            st.code(f"{type(error).__name__}: {error}", language=None)
        st.stop()


def page_header(eyebrow, title, dek, ctx):
    """Eyebrow (the sidebar group), title, an optional one-line dek (None for none) and the active settings, on every page.

    The settings come from the sidebar widgets' own keys in st.session_state; the horizon comes from ctx, which the game fixes at 1 day.
    """
    st.html(brand.label(eyebrow))
    st.title(title, anchor=False)
    if dek:
        with st.container(key="subtitle"):
            st.markdown(dek)
    days, state = ctx.part["target_date"], st.session_state
    used = "" if len(days) == state["P"] else f", {len(days)} used"
    fern = (f"Winter Storm Fern excluded ({FERN[0]} to {FERN[1]}; the Diebold-Mariano test treats the remaining days as "
            "consecutive)") if state["drop_fern"] else "Winter Storm Fern included"
    bench = {"roll21": "21-day variance", "ewma": "EWMA 0.94"}[state["var_bench"]]
    caption(f"Active settings: {state['P']} evaluation days{used} ({days.iloc[0].date()} to {days.iloc[-1].date()}), "
            f"{horizon_text(ctx.h)}, variance benchmark {bench}, {fern}.")


@contextmanager
def panel(text, title=None, asset=None):
    """A bordered panel with a heading. The small label shows only if it adds something: a glyph, a race number or no heading."""
    with st.container(border=True, key=f"panel-{re.sub('[^a-z0-9]+', '-', text.lower()).strip('-')}", height="stretch"):
        if asset or not title or text.startswith("Race "):
            st.html(brand.label(text, asset))
        if title:
            st.header(title, anchor=False)
        yield
