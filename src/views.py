"""Every page except the game (src/game_page.py). Each function takes the context built in src/ui.py and draws one page, following docs/design.md."""
import pandas as pd
import streamlit as st

from src import brand, plots, ui
from src.config import FERN, LAMBDA, P_MAX, W
from src.evaluation import (
    MEAN_MEASURES,
    VARIANCE_MEASURES,
    hit_rate_table,
    loss_table,
    scoreboard,
    standings,
)
from src.ui import NAMES, SERIES, SOURCE, caption, show_table

TABLE_NOTE = ("A ratio above 1 means the model is worse. DM\\* below 0 means the model has the smaller average daily loss. "
              "p-values are two-sided.")


def _chart(fig, note, alt, key=True):
    """Show a chart with its caption: what to read, the source, then the names of the event flags if key is True."""
    with st.container(gap="xsmall"):
        st.plotly_chart(fig, theme=None, config=plots.PLOTLY_CONFIG, alt=alt)
        caption(f"{note} {plots.flag_key(fig)}" if key else note)


def _gap_title(ctx, runners, benchmark, measure):
    """Chart title built from the final standings of these runners, so it is true at every setting."""
    table = standings(ctx.part, ctx.h, runners, benchmark, measure)
    rows = table[table["p_value"].notna()].to_dict("records")
    return "Running gap: " + ", ".join(f"{NAMES[r['model']]} {ui.standing_text(r)}" for r in rows)


def race_card(ctx):
    """The answer: for each race a headline, a racetrack and the scoreboard behind them."""
    ui.page_header("Results", "Can a model beat doing nothing?", ui.nothing_text(ctx.var_bench), ctx)
    board = scoreboard(ctx.part, ctx.h, ctx.var_bench)
    (race1, why1), (race2, why2) = ui.headlines(board, ctx)
    with st.container(key="kpis"):
        cells = st.columns([5, 5, 3, 3], gap="small")
        for cell, name, value in zip(cells, ("Race 1: return", "Race 2: volatility", "Days raced", "Horizon"),
                                     (race1, race2, f"{len(ctx.part)}", "1 day" if ctx.h == 1 else f"{ctx.h} days"), strict=True):
            cell.metric(name, value, border=True, height="stretch")
    with ui.panel("Race 1: forecasting the return", race1):
        st.markdown(why1)
        with st.container(gap="xsmall"):
            st.html(brand.track(ui.mean_lanes(board["mean"]), NAMES["zero"]))
            caption("Each runner's average error compared with the zero forecast's. Left of the chequered line is worse, right "
                    "is better.")
        show_table(ui.scoreboard_table(board["mean"]), TABLE_NOTE, SOURCE, alt="Scoreboard of race 1, the return forecasts")
    runners, benchmark, measure, _ = race_setup("Race 2: variance, QLIKE", ctx.var_bench)
    with ui.panel("Race 2: forecasting the volatility", race2):
        st.markdown(why2)
        with st.container(gap="xsmall"):
            st.html(brand.track(ui.variance_lanes(standings(ctx.part, ctx.h, runners, benchmark, measure)), NAMES[benchmark]))
            caption(f"Total QLIKE lead over {ui.IN_TEXT[benchmark]} after {len(ctx.part)} days. QLIKE is the main measure in "
                    "this race; the table also has variance-RMSE.")
        show_table(ui.scoreboard_table(board["variance"]), TABLE_NOTE, SOURCE, alt="Scoreboard of race 2, the variance forecasts")


# Race replay: name in the selector -> (runners, benchmark, loss, unit of the daily loss)
# Race 2 is stored with the 21-day variance as benchmark; race_setup swaps in the one chosen in the sidebar
RACES = {
    "Race 1: returns, squared loss": (["ols", "arima", "rollmean"], "zero", "rmse", "%²"),
    "Race 1: returns, absolute loss": (["ols", "arima", "rollmean"], "zero", "mae", "%"),
    "Race 2: variance, QLIKE": (["garch", "ewma"], "roll21", "qlike", "no unit"),
}


def race_setup(race, var_bench):
    """(runners, benchmark, loss, unit) of a race. In Race 2 GARCH and the other variance benchmark chase var_bench."""
    runners, benchmark, measure, unit = RACES[race]
    if measure == "qlike" and var_bench != benchmark:
        runners, benchmark = ["garch", benchmark], var_bench
    return runners, benchmark, measure, unit


