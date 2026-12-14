# Legal AI — Case Reasoning & Strategy Engine

**Egyptian Commercial Law No. 17 of 1999 · محرك الاستدلال والاستراتيجية القانونية**

A university project that reads a commercial case file (scanned PDF, image, DOCX or TXT), understands it, searches
a verified legal knowledge base, checks every citation, and produces a case strategy report in Arabic — through
seven cooperating AI agents orchestrated with LangGraph, an Arabic RTL Streamlit dashboard and an Arabic PDF export.

> The reports are a first draft for a lawyer. They are not legal advice.

![Architecture](docs/diagrams/architecture.png)

## Live demo and cloud deployment

A Streamlit Community Cloud demo link can be added here once deployment succeeds.

1. Push the contents of `Legal_AI_Project` (not the ZIP itself) to a GitHub repository, with `app.py`, `requirements.txt`, `packages.txt` and `.streamlit/` at its root.
2. Keep the repository private until the sample case, dataset, notebook outputs and screenshots have been reviewed for privacy and publication rights. Do not submit confidential case files to a public demo. The application saves uploaded files and rendered pages on the server.
3. Open [Streamlit Community Cloud](https://share.streamlit.io/), connect GitHub, and choose the repository, its `main` branch, and `app.py` as the entrypoint. Select Python 3.12 in Advanced settings if available.
4. The `packages.txt` file installs the Tesseract OCR binary and its Arabic and English language packs on Linux. Python packages are installed from `requirements.txt`.
5. Wait for the build to finish and test the demo case, Arabic OCR, legal chat, citation verification and PDF download. The multilingual models may exceed free hosting resources; if so, consult the app logs before deciding whether to use the existing LSA/lexical fallback or a larger host. Cloud deployment has not been verified as part of this preparation.
6. Copy the deployed URL into GitHub's About > Website field and add a link to it in this README.

## What it does

| Step | Component | Output |
|---|---|---|
| Document processing | Document Parser + Arabic OCR (Tesseract) | Page text, case fields, cases split per document |
| Agent 1 | Case understanding | Parties, claims, amounts, dates, timeline, legal issues (each with its source sentence) |
| Agent 2 | Evidence analysis | Evidence, evidence ↔ claim links, missing documents |
| Agent 3 | Legal research (RAG) | Answers quoted only from approved sources, with citations |
| Agent 4 | Contradiction detection | Conflicting amounts, dates, quantities and obligations across documents |
| Agent 5 | Legal reasoning | Case-specific strengths, weaknesses, risks and counterarguments |
| Agent 6 | Strategy and report | Strategies, next steps and conclusion (Agent 5's analysis merged in) |
| Agent 7 | Citation verification | Checks Agent 3's answers and then the finished report |

The LangGraph workflow (`docs/diagrams/workflow.png`): document processing → Agents 1, 4 and 5 in parallel →
Agents 2 and 3 → Agent 7 → Agent 6 → Agent 7 final check.

## Project layout

```
Legal_AI_Project/
├── Legal_AI_Integration.ipynb   integration notebook (numbered cells, English + Arabic explanations) — executed
├── legal_ai_workflow.py         the same integration code as an importable module (used by the app)
├── app.py                       Streamlit dashboard (Arabic, right-to-left)
├── report_pdf.py                Arabic PDF report export
├── test_app.py                  end-to-end test of the dashboard on every case of the sample file
├── agents/                      the team's 10 original notebooks (never modified)
├── knowledge_base/              articles, judgments, relations (+ data quality report)
├── approvals/                   owner approval register for legal articles (no approvals shipped)
├── data/                        project dataset (Excel) and the sample case file القضايا.pdf
├── outputs/                     generated reports (JSON, PDF), approval queue
├── docs/                        diagrams, setup, demo script, discussion questions, presentation
├── static/fonts/                Amiri Arabic font (SIL Open Font License)
├── RUN.bat                      one-click Windows launcher (logic in scripts/launcher.py)
├── scripts/download_models.py   saves the multilingual models in models/ for offline use
├── .streamlit/config.toml       dashboard theme
├── requirements.txt · .env.example · CHANGELOG.md
```

## Quick start on Windows (one click)

1. Extract the ZIP (right-click → *Extract All…*). Folders with spaces or Arabic names are fine.
2. Open the extracted `Legal_AI_Project` folder and double-click **`RUN.bat`**.

`RUN.bat` checks Python (3.10–3.14, 64-bit; offers to install Python 3.12 with winget), creates the virtual
environment once in `%USERPROFILE%\LegalAI\venv`, installs the packages only when `requirements.txt` changed, checks
Tesseract and the Arabic and English languages (installs Tesseract automatically if missing, using WinGet or a
checksum-verified official installer; adds missing languages to the project's `tessdata/` folder), downloads the models once into `models/`, validates the project files, starts the dashboard and
opens it in the browser. Every step prints `[n/7]`; on any error the window stays open with what to do.
The first launch needs internet and may require Windows permission to install Tesseract. Later launches reuse the environment. Both Windows batch files now use the same setup.

If Windows SmartScreen warns about the file, choose *More info → Run anyway* (the script is plain text and can be read
in Notepad).

## Setup

1. **Python 3.10 or newer** (tested with 3.13).
2. **Tesseract OCR 5 with Arabic**
   - Windows: install from the UB Mannheim build, tick *Arabic* during setup, then set `TESSERACT_CMD` in `.env`
     (see `.env.example`).
   - Ubuntu/Debian: `sudo apt install tesseract-ocr tesseract-ocr-ara`
   - macOS: `brew install tesseract tesseract-lang`
   - Check: `tesseract --list-langs` must show `ara`.
3. **Python packages**
   ```bash
   python -m venv .venv
   source .venv/bin/activate          # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. **Optional settings:** `cp .env.example .env` and edit.
5. **Models (recommended, needs internet once):**
   ```bash
   python scripts/download_models.py
   ```
   This saves `paraphrase-multilingual-MiniLM-L12-v2` and the multilingual reranker in `models/`. Without them the
   system still runs with the documented fallback (LSA embeddings and lexical reranking) and says so in the dashboard
   and in every report.

## Run

**Dashboard**
```bash
streamlit run app.py
```
Open http://localhost:8501 → *قراءة المستند* → choose the case → *تشغيل التحليل*. Download the report as PDF or JSON.
The first start loads the agents and the search index (about 10–60 s); the first OCR of the 21-page sample takes
about 1–2 minutes and is then cached.

**Notebook:** open `Legal_AI_Integration.ipynb` and choose *Restart Kernel & Run All* (about 2.5 minutes). It ends with
159 integration checks.

**Tests**
```bash
python test_app.py        # dashboard: runs the real workflow on all 13 cases of the sample file
```

## Legal sources and verification policy

- Only knowledge-base records marked `Eligible` are searched and cited as verified (10 judgments, 13 relations).
- The 549 articles are still `Pending_Owner_Approval`. They are **never approved automatically**. The owner approves
  them in `approvals/article_approvals.csv` (19 articles applied by approved judgments are listed first). A row
  counts only with decision `Approved`, a reviewer name and a valid date (`YYYY-MM-DD`).
- Every report gets one of four statuses after Agent 7's final check:

| Status | Meaning |
|---|---|
| `citations_verified` | every quoted sentence is supported and every mentioned source is approved |
| `verified_with_pending_articles` | quotes supported; some mentioned articles still wait for owner approval |
| `no_verified_sources` | no approved source answered the case's questions |
| `needs_review` | an unsupported quote, or a source that is missing, excluded or from another law |

## Known limitations

- On a machine without access to Hugging Face the multilingual model and reranker cannot be downloaded, so the
  LSA fallback is used (this is the case for the recorded test run).
- OCR quality depends on the scan; low-confidence pages are marked for human review. Only percentages next to a
  percentage word are re-read.
- Agent 4 treats dates written as 'مؤرخ في …' as dates of documents; such conflicts go to *needs review*.
- The analysis is rule-based and extractive (no LLM); it reports only what the documents and the approved sources say.

## Team

| Part | Original notebooks (in `agents/`) | Owner |
|---|---|---|
| Data preparation, Agent 4 | `Agent 4.ipynb` | Mohamed |
| OCR, Document Parser, Agent 5 | `Agent 5 OCR.ipynb`, `Agent 5 Document_Parser.ipynb`, `Agent5.ipynb` | Reda |
| RAG and hybrid search, Agents 3 and 7 | `01_RAG.ipynb`, `Agent 3.ipynb`, `Agent 7.ipynb` | Renad |
| Agents 1, 2 and 6 | `Agent 1.ipynb`, `Agent 2.ipynb`, `Agent 6.ipynb` | _(team member names)_ |
| Integration, dashboard, PDF report, release | `Legal_AI_Integration.ipynb`, `app.py`, `report_pdf.py` | Mostafa |

See `CHANGELOG.md` for the history and `docs/` for the demo script, the discussion questions and the presentation.

## Full-corpus review and legal chat (dashboard update)
- Run `RUN.bat` as before. Use **تحليل قضية** to read/analyze a document and **المساعد القانوني** for questions; the latter can search without a document, or use the latest analyzed case.
- `legal_search.py` uses Arabic normalization and BM25-style lexical ranking over the entire bundled article corpus (not a fixed list), with explicit article-number lookup, per-page case excerpts, cross-references and recorded judgment relationships. It does not invent legal holdings or call an external LLM. The chat preserves the session history and supports simple follow-ups about the preceding articles. General questions and contextual questions can return candidate texts rather than a definitive legal conclusion.
- Candidate articles are attached to the Agent 6 report and PDF/JSON export; the existing Agent 3/7 approved-source pipeline is unchanged. Pending or excluded materials remain marked for review. A lexical match is not proof of applicability, and bundled texts may not be current. No source has been newly approved.
- Local regression test: `python -m unittest -v test_article_review`. Full Streamlit/OCR integration still requires the installed runtime.
