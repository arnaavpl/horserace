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


def _chart(fig, note, key=True):
    """Show a chart with its caption: what to read, the source, then the names of the event flags if key is True."""
    with st.container(gap="xsmall"):
        st.plotly_chart(fig, theme=None)
        caption(f"{note} {plots.flag_key(fig)}" if key else note)


def _benchmarks(ctx):
    """Both variance benchmarks, the selected one first."""
    return [ctx.var_bench, "ewma" if ctx.var_bench == "roll21" else "roll21"]


def race_card(ctx):
    """The answer: for each race a headline, a racetrack and the scoreboard behind them."""
    ui.page_header("Can a model beat doing nothing?", ctx, ui.nothing_text(ctx.var_bench))
    board = scoreboard(ctx.part, ctx.h, ctx.var_bench)
    (race1, why1), (race2, why2) = ui.headlines(board, ctx)
    ui.section(1, "Race 1: forecasting the return", race1)
    st.markdown(why1)
    with st.container(gap="xsmall"):
        st.html(brand.track(ui.mean_lanes(board["mean"]), NAMES["zero"]))
        caption("Each runner's average error compared with the zero forecast's. Left of the chequered post is worse, right is "
                "better.")
    show_table(ui.scoreboard_table(board["mean"]))
    ui.section(2, "Race 2: forecasting the volatility", race2)
    st.markdown(why2)
    runners, benchmark, measure, _ = race_setup("Race 2: variance, QLIKE", ctx.var_bench)
    with st.container(gap="xsmall"):
        st.html(brand.track(ui.variance_lanes(standings(ctx.part, ctx.h, runners, benchmark, measure)), NAMES[benchmark]))
        caption(f"Total QLIKE lead over {ui.IN_TEXT[benchmark]} after {len(ctx.part)} days. QLIKE is the main measure in this "
                "race; the table also has variance-RMSE.")
    show_table(ui.scoreboard_table(board["variance"]), TABLE_NOTE, SOURCE)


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
    ui.page_header("Race replay", ctx)
    st.markdown("Press Play. Each runner's position is its total loss advantage over the benchmark so far: right of the "
                "chequered post is ahead, left is behind.")
    race = st.selectbox("Race", list(RACES), key="race", width=360)
    runners, benchmark, measure, unit = race_setup(race, ctx.var_bench)
    settings = f"{race}-{benchmark}-{ctx.P}-{ctx.h}-{ctx.drop_fern}"  # a new key restarts the replay when a setting changes
    with st.container(gap="xsmall"):
        st.plotly_chart(plots.replay_fig(ctx.part, NAMES, runners, benchmark, measure,
                                         f"Lead over {ui.IN_TEXT[benchmark]}, {unit}"),
                        theme=None, key=f"replay-{settings}")
        caption(f"Source: FRED DHHNGSP and saved forecasts, {ui.horizon_text(ctx.h)}, {len(ctx.part)} days, "
                f"shown in {plots.REPLAY_FRAMES} steps.")
    ui.section(1, f"After {len(ctx.part)} days", "Final standings")
    note = "A positive lead means a smaller total loss than the benchmark. DM\\* below 0 also means the forecast is ahead."
    if measure == "qlike":
        note += f" The benchmark is {ui.IN_TEXT[benchmark]}, as selected in the sidebar."
    table = standings(ctx.part, ctx.h, runners, benchmark, measure)
    show_table(ui.standings_table(table, f"Final lead ({unit})"), note, ui.significance_note(table))


