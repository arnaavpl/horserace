# Design guide: Henry Hub forecasting horserace

Visual and wording rules for the Streamlit app. Content and numbers come from docs/spec.md.
Reader: a finance lecturer marking the project, who wants the result, the evidence and the method, in that order.

## 1. Style direction

The app reads like a printed energy research note: warm paper background, dark ink, thin rules and no boxes.
Tables and charts carry the page, and text is limited to a question, a verdict and captions that state source and units.
Every colour, line style and bold word has a fixed meaning, so nothing is there for decoration.
Three parts make it more engaging, and all three use only numbers from `src/evaluation.py` and the cache: one animated
"Race replay" chart, a strip of three headlines on the Race card, and the "Beat the model" game page.

## 2. Palette

| Role | Colour | Contrast on #F7F5F0 | Use |
|---|---|---|---|
| Background | #F7F5F0 | - | Page and charts |
| Panel (existing theme) | #EDEAE3 | - | Sidebar only |
| Text | #1C1C1C | 15.6 | Text, table header rules, realised values in charts |
| Amber | #C8820A | 2.9 | Model lines only (OLS, GARCH). **Never text** |
| Dark amber | #7A4B00 | 6.8 | ARIMA line; amber wherever text is needed |
| Slate | #5B6770 | 5.3 | Benchmarks, captions, event labels |
| Green (supporting) | #2F6B4A | 5.8 | Text of a significant win only |
| Red (supporting) | #9B3A32 | 6.3 | Text of a significant loss only |
| Rule (supporting, already the chart grid) | #E2DED5 | 1.2 | Row rules and gridlines; decorative |

- WCAG AA needs 4.5 for text and 3.0 for meaningful graphics. All text colours pass, also on the sidebar (4.8 or more).
- Amber lines narrowly miss 3.0. So amber lines are at least 2 px wide, always named in a legend, and the results
  they show are also in a table.
- Green and red never appear in charts, because there they could be mistaken for price moves.
- Light theme only. No other colours, tints or gradients. The Fern band is slate at 12% opacity.

## 3. Type

IBM Plex Sans for words, IBM Plex Mono for numbers in tables. Its digits all have the same width, so decimals line up.

| Element | Font | Size | Weight | Line height |
|---|---|---|---|---|
| Page title | Sans | 28 px | 600 | 1.2 |
| Section heading | Sans | 19 px | 600 | 1.3 |
| Headline strip (Race card only) | Sans | 24 px | 600 | 1.25 |
| Body and verdict | Sans | 16 px | 400 | 1.5 |
| Table numbers | Mono | 13 px | 400 | 1.4 |
| Table words and headers | Sans | 13 px | 400; headers 600 | 1.4 |
| Caption | Sans | 14 px, slate | 400 | 1.5 |
| Chart text | Sans | 13 px; event labels 10 px | 400 | - |

Two heading levels at most; the headline strip is bold text, not a heading. No all-caps and no letter-spacing.

## 4. Spacing and layout

- `layout="wide"`, with content capped at 1120 px and aligned left beside the sidebar. Text lines are at most 72 characters.
- Spacing steps: 4, 8, 16, 32 px. 32 px above a section heading, 8 px below it, 4 px between a chart and its caption.
- One column by default. Two equal columns only for a matched pair, such as the WTI and dollar panels.
- Sections are separated by space. A thin rule appears only under the page title and above and below the headline strip.
- The headline strip has three equal columns without boxes, fills or icons. It is the only use of three columns.
- Sidebar, same order on every page: page links, evaluation days, horizon, variance benchmark, Fern toggle.
- On narrow screens columns stack, and wide tables scroll sideways inside their own area.
- `static/app.css` holds only the width cap, spacing, headings, headline strip and tables. It has at most
  100 lines, has a comment per block and hides nothing. Fonts and colours stay in `.streamlit/config.toml` wherever that file supports them.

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
**Place | Forecast | Final lead | DM\* | p-value | Verdict**

- The verdict is "significantly ahead", "ahead but not significant", "behind but not significant" or "significantly
  behind". Only the significant ones are green or red. Leads have 1 decimal and their unit in the header.

## 6. Charts

All charts:
- Template and `LINES` from `src/plots.py`, shown with `theme=None`. Axis titles state units. No chart title, because
  the section heading does that job.
- Models solid, primary benchmark dashed, secondary benchmark dotted. Realised values use the text colour.
- Legend above the plot, in the same order as the table. At most five series.
- `add_events` is called last. A caption underneath gives source, units, horizon and sample.
- Height 380 px for a main chart and 240 px for a small panel. No range-slider strip, pie, gauge or 3D.
- Only the Race replay is animated. It starts when the reader presses Play, never by itself.

