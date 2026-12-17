# AI use statement

## 1. Tools and scope of use

In accordance with University College Dublin academic integrity guidelines, we disclose our use of generative AI assistants during software engineering, verification, and drafting:

- **Claude (chat assistant, Opus 5.5):** used throughout for planning (specification, schedule, roles), explaining econometric concepts, cross-checking Gemini's suggestions, writing the prompts we gave Claude Code, reviewing Claude Code's output, checking report numbers against `reproduce.py`, and fixing this report's LaTeX source.
- **Claude Code (Sonnet 5.5 and Opus 5.5):** used to build the repository, wrappers around `statsmodels` and `arch`, the unit tests, the Streamlit interface and the figure and table exports. It also produced a first draft of this report (`report/draft.md`) from our exported results; we restructured that draft, checked every number against `reproduce.py`, and rewrote the interpretation in our own words.
- **Gemini:** used for the initial project analysis, econometric background checks, data calendar reconciliation and LaTeX formatting of the report.
- **Text checks:** a local script from the open-source `watermarks-remover` project scanned the report for hidden Unicode characters (none found; no text changed).

No AI tool is called inside `reproduce.py` or `app.py`; the entire codebase executes deterministically offline without API keys. All numerical outputs were verified directly against `python reproduce.py` and the automated test suite.

## 2. Full prompts and what we did with the output

Exact text from the Claude Code session logs. All times are UTC. The numbering matches Appendix B.2 of the report.

### 1. Specification (Claude Code, 2026-12-15 16:03:39 UTC)

```text
The design below is final. Do NOT run the brainstorming skill and do not ask design questions; stop only if you find a correctness error, and flag it clearly. Write two files:
1. docs/spec.md: the data columns and units, how forecast dates line up (origin t forecasts t+h), the cache layout, the exact list of numbers reproduce.py prints (including direction-of-change hit rates for OLS, ARIMA and the rolling-mean benchmark at h=1), and acceptance tests for each file.
2. docs/plan.md: small tasks of 30 minutes or less, each naming the one file it touches, its check, and its owner (A: models and engine; B: data and diagnostics; C: evaluation, reproduce.py, tests; D: app). Order: data, diagnostics, models, evaluation, engine and cache, reproduce and parity, app pages, polish, verification, and the optional "Call the move" page last.
Use test-first only for src/evaluation.py.

LOCKED DESIGN:
- Target: Henry Hub spot (FRED DHHNGSP), daily percent log returns. OLS regressors: lagged WTI return (DCOILWTICO), lagged Nominal Broad US Dollar Index return (DTWEXBGS), lagged Henry Hub return.
- Download all three from 2015-12-01 to 2026-11-30; after computing returns and lags, trim the sample to start 2016-01-04. Freeze the raw CSVs with a SHA-256 manifest.
- Calendar: Henry Hub trading days. Reindex WTI and USD price levels to it with ffill(limit=3), then compute returns, then lag. Never inner-join; never drop rows before differencing. WTI -36.98 on 2020-04-20: returns for 20 and 21 Apr 2020 NaN, lagged regressor imputed 0 with a flag.
- Rolling window 1,000 days, refit at every origin with warm starts. Evaluation length P: slider 250-820, default 680. Horizons h=1 and h=5.
- ARIMA(p,0,q) with constant, order chosen once by BIC (p,q<=3) on data before index T-820-5. GARCH(1,1) with Student-t, constant mean, on x100 returns; GJR-GARCH as a diagnostic only.
- h=5: OLS direct regression; ARIMA iterated; GARCH iterated 5-step-ahead daily variance; benchmarks flat; proxy y squared at t+5.
- Benchmarks: zero return (primary mean), rolling mean (secondary); rolling 21-day variance (primary variance), EWMA lambda 0.94 (secondary).
- Losses: RMSE, MAE, variance-RMSE, QLIKE = ln(s2) + y^2/s2. Loss ratios with "worse than benchmark" wording when above 1. DM tests: OLS vs zero, ARIMA vs zero, OLS vs ARIMA, GARCH vs rolling-21, GARCH vs EWMA; Newey-West variance with lag h-1, HLN correction, t(P-1) p-values.
- Ex-Fern sensitivity: also report results excluding 2026-01-20 to 2026-02-06.
- Data anchors the tests must check: HH 23.86 on 2021-02-17, HH 30.72 on 2026-01-23, WTI -36.98 on 2020-04-20, HH dates 2024-11-11 and 2025-10-13 present, no unflagged WTI return below -50%.
- Answer key the evaluation tests must reproduce: loss differences d = [0.5, -0.2, 0.3, 0.1, -0.4, 0.6, 0.2, -0.1, 0.4, 0.0]; for h=1: DM = 1.4564, HLN factor = 0.948683, DM* = 1.3817, p = 0.2004; for h=2: long-run variance = 0.04284, DM = 2.1390, DM* = 1.8150, p = 0.1029. QLIKE: (y=2, s2=4) -> 2.386294; (y=0, s2=4) -> 1.386294; (y=3, s2=1.5) -> 6.405465.
- Known mistakes to avoid (from an earlier AI plan): "excess kurtosis > 3" (correct is > 0); dropping the negative WTI row before differencing (creates a fake -72% return); inner-joining the series (deletes HH days); a December 2026 end date (no data yet).
```

