"""Streamlit app: reads the saved forecasts and displays the horserace. Run: python -m streamlit run app.py"""
from functools import partial

import streamlit as st

from src import brand, game_page, ui, views
from src.data import ROOT

# Sidebar group -> (page title, Material icon, function that draws the page); the first page is the start page
PAGES = {
    "Results": [("Race card", "scoreboard", views.race_card), ("Race replay", "play_circle", views.race_replay)],
    "Analysis": [("Data", "show_chart", views.data), ("Models", "function", views.models),
                 ("Mean race", "trending_flat", views.mean_race), ("Volatility race", "ssid_chart", views.volatility_race)],
    "About": [("Method", "menu_book", views.method)],
    "Play": [("Beat the model", "sports_esports", game_page.beat_the_model)],
}

st.set_page_config(page_title="Henry Hub Horserace", page_icon=":material/flag:", layout="wide")
st.html(ROOT / "static" / "app.css")
ctx = ui.context()
with st.container(key="topbar"):
    st.html(brand.top_bar())
st.html(brand.ticker(ctx.df))  # drawn before the page, so it stays put when the page or a setting changes
st.navigation({group: [st.Page(partial(draw, ctx), title=title, icon=f":material/{icon}:",
                               url_path=draw.__name__.replace("_", "-"), default=draw is views.race_card)
                       for title, icon, draw in pages] for group, pages in PAGES.items()}, expanded=True).run()