def race_replay(ctx):
    """The horse race replayed day by day, then the final standings."""
    ui.page_header("Results", "Race replay", None, ctx)
    st.markdown("Press Play. Each runner's position is its total loss advantage over the benchmark so far: right of the "
                "chequered line is ahead, left is behind.")
    with ui.panel("Track"):
        race = st.selectbox("Race", list(RACES), key="race", width=360)
        runners, benchmark, measure, unit = race_setup(race, ctx.var_bench)
        settings = f"{race}-{benchmark}-{ctx.P}-{ctx.h}-{ctx.drop_fern}"  # a new key restarts the replay on a new setting
        table = standings(ctx.part, ctx.h, runners, benchmark, measure)
        verdicts = dict(zip(table["model"], table.apply(ui.standing_text, axis=1), strict=True))
        with st.container(gap="xsmall"):
            fig = plots.replay_fig(ctx.part, NAMES, runners, benchmark, measure, f"Lead over {ui.IN_TEXT[benchmark]}, {unit}",
                                   verdicts)
            st.plotly_chart(fig, theme=None, key=f"replay-{settings}", config=plots.PLOTLY_CONFIG,
                            alt="Animated race. The table below gives the final positions.")
            caption(f"Each lane ends with the lead so far; the verdict appears on the last day. Source: FRED DHHNGSP and saved "
                    f"forecasts, {ui.horizon_text(ctx.h)}, {len(ctx.part)} days, shown in {plots.REPLAY_FRAMES} steps.")
    note = "A positive lead means a smaller total loss than the benchmark. DM\\* below 0 also means the forecast is ahead."
    if measure == "qlike":
        note += f" The benchmark is {ui.IN_TEXT[benchmark]}, as selected in the sidebar."
    with ui.panel(f"After {len(ctx.part)} days", "Final standings"):
        show_table(ui.standings_table(table, f"Final lead ({unit})"), note, ui.significance_note(table),
                   alt="Final standings of the race")


def data(ctx):
    """Prices, returns, summary statistics and how missing days were handled."""
    df, filled = ctx.df, ctx.df.attrs["ffilled_days"]
    ui.page_header("Analysis", "Data", None, ctx)
    with ui.panel("Natural gas, USD per MMBtu", "Henry Hub gas", "hh"):
        _chart(plots.price_fig(df["hh_price"]), f"Spot price. Source: FRED DHHNGSP, {len(df):,} trading days. "
               "This page always shows the whole sample.", "Henry Hub gas price on a log scale, with event flags")
        _chart(plots.returns_fig(df["r_hh"], "Henry Hub", "hh", 300), "Daily returns. Source: FRED DHHNGSP. Percent log "
               "returns, 100 × ln(today's price / previous price), so a fall can exceed 100%. Flags as above.",
               "Daily Henry Hub returns", key=False)
    left, right = st.columns(2, gap="small")
    with left, ui.panel("Crude oil, USD per barrel", "WTI oil", "wti"):
        _chart(plots.returns_fig(df["r_wti"], "WTI oil", "wti"), "Daily returns. Source: FRED DCOILWTICO. The returns for 20 "
               "and 21 April 2020 are undefined because the oil price was negative. Flags as above.",
               "Daily WTI oil returns", key=False)
    with right, ui.panel("Currency, broad trade-weighted index", "US dollar index", "usd"):
        _chart(plots.returns_fig(df["r_usd"], "US dollar index", "usd"), "Daily returns. Source: FRED DTWEXBGS. The vertical "
               "scales of the three return charts differ. Flags as above.", "Daily dollar index returns", key=False)
    stats = ctx.stats.rename(index=SERIES).rename_axis("Series").reset_index()
    stats.columns = ["Series", "Days", "Mean (%)", "Std. dev. (%)", "Skewness", "Excess kurtosis", "Min (%)", "Max (%)",
                     "Jarque-Bera p"]
    numbers = {c: "{:,.3f}" for c in stats.columns[2:8]}
    with ui.panel("The three series compared", "Summary statistics of daily returns"):
        show_table(stats.style.format({**numbers, "Days": "{:,.0f}", "Jarque-Bera p": ui.p_text}),
                   "Source: out/summary_stats.csv. Excess kurtosis is 0 for a normal distribution, so all three series have "
                   "fat tails.", alt="Summary statistics of the three return series")
    with ui.panel("Calendar", "Missing days"):
        st.markdown(f"FRED gives no Henry Hub price on {ui.cached_no_price_days()} days, mostly holidays, and those days are "
                    f"left out. On some Henry Hub trading days another price is missing, so the last known one is carried "
                    f"forward: {filled['wti']} days for WTI oil and {filled['usd']} for the dollar index.")


