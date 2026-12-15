# Plan: FIN41660 Henry Hub horserace

Rules: one task per session, stop and summarise after it. Each task is 30 minutes or less and touches the one
file named. Finish every task by running `python -m pytest -q` and `python -m ruff check . --fix` and pasting output.
Test-first ONLY for src/evaluation.py (tasks E1-E3); everywhere else code first, then its test as a separate task.
Details of every number are in docs/spec.md.

Owners: A = models and engine, B = data and diagnostics, C = evaluation, reproduce.py, tests, D = app.

Calendar (today is Tue 15 Dec): data, diagnostics, models, evaluation by end of Tue/Wed morning;
engine, cache, reproduce, parity by Wed night; app pages Thu; polish and verification Thu night/Fri morning.
Submit Fri 18 Dec by 18:00, leaving 5.5 hours before the 23:30 deadline.

## Phase 1: data (B)
| ID | Owner | File | Task | Check |
|---|---|---|---|---|
| D1 | B | src/config.py | Constants (W, P_MAX, P_DEFAULT, P_MIN, horizons, lambda, Fern dates, sample dates, ffill limit). `config_hash()` is in src/engine.py. | python -c "from src.engine import config_hash; print(config_hash())" is stable across two runs. |
| D2 | B | src/data.py | `--download` command: fetch the three FRED CSVs for 2015-12-01 to 2026-11-30 into data/raw, write data/manifest.json with SHA-256. Run once, commit CSVs. | Three CSVs and manifest exist; last date <= 2026-11-30; re-running download is not needed again. |
| D3 | B | src/data.py | `load()`: verify manifest, build HH calendar, ffill(limit=3) price levels, returns, lag 1, WTI gap NaN/impute/flag, trim to 2016-01-04, add y2. | python -c "from src.data import load; d=load(); print(d.shape, d.isna().sum().sum())" prints exactly 2 NaN, in r_wti only (2020-04-20 and 2020-04-21). |
| D4 | B | tests/test_alignment.py | Anchors: HH 23.86 on 2021-02-17, 30.72 on 2026-01-23; 2024-11-11 and 2025-10-13 present; row count equals HH count; manifest tamper raises. | pytest tests/test_alignment.py passes. |
| D5 | B | tests/test_wti_gap.py | WTI -36.98 on 2020-04-20; r_wti NaN exactly on 20 and 21 Apr; imputed 0 with flag on the two lag rows; no unflagged WTI return below -50%. | pytest tests/test_wti_gap.py passes. |

## Phase 2: diagnostics (B)
| ID | Owner | File | Task | Check |
|---|---|---|---|---|
| G1 | B | src/diagnostics.py | Summary stats (mean, sd, skew, excess kurtosis vs 0), Ljung-Box on r and r^2, ARCH-LM, as functions returning DataFrames. | Called on df, excess kurtosis for HH is > 0 and printed with that wording. |
| G2 | B | src/diagnostics.py | GJR-GARCH(1,1,1)-t leverage estimate and its p-value, diagnostic only; plus WTI-gap and ffill count table. | Function returns a one-row table; no race code imports it. |
| G3 | B | tests/test_alignment.py | Add test that diagnostics run on df and that excess-kurtosis column compares with 0, not 3. | pytest passes. |

## Phase 3: models (A)
| ID | Owner | File | Task | Check |
|---|---|---|---|---|
| M1 | A | src/models.py | `fit_ols(train, h)` and `forecast_ols`: direct h-step, pairs with s+h <= origin only. | Hand call on a small slice returns a float in %. |
| M2 | A | src/models.py | `select_arima_order(df, T)`: BIC grid p,q <= 3, rows idx < T-825 only; `forecast_arima(train, order, h)` iterated. | Returns (p,q); function signature cannot see rows after cutoff. |
| M3 | A | src/models.py | `forecast_garch(train, h, start_params)`: GARCH(1,1)-t, constant mean, x100 returns, iterated daily variance for day t+h, warm start, fallback flag on failure. | Output > 0, units %^2; h=1 close to sample variance on a long slice. |
| M4 | A | src/models.py | Benchmarks: zero, rolling mean (W), rolling-21 variance (ddof=1), EWMA 0.94 (init first 21 returns). | Hand-checked on a 30-row toy series. |
| M5 | A | tests/test_no_lookahead.py | Per-model test: perturb data after origin, forecast unchanged; ARIMA order unchanged when evaluation rows are perturbed. | pytest tests/test_no_lookahead.py passes for models (engine part added in E5). |

