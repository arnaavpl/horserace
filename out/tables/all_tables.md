# All tables

**T01. Data sources: three daily FRED series, downloaded once on 15 Dec 2026 and pinned by SHA-256.**

| Series | FRED ID | Unit | Range | Rows | Downloaded | Role |
|---|---|---|---|---|---|---|
| Henry Hub natural gas spot price | DHHNGSP | USD per MMBtu | 2015-12-01 to 2026-11-30 | 2869 | 15 Dec 2026 | dependent variable |
| WTI crude oil spot price | DCOILWTICO | USD per barrel | 2015-12-01 to 2026-11-30 | 2870 | 15 Dec 2026 | regressor |
| Broad trade-weighted US dollar index | DTWEXBGS | index (Jan 2006 = 100) | 2015-12-01 to 2026-11-30 | 2870 | 15 Dec 2026 | regressor |

**T02. Summary statistics of daily percent log returns. Excess kurtosis is 0 for a normal distribution.**

| Series | Days | Mean (%) | Std. dev. (%) | Skewness | Excess kurtosis | Min (%) | Max (%) | Jarque-Bera p |
|---|---|---|---|---|---|---|---|---|
| Henry Hub | 2746 | 0.0112 | 8.7835 | 1.0044 | 85.4353 | -140.1562 | 143.2814 | 0.0000 |
| WTI oil | 2744 | 0.0555 | 3.1474 | 0.8895 | 32.7172 | -28.1382 | 42.5832 | 0.0000 |
| US dollar index | 2746 | 0.0034 | 0.3162 | 0.0143 | 3.1944 | -2.0885 | 1.8747 | 0.0000 |

**T03. ADF, Ljung-Box and ARCH-LM tests on the full sample (descriptive, not used to select models).**

| Test | Series | Applied to | Lag | Statistic | p-value |
|---|---|---|---|---|---|
| ADF (constant, AIC lags) | Henry Hub | returns | – | -16.0707 | 0.0000 |
| ADF (constant, AIC lags) | WTI oil | returns | – | -9.9843 | 0.0000 |
| ADF (constant, AIC lags) | US dollar index | returns | – | -14.4083 | 0.0000 |
| Ljung-Box | Henry Hub | returns | 10 | 69.6927 | 0.0000 |
| Ljung-Box | Henry Hub | returns | 20 | 94.9095 | 0.0000 |
| Ljung-Box | Henry Hub | squared | 10 | 615.7016 | 0.0000 |
| Ljung-Box | Henry Hub | squared | 20 | 616.5264 | 0.0000 |
| Ljung-Box | WTI oil | returns | 10 | 57.6097 | 0.0000 |
| Ljung-Box | WTI oil | returns | 20 | 101.1896 | 0.0000 |
| Ljung-Box | WTI oil | squared | 10 | 1520.2881 | 0.0000 |
| Ljung-Box | WTI oil | squared | 20 | 2734.8715 | 0.0000 |
| Ljung-Box | US dollar index | returns | 10 | 25.3947 | 0.0046 |
| Ljung-Box | US dollar index | returns | 20 | 35.9302 | 0.0157 |
| Ljung-Box | US dollar index | squared | 10 | 236.0671 | 0.0000 |
| Ljung-Box | US dollar index | squared | 20 | 279.6730 | 0.0000 |
| ARCH-LM | Henry Hub | returns | 10 | 639.0978 | 0.0000 |
| ARCH-LM | Henry Hub | returns | 20 | 639.4762 | 0.0000 |
| ARCH-LM | WTI oil | returns | 10 | 648.2203 | 0.0000 |
| ARCH-LM | WTI oil | returns | 20 | 1078.0062 | 0.0000 |
| ARCH-LM | US dollar index | returns | 10 | 140.9978 | 0.0000 |
| ARCH-LM | US dollar index | returns | 20 | 151.8405 | 0.0000 |

**T04. BIC of ARIMA(p,0,q) on data before the first forecast origin; the chosen order is marked *.**

