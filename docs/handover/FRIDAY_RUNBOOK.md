# Friday runbook (18 Dec 2026)

Deadlines: report PDF and video edited 12:00, ZIP tested 15:00, submit 18:00, hard deadline 23:30. All commands run in the project folder (the one containing `reproduce.py`).

## 1. Clean-machine test (from 12:30, a teammate who has not run the project)

Unpack the ZIP into a new empty folder, open a terminal there, then:

**macOS**

```
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python reproduce.py
python -m streamlit run app.py
```

**Windows (PowerShell)**

```
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python reproduce.py
python -m streamlit run app.py
```

Expected: 246 tests pass, `reproduce.py` prints the tables without fitting anything, and the app opens in the browser on Race card with the headline "The zero forecast wins". Note any error text exactly and send it to D.

## 2. Number check (before the PDF is final)

Start Claude Code in the project folder and paste this prompt:

```
Check every number in report/draft.md against python reproduce.py and the files in out/ (out/report_numbers.md and out/tables/). Run python reproduce.py first. List each number in the report that does not match, with the report line, the value in the report and the value in the source. Do not edit any file. Do not edit src/, tests/ or reproduce.py. Say which numbers you could not check and why. Also list any [TEAM: rewrite] or [CHECK] marker still left in the report.
```

Fix every mismatch by hand in the report (the source is right), then run the check again.

## 3. Build and test the submission ZIP

Commit everything first (`git status` must show nothing to commit), then paste this prompt into Claude Code:

```
Build the submission ZIP with git archive from the committed HEAD: git archive --format=zip --prefix=horserace/ -o ../Horserace_submission.zip HEAD. The ZIP must not contain any video file (mp4, mov, mkv) or any .docx. Unzip it into a new empty folder outside the project, create a virtual environment there, run python -m pip install -r requirements.txt, then python -m pytest -q and python reproduce.py, and show the output. Report the ZIP size and list any file in it larger than 5 MB. Do not change the project files.
```

Add the final report PDF to the ZIP only if the brief asks for it there. Check the ZIP name against the brief.

## 4. Upload (before 18:00)

1. Brightspace: open the course assignment, upload the report PDF, the ZIP and the video `Surname1_Surname2_Surname3_Surname4.mp4`, as the brief requires. Press Submit and keep the confirmation.
2. Google Drive: upload the video to the course folder. Check that it plays from the Drive link without a sign-in request.
3. One person submits for the team. Everyone checks the confirmation email or page.

## 5. Final checklist (from the brief)

- [ ] Report is at most 20 pages, with the contribution statement and the AI-use statement as appendices.
- [ ] Declaration is in the report word for word: "We confirm that the design, the analysis and the conclusions in this project are our own work, that all numbers were produced by us with the code submitted, and that our use of AI tools is fully and accurately described above."
- [ ] Contribution table: names, tasks, percentages add to 100, everyone has agreed.
- [ ] AI prompts are the exact ones from the chat history, not paraphrases. All [TEAM: rewrite] and [CHECK] markers and the "How to use this draft" box are gone.
- [ ] Every number matches `reproduce.py` and `out/` (step 2).
- [ ] Video is at most 10:00 and at most 500 MB, named `Surname1_Surname2_Surname3_Surname4.mp4`, with everyone on camera and at least 3 minutes of live demo.
- [ ] ZIP contains the code, data, cache and docs, and no video; it passed the clean-machine test (step 1).
- [ ] Uploaded to Brightspace and Google Drive, confirmation saved.
