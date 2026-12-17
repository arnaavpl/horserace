# Henry Hub Horserace

Can a model beat doing nothing? Out-of-sample forecasting of Henry Hub natural gas returns and volatility.

![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB)
![Streamlit](https://img.shields.io/badge/app-Streamlit-FF4B4B)
![Tests: 246 passing](https://img.shields.io/badge/tests-246%20passing-2EA44F)
![Data: FRED snapshot to 30 Nov 2026](https://img.shields.io/badge/data-FRED%20snapshot%20to%2030%20Nov%202026-4B5563)
![Runs offline](https://img.shields.io/badge/runs-offline-4B5563)

![Race card page: the verdict, racetrack and scoreboard for each race](docs/img/hero-race-card.png)

| Race replay | Mean race |
|---|---|
| ![Race replay page: each forecast's lead over the benchmark, day by day](docs/img/race-replay.png) | ![Mean race page: OLS and ARIMA against the zero forecast](docs/img/mean-race.png) |
| **Volatility race** | **Beat the model** |
| ![Volatility race page: GARCH against the variance benchmarks](docs/img/volatility-race.png) | ![Beat the model page: a ten-round forecasting game](docs/img/beat-the-model.png) |

## Results at a glance

680 evaluation days (2024-03-11 to 2026-11-30), one day ahead. A ratio above 1 means the model did worse than the benchmark.

| Race | Model | Benchmark | Loss | Ratio | p-value | Verdict |
|---|---|---|---|---:|---:|---|
| 1: return | OLS | Zero forecast | RMSE | 1.0302 | 0.1907 | worse, not significant |
| 1: return | OLS | Zero forecast | MAE | 1.0245 | 0.0344 | significantly worse |
| 1: return | ARIMA(2,0,1) | Zero forecast | RMSE | 1.0270 | 0.4816 | worse, not significant |
| 1: return | ARIMA(2,0,1) | Zero forecast | MAE | 1.0473 | 0.0032 | significantly worse |
| 2: volatility | GARCH(1,1)-t | 21-day variance | QLIKE | 0.9782 | 0.2316 | better, not significant |
| 2: volatility | GARCH(1,1)-t | EWMA 0.94 | QLIKE | 0.9879 | 0.6668 | better, not significant |

- **Race 1: the zero forecast wins.** Both models are significantly worse on MAE; the RMSE gaps are not significant.
- **Race 2: no significant winner.** GARCH has the lower average QLIKE, but the gap could be chance.

P-values are two-sided Diebold-Mariano tests; the RMSE rows test squared errors. Full tables, including five days ahead:
[mean race](out/tables/T06_mean_race.csv), [volatility race](out/tables/T07_variance_race.csv).

## Quick start

You need Python 3.12. Only the installation step needs the internet. Run these in the project folder.

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q
python reproduce.py
python -m streamlit run app.py
```

If PowerShell blocks the activation script, use Command Prompt and run `.venv\Scripts\activate.bat` instead.

**macOS**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python reproduce.py
python -m streamlit run app.py
```

- The short forms `pip`, `pytest -q` and `streamlit run app.py` also work, unless the machine blocks `.exe` launchers.
- The test suite takes a few minutes. `reproduce.py` prints every result from the saved forecasts and fits nothing.
- `reproduce.py` options: `--P 820` (250 to 820 evaluation days), `--h 1` (one horizon, 1 or 5), `--export` (save CSVs).
- To refit every model, delete `cache/forecasts_h1.parquet` and run `python reproduce.py --rebuild` (about 5 minutes).

## How it works

```mermaid
flowchart TD
    A["FRED snapshot<br/>data/raw/*.csv"] --> B["SHA-256 check<br/>data/manifest.json"]
    B --> C["src/data.py<br/>calendar, returns, lags"]
    C --> D["Rolling engine: src/engine.py<br/>824 origins, 1,000-day window"]
    D --> E["Saved forecasts<br/>cache/*.parquet"]
    E --> F["src/evaluation.py<br/>losses, ratios, DM tests"]
    F --> G["app.py<br/>Streamlit app"]
    F --> H["reproduce.py<br/>printed tables"]
```

## Method in brief

- **Calendar:** Henry Hub trading days; missing WTI and dollar prices are carried forward at most 3 days before returns are computed.
- **Negative oil price:** WTI returns for 20 and 21 April 2020 are undefined, so the lagged input is set to 0 and flagged.
- **Models:** OLS on lagged gas, oil and dollar returns; ARIMA with its order chosen once by BIC on earlier data; GARCH(1,1) with Student-t errors.
- **Benchmarks:** zero return (primary) and rolling mean; 21-day variance (primary) and EWMA 0.94.
- **Losses:** RMSE and MAE for returns; QLIKE and variance-RMSE for volatility, with the squared return as the proxy.
- **Diebold-Mariano test:** Newey-West variance with h-1 lags, the Harvey-Leybourne-Newbold correction and t(P-1) p-values.
- **No look-ahead:** tests change later data and check that earlier forecasts stay the same.
- **Winter Storm Fern:** every result is also reported without 20 January to 6 February 2026, a check chosen in advance.
- **Known limitation:** the dollar index is published with a delay, so its value for day t was not available on that day.

The full specification is in [docs/spec.md](docs/spec.md).

## Repository map

```text
horserace/
├── app.py          Streamlit app (eight pages)
├── reproduce.py    prints every results table
├── .streamlit/     app theme and privacy settings
├── cache/          saved forecasts and the settings behind them
├── data/           pinned FRED files and their SHA-256 manifest
├── docs/           specification, plan, design guide, screenshots
├── out/            exported tables, figures and slides
├── report/         the written report and its sources
├── scripts/        developer tools (screenshots, document conversion)
├── src/            data, models, engine, evaluation and app code
├── static/         stylesheet and fonts
└── tests/          246 automated tests
```

## Report and statements

- [Report (PDF)](report/Report.pdf)
- [AI use statement](AI_USE.md)
- [Contributions evidence from the git history](docs/contributions_evidence.txt)

## Team

- Aditya Lokwani
- Arnaav Ponetti Lokesh
- David Sebastian Ferandes
- Muniraja Meenatchi Sundaram

Built for FIN41660 Financial Econometrics, UCD, December 2026.

## Data sources and licences

All series come from FRED (Federal Reserve Bank of St. Louis), downloaded once on 2026-12-15 for 2015-12-01 to 2026-11-30.

| Series | Content | Unit |
|---|---|---|
| [DHHNGSP](https://fred.stlouisfed.org/series/DHHNGSP) | Henry Hub natural gas spot price | USD per million BTU |
| [DCOILWTICO](https://fred.stlouisfed.org/series/DCOILWTICO) | WTI crude oil spot price | USD per barrel |
| [DTWEXBGS](https://fred.stlouisfed.org/series/DTWEXBGS) | Nominal broad US dollar index | index |

The Geist and Geist Mono fonts are used under the [SIL Open Font License](static/fonts/OFL.txt).
