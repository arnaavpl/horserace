# Design guide: Henry Hub forecasting horserace

Visual and wording rules for the Streamlit app. Content and numbers come from docs/spec.md.
Reader: a finance lecturer marking the project, who wants the result, the evidence and the method, in that order.

## 1. Style direction: "the energy desk"

Gas, oil and the dollar are the three characters of the site, each with its own symbol and colour. A dark trading-desk
masthead with the real prices sits above a warm paper page. The races look like a racetrack and the game looks like an
arcade scoreboard. Tables, charts and captions stay as plain and dense as in a printed research note, because that is
where the evidence is. "The energy desk" is only the name of this direction: the site is called "The Henry Hub Horserace".

Every colour, line style and symbol has a fixed meaning. Every number comes from `src/data.py`, `src/evaluation.py` or
the cache; the drawings in `src/brand.py` calculate nothing.

## 2. Palette

| Role | Colour | Contrast | Use |
|---|---|---|---|
| Paper | #F7F5F0 | - | Page and charts |
| Panel | #EDEAE3 | - | Sidebar only |
| Text | #1C1C1C | 15.6 | Text, table header rules, realised values in charts |
| Ink | #14212B | 15.0 (paper on it) | Masthead, scoreboard, number plates, track rails, slider and other controls |
| Storm | #241C4A | 14.4 (paper on it) | Scoreboard in Storm mode |
| Gas blue | #1D4ED8 | 6.2 | Henry Hub on paper; #8DB8FF on ink (8.1) |
| Oil plum | #7A2E8E | 7.4 | WTI on paper; #DDA6EE on ink (8.4) |
| Dollar teal | #00707A | 5.4 | Dollar index on paper; #74D6D0 on ink (9.6) |
| Amber | #C8820A | 2.9 | Model lines and runners (OLS, GARCH). **Never text** on paper; #F2B33D on ink (8.8) |
| Dark amber | #7A4B00 | 6.8 | ARIMA; #D99A4E on ink (6.8) |
| Slate | #5B6770 | 5.3 | Benchmarks, captions; #AEBBC4 on ink (8.4) |
| Track sand | #E9DFCB to #E1D4BB | 12.9 (text on it) | Race lanes; no slate text on it (4.4) |
| Green, red | #2F6B4A, #9B3A32 | 5.8, 6.3 | Text of a significant win or loss only |
| Rule | #E2DED5 | 1.2 | Row rules and gridlines; decorative |

- WCAG AA needs 4.5 for text and 3.0 for meaningful graphics. `tests/test_brand.py` checks the colours used on ink.
- Asset colours never mark a model, and model colours never mark an asset.
- Amber lines narrowly miss 3.0. So amber lines are at least 2 px wide, always named in a legend, and the results
  they show are also in a table. Amber runners have an ink outline and an ink number (5.2).
- Green and red never appear in charts or in the ticker, where they could be mistaken for price moves. Ticker changes are
  white with an arrow and a sign.
- Gradients appear only in the masthead and the racetrack. Light theme only. The Fern band is slate at 12% opacity.

## 3. Type

IBM Plex Sans for words, IBM Plex Mono for numbers in tables, and IBM Plex Sans Condensed Bold for display text. All
files are self-hosted in `static/fonts`. Large sizes shrink with the screen width.

| Element | Font | Size | Weight | Line height |
|---|---|---|---|---|
| Page title | Condensed | 42 to 76 px | 700 | 1.0 |
| Site name in the masthead | Condensed | 34 to 52 px | 700 | 1.05 |
| Section heading, race result | Condensed | 28 to 44 px | 700 | 1.05 |
| Ticker values, lane names | Condensed | 20 to 28 px | 700 | 1.05 |
| Label above a section heading | Sans | 17 px | 600 | - |
| Body and verdict | Sans | 16 px | 400 | 1.5 |
| Table numbers | Mono | 13 px | 400 | 1.4 |
| Table words and headers | Sans | 13 px | 400; headers 600 | 1.4 |
| Caption | Sans | 14 px, slate | 400 | 1.5 |
| Chart text | Sans | 13 px | 400 | - |

