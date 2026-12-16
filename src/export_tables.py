"""Report pack, part 2: tables T1-T10 (CSV, LaTeX booktabs, one Markdown file), report_numbers.md and the README.

Every number comes from src.data, src.diagnostics, src.engine and src.evaluation, or from the saved cache and
data/manifest.json. The only fits made here are the two GARCH-type fits of table T5 on the order-selection window, with the
same specification as src.diagnostics.gjr_garch and src.models.garch_var (the GJR fit is checked against diagnostics).
Units: returns and RMSE/MAE in %, variances and variance-RMSE in %^2, QLIKE without a unit.
"""
import json

import numpy as np
import pandas as pd
import statsmodels.api as sm
from arch import arch_model
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from statsmodels.tsa.arima.model import ARIMA

from src import diagnostics
from src.config import FERN, P_DEFAULT, P_MAX, W
from src.data import ROOT, load, no_price_days
from src.engine import load_cache, load_order, slice_eval
from src.evaluation import hit_rate_table, scoreboard
from src.export import FIG_DIR, FIGURES
from src.ui import LOSSES, NAMES, verdict_word

TABLE_DIR, OUT = ROOT / "out" / "tables", ROOT / "out"
SERIES = {"r_hh": "Henry Hub", "r_wti": "WTI oil", "r_usd": "US dollar index"}
TABLES = [  # (file stem, caption suggestion) in report order
    ("T01_data_sources", "Data sources: three daily FRED series, downloaded once on 15 Dec 2026 and pinned by SHA-256."),
    ("T02_summary_statistics", "Summary statistics of daily percent log returns. Excess kurtosis is 0 for a normal distribution."),
    ("T03_diagnostics", "ADF, Ljung-Box and ARCH-LM tests on the full sample (descriptive, not used to select models)."),
    ("T04_arima_bic_grid", "BIC of ARIMA(p,0,q) on data before the first forecast origin; the chosen order is marked *."),
    ("T05_garch_estimates", "GARCH(1,1)-t and GJR-GARCH(1,1)-t estimates on the order-selection window."),
    ("T06_mean_race", "Mean race: OLS and ARIMA against the zero forecast, 1 and 5 days ahead, P = 680."),
    ("T07_variance_race", "Variance race: GARCH against the 21-day variance and EWMA 0.94, 1 and 5 days ahead, P = 680."),
    ("T08_ex_fern", "Sensitivity: both races without 2026-01-20 to 2026-02-06 (Winter Storm Fern), P = 680 before exclusion."),
    ("T09_hit_rates", "Direction hit rates against always guessing up, 1 day ahead, P = 680."),
    ("T10_data_handling", "Data handling and estimation counts."),
    ("T11_estimation_diagnostics", "Estimation output and residual diagnostics on the order-selection window (1,921 observations)."),
]
_NUMBERS, _MD = [], []  # (section, label, value, source) and (title, markdown table)
LATEX = {"%": r"\%", "_": r"\_", "&": r"\&", "²": "$^2$", "≤": r"$\leq$", "≥": r"$\geq$", "γ": r"$\gamma$", "α": r"$\alpha$",
         "β": r"$\beta$", "μ": r"$\mu$", "ω": r"$\omega$", "ν": r"$\nu$", "∞": r"$\infty$"}


def _text(value):
    """A cell as text: floats to 4 decimals, everything else as it is."""
    if isinstance(value, (float, np.floating)):
        return "–" if np.isnan(value) else f"{value:.4f}"
    return str(value)


def _tex(text):
    for char, tex in LATEX.items():
        text = text.replace(char, tex)
    return text


def _is_number(column):
    try:
        column.astype(float)
        return True
    except ValueError:
        return False


def _save(stem, df):
    """Write one table as CSV (4 decimals), LaTeX booktabs and a Markdown block; returns df."""
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLE_DIR / f"{stem}.csv", index=False, float_format="%.4f")
    shown = df.apply(lambda column: column.map(_text))
    align = "".join("r" if _is_number(shown[c].replace("–", "nan")) else "l" for c in shown.columns)
    body = "".join(" & ".join(_tex(c) for c in row) + " \\\\\n" for row in shown.to_numpy())
    head = " & ".join(_tex(str(c)) for c in shown.columns) + " \\\\\n"
    (TABLE_DIR / f"{stem}.tex").write_text(f"\\begin{{tabular}}{{{align}}}\n\\toprule\n{head}\\midrule\n{body}\\bottomrule\n"
                                           "\\end{tabular}\n")
    caption = dict(TABLES)[stem]
    rows = ["| " + " | ".join(map(str, shown.columns)) + " |", "|" + "---|" * len(shown.columns)]
    rows += ["| " + " | ".join(row) + " |" for row in shown.to_numpy()]
    _MD.append((f"{stem.split('_')[0]}. {caption}", "\n".join(rows)))
    return df