def _equations(ctx):
    """One panel per model: its equation and one line of settings."""
    p, q = ctx.order["order"]
    with ui.panel("Race 1, the return", "OLS"):
        brand.equation("ols", r"r_{t+h} = \beta_0 + \beta_1 r_{\mathrm{WTI},t} + \beta_2 r_{\mathrm{USD},t} + \beta_3 r_t + \varepsilon_{t+h}")
        st.markdown("Today's oil, dollar and gas returns predict the gas return h days ahead. A separate regression is fitted "
                    "for each horizon.")
    left, right = st.columns(2, gap="small")
    with left, ui.panel("Race 1, the return, from its own past", f"ARIMA({p},0,{q})"):
        ar = " + ".join(rf"\phi_{i} (r_{{t-{i}}} - \mu)" for i in range(1, p + 1))
        ma = "".join(rf" + \theta_{i} \varepsilon_{{t-{i}}}" for i in range(1, q + 1))
        brand.equation("arima", rf"r_t - \mu = {ar} + \varepsilon_t{ma}")
        st.markdown(f"The order has the lowest BIC ({ctx.order['bic']:,.1f}) of 16 candidates, p and q from 0 to 3. It was "
                    f"chosen once, on data up to {ctx.order['last_used_date']}, before any evaluation day.")
    with right, ui.panel("Race 2, the volatility", "GARCH(1,1) with t errors"):
        brand.equation("garch_mean", r"r_t = \mu + \varepsilon_t, \quad \varepsilon_t = \sigma_t z_t, \quad z_t \sim t_\nu")
        brand.equation("garch_var", r"\sigma^2_t = \omega + \alpha \varepsilon^2_{t-1} + \beta \sigma^2_{t-1}")
        st.markdown("Today's variance depends on yesterday's surprise and yesterday's variance. The t distribution allows for "
                    "extreme days. The 5-day forecast is the variance of day 5, not the sum over five days.")
    caption(f"All three models are fitted again at every forecast date on the latest {W:,} trading days. "
            "Returns are in % and variances in %².")


def _two_lag_table(table, stat, keys):
    """Turn a long table (one row per lag) into one row per series, with lags 10 and 20 side by side."""
    wide = table.unstack("lag")
    out = wide.index.to_frame(index=False).rename(columns=keys)
    out["Series"] = out["Series"].map(SERIES)
    for lag in (10, 20):
        out[f"Statistic ({lag})"] = wide[(stat, lag)].to_numpy()
        out[f"p-value ({lag})"] = wide[("pvalue", lag)].to_numpy()
    return out.style.format({c: ui.p_text if c.startswith("p-value") else "{:,.3f}" for c in out.columns[len(keys):]})


def models(ctx):
    """Equations, settings and descriptive diagnostics."""
    ui.page_header("Analysis", "Models", None, ctx)
    _equations(ctx)
    tables = ui.diagnostic_tables()
    adf = tables["adf"].rename(index=SERIES).rename_axis("Series").reset_index()
    adf.columns = ["Series", "Statistic", "p-value", "Lags used", "Days"]
    gjr = tables["gjr"][["gamma", "gamma_pvalue", "alpha", "beta", "persistence", "nobs"]].reset_index(drop=True)
    gjr.columns = ["Asymmetry γ", "p-value of γ", "α", "β", "Persistence α + β + γ/2", "Days"]
    left, right = st.columns(2, gap="small")
    with left, ui.panel("Augmented Dickey-Fuller test", "Are returns stationary?"):
        show_table(adf.style.format({"Statistic": "{:.3f}", "p-value": ui.p_text, "Lags used": "{:.0f}", "Days": "{:,.0f}"}),
                   "Yes: a unit root is rejected for all three series, so ARIMA needs no differencing. Full sample, descriptive.",
                   alt="Augmented Dickey-Fuller test results")
    with right, ui.panel("ARCH-LM test", "Does volatility cluster?"):
        show_table(_two_lag_table(tables["arch_lm"], "lm_stat", {"series": "Series"}),
                   "Yes: constant variance is rejected for all three series, which is the reason for using GARCH. "
                   "Number of lags in brackets. Full sample, descriptive.", alt="ARCH-LM test results")
    with ui.panel("Ljung-Box test", "Is there autocorrelation?"):
        show_table(_two_lag_table(tables["ljung_box"], "lb_stat", {"series": "Series", "of": "Applied to"}),
                   "Yes, at the 5% level, and much more strongly in squared returns for all three series. The test assumes "
                   "constant variance, so it overstates the evidence for the returns themselves. Number of lags in brackets. "
                   "Full sample, descriptive.",
                   alt="Ljung-Box test results")
    with ui.panel("GJR-GARCH", "Do price falls raise volatility more?"):
        show_table(gjr.style.format({"p-value of γ": ui.p_text, "Days": "{:,.0f}"}, precision=3),
                   "There is no evidence that they do, so the race uses the symmetric GARCH. Persistence is almost exactly 1: "
                   f"volatility shocks fade very slowly. Henry Hub returns up to {ctx.order['last_used_date']} only; this "
                   "model is not in the race.", alt="GJR-GARCH estimates")


