# Can a Model Beat Doing Nothing? A Forecasting Horserace for Henry Hub Natural Gas

FIN41660 Financial Econometrics, group project. Draft 1, 16 December 2026. Deadline Fri 18 Dec 2026, 23:30.

> **How to use this draft.** Every number comes from `out/report_numbers.md` or from a table in `out/tables/` and names its
> table (T01 to T10). Figures are `out/figures/F01` to `F11`; app screenshots are `out/figures/app/App01` to `App08`.
> **[TEAM: rewrite]** marks an interpretive sentence that you must put in your own words. **[CHECK]** marks anything
> uncertain. Delete this box and the size table below before submitting. Formulas are LaTeX (`$$ ... $$`); in Word use
> Insert, Equation, or paste them into a LaTeX-aware converter.

**Size of this draft (delete before submitting)**

| Section | Words (prose only) | Equations | Figures and screenshots | Tables | Estimated pages |
|---|---:|---:|---:|---:|---:|
| 1 Executive summary | 374 | 0 | 0 | 0 | 0.7 |
| 2 Data | 675 | 1 | 4 | 3 | 3.6 |
| 3 Models | 495 | 10 | 0 | 0 | 1.4 |
| 4 Forecasting design | 556 | 0 | 2 | 3 | 2.5 |
| 5 Results | 962 | 0 | 7 | 4 | 5.4 |
| 6 The application | 320 | 0 | 8 | 0 | 3.3 |
| 7 Limitations and conclusion | 322 | 0 | 0 | 0 | 0.6 |
| References | 387 | 0 | 0 | 0 | 0.7 |
| Appendix A: Contribution statement | 55 | 0 | 0 | 1 | 0.4 |
| Appendix B: AI-use statement | 763 | 0 | 0 | 0 | 1.5 |
| **Total** | **4909** | | | | **20.2** |

*Estimates: A4, 11 pt, single spacing, about 520 words per page, plus 0.045 page per equation, 0.33 page per figure (0.6 for F02) and 0.12 page plus 0.03 per row for each table. Word counts exclude tables, equations and image lines. Check in Word: the Appendices may or may not count towards the 20-page limit [CHECK the brief].*


---

## 1 Executive summary

We ask a plain question: can a forecasting model beat a forecast of doing nothing? We use daily Henry Hub natural gas
spot prices from FRED, together with WTI crude oil and a broad US dollar index, from 4 January 2016 to 30 November 2026
(2,746 trading days, T10). All forecasts are made out of sample on the last 680 trading days (11 March 2024 to
30 November 2026), one day ahead, and again five days ahead. There are two races. In Race 1 OLS and ARIMA forecast the
daily percent return against a zero forecast. In Race 2 a GARCH(1,1) model with Student-t errors forecasts the
variance against the variance of the last 21 days and against an EWMA with decay 0.94. Every model is re-fitted every day
on a rolling window of 1,000 days, and every forecast uses only data dated on or before its forecast origin.

**Race 1: the zero forecast wins.** At one day ahead the zero forecast has an RMSE of 10.7181%, against 11.0413% for OLS
(ratio 1.0302, p = 0.1907) and 11.0075% for ARIMA (ratio 1.0270, p = 0.4816); a ratio above 1 means the model is worse
(T06). On MAE both models are significantly worse than doing nothing: OLS 1.0245 (p = 0.0344) and ARIMA 1.0473
(p = 0.0032) (T06). Neither model is significantly better on any measure.

**Race 2: nobody significantly wins.** GARCH has a lower QLIKE than both benchmarks at one day ahead, 5.1004 against
5.2141 for the 21-day variance (ratio 0.9782, p = 0.2316) and 5.1629 for EWMA (ratio 0.9879, p = 0.6668), but no
difference in Race 2 has a p-value below 0.05 at either horizon (T07). On variance-RMSE GARCH is even slightly worse than
EWMA (ratio 1.0050, p = 0.9408, T07). We therefore do not claim that GARCH wins. **[TEAM: rewrite]**

Results are similar at five days ahead (T06, T07) and without Winter Storm Fern (T08). The cumulative loss charts show
that a few extreme days dominate the sample, especially Winter Storm Fern in January 2026 (F06, F09). All results can
be reproduced with `python reproduce.py`, and a Streamlit application (Section 6) lets a reader change the settings
without re-fitting any model.

## 2 Data

### 2.1 Sources and calendar

We use three daily series from FRED, downloaded once on 15 December 2026 and pinned by SHA-256 hashes in
`data/manifest.json` (T01): the Henry Hub natural gas spot price (DHHNGSP, USD per MMBtu), the WTI crude oil spot price
(DCOILWTICO, USD per barrel) and the broad trade-weighted US dollar index (DTWEXBGS). The application never calls FRED.
The calendar is the set of Henry Hub trading days. WTI and dollar-index price levels are reindexed to that calendar and
carried forward for at most three days; only then do we compute log returns, and only then do we lag the regressors.
We never inner-join the series, because that would delete valid Henry Hub days, and we never drop a row before
differencing.

**Table T01. Data sources: three daily FRED series, downloaded once on 15 Dec 2026 and pinned by SHA-256.**

| Series | FRED ID | Unit | Range | Rows | Downloaded | Role |
|---|---|---|---|---|---|---|
| Henry Hub natural gas spot price | DHHNGSP | USD per MMBtu | 2015-12-01 to 2026-11-30 | 2869 | 15 Dec 2026 | dependent variable |
| WTI crude oil spot price | DCOILWTICO | USD per barrel | 2015-12-01 to 2026-11-30 | 2870 | 15 Dec 2026 | regressor |
| Broad trade-weighted US dollar index | DTWEXBGS | index (Jan 2006 = 100) | 2015-12-01 to 2026-11-30 | 2870 | 15 Dec 2026 | regressor |

