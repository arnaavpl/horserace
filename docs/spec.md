# Spec: FIN41660 Henry Hub forecasting horserace

Status: final design. Deadline Fri 18 Dec 2026 23:30. Everything free: no API keys, no AI calls at runtime,
the app never calls FRED. All commands use `python -m ...` (see CLAUDE.md); README shows both forms.

Items marked **[FIXED HERE]** are places the locked design was silent. They are decided below so nobody
guesses later; change them only deliberately.

## 1. Data

### 1.1 Raw files (frozen)
| File | FRED id | Content | Unit |
|---|---|---|---|
| data/raw/DHHNGSP.csv | DHHNGSP | Henry Hub spot price | USD/MMBtu |
| data/raw/DCOILWTICO.csv | DCOILWTICO | WTI spot price | USD/barrel |
| data/raw/DTWEXBGS.csv | DTWEXBGS | Nominal Broad US Dollar Index | index level |

- Downloaded once (manual command `python -m src.data --download`), range 2015-12-01 to 2026-11-30.
  FRED marks holidays as "." -> parse as NaN. Last observation must be on or before 2026-11-30.
- `data/manifest.json`: for each file: filename, SHA-256, row count, first date, last date, download date.
- `src.data.load()` reads only data/raw/*.csv and raises if any SHA-256 differs from the manifest.

### 1.2 Construction order (never changed)
1. Calendar = dates where DHHNGSP is not NaN (Henry Hub trading days), from 2015-12-01.
2. Reindex WTI and USD **price levels** to that calendar with `ffill(limit=3)`. Never inner-join.
   Never drop a row before differencing. HH dates 2024-11-11 and 2025-10-13 must be present
   (US holidays for WTI/USD, trading days for HH).
3. Returns r = 100*ln(P_t / P_{t-1}) in percent, for HH, WTI, USD, on that calendar.
4. WTI -36.98 on 2020-04-20: a log return is undefined, so WTI return on 2020-04-20 and 2020-04-21 are NaN.
5. Regressors = returns lagged 1 day (row t holds the return dated t-1).
   The lagged WTI regressor is NaN on the two rows after the gap; impute 0 there and set `wti_gap_flag = 1`.
   (Rows 2020-04-21 and 2020-04-22 hold the lags of the NaN returns; the test asserts the exact flagged rows
   from the calendar, and that no other WTI/USD/HH lag is NaN after the trim.)
6. Trim: keep rows from 2016-01-04 onward (first row is dropped only after returns and lags exist).

### 1.3 Final frame `df` (index = date, ascending, T rows)
| Column | Meaning | Unit |
|---|---|---|
| hh_price, wti_price, usd_price | levels on HH calendar (after ffill) | USD/MMBtu, USD/bbl, index |
| r_hh | HH log return | % (x100) |
| r_wti, r_usd | WTI, USD log returns (r_wti NaN on the two gap dates) | % |
| x_wti, x_usd, x_hh | lag-1 regressors: r_wti, r_usd, r_hh of the previous row | % |
| wti_gap_flag | 1 where x_wti was imputed to 0 | 0/1 |
| y2 | r_hh squared | %^2 |

Variances everywhere are in %^2. The variance proxy for a target date is y2 = r_hh^2.

### 1.4 Data anchors (tests/test_alignment.py, tests/test_wti_gap.py)
- HH = 23.86 on 2021-02-17; HH = 30.72 on 2026-01-23; WTI = -36.98 on 2020-04-20 (raw file).
- HH dates 2024-11-11 and 2025-10-13 are in `df.index`.
- No WTI return below -50% except the flagged NaN dates (NaN is not "below -50%").
- r_wti is NaN on exactly 2020-04-20 and 2020-04-21; x_wti is 0 with flag 1 on the two following rows.
- Row count of `df` equals the number of HH observations from 2016-01-04 (no inner-join loss).
- Known mistakes to avoid: excess kurtosis > 3 (correct: > 0); dropping the negative WTI row before
  differencing (fake -72% return); inner-joining (deletes HH days); a December 2026 end date.

## 2. Timing: origin t forecasts t+h

Rows are indexed 0..T-1. Origin index o, horizon h in {1, 5}, target index o+h.

- A forecast made at origin o uses only rows with index <= o. At origin o the available returns are
  r_hh[0..o], and the available regressors are x_*[0..o]. The lagged regressor in row o is the return dated
  o-1, so it is known at o. **[FIXED HERE]** For the h=1 OLS the forecast for target o+1 uses the **returns
  dated o** (i.e. row o+1's `x_*`, which equals row o's `r_*`), because those are known at close of o.
- Evaluation set: the last P target dates, i.e. targets T-P .. T-1. So origins are T-P-h .. T-1-h.
  For P_max=820, h=5 the first origin index is T-825, which is why the ARIMA order uses rows idx < T-825.
- Training window at origin o: the last W=1000 rows ending at o. Training pairs for horizon h are
  (regressors known at s, r_hh[s+h]) for s+h <= o; so for h=5 the last five pairs are dropped. No pair
  uses a target later than o.
- Both horizons use the same P: P targets for each h. Loss series are indexed by **target date**.

Model definitions (all re-fitted at every origin, warm starts allowed):

| Race | Model | h=1 | h=5 |
|---|---|---|---|
| Mean | OLS | r_{o+1} on const + (r_wti, r_usd, r_hh at o) | direct: r_{s+5} on const + regressors at s |
| Mean | ARIMA(p,0,q)+const | one-step | iterated 5 steps; forecast of r_{o+5} (not the 5-day sum) |
| Mean | Zero (primary benchmark) | 0 | 0 |
| Mean | Rolling mean (secondary) | mean of last W=1000 returns, flat | same value |
| Variance | GARCH(1,1)-t, constant mean, x100 returns | sigma2_{o+1} | iterated: daily variance for day o+5 |
| Variance | Rolling 21-day variance (primary) | sample variance (ddof=1) of last 21 returns, flat | same value |
| Variance | EWMA lambda=0.94 (secondary) | s2_o = 0.94*s2_{o-1} + 0.06*r_o^2, flat | same value |
| Diagnostic only | GJR-GARCH(1,1,1)-t | shown in diagnostics page, never in the race | |

**[FIXED HERE]** EWMA is started at index 0 with the variance of the first 21 returns, and runs over all
history up to o (history before the window is allowed because it is data dated <= o). Rolling-mean window
is W=1000 to match the models. Rolling-21 uses ddof=1.

ARIMA order: chosen once by BIC over p,q in 0..3 (16 candidates, constant included) on rows idx < T-820-5.
Never re-chosen; same (p,q) at every origin. Stored in the cache metadata.

## 3. Losses, ratios, tests

All in src/evaluation.py; nothing is computed anywhere else.

- Mean race per-observation losses: squared error e^2 and absolute error |e|, e = y - f.
  RMSE = sqrt(mean e^2), MAE = mean |e|.
- Variance race: squared variance error (s2 - y2)^2 and QLIKE_t = ln(s2) + y2/s2.
  Variance-RMSE = sqrt(mean((s2 - y2)^2)). QLIKE = mean of QLIKE_t.
- Loss ratio = model / benchmark. Above 1 means the model is WORSE; the UI and reproduce.py print
  "worse than benchmark" / "better than benchmark" in words.
- DM: d_t = L_model - L_bench (negative = model better). Long-run variance with Bartlett weights, lag h-1,
  divisor P: lrv = g0 + 2*sum_{k=1}^{h-1} (1 - k/h) g_k, g_k = (1/P) sum (d_t - dbar)(d_{t-k} - dbar).
  DM = dbar / sqrt(lrv / P). HLN: DM* = DM * sqrt((P + 1 - 2h + h(h-1)/P) / P). p-value two-sided from t(P-1).
- Pairs: OLS vs zero, ARIMA vs zero, OLS vs ARIMA (squared and absolute loss);
  GARCH vs rolling-21, GARCH vs EWMA (squared variance error and QLIKE).
- Ex-Fern sensitivity (pre-registered): same tables with target dates 2026-01-20 .. 2026-02-06 removed.
  **[FIXED HERE]** Removal is by target date; the DM then treats the remaining series as contiguous
  (the gap is mid-sample; effect on the h=5 HAC term is at most a few cross-products) and says so in a caption.
  P in the ex-Fern table is the number of remaining observations.
- Hit rate (h=1 only): share of target days where sign(forecast) = sign(r_hh). Models: OLS, ARIMA,
  rolling mean. **[FIXED HERE]** Days with r_hh = 0 are excluded from the denominator and counted
  (at h=1: 55 of the 820 targets, 48 of the last 680). Forecasts of exactly 0 make no call, so they are skipped
  too, not counted as misses (one case in the cache at h=1: a rolling-mean forecast). Also print the baseline
  "share of up days", taken over the same scored days as each model's hit rate, so 50% is not misread.
  The zero benchmark has no direction and is not scored.

### 3.1 Answer key (tests/test_dm.py, tests/test_qlike.py), written before src/evaluation.py
d = [0.5, -0.2, 0.3, 0.1, -0.4, 0.6, 0.2, -0.1, 0.4, 0.0] (P=10)
- h=1: DM = 1.4564, HLN factor = 0.948683, DM* = 1.3817, p = 0.2004.
- h=2: long-run variance = 0.04284, DM = 2.1390, DM* = 1.8150, p = 0.1029.
- QLIKE(y=2, s2=4) = 2.386294; (y=0, s2=4) = 1.386294; (y=3, s2=1.5) = 6.405465 (tolerance 1e-6).
  Here y is the return, so the proxy is y^2.
- Cross-check: statsmodels OLS of d on a constant with HAC (Bartlett, maxlags=h-1, no small-sample correction)
  gives the same t statistic as DM to 1e-8, for h=1,2,5 on a random d of length 200.
- No third-party dm_test code is copied.
These numbers were re-derived independently while writing this spec and match.

## 4. Cache

- `python -m src.engine --build-cache` fits every model once for P_max=820, h in {1,5}, W=1000: 824 distinct origins
  (indices T-825 .. T-2), each fitted once and used for both horizons. It prints progress every 100 origins.
  If the cache is already up to date it says so and fits nothing.
- Files, all committed to git: `cache/forecasts_h1.parquet`, `cache/forecasts_h5.parquet`, `cache/meta.json`.
  `cache/order.json` (the ARIMA order) is an input, written by `python -m src.diagnostics`. The build stops if its
  cutoff index or T does not match the data.
- Config hash = full SHA-256 (64 hex) over JSON of: W, P_MAX, horizons, EWMA lambda, rolling-variance days,
  TRIM (first row kept), FFILL_LIMIT, OLS regressor names, ARIMA order, GARCH description, `engine_version`, and the three raw-file SHA-256 values in
  data/manifest.json. It is stored in meta.json, not in the file names. Raise `ENGINE_VERSION` in src/engine.py
  whenever a code change alters the forecasts, because the hash does not see code.

Each parquet file is in wide format: one row per origin, 820 rows, ascending by date, 15 columns.

| Column | Meaning | Unit |
|---|---|---|
| origin_date, target_date | date of row o / date of row o+h | date |
| y | realised r_hh at the target | % |
| y2 | y squared, the variance proxy | %^2 |
| ols, arima, zero, rollmean | mean forecasts | % |
| garch, roll21, ewma | variance forecasts | %^2 |
| ols_status, arima_status, garch_status | fit status, see below | text |
| wti_gap_flag | 1 if the WTI return at the origin was undefined and OLS used 0 instead | 0/1 |

Statuses:
- `ok`: the fit worked (from the previous origin's parameters for ARIMA and GARCH, if there are any).
- `default_start`: the warm start failed and the library's default starting values worked.
- `carried_forward`: the fit failed, so the last successfully estimated parameters were held fixed and applied to the
  current window. ARIMA and GARCH only.

The build stops with an error, and saves nothing, if OLS fails, if a fit fails with no earlier parameters to carry,
or if any forecast is not finite. The cache therefore never contains a missing forecast.

- meta.json: config_hash, config (the hashed settings), carried_forward (distinct origins per model: ols, arima,
  garch), n_origins, T, first_date, last_date, built_at, build_minutes. The BIC table and selection cutoff are in
  cache/order.json.
- `load_cache()` returns `{1: DataFrame, 5: DataFrame, "meta": dict}`. It raises FileNotFoundError if a file is missing
  and ValueError if the config hash differs; both messages give the build command.
- `slice_eval(cache, P, drop_fern=False)` returns `{1: DataFrame, 5: DataFrame}` with the last P targets (1 to 820).
  `drop_fern=True` then removes the Fern target dates, leaving fewer than P rows.
- The app and reproduce.py use only these two functions. Moving a slider never re-estimates.

## 5. reproduce.py output (python reproduce.py [--P 680])

Prints, in this order, each as `label: value` or a fixed-width table, with a "Full sample" block and an
"Excluding Winter Storm Fern" block. The default is P=680; `--P 820` gives the longer window:

1. Data: first date, last date, T, number of imputed WTI lags, number of ffilled WTI and USD days, manifest check OK.
2. ARIMA order (p,q), selection cutoff date, BIC of the chosen model.
3. For each h in {1,5}, mean race: RMSE and MAE for OLS, ARIMA, zero, rolling mean;
   loss ratios OLS/zero and ARIMA/zero (RMSE, MAE) with the words better/worse than benchmark;
   DM*, p-value for OLS vs zero, ARIMA vs zero, OLS vs ARIMA (squared and absolute loss).
4. For each h, variance race: variance-RMSE and QLIKE for GARCH, rolling-21, EWMA;
   ratios GARCH/rolling-21 and GARCH/EWMA with words; DM*, p-value for both pairs (squared error and QLIKE).
5. Direction-of-change hit rate at h=1 for OLS, ARIMA, rolling mean: hit rate, number of scored days,
   number of zero-return days excluded, share of up days.
6. Counts: P used, number of GARCH/ARIMA/OLS fit failures.

Parity: every number in reproduce.py comes from the same `src.evaluation` functions on the same cache slice
that app.py uses. tests/test_parity.py checks equality to 1e-9.

## 6. Acceptance tests per file

| File | Done when |
|---|---|
| src/config.py | Constants only: W=1000, P_MAX=820, P_DEFAULT=680, P_MIN=250, HORIZONS=(1,5), LAMBDA=0.94, FERN dates, START, END, TRIM, FFILL_LIMIT=3. Paths are in src/data.py and src/engine.py. |
| src/data.py | Section 1.4 anchors pass; manifest mismatch raises; load() makes no network call; df has the 1.3 columns, no NaN after trim, flag rows exact. |
| src/diagnostics.py | Returns summary stats (mean, sd, skew, excess kurtosis), Ljung-Box on r and r^2, ARCH-LM, GJR-GARCH leverage estimate; excess kurtosis is compared with 0; no look-ahead concerns (full-sample, descriptive only, captioned as such). |
| src/models.py | Each model returns an h-step forecast from a training slice only; OLS recovers known coefficients on synthetic data; ARIMA order selection uses only rows < T-825; GARCH variance positive, in %^2; GARCH h=5 equals the analytic iteration; fit failure returns a flagged fallback, never raises. |
| src/evaluation.py | Section 3.1 answer key and statsmodels cross-check pass; ratios and wording function return "worse" for ratio > 1; hit-rate function handles zero returns as in section 3. |
| src/engine.py | Cache builds once; second call loads without fitting; `config_hash()` lives here, is stable across runs and changes when W, TRIM or FFILL_LIMIT changes; slicing P=680 returns 680 targets per model per h; test_no_lookahead: changing any row after origin o leaves forecasts at origins <= o unchanged (bit for bit). |
| reproduce.py | Runs end to end from cache in under 60 s, prints every item of section 5, exits 0; prints the build command if cache is missing. |
| src/plots.py | One Plotly template; every figure function takes a source caption; event annotations (Uri Feb 2021, WTI Apr 2020, Fern Jan-Feb 2026); no emojis, gradients. |
| app.py and pages | Pages load in under 3 s from cache; sliders and toggles never trigger a fit; every chart has a source caption; ratio above 1 states "worse than benchmark" in words; no metric computed outside src/evaluation.py. |
| tests/test_parity.py | reproduce numbers equal app-side numbers for default P and ex-Fern. |
| README.md | Install, build-cache, reproduce, test, lint, run, in both `cmd` and `python -m cmd` form. |

## 7. Out of scope
Anything needing a key or a paid service; any new library beyond requirements.txt (arch, statsmodels, scipy,
pandas, numpy, plotly, streamlit, pyarrow, pytest, ruff); any runtime model call.

## 8. Limitations
- DTWEXBGS is published with a lag, so forecasts are pseudo-real-time for the dollar regressor: the value dated t was not actually available at the close of t.
- Other one-day spot spikes inside the evaluation range (2024-01-12/16, rank 1-2, only inside windows of P >= 719 targets;
  2025-01-17/21, rank 5-6, inside windows of P >= 465 targets) are NOT excluded. Only the pre-registered Fern window is
  excluded in the sensitivity. QLIKE is the primary volatility loss because it is robust to such spikes; variance-RMSE is
  reported but is dominated by a few spike days.