def data(ctx):
    """Prices, returns, summary statistics and how missing days were handled."""
    df, filled = ctx.df, ctx.df.attrs["ffilled_days"]
    ui.page_header("Data", ctx)
    ui.section(None, "Natural gas, USD per MMBtu", "Henry Hub gas", "hh")
    _chart(plots.price_fig(df["hh_price"]), f"Spot price. Source: FRED DHHNGSP, {len(df):,} trading days. "
           "This page always shows the whole sample.")
    _chart(plots.returns_fig(df["r_hh"], "Henry Hub", "hh", 300), "Daily returns. Source: FRED DHHNGSP. Percent log returns, "
           "100 × ln(today's price / previous price), so a fall can exceed 100%. Flags as above.", key=False)
    left, right = st.columns(2, gap="medium")
    with left:
        ui.section(None, "Crude oil, USD per barrel", "WTI oil", "wti")
        _chart(plots.returns_fig(df["r_wti"], "WTI oil", "wti"), "Daily returns. Source: FRED DCOILWTICO. The returns for 20 "
               "and 21 April 2020 are undefined because the oil price was negative. Flags as above.", key=False)
    with right:
        ui.section(None, "Currency, broad trade-weighted index", "US dollar index", "usd")
        _chart(plots.returns_fig(df["r_usd"], "US dollar index", "usd"), "Daily returns. Source: FRED DTWEXBGS. The vertical "
               "scales of the three return charts differ. Flags as above.", key=False)
    ui.section(1, "The three series compared", "Summary statistics of daily returns")
    stats = ctx.stats.rename(index=SERIES).rename_axis("Series").reset_index()
    stats.columns = ["Series", "Days", "Mean (%)", "Std. dev. (%)", "Skewness", "Excess kurtosis", "Min (%)", "Max (%)",
                     "Jarque-Bera p"]
    numbers = {c: "{:.2f}" for c in stats.columns[3:8]}
    show_table(stats.style.format({**numbers, "Days": "{:,.0f}", "Mean (%)": "{:.3f}", "Jarque-Bera p": ui.p_text}),
               "Source: out/summary_stats.csv. Excess kurtosis is 0 for a normal distribution, so all three series have "
               "fat tails.")
    ui.section(2, "Calendar", "Missing days")
    st.markdown(f"FRED gives no Henry Hub price on {ui.cached_no_price_days()} days, mostly holidays, and those days are "
                f"left out. On some Henry Hub trading days another price is missing, so the last known one is carried "
                f"forward: {filled['wti']} days for WTI oil and {filled['usd']} for the dollar index.")


def _equations(ctx):
    """Model equations with one line of settings each."""
    p, q = ctx.order["order"]
    ui.section(1, "Race 1, the return", "OLS")
    st.latex(r"r_{t+h} = \beta_0 + \beta_1 r_{\mathrm{WTI},t} + \beta_2 r_{\mathrm{USD},t} + \beta_3 r_t + \varepsilon_{t+h}")
    st.markdown("Today's oil, dollar and gas returns predict the gas return h days ahead. A separate regression is fitted "
                "for each horizon.")
    ui.section(2, "Race 1, the return", f"ARIMA({p},0,{q})")
    ar = " + ".join(rf"\phi_{i} (r_{{t-{i}}} - \mu)" for i in range(1, p + 1))
    ma = "".join(rf" + \theta_{i} \varepsilon_{{t-{i}}}" for i in range(1, q + 1))
    st.latex(rf"r_t - \mu = {ar} + \varepsilon_t{ma}")
    st.markdown(f"The order has the lowest BIC ({ctx.order['bic']:,.1f}) of 16 candidates, p and q from 0 to 3. It was "
                f"chosen once, on data up to {ctx.order['last_used_date']}, before any evaluation day.")
    ui.section(3, "Race 2, the volatility", "GARCH(1,1) with t errors")
    st.latex(r"r_t = \mu + \varepsilon_t, \quad \varepsilon_t = \sigma_t z_t, \quad z_t \sim t_\nu")
    st.latex(r"\sigma^2_t = \omega + \alpha \varepsilon^2_{t-1} + \beta \sigma^2_{t-1}")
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
        out[f"Statistic, {lag} lags"] = wide[(stat, lag)].to_numpy()
        out[f"p-value, {lag} lags"] = wide[("pvalue", lag)].to_numpy()
    return out.style.format({c: ui.p_text if c.startswith("p-value") else "{:,.1f}" for c in out.columns[len(keys):]})


