# FIN41660 Forecasting Horserace — project rules

## What this is
Streamlit app + reproduce.py comparing out-of-sample forecasts of Henry Hub (FRED DHHNGSP) percent log returns.
Mean race: OLS vs ARIMA vs zero forecast. Variance race: GARCH(1,1)-t vs rolling 21-day variance (and EWMA 0.94).
Deadline Fri 18 Dec 2026 23:30. Everything must be free: no API keys, no paid services, no AI calls at runtime.
Platform: developed on Windows; commands must also work on macOS.

## Non-negotiable econometric rules
- NO LOOK-AHEAD. A forecast made at origin t uses only data dated <= t. Regressors are lagged 1 day.
- ARIMA order is selected ONCE by BIC (p,q <= 3) on data strictly before index T-820-5; never on evaluation data.
- Data is PINNED: read only data/raw/*.csv, verified against data/manifest.json (SHA-256). The app never calls FRED.
- Calendar = Henry Hub trading days. Reindex WTI and USD PRICE LEVELS to the HH calendar with ffill(limit=3),
  THEN compute log returns, THEN lag 1. Never inner-join. Never drop rows before differencing.
- WTI -36.98 on 2020-04-20: WTI returns for 2020-04-20 and 2020-04-21 are NaN; impute the lagged regressor as 0
  and add a flag column.
- Units: r_t = 100*ln(P_t/P_{t-1}). GARCH is fitted on these x100 returns. Variances are in %^2.
- Rolling window W=1000, refit at every origin (warm starts allowed). Compute once for P_max=820 and h in {1,5},
  save to cache/*.parquet keyed by a config hash. The app slices the cache; it never re-estimates when sliders move.
- Benchmarks: zero return (primary mean), rolling mean (secondary); rolling 21-day variance (primary variance), EWMA 0.94 (secondary).
- Losses: RMSE, MAE; variance-RMSE = sqrt(mean((sigma2_hat - y^2)^2)); QLIKE = ln(sigma2_hat) + y^2/sigma2_hat.
- Loss ratio = model/benchmark; > 1 means the model is WORSE, and the UI must say so in words.
- DM test in src/evaluation.py: d_t = L_model - L_bench; Bartlett/Newey-West variance with lag h-1; HLN correction;
  t(P-1) p-values. Do NOT copy third-party dm_test.py code. Cross-check against statsmodels HAC in a unit test.
- app.py and reproduce.py both import src/engine.py and src/evaluation.py. No metric is computed anywhere else.
- Pre-registered sensitivity: results also reported excluding 2026-01-20 to 2026-02-06 (Winter Storm Fern).

## Workflow rules
- The spec is final. Do not run brainstorming or ask design questions; flag only correctness errors.
- Test-first only for src/evaluation.py. Everywhere else, write the code first, then its test.
- One task from docs/plan.md per session. Stop after it and summarise.

## Code rules
- Think before coding: state assumptions and ask when something is unclear. Never guess an econometric choice.
- Simplicity first: the least code that meets the spec. No new libraries without asking.
  Files <= 300 lines, functions <= 50 lines, plain-English docstrings that state units.
- Surgical changes: touch only the files named in the task. No unrelated refactoring.
- Goal-driven: finish every task by running the tests and lint commands below and pasting the output.
- I am not a programmer: after each task, explain in 3-5 plain sentences what you changed and how I can check it.

## UI rules
- Visuals follow docs/design.md.
- Design direction: "dark trading terminal" (docs/design.md). The site itself is called "The Henry Hub Horserace".
- Streamlit only. Styling lives in four places: .streamlit/config.toml, one Plotly template in src/plots.py, src/brand.py
  (inline SVG glyphs, masthead, racetrack and scoreboard as HTML strings shown with st.html) and static/app.css.
- static/app.css is the only CSS file: up to 250 lines, commented by section. It must not hide Streamlit internals.
- Gas, oil and dollar have identity colours and glyphs. They are never used for a model or benchmark, and amber and slate
  are never used for an asset.
- Gradients only in the masthead and the racetrack. Motion only in the masthead lines (once) and the Race replay (started
  by the reader), and always off for prefers-reduced-motion. Text meets WCAG AA. Pages work at phone width.
- No emojis, no "Welcome to", no balloons, no KPI-card grids, no external assets or CDNs. Dense tables, a source caption
  under every chart, event annotations.

## Commands
This Windows machine blocks .exe launchers in .venv\Scripts. ALWAYS run tools through python -m:
Tests: python -m pytest -q | Lint: python -m ruff check . --fix | App: python -m streamlit run app.py
Repro: python reproduce.py | Build cache: python -m src.engine --build-cache | Install: python -m pip install ...
The README must show both forms (e.g. pytest and python -m pytest) so it works on any machine.

## UI guardrails
- Never edit src/evaluation.py, src/engine.py, src/data.py, reproduce.py or test assertions. UI code only formats
  values those modules return.
- Before every commit all tests pass and `git diff --stat ui-baseline -- src/evaluation.py src/engine.py src/data.py
  reproduce.py` is empty.
- No look-ahead in the game. Never claim a win unless p < 0.05.
- No emojis. The app works offline. No new Python dependencies.
- WCAG 2.2 AA: 4.5:1 contrast for text, 3:1 for UI parts, targets at least 24px. Respect prefers-reduced-motion.
- Prefer theme options in .streamlit/config.toml over CSS. New CSS targets st-key-<key> classes, not data-testid.
- One upgrade = one commit "ui: <item>". If tests fail twice on one item, restore its files, log it as SKIPPED in
  docs/ui-audit.md and move on.
- Screenshots and timings: python scripts/shoot.py --label <name> (writes to shots/, which is not committed).
- During the UI sprint, each sprint prompt may complete several plan items in one session.