After trimming to start on 2016-01-04 the sample has 2,746 trading days (T10). FRED gives no Henry Hub price on 99 days,
which are dropped. WTI has 21 and the dollar index 44 days carried forward, and 2 lagged WTI regressors are imputed as
zero and flagged (T10). The WTI price was negative on 20 April 2020 (the events table in `out/report_numbers.md`,
section 11, records USD -36.98 per barrel), so no log return exists for 20 and 21 April 2020; we set those two returns
to missing and, in the OLS estimation, replace the missing value by 0. Dropping the negative price before differencing
would create a false return, so we keep the row. Returns are percent log returns:

$$ r_t = 100 \,\ln\!\left(\frac{P_t}{P_{t-1}}\right) $$

so a daily fall can exceed 100% (F02). All variances are in %².

**Table T10. Data handling and estimation counts.**

| Item | Value | Source |
|---|---|---|
| Trading days in the final sample (T) | 2746 | src.data.load |
| Henry Hub days with no FRED price (blank, dropped) | 99 | src.data.no_price_days |
| WTI days carried forward (ffill, limit 3) | 21 | src.data.load attrs |
| Dollar index days carried forward (ffill, limit 3) | 44 | src.data.load attrs |
| WTI lagged regressors imputed as 0 (flagged) | 2 | src.data.load |
| Forecast origins fitted | 824 | cache/meta.json |
| Failed fits (carried forward) over all origins | 0 | cache/meta.json |
| Non-ok model statuses in the saved forecasts | 0 | cache/forecasts_h*.parquet |
| Rolling window (days) | 1000 | src.config |
| Maximum evaluation targets per horizon | 820 | src.config |

### 2.2 The three series

Figure F01 shows the Henry Hub price on a log scale with seven numbered market events: the negative WTI price (1), Winter
Storm Uri (2), the European energy crisis peak (3), Winter Storm Elliott (4), the January 2024 (5) and January 2025 (6)
cold snaps and Winter Storm Fern (7). Prices on the event dates are listed in `out/report_numbers.md`, section 11; for
example the price was USD 23.86 on 17 February 2021 (Uri) and USD 30.72 on 23 January 2026 (Fern).

![F01. Henry Hub spot price (USD/MMBtu, log scale), 2016-2026, with numbered market events.](../out/figures/F01_hh_price_events.png)

Figure F02 shows the daily returns of the three series. Henry Hub returns are far larger and more erratic than the other
two, and their extreme days coincide with the event flags.

![F02. Daily percent log returns of Henry Hub, WTI oil and the US dollar index (scales differ by panel).](../out/figures/F02_returns.png)

**Table T02. Summary statistics of daily percent log returns. Excess kurtosis is 0 for a normal distribution.**

| Series | Days | Mean (%) | Std. dev. (%) | Skewness | Excess kurtosis | Min (%) | Max (%) | Jarque-Bera p |
|---|---|---|---|---|---|---|---|---|
| Henry Hub | 2746 | 0.0112 | 8.7835 | 1.0044 | 85.4353 | -140.1562 | 143.2814 | 0.0000 |
| WTI oil | 2744 | 0.0555 | 3.1474 | 0.8895 | 32.7172 | -28.1382 | 42.5832 | 0.0000 |
| US dollar index | 2746 | 0.0034 | 0.3162 | 0.0143 | 3.1944 | -2.0885 | 1.8747 | 0.0000 |

Henry Hub returns have a standard deviation of 8.7835% a day and an excess kurtosis of 85.4353 (T02). Excess kurtosis is
measured against a normal distribution, for which it is 0, so all three series have fat tails; the Jarque-Bera test
rejects normality for all three (p below 0.0001, shown as 0.0000 in T02). **[TEAM: rewrite]**

### 2.3 Diagnostics

Full-sample diagnostics (T03) are descriptive and are not used to select models. The augmented Dickey-Fuller test
rejects a unit root in all three return series (statistic -16.0707 for Henry Hub, -9.9843 for WTI and -14.4083 for the
dollar index, all p below 0.0001), so returns need no differencing. The Ljung-Box test finds autocorrelation in Henry Hub
returns (statistic 69.6927 at 10 lags) and much stronger autocorrelation in squared returns (615.7016 at 10 lags), and
the ARCH-LM test rejects constant variance for all three series (Henry Hub statistic 639.0978 at 10 lags). Figure F03
shows the same pattern: autocorrelations of squared returns are large at the first lags while those of returns are
small. [CHECK: describe the F03 bars once you have looked at the figure.] The Ljung-Box test assumes constant variance,
so it overstates the evidence for autocorrelation in the returns themselves. Volatility clustering is the reason to
use a GARCH model in Race 2. **[TEAM: rewrite]**

![F03. Autocorrelation of Henry Hub returns (left) and squared returns (right), lags 1-20, with 95% bands.](../out/figures/F03_acf.png)

The full diagnostic table is T03 in `out/tables/all_tables.md`. [TEAM: paste T03 here, or move it to an appendix, to
keep within the page limit.]

## 3 Models

All models forecast the percent return $r_{t+h}$ or its variance $\sigma^2_{t+h}$ at forecast origin $t$, for horizons
$h = 1$ and $h = 5$ trading days. The estimation window is the last $W = 1000$ trading days ending at the origin.

### 3.1 Race 1: mean forecasts

