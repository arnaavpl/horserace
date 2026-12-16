# Henry Hub forecasting horserace (FIN41660)

This project asks whether standard econometric models forecast daily Henry Hub natural gas returns better than very
simple rules. There are two races, both scored out of sample. In the mean race, OLS and ARIMA try to beat a forecast of
zero. In the variance race, GARCH(1,1) with t errors tries to beat a rolling 21-day variance and an EWMA. Forecasts are
made 1 and 5 trading days ahead, and each is compared with its benchmark using loss ratios and Diebold-Mariano tests.
The data and the forecasts are saved in this repository, so the results can be reproduced in seconds, without an
internet connection, API key or paid service. Only the installation step needs the internet.

## Requirements

- Python 3.12 (developed on 3.12.10, 64-bit Windows)
- The packages in `requirements.txt`, installed below

## Install

Open a terminal in the project folder (the one containing `reproduce.py`).

**Windows (PowerShell)**

```
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell refuses to run the activation script, use Command Prompt and run `.venv\Scripts\activate.bat` instead.

**macOS**

```
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

If `python` already points to Python 3.12, `python -m venv .venv` also works for the first line. Once the environment
is active, `python` means the project's Python on both systems.

Some Windows machines block programs such as `pip.exe`. The `python -m` form does the same thing and avoids the problem:

```
python -m pip install -r requirements.txt
```

## Run

| Task | Command that works everywhere | Short form |
|---|---|---|
| Print all results | `python reproduce.py` | |
| Open the app | `python -m streamlit run app.py` | `streamlit run app.py` |
| Run the tests | `python -m pytest -q` | `pytest -q` |
| Check code style | `python -m ruff check .` | `ruff check .` |

Options for `reproduce.py`, which can be combined:

| Option | Effect |
|---|---|
| `--P 820` | Number of evaluation days, from 250 to 820. The default is 680. |
| `--h 1` | One forecast horizon only, 1 or 5 trading days. The default is both. |
| `--export` | Also saves every table as a CSV file in `out/`. |
| `--rebuild` | Fits the models again if the saved forecasts are missing or out of date. Otherwise it fits nothing. |

The saved forecasts are included, so no rebuild is needed. To fit everything from scratch, delete
`cache/forecasts_h1.parquet` and run `python reproduce.py --rebuild`. This took about 5 minutes on our machine.

## The app

![The Race card: headline, racetrack and scoreboard for each race](docs/img/hero-race-card.png)

The app has eight pages: Race card (the main results), Race replay, Data, Models, Mean race, Volatility race, Method and
Beat the model (a game). The sidebar sets the number of evaluation days, the horizon, the variance benchmark and whether
Winter Storm Fern is left out. The pages also work at phone width. Numbered flags on the charts mark major market events,
and the caption under each chart names them. Every page starts with a line stating the active settings.

| Page | What it shows |
|---|---|
| Race card | The answer: a headline, racetrack and scoreboard for the return race and the volatility race |
| Race replay | Press Play to watch the runners' total loss advantage build up day by day, then the final standings |
| Data | Prices, returns, summary statistics and how missing days were handled |
| Models | The model equations and the descriptive tests (stationarity, ARCH, autocorrelation, GJR-GARCH) |
| Mean race | OLS and ARIMA against the zero forecast: charts, full scoreboard, hit rates |
| Volatility race | GARCH against the 21-day variance and EWMA 0.94: charts and full scoreboard |
| Method | The timeline of dates, the Diebold-Mariano test and the design choices |
| Beat the model | A 10-round game: call the next day's direction and size, then compare with the models |

The app makes no outside request: the fonts are served from `static/fonts/` and Streamlit's usage statistics are
switched off in `.streamlit/config.toml`.

## What reproduce.py prints