def _register(section, df, ids, stem):
    """Add every numeric cell of df to the numbers file, labelled by the id columns of its row."""
    for _, row in df.iterrows():
        who = " / ".join(str(row[i]) for i in ids)
        for col in df.columns.difference(ids):
            if isinstance(row[col], (int, float, np.integer, np.floating)) and not pd.isna(row[col]):
                _NUMBERS.append((section, f"{who}: {col}", _text(float(row[col])) if isinstance(row[col], float) else str(row[col]),
                                 f"out/tables/{stem}.csv"))


def _add(section, label, value, source):
    _NUMBERS.append((section, label, _text(value) if isinstance(value, float) else str(value), source))


def t01():
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text())
    info = {"DHHNGSP": ("Henry Hub natural gas spot price", "USD per MMBtu", "dependent variable"),
            "DCOILWTICO": ("WTI crude oil spot price", "USD per barrel", "regressor"),
            "DTWEXBGS": ("Broad trade-weighted US dollar index", "index (Jan 2006 = 100)", "regressor")}
    rows = [(info[m["fred_id"]][0], m["fred_id"], info[m["fred_id"]][1], f"{m['first_date']} to {m['last_date']}", m["rows"],
             pd.Timestamp(m["download_date"]).strftime("%d %b %Y"), info[m["fred_id"]][2]) for m in manifest.values()]
    return pd.DataFrame(rows, columns=["Series", "FRED ID", "Unit", "Range", "Rows", "Downloaded", "Role"])


def t02(df):
    table = diagnostics.summary_stats(df).rename(index=SERIES).rename_axis("Series").reset_index()
    table.columns = ["Series", "Days", "Mean (%)", "Std. dev. (%)", "Skewness", "Excess kurtosis", "Min (%)", "Max (%)",
                     "Jarque-Bera p"]
    return table.astype({"Days": int})


def t03(df):
    rows = [("ADF (constant, AIC lags)", SERIES[s], "returns", "–", r["adf_stat"], r["pvalue"])
            for s, r in diagnostics.adf_table(df).iterrows()]
    rows += [("Ljung-Box", SERIES[s], of, lag, r["lb_stat"], r["pvalue"])
             for (s, of, lag), r in diagnostics.ljung_box_table(df).iterrows()]
    rows += [("ARCH-LM", SERIES[s], "returns", lag, r["lm_stat"], r["pvalue"])
             for (s, lag), r in diagnostics.arch_lm_table(df).iterrows()]
    return pd.DataFrame(rows, columns=["Test", "Series", "Applied to", "Lag", "Statistic", "p-value"])


def t04(order):
    best = tuple(order["order"])
    grid = {f"q = {q}": [f"{order['bic_table'][f'{p},{q}']:.4f}" + ("*" if (p, q) == best else "") for p in range(4)]
            for q in range(4)}
    return pd.DataFrame({"p (AR order)": range(4), **grid})


def _fit(train, o):
    """GARCH(1,1)-t (o = 0) or GJR-GARCH(1,1,1)-t (o = 1) with a constant mean, on x100 returns."""
    return arch_model(train, mean="Constant", vol="GARCH", p=1, o=o, q=1, dist="t").fit(disp="off")


