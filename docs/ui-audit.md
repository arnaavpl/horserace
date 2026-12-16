# UI audit: dark trading terminal (branch `ui-terminal`, commit e9dffcb)

Read-only audit by a design-engineer reviewer, 16 Dec 2026. No file other than this one was changed.

**Method.** `python scripts/shoot.py --label audit` (Chrome headless, 1440x900 and 390x844, full-page captures in
`shots/audit/`, not committed). Every capture of the Race card, Mean race and Beat the model was opened tile by tile.
The audit used the playbooks of `/impeccable audit` and `/impeccable critique`, run in one session rather than as two
sub-agents, because this session starts sub-agents only when asked (impeccable marks this as
`DEGRADED: single-context`). It also ran `impeccable detect` against the live app at both widths on the three pages,
computed contrast for every theme pair, and read the source (`src/ui.py`, `src/views.py`, `src/game_page.py`,
`src/brand.py`, `src/plots.py`, `static/app.css`, `.streamlit/config.toml`) and the tests that pin UI strings.

**Not seen in screenshots.** `shoot.py` captures only the opening state of each page. The revealed round, the
"Match over" state, the name form and the leaderboard were audited from `src/game_page.py` and `tests/test_game.py`.
Hover and keyboard focus were not exercised.

**Timing** (`shots/audit/timing.txt`): cold start 3.00 s, rerun after a horizon change 0.11 s. **Console:** only
Streamlit's own 404s for `/<page>/_stcore/health` and `/host-config` on sub-path URLs. These are benign retries, and
the app works.

**Hard constraints the fixes respect:**
- Protected modules (`src/evaluation.py`, `src/engine.py`, `src/data.py`, `reproduce.py`) and test assertions stay
  untouched.
- File budgets: `src/plots.py` 300/300 lines, `src/ui.py` 299, `src/views.py` 298, `static/app.css` 160/250. Every fix
  below is line-neutral or says where to save a line.
- Strings pinned by tests (do not change): the race headlines (`tests/test_app.py:71-113`), the numbered event-flag key
  (`tests/test_plots.py:34`), the `Reading` column (`tests/test_app.py:42`), two dataframes on the Race card
  (`tests/test_app.py:30`), `Henry Hub <b>Horserace</b>` and `30 Nov 2026` (`tests/test_brand.py:33`),
  `<p>Your score</p><b>N</b>` and `Round N of 10` (`tests/test_game.py`), and the game chart's x-range not moving on
  reveal (`tests/test_game.py:44`).

---

## 1. Score matrix

0-3 broken, 4-6 default Streamlit, 7-8 polished, 9-10 indistinguishable from a professional fintech product. The shell
has no tables, so its total is re-weighted over the other 11 categories.

| Category | Weight | App shell | Race card | Mean race | Beat the model |
|---|---:|---:|---:|---:|---:|
| Identity and first impression | 8% | 8 | 8 | 7 | 7 |
| Hierarchy and layout | 10% | 7 | 6 | 6 | 5 |
| Typography and numerals | 9% | 7 | 7 | 7 | 7 |
| Colour and contrast | 8% | 8 | 7 | 6 | 7 |
| Spacing and component consistency | 7% | 7 | 7 | 6 | 6 |
| Chart quality | 12% | 7 | 7 | 6 | 6 |
| Scoreboard and tables | 12% | n/a | 6 | 6 | 6 |
| Interactivity and controls | 10% | 7 | 6 | 6 | 6 |
| System status, feedback, performance | 8% | 8 | 8 | 8 | 6 |
| Responsive / mobile | 6% | 6 | 6 | 6 | 6 |
| Accessibility (WCAG 2.2 AA) | 5% | 7 | 7 | 6 | 6 |
| Copy and onboarding | 5% | 6 | 6 | 7 | 5 |
| **Weighted score** | | **7.15** | **6.73** | **6.38** | **6.10** |

**Weighted total (mean of the four): 6.59 / 10.** The app is polished at the shell level. Each page still carries
default-Streamlit habits that a fintech reviewer notices at once: a KPI-card row, an eyebrow label over every heading,
three-decimal tables, chart titles that only describe, and a game whose task sits below the fold.

