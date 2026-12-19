# Horserace video: presentation script

Dec 19, 2026 · @lokesh

## Run sheet

The video runs 9:40 (limit 10:00), with a live demo of 3:30 (minimum 3:00). Slides and the app sit in two tabs of the same browser; Ctrl+1 and Ctrl+2 switch between them. One person (the “driver”) clicks for everyone: Muni drives the slides, David drives the app.

| Time | Speaker | On screen | Content |
| --- | --- | --- | --- |
| 0:00–0:40 | All four | Slide 1: Title | Names, roles, the question |
| 0:40–1:05 | Arnaav | Slide 2: The question | Can a model beat doing nothing? |
| 1:05–2:05 | Aditya | Slides 3–4: Data | Three series, storms, cleaning |
| 2:05–3:20 | Arnaav | Slides 5–6: Models and fair test | OLS, ARIMA, GARCH, rolling window |
| 3:20–5:05 | David | App: Race card → sidebar → Race replay | Live demo part 1 |
| 5:05–6:50 | Muni | App: Volatility race → Beat the model | Live demo part 2 |
| 6:50–7:35 | Arnaav | Slide 7: Race 1 result | Zero forecast wins, DM explained |
| 7:35–8:20 | Aditya | Slide 8: Race 2 result | GARCH ahead at 1 day, not significant |
| 8:20–8:45 | Aditya | Slide 9: Robustness | Fern removed, same answer |
| 8:45–9:20 | Muni | Slide 10: Honest limits | What didn’t work, more time |
| 9:20–9:40 | All four | Slide 11: Close | One-line conclusion |

This split matches the contribution table: each person presents the part they built or wrote.

## Switching between slides and app

One browser, two tabs, opened in this order so the shortcuts work: tab 1 is the deck (`presentation/index.html`), tab 2 is the app (`http://localhost:8501`).

1. Start the app first (`python -m streamlit run app.py`) and click through every page once, so nothing loads slowly on camera.
2. Open the deck in tab 1 by dragging `presentation\index.html` into the browser. Open the app in tab 2.
3. Press **F11** for browser full screen. Do not use the deck’s own F key: that full screen closes when you change tab, and F11 stays on.
4. **Ctrl+1** jumps to the slides, **Ctrl+2** to the app. The deck remembers its slide, so after the demo you return to slide 6 and press the right arrow for slide 7.
5. Move slides with the **right arrow** or a clicker only. A mouse click on the left third of a slide goes back a slide.
6. Before the take: deck on slide 1, app on the Race card with 680 days, horizon 1, 21-day benchmark and Fern included.

The deck’s PDF (`presentation/Horserace_presentation.pdf`) is the backup if the HTML won’t open on the studio machine.

## Teleprompter script

The same text, formatted for loading into the studio teleprompter, is in `Horserace_teleprompter_script.txt`. Bracketed *cues* are actions, not words to say. About 1,350 spoken words, which is 9:30 at a calm pace.

### Slide 1: title (all four in frame)

**Arnaav:** Hi, we’re Group \[number\]. I’m Arnaav. I led the project, and built the models and the forecasting engine.

**Aditya:** I’m Aditya. I built the data pipeline and the diagnostics.

**David:** I’m David. I built the app, the game and the visualisations.

**Muni:** And I’m Muni. I redesigned the interface, built the report exports, and wrote the report.

**Arnaav:** This is the Henry Hub Horserace.

### Slide 2: the question (Arnaav)

Our question is simple. Can a model forecast US natural gas better than doing nothing? We run two races. In race one, OLS and ARIMA forecast tomorrow’s return, against a forecast of zero: no change. In race two, GARCH forecasts tomorrow’s volatility, against the variance of the last twenty-one days, and an EWMA. And there is one rule. A model only wins if the Diebold-Mariano test says its lead is not luck.

### Slide 3: data (Aditya)