## Phase 4: evaluation, test-first (C)
| ID | Owner | File | Task | Check |
|---|---|---|---|---|
| E1 | C | tests/test_qlike.py | Write failing tests: QLIKE answer key (2.386294, 1.386294, 6.405465), loss ratio wording ("worse" when > 1), variance-RMSE, hit-rate with zero-return handling. | pytest fails because src/evaluation.py has no functions yet. |
| E2 | C | tests/test_dm.py | Write failing tests: answer key h=1 (DM 1.4564, HLN 0.948683, DM* 1.3817, p 0.2004) and h=2 (lrv 0.04284, DM 2.1390, DM* 1.8150, p 0.1029); statsmodels HAC cross-check for h=1,2,5 on random d. | pytest fails for the right reason (missing functions). |
| E3 | C | src/evaluation.py | Implement losses, ratios and wording, hit rate, `dm_test` (Bartlett lag h-1, HLN, t(P-1)). Own code, no copy of third-party dm_test. | tests/test_qlike.py and tests/test_dm.py pass. |
| E4 | C | src/evaluation.py | `summarise(slice_df, h, drop_fern)`: returns the full tables (mean race, variance race, DM table, hit rates) from a forecast slice. Keep under 300 lines total, else stop and ask. | One test call on synthetic forecasts returns every column in spec section 5. |

## Phase 5: engine and cache (A)
| ID | Owner | File | Task | Check |
|---|---|---|---|---|
| N1 | A | src/engine.py | `run_origin(df, o, h, order, warm)`: all seven models for one origin, no look-ahead, window 1000. | One origin returns seven forecasts. |
| N2 | A | src/engine.py | `build_cache()`: loop 820+ origins for h in {1,5}, warm starts, progress print, fit-failure counts, write parquet + meta json named by config hash. CLI `--build-cache`. | python -m src.engine --build-cache finishes (record minutes) and writes both files. |
| N3 | A | src/engine.py | `load_cache()` and `slice_cache(P, drop_fern)`: last P targets, optional Fern removal; error message with build command if cache missing. | P=680 gives 680 rows per model per h; second build call skips fitting. |
| N4 | A | tests/test_no_lookahead.py | Engine-level test on a short synthetic frame: perturb rows after an origin and compare cache rows at earlier origins bit for bit. | pytest passes. |
| N5 | A | tests/test_parity.py | Part 1: cache slice sizes, hash changes when W changes, ex-Fern removes exactly the Fern target dates. | pytest passes. |

## Phase 6: reproduce and parity (C)
| ID | Owner | File | Task | Check |
|---|---|---|---|---|
| R1 | C | reproduce.py | Print data summary, ARIMA order, mean race and variance race tables for P=680 and 820, full and ex-Fern, using only src.engine and src.evaluation. | python reproduce.py prints sections 1-4 of spec section 5. |
| R2 | C | reproduce.py | Add hit rates (OLS, ARIMA, rolling mean, h=1), counts and fit failures; "worse/better than benchmark" wording; `--P` option. | python reproduce.py output contains every item in spec section 5. |
| R3 | C | tests/test_parity.py | Part 2: parse numbers from reproduce's return values vs `summarise` from the app path; equal to 1e-9. | pytest tests/test_parity.py passes. |

