"""Part 1: engine cache, slicing and fit-failure fallback. Part 2: reproduce.py equals src.evaluation exactly."""
import numpy as np
import pandas as pd
import pytest

import reproduce
from src import engine, models
from src.data import load
from src.evaluation import DM_LOSS_NAMES, scoreboard, summarise


@pytest.fixture
def fake_cache(tmp_path, monkeypatch):
    """An up-to-date cache of made-up forecasts (real dates) in a temporary folder; no model is fitted."""
    df = load()
    fit = {"f": {1: 1.0, 5: 5.0}, "status": "ok", "params": np.zeros(1)}
    monkeypatch.setattr(models, "ols_direct", lambda train: fit)
    monkeypatch.setattr(models, "arima_iterated", lambda r, order, start: fit)
    monkeypatch.setattr(models, "garch_var", lambda r, start: fit)
    order = engine.load_order()
    monkeypatch.setattr(engine, "load_order", lambda: order)
    monkeypatch.setattr(engine, "CACHE_DIR", tmp_path)
    return df, engine.build_cache()


def test_cache_covers_the_last_820_targets(fake_cache):
    df, cache = fake_cache
    for h in (1, 5):
        assert list(cache[h]["target_date"]) == list(df.index[-820:])
        assert list(cache[h]["origin_date"]) == list(df.index[-820 - h : -h])
        assert np.array_equal(cache[h]["y"], df["r_hh"].iloc[-820:])
        assert (cache[h]["ols"] == h).all()
        assert not cache[h].isna().any().any()
    assert cache["meta"]["n_origins"] == 824


def test_slice_and_fern(fake_cache):
    df, cache = fake_cache
    for P in (250, 680, 820):
        part, no_fern = engine.slice_eval(cache, P), engine.slice_eval(cache, P, drop_fern=True)
        for h in (1, 5):
            assert list(part[h]["target_date"]) == list(df.index[-P:])
            removed = set(part[h]["target_date"]) - set(no_fern[h]["target_date"])
            assert removed == set(df.loc["2026-01-20":"2026-02-06"].index)
    with pytest.raises(ValueError, match="P must be"):
        engine.slice_eval(cache, 821)


def test_second_build_skips_fitting(fake_cache, monkeypatch):
    monkeypatch.setattr(engine, "run_origins", lambda *a: pytest.fail("refitted an up-to-date cache"))
    engine.build_cache()


def test_changed_config_or_missing_file_is_a_clear_error(fake_cache, monkeypatch):
    before = engine.config_hash()
    for name, value in (("TRIM", "2016-02-01"), ("FFILL_LIMIT", 5)):
        with monkeypatch.context() as m:
            m.setattr(engine, name, value)
            assert engine.config_hash() != before, name
    with monkeypatch.context() as m:
        m.setattr(engine, "W", 900)
        assert engine.config_hash() != before
        with pytest.raises(ValueError, match="out of date.*--build-cache"):
            engine.load_cache()
    (engine.CACHE_DIR / "forecasts_h5.parquet").unlink()
    with pytest.raises(FileNotFoundError, match="forecasts_h5.parquet.*--build-cache"):
        engine.load_cache()


def test_failed_fit_is_carried_forward(monkeypatch):
    """Origin 1 fits; origins 2-3 fail: parameters stay fixed, the forecast is finite and updates with new data."""
    df, order = load(), tuple(engine.load_order()["order"])
    o = engine.all_origins(len(df))[10]
    good, _, warm = engine.run_origin(df.iloc[: o + 1], order, {})
    r = df["r_hh"].iloc[o + 1 - engine.W : o + 1]
    for h in (1, 5):  # fixed-parameter forecasts on the same window reproduce the fitted ones
        assert engine._fixed_arima(r, order, warm["arima"])[h] == pytest.approx(good["arima"][h], rel=1e-6)
        assert engine._fixed_garch(r, warm["garch"])[h] == pytest.approx(good["garch"][h], rel=1e-6)

    real = {"arima_iterated": models.arima_iterated, "garch_var": models.garch_var}
    for name, fit in real.items():
        calls = iter([True, False, False])
        monkeypatch.setattr(models, name, lambda *a, fit=fit, calls=calls: fit(*a) if next(calls) else models._failed())
    tables = engine.run_origins(df, range(o, o + 3), order)
    assert engine.count_carried_forward(tables) == {"ols": 0, "arima": 2, "garch": 2}
    for table in tables.values():
        for name in ("arima", "garch"):
            assert list(table[f"{name}_status"]) == ["ok", "carried_forward", "carried_forward"]
            assert np.isfinite(table[name]).all()
            assert table[name].nunique() == 3


def test_failure_without_earlier_parameters_raises(monkeypatch):
    df = load()
    monkeypatch.setattr(models, "garch_var", lambda r, start: models._failed())
    with pytest.raises(RuntimeError, match="GARCH failed"):
        engine.run_origin(df.iloc[:1500], (0, 0), {})


