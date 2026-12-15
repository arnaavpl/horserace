"""Rolling-window forecasting engine and parquet cache.

Builds every forecast once (`python -m src.engine --build-cache`); the app and reproduce.py only read
and slice the saved files. At origin o the models see rows 0..o only and are re-fitted on the last
W = 1000 of them. Units: returns and mean forecasts in %, variances and y2 in %^2.

Statuses: "ok"; "default_start" (warm start failed, default starting values worked);
"carried_forward" (the fit failed, so the last good parameters were applied to the current window).
"""
import argparse
import hashlib
import json
import time
import warnings
from datetime import datetime

import numpy as np
import pandas as pd
from arch import arch_model
from statsmodels.tsa.arima.model import ARIMA

from src import models
from src.data import MANIFEST, ROOT, load

W = 1000  # training window, trading days
P_MAX = 820  # evaluation targets per horizon
HORIZONS = models.HORIZONS
LAMBDA = 0.94  # EWMA decay
ENGINE_VERSION = 1  # raise by 1 when model or engine code changes the forecasts, to invalidate old caches
FERN = ("2026-01-20", "2026-02-06")  # Winter Storm Fern, first and last excluded target date
CACHE_DIR = ROOT / "cache"
ORDER_JSON = CACHE_DIR / "order.json"
FITTED = ("ols", "arima", "garch")
BUILD_HINT = "Run: python -m src.engine --build-cache"


def load_order():
    """The ARIMA (p, q) chosen once by src/diagnostics.py, with the selection details."""
    return json.loads(ORDER_JSON.read_text())


def config():
    """Every setting that determines the forecasts, including the raw-file SHA-256 values."""
    manifest = json.loads(MANIFEST.read_text())
    return {
        "W": W, "P_MAX": P_MAX, "horizons": list(HORIZONS), "ewma_lambda": LAMBDA, "rolling_var_days": 21,
        "regressors": models.REGRESSORS, "arima_order": load_order()["order"], "garch": "GARCH(1,1)-t, constant mean",
        "engine_version": ENGINE_VERSION, "data_sha256": {k: v["sha256"] for k, v in sorted(manifest.items())},
    }


def config_hash():
    """SHA-256 (hex) of config(); changes if the data or any parameter changes."""
    return hashlib.sha256(json.dumps(config(), sort_keys=True).encode()).hexdigest()


def _fixed_arima(r_hh, order, params):
    """ARIMA forecasts in % with params held fixed, filtered through the current window."""
    res = ARIMA(np.asarray(r_hh, float), order=(order[0], 0, order[1]), trend="c").filter(params)
    path = np.asarray(res.forecast(max(HORIZONS)))
    return {h: float(path[h - 1]) for h in HORIZONS}


def _fixed_garch(r_hh, params):
    """GARCH(1,1)-t daily variance forecasts in %^2 with params held fixed on the current window."""
    y = pd.Series(np.asarray(r_hh, float))
    res = arch_model(y, mean="Constant", vol="GARCH", p=1, q=1, dist="t", rescale=False).fix(params)
    var = res.forecast(horizon=max(HORIZONS), reindex=False).variance.to_numpy()[-1]
    return {h: float(var[h - 1]) for h in HORIZONS}


def _carry_forward(result, fixed_forecast, last_params, name, date):
    """Return result unchanged unless the fit failed; then forecast with the last good parameters."""
    if result["status"] != "failed":
        return result
    if last_params is None:
        raise RuntimeError(f"{name} failed at {date} and there are no earlier parameters to carry forward")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return {"f": fixed_forecast(last_params), "status": "carried_forward", "params": last_params}


def run_origin(hist, order, warm):
    """All seven models at one origin, for every horizon.

    hist: rows 0..o of the data frame (the last row IS the origin, so later data cannot be used).
    order: ARIMA (p, q). warm: {"arima": params, "garch": params} from the previous origin, or {}.
    Returns (forecasts {model: {h: value}}, statuses {model: status}, new warm parameters).
    """
    train = hist.tail(W)
    r, date = train["r_hh"], hist.index[-1].date()
    ols = models.ols_direct(train)
    if ols["status"] == "failed":  # OLS has a closed form: this only happens if the inputs are broken
        raise RuntimeError(f"OLS failed at {date}: check the input data for missing values")
    arima = _carry_forward(models.arima_iterated(r, order, warm.get("arima")),
                           lambda p: _fixed_arima(r, order, p), warm.get("arima"), "ARIMA", date)
    garch = _carry_forward(models.garch_var(r, warm.get("garch")),
                           lambda p: _fixed_garch(r, p), warm.get("garch"), "GARCH", date)
    forecasts = {
        "ols": ols["f"], "arima": arima["f"], "zero": models.zero(), "rollmean": models.rolling_mean(r, W),
        "garch": garch["f"], "roll21": models.rolling_var21(r), "ewma": models.ewma_var(hist["r_hh"], LAMBDA),
    }
    for name, f in forecasts.items():
        if not all(np.isfinite(v) for v in f.values()):
            raise RuntimeError(f"{name} gave a non-finite forecast at {date}")
    statuses = {"ols": ols["status"], "arima": arima["status"], "garch": garch["status"]}
    return forecasts, statuses, {"arima": arima["params"], "garch": garch["params"]}