| p (AR order) | q = 0 | q = 1 | q = 2 | q = 3 |
|---|---|---|---|---|
| 0 | 12808.1417 | 12807.3550 | 12803.0307 | 12789.0087 |
| 1 | 12808.6462 | 12811.3249 | 12762.3184 | 12767.9652 |
| 2 | 12802.3740 | 12760.0242* | 12765.1565 | 12772.6296 |
| 3 | 12798.6444 | 12766.4128 | 12774.9630 | 12779.7484 |

**T05. GARCH(1,1)-t and GJR-GARCH(1,1)-t estimates on the order-selection window.**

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

**T06. Mean race: OLS and ARIMA against the zero forecast, 1 and 5 days ahead, P = 680.**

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

**T07. Variance race: GARCH against the 21-day variance and EWMA 0.94, 1 and 5 days ahead, P = 680.**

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

**T08. Sensitivity: both races without 2026-01-20 to 2026-02-06 (Winter Storm Fern), P = 680 before exclusion.**

| h | Days | Model | Benchmark | Loss | Model loss | Benchmark loss | Ratio | Reading | DM* | p-value | Verdict | Race |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 666 | OLS | Zero forecast | RMSE (%) | 8.1708 | 8.1579 | 1.0016 | worse than benchmark | 0.0855 | 0.9319 | not significant | mean |
| 1 | 666 | OLS | Zero forecast | MAE (%) | 4.8697 | 4.7522 | 1.0247 | worse than benchmark | 2.2726 | 0.0234 | significantly worse | mean |
| 1 | 666 | ARIMA | Zero forecast | RMSE (%) | 8.1435 | 8.1579 | 0.9982 | better than benchmark | -0.0684 | 0.9455 | not significant | mean |
| 1 | 666 | ARIMA | Zero forecast | MAE (%) | 5.0071 | 4.7522 | 1.0536 | worse than benchmark | 3.3991 | 0.0007 | significantly worse | mean |
| 1 | 666 | OLS | ARIMA | RMSE (%) | 8.1708 | 8.1435 | 1.0034 | worse than benchmark | 0.2692 | 0.7878 | not significant | mean |
| 1 | 666 | OLS | ARIMA | MAE (%) | 4.8697 | 5.0071 | 0.9726 | better than benchmark | -2.3083 | 0.0213 | significantly better | mean |
| 5 | 666 | OLS | Zero forecast | RMSE (%) | 8.2129 | 8.1579 | 1.0067 | worse than benchmark | 1.7731 | 0.0767 | not significant | mean |
| 5 | 666 | OLS | Zero forecast | MAE (%) | 4.7897 | 4.7522 | 1.0079 | worse than benchmark | 1.5131 | 0.1307 | not significant | mean |
| 5 | 666 | ARIMA | Zero forecast | RMSE (%) | 8.1919 | 8.1579 | 1.0042 | worse than benchmark | 1.7342 | 0.0833 | not significant | mean |
| 5 | 666 | ARIMA | Zero forecast | MAE (%) | 4.7992 | 4.7522 | 1.0099 | worse than benchmark | 2.6363 | 0.0086 | significantly worse | mean |
| 5 | 666 | OLS | ARIMA | RMSE (%) | 8.2129 | 8.1919 | 1.0026 | worse than benchmark | 0.7073 | 0.4796 | not significant | mean |
| 5 | 666 | OLS | ARIMA | MAE (%) | 4.7897 | 4.7992 | 0.9980 | better than benchmark | -0.3758 | 0.7072 | not significant | mean |
| 1 | 666 | GARCH | 21-day variance | Variance-RMSE (%²) | 390.2972 | 451.3856 | 0.8647 | better than benchmark | -0.9805 | 0.3272 | not significant | variance |
| 1 | 666 | GARCH | 21-day variance | QLIKE (no unit) | 4.9860 | 5.0501 | 0.9873 | better than benchmark | -0.8310 | 0.4063 | not significant | variance |
| 1 | 666 | GARCH | EWMA 0.94 | Variance-RMSE (%²) | 390.2972 | 413.5523 | 0.9438 | better than benchmark | -0.3819 | 0.7027 | not significant | variance |
| 1 | 666 | GARCH | EWMA 0.94 | QLIKE (no unit) | 4.9860 | 4.9901 | 0.9992 | better than benchmark | -0.0301 | 0.9760 | not significant | variance |
| 5 | 666 | GARCH | 21-day variance | Variance-RMSE (%²) | 451.3097 | 474.3559 | 0.9514 | better than benchmark | -0.3958 | 0.6924 | not significant | variance |
| 5 | 666 | GARCH | 21-day variance | QLIKE (no unit) | 5.1999 | 5.3176 | 0.9779 | better than benchmark | -0.5673 | 0.5707 | not significant | variance |
| 5 | 666 | GARCH | EWMA 0.94 | Variance-RMSE (%²) | 451.3097 | 435.9933 | 1.0351 | worse than benchmark | 0.3092 | 0.7573 | not significant | variance |
| 5 | 666 | GARCH | EWMA 0.94 | QLIKE (no unit) | 5.1999 | 5.1713 | 1.0055 | worse than benchmark | 0.3152 | 0.7527 | not significant | variance |