**Heuristics (impeccable critique, whole app, 0-4):** status 3, real-world match 3, user control 3, consistency 2,
error prevention 3, recognition over recall 2, flexibility 2, minimalist design 2, error recovery 3 (the missing-cache
and leaderboard errors name the exact fix), help 3. **Total 26/40, Acceptable.**

**Design specificity verdict:** authored, not interchangeable. The chequered racetrack, the asset glyphs with identity
colours, the terminal ticker and the numbered runners belong to this product. What drags it toward template is the
panel scaffolding: an uppercase kicker plus an h2 plus a bordered card, repeated on every section.

**Detector (`impeccable detect`, 6 URL scans):**
- `kicker-above-heading` on every panel of all three pages: valid, see F15.
- `nested-cards` on the racetrack: valid, P3 (F25).
- `repeating-stripes-gradient`: false positive. This is the chequered finish post, which CLAUDE.md allows.
- `ai-color-palette` on ARIMA violet `#C58CFF`: advisory only, since the model colours are fixed by docs/design.md.
  Keep it.
- `hover-layout-shift` on Streamlit's own skip link: Streamlit internals, out of bounds.
- `line-length` on the Mean race result: valid, see F23.
- `low-contrast #e6eaf0 on #e6eaf0` on two pages: unverified (F28).

**Contrast check (computed):**
- Muted `#8B95A5` is 5.89:1 on panel and 6.35:1 on page.
- Red `#EF4444` is 4.74:1 on panel and 4.61:1 on the Storm background.
- Edges `#667387` are 3.71:1 on panel, which passes the 3:1 rule for UI parts.
- White on the event flags is 4.81:1.
- Every pair passes AA.

---

## 2. Ranked findings

Rank = impact / (effort x risk), with P1=3, P2=2, P3=1; effort S=1, M=2; risk Low=1, Med=2. Screenshot references are
`shots/audit/<page>-<width>.png` with approximate full-page y-coordinates in CSS px.

