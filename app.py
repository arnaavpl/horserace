"""Streamlit app: reads the saved forecasts and displays the horserace. Run: python -m streamlit run app.py"""
from functools import partial

import streamlit as st

from src import brand, game_page, ui, views
from src.data import ROOT

PAGES = [("Race card", views.race_card), ("Race replay", views.race_replay), ("Data", views.data),
         ("Models", views.models), ("Mean race", views.mean_race), ("Volatility race", views.volatility_race), ("Method", views.method),
         ("Beat the model", game_page.beat_the_model)]

st.set_page_config(page_title="Henry Hub horserace", layout="wide")
st.html(ROOT / "static" / "app.css")
ctx = ui.context()
st.html(brand.masthead(ctx.df))  # drawn before the page, so it stays put when the page or a setting changes
st.navigation([st.Page(partial(draw, ctx), title=title, url_path=draw.__name__.replace("_", "-"), default=i == 0)
               for i, (title, draw) in enumerate(PAGES)]).run()