Two heading levels at most. Above each section heading is a small label with its number on an ink plate, or with the
asset's symbol on the Data page. No all-caps.

## 4. Spacing and layout

- The masthead runs from edge to edge. The rest is capped at 1120 px and aligned left beside the sidebar. Text lines are
  about 75 characters, and captions about 80.
- Sections are separated by space: 40 px above a section label, 8 px below it, 4 px between a chart and its caption.
- One column by default. Two equal columns only for a matched pair, such as the WTI and dollar panels.
- Sidebar, same order on every page: page links, evaluation days, horizon, variance benchmark, Fern toggle.
- On narrow screens columns stack. Wide tables scroll sideways inside their own area, with a line that says so. Each
  formula has its own line.
- Styling lives in four places only: `.streamlit/config.toml` (fonts, page colours), `src/plots.py` (charts), `src/brand.py`
  (drawings and their HTML) and `static/app.css` (the rest; at most 250 lines, a comment per section, hides nothing).

## 5. Tables

Static tables (`st.table`), because every row should be visible without scrolling or sorting.

Scoreboard column order:
**Model | Benchmark | Loss | Model loss | Benchmark loss | Ratio | Reading | DM\* | p-value | Significant at 5%**

- Tables are as wide as their content, so labels stay near their numbers.
- Words align left, numbers align right, and each header aligns with its column.
- A 1 px text-colour rule sits above and below the header and under the last row. Rows have a thin light rule.
  No vertical lines, zebra stripes or rounded frames.
- Row padding is 4 px vertical and 8 px horizontal.
- Group rows by model and benchmark. The selected variance benchmark comes first.
- Decimals: losses and ratios 3, variance-RMSE 1, DM\* 2, p-values 3 ("<0.001" below that), hit rates 1 with %.
  Always show the minus sign, and use a thousands separator from 1,000.
- "Reading" uses the wording from `src/evaluation.py`: "better than benchmark" or "worse than benchmark".
- "Significant at 5%" says "yes" or "no". Only when it is "yes", the Reading and Significant cells turn green (model
  better) or red (model worse). The words carry the meaning without the colour. "No" rows stay in the text colour.
- Units go in the Loss column: "RMSE (%)", "MAE (%)", "Variance-RMSE (%²)", "QLIKE (no unit)".
- OLS vs ARIMA is labelled in words, since ARIMA is a rival there rather than a simple benchmark.

Final standings (Race replay), in finishing order, with the benchmark in its own row at 0:
**Place | Forecast | Verdict | Final lead | DM\* | p-value**

The verdict comes third so that it shows on a phone without scrolling.

- The verdict is "significantly ahead", "ahead but not significant", "behind but not significant" or "significantly
  behind". Only the significant ones are green or red. Leads have 1 decimal and their unit in the header.

## 6. Charts

All charts:
- Template and `LINES` from `src/plots.py`, shown with `theme=None`. Axis titles state units. No chart title, because
  the section heading does that job.
- Models solid, primary benchmark dashed, secondary benchmark dotted. Realised values use the text colour.
- Legend above the plot, in the same order as the table. At most five series.
- `add_events` is called last. Each event is a thin pole with a small numbered ink flag; its number is the same on every
  chart, its name shows on hover, and the caption lists the names. The flags stand above the plot, at two heights, so
  they cover neither the data nor each other.
- A caption underneath gives source, units, horizon and sample.
- Height 380 px for a main chart and 240 px for a small panel. No range-slider strip, pie, gauge or 3D.
- Only the Race replay is animated. It starts when the reader presses Play, never by itself.

