# Design guide: Henry Hub Horserace

Visual and wording rules for the Streamlit app. Content and numbers come from docs/spec.md.
Reader: a finance lecturer marking the project, who wants the result, the evidence and the method, in that order.

## 1. Identity: "dark trading terminal"

The app looks and works like a commercial market-data tool: a slim top bar, a quote ticker, a sidebar with grouped pages and
settings, and dense panels on a near-black page. Familiar controls, small type and exact numbers do the work. Decoration
is limited to the asset glyphs, the ticker sparklines and the racetrack.

Every number comes from `src/data.py`, `src/evaluation.py` or the cache. `src/brand.py` and `src/plots.py` only draw.

## 2. Palette

Contrast is measured on the page (#0B0F14) and on panels (#121821). WCAG AA needs 4.5 for text and 3.0 for controls and
graphics. `tests/test_brand.py` checks every pair.

| Role | Colour | Page | Panel | Use |
|---|---|---|---|---|
| Page | #0B0F14 | - | - | App background, table cells |
| Panel | #121821 | - | - | Panels, charts, inputs (secondary background) |
| Sidebar | #0E141B | - | - | Sidebar, top bar, table headers |
| Border | #1F2937 | 1.3 | 1.2 | Panel edges and gridlines; decorative |
| Control edge | #667387 | 4.0 | 3.7 | Edges of inputs, pills, toggles and unfilled progress steps; realised values in charts |
| Text | #E6EAF0 | 15.9 | 14.8 | Text, selected controls |
| Muted | #8B95A5 | 6.4 | 5.9 | Captions, axis text, all benchmarks |
| Henry Hub gas | #3BA3FF | 7.2 | 6.7 | Ticker, Data page, glyph, price line in the game |
| WTI oil | #FF8A3D | 8.2 | 7.6 | Ticker, Data page, glyph |
| US dollar index | #2FD08A | 9.6 | 8.9 | Ticker, Data page, glyph |
| OLS | #F2DC4B | 13.9 | 12.9 | Lines, runners, game score |
| ARIMA | #C58CFF | 7.8 | 7.2 | Lines, runners, game score |
| GARCH | #FF5FA8 | 6.9 | 6.4 | Lines, runners, game score |
| Win | #22C55E | 8.4 | 7.8 | Text of a significant win; rises in the ticker |
| Loss, alert | #EF4444 | 5.1 | 4.7 | Text of a significant loss; falls in the ticker; Storm mode edge |
| Storm panel | #2A1418 | - | - | Scoreboard background in Storm mode; every text colour above is at least 4.5 on it |

- Asset colours never mark a model, and model colours never mark an asset. The Data page and the ticker have no models.
- The three model colours were checked with a colour-vision simulation: the closest pair differs by 13.1 (target 8) and by
  16.3 in normal vision (floor 15). Under red-green colour blindness ARIMA violet looks like gas blue. The two never
  share a chart, and every line and runner is also named.
- Green and red appear only beside the word "significant" or beside a signed ticker change with an arrow. Never alone and
  never in a chart.
- The accent for selected controls is the text colour, so that no control looks like an asset or a model.
- Dark theme only. No gradients.

## 3. Type

Geist for words and Geist Mono for numbers, both variable fonts (SIL Open Font License, official release 1.10.0 of
github.com/vercel/geist-font), self-hosted in `static/fonts`.

The theme font is called "Geist Data". It is Geist, with the digits, the percent sign and the minus sign taken from Geist
Mono. Every number in text, tables, controls and charts is therefore in Geist Mono, where all digits have the same width.

| Element | Size | Weight |
|---|---|---|
| Page title | 28 px | 600 |
| Panel heading, race result | 20 px | 600 |
| Metric value | 22 px | 600 |
| Body | 15 px | 400 |
| Table, chart text, caption | 13 px | 400 |
| Panel label | 12 px, uppercase, 0.06em spacing, muted | 600 |
| Game score | 72 px Geist Mono | 600 |

Sizes are fixed, not scaled with the window. Uppercase is used for panel labels and ticker codes only.

## 4. Layout

- **Top bar**, 56 px, always visible: the mark (a small track of three lanes ending at a chequered post) and the wordmark.
- **Ticker**, under it: "Snapshot 30 Nov 2026", then a chip each for HH, WTI and USD with glyph, code, last value, daily log
  return with an arrow, and a sparkline of the last 60 trading days.
- **Sidebar**: pages in four groups (Results, Analysis, About, Play) with Material icons, then "Race settings". Every
  setting has a help text.
- **Panels**: `st.container(border=True)` with a panel label, 16 px padding and 8 px radius. Panels are never nested.
- Spacing scale 8, 16, 24, 32. Panels are 16 px apart. Content is at most 1440 px wide.
- Two panels share a row only if both stay readable at half width. On phones everything stacks.
- Controls are pills: tabs, segmented controls and buttons. Targets are at least 36 px high, 44 px in the game.
- Styling lives in four places: `.streamlit/config.toml` first, then `src/plots.py`, `src/brand.py` and `static/app.css`
  (at most 250 lines, hides nothing of Streamlit's). New CSS targets `st-key-<key>` classes.

## 5. Tables

`st.dataframe` with the index hidden, the name column pinned and a text alternative.

Scoreboard columns: **Model | Benchmark | Verdict | Loss | Model loss | Benchmark loss | Ratio | Reading | DM\* | p-value**

- Verdict is "significantly better", "significantly worse" or "not significant". It depends only on the returned p-value (below
  0.05) and the returned ratio. Only significant verdicts are green or red.
- Reading is the wording of `src/evaluation.py`: "better than benchmark" or "worse than benchmark".
- Three decimals for every loss, ratio, lead, statistic and p-value, "<0.001" below that, percentages with one, counts with none.
- Rounding is for display only: cells keep the exact value.
- Standings (Race replay): Place | Forecast | Verdict | Final lead | DM\* | p-value.
- One exception: the design choices on the Method page are sentences, so they use `st.table`, which wraps its text.

## 6. Charts

- One template in `src/plots.py`, shown with `theme=None` and `config=PLOTLY_CONFIG` (no toolbar).
- Background #121821, grid #1F2937, axis text #8B95A5, dark hover box. Every axis has a title, with its unit.
- Models solid, 2 px. Primary benchmark dashed, secondary dotted, both muted. Realised values in the control-edge grey (#667387, 3.7:1 on the panel, enough for graphics), 1 px, so that the coloured models read first.
- No glow: on daily data it blurs neighbouring lines.
- Event flags are numbered dark tags above the plot with a thin pole. The number is the same on every chart, the name shows on
  hover, and the caption lists the names.
- A caption under every chart gives source, horizon and sample. No chart title: the panel says what it is.
- The x-axis of the replay is fixed for the whole race. The reader starts it; it never plays by itself.

## 7. Pages

1. **Race card.** Title, what doing nothing means, then a row of four metrics: race 1 result, race 2 result, days raced and
   horizon. Then one panel per race: headline, evidence, still racetrack, scoreboard.
2. **Race replay.** Race selector and animated track in one panel, final standings in the next.
3. **Data.** Gas price and returns, oil and dollar side by side, summary statistics, missing days.
4. **Models.** One panel per model with its equation, then four diagnostics in a grid, marked as descriptive.
5. **Mean race** and 6. **Volatility race.** Verdict, forecasts, race so far, full results, average losses.
7. **Method.** Timeline, Diebold-Mariano test, design choices, limits.
8. **Beat the model.** Terminal scoreboard (score, streak, rivals, ten progress steps), then the round. Storm mode tints the
   scoreboard with the alert colour. Nothing flashes.

Every page states the active settings under its title.

## 8. Racetrack

Dark lanes divided by thin lines, a chequered finish line at the benchmark, and numbered runners in model colours
(1 OLS, 2 ARIMA, 3 rolling mean, 4 GARCH, 5 EWMA, 6 21-day variance). Right of the line is ahead. Each lane ends with the
lead and the verdict in words.

## 9. Motion

One moment: the ticker sparklines are drawn once in 0.9 seconds. It is off under `prefers-reduced-motion`. The race replay
moves only after the reader presses Play.

## 10. Wording

- Plain, sentence-case statements. No "Welcome", no exclamation marks, no sales words.
- A number always has its unit, and a ratio always has its reading.
- A model "beats" a benchmark only if its ratio is below 1 and p < 0.05. Say "worse" just as plainly. Never write "nearly
  significant". Not significant does not mean equal.
- "The zero forecast wins" needs every model to be significantly worse on at least one loss and none significantly better.
- If two loss measures disagree, the verdict reports both.
- Errors say what happened and give the exact command.

## 11. Do not

- Use emojis, balloons, medals, trophies or "winner" badges.
- Use gradients, glass, glows, drop shadows or background textures.
- Use light panels, or any colour outside section 2.
- Use green or red without the word or sign that carries the meaning.
- Use asset colours for models, or model colours for assets or controls.
- Use two y-axes on one chart, shortened axes without a note, or charts without a source.
- Hide a result in a tab or an expander.
- Load fonts, icons or scripts from another site.
- Hide or rebuild Streamlit's own parts with CSS.

## 12. How the drawings are built

`st.html` removes inline `<svg>`, so `src/brand.py` embeds each drawing as a base64 SVG image. Animation is in
`static/app.css`, inside `prefers-reduced-motion: no-preference`, because inside an SVG image that setting is ignored.