**OLS (direct h-step regression).** For each horizon we regress the future return on the current oil, dollar and own
returns (the regressors are lagged relative to the target):

$$ r_{s+h} = \beta_0 + \beta_1 \, r^{\mathrm{WTI}}_{s} + \beta_2 \, r^{\mathrm{USD}}_{s} + \beta_3 \, r_{s} + \varepsilon_{s+h}, \qquad s + h \le t, $$

by least squares on the window, and forecast $\hat r_{t+h} = \hat\beta_0 + \hat\beta_1 r^{\mathrm{WTI}}_{t} +
\hat\beta_2 r^{\mathrm{USD}}_{t} + \hat\beta_3 r_{t}$. A separate regression is fitted for each horizon, and the last $h$
pairs are dropped because their targets lie after the origin. A missing WTI return (April 2020) is set to 0.

**ARIMA(2,0,1) with a constant.** The order $(p, q) = (2, 1)$ is chosen once by BIC (Section 4.3):

$$ r_t - \mu = \phi_1 (r_{t-1} - \mu) + \phi_2 (r_{t-2} - \mu) + \varepsilon_t + \theta_1 \varepsilon_{t-1}. $$

The $h$-step forecast is iterated: it is the forecast of the return on day $t + h$, not the sum over $h$ days.

**Benchmarks.** The primary benchmark is the zero forecast, $\hat r_{t+h} = 0$. The secondary benchmark is the rolling
mean of the last 1,000 returns, held flat.

### 3.2 Race 2: variance forecasts

**GARCH(1,1) with Student-t errors**, constant mean, fitted on percent returns:

$$ r_t = \mu + \varepsilon_t, \qquad \varepsilon_t = \sigma_t z_t, \qquad z_t \sim t_\nu, $$

$$ \sigma^2_t = \omega + \alpha \, \varepsilon^2_{t-1} + \beta \, \sigma^2_{t-1}. $$

The forecast is the model's variance for day $t + h$ (iterated), not the sum over $h$ days. [CHECK: confirm that the
`arch` package scales $z_t$ to unit variance (standardised Student-t) before stating it.]

**Benchmarks.** The primary benchmark is the sample variance of the last 21 returns,

$$ \hat\sigma^2_{t+h} = \frac{1}{20} \sum_{i=0}^{20} \left( r_{t-i} - \bar r_{21} \right)^2 , $$

held flat over the horizon. The secondary benchmark is the EWMA (RiskMetrics) variance with decay 0.94,

$$ \hat\sigma^2_{t} = 0.94 \, \hat\sigma^2_{t-1} + 0.06 \, r_t^2, $$

started at the first observation from the variance of the first 21 returns and run over all history up to the origin.

### 3.3 Loss functions

For $P$ evaluation days with realised returns $y_t$ (in %) and forecasts $f_t$ (in %) or $\hat\sigma^2_t$ (in %²):

$$ \mathrm{RMSE} = \sqrt{\frac{1}{P}\sum_{t=1}^{P} (y_t - f_t)^2}, \qquad
\mathrm{MAE} = \frac{1}{P}\sum_{t=1}^{P} |y_t - f_t|, $$

$$ \text{variance-RMSE} = \sqrt{\frac{1}{P}\sum_{t=1}^{P} \left(\hat\sigma^2_t - y_t^2\right)^2}, \qquad
\mathrm{QLIKE} = \frac{1}{P}\sum_{t=1}^{P} \left[ \ln \hat\sigma^2_t + \frac{y_t^2}{\hat\sigma^2_t} \right]. $$

The squared return $y_t^2$ stands in for the unobservable true variance. QLIKE has no unit, and only differences
between forecasts matter. QLIKE is our main variance measure because it is less dominated by a few extreme days than
variance-RMSE. [CHECK: cite Patton (2011) for this; it is in the reference list.] The **loss ratio** is the model's
loss divided by the benchmark's loss; a ratio above 1 means the model is worse.

### 3.4 The Diebold-Mariano test

To test whether a difference in loss is significant we use the Diebold-Mariano test on the daily loss differential
$d_t = L^{\mathrm{model}}_t - L^{\mathrm{benchmark}}_t$, where $L_t$ is the squared error (for RMSE), the absolute error
(MAE), the squared variance error (variance-RMSE) or the daily QLIKE. A negative $d_t$ means the model did better. With
$\bar d$ the mean of $d_t$,

$$ DM = \frac{\bar d}{\sqrt{\hat V / P}}, \qquad
\hat V = \hat\gamma_0 + 2 \sum_{k=1}^{h-1} \left(1 - \frac{k}{h}\right) \hat\gamma_k, \qquad
\hat\gamma_k = \frac{1}{P} \sum_{t=k+1}^{P} (d_t - \bar d)(d_{t-k} - \bar d). $$

The sum uses Bartlett weights and $h - 1$ lags, because forecasts $h$ days ahead overlap; at $h = 1$ it is empty. We apply
the small-sample correction of Harvey, Leybourne and Newbold,

$$ DM^{*} = DM \sqrt{\frac{P + 1 - 2h + h(h-1)/P}{P}}, \qquad p = 2 \Pr\!\left( t_{P-1} > |DM^{*}| \right). $$

Negative $DM^{*}$ means the model has the smaller average loss. All p-values are two-sided. We say a model or benchmark
"wins" a comparison only if $p < 0.05$.

## 4 Forecasting design

### 4.1 Timeline and pipeline

Figure F11 shows the pipeline from the pinned FRED snapshot to the results: each file is checked against its SHA-256 hash,
`src/data.py` builds the calendar, returns and lags, the rolling engine fits every model at every origin, and the
forecasts are saved once. `src/evaluation.py` computes every loss, ratio and test, and both the application and
`reproduce.py` only display what it returns.