Our data is daily, from FRED: the Henry Hub gas price, WTI crude oil, and the US dollar index. That’s 2,746 trading days, from January 2016 to November 2026. Gas is wild. Its daily standard deviation is almost nine percent, and its excess kurtosis is 85. A normal curve has zero. The spikes on this chart are winter storms. The biggest single day was plus 143 percent, in the January 2024 cold snap. And Winter Storm Fern, this January, pushed the price to a record thirty dollars seventy-two.

### Slide 4: cleaning (Aditya)

Cleaning mattered. First, we use the gas market’s own calendar. We drop its 99 no-price holidays, and we never inner-join the three series, so no real gas day is lost. Second, missing oil and dollar prices are carried forward for at most three days, before we compute returns. Third, in April 2020 oil went negative: minus thirty-six dollars ninety-eight. A log return doesn’t exist there, so we flag it. Deleting the row would create a fake 72 percent crash. Finally, the raw files are frozen with SHA-256 hashes, so every run gives the same numbers.

### Slide 5: models (Arnaav)

Three models. OLS uses yesterday’s oil, dollar and gas returns. Oil and gas share energy demand, and commodities are priced in dollars. ARIMA uses only gas’s own past. We chose the order, two-zero-one, by BIC, once, on data before any test day. For volatility, GARCH one-one, with Student-t errors for the fat tails.

### Slide 6: the fair test (Arnaav)

The test is strict. At each of 824 forecast dates, every model is re-estimated on the previous 1,000 days only. Nothing from the future leaks in. We test that: changing later prices leaves earlier forecasts unchanged. The test window runs from 250 to 820 days, 680 by default. 820 is the maximum, because every test day must come after the data we used to choose the model. David will show you the app.

*\[Ctrl+2: switch to the app\]*

### Live demo, part 1 (David)

*\[Race card: 680 days, horizon 1\]* This is the Race card. In the mean race, doing nothing is ahead. OLS’s RMSE ratio is one point zero three: its errors are three percent bigger than zero’s, and a p-value of 0.19 says that gap is not significant. On MAE, both models are significantly worse.

*\[Drag the window slider to 300\]* Every setting is live. At a 300-day window, *\[read the OLS ratio and p-value from the screen\]*. *\[Set horizon to 5\]* And at five days ahead, *\[read the OLS ratio\]*, still no model beats doing nothing.

*\[Reset: slider 680, horizon 1. Open Race replay\]* This is the Race replay. It replays all 680 test days as a race. A runner drops back whenever its error is bigger.

*\[Press Play. Pause at Winter Storm Fern, January 2026\]* Here’s Winter Storm Fern. The gaps jump in a single day. That’s why squared errors are so noisy: a few storm days decide them. A runner can finish far behind and still be “not significant”, because the Diebold-Mariano test asks whether the gap is consistent, day after day. Over to Muni.

### Live demo, part 2 (Muni)

*\[Open Volatility race\]* This is the volatility race: GARCH’s forecast of tomorrow’s variance, against the 21-day variance and EWMA. GARCH reacts fast after a shock, then fades. It has the lowest QLIKE, but a p-value of 0.23, so we can’t call it a winner.

*\[Sidebar: turn on “exclude Fern”\]* We decided in advance to also test without Winter Storm Fern. The window drops from 680 to 666 days, and the verdicts don’t change.

*\[Turn Fern back on. Open Beat the model\]* And this is our game. You play ten rounds against the models. You see only the past, and call tomorrow: up or down, and calm, normal or wild. *\[Pick Up and Normal, press Reveal, read the result\]* The models play on the same information, so nobody sees the future. Underneath are their real hit rates. OLS gets the direction right 51.4 percent of the time, against 51 percent for always guessing up. Basically, a coin flip.

*\[Ctrl+1: back to the slides, right arrow to slide 7\]*

### Slide 7: race 1 result (Arnaav)

