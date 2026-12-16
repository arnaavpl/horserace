# Handover pack: The Henry Hub Horserace (FIN41660)

Read `CORRECTIONS.md` first: it lists what changed since the planning playbook. Everything here uses only numbers from `out/report_numbers.md` and `out/tables/`.

## What the project is

- A Streamlit app and `reproduce.py` that compare out-of-sample forecasts of daily Henry Hub natural gas percent log returns (FRED DHHNGSP), with WTI oil and a broad dollar index as regressors.
- Race 1 (mean): OLS and ARIMA against a zero forecast. Race 2 (variance): GARCH(1,1)-t against a rolling 21-day variance and EWMA 0.94.
- Rolling 1,000-day window, refitted every day, forecasts 1 and 5 days ahead, scored with loss ratios and Diebold-Mariano tests. Everything is free, offline and needs no API key.

## Headline results (P = 680 days, h = 1 day, 2024-03-11 to 2026-11-30)

- **Race 1: the zero forecast wins.** OLS RMSE ratio 1.0302 (p 0.1907, not significant). ARIMA MAE ratio 1.0473 (p 0.0032, significantly worse). No model is significantly better on any measure. A ratio above 1 means the model is worse.
- **Race 2: GARCH has the lowest 1-day QLIKE, but not significantly.** QLIKE 5.1004 against 5.2141 (21-day variance, ratio 0.9782, p 0.2316) and 5.1629 (EWMA, ratio 0.9879, p 0.6668). No Race 2 p-value is below 0.05 at either horizon.
- Source: `out/tables/T06_mean_race.csv`, `T07_variance_race.csv`.

## Where everything is

| What | Where |
|---|---|
| Every number the report may quote, with its source | `out/report_numbers.md` |
| Tables T01 to T10 (CSV, LaTeX, and all in one) | `out/tables/` (`all_tables.md`) |
| Figures F01 to F11 and app screenshots | `out/figures/`, `out/figures/app/` |
| Video slides (title, Race 1, Race 2, end) | `out/slides/` |
| Report draft (Markdown) | `report/draft.md` |
| Specification (final) | `docs/spec.md` |
| UI audit and what was skipped | `docs/ui-audit.md` |
| AI log (what was asked, kept, rejected) and AI-use note | `AI_LOG.md`, `AI_USE.md` |
| Who committed what (git evidence) | `docs/contributions_evidence.txt`, `CONTRIBUTIONS.md` |
| Full project README | `README.md` |
| Corrections to the planning playbook | `docs/handover/CORRECTIONS.md` |
| Roles and deadlines (fill in) | `docs/handover/ROLES_AND_DEADLINES.md` |
| Video script and demo clicks | `docs/handover/VIDEO_KIT.md` |
| Marker questions and answers | `docs/handover/QA_PREP.md` |
| Friday steps and checklist | `docs/handover/FRIDAY_RUNBOOK.md` |
| Statements template (Word, not in git) | `docs/handover/Statements_template.docx` |
| Report as Word (not in git) | `report/Horserace_report_draft.docx` |

## How to run the app

Open a terminal in the project folder (the one containing `reproduce.py`), then:

**macOS**

```
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

**Windows (PowerShell)**

```
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If PowerShell refuses the activation script, use Command Prompt and run `.venv\Scripts\activate.bat`. The `python -m` form avoids Windows blocking `.exe` launchers. Short forms (`streamlit run app.py`, `pytest -q`) work on any machine where the environment is active. Other commands: `python reproduce.py` (prints all results), `python -m pytest -q` (tests), `python -m src.export` (figures, tables, numbers, slides).