def mean_race(ctx):
    """Return forecasts: verdict, charts, full table and hit rates."""
    ui.page_header("Analysis", "Mean race", None, ctx)
    board = (boards := scoreboard(ctx.part, ctx.h, ctx.var_bench))["mean"]
    sample = f"Source: FRED DHHNGSP and saved forecasts, {ui.horizon_text(ctx.h)}, {len(ctx.part)} days."
    with ui.panel("Result", ui.headlines(boards, ctx)[0][0]):
        st.markdown(f"{ui.verdict(board, 'ols', 'zero')}\n\n{ui.verdict(board, 'arima', 'zero')}")
    raw = loss_table(ctx.part, ["ols", "arima", "zero", "rollmean"], MEAN_MEASURES)
    miss = ", ".join(f"{NAMES[m]} {raw.loc[m, 'rmse']:.2f}%" for m in ("zero", "ols", "arima"))
    with ui.panel("Forecasts", f"Typical daily miss (RMSE): {miss}"):
        _chart(plots.forecast_fig(ctx.part, NAMES), "Opens on the last 120 days; double-click the chart to see all of them. "
               f"Forecasts are much smaller than actual moves. {sample}", "Realised returns with the OLS, ARIMA and zero "
               "forecasts", key=False)
    with ui.panel("The race so far", _gap_title(ctx, ["ols", "arima"], "zero", "rmse")):
        _chart(plots.mean_gap_fig(ctx.part, NAMES), "A line going down means the model is winning. Each line adds up the "
               f"model's squared error minus the benchmark's, day by day. {sample}", "Cumulative squared-error gaps")
    with ui.panel("Scoreboard", "Full results"):
        show_table(ui.scoreboard_table(board), f"{TABLE_NOTE} The test uses daily squared errors for RMSE and daily absolute "
                   "errors for MAE.", alt="Scoreboard of the return forecasts")
    losses = raw.rename(index=NAMES, columns=ui.LOSSES).rename_axis("Forecast").reset_index()
    left, right = st.columns(2, gap="small")
    with left, ui.panel("All four forecasts", "Average loss of every forecast"):
        show_table(losses.style.format(precision=2),
                   f"The rolling mean is the average of the last {W:,} returns, a secondary benchmark.",
                   alt="Average loss of the four return forecasts")
    with right, ui.panel("Hit rates", "How often is the direction right?"):
        if ctx.h == 1:
            show_table(ui.hit_rates(hit_rate_table(ctx.part)), "Compare each hit rate with \"always guess up\" on the same "
                       "days, not with 50%. Days with an unchanged price are "
                       "left out. No significance test is applied to hit rates.", alt="Hit rates")
        else:
            st.markdown("Hit rates are calculated for 1-day-ahead forecasts only. Choose 1 day in the sidebar to see them.")


