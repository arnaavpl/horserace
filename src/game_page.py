"""The "Beat the model" page: a 10-round game against the saved forecasts. The rules are in src/game.py."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import streamlit as st

from src import brand, game, plots, ui
from src.engine import slice_eval
from src.evaluation import hit_rate_table
from src.ui import caption, show_table


def _new_match(pool, settings):
    """Start a match: a fresh seed, its ten origins and no calls yet."""
    seed = int(np.random.default_rng().integers(2**31))
    st.session_state["match"] = {"seed": seed, "settings": settings, "origins": game.draw_origins(pool, seed),
                                 "calls": [], "revealed": False, "saved": False}


def _controls(ctx):
    """Storm toggle and New match button. Returns the match, starting one if needed."""
    match = st.session_state.get("match")
    if match and "storm" not in st.session_state:  # back from another page: the toggle matches the open match
        st.session_state["storm"] = match["settings"][2]
    stormy = game.storm_days(ctx.part, ctx.df.index)
    enough = len(stormy) >= game.ROUNDS
    if not enough:
        st.session_state["storm"] = False
    buttons = st.container(horizontal=True, vertical_alignment="center", gap="medium")
    pressed = buttons.button("New match")
    storm = buttons.toggle("Storm mode: only days near a major event", key="storm", disabled=not enough,
                           help=f"Draws rounds from days within {game.STORM_DAYS} trading days of a major event.")
    if not enough:
        caption(f"Storm mode needs at least {game.ROUNDS} such days and these settings have {len(stormy)}. "
                "Choose more evaluation days or include Winter Storm Fern.")
    settings = (ctx.P, ctx.drop_fern, storm)
    if pressed or match is None or (match["settings"] != settings and not match["calls"]):
        _new_match(stormy if storm else ctx.part, settings)
    elif match["settings"] != settings:
        caption("The new settings apply from the next match. Press New match to use them now.")
    return st.session_state["match"]


def _results(ctx, match):
    """(row, history, limits, actual, calls) for every round called so far, recomputed from the cache."""
    saved = ctx.cache[1].set_index("origin_date")
    out = []
    for origin, yours in zip(match["origins"], match["calls"], strict=False):
        row, limits = saved.loc[origin], game.thresholds(ctx.df["r_hh"], origin)
        out.append((row, limits, *game.play_round(row, limits, yours)))
    return out


def _chart(past, reveal=None):
    with st.container(gap="xsmall"):
        st.plotly_chart(plots.game_fig(past, reveal), theme=None, key="game-chart", config=plots.PLOTLY_CONFIG,
                        alt="Henry Hub price and returns up to the day before the call")
        caption(f"Henry Hub spot price and daily percent log return, {len(past)} trading days up to "
                f"{past.index[-1].date()}{', then the next trading day (dotted)' if reveal else ''}. Source: FRED DHHNGSP.")


@st.fragment
def _ask(ctx, match, number):
    """Show the past and take the two calls. A fragment: choosing a call reruns only this panel, not the page."""
    origin = match["origins"][number]
    low, high = game.thresholds(ctx.df["r_hh"], origin)
    with ui.panel(f"Round {number + 1}", "Call the next trading day"):
        _chart(game.history(ctx.df, origin))
        key = f"{match['seed']}-{number}"
        left, right = st.columns(2)
        way = left.segmented_control("Will the price go up or down?", ["Up", "Down"], key=f"way-{key}")
        size = right.segmented_control(
            "How big will the move be, in either direction?", game.REGIMES, key=f"size-{key}",
            format_func={"Calm": f"Calm ≤{low:.2f}%", "Normal": f"Normal ≤{high:.2f}%", "Wild": f"Wild >{high:.2f}%"}.get)
        caption(f"Calm: up to {low:.2f}%. Normal: up to {high:.2f}%. Wild: more. The limits split the {game.REGIME_DAYS} "
                "trading days before this date into three equal groups.")
        if way is None or size is None:
            caption("Pick a direction and a size to reveal.")
        if st.button("Reveal", type="primary", disabled=way is None or size is None):
            match["calls"].append((way, size))
            match["revealed"] = True
            st.toast(f"Locked in: {way}, {size}.")
            st.rerun()


def _reveal(ctx, match, result):
    """Extend the chart by one day and show every call."""
    row, limits, actual, calls = result
    price = ctx.df.loc[row["target_date"], "hh_price"]
    won = game.points(actual, calls["you"])
    said = {(1, 1): "both calls right", (1, 0): "the direction right and the regime wrong",
            (0, 1): "the regime right and the direction wrong", (0, 0): "both calls wrong"}[won]
    if actual[0] is None:
        said = f"the regime {'right' if won[1] else 'wrong'}"
    moved = "did not move, so nobody gets the direction point" if actual[0] is None else f"went {actual[0].lower()}"
    rows = [("What happened", actual[0] or "No change", actual[1], "–")]
    rows += [(name, calls[p][0] or "–", calls[p][1] or "–", str(sum(game.points(actual, calls[p]))))
             for p, name in game.PLAYERS.items()]
    rows.append(("Zero forecast", "no call", "–", "–"))
    number = len(match["calls"])
    with ui.panel(f"Round {number}, revealed", f"The price {moved}"):
        _chart(game.history(ctx.df, match["origins"][number - 1]), (row["target_date"], price, row["y"]))
        st.markdown(f"A return of {brand.signed(row['y'], 2)}% to {price:.2f} USD per MMBtu, a {actual[1].lower()} day. You got {said}.")
        show_table(pd.DataFrame(rows, columns=["Player", "Direction", "Regime", "Points"]).style,
                   f"Calm is up to {limits[0]:.2f}% and Normal up to {limits[1]:.2f}%. The zero forecast expects no change, so "
                   "it makes no direction call.", alt="Every player's calls in this round")
        if st.button("See the result" if number == game.ROUNDS else "Next round", type="primary"):
            match["revealed"] = False
            st.rerun()


def _scoreboard(board, played):
    """The running score of every player."""
    show = board.rename(index=game.PLAYERS).rename_axis("Player").reset_index()
    show.columns = ["Player", "Direction", "Regime", "Points", "Current streak", "Best streak"]
    with ui.panel("Round by round", "Scoreboard"):
        show_table(show.style.format("{:.0f}", subset=list(show.columns[1:]), na_rep="–"),
                   f"After {played} of {game.ROUNDS} rounds. One point per correct call. A streak counts rounds in a row with "
                   "at least one point. Only you make both calls, so compare the Direction and Regime columns, not the totals.",
                   "GARCH calls the regime that is most likely under its variance forecast, using your limits and a normal "
                   "distribution with mean 0, an approximation because its t degrees of freedom are not saved.",
                   alt="Points and streaks of every player")


def _finish(match, board):
    """Summary and name entry, then the leaderboard."""
    you, beaten = board.loc["you"], game.models_beaten(board)
    with ui.panel("The result", f"You outscored {beaten} of 4 models"):
        st.markdown(f"You scored {you['points']:.0f} of {2 * game.ROUNDS} points: {you['direction']:.0f} for direction and "
                    f"{you['regime']:.0f} for regime. Direction is compared with OLS, ARIMA and the rolling mean, and regime "
                    "with GARCH; a tie does not count. Ten rounds are too few to tell skill from luck.")
        if st.button("Play again", type="primary"):  # the only primary button once the match is over
            st.session_state.pop("match")
            st.rerun()
        if not match["saved"]:
            with st.form("save", border=False):
                name = game.clean_name(st.text_input("Name for the leaderboard", max_chars=20, width=360))
                if st.form_submit_button("Save score"):
                    if name:
                        game.save_score(name, int(you["points"]), beaten, "Storm" if match["settings"][2] else "Normal")
                        match["saved"] = True
                        st.rerun()
                    st.markdown("Enter a name with at least one letter or digit.")
    with ui.panel("Best matches", "Leaderboard"):
        _leaderboard()


def _leaderboard():
    """The ten best saved matches, or why there are none to show."""
    try:
        top = game.top_scores()
    except (OSError, ValueError):
        st.error("out/leaderboard.csv cannot be read. Delete or rename the file; the next saved score creates a new one.")
        return
    if top.empty:
        st.html('<div class="empty"><b>No scores yet</b><p>Finish a match and save your name above to start the list.</p></div>')
        return
    top.insert(0, "Place", range(1, len(top) + 1))
    top.columns = ["Place", "Date", "Name", "Points", "Models outscored", "Mode"]
    show_table(top.style, "The ten best matches saved on this computer or server, in out/leaderboard.csv. Everyone who "
               "opens this copy of the app can see them.", alt="Leaderboard of the ten best matches")


def beat_the_model(ctx):
    """The page, inside a keyed container so that static/app.css can size its controls."""
    with st.container(key="game"):
        _play(ctx)


def _play(ctx):
    """Ten rounds of calling the next day, then the models' real hit rates."""
    ctx = SimpleNamespace(**{**vars(ctx), "h": 1, "part": slice_eval(ctx.cache, ctx.P, ctx.drop_fern)[1]})
    ui.page_header("Play", "Beat the model", None, ctx)
    st.markdown("Ten past days, in date order. See the last 60 trading days, call the next one, then compare your calls "
                "with the models'. The game always uses 1-day-ahead forecasts.")
    match = _controls(ctx)
    results = _results(ctx, match)
    played = len(results)
    board = game.scoreboard([(actual, calls) for *_, actual, calls in results])
    over = played == game.ROUNDS and not match["revealed"]
    status = "Match over" if over else f"Round {played if match['revealed'] else played + 1} of {game.ROUNDS}"
    won = [sum(game.points(actual, calls["you"])) for *_, actual, calls in results]
    st.progress(played / game.ROUNDS, text=f"{played} of {game.ROUNDS} rounds played")
    st.html(brand.arcade(board, won, status, game.ROUNDS, match["settings"][2]))
    streak = int(board.loc["you", "current_streak"])
    if match["revealed"] and streak >= 2 and match.get("toasted") != played:  # once per round
        match["toasted"] = played
        st.toast(f"Streak: {streak} rounds in a row with a point.")
    if match["revealed"]:
        _reveal(ctx, match, results[-1])
    elif not over:
        _ask(ctx, match, played)
    else:
        _finish(match, board)
    if played:
        _scoreboard(board, played)
    with ui.panel("Beyond ten rounds", "The models' real hit rates"):
        show_table(ui.hit_rates(hit_rate_table(ctx.part)), f"All {len(ctx.part)} evaluation days, 1 day ahead. "
                   "Compare each hit rate with \"always guess up\" on the same days. Days with an unchanged price "
                   "are left out. GARCH forecasts volatility, not direction, so it has no hit rate.", alt="Hit rates over all evaluation days")
