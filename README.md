<img width="1917" height="892" alt="single-cv" src="https://github.com/user-attachments/assets/9d5f48c5-050e-4784-8eab-ab4a038d5ac0" /> 


<img width="1917" height="905" alt="batch-results" src="https://github.com/user-attachments/assets/d420901d-4737-43a3-907a-a4b55e857828" />

# CV → Role Matcher

Upload a CV, pick a job title, get a match score plus the skills that produced it.

## Setup

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

First run downloads the `all-MiniLM-L6-v2` model (~80 MB). After that it works offline.

## How the score works

| Half | What it measures | Fails when |
|---|---|---|
| Semantic similarity | Does the CV *read* like this role? | CV is vague or generic |
| Skill coverage | Does it contain the role's actual skills? | Keywords are missing |

`score = 0.5 × similarity + 0.5 × coverage`, pass mark 45%. Both halves are shown
separately so you can see *why* a CV scored what it did — a high similarity with
low coverage usually means someone described the work without naming the tools.

## Adding a role

Edit `src/jobs.py`. Add a description sentence, core skills and nice-to-have
skills. Nothing needs retraining — the embedding model handles new roles directly.

## Optional: supervised classifier

`python scripts/train_classifier.py` trains TF-IDF and embedding classifiers on a
labelled Kaggle resume dataset and prints accuracy. Useful for a report; the app
does not need it.

## Batch mode — a spreadsheet of candidates

Point it at an Excel/CSV file with one row per candidate and a column of
Google Drive CV links. It downloads each CV, reads it, scores it and returns
the list ranked best-first.

In the app: sidebar → **Candidate spreadsheet** → upload → pick role → Score all.

From the terminal:

```bash
python scripts/rank_sheet.py candidates.xlsx "AI Engineer"
```

Writes `data/ranked.xlsx`.

Column names are detected, not hard-coded — `CV`, `cv link`, `Resume URL` all
work, as do `Full Name` and `Name`. Nothing to edit.

Supported link shapes:

```
drive.google.com/open?id=FILE_ID
drive.google.com/file/d/FILE_ID/view
docs.google.com/document/d/FILE_ID/edit      (exported as PDF)
```

Links must be shared as **Anyone with the link can view**, otherwise Drive
returns a login page and that row is marked "Download failed".

### Folder of loose CVs

```bash
python scripts/batch_score.py data/cvs "DevOps Engineer"
```

Writes `data/results.csv`.

## Layout

```
app.py                     Streamlit UI
src/parser.py              PDF / DOCX / TXT → text
src/preprocess.py          cleaning and chunking
src/jobs.py                role definitions  ← edit this most
src/skills.py              keyword extraction
src/matcher.py             scoring engine
src/drive.py               Google Drive link → downloaded file
src/sheet.py               spreadsheet reading + batch pipeline
scripts/rank_sheet.py      rank a candidate spreadsheet
scripts/batch_score.py     rank a folder of CV files
scripts/train_classifier.py
```

## Known limits

- Scanned image CVs return no text (would need OCR via `pytesseract`).
- The skill dictionary is hand-written. Grow it as you see real CVs.
- The 45% threshold is a starting guess — label 20 CVs yourself and tune it.
- Drive throttles heavy traffic. If many rows fail at once, wait and re-run —
  already-downloaded CVs are cached in `data/cvs/` and skipped.
- Candidate CVs contain personal data. `data/` is gitignored; keep it that way.

## Batch mode: score a whole applicant sheet

Point it at an Excel or CSV export of your application form. It finds the
column of Google Drive CV links on its own, downloads each CV, scores it and
ranks everyone best-first.

In the app: sidebar → **Applicant sheet** → upload → pick role → run.

From the terminal:

```bash
python scripts/rank_sheet.py data/applicants.xlsx "AI Engineer"
```

CVs are cached in `data/cvs/` by Drive file id, so a second run costs nothing.

**Drive links must be shared.** Anything set to "restricted" returns a login
page instead of a file — those rows come back as *Download failed* with the
reason, rather than silently scoring zero.

`data/` is gitignored, which matters here: it will hold real applicants' CVs.