def t05(df):
    train = df["r_hh"].iloc[:diagnostics.selection_cutoff(len(df))]
    fits = {"GARCH(1,1)-t": _fit(train, 0), "GJR-GARCH(1,1)-t": _fit(train, 1)}
    check = diagnostics.gjr_garch(df).iloc[0]  # the app's own GJR fit must agree
    gjr = fits["GJR-GARCH(1,1)-t"]
    assert abs(gjr.params["gamma[1]"] - check["gamma"]) < 1e-6 and abs(gjr.pvalues["gamma[1]"] - check["gamma_pvalue"]) < 1e-6
    names = {"mu": "μ (mean, %)", "omega": "ω", "alpha[1]": "α", "gamma[1]": "γ (asymmetry)", "beta[1]": "β", "nu": "ν (t d.f.)"}
    rows = []
    for key, label in names.items():
        row = [label]
        for res in fits.values():
            row += [res.params.get(key, np.nan), res.pvalues.get(key, np.nan)]
        rows.append(row)
    def alpha_beta(r):
        return r.params["alpha[1]"] + r.params["beta[1]"]

    def persistence(r):  # alpha + beta, plus gamma / 2 when the model has the asymmetry term
        return alpha_beta(r) + r.params.get("gamma[1]", 0) / 2

    def half_life(r):  # from the unrounded persistence; only the display is rounded (1 decimal)
        p = persistence(r)
        return f"{np.log(0.5) / np.log(p):.1f}" if p < 1 else "undefined (persistence ≥ 1)"
    for label, fn in (("α + β", alpha_beta), ("Persistence (α + β, plus γ/2 for GJR)", persistence),
                      ("Half-life of a shock (days)", half_life), ("Observations", lambda r: int(r.nobs)),
                      ("Log-likelihood", lambda r: r.loglikelihood)):
        rows.append([label] + [v for res in fits.values() for v in (fn(res), np.nan)])
    return pd.DataFrame(rows, columns=["Parameter", "GARCH estimate", "GARCH p-value", "GJR estimate", "GJR p-value"])


def t11(df, order):
    """T11: estimates and residual tests on the T04/T05 window. Fits OLS (h = 1, Newey-West errors), ARIMA and GARCH(1,1)-t only."""
    n = diagnostics.selection_cutoff(len(df))
    train = df.iloc[:n]
    z = train[["r_wti", "r_usd", "r_hh"]].fillna({"r_wti": 0.0}).to_numpy()
    ols = sm.OLS(train["r_hh"].to_numpy()[1:], sm.add_constant(z[:-1], prepend=True)).fit(cov_type="HAC", cov_kwds={"maxlags": int(4 * (len(z) / 100) ** (2 / 9))})
    p, q = order["order"]
    arima = ARIMA(train["r_hh"].to_numpy(), order=(p, 0, q), trend="c").fit()
    garch = _fit(train["r_hh"], 0)
    rows = [("OLS, h = 1", f"b{i} ({name})", ols.params[i], ols.bse[i], np.nan, ols.pvalues[i])
            for i, name in enumerate(("constant", "WTI return", "dollar return", "Henry Hub return"))]
    rows += [("OLS, h = 1", "R-squared", ols.rsquared, np.nan, np.nan, np.nan), ("OLS, h = 1", "Observations", int(ols.nobs), np.nan, np.nan, np.nan)]
    rows += [(f"ARIMA({p},0,{q})", name, arima.params[i], arima.bse[i], np.nan, arima.pvalues[i])
             for i, name in enumerate(("constant", "phi1", "phi2", "theta1", "sigma2"))]
    for label, e in (("OLS residuals", ols.resid), ("ARIMA residuals", arima.resid), ("GARCH(1,1)-t standardised residuals", garch.std_resid)):
        e = np.asarray(e, float)
        e = e[np.isfinite(e)]
        for name, stat, pv in (("Ljung-Box Q(10)", *acorr_ljungbox(e, lags=[10]).iloc[0]), ("Ljung-Box Q(10), squared", *acorr_ljungbox(e**2, lags=[10]).iloc[0]),
                               ("ARCH-LM(10)", *het_arch(e - e.mean(), nlags=10, store=False)[:2]), ("Jarque-Bera", *stats.jarque_bera(e))):
            rows.append((label, name, np.nan, np.nan, stat, pv))
    table = pd.DataFrame(rows, columns=["Panel", "Item", "Estimate", "Std. error", "Statistic", "p-value"])
    keep = [int(v) if item == "Observations" else round(v, 4) for item, v in zip(table["Item"], table["Estimate"], strict=True)]
    return table.assign(Estimate=pd.Series(keep, dtype=object))  # Observations stays an integer in the CSV