## Phase 7: app pages (D)
Charts via src/plots.py only; every chart gets a source caption and event annotations; no emojis, KPI grids, gradients.
| ID | Owner | File | Task | Check |
|---|---|---|---|---|
| P1 | D | .streamlit/config.toml | Theme (flat colours, serif/sans from static/fonts), no gradients. | App starts with the theme. |
| P2 | D | src/plots.py | One Plotly template plus `price_returns_fig`, `loss_diff_fig`, `cum_loss_fig`, each taking a source caption and event annotations (WTI Apr 2020, Uri Feb 2021, Fern Jan-Feb 2026). | Each function returns a Figure with annotations and caption text. |
| P3 | D | src/ui.py | Shared sidebar: P slider (250-820, default 680), horizon radio (1, 5), ex-Fern toggle; `get_slice()` calling engine. Moves of controls never fit models. | Moving slider returns in under 1 s. |
| P4 | D | app.py | Home page: one-paragraph question, headline result table (ratios with wording), data and cache status, link list. | App starts; ratio above 1 shows "worse than benchmark". |
| P5 | D | pages/1_Data.py | Data page: series charts, calendar and ffill table, WTI gap note, manifest check. | Page renders, captions present. |
| P6 | D | pages/2_Mean_race.py | RMSE/MAE table, loss ratios, DM table, cumulative loss difference chart, hit rates (h=1). | Numbers equal reproduce.py for same P. |
| P7 | D | pages/3_Variance_race.py | Variance-RMSE/QLIKE table, ratios, DM table, forecast-vs-proxy chart. | Numbers equal reproduce.py for same P. |
| P8 | D | pages/4_Diagnostics.py | Diagnostics tables and the GJR leverage line, labelled "descriptive, full sample". | Renders; kurtosis wording correct. |
| P9 | D | pages/5_Method.py | Timing diagram in text, pre-registered Fern sensitivity, assumptions list, data sources, reproduce commands. | Renders. |

## Phase 8: polish (D, C)
| ID | Owner | File | Task | Check |
|---|---|---|---|---|
| L1 | D | src/plots.py | Axis labels with units, consistent colours, legend order; remove any chart without caption. | Visual pass over all pages. |
| L2 | D | src/ui.py | Empty and error states (missing cache shows build command); table number formatting. | Delete cache temporarily: clear message, no traceback. |
| L3 | C | README.md | Install, build-cache, reproduce, test, lint, run, in `cmd` and `python -m cmd` forms; Windows and macOS notes. | A fresh reader can follow it. |
| L4 | C | CONTRIBUTIONS.md | Who did what (owners A-D), matching git history. | File matches git log. |
| L5 | C | AI_LOG.md | Record AI use honestly (also AI_USE.md if the course requires it). | Reads as an accurate log. |

## Phase 9: verification (all, one file each)
| ID | Owner | File | Task | Check |
|---|---|---|---|---|
| V1 | C | tests/test_parity.py | Fresh-clone dry run: delete cache, build-cache, reproduce, compare to saved reproduce output. | Identical numbers. |
| V2 | C | reproduce.py | Final output saved to docs/reproduce_output.txt via `python reproduce.py > docs/reproduce_output.txt` (file named in task). | File committed, matches app. |
| V3 | B | tests/test_alignment.py | Full pytest and ruff run on a second machine (macOS if available), fix path issues only. | Both green. |
| V4 | D | app.py | Click every page at P=250, 680, 820, h=1 and 5, Fern on and off; no tracebacks. | Checklist ticked in the summary. |
| V5 | C | README.md | Final read-through against spec section 6; freeze: tag release, submit by Fri 18 Dec 18:00. | Submitted. |

## Phase 10: optional "Call the move" page (D), only if V1-V5 are done
| ID | Owner | File | Task | Check |
|---|---|---|---|---|
| O1 | D | pages/6_Call_the_move.py | Page where the user guesses up/down for the next test-set day, then sees OLS, ARIMA, rolling mean and the realised sign from the cache (past days only, no live data). Reuses src.evaluation hit-rate. | Score tally matches hit-rate function; no new library. |