**What we did with it:** We reviewed `docs/spec.md` and `docs/plan.md` against our design before any code was written; the specification is the reference for every later step.

### 2. Data (Claude Code, 2026-12-15 16:11:33 UTC)

```text
Do all of B's data tasks for src/data.py from docs/plan.md in this one session (this overrides the one-task-per-session rule). Follow docs/spec.md exactly. Download the three FRED series with cosd=2015-12-01 and coed=2026-11-30, freeze them with the SHA-256 manifest, build load_panel() with the Henry Hub calendar, ffill(limit=3) on price levels before returns, the WTI 20-21 Apr 2020 flag, and the trim to 2016-01-04. Write the data tests from the spec (anchors 23.86, 30.72, -36.98; HH dates 2024-11-11 and 2025-10-13 present; no unflagged WTI return below -50%). Run the download once, then python -m pytest -q and python -m ruff check . --fix.
```

**What we did with it:** We accepted the data layer only after its anchor prices and row counts matched our own spreadsheet check.

### 3. Evaluation and the Diebold-Mariano test (Claude Code, 2026-12-15 17:54:08 UTC)

```text
Use test-driven-development for src/evaluation.py only (plan tasks E1-E4, overrides the one-task rule). First write failing tests in tests/test_dm.py and tests/test_qlike.py: QLIKE = ln(s2) + y^2/s2 is finite when y = 0 and matches (y=2,s2=4) -> 2.386294, (y=0,s2=4) -> 1.386294, (y=3,s2=1.5) -> 6.405465; loss_ratio returns model/benchmark and the label "worse than benchmark" when above 1; dm_test(d, h) on d = [0.5, -0.2, 0.3, 0.1, -0.4, 0.6, 0.2, -0.1, 0.4, 0.0] gives DM = 1.4564, DM* = 1.3817, p = 0.2004 for h=1 and DM = 2.1390, DM* = 1.8150, p = 0.1029 for h=2; dm_test matches the statsmodels OLS-on-a-constant HAC t-statistic (Bartlett kernel, maxlags=h-1, no small-sample correction) to 1e-8 before the HLN factor; the HLN factor equals sqrt((P+1-2h+h(h-1)/P)/P); p-values come from t(P-1), two-sided; direction_hit_rate(actual, forecast) returns the share of days where the signs match and skips forecasts of exactly 0. Show me the tests and STOP.
```

**What we did with it:** The answer key in this prompt was computed by hand by the team; we checked the tests before any implementation was written.

### 4. Correcting the game (Claude Code, 2026-12-15 19:55:22 UTC)

```text
Change GARCH's regime call to the most likely regime under its own forecast distribution: using its 1-day variance forecast, compute P(|r| <= Calm limit), P(Calm limit < |r| <= Normal limit) and P(|r| > Normal limit) under a normal distribution with mean 0 and that variance (normal approximation, since the cache doesn't store the t degrees of freedom; say so in the page note), and call the regime with the highest probability. Use the same pre-origin thresholds as the player. Update the page note to explain this in one plain sentence, update docs/design.md, and add a test on a hand example. Report how the share of Calm/Normal/Wild calls changes at the default settings. Run python -m pytest -q and ruff, commit with "GARCH regime call: most likely regime" and push.
```

**What we did with it:** We wrote this prompt after noticing that the first version labelled most days "Wild" (see error 5 below).

### 5. User-interface audit (Claude Code, 2026-12-16 18:25:27 UTC)