def models(ctx):
    """Equations, settings and descriptive diagnostics."""
    ui.page_header("Models", ctx)
    _equations(ctx)
    tables = ui.diagnostic_tables()
    ui.section(4, "Augmented Dickey-Fuller test", "Are returns stationary?")
    adf = tables["adf"].rename(index=SERIES).rename_axis("Series").reset_index()
    adf.columns = ["Series", "Statistic", "p-value", "Lags used", "Days"]
    show_table(adf.style.format({"Statistic": "{:.2f}", "p-value": ui.p_text, "Lags used": "{:.0f}", "Days": "{:,.0f}"}),
               "Yes: a unit root is rejected for all three series, so ARIMA needs no differencing. Full sample, descriptive.")
    ui.section(5, "Ljung-Box test", "Is there autocorrelation?")
    show_table(_two_lag_table(tables["ljung_box"], "lb_stat", {"series": "Series", "of": "Applied to"}),
               "Yes, at the 5% level, and much more strongly in squared returns for all three series. The test assumes "
               "constant variance, so it overstates the evidence for the returns themselves. Full sample, descriptive.")
    ui.section(6, "ARCH-LM test", "Does volatility cluster?")
    show_table(_two_lag_table(tables["arch_lm"], "lm_stat", {"series": "Series"}),
               "Yes: constant variance is rejected for all three series, which is the reason for using GARCH. "
               "Full sample, descriptive.")
    ui.section(7, "GJR-GARCH", "Do price falls raise volatility more?")
    gjr = tables["gjr"][["gamma", "gamma_pvalue", "alpha", "beta", "persistence", "nobs"]].reset_index(drop=True)
    gjr.columns = ["Asymmetry γ", "p-value of γ", "α", "β", "Persistence α + β + γ/2", "Days"]
    show_table(gjr.style.format({"p-value of γ": ui.p_text, "Days": "{:,.0f}"}, precision=3),
               "There is no evidence that they do, so the race uses the symmetric GARCH. Persistence is almost exactly 1: "
               f"volatility shocks fade very slowly. Henry Hub returns up to {ctx.order['last_used_date']} only; this model "
               "is not in the race.")


def mean_race(ctx):
    """Return forecasts: verdict, charts, full table and hit rates."""
    ui.page_header("Mean race", ctx)
    boards = scoreboard(ctx.part, ctx.h, ctx.var_bench)
    board = boards["mean"]
    ui.section(1, "Result", ui.headlines(boards, ctx)[0][0])
    st.markdown(f"{ui.verdict(board, 'ols', 'zero')} {ui.verdict(board, 'arima', 'zero')}")
    sample = f"Source: FRED DHHNGSP and saved forecasts, {ui.horizon_text(ctx.h)}, {len(ctx.part)} days."
    ui.section(2, "Forecasts", "Forecast and realised returns")
    _chart(plots.forecast_fig(ctx.part, NAMES), "Opens on the last 120 days; double-click the chart to see all of them. "
           f"Forecasts are much smaller than actual moves. {sample}", key=False)
    ui.section(3, "The race so far", "Who is ahead over time")
    _chart(plots.mean_gap_fig(ctx.part, NAMES), "A line going down means the model is winning. Each line adds up the "
           f"model's squared error minus the benchmark's, day by day. {sample}")
    ui.section(4, "Scoreboard", "Full results")
    show_table(ui.scoreboard_table(board),
               f"{TABLE_NOTE} The test uses daily squared errors for RMSE and daily absolute errors for MAE.")
    ui.section(5, "All four forecasts", "Average loss of every forecast")
    losses = loss_table(ctx.part, ["ols", "arima", "zero", "rollmean"], MEAN_MEASURES)
    losses = losses.rename(index=NAMES, columns=ui.LOSSES).rename_axis("Forecast").reset_index()
    show_table(losses.style.format(precision=3),
               f"The rolling mean is the average of the last {W:,} returns, a secondary benchmark.")
    ui.section(6, "Hit rates", "How often is the direction right?")
    if ctx.h != 1:
        st.markdown("Hit rates are calculated for 1-day-ahead forecasts only. Choose 1 day in the sidebar to see them.")
        return
    show_table(ui.hit_rates(hit_rate_table(ctx.part)),
               "Compare each hit rate with \"always guess up\" on the same days, not with 50%. No significance test is "
               "applied to hit rates.")