| ID | Page / element | P | Category | What is wrong (evidence) | Why it matters | Exact fix (file, technique) | Risk | Effort | Verify |
|---|---|---|---|---|---|---|---|---|---|
| F01 | Race card / KPI row | P1 | Hierarchy | Four `st.metric` cards (Race 1, Race 2, Days raced, Horizon) at `race-card-1440` y≈258-340. At `race-card-390` y≈420-700 they stack into three rows and push the racetrack to the second screen. They repeat the panel headings, the settings caption and the sidebar. | CLAUDE.md bans KPI-card grids. Few: decoration and redundancy. On a phone the first screen holds no evidence. | `src/views.py:38-41`: delete the `kpis` container. The panel h2s already carry both headlines. `static/app.css:56-58,136`: delete the four `.st-key-kpis` rules. Frees 4 lines in views.py. | Low | S | `python scripts/shoot.py --label a1`: on `race-card-390` the Race 1 track starts above y≈700. `python -m pytest -q tests/test_app.py` |
| F02 | Beat the model / result + leaderboard | P1 | Copy | The heading "You beat {n} of 4 models" (`src/game_page.py:123`) and the leaderboard column "Models beaten" (`:151`) claim wins from 10 rounds with no test (code-only; state not in shots). | Guardrail: "Never claim a win unless p < 0.05." This is the one place the app breaks its own statistical promise. | `src/game_page.py:123`: change to `f"You outscored {beaten} of 4 models"`. `:151`: rename to `"Models outscored"`. Leave the body's "Ten rounds are too few to tell skill from luck" as is. No test pins these strings. | Low | S | Play 10 rounds (or `python -m pytest -q tests/test_game.py`). Then `grep -n "beat" src/game_page.py` shows no win claim. |
| F03 | Beat the model / first screen | P1 | Hierarchy | At `beat-the-model-1440` the scoreboard fills y≈340-555 (72 px hero "0"), the chart starts at y≈660, Up/Down sits at y≈1106 and Reveal at y≈1220. The task is below a 900 px fold. | The primary action is invisible on arrival. The page leads with an empty score. | `static/app.css` §7: `.arcade .you b` 72px→44px, `.arcade .streak b` 40px→32px, `.arcade .scores` `margin-top:24px`→`12px`. `src/plots.py:281`: `height=400`→`320` (same line). | Low | S | `shoot.py`: on `beat-the-model-1440` the Up/Down buttons sit above y=900. `tests/test_game.py` passes. |
| F04 | Race card + Mean race / scoreboard tables at phone width | P2 | Tables, Responsive | At `race-card-390` y≈1330-1545 and `mean-race-390` y≈2015-2245 only Model, Benchmark and Verdict are visible. Loss, Ratio and p-value need a sideways swipe. Verdict and Reading are 5 columns apart. | The two numbers that decide the race are off-screen on a phone. Verdict and Reading are read together. | `src/ui.py` `scoreboard_table` (`:146-152`): reorder the dict keys to Model, Loss, Ratio, p-value, Verdict, Reading, Benchmark, Model loss, Benchmark loss, DM\*, Significant at 5%. Tests read columns by name, so this is line-neutral. | Low | S | At `race-card-390`, Ratio is visible without a swipe. `python -m pytest -q tests/test_app.py` |
| F05 | Every scoreboard / loss table | P2 | Tables, Typography | Three decimals everywhere: "777.288", "794.466", "11.041", "5.593" (`race-card-1440` y≈1370-1475; `mean-race-1440` y≈1740-1905, y≈2140-2240). | Few's "excess precision". The reader cannot tell which digits matter. | `src/ui.py:156`: format Model loss and Benchmark loss as `"{:,.2f}"`, keep Ratio at `"{:.3f}"` and DM\* at `"{:.2f}"`. `src/views.py:222` and the volatility twin at `:258`: `precision=3`→`precision=2`. Display only; cells keep full precision. | Low | S | Visual check. `tests/test_app.py::test_race_card_equals_reproduce_exactly` still passes, because it compares raw values. |
| F06 | Beat the model / scoreboard before round 1 | P2 | System status | Nine zeros before any call: "0 / of 0 points", "Streak 0 / best 0", and You/OLS/ARIMA/Rolling mean/GARCH all 0 (`beat-the-model-1440` y≈400-530; `-390` y≈660-1010). | It reads as a finished or broken state and gives no next step. | `src/brand.py` `arcade`: when `not won`, replace the `.scores` grid with `<p>Make your first call below: up or down, and how big.</p>`. Keep the status line and the pips. `tests/test_brand.py:48` passes `won=[2]`, so it is unaffected. | Low | S | `shoot.py`: round 1 shows one sentence, not zeros. `python -m pytest -q tests/test_brand.py tests/test_game.py` |
| F07 | Beat the model / Calm-Normal-Wild | P2 | Interactivity | The size limits live only in the caption under the buttons: "Calm: up to 1.92%. Normal: up to 5.20%." (`beat-the-model-1440` y≈1185). | Recognition over recall: the player must remember two numbers while choosing. | `src/game_page.py:72`: add `format_func={"Calm": f"Calm ≤{low:.1f}%", "Normal": f"Normal ≤{high:.1f}%", "Wild": f"Wild >{high:.1f}%"}.get`. The option values stay "Calm/Normal/Wild", so `set_value("Wild")` in the tests still works. | Low | S | The buttons show the limits. `python -m pytest -q tests/test_game.py` |
| F08 | Beat the model / Reveal | P2 | System status | Reveal is a faint disabled pill with no reason given (`beat-the-model-1440` y≈1220-1262). | The player does not know that both calls are needed. | `src/game_page.py:75`: just before it, `if way is None or size is None: caption("Pick a direction and a size to reveal.")`. | Low | S | Visual check. `tests/test_game.py:129` still finds a disabled Reveal button. |
| F09 | Mean race / cumulative gap chart | P2 | Chart | "A line going down means the model is winning" (`mean-race-1440` y≈1545). Up means losing, against the race metaphor, and the meaning exists only in the caption. | The reader reads it backwards. Charts need context inside the chart (Few). | Keep the values (they come from `evaluation.cumulative_gap`, so no sign flip in the UI). `src/plots.py:142`: y-title → `"Squared-error gap, %² (up = model behind)"`. Same change in `qlike_gap_fig`. Line-neutral. | Low | S | Read the axis on `mean-race-1440` and `volatility-race-1440`. `python -m pytest -q tests/test_plots.py` |
| F10 | Mean race / chart titles | P2 | Chart, Copy | The titles describe instead of concluding: "Forecast and realised returns" (`mean-race-1440` y≈455) and "Who is ahead over time" (y≈1063). The takeaway hides in the caption ("Forecasts are much smaller than actual moves"). | FT Visual Vocabulary and Datawrapper: the title states the finding. | `src/views.py:208`: title → "Forecasts barely move; actual returns swing far more" (true for every slider setting). `:212`: → "Running gap: below zero, the model is ahead". Do the same at `:247` for the volatility race. | Low | S | Visual check. `tests/test_app.py::test_every_page_runs` |
| F11 | Mean race / forecast chart | P2 | Colour, Chart | Realised returns are the brightest ink (`TEXT #E6EAF0`, `mean-race-1440` y≈580-830). The OLS and ARIMA lines, the subject, look like noise around zero. The dashed grey zero forecast disappears into the zero line. | Datawrapper: grey for context, colour for the subject. | `src/plots.py:116`: `{"color": TEXT}`→`{"color": EDGE}` (3.71:1 on panel, which passes the 3:1 rule for graphics). One literal. | Low | S | `mean-race-1440`: the yellow and violet lines read first. `python -m pytest -q tests/test_plots.py` |
| F12 | Race card / Race 2 lanes | P2 | Chart, Copy | The lanes read "+77.3" and "+34.8" with no unit (`race-card-1440` y≈1165-1240). Race 1 lanes read "3.0% higher". | A bare number has no context (Few). The two tracks speak different languages. | `src/ui.py:282`: `"shown": f"{brand.signed(row['lead'], 1)} QLIKE"`. The caption below already says "Total QLIKE lead". | Low | S | Visual check. `python -m pytest -q tests/test_brand.py` |
| F13 | Race card / Race 1 panel | P2 | Copy | The Race 1 track and table carry no source line. The only source is at the end of Race 2 (`race-card-1440` y≈1512 versus Race 1 ending at y≈995). | CLAUDE.md: a source caption under every chart. | `src/views.py:49`: `show_table(..., TABLE_NOTE, ui.SOURCE, alt=...)`. `show_table` already accepts several notes. | Low | S | Visual check. `tests/test_app.py` (dataframe count stays 2) |
| F14 | Shell / ticker on phones | P2 | Responsive | At 390 px the ticker takes y≈70-205 on every page. With the title and caption, the first result starts at y≈420 (`race-card-390`, `mean-race-390`). | It costs a sixth of the first screen on every page. | `static/app.css` §8 (≤700px): `.ticker .spark { display: none; }` and `.ticker li { grid-template-columns: auto 1fr auto; }`, which puts code, value and change on one line. This styles the app's own markup only, no Streamlit internals. | Low | S | `shoot.py`: the ticker is ≤90 px tall on `*-390`. `tests/test_brand.py` (css ≤250 lines) |
| F15 | All pages / panel headers | P2 | Hierarchy, Identity | Every panel stacks an uppercase kicker over an h2 that restates it: RESULT / "The zero forecast wins", SCOREBOARD / "Full results", FORECASTS / "Forecast and realised returns". The detector flags `kicker-above-heading` on all 3 pages (`mean-race-1440` y≈240/275, y≈420/455, y≈810/845). | Two headings per section, plus a card, plus a border is the AI-template tell. It also costs about 24 px per panel. | `src/ui.py:114`: draw the label only when there is no title, or when the label carries an asset glyph or a race number: `if asset or not title or text.startswith("Race "):`. Panel keys are unchanged, so the CSS still applies. | Med | S | `shoot.py` on all 8 pages. Rerun `impeccable detect`: kicker hits drop to the Race card's two. `python -m pytest -q` |
| F16 | All tables / pinned name column | P2 | Tables | The pinned first column (Model, Forecast) renders in muted grey while the numbers are white (`race-card-1440` x≈320-393; `mean-race-1440` y≈2140-2240). | Inverted hierarchy: each row's identity is its faintest text. | `src/ui.py` `show_table` (`:165`): `style = style.map(lambda _: f"color: {plots.TEXT}", subset=[c for c in frame.columns if c in pins])`. Check in a browser that Streamlit applies Styler colour to pinned columns. If it does not, set `pinned=False` at widths over 700 px. `ui.py` reaches 300 lines; save one line by joining the two `cached_*` assignments. | Med | S | Visual check at both widths. `python -m pytest -q` |
| F17 | Mean race, Volatility race / event flags | P2 | Chart | The flags are bare numbers "6" and "7" (`mean-race-1440` y≈1130-1170), named only in the hover and the caption. The Race card's runners use the same numerals: 4 GARCH, 5 EWMA, and runner 6 is the 21-day variance (`src/plots.py:28`). Flag 6 and runner 6 collide. | Recognition over recall. The numerals carry two meanings across pages. | The numbers are pinned by `tests/test_plots.py:34`, so do not switch to letters. In `add_events` (`src/plots.py:73`) add a second annotation with the short name (e.g. "Fern", from the last word of `event.event`) to the right of the flag, **without** `hovertext`, so `flag_key` ignores it. `plots.py` is at 300 lines: save a line by merging the two `fig.add_shape` calls' argument lines. | Med | M | `shoot.py` at both widths: labels must not overlap at 390. `python -m pytest -q tests/test_plots.py` |
| F18 | Mean race / forecast chart window | P2 | Interactivity, A11y | "Opens on the last 120 days; double-click the chart to see all of them" (`mean-race-1440` y≈940). This is hidden, unavailable by keyboard, and conflicts with double-tap zoom on phones. | Nielsen: flexibility and discoverability. WCAG 2.1.1 (keyboard). | `src/plots.py:120-124` (`forecast_fig`): replace the manual range with `fig.update_xaxes(rangeselector={"buttons": [{"count": 6, "label": "6 months", "step": "month", "stepmode": "backward"}, {"step": "all", "label": "All"}]})`, keeping the y-range fit. Line budget: same count. Drop "double-click" from the caption at `src/views.py:209`. | Med | M | Click "All" at both widths. Check the y-range rescales. `python -m pytest -q` |
| F19 | Race card / Race 1 lane text | P3 | Copy | "3.0% higher" (`race-card-1440` y≈488): higher what? | The reader must infer "error". | `src/ui.py:274`: `'less' if lead > 0 else 'more'` + `" error"` → "3.0% more error". | Low | S | Visual check. |
| F20 | Shell / ticker label | P3 | Copy | "Snapshot 30 Nov 2026 / daily log return, last 60 days" (all shots y≈80-110) packs three meanings: the date, what the % is, and the sparkline window. | The first words on every page are ambiguous. | `src/brand.py:86`: `Close <b>30 Nov 2026</b><small>change: 1-day log return · line: {SPARK_DAYS} days</small>`. The pinned "30 Nov 2026" stays. | Low | S | `python -m pytest -q tests/test_brand.py` |
| F21 | Shell / wordmark | P3 | Identity | The top bar reads "Henry Hub **Horserace**". CLAUDE.md names the site "The Henry Hub Horserace". | Name consistency with the report and README. | `src/brand.py:56`: `The Henry Hub <b>Horserace</b>`. The test substring still matches. | Low | S | `python -m pytest -q tests/test_brand.py` |
| F22 | Beat the model / sidebar | P3 | Interactivity | Forecast horizon "5 days" and Variance benchmark stay live in the sidebar but do nothing on the game page (`beat-the-model-1440` y≈620-760). The intro sentence says so, but far from the controls. | Nielsen consistency: a control that does nothing. | `src/game_page.py` `_play`: `st.sidebar.caption`-style line via `ui.caption` inside `with st.sidebar:` saying "The game ignores horizon and variance benchmark." (2 lines). | Low | S | Visual check. |
| F23 | Mean race / Result panel | P3 | Copy, Hierarchy | A four-line paragraph with four percentages and four p-values. The detector measured about 103 characters per line (`mean-race-1440` y≈300-365). | It is a wall of numbers that the table below already holds. | `src/views.py:207`: `st.markdown(f"{...ols...}\n\n{...arima...}")`. One verdict per paragraph, no new code. | Low | S | Visual check. Rerun `impeccable detect`: the line-length hit is gone. |
| F24 | Mean race / "All four forecasts" | P3 | Spacing | A 3-column table fills about 45% of its card. The right half is empty, next to a fuller hit-rate card (`mean-race-1440` y≈2010-2300). | Unbalanced pair. | `src/views.py:220`: `st.columns([2, 3], gap="small")`. | Low | S | Visual check. |
| F25 | Race card / racetrack | P3 | Spacing | `.track` draws its own bordered, rounded box inside a bordered panel. The detector flags `nested-cards`. | Three border levels on one card. | `static/app.css` §6: `.track { border: 0; border-block: 1px solid var(--line); border-radius: 0; }`. | Low | S | Visual check. Rerun detect. |
| F26 | Beat the model / status line | P3 | Spacing | "Normal mode" at the right of the status line (`beat-the-model-1440` y≈368) repeats the toggle state. | It is noise in the normal state. Only Storm deserves the flag. | `src/brand.py` `arcade`: emit `<em>` only `if storm`. `tests/test_brand.py:49` only checks the storm class. | Low | S | `python -m pytest -q tests/test_brand.py` |
| F27 | Race card / racetrack for screen readers | P3 | A11y | The lane reads aloud as "OLS, RMSE 1 3.0% higher behind but not significant". The runner number is read as content. | Noise for screen-reader users. | `src/brand.py` `track`: `<b class="runner ..." aria-hidden="true">`. | Low | S | Check the HTML in the browser's accessibility tree. `tests/test_brand.py` |
| F28 | Mean race, Beat the model / detector contrast hit | P3 | A11y | The detector reports text `#e6eaf0` on `#e6eaf0` (selector `div.st-emotion-cache-1xtd94t > div > p`) at 1440 only. It is not visible in the screenshots and is likely a hidden Streamlit tooltip. | Must be verified, not assumed. | Open DevTools on `/mean-race` and find the element. If it is the selected segmented-control label (`primaryColor = #E6EAF0`), change `primaryColor` in `.streamlit/config.toml` and keep `tests/test_brand.py` contrast passing. If it is a hidden tooltip, record it as a false positive. | Low | S | Rerun `impeccable detect`. |
| F29 | Mean race / legends | P3 | Chart | Legends above the plot with a ~70 px dead band before the data (`mean-race-1440` y≈503-570, y≈1111-1170), and three or four series matched by colour. | Direct labels beat legends (Few, FT). | `src/plots.py`: one end-of-line annotation per series in `_line` (`xanchor="left"` at the last x). Needs about 3 lines, so save 3 elsewhere in plots.py first. | Med | M | `shoot.py` at both widths: labels must not collide. |
| F30 | All pages / numerals in prose | P3 | Typography | "Geist Data" puts Geist Mono digits into sentences: "p = 0.034", "680 evaluation days", with wide figures and slashed zeros (`race-card-1440` y≈230, y≈445). | Prose reads like code. Tables are the only place mono digits earn their width. | `static/app.css` §2: `[class*="st-key-panel-"] [data-testid="stMarkdownContainer"] { font-family: Geist, sans-serif; font-variant-numeric: tabular-nums; }`. Tables (canvas) keep Geist Data. Uses a data-testid, so confirm the CSS rule exception first. | Med | M | Visual check of captions against tables. |

