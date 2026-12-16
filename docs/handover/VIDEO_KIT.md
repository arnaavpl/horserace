# Video kit

Limit 10:00 and 500 MB. All four on camera. Live demo at least 3 minutes. Use only the numbers below (they are in `out/report_numbers.md`). A ratio above 1 means the model is worse.

## Script and timings

| Start | Length | Speaker | Segment | Slide or screen |
|---|---|---|---|---|
| 0:00 | 0:40 | All | Intro | `out/slides/slide0_title.png` |
| 0:40 | 1:10 | B | Data and storms | `out/figures/F01_hh_price_events.png` |
| 1:50 | 1:10 | A | Models and fair-test design | `out/figures/F04_design_timeline.png` |
| 3:00 | 3:30 | D | Live demo (at least 3:00) | the app |
| 6:30 | 1:00 | C | Race 1 | `out/slides/slide1_race1.png` |
| 7:30 | 1:00 | C | Race 2 | `out/slides/slide2_race2.png` |
| 8:30 | 0:45 | A | Limitations | `out/figures/F06_cum_squared_gap_h1.png` |
| 9:15 | 0:45 | All | Close | `out/slides/slide3_end.png` |

## Talking points

**0:00 All, intro.** Each says their name and role. The question: can a forecasting model beat a forecast of doing nothing? Data: Henry Hub natural gas spot price from FRED, 2,746 trading days from 4 Jan 2016 to 30 Nov 2026. Two races: returns (OLS and ARIMA against zero) and variance (GARCH against a 21-day variance and EWMA 0.94).

**0:40 B, data and storms.** Three FRED series: Henry Hub, WTI oil, broad dollar index. Henry Hub returns have excess kurtosis 85.4353 and a range from -140.1562% to 143.2814%, so tails are extreme. The storms are Uri (Feb 2021), the Jan 2024 and Jan 2025 cold snaps and Winter Storm Fern (Jan 2026, price 30.72 on 23 Jan, +129.43%). WTI closed at -36.98 on 20 April 2020: that row is kept, the two undefined WTI returns are set to missing, the lagged regressor is set to 0 and flagged. Holidays: 99 Henry Hub days have no price and are left out; WTI and dollar prices are carried forward at most 3 days (21 and 44 days) before returns are calculated.

**1:50 A, models and fair-test design.** Models: OLS on lagged WTI and dollar returns, ARIMA(2,0,1) chosen once by BIC (12760.0242) on data to 9 Aug 2023, GARCH(1,1) with t errors. Benchmarks: zero forecast, 21-day variance. Fair test: each forecast uses only data up to its origin; every model is refitted every day on the latest 1,000 days; forecasts are made once for 820 days and the app only slices them. Scored by RMSE, MAE and QLIKE, compared with the Diebold-Mariano test (Newey-West, Harvey-Leybourne-Newbold correction). We claim a win only if p < 0.05.

**3:00 D, live demo.** See the click-by-click script below. Say what the settings are before each result.

**6:30 C, Race 1 slide.** 680 days, 1 day ahead. Zero forecast RMSE 10.7181%. OLS 11.0413% (ratio 1.0302, p 0.1907); ARIMA 11.0075% (ratio 1.0270, p 0.4816). On MAE, OLS ratio 1.0245 (p 0.0344) and ARIMA 1.0473 (p 0.0032): significantly worse. Nobody is significantly better. At 5 days, OLS RMSE is also significantly worse (ratio 1.0067, p 0.0294); ARIMA is 0.9964, not significant (p 0.5333).

**7:30 C, Race 2 slide.** GARCH QLIKE 5.1004 against 5.2141 for the 21-day variance (ratio 0.9782, p 0.2316) and 5.1629 for EWMA (ratio 0.9879, p 0.6668): lowest, not significant. On variance-RMSE GARCH is 777.2879 against 794.4661 and 773.4022 (ratio 1.0050 against EWMA, p 0.9408). At 5 days the QLIKE ratios are above 1 (1.0101, 1.0206). No p-value in Race 2 is below 0.05. Plain GARCH persistence is 1.0000, so do not describe a long-run level.

**8:30 A, limitations.** Short sample dominated by a few extreme days (cumulative loss jumps at Fern); the dollar index is published with a delay; ARIMA order chosen once; the DM test is imprecise with heavy tails; many tests and no multiple-testing adjustment; GARCH persistence is on the boundary (1.0000). Without Fern (666 days) the conclusions hold: GARCH QLIKE ratio 0.9873 (p 0.4063) against the 21-day variance.

**9:15 All, close.** Doing nothing wins the mean race; nobody significantly wins the volatility race. A more complex model is not automatically a better forecast. Everything is reproducible with `python reproduce.py`.

## Live demo, click by click (3:30)

Start: the app open, on Race card, with the sidebar showing Evaluation days 680, Forecast horizon 1 day, Variance benchmark 21-day, Exclude Winter Storm Fern off.

1. **Race card (0:00).** Read the line under the title with the active settings. Point at the headline "The zero forecast wins", the racetrack and the scoreboard. Say: ratio above 1 means worse. Point at OLS RMSE 1.0302 and ARIMA MAE 1.0473, p 0.0032.
2. **Slider (0:40).** In the sidebar drag Evaluation days from 680 to 300. Say the numbers change instantly because the app only slices saved forecasts and fits nothing. Do not quote the new numbers. Drag back to 680.
3. **Horizon (1:10).** Click 5 days in Forecast horizon. Point at the scoreboard changing. Click 1 day again.
4. **Race replay (1:30).** Click Race replay in the sidebar (Results). In the chart press Play, let it run a few seconds, press Pause. Say a runner to the right of the chequered line is ahead. Change the Race selector once if time allows.
5. **Volatility race (2:15).** Click Volatility race (Analysis). Read the headline. Point at the GARCH QLIKE row: ratio 0.9782, not significant. Switch Variance benchmark to EWMA 0.94 and back to 21-day. Turn on Exclude Winter Storm Fern: the days change from 680 to 666 (read it from the settings line), the QLIKE ratio becomes 0.9873, still not significant. Turn it off.
6. **Beat the model (2:50).** Click Beat the model (Play). Make one round: pick Up or Down, pick Calm, Normal or Wild, press Reveal, read the result, press Next round. Say ten rounds are too few to tell skill from luck, so the app never claims a win from the game.

Rehearse once. If the app is slow, close other programs. Set the window to at least 1440 px wide.

## Recording settings

- Resolution 1080p (1920x1080), 30 fps. Length at most 10:00; file at most 500 MB. Record each segment as its own clip so a mistake costs one clip.
- **Mac:** QuickTime Player, File, New Screen Recording (screen) plus a separate camera clip, or OBS (Sources: Display Capture, Video Capture Device; Settings, Video: 1920x1080; Output: MP4 or MKV then File, Remux). Allow Screen Recording and Camera in System Settings, Privacy and Security.
- **Windows:** OBS (same setup), or Clipchamp (Record, Screen and camera; export 1080p).
- Do a 10-second test with sound before the real take. Use a headset microphone. Everyone must be on camera.
- Final file name: `Surname1_Surname2_Surname3_Surname4.mp4`.
- Upload to Brightspace and to the Google Drive folder (see `FRIDAY_RUNBOOK.md`). Do not put the video in the ZIP.