def test_gap_flag_marks_undefined_wti_return():
    """WTI returns are undefined on 2020-04-20 and 2020-04-21, so those two origins are flagged."""
    df = load().loc[:"2020-04-30"]
    origins = range(df.index.get_loc(pd.Timestamp("2020-04-17")), df.index.get_loc(pd.Timestamp("2020-04-23")))
    table = engine.run_origins(df, origins, (0, 0))[1]
    flagged = table.loc[table["wti_gap_flag"] == 1, "origin_date"]
    assert [str(d.date()) for d in flagged] == ["2020-04-20", "2020-04-21"]


# Part 2: reproduce.py against src.evaluation, on the real committed cache
CASES = [(P, h, fern) for P in (250, 680, 820) for h in (1, 5) for fern in (False, True)]
SAMPLE = {False: "Full sample", True: "Excluding Winter Storm Fern"}


def app_side(P, h, drop_fern):
    """The slice and tables as the app gets them: slice_eval removes Fern itself, then summarise."""
    part = engine.slice_eval(engine.load_cache(), P, drop_fern)[h]
    return part, summarise(part, h, False)


@pytest.mark.parametrize("P, h, drop_fern", CASES)
def test_reproduce_equals_summarise_exactly(P, h, drop_fern):
    mine = reproduce.all_results(engine.load_cache(), P)[SAMPLE[drop_fern], h]
    _, expected = app_side(P, h, drop_fern)
    assert mine.keys() == expected.keys()
    assert ("hit_rate" in mine) == (h == 1)
    assert mine["P"] == expected["P"]
    for key in expected.keys() - {"P"}:
        pd.testing.assert_frame_equal(mine[key], expected[key], check_exact=True)


@pytest.mark.parametrize("var_bench", ["roll21", "ewma"])
@pytest.mark.parametrize("P, h, drop_fern", CASES)
def test_reproduce_equals_scoreboard_exactly(P, h, drop_fern, var_bench):
    mine = reproduce.all_results(engine.load_cache(), P)[SAMPLE[drop_fern], h]
    part, _ = app_side(P, h, drop_fern)
    ratios = mine["ratios"].set_index(["model", "benchmark", "loss"])
    dm = mine["dm"].set_index(["model", "benchmark", "loss"])
    board = scoreboard(part, h, var_bench)
    assert len(dm) == len(board["mean"]) + len(board["variance"]) == 10
    for race in ("mean", "variance"):
        for row in board[race].itertuples():
            losses = mine[f"{race}_race"][row.loss]
            assert (losses[row.model], losses[row.benchmark]) == (row.model_loss, row.benchmark_loss)
            test = dm.loc[(row.model, row.benchmark, DM_LOSS_NAMES[row.loss])]
            assert (test["dm_star"], test["p_value"]) == (row.dm_star, row.p_value)
            if row.benchmark != "arima":  # OLS vs ARIMA is a DM test only, it has no ratio row
                ratio = ratios.loc[(row.model, row.benchmark, row.loss)]
                assert (ratio["ratio"], ratio["label"]) == (row.ratio, row.label)


def text_rows(table):
    """Each table row as the list of words it should print as, with decimals rounded to 4 places."""
    if "model" not in table:
        table = table.rename_axis("model").reset_index()
    return [" ".join(f"{v:.4f}" if isinstance(v, float) else str(v) for v in row).split()
            for row in table.itertuples(index=False)]


def test_printed_and_exported_numbers_match(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(reproduce, "OUT_DIR", tmp_path / "out")
    reproduce.main(["--P", "300", "--export"])
    printed = iter([line.split() for line in capsys.readouterr().out.splitlines()])
    saved = {key: pd.read_csv(tmp_path / "out" / f"{key}_P300.csv") for key in reproduce.TITLES}
    for fern in (False, True):
        for h in (1, 5):
            _, expected = app_side(300, h, fern)
            for key in (k for k in reproduce.TITLES if k in expected):
                for row in text_rows(expected[key]):
                    assert row in printed, f"not printed in order: {row}"  # moves forward through the output
                table = saved[key]
                block = table[(table["sample"] == SAMPLE[fern]) & (table["h"] == h)]
                assert (block["P"] == expected["P"]).all()
                assert text_rows(block.drop(columns=["sample", "h", "P"])) == text_rows(expected[key])


def test_options_and_clear_errors(tmp_path, monkeypatch, capsys):
    for bad in (["--P", "249"], ["--P", "821"], ["--h", "2"]):
        with pytest.raises(SystemExit):
            reproduce.parse_args(bad)
    reproduce.main(["--h", "5"])
    out = capsys.readouterr().out
    assert "h=5, P=680" in out and "h=1, P=" not in out

    monkeypatch.setattr(reproduce, "build_cache", lambda: "built")
    assert reproduce.get_cache(rebuild=True) == "built"
    monkeypatch.setattr(engine, "CACHE_DIR", tmp_path)
    with pytest.raises(SystemExit, match="--build-cache(.|\n)*--rebuild"):
        reproduce.main([])

    def altered():
        raise ValueError("data has been altered")
    monkeypatch.setattr(reproduce, "verify_manifest", altered)
    with pytest.raises(SystemExit, match="FAILED.*altered"):
        reproduce.main([])