Dropped or rewritten because of protected modules or pinned tests:
- "Zero forecast wins" → "wins on MAE only" was dropped: `tests/test_app.py:71,113` pin the headline, and the line
  below it already names MAE.
- Merging the Verdict and Reading columns was rewritten as reordering (F04), because `Reading` is pinned.
- Event flags as letters were rewritten as name labels (F17), because the numbers are pinned.
- Flipping the cumulative-gap sign was rewritten as an axis title (F09), because the values come from
  `src/evaluation.py`.

---

## 3. Batches

**Batch A, about 60 min: the race card, tables and game.** These are 10 S-items with low risk, one commit each, in
this order:
F01 → F05 → F04 → F13 → F12 → F02 → F03 → F06 → F07 → F08.
Run `python -m pytest -q` after F01, F04 and F03, and at the end. Take shots with `python scripts/shoot.py --label batch-a`.

**Batch A status (16 Dec 2026, shots in `shots/batchA/`, compared with `shots/terminal/` at 1440 and 390 px):**

| Item | Status | Note |
|---|---|---|
| F01 | SKIPPED | Team decision: the KPI row stays until the team decides. |
| F05 | DONE | Loss values 2 decimals, ratios 3 (OLS RMSE ratio still 1.030), DM\* 3, p-values unchanged. |
| F04 | DONE | Ratio and p-value are visible on a phone without a swipe. |
| F13 | DONE | Race 1 now has the source line. Race 2 also got the ratio note (ratio above 1 means worse). |
| F12 | DONE | Race 2 lanes read "+77.3 QLIKE". |
| F02 | DONE | "You outscored n of 4 models", column "Models outscored"; "a tie does not count". CSV field names unchanged. |
| F03 | DONE | Hero score 44 px, chart 320 px. Up and Down now sit at about y=950 at 1440 px, not y=900. |
| F06 | DONE | Round 1 shows one sentence instead of nine zeros. |
| F07 | DONE | Size buttons show their limits ("Calm ≤2.15%"), two decimals as in the caption. |
| F08 | DONE | "Pick a direction and a size to reveal." above the disabled Reveal. |
| Settings line | DONE | `ui.page_header` prints window, horizon, variance benchmark and Fern on every page, from `st.session_state` (horizon from `ctx.h`, so the game shows its fixed 1 day). |
| Formulas | DONE | `brand.equation` wraps each formula in `st.container(key="eq_...")`; `static/app.css` scrolls and left-aligns it. |
| Chart hover | DONE | `PLOTLY_CONFIG` was already the only config. Every chart now hovers with 2 decimals and a unit. |
| Table precision | DONE | Losses 2, ratios 3, DM\* and descriptive statistics 3, p-values as before. |