```text
You are a principal design-engineer reviewing a production trading-analytics product before launch. READ-ONLY audit: do not modify any file except creating docs/ui-audit.md.
Run python scripts/shoot.py --label audit, then use /impeccable audit and /impeccable critique on the Race card, Mean race and Beat the model pages. Open every screenshot and inspect every element: top bar, ticker chips, sidebar controls, navigation, KPI panels, every table, every chart (titles as takeaways, axes with units, legends vs direct labels, hover, event flags), formulas, game controls, leaderboard, captions, spacing and alignment, at both widths.
Score each page plus the app shell 0-10 on 12 categories: identity and first impression 8%, hierarchy and layout 10%, typography and numerals 9%, colour and contrast 8%, spacing and component consistency 7%, chart quality 12%, scoreboard and tables 12%, interactivity and controls 10%, system status, feedback and performance 8%, responsive/mobile 6%, accessibility WCAG 2.2 AA 5%, copy and onboarding 5%. Anchors: 0-3 broken, 4-6 default Streamlit, 7-8 polished, 9-10 indistinguishable from a professional fintech product. Reference standards: Streamlit design best practices, Stephen Few's dashboard pitfalls (excess precision, missing context, decoration, overused colour), Datawrapper colour rules (grey for context, at most 7 colours), FT Visual Vocabulary, Refactoring UI spacing and type scales, Nielsen heuristics, WCAG 2.2 AA. Treat decorative motion on every section and hover effects on every card as AI-template tells.
Write docs/ui-audit.md: a score matrix with a weighted total; up to 40 ranked findings (ID, page/element, P0-P3, category, what is wrong citing the screenshot, why it matters, exact fix with file and technique, risk, effort S/M/L, how to verify), ranked by impact / (effort x risk); drop or rewrite any fix that touches protected modules; a split into Batch A (about 60 min) and Batch B (about 60 min); a do-not list. Commit only docs/ui-audit.md as "docs: ui audit (terminal)" and push. Then STOP and print the top 15 findings and the batch split.
```

**What we did with it:** We read the ranked findings and decided which to implement: we skipped one (keeping the KPI row), fixed the decimal rules ourselves (ratios keep three decimals so the Race card still shows 1.030), and required that the game never says a player "beat" a model.

### 6. Report figures and tables export (Claude Code, 2026-12-16 19:25:26 UTC)

```text
On main (git pull first). Build the complete report pack. Use only existing functions in src/ (plots.py, evaluation.py, diagnostics.py, engine.py, data.py) and the saved cache; no new calculations, never edit protected modules. If static PNG export needs kaleido, add it to requirements.txt pinned with ==; if it fails, use matplotlib for report figures only, from the same data, and tell me.

1. Write src/export.py, run by python reproduce.py --export-figures, saving PNGs at 2x into out/figures/ with a light print theme (white background, dark text, model colours darkened where needed for white). Settings P=680, h=1 unless stated. Figures, numbered in report order:
F1 Henry Hub price (log scale) with labelled events from docs/events.csv
F2 daily returns of HH, WTI, USD (three stacked panels)
F3 ACF of HH returns and squared returns (lags 1-20)
F4 out-of-sample design timeline (ARIMA selection data up to 2023-08-09, rolling 1,000-day window, evaluation window P=680 and max 820)
F5 forecast vs realised returns, last 120 evaluation days, h=1
F6 cumulative squared-error differential (OLS vs zero, ARIMA vs zero, OLS vs ARIMA), h=1
F7 cumulative absolute-error differential, same three pairs, h=1
F8 forecast variance (GARCH, 21-day, EWMA) vs squared returns, h=1
F9 cumulative QLIKE differential (GARCH vs 21-day and vs EWMA) with the Fern window shaded, h=1
F10 the same as F6 and F9 for h=5 (two files)
F11 pipeline diagram: FRED snapshot -> SHA-256 check -> data.py -> rolling engine -> saved forecasts -> evaluation.py -> app.py and reproduce.py

2. Tables into out/tables/ as CSV and LaTeX booktabs (and one combined out/tables/all_tables.md for pasting into Word):
T1 data sources (series, FRED ID, unit, range, rows, download date 15 Dec 2026)
T2 summary statistics of the three return series (mean, sd, skewness, excess kurtosis, min, max, Jarque-Bera p)
T3 diagnostics: ADF, Ljung-Box (10, 20) on returns and squared returns, ARCH-LM (10, 20)
T4 BIC grid for ARIMA(p,0,q), p,q 0-3, chosen order marked
T5 GARCH(1,1)-t and GJR-GARCH(1,1)-t estimates on the selection window (parameters, p-values, persistence, half-life)
T6 mean-race scoreboard h=1 and h=5 (RMSE, MAE, ratios, DM*, p, verdict in words)
T7 variance-race scoreboard h=1 and h=5
T8 ex-Fern sensitivity h=1 and h=5
T9 direction hit rates vs always-up
T10 data handling counts (99 HH blank days, WTI 21 and USD 44 forward-filled, 2 WTI imputed lags, 824 origins, 0 failed fits)

3. out/report_numbers.md: every number the report could quote, grouped by section, each with its source file, to 4 decimals. Include the events table with HH prices.

4. App screenshots: python scripts/shoot.py --label report at 1440, copy Race card, Race replay, Data, Models, Mean race, Volatility race, Method and Beat the model to out/figures/app/ with clear names.

5. Two video slides as 1920x1080 PNGs in out/slides/ using the dark theme (background #0B0F14, text #E6EAF0): slide1 "Race 1: doing nothing wins" with OLS and ARIMA RMSE and MAE ratios and DM p-values at P=680 h=1; slide2 "Race 2: GARCH edges ahead at 1 day, not significantly" with QLIKE values and p-values vs 21-day and EWMA. Numbers only from evaluation.py.

6. out/figures/README.md: list every figure and table with a one-line caption suggestion.

7. Fill AI_LOG.md as a dated table (date, tool, what was asked, what was kept, what was rejected and why) from git log, docs/spec.md, docs/plan.md, docs/design.md and docs/ui-audit.md. Include these AI mistakes: Gemini said leptokurtosis means excess kurtosis > 3; Gemini proposed dropping non-positive prices before differencing (creates a fake -72.03% WTI return); Gemini proposed an inner join (deletes valid HH days; a teammate spreadsheet had 2,561 rows vs 2,746); Gemini proposed data to Dec 2026, which did not exist; Claude Code proposed a hand-written ARMA estimator, rejected; the GARCH game regime mapping fix; the audit's dropped fixes that would have changed locked text. Do not invent anything; mark uncertain dates approximate.

8. Run git shortlog -sne --all and per-author changed files; save to docs/contributions_evidence.txt.

Run python -m pytest -q and python reproduce.py (output must be unchanged), commit as "report pack: figures, tables, numbers, slides, AI log" and push. Then list every file created with its path.
```