![F11. Data and evaluation pipeline from the pinned FRED snapshot to the app and reproduce.py.](../out/figures/F11_pipeline.png)

Figure F04 shows the timeline of dates. The ARIMA order is chosen on data up to 9 August 2023 (the last row used; the
first forecast origin is 10 August 2023, `out/report_numbers.md` section 4). From then on a window of 1,000 days rolls
forward one day at a time. The evaluation window is the last $P$ targets, with $P$ = 680 by default and 820 at most.

![F04. Out-of-sample design: ARIMA order chosen on data to 2023-08-09, then a rolling 1,000-day window; evaluation window of 820 targets, 680 by default.](../out/figures/F04_design_timeline.png)

### 4.2 No look-ahead

A forecast made at origin $t$ uses only data dated on or before $t$. The regressors are lagged by one day, the window
ends at the origin, and training pairs whose target lies after the origin are dropped. A test changes later data and
checks that earlier forecasts do not move. We fitted 824 forecast origins and none of the fits failed (T10). Each model
is re-fitted at every origin, with the previous parameters as starting values.

### 4.3 ARIMA order

The order is selected once, by BIC over $p, q \in \{0, \dots, 3\}$ with a constant, using only data before the first
forecast origin (1,921 observations, T05). ARIMA(2,0,1) has the lowest BIC, 12760.0242 (T04). The runner-up, ARIMA(1,0,2),
has 12762.3184. The same order is used at every origin. **[TEAM: rewrite]**

**Table T04. BIC of ARIMA(p,0,q) on data before the first forecast origin; the chosen order is marked \*.**

| p (AR order) | q = 0 | q = 1 | q = 2 | q = 3 |
|---|---|---|---|---|
| 0 | 12808.1417 | 12807.3550 | 12803.0307 | 12789.0087 |
| 1 | 12808.6462 | 12811.3249 | 12762.3184 | 12767.9652 |
| 2 | 12802.3740 | 12760.0242\* | 12765.1565 | 12772.6296 |
| 3 | 12798.6444 | 12766.4128 | 12774.9630 | 12779.7484 |

### 4.4 GARCH and the asymmetry check

Table T05 gives the GARCH(1,1)-t estimates on the same pre-evaluation window, together with a GJR-GARCH(1,1)-t model
that adds an asymmetry term $\gamma$. The GJR model is a diagnostic only and is never in the race. The asymmetry term is
small and not significant ($\gamma$ = 0.0078, p = 0.8980), so there is no evidence that price falls raise volatility more
than price rises, and the race uses the symmetric model. In the GARCH model $\alpha + \beta$ is 1.0000 to four decimals
(its unrounded value is exactly 1), so volatility shocks fade extremely slowly and the half-life of a shock is
undefined (T05). **[TEAM: rewrite]**

**Table T05. GARCH(1,1)-t and GJR-GARCH(1,1)-t estimates on the order-selection window.**

| Parameter | GARCH estimate | GARCH p-value | GJR estimate | GJR p-value |
|---|---|---|---|---|
| μ (mean, %) | 0.0199 | 0.7676 | 0.0181 | 0.7922 |
| ω | 1.4163 | 0.0016 | 1.4208 | 0.0017 |
| α | 0.2639 | 0.0000 | 0.2605 | 0.0000 |
| γ (asymmetry) | – | – | 0.0078 | 0.8980 |
| β | 0.7361 | 0.0000 | 0.7356 | 0.0000 |
| ν (t d.f.) | 3.5043 | 0.0000 | 3.5034 | 0.0000 |
| α + β | 1.0000 | – | 0.9961 | – |
| Persistence (α + β, plus γ/2 for GJR) | 1.0000 | – | 1.0000 | – |
| Half-life of a shock (days) | undefined (persistence ≥ 1) | – | undefined (persistence ≥ 1) | – |
| Observations | 1921 | – | 1921 | – |
| Log-likelihood | -5487.0594 | – | -5487.0506 | – |

The estimated degrees of freedom are 3.5043 (T05), which confirms heavy tails. [CHECK: for the GJR model, α + β alone
is 0.9961, but the persistence that includes the asymmetry term is 1.0000 (T05); we report the half-life as undefined.]

### 4.5 Evaluation windows and the Winter Storm Fern sensitivity

The main results use the last 680 targets for each horizon (11 March 2024 to 30 November 2026 at one day). Before looking
at any result we fixed one sensitivity check: all results are also reported without the target dates 20 January to
6 February 2026 (Winter Storm Fern), which leaves 666 of the 680 days (T08). The Diebold-Mariano test then treats the
remaining days as if they were consecutive, which is an approximation. The application also lets the reader change $P$
from 250 to 820 days without re-fitting anything.

## 5 Results

### 5.1 Race 1: returns

Figure F05 shows the return forecasts against realised returns on the last 120 evaluation days. The OLS and ARIMA
forecasts are tiny next to the realised returns, as expected when daily returns are close to unpredictable.
**[TEAM: rewrite]**

![F05. Return forecasts against realised returns, last 120 evaluation days, 1 day ahead.](../out/figures/F05_forecast_vs_realised.png)

**Table T06. Mean race: OLS and ARIMA against the zero forecast, 1 and 5 days ahead, P = 680.**

