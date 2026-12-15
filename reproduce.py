"""Reproduces every results table from the pinned data and the saved forecasts, without the app.

Run `python reproduce.py` (options: --P, --h, --rebuild, --export). Every number comes from
src.evaluation; this file only prints and saves. Returns, RMSE and MAE are in %; variance-RMSE is in %^2.
"""
import argparse

import pandas as pd

from src.config import FERN, HORIZONS, P_DEFAULT, P_MAX, P_MIN
from src.data import ROOT, load, verify_manifest
from src.engine import build_cache, load_cache, load_order, slice_eval
from src.evaluation import summarise

OUT_DIR = ROOT / "out"
SAMPLES = {"Full sample": False, "Excluding Winter Storm Fern": True}  # name: drop_fern
TITLES = {
    "mean_race": "Mean race: average loss (RMSE and MAE in %)",
    "variance_race": "Variance race: average loss (variance_rmse in %^2, qlike has no unit)",
    "ratios": "Loss ratios: model / benchmark (above 1 means the model is worse)",
    "dm": "Diebold-Mariano tests (negative dm_star means the model did better than the benchmark)",
    "hit_rate": "Direction hit rate, h=1 only (share_up = always guessing up on the same days)",
}


def evaluation_days(text):
    """Read --P: a whole number of evaluation days between P_MIN and P_MAX."""
    value = int(text)
    if not P_MIN <= value <= P_MAX:
        raise argparse.ArgumentTypeError(f"must be between {P_MIN} and {P_MAX}, got {value}")
    return value


def parse_args(argv=None):
    """Read the command-line options."""
    parser = argparse.ArgumentParser(description="Print every results table from the pinned data and saved forecasts.")
    parser.add_argument("--P", type=evaluation_days, default=P_DEFAULT,
                        help=f"number of evaluation days, {P_MIN} to {P_MAX} (default {P_DEFAULT})")
    parser.add_argument("--h", type=int, choices=HORIZONS, help="one horizon in trading days (default: both)")
    parser.add_argument("--rebuild", action="store_true",
                        help="re-fit the models if the saved forecasts are missing or out of date (several minutes)")
    parser.add_argument("--export", action="store_true", help="also save every table as a CSV file in out/")
    return parser.parse_args(argv)


def get_cache(rebuild):
    """The saved forecasts. With rebuild=True they are built first, but only if missing or out of date."""
    try:
        return build_cache() if rebuild else load_cache()
    except (FileNotFoundError, ValueError) as problem:
        raise SystemExit(f"{problem}\nOr run: python reproduce.py --rebuild") from problem


def all_results(cache, P, horizons=HORIZONS):
    """{(sample name, h): tables from src.evaluation.summarise} for the last P targets."""
    part = slice_eval(cache, P)
    return {(name, h): summarise(part[h], h, drop_fern) for name, drop_fern in SAMPLES.items() for h in horizons}


def print_inputs(meta):
    """Print the data summary, the ARIMA order and the number of failed fits."""
    df, order = load(), load_order()
    filled = df.attrs["ffilled_days"]
    print("Manifest check: OK (all raw files match their SHA-256)")
    print(f"Data: {df.index[0].date()} to {df.index[-1].date()}, T = {len(df)} trading days")
    print(f"Imputed WTI lags: {int(df['wti_gap_flag'].sum())}")
    print(f"Forward-filled days: WTI {filled['wti']}, dollar index {filled['usd']}")
    print(f"ARIMA order (p,q): {tuple(order['order'])}, BIC {order['bic']:.4f}, "
          f"chosen on data before {order['cutoff_date']}")
    failed = ", ".join(f"{name} {count}" for name, count in meta["carried_forward"].items())
    print(f"Failed fits over all {meta['n_origins']} origins: {failed}")


def print_results(results, P):
    """Print every table, rounded to 4 decimals, one block per sample and horizon."""
    for (sample, h), tables in results.items():
        print(f"\n{'=' * 88}\n{sample}, h={h}, P={tables['P']} evaluation days\n{'=' * 88}")
        if SAMPLES[sample]:
            print(f"The {P - tables['P']} target days from {FERN[0]} to {FERN[1]} are removed; "
                  "the DM test treats\nthe remaining days as if they were consecutive.")
        for key, title in TITLES.items():
            if key in tables:
                show_index = key not in ("ratios", "dm")  # these two name the model in a column instead
                print(f"\n{title}\n{tables[key].to_string(index=show_index, float_format='{:.4f}'.format)}")


def export(results, P, h=None):
    """Save one CSV per table in out/, all samples and horizons together, rounded to 4 decimals."""
    OUT_DIR.mkdir(exist_ok=True)
    for key in TITLES:
        parts = []
        for (sample, horizon), tables in results.items():
            if key in tables:
                table = tables[key]
                if "model" not in table:
                    table = table.rename_axis("model").reset_index()
                parts.append(table.assign(sample=sample, h=horizon, P=tables["P"]))
        if parts:
            table = pd.concat(parts, ignore_index=True)
            table = table[["sample", "h", "P", *table.columns.drop(["sample", "h", "P"])]]
            path = OUT_DIR / f"{key}_P{P}{f'_h{h}' if h else ''}.csv"
            table.to_csv(path, index=False, float_format="%.4f", lineterminator="\n")
            print(f"Saved {path}")


def main(argv=None):
    """Check the data, load the saved forecasts, then print (and optionally save) every table."""
    args = parse_args(argv)
    try:
        verify_manifest()
    except ValueError as problem:
        raise SystemExit(f"Manifest check FAILED: {problem}") from problem
    cache = get_cache(args.rebuild)
    results = all_results(cache, args.P, (args.h,) if args.h else HORIZONS)
    print_inputs(cache["meta"])
    print_results(results, args.P)
    if args.export:
        print()
        export(results, args.P, args.h)


if __name__ == "__main__":
    main()
