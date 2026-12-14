# Legal AI — Case Reasoning & Strategy Engine

**Egyptian Commercial Law No. 17 of 1999 | DEPI — AI & Machine Learning**

An educational multi-agent legal reasoning system. It reads Arabic case documents, extracts claims and evidence, retrieves legal sources, verifies citations and produces a structured Arabic strategy report. The project combines LangGraph, hybrid RAG, Arabic OCR and Streamlit.

> Educational demonstration, not legal advice. Use fictional or anonymized documents only. Never upload confidential case files to a public demo; the app writes uploaded documents and generated outputs to local server storage.

## Live demo

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://legal-ai-depi-mh.streamlit.app/)

**[Launch Legal AI](https://legal-ai-depi-mh.streamlit.app/)** — try the fictional sample case or upload an anonymized document.

![Architecture](docs/diagrams/architecture.png)

## Project documentation

[Project Documentation — Planning, Stakeholders, Database Design and UI/UX](docs/PROJECT_DOCUMENTATION.md)

## Features

- Arabic PDF/image OCR and document parsing (DOCX/TXT also supported).
- Seven cooperating agents for case understanding, evidence, legal research, contradictions, reasoning, strategy reporting and citation verification.
- Hybrid lexical/semantic retrieval over a legal knowledge base, with an explicit source-approval policy.
- Arabic RTL dashboard, legal research chat and downloadable PDF report.
- A fictional sample case for the demo. The original scanned cases are excluded for privacy.

## Run locally

Install Tesseract OCR with the Arabic and English language packs first. On Linux, see `packages.txt`.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Deploy on Streamlit Community Cloud

Use `main` as the branch and `app.py` as the entrypoint. Select Python 3.12 if available. `requirements.txt` and `packages.txt` install Python and Linux dependencies. Model downloads may exceed the free hosting memory limits; consult build logs before enabling the existing fallback. The deployed application is available at [Legal AI Live Demo](https://legal-ai-depi-mh.streamlit.app/).

## Project structure

```text
app.py                 Streamlit dashboard
legal_ai_workflow.py   LangGraph workflow and notebook loader
legal_search.py        Legal research and chat
article_review.py      Article review helpers
report_pdf.py          Arabic PDF generation
agents/                Original agent notebooks (required at runtime)
knowledge_base/        Legal articles, judgments, relations and quality report
approvals/             Source approval register
data/                  Source workbook and fictional sample case
static/fonts/          Arabic fonts and license
.streamlit/            Streamlit configuration
docs/diagrams/         Architecture and workflow diagrams
test_*.py              Smoke and review tests
requirements.txt       Python dependencies
packages.txt           Linux system dependencies
```

## Architecture and verification

![Workflow](docs/diagrams/workflow.png)

![Verification](docs/diagrams/verification.png)

The original notebook code cells and source verification policy are preserved. The public demo contains a synthetic case rather than the original scanned sample. Notebook execution outputs are cleared. Generated reports and runtime caches are not committed.

## Team contributions

| Part | Original notebooks (in `agents/`) | Owner |
|---|---|---|
| Data preparation, Agent 4 | `Agent 4.ipynb` | Mohamed |
| OCR, Document Parser, Agent 5 | `Agent 5 OCR.ipynb`, `Agent 5 Document_Parser.ipynb`, `Agent5.ipynb` | Reda |
| RAG and hybrid search, Agents 3 and 7 | `01_RAG.ipynb`, `Agent 3.ipynb`, `Agent 7.ipynb` | Renad |
| Agents 1, 2 and 6 | `Agent 1.ipynb`, `Agent 2.ipynb`, `Agent 6.ipynb` | _(team member names)_ |
| Integration, dashboard, PDF report, release | `Legal_AI_Integration.ipynb`, `app.py`, `report_pdf.py` | Mostafa |