| h | Days | Model | Benchmark | Loss | Model loss | Benchmark loss | Ratio | Reading | DM* | p-value | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 680 | OLS | Zero forecast | RMSE (%) | 11.0413 | 10.7181 | 1.0302 | worse than benchmark | 1.3099 | 0.1907 | not significant |
| 1 | 680 | OLS | Zero forecast | MAE (%) | 5.5929 | 5.4592 | 1.0245 | worse than benchmark | 2.1197 | 0.0344 | significantly worse |
| 1 | 680 | ARIMA | Zero forecast | RMSE (%) | 11.0075 | 10.7181 | 1.0270 | worse than benchmark | 0.7042 | 0.4816 | not significant |
| 1 | 680 | ARIMA | Zero forecast | MAE (%) | 5.7173 | 5.4592 | 1.0473 | worse than benchmark | 2.9579 | 0.0032 | significantly worse |
| 1 | 680 | OLS | ARIMA | RMSE (%) | 11.0413 | 11.0075 | 1.0031 | worse than benchmark | 0.1556 | 0.8764 | not significant |
| 1 | 680 | OLS | ARIMA | MAE (%) | 5.5929 | 5.7173 | 0.9782 | better than benchmark | -1.8055 | 0.0714 | not significant |
| 5 | 680 | OLS | Zero forecast | RMSE (%) | 10.7902 | 10.7181 | 1.0067 | worse than benchmark | 2.1831 | 0.0294 | significantly worse |
| 5 | 680 | OLS | Zero forecast | MAE (%) | 5.5012 | 5.4592 | 1.0077 | worse than benchmark | 1.6995 | 0.0897 | not significant |
| 5 | 680 | ARIMA | Zero forecast | RMSE (%) | 10.6792 | 10.7181 | 0.9964 | better than benchmark | -0.6233 | 0.5333 | not significant |
| 5 | 680 | ARIMA | Zero forecast | MAE (%) | 5.4826 | 5.4592 | 1.0043 | worse than benchmark | 0.8721 | 0.3835 | not significant |
| 5 | 680 | OLS | ARIMA | RMSE (%) | 10.7902 | 10.6792 | 1.0104 | worse than benchmark | 1.4603 | 0.1447 | not significant |
| 5 | 680 | OLS | ARIMA | MAE (%) | 5.5012 | 5.4826 | 1.0034 | worse than benchmark | 0.5566 | 0.5780 | not significant |

**The zero forecast wins Race 1.** At one day ahead both OLS and ARIMA have a larger loss than the zero forecast on both
measures: the ratios are 1.0302 (OLS RMSE), 1.0245 (OLS MAE), 1.0270 (ARIMA RMSE) and 1.0473 (ARIMA MAE) (T06). The
differences in RMSE are not significant (p = 0.1907 and p = 0.4816), but the differences in MAE are, in the wrong
direction for the models (p = 0.0344 and p = 0.0032). No model is significantly better than doing nothing on any
measure. Between the two models, OLS has a lower MAE than ARIMA (ratio 0.9782) but the difference is not significant
(p = 0.0714). **[TEAM: rewrite]**

At five days ahead the picture is the same. The only significant difference against the zero forecast is that OLS is
worse on RMSE (ratio 1.0067, p = 0.0294); ARIMA's ratio on RMSE is 0.9964 but that is not significant (p = 0.5333), and
nothing else is significant (T06). We do not read the ARIMA ratio below 1 as a win. **[TEAM: rewrite]**

Figures F06 and F07 show the cumulative loss differentials at one day ahead. A rising line means the first model is
behind the second. The squared-error differentials of OLS and ARIMA against the zero forecast jump upward at Winter
Storm Fern (flag 7): a small number of extreme days account for much of the squared-error gap (F06), which is why the
squared-error (RMSE) differences are not significant while the absolute-error differences are. The absolute-error lines
drift upward steadily (F07). **[TEAM: rewrite; CHECK the reading of F06 against the figure]** F10a shows the 5-day
squared-error differential.

![F06. Cumulative squared-error differential, 1 day ahead. A rising line means the first model is behind the second.](../out/figures/F06_cum_squared_gap_h1.png)

![F07. Cumulative absolute-error differential, 1 day ahead, same pairs as F06.](../out/figures/F07_cum_absolute_gap_h1.png)

![F10a. As F06 for the 5-day horizon.](../out/figures/F10a_cum_squared_gap_h5.png)

**Direction.** Table T09 compares each model's direction hit rate with the rate from always guessing "up" on the same
days. OLS gets the direction right on 0.5142 of 632 scored days, against 0.5095 for always guessing up; ARIMA gets
0.4889 and the rolling mean 0.4485. No significance test is applied to hit rates, so we make no claim that OLS is better
than guessing. **[TEAM: rewrite]**

**Table T09. Direction hit rates against always guessing up, 1 day ahead, P = 680.**

| Forecast | Hit rate | Always guess up | Days scored | Days unchanged |
|---|---|---|---|---|
| OLS | 0.5142 | 0.5095 | 632 | 48 |
| ARIMA | 0.4889 | 0.5095 | 632 | 48 |
| Rolling mean | 0.4485 | 0.5103 | 631 | 48 |

### 5.2 Race 2: variance

Figure F08 plots the three variance forecasts against squared returns on a log scale. All three forecasts react to the
spikes of January 2025 and January 2026 (flags 6 and 7); GARCH is smoother than the 21-day variance, which jumps up and
then stays high for 21 days. **[TEAM: rewrite]**

![F08. Variance forecasts (GARCH, 21-day, EWMA 0.94) against squared returns, 1 day ahead, log scale.](../out/figures/F08_variance_forecasts.png)

**Table T07. Variance race: GARCH against the 21-day variance and EWMA 0.94, 1 and 5 days ahead, P = 680.**