**T09. Direction hit rates against always guessing up, 1 day ahead, P = 680.**

| Forecast | Hit rate | Always guess up | Days scored | Days unchanged |
|---|---|---|---|---|
| OLS | 0.5142 | 0.5095 | 632 | 48 |
| ARIMA | 0.4889 | 0.5095 | 632 | 48 |
| Rolling mean | 0.4485 | 0.5103 | 631 | 48 |

**T10. Data handling and estimation counts.**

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

**T11. Estimation output and residual diagnostics on the order-selection window (1,921 observations).**

| Panel | Item | Estimate | Std. error | Statistic | p-value |
|---|---|---|---|---|---|
| OLS, h = 1 | b0 (constant) | 0.0036 | 0.1216 | – | 0.9762 |
| OLS, h = 1 | b1 (WTI return) | 0.0604 | 0.0417 | – | 0.1472 |
| OLS, h = 1 | b2 (dollar return) | 0.4964 | 0.4119 | – | 0.2281 |
| OLS, h = 1 | b3 (Henry Hub return) | 0.0602 | 0.0641 | – | 0.3476 |
| OLS, h = 1 | R-squared | 0.0049 | – | – | – |
| OLS, h = 1 | Observations | 1920 | – | – | – |
| ARIMA(2,0,1) | constant | 0.0094 | 0.1053 | – | 0.9290 |
| ARIMA(2,0,1) | phi1 | 0.8848 | 0.0220 | – | 0.0000 |
| ARIMA(2,0,1) | phi2 | -0.1498 | 0.0079 | – | 0.0000 |
| ARIMA(2,0,1) | theta1 | -0.8459 | 0.0218 | – | 0.0000 |
| ARIMA(2,0,1) | sigma2 | 44.0245 | 0.3120 | – | 0.0000 |
| OLS residuals | Ljung-Box Q(10) | – | – | 71.2436 | 0.0000 |
| OLS residuals | Ljung-Box Q(10), squared | – | – | 1031.6618 | 0.0000 |
| OLS residuals | ARCH-LM(10) | – | – | 658.3946 | 0.0000 |
| OLS residuals | Jarque-Bera | – | – | 222811.2385 | 0.0000 |
| ARIMA residuals | Ljung-Box Q(10) | – | – | 19.9395 | 0.0298 |
| ARIMA residuals | Ljung-Box Q(10), squared | – | – | 1236.0115 | 0.0000 |
| ARIMA residuals | ARCH-LM(10) | – | – | 762.7808 | 0.0000 |
| ARIMA residuals | Jarque-Bera | – | – | 162159.7949 | 0.0000 |
| GARCH(1,1)-t standardised residuals | Ljung-Box Q(10) | – | – | 14.7015 | 0.1433 |
| GARCH(1,1)-t standardised residuals | Ljung-Box Q(10), squared | – | – | 13.3431 | 0.2051 |
| GARCH(1,1)-t standardised residuals | ARCH-LM(10) | – | – | 14.1760 | 0.1651 |
| GARCH(1,1)-t standardised residuals | Jarque-Bera | – | – | 1048.7953 | 0.0000 |
