# Changelog

All changes after the team's components were delivered. The 10 original notebooks in `agents/` were never modified
(their MD5 fingerprints are checked by the integration notebook).

## 1.1.0 — One-click Windows launcher (2026-12-07)

### Added
- `RUN.bat`: Python check (offers winget install), virtual environment created once in
  `%LOCALAPPDATA%\LegalAI\venv`, packages installed only when `requirements.txt` changes, Tesseract + Arabic check
  (offers winget install; adds missing `ara`/`eng` to the project `tessdata/`), models downloaded once (a failed
  download is retried at most once a day and the app uses its documented fallback), project file and dataset
  validation, Streamlit started on a free port and opened in the browser, clear `[n/7]` progress and errors that keep
  the window open. Works from paths with spaces and Arabic characters.
- `scripts/launcher.py`: the launcher logic (standard library only, also runs on Linux/macOS).

## 1.0.0 — Final release (2026-12-07)

### Added
- **Arabic RTL dashboard** (`app.py`): legal theme (navy and gold, Amiri font), Arabic labels, status banner, KPI cards,
  right-to-left tables and charts (risk levels, case balance, evidence strength, source approval, step timings),
  agent execution status cards for all 9 workflow steps, workflow diagram, OCR page viewer.
- **Arabic PDF report** (`report_pdf.py`): A4 report with cover status, KPIs, parties and claims, issues, strengths and
  weaknesses, risks by level, strategies, next steps, verified sources with quotes, final citation check, technical
  notes; Amiri font, proper Arabic shaping and right-to-left lines. Download in the dashboard; saved by the notebook.
- **Owner approval register** (`approvals/article_approvals.csv`): signed decisions only (Approved + reviewer + valid
  date); approved articles become searchable in memory, the knowledge base files never change. Shipped with no
  approvals. A test with a temporary register checks the rules.
- **Final status levels**: `citations_verified`, `verified_with_pending_articles`, `no_verified_sources`, `needs_review`.
- **Settings** via optional `.env` (`.env.example`): models folder, approval register, Tesseract path, offline mode.
- `scripts/download_models.py` to save the multilingual embedding model and reranker in `models/`.
- README, setup instructions, architecture/workflow/verification diagrams, demo script, discussion questions,
  presentation.

## 0.3.0 — Task 3: Streamlit application
- First Streamlit application on the real integrated workflow (`legal_ai_workflow.py`, generated from the notebook
  cells); AppTest run on all 13 sample cases.

## 0.2.0 — Task 2: integration fixes
- Original multilingual model and reranker tried first (local copy in `models/`), LSA only as a recorded fallback.
- Approval policy reviewed; review queue of 19 articles; Agent 5 article texts carry the real status.
- Agent 4: false date contradictions fixed (header removed; 'مؤرخ في' document dates moved to needs review);
  regression check on Agent 4's own sample.
- OCR: percentages misread by Arabic OCR ('5%' → '905') re-read from their crop.
- Agent 5's strengths, weaknesses and risks merged into Agent 6's report before strategies and next steps.
- Agent 7 checks the finished report.

## 0.1.0 — Task 1: integration
- `Legal_AI_Integration.ipynb`: agents loaded from their notebooks into separate modules; shared state; LangGraph
  workflow; adapters between agents.
- Bugs fixed: Agent 1 missing helper functions and dropped lines; Agent 1 commercial keywords; Agent 2 prefixed words
  and demo overwriting Agent 1; Document Parser and Agent 5 `%run` on old file names; name clashes between notebooks;
  OCR line breaks; Agent 6 input formats.