Not seen in screenshots: the revealed round, "Match over" state and the leaderboard (F02), and chart hover text.

**Batch B, about 60 min: charts, shell and polish.** In this order:
F09 → F10 → F11 → F15 → F16 → F14 → F19 → F20 → F21 → F23 → F26 → F28.
F15 and F16 are medium risk: shoot all 8 pages after each. Take shots with `python scripts/shoot.py --label batch-b`.

**Batch B status (16 Dec 2026, shots in `shots/batchB2/`, compared with `shots/batchA/`):**

| Item | Status | Note |
|---|---|---|
| F09 | DONE | Gap axes read "(up = model behind)". |
| F10 | DONE | Titles are built from `loss_table` (RMSE) and `standings` at the current settings, e.g. "Running gap: ARIMA behind but not significant, ...". No fixed claim. |
| F23 | DONE | One verdict per paragraph. Committed with F10. |
| F11 | DONE | Realised returns in #667387; docs/design.md updated (palette table and chart rules). |
| F14 | DONE | Ticker is about 70 px tall at 390 px; sparklines hidden on phones. |
| F15 | DONE | Panel label shows only with a glyph, a race number or no heading. |
| F16 | SKIPPED | Streamlit does not apply Styler colours to a pinned column (checked in `shots/batchB2/mean-race-1440.png`); the line was removed. |
| F19 | SKIPPED | `tests/test_app.py::test_racetrack_shows_the_scoreboard` pins "higher"/"lower"; assertions may not change. |
| F20, F21, F26 | DONE | Ticker label, "The Henry Hub Horserace", Normal mode no longer printed. |
| F28 | SKIPPED | Needs DevTools on a live page; not done. |
| page_header | DONE | `src/shell.py` holds `page_header(eyebrow, title, dek, ctx)`, `panel`, `caption`, `load_or_stop`; `ui.py` re-exports them. All 8 pages use it. |
| Loading text | DONE | Specific spinner text on the three slow cached loads. |
| Error state | DONE | `load_or_stop` gives a plain message, the command to run, and a "Technical details" expander. |
| Game | DONE | `_ask` is an `st.fragment`; `st.progress`; toasts for lock-in and streaks; one primary "Play again"; designed empty leaderboard. Scoring untouched. |
| Accessibility CSS | DONE | Focus ring in the design accent (the text colour), scroll padding under the top bar, reduced-motion guard. |
| Smoke test | DONE | `tests/test_ui_smoke.py` opens the app and all 8 pages. |

