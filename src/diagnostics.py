"""Diagnostic checks on the return series and the one-off ARIMA order selection.

Returns are percent log returns (r = 100*ln(P_t/P_{t-1})); variances are in %^2.
Descriptive tables use the full sample. ARIMA order and the GJR fit use ONLY rows
with index < T - P_MAX - H_MAX, so no forecast-period data can influence them.
Nothing here is imported by the race code except select_arima_order().
"""
import argparse
import json
import warnings

import pandas as pd
from arch import arch_model
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller

from src.config import HORIZONS, P_MAX
from src.data import ROOT, load_panel

H_MAX = max(HORIZONS)  # largest horizon (days)
RETURNS = ["r_hh", "r_wti", "r_usd"]
LAGS = (10, 20)
ORDER_JSON = ROOT / "cache" / "order.json"
STATS_CSV = ROOT / "out" / "summary_stats.csv"


def selection_cutoff(n_rows):
    """First row index NOT allowed in order selection: T - P_MAX - H_MAX (= first forecast origin)."""
    return n_rows - P_MAX - H_MAX


def summary_stats(df):
    """Per-series mean, sd, skewness, EXCESS kurtosis (normal = 0), min, max (all %) and Jarque-Bera p-value."""
    rows = {}
    for col in RETURNS:
        x = df[col].dropna()
        rows[col] = {
            "n": len(x), "mean": x.mean(), "sd": x.std(ddof=1), "skew": stats.skew(x),
            "excess_kurtosis": stats.kurtosis(x, fisher=True), "min": x.min(), "max": x.max(),
            "jb_pvalue": stats.jarque_bera(x).pvalue,
        }
    return pd.DataFrame(rows).T


def adf_table(df):
    """Augmented Dickey-Fuller test (constant, lags by AIC) on each return series; H0 = unit root."""
    rows = {}
    for col in RETURNS:
        stat, p, lags, nobs, *_ = adfuller(df[col].dropna(), regression="c", autolag="AIC", result_object=False)
        rows[col] = {"adf_stat": stat, "pvalue": p, "lags_used": lags, "nobs": nobs}
    return pd.DataFrame(rows).T


def ljung_box_table(df):
    """Ljung-Box p-values on returns and on squared returns (%^2) at lags 10 and 20; H0 = no autocorrelation."""
    rows = {}
    for col in RETURNS:
        x = df[col].dropna()
        for label, series in (("returns", x), ("squared", x**2)):
            lb = acorr_ljungbox(series, lags=list(LAGS))
            for lag in LAGS:
                rows[(col, label, lag)] = {"lb_stat": lb.loc[lag, "lb_stat"], "pvalue": lb.loc[lag, "lb_pvalue"]}
    out = pd.DataFrame(rows).T
    out.index.names = ["series", "of", "lag"]
    return out


def arch_lm_table(df):
    """Engle ARCH-LM test on demeaned returns at lags 10 and 20; H0 = no ARCH effects."""
    rows = {}
    for col in RETURNS:
        x = df[col].dropna()
        for lag in LAGS:
            lm, p, *_ = het_arch(x - x.mean(), nlags=lag, store=False)
            rows[(col, lag)] = {"lm_stat": lm, "pvalue": p}
    out = pd.DataFrame(rows).T
    out.index.names = ["series", "lag"]
    return out


def select_arima_order(df, max_order=3):
    """Pick (p, q) by BIC over 0..max_order with a constant, using ONLY r_hh rows with index < T-825.

    Returns a dict: order, bic (chosen), bic_table, cutoff_idx, cutoff_date, last_used_idx, last_used_date, T.
    """
    cut = selection_cutoff(len(df))
    train = df["r_hh"].iloc[:cut]
    bics = {}
    for p in range(max_order + 1):
        for q in range(max_order + 1):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                bics[(p, q)] = float(ARIMA(train.to_numpy(), order=(p, 0, q), trend="c").fit().bic)
    best = min(bics, key=bics.get)
    return {
        "order": list(best), "bic": bics[best],
        "bic_table": {f"{p},{q}": b for (p, q), b in bics.items()},
        "cutoff_idx": cut, "cutoff_date": str(df.index[cut].date()),
        "last_used_idx": cut - 1, "last_used_date": str(df.index[cut - 1].date()), "T": len(df),
    }


def gjr_garch(df):
    """GJR-GARCH(1,1,1)-t on r_hh (%) for rows before the selection cutoff; diagnostic only.

    Returns a one-row DataFrame: gamma (asymmetry; > 0 means bad news raises variance more), its p-value,
    alpha, beta, alpha_plus_beta, persistence (alpha + beta + gamma/2), nobs.
    """
    train = df["r_hh"].iloc[: selection_cutoff(len(df))]
    res = arch_model(train, mean="Constant", vol="GARCH", p=1, o=1, q=1, dist="t").fit(disp="off")
    a, b, g = res.params["alpha[1]"], res.params["beta[1]"], res.params["gamma[1]"]
    return pd.DataFrame([{
        "gamma": g, "gamma_pvalue": res.pvalues["gamma[1]"],
        "alpha": a, "beta": b, "alpha_plus_beta": a + b,
        "persistence": a + b + g / 2, "nobs": len(train),
    }], index=["gjr_garch_t"])


def main():
    """Print all diagnostics; write cache/order.json and out/summary_stats.csv."""
    df = load_panel()
    table = summary_stats(df)
    order = select_arima_order(df)
    ORDER_JSON.parent.mkdir(exist_ok=True)
    STATS_CSV.parent.mkdir(exist_ok=True)
    ORDER_JSON.write_text(json.dumps(order, indent=2) + "\n")
    table.to_csv(STATS_CSV)
    print("Summary stats (excess kurtosis is compared with 0, not 3)\n", table.round(4))
    print("\nADF\n", adf_table(df).round(4))
    print("\nLjung-Box\n", ljung_box_table(df).round(4))
    print("\nARCH-LM\n", arch_lm_table(df).round(4))
    print(f"\nARIMA order (p,q) = {tuple(order['order'])}, BIC = {order['bic']:.2f}, "
          f"last row used {order['last_used_date']}, cutoff {order['cutoff_date']}")
    print("\nGJR-GARCH(1,1,1)-t\n", gjr_garch(df).round(4))


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    main()