1. Data check: file hashes, date range, number of trading days, imputed and forward-filled values.
2. The ARIMA order, its BIC, the date before which it was chosen, and the number of failed fits.
3. Then, for each horizon, first on the full sample and then without Winter Storm Fern:
   - mean race: RMSE and MAE for OLS, ARIMA, the zero forecast and the rolling mean;
   - variance race: variance-RMSE and QLIKE for GARCH, the 21-day variance and EWMA;
   - loss ratios, with "better than benchmark" or "worse than benchmark" in words;
   - Diebold-Mariano statistics and p-values, including OLS against ARIMA;
   - direction hit rates (1 day ahead only).

A loss ratio above 1 means the model did worse than its benchmark. A negative `dm_star` means the model did better.

## Data sources

All series come from FRED (Federal Reserve Bank of St. Louis). They were downloaded once, on 2026-12-15, for the range
2015-12-01 to 2026-11-30. `data/manifest.json` records the download date and a SHA-256 hash of each file. Every run
checks the hashes and stops if a file has changed.

| FRED series | Content | Unit |
|---|---|---|
| [DHHNGSP](https://fred.stlouisfed.org/series/DHHNGSP) | Henry Hub natural gas spot price | USD per million BTU |
| [DCOILWTICO](https://fred.stlouisfed.org/series/DCOILWTICO) | WTI crude oil spot price | USD per barrel |
| [DTWEXBGS](https://fred.stlouisfed.org/series/DTWEXBGS) | Nominal broad US dollar index | index |

- **Holidays.** The calendar is the set of days with a Henry Hub price. FRED leaves 99 days in the Henry Hub file blank,
  nearly all of them US market holidays and the days next to them. Those days are left out. From 2016-01-04, the first
  day used, 2,746 trading days remain.
- **Missing WTI and dollar prices.** On some Henry Hub trading days the other series has no price. The last known price
  is carried forward, for at most 3 trading days. This affects 21 days for WTI and 44 for the dollar index. Prices are
  filled before returns are calculated, and no Henry Hub day is dropped.
- **Negative oil price.** WTI closed at -36.98 on 2020-04-20, and a log return cannot be calculated from a negative price.
  The WTI returns for 2020-04-20 and 2020-04-21 are therefore treated as missing. Where a model needs them as an input,
  0 is used and the day is flagged.

## Design decisions

The full specification is in `docs/spec.md`. In brief:

- **Returns** are percent log returns, `100 * ln(P_t / P_{t-1})`. Variances are in percent squared.
- **No look-ahead.** A forecast made on day t uses only data dated t or earlier.
- **Rolling window.** Every model is fitted again each day on the latest 1,000 trading days.
- **ARIMA order.** Chosen once by BIC, with p and q up to 3, on data from before the evaluation period. The result is (2,1).
- **Benchmarks.** Zero return for the mean and rolling 21-day variance for the variance. The rolling mean and EWMA
  (decay 0.94) are secondary.
- **Variance target.** The squared daily return stands in for the true variance, which cannot be observed.
- **Diebold-Mariano test.** Newey-West variance with h-1 lags, the Harvey-Leybourne-Newbold small-sample correction and
  t-distribution p-values.
- **Winter Storm Fern.** All results are also shown without 2026-01-20 to 2026-02-06, a sensitivity check chosen in advance.
- **Saved forecasts.** Models are fitted once for 820 evaluation days. Choosing a shorter period only selects from them.
- **Known limitation.** The dollar index is published with a delay, so its value for day t was not available that day.

## Repository map

| File | Purpose |
|---|---|
| `reproduce.py` | Prints every results table, and can save them as CSV |
| `app.py` | Starts the Streamlit app |
| `src/views.py` | The pages of the app, except the game |
| `src/game.py` | Rules, scoring and leaderboard file of the "Beat the model" game |
| `src/game_page.py` | The "Beat the model" page |
| `src/ui.py` | Sidebar, table formatting, headlines and verdict sentences |
| `src/shell.py` | Page header, panels, captions and the friendly error state shared by every page |
| `src/config.py` | Constants: window length, horizons, dates |
| `src/data.py` | Checks the data files, aligns the calendar, calculates returns |
| `src/diagnostics.py` | Descriptive statistics, specification tests and the ARIMA order choice |
| `src/models.py` | The forecasting models and benchmarks |
| `src/engine.py` | Makes the rolling forecasts, then saves and loads them |
| `src/evaluation.py` | Every loss, ratio, hit rate and Diebold-Mariano test |
| `src/plots.py` | Chart functions for the app |
| `src/brand.py` | Masthead, asset symbols, racetrack and game scoreboard, drawn in code |
| `src/__init__.py` | Marks `src` as a Python package |
| `data/raw/DHHNGSP.csv` | Henry Hub prices as downloaded |
| `data/raw/DCOILWTICO.csv` | WTI prices as downloaded |
| `data/raw/DTWEXBGS.csv` | Dollar index as downloaded |
| `data/manifest.json` | Hash, row count, dates and download date of each data file |
| `cache/forecasts_h1.parquet` | Saved 1-day-ahead forecasts |
| `cache/forecasts_h5.parquet` | Saved 5-day-ahead forecasts |
| `cache/meta.json` | Settings behind the saved forecasts, used to detect when they are out of date |
| `cache/order.json` | The chosen ARIMA order and the full BIC table |
| `out/scoreboard_P680.csv` | Results at the default settings |
| `out/summary_stats.csv` | Summary statistics of the three return series |
| `out/leaderboard.csv` | Game scores; created by the first saved score and not in the repository |
| `docs/spec.md` | Full specification |
| `docs/plan.md` | Work plan |
| `docs/design.md` | Design guide for the app |
| `docs/events.csv` | Dates of major market events |
| `tests/test_alignment.py` | Data anchors, calendar and hash check |
| `tests/test_wti_gap.py` | Handling of the negative oil price |
| `tests/test_models.py` | Models and benchmarks |
| `tests/test_no_lookahead.py` | Changing later data does not change earlier forecasts |
| `tests/test_qlike.py` | Losses, ratios, hit rates and results tables |
| `tests/test_dm.py` | Diebold-Mariano test |
| `tests/test_plots.py` | Chart template, event markers, Race replay and font files |
| `tests/test_brand.py` | Masthead values, drawings, and readable colours |
| `tests/test_game.py` | The game: no later data, regimes, scoring and leaderboard |
| `tests/test_parity.py` | Saved forecasts, and `reproduce.py` against `src/evaluation.py` |
| `tests/test_app.py` | Every app page, its error messages, and the Race card against `reproduce.py` |
| `tests/test_ui_smoke.py` | The app and each of its eight pages open with no exception |
| `conftest.py` | Empty file that lets the short `pytest` command find the code |
| `requirements.txt` | Exact versions of the packages used directly |
| `.streamlit/config.toml` | App theme, fonts and privacy setting |
| `static/app.css` | Page, masthead, racetrack, scoreboard and table styles |
| `static/fonts/` | Geist and Geist Mono fonts, and their licence (`OFL.txt`) |
| `docs/ui-audit.md` | The UI audit, the fixes made and the before and after scores |
| `docs/img/` | Screenshot used in this README |
| `scripts/shoot.py` | Developer tool: screenshots every page and times the app (not used by the app) |
| `CLAUDE.md` | Project rules given to Claude Code |
| `AI_USE.md` | AI use statement |
| `AI_LOG.md` | Log of AI use |
| `CONTRIBUTIONS.md` | Who did what |

## Tests

Run `python -m pytest -q`. The suite takes one to four minutes, depending on the machine, and needs no internet
connection. It checks that:

- the data match known prices and the saved hashes;
- no forecast uses later data;
- the Diebold-Mariano test matches a worked answer key and, separately, statsmodels;
- `reproduce.py` shows exactly the numbers that `src/evaluation.py` calculates.

## Acknowledgements and AI use

Data are from FRED. The fonts are Geist and Geist Mono, copyright The Geist Project Authors, under the SIL Open
Font License (`static/fonts/OFL.txt`), and are served from this repository. The
symbols and drawings were made for this project. The models use the open-source packages statsmodels and arch.
Claude Code and Gemini were used in this project; see `AI_USE.md`.
No third-party code was copied. The Diebold-Mariano test is our own implementation.