def all_origins(n_rows):
    """Row indices of every origin needed for P_MAX targets at every horizon: T-P-max(h) .. T-1-min(h)."""
    return range(n_rows - P_MAX - max(HORIZONS), n_rows - min(HORIZONS))


def run_origins(df, origins, order, progress_every=100):
    """Loop over consecutive origins with warm starts. Returns {h: DataFrame}, one row per origin.

    Only origins whose target lies among the last P_MAX rows of df are kept for each horizon.
    wti_gap_flag is 1 if the WTI return at the origin was undefined and OLS used 0 instead.
    """
    rows, warm, start, n = {h: [] for h in HORIZONS}, {}, time.perf_counter(), len(origins)
    for i, o in enumerate(origins, 1):
        forecasts, statuses, warm = run_origin(df.iloc[: o + 1], order, warm)
        for h in HORIZONS:
            t = o + h
            if not len(df) - P_MAX <= t < len(df):
                continue
            rows[h].append({
                "origin_date": df.index[o], "target_date": df.index[t],
                "y": df["r_hh"].iloc[t], "y2": df["y2"].iloc[t],
                **{name: f[h] for name, f in forecasts.items()},
                **{f"{name}_status": statuses[name] for name in FITTED},
                "wti_gap_flag": int(pd.isna(df["r_wti"].iloc[o])),
            })
        if i % progress_every == 0 or i == n:
            spent = time.perf_counter() - start
            print(f"origin {i}/{n} ({df.index[o].date()}), {spent / 60:.1f} min elapsed, "
                  f"about {spent / i * (n - i) / 60:.1f} min left", flush=True)
    return {h: pd.DataFrame(r) for h, r in rows.items()}


def count_carried_forward(tables):
    """Number of distinct origins at which each fitted model was carried forward."""
    both = pd.concat(tables.values()).drop_duplicates("origin_date")
    return {name: int((both[f"{name}_status"] == "carried_forward").sum()) for name in FITTED}


def build_cache():
    """Fit everything once and save the two parquet files and meta.json. Skips if already up to date."""
    try:
        cache = load_cache()
        print("Cache is already up to date; nothing to do.")
        return cache
    except (FileNotFoundError, ValueError) as reason:
        print(f"Building: {reason}")
    df, order = load(), load_order()
    origins = all_origins(len(df))
    if order["cutoff_idx"] != origins[0] or order["T"] != len(df):
        raise ValueError("cache/order.json was made for different data. Run: python -m src.diagnostics")
    start = time.perf_counter()
    tables = run_origins(df, origins, tuple(order["order"]))
    meta = {
        "config_hash": config_hash(), "config": config(), "carried_forward": count_carried_forward(tables),
        "n_origins": len(origins), "T": len(df),
        "first_date": str(df.index[0].date()), "last_date": str(df.index[-1].date()),
        "built_at": datetime.now().isoformat(timespec="seconds"),
        "build_minutes": round((time.perf_counter() - start) / 60, 2),
    }
    meta_path = CACHE_DIR / "meta.json"
    meta_path.unlink(missing_ok=True)  # written last, so an interrupted save is never mistaken for a good cache
    for h, table in tables.items():
        table.to_parquet(CACHE_DIR / f"forecasts_h{h}.parquet", index=False)
    meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    print(f"Saved to {CACHE_DIR}. Carried forward: {meta['carried_forward']}")
    return load_cache()


def load_cache():
    """Read the saved forecasts: {1: DataFrame, 5: DataFrame, "meta": dict}. Never fits a model.

    Raises FileNotFoundError if a file is missing and ValueError if data or parameters have changed since.
    """
    paths = {h: CACHE_DIR / f"forecasts_h{h}.parquet" for h in HORIZONS}
    meta_path = CACHE_DIR / "meta.json"
    missing = [p.name for p in (meta_path, *paths.values()) if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Forecast cache not found (missing {', '.join(missing)}). {BUILD_HINT}")
    meta, now = json.loads(meta_path.read_text()), config_hash()
    if meta["config_hash"] != now:
        raise ValueError(f"Forecast cache is out of date: it was built with config {meta['config_hash'][:12]} but the "
                         f"current data and parameters give {now[:12]}. {BUILD_HINT}")
    return {**{h: pd.read_parquet(p) for h, p in paths.items()}, "meta": meta}


def slice_eval(cache, P, drop_fern=False):
    """The last P targets for each horizon as {h: DataFrame}; nothing is re-estimated.

    drop_fern=True then removes target dates inside the Winter Storm Fern window, leaving fewer than P rows.
    """
    if not 1 <= P <= P_MAX:
        raise ValueError(f"P must be between 1 and {P_MAX}, got {P}")
    out = {}
    for h in HORIZONS:
        part = cache[h].tail(P)
        if drop_fern:
            part = part[~part["target_date"].between(*map(pd.Timestamp, FERN))]
        out[h] = part.reset_index(drop=True)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-cache", action="store_true", help="fit every model at every origin and save cache/")
    if parser.parse_args().build_cache:
        build_cache()
    else:
        parser.print_help()
