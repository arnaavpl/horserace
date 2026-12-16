# Report pack

Regenerate with `python -m src.export` (figures, tables, numbers, slides) and `python scripts/shoot.py --label report` (app screenshots). Settings: P = 680, h = 1 unless the caption says otherwise.

## Figures (out/figures/, PNG at 2x, print theme)

- `F01_hh_price_events.png`: Henry Hub spot price (USD/MMBtu, log scale), 2016-2026, with numbered market events.
- `F02_returns.png`: Daily percent log returns of Henry Hub, WTI oil and the US dollar index (scales differ by panel).
- `F03_acf.png`: Autocorrelation of Henry Hub returns (left) and squared returns (right), lags 1-20, with 95% bands.
- `F04_design_timeline.png`: Out-of-sample design: ARIMA order chosen on data to 2023-08-09, then a rolling 1,000-day window; evaluation window of 820 targets, 680 by default.
- `F05_forecast_vs_realised.png`: Return forecasts against realised returns, last 120 evaluation days, 1 day ahead.
- `F06_cum_squared_gap_h1.png`: Cumulative squared-error differential, 1 day ahead. A rising line means the first model is behind the second.
- `F07_cum_absolute_gap_h1.png`: Cumulative absolute-error differential, 1 day ahead, same pairs as F06.
- `F08_variance_forecasts.png`: Variance forecasts (GARCH, 21-day, EWMA 0.94) against squared returns, 1 day ahead, log scale.
- `F09_cum_qlike_gap_h1.png`: Cumulative QLIKE differential of GARCH against both benchmarks, 1 day ahead; shaded: Winter Storm Fern window.
- `F10a_cum_squared_gap_h5.png`: As F06 for the 5-day horizon.
- `F10b_cum_qlike_gap_h5.png`: As F09 for the 5-day horizon.
- `F11_pipeline.png`: Data and evaluation pipeline from the pinned FRED snapshot to the app and reproduce.py.

## Tables (out/tables/, each as .csv and .tex booktabs; all_tables.md has them together)

- `T01_data_sources`: Data sources: three daily FRED series, downloaded once on 15 Dec 2026 and pinned by SHA-256.
- `T02_summary_statistics`: Summary statistics of daily percent log returns. Excess kurtosis is 0 for a normal distribution.
- `T03_diagnostics`: ADF, Ljung-Box and ARCH-LM tests on the full sample (descriptive, not used to select models).
- `T04_arima_bic_grid`: BIC of ARIMA(p,0,q) on data before the first forecast origin; the chosen order is marked *.
- `T05_garch_estimates`: GARCH(1,1)-t and GJR-GARCH(1,1)-t estimates on the order-selection window.
- `T06_mean_race`: Mean race: OLS and ARIMA against the zero forecast, 1 and 5 days ahead, P = 680.
- `T07_variance_race`: Variance race: GARCH against the 21-day variance and EWMA 0.94, 1 and 5 days ahead, P = 680.
- `T08_ex_fern`: Sensitivity: both races without 2026-01-20 to 2026-02-06 (Winter Storm Fern), P = 680 before exclusion.
- `T09_hit_rates`: Direction hit rates against always guessing up, 1 day ahead, P = 680.
- `T10_data_handling`: Data handling and estimation counts.
- `T11_estimation_diagnostics`: Estimation output and residual diagnostics on the order-selection window (1,921 observations).

## Other files

- `out/report_numbers.md`: every number the report could quote, with its source.
- `out/figures/app/*.png`: screenshots of the eight app pages at 1440 px.
- `out/slides/slide1_race1.png`, `out/slides/slide2_race2.png`: 1920x1080 video slides, dark theme.