| h | Days | Model | Benchmark | Loss | Model loss | Benchmark loss | Ratio | Reading | DM* | p-value | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 680 | GARCH | 21-day variance | Variance-RMSE (%²) | 777.2879 | 794.4661 | 0.9784 | better than benchmark | -0.3225 | 0.7472 | not significant |
| 1 | 680 | GARCH | 21-day variance | QLIKE (no unit) | 5.1004 | 5.2141 | 0.9782 | better than benchmark | -1.1973 | 0.2316 | not significant |
| 1 | 680 | GARCH | EWMA 0.94 | Variance-RMSE (%²) | 777.2879 | 773.4022 | 1.0050 | worse than benchmark | 0.0742 | 0.9408 | not significant |
| 1 | 680 | GARCH | EWMA 0.94 | QLIKE (no unit) | 5.1004 | 5.1629 | 0.9879 | better than benchmark | -0.4308 | 0.6668 | not significant |
| 5 | 680 | GARCH | 21-day variance | Variance-RMSE (%²) | 807.3945 | 817.5853 | 0.9875 | better than benchmark | -0.3111 | 0.7558 | not significant |
| 5 | 680 | GARCH | 21-day variance | QLIKE (no unit) | 5.6904 | 5.6335 | 1.0101 | worse than benchmark | 0.2180 | 0.8275 | not significant |
| 5 | 680 | GARCH | EWMA 0.94 | Variance-RMSE (%²) | 807.3945 | 797.1988 | 1.0128 | worse than benchmark | 0.3775 | 0.7059 | not significant |
| 5 | 680 | GARCH | EWMA 0.94 | QLIKE (no unit) | 5.6904 | 5.5757 | 1.0206 | worse than benchmark | 0.9294 | 0.3530 | not significant |

**Nobody significantly wins Race 2.** At one day ahead GARCH has a smaller QLIKE than both benchmarks (ratios 0.9782 and
0.9879), which is why the result looks like GARCH "edges ahead", but the p-values are 0.2316 and 0.6668, far above 0.05
(T07). On variance-RMSE GARCH is better than the 21-day variance (ratio 0.9784, p = 0.7472) but worse than EWMA
(ratio 1.0050, p = 0.9408). At five days ahead GARCH's QLIKE ratios are above 1 for both benchmarks (1.0101 and 1.0206,
p = 0.8275 and 0.3530). No difference in T07 is significant, so we do not claim a winner and the benchmarks are not
beaten either. **[TEAM: rewrite]**

Figure F09 shows the cumulative QLIKE differential of GARCH against both benchmarks. A falling line means GARCH is ahead.
Against the 21-day variance GARCH builds its lead mostly through a few days around the January 2025 cold snap and Winter
Storm Fern (flags 6 and 7); against EWMA the line is above zero for long stretches. F10b shows the 5-day version, where
GARCH ends behind. **[TEAM: rewrite; CHECK against F09 and F10b]**

![F09. Cumulative QLIKE differential of GARCH against both benchmarks, 1 day ahead; shaded: Winter Storm Fern window.](../out/figures/F09_cum_qlike_gap_h1.png)

![F10b. As F09 for the 5-day horizon.](../out/figures/F10b_cum_qlike_gap_h5.png)

### 5.3 Sensitivity to Winter Storm Fern

Table T08 repeats both races without the Fern target dates (666 days). The headline results are unchanged. In Race 1 the
zero forecast still has a lower MAE than OLS (ratio 1.0247, p = 0.0234) and ARIMA (ratio 1.0536, p = 0.0007), and the
RMSE differences remain insignificant (ratios 1.0016 and 0.9982; p = 0.9319 and 0.9455). At five days without Fern, the zero forecast's lead over ARIMA on MAE is significant (ratio 1.0099, p = 0.0086), while
OLS's RMSE gap, significant with Fern, no longer is (p = 0.0767) (T08). In Race 2 every p-value
remains above 0.05; for example GARCH's QLIKE ratio against the 21-day variance is 0.9873 (p = 0.4063) and against EWMA
0.9992 (p = 0.9760) (T08). One comparison changes: without Fern, OLS has a significantly lower MAE than ARIMA at one day
(ratio 0.9726, p = 0.0213, T08). That comparison is between two models rather than against a benchmark and is one of many
tests, so we treat it with caution. [CHECK: we do not adjust p-values for multiple testing.] **[TEAM: rewrite]**

The full T08 (20 rows) is in `out/tables/all_tables.md`. [TEAM: paste T08 here or in an appendix.]

### 5.4 Summary of results

In Race 1 the zero forecast has the smallest loss on every measure at one
day; in Race 2 GARCH has the smallest QLIKE at one day, but the difference is not significant at either horizon.
Taken together, the evidence says that, over these 680 days, a forecast of no change in the price and a recent measure of
volatility are hard to beat. **[TEAM: rewrite; this is the main interpretive paragraph]**

## 6 The application

The Streamlit application, "The Henry Hub Horserace", reads the pinned data and the saved forecasts and re-estimates
nothing when a slider moves. A sidebar sets the number of evaluation days (250 to 820), the horizon (1 or 5 days), the
variance benchmark (21-day or EWMA 0.94) and whether Winter Storm Fern is left out; every page begins with a line stating
the active settings. All metrics come from `src/evaluation.py`; the application only formats them, and it has no AI
call, no API key and no outside request.

- **Race card** (App01): a headline, a racetrack and the scoreboard for each race. A "no significant winner" headline
  appears unless a p-value is below 0.05.