| Chart | Rules |
|---|---|
| Forecast vs realised | Realised returns as thin text-colour lines at 1 px, with OLS, ARIMA and zero on top. Opens on the last 120 days, with the y-axis fitted to them; the reader can zoom out. Caption notes that forecasts are much smaller than realised moves. |
| Cumulative loss differential | Three lines: OLS vs zero (amber, solid), ARIMA vs zero (dark amber, solid), OLS vs ARIMA (text colour, dash-dot). Zero line in slate. Caption: "a line going down means the model is winning". Squared error, in %². |
| Cumulative QLIKE differential | GARCH against each benchmark. Each line takes its benchmark's dash but the model's amber. Same caption. The Fern window is shaded and labelled; when it is excluded, the caption says so. |
| Volatility vs absolute returns | Absolute returns as light slate bars behind; GARCH and both benchmarks as lines. All in % per day. The caption says that forecast volatility is the square root of forecast variance. |
| Price with events | Log scale with ticks at round prices (2, 5, 10, 20, 30 USD/MMBtu). One gas-blue line and all seven event flags. |
| Race replay | The racetrack of section 10: one sand lane per runner, a numbered marker in its model colour and a trail in its `LINES` style. Position is the cumulative loss lead over the benchmark (minus `cumulative_gap`), so right is ahead. Chequered post at zero, labelled "benchmark". 60 frames of 0.2 seconds, Play and Pause buttons and a date slider. The x-axis is fixed for the whole race. An event name appears for about one second when the replay passes its date. Height 520 px, to fit the controls. In Race 2 the sidebar's variance benchmark is the finish line, and the other one runs against GARCH. |
| Game round | Last 60 prices as a gas-blue line above daily returns as slate bars, up to the origin only. The reveal adds one dotted step and one text-colour bar. The x-axis does not move. No event lines, because they would be hints. |
| Returns panels | Each in its asset colour. Henry Hub at full width; WTI and dollar side by side below. Each has its own y-axis, and the caption says the scales differ. |

## 7. Pages

1. **Race card.** The title asks "Can a model beat doing nothing?" and one line says what doing nothing means, for the
   variance benchmark chosen in the sidebar. Then for each race: the headline result, one line of evidence, a still
   racetrack and the scoreboard. The Race 1 track shows each model's RMSE and MAE in percent of the zero forecast's, so it
   always agrees with the headline. The Race 2 track shows the total QLIKE lead. Source caption at the end.
2. **Race replay.** Race selector (Race 1 squared or absolute loss: OLS, ARIMA and rolling mean against the zero forecast;
   Race 2 QLIKE: GARCH and the other variance benchmark against the one selected in the sidebar), animated chart, final
   standings table. If a runner is further behind than another but only the closer one is significantly behind, a caption
   explains why; otherwise one line says that a lead is not a significant win.
3. **Data.** One section per asset, headed by its glyph and colour: Henry Hub (price with event flags, then returns), WTI
   and the dollar side by side (returns). Then the summary statistics table and one sentence on no-price and
   forward-filled days.
4. **Models.** For each of OLS, ARIMA and GARCH: equation, one line on settings. Then diagnostics as four small tables,
   each with a one-line reading, marked as descriptive.
5. **Mean race.** Headline result and verdict, forecast vs realised, cumulative loss differential, full table, hit
   rates (h=1 only; at h=5 a sentence explains why there is no table).
6. **Volatility race.** Headline result and verdict, volatility vs absolute returns, cumulative QLIKE differential,
   full table.
7. **Method.** Timeline of the three windows, DM formula, then a two-column table of design choice and reason.
8. **Beat the model.** Ten rounds on past days, in date order, so that no chart shows the answer to a later round.
   "New match" button and Storm toggle, scoreboard panel, then the round: chart, two questions (Up or Down; Calm, Normal or
   Wild) and "Reveal". GARCH calls the regime with the highest probability under a normal distribution with mean 0 and its variance
   forecast, with the player's limits; a note says that the normal is an approximation. The reveal is one sentence and a table of every call. Then the score table, after round 10 the summary, name
   field and leaderboard, and last the models' real hit rates. No score animation, medals or coloured results. "You beat 2 of 4 models" compares like for like (direction with direction, regime with
   GARCH's regime) and always comes with the sentence that ten rounds are too few to tell skill from luck.