Race one: doing nothing wins. On RMSE, OLS is three percent worse than zero, and ARIMA 2.7 percent worse. Neither is significant. On MAE, both are significantly worse: OLS by 2.5 percent, p 0.034, and ARIMA by 4.7 percent, p 0.003. The Diebold-Mariano test takes the daily gap in losses, and asks if its average differs from zero. The MAE gaps are too consistent to be luck, and they go against the models. The RMSE gaps are not significant, because a few storm days dominate squared errors. This fits an efficient market: past prices don’t predict tomorrow’s gas price.

### Slide 8: race 2 result (Aditya)

Race two: GARCH edges ahead at one day, but not significantly. Its QLIKE is 5.10, against 5.21 for the 21-day variance, p 0.23, and 5.16 for EWMA, p 0.67. At five days, both benchmarks are narrowly ahead. Why? GARCH’s persistence is about one, so after a spike its forecast stays high, and over-predicts once markets calm down. And squared returns are a noisy measure of true volatility, which makes any test weak.

### Slide 9: robustness (Aditya)

Without Winter Storm Fern, the zero forecast’s RMSE falls from 10.72 to 8.16, but not one verdict changes. We kept the 2024 and 2025 spikes. Removing them after seeing the results would be cherry-picking.

### Slide 10: limits (Muni)

What didn’t work. Our first app was too plain, so we rebuilt it as a trading terminal. Windows security blocked our libraries, so we changed how every tool starts. And price spikes dominate squared errors. Our limits. The dollar index is published with a lag. We run many tests, so one p-value below 0.05 can be luck. And OLS against zero is a nested comparison, where the Clark-West test is better suited. With more time, we’d add weather and storage data, intraday volatility, and a model confidence set.

### Slide 11: close (all four in frame)

**Arnaav:** So, can a model beat doing nothing?

**Aditya:** For gas returns, no. Doing nothing wins.

**David:** For volatility, GARCH is a little ahead, but not significantly.

**Muni:** And every number you saw comes back with one command: python reproduce dot py. Thanks for watching.

## Recording in the One Button Studio

The studio is room S125, booked on URooms like the Heaney rooms. First-time users should ask the Business eLearning team (business.elearning@ucd.ie) for an orientation. At that orientation, confirm the one thing this plan depends on: whether the studio can record a laptop screen together with the camera. If it cannot, record the screen separately with OBS on the laptop and combine both in Clipchamp.

### Before the day

- [ ] Book S125 on URooms for 2 hours (one take is about 10 minutes; plan for three or four)
- [ ] Request the orientation and ask how to connect a laptop (HDMI or USB-C adapter)
- [ ] Each person rehearses their part twice with a timer; cut words if over time
- [ ] Print the script, one copy each
- [ ] Bring a USB stick (at least 4 GB) to take the recording away

### Laptop setup (David’s laptop drives both tabs)

- [ ] `git pull`, then start the app: `python -m streamlit run app.py`
- [ ] Open the app once and click through every page, so first-load delays happen before recording
- [ ] Check Race replay: Play must start the race
- [ ] Open the slide deck (`presentation/index.html`) as tab 1 and the app as tab 2 of the same browser; press F11 for full screen
- [ ] Browser zoom 110–125%, bookmarks bar hidden, all other tabs closed, notifications off (Windows Focus mode)
- [ ] Sidebar set to 680 days, horizon 1, 21-day benchmark, Fern included

### During the take

- Muni sits at the laptop for slides; David takes over the keyboard for the demo. Speakers look at the camera, not the screen.
- Switch **with Ctrl+1 (slides) and Ctrl+2 (app)**. Move the slides with the arrow keys.
- A stumble is fine: pause two seconds and repeat the sentence. It can be cut in editing.

### After the take

- Trim to under 10:00 in Clipchamp, export 1080p mp4 under 500 MB.
- Name it with the four surnames as Brightspace lists them, joined by underscores.
- Upload to Brightspace and the Google Drive folder, then open both uploads to check they play.