**What we did with it:** We checked the exported tables against `reproduce.py` before using them; the first export of Table T05 had a half-life error that we had corrected (item 6 below).

## 3. AI errors identified and corrected by the team

During verification, the team caught and overrode several substantive AI errors:

1. **Excess Kurtosis Threshold:** An early explanation conflated raw kurtosis (>3) with excess kurtosis (>0). We enforced excess kurtosis benchmarked against 0 across specifications and tests (confirming 85.4353 for Henry Hub in T02).
2. **Negative WTI Price Handling (20 April 2020):** An initial suggestion to drop non-positive prices prior to differencing would have fabricated a -72.03% crash on 21 April 2020. We preserved the row, set the two undefined log returns to missing, and imputed the two affected lagged regressors as 0 with explicit flags (T10).
3. **Calendar Join Strategy:** Replacing an early inner-join prototype (2,561 rows) with a left-alignment onto the valid Henry Hub trading calendar preserved all 2,746 valid natural gas trading days without artificial multi-day return gaps.
4. **Sample End Date:** Corrected an initial assumption of December 2026 data to match the exact FRED snapshot cutoff of 30 November 2026.
5. **Manual ARMA Estimator & Game Regime Mapping:** Rejected a hand-coded ARMA optimizer in favour of `statsmodels`, and corrected an initial Streamlit game bug (the square root of the variance forecast was compared with thresholds meant for absolute returns), so GARCH now calls the most likely Calm/Normal/Wild regime under a normal distribution with its one-day variance forecast (a normal approximation, because the cache does not store the Student-t degrees of freedom).
6. **GARCH Half-Life:** The first exported version of Table T05 computed the shock half-life from rounded persistence values. We had the half-life recomputed from the unrounded alpha + beta estimates and reported as undefined only when persistence is at least one.
7. **Wrong Values in the Fern Sensitivity Table:** An AI-formatted LaTeX version of Table T08 contained values that did not match `out/tables/T08_ex_fern.csv` (for example an OLS RMSE of 5.2179 instead of 8.1708, and two five-day GARCH ratios on the wrong side of one). It was found when the report's numbers were checked against the exported file, and the table was replaced with the exported values.

## 4. Declaration

We confirm that the design, the analysis and the conclusions in this project are our own work, that all numbers were produced by us with the code submitted, and that our use of AI tools is fully and accurately described above.