- **Race replay** (App02): the horse race replayed day by day, started by the reader, then the final standings.
- **Data** (App03) and **Models** (App04): prices, returns, summary statistics (T02), the model equations and the
  diagnostic tests (T03).
- **Mean race** (App05) and **Volatility race** (App06): the charts F05 to F09 and the full scoreboards.
- **Method** (App07): the timeline, the Diebold-Mariano test and the design choices.
- **Beat the model** (App08): a ten-round game in which the player calls the direction and size of the next day's move on
  past days and compares the calls with the models'. It never claims a win over a model; it says the player
  "outscored" it, because ten rounds cannot separate skill from luck. [CHECK: the game scores 10 rounds, 4 models.]

![App01. The Race card.](../out/figures/app/App01_race_card.png)

![App02. The Race replay.](../out/figures/app/App02_race_replay.png)

![App03. The Data page.](../out/figures/app/App03_data.png)

![App04. The Models page.](../out/figures/app/App04_models.png)

![App05. The Mean race page.](../out/figures/app/App05_mean_race.png)

![App06. The Volatility race page.](../out/figures/app/App06_volatility_race.png)

![App07. The Method page.](../out/figures/app/App07_method.png)

![App08. The game, "Beat the model".](../out/figures/app/App08_beat_the_model.png)

[TEAM: keep only the screenshots you need, probably App01, App05 and App08, to stay within 20 pages.]

Everything runs offline from the repository. `python reproduce.py` prints every table in this report from the same code,
and a test checks that the Race card shows exactly those numbers. The test suite passes. [CHECK: re-run
`python -m pytest -q` and quote the number of tests that pass on submission day.] Dependencies are pinned in
`requirements.txt`.

## 7 Limitations and conclusion

**Limitations.** First, the evaluation sample is short and dominated by a few extreme days: the cumulative loss charts
show large jumps at Winter Storm Fern (F06, F09), and other spikes in January 2024 and January 2025 are not excluded,
because only the Fern window was fixed in advance (T08). Second, the dollar index is published with a delay, so its value
for a given day was not yet available that day; forecasts are therefore pseudo-real-time for that regressor. Third, the
ARIMA order is chosen once on data before the evaluation window and is not re-selected (T04). Fourth, the
Diebold-Mariano test relies on a long-run variance estimate that is imprecise with heavy-tailed loss differentials, and
the Fern exclusion makes the remaining days non-consecutive, which the test ignores. Fifth, we report many tests and do
not adjust for multiple testing, so an isolated significant result (for example OLS against ARIMA without Fern, T08)
should not be over-read. Sixth, GARCH's persistence is on the boundary ($\alpha + \beta$ = 1.0000, T05), so its long-horizon
variance forecasts should be treated with care, and the hit rates have no significance test (T09). **[TEAM: rewrite]**

**Conclusion.** Over the last 680 trading days, no model significantly beats doing nothing for Henry Hub returns: the
zero forecast wins Race 1, and OLS and ARIMA are significantly worse on MAE (T06). In Race 2, GARCH has a lower QLIKE than
both benchmarks at one day, but the difference is not significant, so nobody significantly wins (T07). Both results survive
a five-day horizon and the removal of Winter Storm Fern (T06, T07, T08). The practical lesson is that a more complex
model is not automatically a better forecast, and that a result should be called a win only when a test supports it.
**[TEAM: rewrite; add what you would try next, for example regime models or a longer sample.]**

## References

[CHECK: verify every reference detail before submission.]

- Bollerslev, T. (1986). Generalized autoregressive conditional heteroskedasticity. *Journal of Econometrics*, 31(3), 307-327.
- Bollerslev, T. (1987). A conditionally heteroskedastic time series model for speculative prices and rates of return. *Review of Economics and Statistics*, 69(3), 542-547.
- Board of Governors of the Federal Reserve System. Nominal Broad U.S. Dollar Index (DTWEXBGS). Retrieved from FRED, Federal Reserve Bank of St. Louis, 15 December 2026.
- Dickey, D. A. and Fuller, W. A. (1979). Distribution of the estimators for autoregressive time series with a unit root. *Journal of the American Statistical Association*, 74(366), 427-431.
- Diebold, F. X. and Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business and Economic Statistics*, 13(3), 253-263.
- Engle, R. F. (1982). Autoregressive conditional heteroscedasticity with estimates of the variance of United Kingdom inflation. *Econometrica*, 50(4), 987-1007.
- Glosten, L. R., Jagannathan, R. and Runkle, D. E. (1993). On the relation between the expected value and the volatility of the nominal excess return on stocks. *Journal of Finance*, 48(5), 1779-1801.
- Harvey, D., Leybourne, S. and Newbold, P. (1997). Testing the equality of prediction mean squared errors. *International Journal of Forecasting*, 13(2), 281-291.
- Jarque, C. M. and Bera, A. K. (1987). A test for normality of observations and regression residuals. *International Statistical Review*, 55(2), 163-172.
- J.P. Morgan/Reuters (1996). *RiskMetrics Technical Document*, 4th edition. New York: J.P. Morgan.
- Ljung, G. M. and Box, G. E. P. (1978). On a measure of lack of fit in time series models. *Biometrika*, 65(2), 297-303.
- Newey, W. K. and West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*, 55(3), 703-708.
- Patton, A. J. (2011). Volatility forecast comparison using imperfect volatility proxies. *Journal of Econometrics*, 160(1), 246-256.
- Schwarz, G. (1978). Estimating the dimension of a model. *Annals of Statistics*, 6(2), 461-464.
- Seabold, S. and Perktold, J. (2010). Statsmodels: econometric and statistical modeling with Python. *Proceedings of the 9th Python in Science Conference*.
- Sheppard, K. *arch*: ARCH models in Python (software), version 9.0.0.
- U.S. Energy Information Administration. Henry Hub Natural Gas Spot Price (DHHNGSP) and Cushing, OK WTI Spot Price FOB (DCOILWTICO). Retrieved from FRED, Federal Reserve Bank of St. Louis, 15 December 2026.