Not seen in screenshots: toasts, the "Play again" state, the empty leaderboard, the error state and spinner text.

**Backlog (not in either batch):** F17, F18, F29 (each needs line savings in `src/plots.py`), F22, F24, F25, F27, F30.

---

## 3b. Re-score after Batches A and B (16 Dec 2026)

Same rubric and weights as section 1, scored again from `shots/final/` and the source. These are the author's own
judgments, not an independent review, and the shell has no tables so it is re-weighted over 11 categories. Before → after:

| Category | Weight | Shell | Race card | Mean race | Beat the model |
|---|---:|---:|---:|---:|---:|
| Identity and first impression | 8% | 8 | 8 | 7 → 8 | 7 |
| Hierarchy and layout | 10% | 7 | 6 → 7 | 6 → 7 | 5 → 7 |
| Typography and numerals | 9% | 7 | 7 | 7 | 7 |
| Colour and contrast | 8% | 8 | 7 | 6 → 7 | 7 |
| Spacing and component consistency | 7% | 7 | 7 | 6 → 7 | 6 → 7 |
| Chart quality | 12% | 7 | 7 → 8 | 6 → 8 | 6 → 7 |
| Scoreboard and tables | 12% | n/a | 6 → 8 | 6 → 7 | 6 → 7 |
| Interactivity and controls | 10% | 7 → 8 | 6 | 6 | 6 → 8 |
| System status, feedback, performance | 8% | 8 → 9 | 8 | 8 → 9 | 6 → 8 |
| Responsive / mobile | 6% | 6 → 7 | 6 → 7 | 6 | 6 |
| Accessibility (WCAG 2.2 AA) | 5% | 7 → 8 | 7 | 6 → 7 | 6 → 7 |
| Copy and onboarding | 5% | 6 → 7 | 6 → 7 | 7 → 8 | 5 → 7 |
| **Weighted score** | | **7.15 → 7.53** | **6.73 → 7.30** | **6.38 → 7.25** | **6.10 → 7.12** |

