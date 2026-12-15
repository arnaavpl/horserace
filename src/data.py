"""Loads pinned data/raw CSVs, verifies SHA-256, builds returns and regressors.

Prices are USD/MMBtu (Henry Hub), USD/barrel (WTI), index level (dollar).
Returns are percent log returns, r_t = 100*ln(P_t/P_{t-1}); variances are in %^2.
The app and tests only call load_panel(); only `--download` ever touches the network.
"""
import argparse
import hashlib
import json
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import END, FFILL_LIMIT, START, TRIM

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "manifest.json"
SERIES = {"hh": "DHHNGSP", "wti": "DCOILWTICO", "usd": "DTWEXBGS"}
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={id}&cosd={cosd}&coed={coed}"


def _sha256(path):
    """Hex SHA-256 of a file's raw bytes."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read_prices(path):
    """Read one FRED CSV into a price Series indexed by date; '.' (holiday) becomes NaN."""
    raw = pd.read_csv(path, na_values=["."])
    prices = pd.Series(raw.iloc[:, 1].to_numpy(dtype=float), index=pd.to_datetime(raw.iloc[:, 0]))
    return prices.sort_index()


def download():
    """Fetch the three FRED CSVs once into data/raw and write data/manifest.json."""
    if MANIFEST.exists():
        raise SystemExit("data/manifest.json already exists: data is frozen, delete it deliberately to re-download.")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    files = {}
    for fred_id in SERIES.values():
        url = URL.format(id=fred_id, cosd=START, coed=END)
        request = urllib.request.Request(url, headers={"User-Agent": "python-urllib"})
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read()
        path = RAW_DIR / f"{fred_id}.csv"
        path.write_bytes(body)
        prices = _read_prices(path)
        if prices.index.max() > pd.Timestamp(END):
            raise SystemExit(f"{fred_id}: last date {prices.index.max().date()} is after {END}")
        files[path.name] = {
            "fred_id": fred_id,
            "sha256": _sha256(path),
            "rows": len(prices),
            "first_date": str(prices.index.min().date()),
            "last_date": str(prices.index.max().date()),
            "download_date": date.today().isoformat(),
        }
        print(f"{path.name}: {files[path.name]['rows']} rows, {files[path.name]['first_date']} to {files[path.name]['last_date']}")
    MANIFEST.write_text(json.dumps(files, indent=2) + "\n")


def verify_manifest(raw_dir=RAW_DIR, manifest=MANIFEST):
    """Raise ValueError if any raw CSV is missing or its SHA-256 differs from the manifest."""
    expected = json.loads(Path(manifest).read_text())
    for name, info in expected.items():
        path = Path(raw_dir) / name
        if not path.exists():
            raise ValueError(f"{name} is missing from {raw_dir}")
        if _sha256(path) != info["sha256"]:
            raise ValueError(f"{name} does not match the SHA-256 in the manifest: data has been altered")
    return True


def no_price_days():
    """Number of days in the raw Henry Hub file on which FRED gives no price (mostly holidays)."""
    return int(_read_prices(RAW_DIR / f"{SERIES['hh']}.csv").isna().sum())


def _log_return(price):
    """Percent log return; NaN where either price is not positive (log undefined)."""
    prev = price.shift(1)
    ok = (price > 0) & (prev > 0)
    ratio = (price / prev).where(ok)
    return 100.0 * np.log(ratio)


def load_panel(raw_dir=RAW_DIR, manifest=MANIFEST):
    """Return the final frame (index = Henry Hub trading day, ascending, from 2016-01-04).

    Columns: hh_price, wti_price, usd_price (levels on the HH calendar after ffill(limit=3));
    r_hh, r_wti, r_usd (percent log returns; r_wti is NaN on 2020-04-20 and 2020-04-21);
    x_wti, x_usd, x_hh (returns lagged one day, percent; x_wti imputed 0 on the two rows after the gap);
    wti_gap_flag (1 where x_wti was imputed); y2 (r_hh squared, %^2).
    Order: calendar, ffill price levels, returns, lag 1, trim. Never an inner join.
    """
    verify_manifest(raw_dir, manifest)
    raw = {k: _read_prices(Path(raw_dir) / f"{v}.csv") for k, v in SERIES.items()}
    calendar = raw["hh"].dropna().index
    prices, filled = {}, {}
    for key in SERIES:
        on_cal = raw[key].reindex(calendar)
        prices[key] = on_cal.ffill(limit=FFILL_LIMIT)
        filled[key] = int((on_cal.isna() & prices[key].notna()).loc[TRIM:].sum())
    ret = {key: _log_return(prices[key]) for key in SERIES}

    df = pd.DataFrame({
        "hh_price": prices["hh"], "wti_price": prices["wti"], "usd_price": prices["usd"],
        "r_hh": ret["hh"], "r_wti": ret["wti"], "r_usd": ret["usd"],
        "x_wti": ret["wti"].shift(1), "x_usd": ret["usd"].shift(1), "x_hh": ret["hh"].shift(1),
    })
    gap = (prices["wti"] <= 0) | (prices["wti"].shift(1) <= 0)  # returns undefined here
    df["wti_gap_flag"] = gap.shift(1, fill_value=False).astype(int)
    df["x_wti"] = df["x_wti"].where(df["wti_gap_flag"] == 0, 0.0)
    df["y2"] = df["r_hh"] ** 2

    df = df.loc[TRIM:]
    unexpected = df.drop(columns="r_wti").isna().sum().sum()
    if unexpected:
        raise ValueError(f"{unexpected} unexpected NaN values after trim (ffill limit exceeded?)")
    df.attrs["ffilled_days"] = {"wti": filled["wti"], "usd": filled["usd"]}
    return df


load = load_panel

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="fetch the FRED CSVs once and write the manifest")
    if parser.parse_args().download:
        download()
    else:
        parser.print_help()