def volatility_race(ctx):
    """Variance forecasts: verdict, charts and full table."""
    ui.page_header("Analysis", "Volatility race", None, ctx)
    boards = scoreboard(ctx.part, ctx.h, ctx.var_bench)
    benchmarks = [ctx.var_bench, "ewma" if ctx.var_bench == "roll21" else "roll21"]  # the selected one first
    board = boards["variance"]
    sample = f"Source: FRED DHHNGSP and saved forecasts, {ui.horizon_text(ctx.h)}, {len(ctx.part)} days."
    fern = "The shaded days are " + ("excluded from this sample." if ctx.drop_fern else "the ones the Winter Storm Fern setting removes.")
    with ui.panel("Result", ui.headlines(boards, ctx)[1][0]):
        st.markdown(ui.verdict(board, "garch", ctx.var_bench))
    with ui.panel("Forecasts", "Forecast volatility and the size of actual moves"):
        _chart(plots.volatility_fig(ctx.part, NAMES, benchmarks), "Lines show the square root of each variance forecast; bars "
               f"show the absolute daily return. {sample}", "Volatility forecasts over absolute returns")
    with ui.panel("The race so far", _gap_title(ctx, ["garch"], ctx.var_bench, "qlike")):
        _chart(plots.qlike_gap_fig(ctx.part, NAMES, benchmarks), "A line going down means the model is winning. Each line "
               f"adds up GARCH's QLIKE minus the benchmark's, day by day. {fern} {sample}", "Cumulative QLIKE gaps")
    with ui.panel("Scoreboard", "Full results"):
        show_table(ui.scoreboard_table(board),
                   f"{TABLE_NOTE} QLIKE is the main measure here, because a few extreme days dominate variance-RMSE. "
                   "The true variance cannot be observed, so the squared return stands in for it.",
                   alt="Scoreboard of the variance forecasts")
    losses = loss_table(ctx.part, ["garch", *benchmarks], VARIANCE_MEASURES).rename(index=NAMES, columns=ui.LOSSES)
    losses = losses.rename_axis("Forecast").reset_index()
    with ui.panel("All three forecasts", "Average loss of every forecast"):
        show_table(losses.style.format("{:,.2f}", subset=list(losses.columns[1:])),
                   "Variance-RMSE is in squared percent. QLIKE has no unit, and only differences between forecasts matter.",
                   alt="Average loss of the three variance forecasts")


CHOICES = [
    ("Percent log returns", "Prices drift and returns do not, and percent units help GARCH to converge."),
    (f"Rolling window of {W:,} days", "Long enough to estimate GARCH, short enough to adapt when the market changes."),
    ("Every model fitted again each day", "Each forecast uses everything known on that day and nothing later."),
    ("ARIMA order chosen once, early", "Choosing it on evaluation days would leak their results into the model."),
    ("Zero forecast as main mean benchmark", "Daily returns are close to unpredictable, so zero is hard to beat."),
    ("21-day variance as main variance benchmark", "It is the simplest common measure: one trading month of returns."),
    (f"EWMA {LAMBDA} as second variance benchmark", "It is the standard RiskMetrics setting for daily data."),
    ("QLIKE as main variance loss", "It ranks forecasts correctly even though the squared return is a noisy stand-in."),
    ("Last known price carried forward, up to 3 days", "It keeps every Henry Hub trading day and uses no later price."),
    ("Undefined oil returns set to 0 as inputs", "The oil price was negative on 2020-04-20, so no log return exists."),
    ("Winter Storm Fern sensitivity", f"Fixed in advance: {FERN[0]} to {FERN[1]}, to see if a few days drive the result."),
]


def method(ctx):
    """Timeline, Diebold-Mariano test and the reasons for each design choice."""
    ui.page_header("About", "Method", None, ctx)
    with ui.panel("Timeline", "Which dates are used for what"):
        _chart(plots.timeline_fig(ctx.df.index, ctx.order, ctx.part), f"The {W:,}-day estimation window moves forward one day "
               f"at a time. The ARIMA order is chosen before the longest evaluation period offered, {P_MAX} days. {SOURCE}.",
               "Timeline of the order selection, estimation and evaluation periods")
    with ui.panel("Diebold-Mariano test", "Is a difference in loss significant?"):
        for i, formula in enumerate((r"d_t = L^{model}_t - L^{benchmark}_t", r"DM = \frac{\bar d}{\sqrt{\hat V / P}}",
                        r"\hat V = \hat\gamma_0 + 2 \sum_{k=1}^{h-1} \left(1 - \frac{k}{h}\right) \hat\gamma_k",
                        r"DM^* = DM \sqrt{\frac{P + 1 - 2h + h(h-1)/P}{P}}", r"p = 2 \Pr\left(t_{P-1} > |DM^*|\right)")):
            brand.equation(f"dm{i}", formula)  # one per line, so that none is cut off on a phone
        st.markdown("P is the number of evaluation days, h the horizon and γ the autocovariance of the daily loss gap d. "
                    "Forecasts several days ahead overlap, which the sum corrects for. DM\\* adds the small-sample correction "
                    "of Harvey, Leybourne and Newbold.")
    with ui.panel("Reasons", "Design choices"):
        st.table(pd.DataFrame(CHOICES, columns=["Choice", "Reason"]).style.hide(axis="index"), border="horizontal")
    with ui.panel("What to keep in mind", "Limits"):
        st.markdown("The dollar index is published with a delay, so its value for a given day was not yet available that day. "
                    "Other one-day price spikes stay in the sample and weigh heavily on RMSE and variance-RMSE: January "
                    "2025, and January 2024 when 720 or more evaluation days are chosen.")
