# Corrections to the planning playbook

Where the playbook and the repository disagree, the repository wins. Sources: `docs/ui-audit.md`, `AI_LOG.md`, `README.md`, `out/report_numbers.md`.

1. **App merged and frozen.** The terminal-style app is merged to `main` and tagged `ui-final`. The design is frozen: do not restyle it. The test suite has 246 tests (`python -m pytest -q`).
2. **Figures come from `python -m src.export`**, not `reproduce.py --export-figures`. `reproduce.py` is protected and was not edited. The same command also rebuilds the tables, `out/report_numbers.md` and the slides.
3. **GARCH persistence is 1.0.** For the plain GARCH(1,1)-t on the selection window, alpha + beta = 1.0000 (alpha 0.2639, beta 0.7361, T05). There is therefore no half-life and no long-run variance. 0.9961 is the GJR model's alpha + beta (the GJR persistence that includes gamma/2 is also 1.0000), so do not quote it for GARCH. Do not explain the 5-day results as the forecast reverting to a long-run level.
4. **Audit items skipped.** F01 (the KPI row stays: team decision), F16 (Streamlit ignores the colour on that column), F19 (it broke a pinned test, was committed by mistake and reverted) and F28 (needs DevTools). See `docs/ui-audit.md`.
5. **No outside requests.** Streamlit usage statistics are switched off in `.streamlit/config.toml`, because the QA pass found a third-party beacon. Fonts are served from `static/fonts/`. The app works offline.
6. **kaleido added to `requirements.txt`** (`kaleido==1.5.2`, used only for exporting PNG figures and slides). Everyone must reinstall: `python -m pip install -r requirements.txt`.
7. **Prompts in the AI statement are paraphrased.** Appendix B of `report/draft.md` says so and marks each with [CHECK]. Replace each paraphrase with the exact prompt from the chat history before submitting. `AI_LOG.md` records "Prompt not recorded" for most sessions, so do not invent wording.
8. **The draft needs a human pass.** Sentences marked [TEAM: rewrite] and [CHECK] in `report/draft.md` must be rewritten or resolved, and the "How to use this draft" box and size table deleted.