**Mean of the four: 6.59 → 7.30 / 10.**

Final QA: 246 tests pass; the protected-module diff against `ui-baseline` is empty; `reproduce.py` still prints OLS RMSE
ratio 1.0302 and ARIMA MAE ratio 1.0473 (p 0.0032); a clean virtual environment passes the whole suite. No verdict claims a win unless p < 0.05, checked for h = 1 and 5, P = 250 and 820,
Fern on and off, both variance benchmarks. QA found one defect: Streamlit's usage beacon contacted webhooks.fivetran.com
from the browser, so `gatherUsageStats` is now false. Remaining requests to fonts.googleapis.com seen in the test browser
come from the browser extension, not from the app (the page source and Streamlit's loaded scripts contain no such address).
Console: only Streamlit's `_stcore` 404s on sub-path URLs.

## 4. Do-not list

- Do not edit `src/evaluation.py`, `src/engine.py`, `src/data.py`, `reproduce.py` or any test assertion. Before each
  commit, `git diff --stat ui-baseline -- src/evaluation.py src/engine.py src/data.py reproduce.py` must be empty.
- Do not compute anything in the UI: no sign flips, ratios or rounding of stored values. Change display formats only.
- Do not reword the race headlines, the flag numbers, `Reading`, `Henry Hub <b>Horserace</b>` or `Round N of 10`.
  Tests pin them.
- Do not push `src/plots.py`, `src/ui.py` or `src/views.py` past 300 lines. Save a line before adding one.
- Do not narrow the game chart's x-axis. The reserved day on the right is where the reveal lands, and
  `tests/test_game.py:44` checks it.
- Do not change the model colours (OLS yellow, ARIMA violet, GARCH pink) to silence the detector's
  "AI palette" advisory. docs/design.md fixes them, and they pass contrast.
- Do not remove the chequered finish post. It is the product's mark, and the detector's stripes warning is a false
  positive.
- Do not recolour the ticker's red and green. Each sits beside a sign and an arrow, as the terminal convention expects.
- Do not hide or restyle Streamlit internals (skip link, header, dataframe chrome). Target `st-key-*` classes.
- Do not add motion beyond the masthead sparklines and the Race replay, hover effects on cards, KPI cards, emojis,
  gradients outside the masthead and track, or any external font, script or CDN.
- Do not claim "beat", "wins" or "significant" anywhere without p < 0.05, the game included (F02).