def _race(board, h, days):
    """One scoreboard as table rows, with the verdict in words (the same wording as the app)."""
    out = board.copy()
    out["Verdict"] = out.apply(verdict_word, axis=1)
    out = out.assign(model=out["model"].map(NAMES), benchmark=out["benchmark"].map(NAMES), loss=out["loss"].map(LOSSES))
    out.insert(0, "h", h)
    out.insert(1, "Days", days)
    return out.rename(columns={"model": "Model", "benchmark": "Benchmark", "loss": "Loss", "model_loss": "Model loss",
                               "benchmark_loss": "Benchmark loss", "ratio": "Ratio", "label": "Reading", "dm_star": "DM*",
                               "p_value": "p-value"})[["h", "Days", "Model", "Benchmark", "Loss", "Model loss", "Benchmark loss",
                                                       "Ratio", "Reading", "DM*", "p-value", "Verdict"]]


def race_tables(cache, drop_fern=False):
    """{(race, h): table} for P = 680, optionally without Winter Storm Fern. Ratios above 1 mean the model is worse."""
    parts = slice_eval(cache, P_DEFAULT, drop_fern)
    return {(race, h): _race(scoreboard(parts[h], h, "roll21")[race], h, len(parts[h])) for race in ("mean", "variance")
            for h in (1, 5)}


def t09(part):
    table = hit_rate_table(part).rename(index=NAMES).rename_axis("Forecast").reset_index()
    table = table[["Forecast", "hit_rate", "share_up", "n_scored", "n_zero_return"]]
    table.columns = ["Forecast", "Hit rate", "Always guess up", "Days scored", "Days unchanged"]
    return table


def t10(df, cache):
    meta, wide = cache["meta"], pd.concat([cache[1], cache[5]])
    failed = int((wide[["ols_status", "arima_status", "garch_status"]] != "ok").sum().sum())
    rows = [("Trading days in the final sample (T)", len(df), "src.data.load"),
            ("Henry Hub days with no FRED price (blank, dropped)", no_price_days(), "src.data.no_price_days"),
            ("WTI days carried forward (ffill, limit 3)", df.attrs["ffilled_days"]["wti"], "src.data.load attrs"),
            ("Dollar index days carried forward (ffill, limit 3)", df.attrs["ffilled_days"]["usd"], "src.data.load attrs"),
            ("WTI lagged regressors imputed as 0 (flagged)", int(df["wti_gap_flag"].sum()), "src.data.load"),
            ("Forecast origins fitted", meta["n_origins"], "cache/meta.json"),
            ("Failed fits (carried forward) over all origins", sum(meta["carried_forward"].values()), "cache/meta.json"),
            ("Non-ok model statuses in the saved forecasts", failed, "cache/forecasts_h*.parquet"),
            ("Rolling window (days)", W, "src.config"), ("Maximum evaluation targets per horizon", P_MAX, "src.config")]
    return pd.DataFrame(rows, columns=["Item", "Value", "Source"])


def _numbers_file(df, cache, order, p1):
    _add("1 Data", "First and last trading day", f"{df.index[0].date()} to {df.index[-1].date()}", "src.data.load")
    _add("1 Data", "Evaluation window P=680, h=1: first and last target", f"{p1['target_date'].iloc[0].date()} to "
         f"{p1['target_date'].iloc[-1].date()}", "cache/forecasts_h1.parquet")
    _add("4 ARIMA selection", "Chosen order (p,q)", tuple(order["order"]), "cache/order.json")
    _add("4 ARIMA selection", "Chosen BIC", order["bic"], "cache/order.json")
    _add("4 ARIMA selection", "Last row used / first forecast origin", f"{order['last_used_date']} / {order['cutoff_date']}",
         "cache/order.json")
    _add("8 Fern", "Fern target days removed from P=680 at h=1", P_DEFAULT - len(slice_eval(cache, P_DEFAULT, True)[1]),
         "src.engine.slice_eval")
    _add("8 Fern", "Pre-registered window", f"{FERN[0]} to {FERN[1]}", "src.config")
    lines = ["# Report numbers", "", ("Every number the report could quote, to 4 decimals, with its source. P = 680 and h = 1 unless the "
             "label says otherwise. Ratios above 1 mean the model is worse than the benchmark. Regenerate with `python -m src.export`."),
             ""]
    for section in sorted({s for s, *_ in _NUMBERS}, key=lambda s: int(s.split()[0])):
        lines += [f"## {section}", ""] + [f"- {label}: **{value}** (source: {src})" for s, label, value, src in _NUMBERS
                                          if s == section] + [""]
    events = pd.read_csv(ROOT / "docs" / "events.csv", parse_dates=["date"])
    lines += ["## 11 Events", "", "| Date | Event | HH price in docs/events.csv (USD/MMBtu) | HH price in the data (USD/MMBtu) | Note |",
              "|---|---|---:|---:|---|"]
    for e in events.itertuples():
        data = df["hh_price"].get(e.date, np.nan)
        lines.append(f"| {e.date.date()} | {e.event} | {e.hh_price:.4f} | {data:.4f} | {e.note} |")
    (OUT / "report_numbers.md").write_text("\n".join(lines) + "\n")