Every page states the active settings under its title, for example: "680 evaluation days, 1 day ahead, full sample."

## 8. Wording

- Plain, sentence-case statements. No emojis, no "Welcome", no exclamation marks.
- A number always has its unit, and a ratio always has its reading.
- Verdicts come from the numbers. A model "beats" a benchmark only if its ratio is below 1 and p < 0.05.
  Say "worse" just as plainly, and never write "nearly significant". Not significant does not mean equal.
- Headlines follow the same rule. "The zero forecast wins" needs every model to be significantly worse on at least one
  loss and none significantly better. If only some models or one loss are significant, the headline names them. If
  nothing is significant it says "no significant winner".
- If two loss measures disagree, the verdict reports both.
- Example (680 days, h=1): "OLS does not beat the zero forecast: its MAE is 2.4% higher (p = 0.034), and its RMSE is
  3.0% higher but not significantly so (p = 0.191)."
- Example (680 days, h=1): "GARCH has a lower QLIKE than the 21-day variance, but the difference is not significant
  (p = 0.232)."
- Use the same names throughout: "zero forecast", "21-day variance", "EWMA 0.94", "Winter Storm Fern".
- Errors say what happened and give the exact command. They stay on the page and show no traceback.

## 9. Avoid

- Headline number cards, `st.metric` rows, pill badges, coloured call-out boxes, shadows, rounded cards.
- Symbols other than the three asset glyphs and the Storm mode bolt. A symbol always stands beside its name.
- Gradients outside the masthead and the racetrack, dark mode, photos, balloons, confetti.
- Motion other than the Race replay (started by the reader) and the masthead lines (drawn once, off under reduced motion).
- Trophies, medals or "winner" labels: most differences here are not significant. A place in the final standings is not a win.
- Green and red for anything except a significant win or loss.
- Tabs or expanders that hide a result needed to judge the claim.
- Two y-axes on one chart, shortened axes without a note, charts without a source caption.
- Sales words such as "powerful", "insights", "unlock" and "seamless".
- CSS that hides or rebuilds Streamlit's own parts.

## 10. The drawings

**Glyphs.** Three solid shapes on a 48-unit grid, drawn in code: a flame with an inner flame (gas), a barrel with two hoops
and a drop (oil), and a banknote with a round $ seal (dollar).

**Masthead**, on every page. The name "The Henry Hub Horserace", then the three real price paths from 2016 to 2026, each on
its own scale, uncovered once from left to right in 2.8 seconds. Below is the ticker: "Snapshot 30 Nov 2026", then glyph,
name, unit, last value and daily log return of each asset. It is drawn in `app.py` before the page runs, so it does not
replay when the page or a setting changes.

**Racetrack.** Sand lanes between two ink rails, with a chequered post at the benchmark. Runners are numbered discs in
model colours (1 OLS, 2 ARIMA, 3 rolling mean, 4 GARCH, 5 EWMA, 6 21-day variance) and keep their number everywhere. Each
lane ends with the lead and the verdict in words, so the result shows on a phone without scrolling.

**Arcade scoreboard.** An ink panel above the chart: the round number and ten squares (full for two points, half for one,
grey for none), then the score, the streak and each model's score in seven-segment digits. Direction and regime scores
are grouped separately, so the like-for-like comparison is visible. Storm mode changes the panel to storm violet with
still rain and a lightning bolt. Nothing flashes.

**How they are built.** `st.html` removes inline `<svg>`, so `src/brand.py` embeds each drawing as a base64 SVG image in
its HTML string. Animation lives in `static/app.css`, inside `prefers-reduced-motion: no-preference`, because inside an
SVG image that setting was ignored in testing.
