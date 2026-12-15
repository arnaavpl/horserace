"""No look-ahead: changing raw prices dated after an origin must not change forecasts made at that origin."""
import json

import numpy as np
import pandas as pd
import pytest

from src import engine
from src.data import MANIFEST, RAW_DIR, SERIES, _sha256, load
from src.diagnostics import select_arima_order

N_ORIGINS = 3  # consecutive origins, so the warm starts are exercised too
FITTED = ["ols", "arima", "garch"]
BENCHMARKS = ["zero", "rollmean", "roll21", "ewma"]


def perturbed_panel(folder, after):
    """Rebuild the whole data frame from raw CSVs whose prices dated later than `after` are scrambled."""
    rng, manifest = np.random.default_rng(0), json.loads(MANIFEST.read_text())
    for fred_id in SERIES.values():
        raw = pd.read_csv(RAW_DIR / f"{fred_id}.csv", na_values=["."])
        later = pd.to_datetime(raw.iloc[:, 0]) > after
        raw.loc[later, fred_id] *= np.exp(rng.normal(0, 0.5, later.sum()))
        path = folder / f"{fred_id}.csv"
        raw.to_csv(path, index=False)
        manifest[path.name]["sha256"] = _sha256(path)
    (folder / "manifest.json").write_text(json.dumps(manifest))
    return load(folder, folder / "manifest.json")


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """Forecasts at the same origins from the true data and from data scrambled after the last origin."""
    df, order = load(), tuple(engine.load_order()["order"])
    origins = engine.all_origins(len(df))[10 : 10 + N_ORIGINS]
    changed = perturbed_panel(tmp_path_factory.mktemp("raw"), df.index[origins[-1]])
    assert changed.index.equals(df.index)
    return engine.run_origins(df, origins, order), engine.run_origins(changed, origins, order)


@pytest.mark.parametrize("h", [1, 5])
@pytest.mark.parametrize("model", FITTED + BENCHMARKS)
def test_future_data_does_not_change_forecast(runs, model, h):
    true, changed = runs
    assert len(true[h]) == N_ORIGINS
    assert (true[h][model] == changed[h][model]).all()  # bit for bit


@pytest.mark.parametrize("h", [1, 5])
def test_perturbation_really_changed_the_targets(runs, h):
    """Guards against a test that passes only because nothing was perturbed."""
    true, changed = runs
    assert true[h]["y"].iloc[-1] != changed[h]["y"].iloc[-1]


def test_data_at_the_origin_is_used():
    """The opposite check: changing returns ON the origin date must move every fitted forecast."""
    df, order = load(), tuple(engine.load_order()["order"])
    o = engine.all_origins(len(df))[10]
    hist = df.iloc[: o + 1].copy()
    before, _, _ = engine.run_origin(hist, order, {})
    hist.iloc[-1, hist.columns.get_indexer(["r_hh", "r_wti", "r_usd"])] += 10.0
    after, _, _ = engine.run_origin(hist, order, {})
    for model in FITTED:
        for h in (1, 5):
            assert before[model][h] != after[model][h], (model, h)


def test_arima_order_ignores_evaluation_rows(tmp_path):
    """Scrambling everything from the first origin onwards leaves the BIC values unchanged."""
    df = load()
    changed = perturbed_panel(tmp_path, df.index[engine.all_origins(len(df))[0] - 1])
    assert select_arima_order(df, max_order=1)["bic_table"] == select_arima_order(changed, max_order=1)["bic_table"]