---

## Appendix A: Contribution statement

[TEAM: fill in names, tasks and percentages. The percentages must add up to 100. Use `docs/contributions_evidence.txt`
(git history) and `CONTRIBUTIONS.md` as evidence, but remember that git authorship does not show who wrote what when AI
tools helped.]

| Team member | Student number | Main tasks | Share of the work (%) |
|---|---|---|---|
| [NAME 1] | [NUMBER] | [e.g. data layer, diagnostics, report sections 2 and 4] | [__] |
| [NAME 2] | [NUMBER] | [e.g. models, engine, evaluation] | [__] |
| [NAME 3] | [NUMBER] | [e.g. application, game, figures] | [__] |
| [NAME 4] | [NUMBER] | [e.g. report, video, README] | [__] |
| **Total** | | | **100** |

We all agree that this table is accurate. [TEAM: each member to confirm.]

## Appendix B: AI-use statement

**Tools.** We used Claude Code (models Opus 5.5 and Sonnet 5.5, named in the `Co-Authored-By` lines of the git history) to
write and review code, tests and documentation, and Gemini for background questions about the data and the diagnostics
[CHECK: list exactly what you asked Gemini]. No AI tool runs inside the application or in `reproduce.py`; the app needs
no key and makes no AI call. A full dated log with what we kept and rejected is in `AI_LOG.md`. This first draft of the
report was itself written by Claude Code from the files in `out/` and `docs/`; the team must rewrite the interpretive
sentences marked **[TEAM: rewrite]** and check every number against `out/tables/`. [CHECK: edit this paragraph to say what
the team actually did.]

**Where AI was used and what we did with each output.** The prompt texts below are paraphrased from the "What was asked"
column of `AI_LOG.md`, which records commit messages where the original prompt was not saved. [CHECK: replace each with the
exact wording from your chat history.]

1. *"Write the project skeleton and rules, the specification and the plan, then the data layer and the diagnostics"*
   (15 Dec, Claude Code Sonnet 5.5). We kept `CLAUDE.md`, `docs/spec.md`, `docs/plan.md`, the pinned-data loader and the
   diagnostics, and tested the data layer against known prices and the hash check (`tests/test_alignment.py`).
2. *"Write the models"* (15 Dec, Claude Code Sonnet 5.5). We kept the OLS, ARIMA and GARCH wrappers around statsmodels and
   `arch`. Claude Code also proposed writing the ARMA estimator by hand; we rejected that. [CHECK: reason.]
3. *"Write the rolling engine, the evaluation module and reproduce.py"* (15 Dec, Claude Code Opus 5.5). We kept the
   engine and `src/evaluation.py`, and wrote the Diebold-Mariano test as our own implementation, checked against a worked
   answer and against statsmodels (`tests/test_dm.py`). We did not copy third-party code.
4. *"Add the 'Beat the model' game"* (15 Dec, Claude Code Opus 5.5). The first version of GARCH's regime call took the
   square root of the variance forecast and compared it with thresholds meant for absolute returns. We replaced it with the
   most likely regime under the variance forecast and added a test (commit 6a92058).
5. *"Audit the user interface and fix it, with the numbers and test-pinned text locked"* (16 Dec, Claude Code Opus 5.5 and
   Sonnet 5.5). We kept 18 of the audit's fixes. Several suggested fixes would have changed locked text and were dropped or
   rewritten, one change broke a pinned test and was reverted, and one fix did not work in Streamlit and was removed
   (`docs/ui-audit.md`). [CHECK: count of fixes kept.]
6. *"Build the figures, tables, numbers file and slides for the report"* (16 Dec, Claude Code Sonnet 5.5). We use them
   only after checking that they match `reproduce.py`, whose output was unchanged.

**AI mistakes we caught.**

1. *Gemini* said that leptokurtosis means excess kurtosis above 3. Excess kurtosis is measured against a normal
   distribution, so the threshold is 0 (raw kurtosis would be above 3). Our specification and a test require the
   comparison with 0 (T02 shows 85.4353 for Henry Hub, far above 0).
2. *Gemini* proposed dropping non-positive prices before differencing. The WTI price was USD -36.98 on 20 April 2020, and
   dropping that row would create a false -72.03% return. We keep the row, set the two undefined returns to missing,
   impute the lagged regressor as 0 and flag it (T10: 2 imputed lags).
3. *Gemini* proposed an inner join of the three series. This deletes valid Henry Hub days: a teammate's spreadsheet built
   that way had 2,561 rows, against 2,746 in our final sample (T10). We reindex to the Henry Hub calendar instead.
4. *Gemini* proposed data running to December 2026, which does not exist; the last FRED observation is 30 November 2026 (T01).
5. *Claude Code* proposed a hand-written ARMA estimator, which we rejected in favour of statsmodels. [CHECK: date and reason.]
6. *Claude Code's* first GARCH regime mapping in the game was wrong, as described above (point 4).
7. *Claude Code's* audit suggested fixes that would have changed locked headline text and column names; we dropped or
   rewrote them before changing any code.

**Declaration.** We confirm that the design, the analysis and the conclusions in this project are our own work, that all numbers were produced by us with the code submitted, and that our use of AI tools is fully and accurately described above.