| Chart | Rules |
|---|---|
| Forecast vs realised | Realised returns as thin text-colour lines at 1 px, with OLS, ARIMA and zero on top. Opens on the last 120 days, with the y-axis fitted to them; the reader can zoom out. Caption notes that forecasts are much smaller than realised moves. |
| Cumulative loss differential | Three lines: OLS vs zero (amber, solid), ARIMA vs zero (dark amber, solid), OLS vs ARIMA (text colour, dash-dot). Zero line in slate. Caption: "a line going down means the model is winning". Squared error, in %². |
| Cumulative QLIKE differential | GARCH against each benchmark. Each line takes its benchmark's dash but the model's amber. Same caption. The Fern window is shaded and labelled; when it is excluded, the caption says so. |
| Volatility vs absolute returns | Absolute returns as light slate bars behind; GARCH and both benchmarks as lines. All in % per day. The caption says that forecast volatility is the square root of forecast variance. |
| Price with events | Log scale with ticks at round prices (2, 5, 10, 20, 30 USD/MMBtu). One text-colour line and all seven event lines, labelled. |
| Race replay | One horizontal lane per runner in its `LINES` style. Position is the cumulative loss lead over the benchmark (minus `cumulative_gap`), so right is ahead. Dashed slate line at zero labelled "benchmark". 60 frames of 0.2 seconds, Play and Pause buttons and a date slider. The x-axis is fixed for the whole race. An event name appears for about one second when the replay passes its date. Height 440 px, to fit the controls. In Race 2 the sidebar's variance benchmark is the finish line, and the other one runs against GARCH. |
| Game round | Last 60 prices as a text-colour line above daily returns as slate bars, up to the origin only. The reveal adds one dotted step and one text-colour bar. The x-axis does not move. No event lines, because they would be hints. |
| Returns panels | Henry Hub at full width; WTI and dollar side by side below, with event lines but no labels. Each has its own y-axis, and the caption says the scales differ. |

## 7. Pages

1. **Race card.** Title, headline strip (Race 1, Race 2, days raced; each with a one-line explanation), one-sentence
   question, then mean race: verdict and scoreboard. Then volatility race: verdict and
   scoreboard. Source caption. No charts, so the answer fits on about one screen.
2. **Race replay.** Race selector (Race 1 squared or absolute loss: OLS, ARIMA and rolling mean against the zero forecast;
   Race 2 QLIKE: GARCH and the other variance benchmark against the one selected in the sidebar), animated chart, final
   standings table. If a runner is further behind than another but only the closer one is significantly behind, a caption
   explains why; otherwise one line says that a lead is not a significant win.
3. **Data.** Price with events, Henry Hub returns, WTI and dollar pair, summary statistics table, then one sentence on
   no-price and forward-filled days.
4. **Models.** For each of OLS, ARIMA and GARCH: equation, one line on settings. Then diagnostics as four small tables,
   each with a one-line reading, marked as descriptive.
5. **Mean race.** Verdict, forecast vs realised, cumulative loss differential, full table, hit rates (h=1 only; at h=5 a
   sentence explains why there is no table).
6. **Volatility race.** Verdict, volatility vs absolute returns, cumulative QLIKE differential, full table.
7. **Method.** Timeline of the three windows, DM formula, then a two-column table of design choice and reason.
8. **Beat the model.** Ten rounds on past days, in date order, so that no chart shows the answer to a later round.
   Storm toggle and "New match" button, then the round: chart, two radio questions (Up or Down; Calm, Normal or Wild) and
   "Reveal". GARCH calls the regime with the highest probability under a normal distribution with mean 0 and its variance
   forecast, with the player's limits; a note says that the normal is an approximation. The reveal is one sentence and a table of every call. Then the scoreboard, after round 10 the summary, name
   field and leaderboard, and last the models' real hit rates. Plain tables and text only: no score animation, medals,
   coloured results or icons. "You beat 2 of 4 models" compares like for like (direction with direction, regime with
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

- Headline number cards (the headline strip is sentences between thin rules, not cards), `st.metric` rows, pill badges, icons, coloured call-out boxes, shadows, rounded cards.
- Gradients, dark mode, background images, animations other than the Race replay, balloons, confetti.
- Trophies, medals or "winner" labels: most differences here are not significant. A place in the final standings is not a win.
- Green and red for anything except a significant win or loss.
- Tabs or expanders that hide a result needed to judge the claim.
- Two y-axes on one chart, shortened axes without a note, charts without a source caption.
- Sales words such as "powerful", "insights", "unlock" and "seamless".
- CSS that hides or rebuilds Streamlit's own parts.