def volatility_race(ctx):
    """Variance forecasts: verdict, charts and full table."""
    ui.page_header("Volatility race", ctx)
    boards, benchmarks = scoreboard(ctx.part, ctx.h, ctx.var_bench), _benchmarks(ctx)
    board = boards["variance"]
    ui.section(1, "Result", ui.headlines(boards, ctx)[1][0])
    st.markdown(ui.verdict(board, "garch", ctx.var_bench))
    sample = f"Source: FRED DHHNGSP and saved forecasts, {ui.horizon_text(ctx.h)}, {len(ctx.part)} days."
    ui.section(2, "Forecasts", "Forecast volatility and the size of actual moves")
    _chart(plots.volatility_fig(ctx.part, NAMES, benchmarks), "Lines show the square root of each variance forecast; bars "
           f"show the absolute daily return. {sample}")
    ui.section(3, "The race so far", "Who is ahead over time")
    fern = "The shaded days are excluded from this sample." if ctx.drop_fern else (
        "The shaded days are the ones the Winter Storm Fern setting removes.")
    _chart(plots.qlike_gap_fig(ctx.part, NAMES, benchmarks), "A line going down means the model is winning. Each line adds "
           f"up GARCH's QLIKE minus the benchmark's, day by day. {fern} {sample}")
    ui.section(4, "Scoreboard", "Full results")
    show_table(ui.scoreboard_table(board),
               f"{TABLE_NOTE} QLIKE is the main measure here, because a few extreme days dominate variance-RMSE. "
               "The true variance cannot be observed, so the squared return stands in for it.")
    ui.section(5, "All three forecasts", "Average loss of every forecast")
    losses = loss_table(ctx.part, ["garch", *benchmarks], VARIANCE_MEASURES)
    losses = losses.rename(index=NAMES, columns=ui.LOSSES).rename_axis("Forecast").reset_index()
    show_table(losses.style.format({ui.LOSSES["variance_rmse"]: "{:,.1f}", ui.LOSSES["qlike"]: "{:.3f}"}),
               "Variance-RMSE is in squared percent. QLIKE has no unit, and only differences between forecasts matter.")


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
    ui.page_header("Method", ctx)
    ui.section(1, "Timeline", "Which dates are used for what")
    _chart(plots.timeline_fig(ctx.df.index, ctx.order, ctx.part), f"The {W:,}-day estimation window moves forward one day "
           f"at a time. The ARIMA order is chosen before the longest evaluation period offered, {P_MAX} days. {SOURCE}.")
    ui.section(2, "Diebold-Mariano test", "Is a difference in loss significant?")
    for formula in (r"d_t = L^{model}_t - L^{benchmark}_t", r"DM = \frac{\bar d}{\sqrt{\hat V / P}}",
                    r"\hat V = \hat\gamma_0 + 2 \sum_{k=1}^{h-1} \left(1 - \frac{k}{h}\right) \hat\gamma_k",
                    r"DM^* = DM \sqrt{\frac{P + 1 - 2h + h(h-1)/P}{P}}", r"p = 2 \Pr\left(t_{P-1} > |DM^*|\right)"):
        st.latex(formula)  # one per line, so that none is cut off on a phone
    st.markdown("P is the number of evaluation days, h the horizon and γ the autocovariance of the daily loss gap d. "
                "Forecasts several days ahead overlap, which the sum corrects for. DM\\* adds the small-sample correction "
                "of Harvey, Leybourne and Newbold.")
    ui.section(3, "Reasons", "Design choices")
    show_table(pd.DataFrame(CHOICES, columns=["Choice", "Reason"]).style)
    ui.section(4, "What to keep in mind", "Limits")
    st.markdown("The dollar index is published with a delay, so its value for a given day was not yet available that day. "
                "Other one-day price spikes stay in the sample and weigh heavily on RMSE and variance-RMSE: January "
                "2025, and January 2024 when 720 or more evaluation days are chosen.")
