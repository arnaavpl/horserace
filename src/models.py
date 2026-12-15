"""Forecast models: OLS, ARIMA, zero, rolling mean, GARCH-t, rolling variance, EWMA.

Every function takes a training window ending at the forecast origin and returns the forecasts for
horizons h = 1 and h = 5. Units: mean forecasts are in percent (100*log return), variance forecasts are
in percent squared. Nothing here loops over dates and nothing looks past the last row it is given.

Fitted models return a dict: {"f": {1: ..., 5: ...}, "status": ..., "params": ...}.
status is "ok", "default_start" (the warm start failed, default starting values worked) or "failed"
(forecasts are NaN). params can be passed back in as the warm start at the next origin.
"""

import warnings

import numpy as np
import pandas as pd
from arch import arch_model
from statsmodels.tsa.arima.model import ARIMA

from src.config import HORIZONS

REGRESSORS = ["r_wti", "r_usd", "r_hh"]


def _result(f, status, params=None):
    return {"f": f, "status": status, "params": params}


def _failed():
    return _result({h: np.nan for h in HORIZONS}, "failed")


def _with_retry(fit_once, start):
    """Run fit_once(start); on failure retry with default starts (None). Returns (value, status)."""
    for tries, s in enumerate([start, None] if start is not None else [None]):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                value = fit_once(s)
        except Exception:  # any numerical failure counts as a failed fit  # noqa: BLE001
            value = None
        if value is not None:
            return value, "ok" if tries == 0 else "default_start"
    return None, "failed"


def ols_direct(train):
    """Direct OLS: r_hh[s+h] on a constant and (r_wti, r_usd, r_hh) at s. Forecast in %.

    train: DataFrame with columns r_wti, r_usd, r_hh (all % returns, window ending at the origin).
    A missing WTI return (the 2020 negative-price gap) is set to 0. The last h pairs are dropped
    because their targets lie after the origin. The regressors at the origin predict r_hh[o+h].
    """
    z = train[REGRESSORS].fillna({"r_wti": 0.0}).to_numpy()
    y = train["r_hh"].to_numpy()
    X = np.column_stack([np.ones(len(z)), z])
    out = {}
    for h in HORIZONS:
        beta = np.linalg.lstsq(X[:-h], y[h:], rcond=None)[0]
        out[h] = float(X[-1] @ beta)
    ok = all(np.isfinite(v) for v in out.values())
    return _result(out, "ok" if ok else "failed")


def arima_iterated(r_hh, order, start_params=None):
    """ARIMA(p,0,q) with a constant, forecast iterated h steps. Forecast of r[o+h] in % (not a sum).

    r_hh: training returns in % (window ending at the origin). order: (p, q) from cache/order.json.
    start_params: parameters from the previous origin, used as starting values.
    """
    p, q = order

    def fit_once(s):
        res = ARIMA(np.asarray(r_hh, float), order=(p, 0, q), trend="c").fit(start_params=s)
        path = np.asarray(res.forecast(max(HORIZONS)))
        if not np.all(np.isfinite(path)):
            return None
        return {h: float(path[h - 1]) for h in HORIZONS}, np.asarray(res.params)

    value, status = _with_retry(fit_once, start_params)
    return _failed() if value is None else _result(value[0], status, value[1])


def garch_var(r_hh, start_params=None):
    """GARCH(1,1), Student-t, constant mean. Daily variance for day o+h in %^2.

    r_hh: training returns in % (x100 log returns, window ending at the origin).
    The h=5 value is the iterated variance for the 5th day ahead, not the 5-day sum.
    start_params: parameters from the previous origin, used as starting values.
    """
    y = pd.Series(np.asarray(r_hh, float))

    def fit_once(s):
        am = arch_model(y, mean="Constant", vol="GARCH", p=1, q=1, dist="t", rescale=False)
        res = am.fit(disp="off", starting_values=s, show_warning=False)
        if res.convergence_flag != 0:
            return None
        var = res.forecast(horizon=max(HORIZONS), reindex=False).variance.to_numpy()[-1]
        if not (np.all(np.isfinite(var)) and np.all(var > 0)):
            return None
        return {h: float(var[h - 1]) for h in HORIZONS}, np.asarray(res.params)

    value, status = _with_retry(fit_once, start_params)
    return _failed() if value is None else _result(value[0], status, value[1])


def zero():
    """Zero-return benchmark: forecast 0 % for both horizons."""
    return {h: 0.0 for h in HORIZONS}


def rolling_mean(r_hh, window=1000):
    """Mean of the last `window` returns in %, held flat for both horizons."""
    m = float(np.mean(np.asarray(r_hh, float)[-window:]))
    return {h: m for h in HORIZONS}


def rolling_var21(r_hh):
    """Sample variance (ddof=1) of the last 21 returns in %^2, held flat for both horizons."""
    v = float(np.var(np.asarray(r_hh, float)[-21:], ddof=1))
    return {h: v for h in HORIZONS}


def ewma_var(r_hh_all, lam=0.94):
    """EWMA variance in %^2: s2_t = lam*s2_{t-1} + (1-lam)*r_t^2, held flat for both horizons.

    r_hh_all: ALL returns in % from index 0 up to the origin (not just the window).
    Started at index 0 with the sample variance (ddof=1) of the first 21 returns.
    """
    r = np.asarray(r_hh_all, float)
    sq = pd.Series(r**2)
    sq.iloc[0] = np.var(r[:21], ddof=1)
    v = float(sq.ewm(alpha=1 - lam, adjust=False).mean().iloc[-1])
    return {h: v for h in HORIZONS}