def build_tables():
    """Write T1-T10, all_tables.md and report_numbers.md."""
    df, cache, order = load(), load_cache(), load_order()
    p1 = slice_eval(cache, P_DEFAULT)[1]
    races = race_tables(cache)
    fern = race_tables(cache, drop_fern=True)
    stage = [("T01_data_sources", t01(), "1 Data", ["Series"]), ("T02_summary_statistics", t02(df), "2 Descriptive statistics", ["Series"]),
             ("T03_diagnostics", t03(df), "3 Diagnostics", ["Test", "Series", "Applied to", "Lag"]),
             ("T04_arima_bic_grid", t04(order), "4 ARIMA selection", ["p (AR order)"]),
             ("T05_garch_estimates", t05(df), "5 GARCH and GJR", ["Parameter"]),
             ("T06_mean_race", pd.concat([races[("mean", 1)], races[("mean", 5)]], ignore_index=True), "6 Mean race",
              ["h", "Model", "Benchmark", "Loss"]),
             ("T07_variance_race", pd.concat([races[("variance", 1)], races[("variance", 5)]], ignore_index=True),
              "7 Variance race", ["h", "Model", "Benchmark", "Loss"]),
             ("T08_ex_fern", pd.concat([fern[(r, h)].assign(Race=r) for r in ("mean", "variance") for h in (1, 5)], ignore_index=True),
              "8 Fern", ["Race", "h", "Model", "Benchmark", "Loss"]),
             ("T09_hit_rates", t09(p1), "9 Hit rates", ["Forecast"]), ("T10_data_handling", t10(df, cache), "10 Data handling", ["Item"]),
             ("T11_estimation_diagnostics", t11(df, order), "12 Estimation and residual diagnostics", ["Panel", "Item"])]
    for stem, table, section, ids in stage:
        _save(stem, table)
        if stem not in ("T04_arima_bic_grid", "T01_data_sources"):
            _register(section, table.drop(columns=[c for c in ("Source", "Reading", "Verdict") if c in table]), ids, stem)
    _register("1 Data", stage[0][1], ["Series"], "T01_data_sources")
    _register("4 ARIMA selection", pd.DataFrame({"Order": list(order["bic_table"]), "BIC": list(order["bic_table"].values())}),
              ["Order"], "T04_arima_bic_grid")
    (TABLE_DIR / "all_tables.md").write_text("# All tables\n\n" + "\n\n".join(f"**{t}**\n\n{m}" for t, m in _MD) + "\n")
    _numbers_file(df, cache, order, p1)


def write_readme():
    """out/figures/README.md: every figure, table, slide and screenshot with a one-line caption suggestion."""
    lines = ["# Report pack", "", ("Regenerate with `python -m src.export` (figures, tables, numbers, slides) and "
             "`python scripts/shoot.py --label report` (app screenshots). Settings: P = 680, h = 1 unless the caption says otherwise."),
             "", "## Figures (out/figures/, PNG at 2x, print theme)", ""]
    lines += [f"- `{stem}.png`: {caption}" for stem, caption in FIGURES]
    lines += ["", "## Tables (out/tables/, each as .csv and .tex booktabs; all_tables.md has them together)", ""]
    lines += [f"- `{stem}`: {caption}" for stem, caption in TABLES]
    lines += ["", "## Other files", "", "- `out/report_numbers.md`: every number the report could quote, with its source.",
              "- `out/figures/app/*.png`: screenshots of the eight app pages at 1440 px.",
              "- `out/slides/slide1_race1.png`, `out/slides/slide2_race2.png`: 1920x1080 video slides, dark theme."]
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    (FIG_DIR / "README.md").write_text("\n".join(lines) + "\n")
