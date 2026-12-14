# Legal AI — Project Documentation

**Case Reasoning & Strategy Engine**  
Digital Egypt Pioneers Initiative (DEPI) | AI & Machine Learning  
**Document version:** 1.0 · December 2026 · As-built design and retrospective project plan

[GitHub repository](https://github.com/mohamedhesham6239/legal-ai) · [Live Streamlit application](https://legal-ai-depi-mh.streamlit.app/)

> Educational decision-support prototype for Egyptian commercial law. It is not a substitute for professional legal advice. Use fictional or anonymized case documents only.

## Contents
1. [Project Planning](#1-project-planning)
2. [Stakeholder Analysis](#2-stakeholder-analysis)
3. [Database Design](#3-database-design)
4. [UI/UX Design](#4-uiux-design)
5. [Implementation references and validation](#5-implementation-references-and-validation)

## 1. Project Planning

### 1.1 Project background and problem statement
Commercial case review can require substantial manual effort to read documents, identify parties and claims, evaluate evidence, locate relevant legal provisions and reconcile inconsistent facts. Scanned Arabic documents and incomplete source verification make this task more challenging.

Legal AI provides an Arabic-first workspace that combines document processing, seven cooperating AI agents, retrieval-augmented generation (RAG), source verification and structured reporting. Its purpose is to assist legal research and case review, not to independently decide legal disputes.

### 1.2 Objectives and success criteria

| Objective | Acceptance criterion |
|---|---|
| Automate initial case review | Read a supported document, identify a case and extract structured case information. |
| Organize evidence | Link evidence to relevant claims and identify potential evidence gaps. |
| Retrieve relevant legal sources | Search the knowledge base; distinguish eligible sources from those awaiting review. |
| Support structured reasoning | Surface contradictions, relevant legal issues, risks and suggested next steps. |
| Improve traceability | Display source references and citation-check results; do not silently treat unapproved material as verified. |
| Provide an accessible demo | Offer an Arabic RTL Streamlit interface, a fictional sample and PDF/JSON report export. |

### 1.3 Project scope

**In scope:** Egyptian Commercial Law No. 17 of 1999 as represented in the project dataset; Arabic PDF and image OCR, DOCX and TXT parsing; case selection; claim and evidence analysis; hybrid legal retrieval; contradiction detection; legal reasoning; report generation; citation verification; contextual legal search; GitHub and Streamlit deployment.

**Out of scope:** all branches of Egyptian law, binding legal opinions, prediction of court outcomes, live synchronization with official legislation, authenticated multi-tenant case management, production-grade confidentiality and autonomous approval of legal sources.

### 1.4 Requirements

| ID | Functional requirement |
|---|---|
| FR-01 | Select the fictional demo or upload a supported case document. |
| FR-02 | Parse the input and display detected cases and page references. |
| FR-03 | Extract parties, facts, claims, dates, amounts and legal issues. |
| FR-04 | Associate evidence with claims; expose missing or conflicting evidence when detected. |
| FR-05 | Retrieve legal material and distinguish eligible sources from pending or excluded records. |
| FR-06 | Identify contradictions and generate a structured legal reasoning output. |
| FR-07 | Generate a strategy report and perform final citation checks. |
| FR-08 | Provide legal search across the knowledge base or the current analyzed case. |
| FR-09 | Display agent execution status and export Arabic PDF and JSON reports. |

| ID | Non-functional requirement | Design approach |
|---|---|---|
| NFR-01 | Usability | Arabic labels, RTL layout, prominent action buttons and feedback. |
| NFR-02 | Maintainability | Modular notebooks, Python integration layer and separate data assets. |
| NFR-03 | Reliability | Explicit error reporting, workflow traces, citation gates and automated tests. |
| NFR-04 | Resource awareness | Local model caching and offline LSA/lexical fallback when models are unavailable. |
| NFR-05 | Privacy | Fictional public sample; prohibit confidential uploads; exclude generated files and secrets from version control. |
| NFR-06 | Reproducibility | Version-controlled source, dependency manifests and deployment configuration. |

### 1.5 Work breakdown and milestone plan

The following is a **logical five-week planning model** for documenting the work packages and their dependencies, not a verified historical timesheet or exact delivery schedule.

| Phase | Indicative period | Work package and deliverable | Dependency |
|---|---|---|---|
| M1 | Week 1 | Define scope, requirements, stakeholder needs and legal data schema. | — |
| M2 | Week 2 | Prepare the knowledge base, source manifest and document parser/OCR. | M1 |
| M3 | Week 3 | Develop seven agent responsibilities, evidence mapping, retrieval and verification. | M2 |
| M4 | Week 4 | Integrate agents via LangGraph; implement dashboard, search and report exports. | M3 |
| M5 | Week 5 | Test, sanitize public demo data, publish GitHub repository and deploy Streamlit; finalize documentation. | M4 |

Delivery roles: project coordination and integration; legal data preparation; OCR/document processing; case and evidence analysis; RAG and verification; legal reasoning/reporting; UI and deployment. Roles may overlap among team members. The plan uses roles rather than assigning unconfirmed individual responsibilities.

### 1.6 Technical architecture

![Implemented architecture](diagrams/architecture.png)

| Component | Responsibility |
|---|---|
| Document parser + OCR | Read documents and scanned images; prepare page-level records and detected cases. |
| Agent 1 | Case understanding: structured facts, parties, claims and legal issues. |
| Agent 2 | Evidence analysis and claim-to-evidence mapping. |
| Agent 3 | Legal research using hybrid retrieval and eligible sources. |
| Agent 4 | Contradiction detection. |
| Agent 5 | Legal reasoning and applicable issues. |
| Agent 6 | Strategy synthesis and structured report generation. |
| Agent 7 | Research citation verification and final report citation check. |

After parsing readable text, LangGraph starts Agents 1, 4 and 5. Agent 1 feeds Agents 2 and 3; Agent 3 feeds Agent 7 for research citation checks. The four branches join at Agent 6, followed by Agent 7's final check. Unreadable input can terminate the workflow before analysis.

![Implemented workflow](diagrams/workflow.png)

**Technology stack:** Python, Streamlit, LangGraph, Tesseract OCR, OpenCV, Pandas, openpyxl, nbformat, Sentence Transformers, multilingual MiniLM embeddings, optional reranking, LSA fallback, Altair and GitHub. The public application uses the project's actual Python and notebook code, rather than a separate frontend/backend service.

### 1.7 Risk register

| Risk | Likelihood / impact (planning estimate) | Mitigation |
|---|---|---|
| Incorrect OCR of Arabic text or amounts | Medium / High | Preserve page references, inspect extracted text and review important numbers. |
| Unapproved or stale legal sources | High / High | Enforce source eligibility, maintain review register and require qualified legal review. |
| Unsupported or misleading citation | Medium / High | Agent 7 checks research citations and the final report; expose verification status. |
| Hosting resource constraints | Medium / High | Use fallback retrieval, cache models and monitor deployment logs. |
| Confidential case disclosure | High / High for real uploads | Use fictional/anonymized cases only; public demo is not a secure case-management system. |
| Integration or dependency failure | Medium / Medium | Preserve notebook interfaces, test workflow and maintain dependency manifests. |

### 1.8 Delivery and validation
Deliverables: source repository, legal knowledge base, agent notebooks, integrated workflow, Arabic dashboard, fictional demo, report exports, tests and this documentation. The project is published on Streamlit; the project owner reported successful case analysis. Full legal accuracy, performance, security and exhaustive input-format coverage have not been independently established.

## 2. Stakeholder Analysis

### 2.1 Stakeholder register

| Stakeholder | Needs / interests | Influence | Interest | Engagement approach |
|---|---|---|---|---|
| DEPI instructor / evaluator | Clear scope, technical quality, reproducible demo and evidence of teamwork | High | High | Milestone review, documentation and live demonstration |
| Project team / developers | Stable interfaces, clear responsibilities, testable integration | High | High | Shared repository, reviews and integration checkpoints |
| Legal professionals / domain reviewers | Accurate sources, traceable reasoning, transparent uncertainty | High | High | Validate source texts and evaluate fictional cases before real use |
| Knowledge-base owner | Source provenance, approval control and review accountability | High | High | Maintain approval register and document decisions |
| Legal researchers / students | Arabic search, understandable reports and source references | Medium | High | Usability feedback and guided demo scenarios |
| Demo visitors / potential clients | Convenient access and understandable limitations | Low | Medium | Public demonstration, clear privacy warning and scope statement |
| Hosting / platform provider | Compliance with platform limits and availability requirements | Medium | Low | Monitor runtime, dependencies and resource usage |

These are stakeholder categories and expected needs, not evidence of interviews, legal sign-off or formal stakeholder approval.

### 2.2 Power–interest matrix

| | Low or moderate interest | High interest |
|---|---|---|
| High influence | Hosting/platform governance — keep satisfied | DEPI evaluator, project team, legal reviewer, knowledge-base owner — manage closely |
| Lower influence | General observers — monitor | Legal researchers, students and demo users — keep informed |

### 2.3 User personas and use cases

**Legal researcher:** wants to locate relevant provisions, see citations and identify unverified material without treating search results as authoritative legal advice.

**Case reviewer:** wants to upload an anonymized case, select a detected case, examine claims and evidence, review contradictions and export a draft report.

**Knowledge-base reviewer:** wants to inspect provenance, record approval decisions and prevent pending sources from being promoted automatically.

**Project evaluator:** wants to understand the architecture, inspect source files and try a reproducible fictional sample.

| Use case | Actor | Expected outcome |
|---|---|---|
| UC-01 Analyze a case | Case reviewer | Structured draft with evidence, risks, sources and verification status |
| UC-02 Search legal material | Legal researcher | Relevant excerpts, source references and approval labels |
| UC-03 Review a source | Knowledge-base owner | Explicit review decision, reviewer name and review date recorded |
| UC-04 Export report | Case reviewer | Downloadable PDF or JSON output |
| UC-05 Demonstrate project | Evaluator / developer | Run fictional case and inspect workflow execution |

### 2.4 Responsibility matrix (proposed)

R = Responsible, A = Accountable, C = Consulted, I = Informed. This role-based matrix is a proposed management model.

| Work package | Project lead | Engineering team | KB owner / reviewer | DEPI evaluator |
|---|---|---|---|---|
| Scope and requirements | A | R | C | C |
| Knowledge base and provenance | C | R | A | I |
| Agents and workflow | A | R | C | I |
| UI, testing and deployment | A | R | C | I |
| Source approval | I | C | A/R | I |
| Documentation and demo | A | R | C | C |

### 2.5 Communication and acceptance
Suggested cadence: weekly milestone review, short integration check-ins during development, issue tracking in GitHub and a final live demonstration. Legal source approval remains a separate human review decision. User feedback should focus on readability, evidence traceability, error recovery and ease of finding source status.

## 3. Database Design

### 3.1 Actual storage architecture

Legal AI uses a **file-based knowledge base**, not a deployed relational SQL database. JSON stores structured legal entities; Excel retains source data; CSV records owner approvals; in-memory dictionaries and search indexes support retrieval; LangGraph and Streamlit session state hold case-analysis context. Runtime uploads and reports may be written to server storage. The model below is a logical entity-relationship design describing these existing relationships, not SQL tables implemented in the application.

| File / storage | Purpose |
|---|---|
| [articles.json](../knowledge_base/articles.json) | 549 legal articles, text, provenance and eligibility metadata |
| [judgments.json](../knowledge_base/judgments.json) | 12 commercial Court of Cassation judgment records |
| [relations.json](../knowledge_base/relations.json) | 26 article–judgment association records |
| [data_quality_report.json](../knowledge_base/data_quality_report.json) | Dataset counts, integrity checks and known limitations |
| [Source workbook](../data/cassation_commercial_dataset_FINAL_FIXED_4.xlsx) | Structured legal source data and related metadata |
| [article_approvals.csv](../approvals/article_approvals.csv) | Human review register; approval overrides are applied in memory |
| [demo_case.txt](../data/demo_case.txt) | Fictional sample for public demonstration |
| Runtime state / outputs | Parsed pages, extracted claims, evidence map, research, reasoning, citation reports and final report |

### 3.2 Logical ERD

```mermaid
erDiagram
    LEGAL_ARTICLE ||--o{ ARTICLE_JUDGMENT_RELATION : "is linked by"
    COURT_JUDGMENT ||--o{ ARTICLE_JUDGMENT_RELATION : "is linked by"
    LEGAL_ARTICLE ||--o| ARTICLE_APPROVAL : "may have"
    LEGAL_ARTICLE {
        string article_id PK
        int article_number UK
        string chapter
        string section
        string page_range
        text text
        string index_eligibility
        boolean include_in_rag
    }
    COURT_JUDGMENT {
        string case_id PK
        string appeal_number
        string judicial_year
        date session_date
        string legal_topic
        text merits
        text ruling
        string source_url
        string verification_status
        boolean include_in_rag
    }
    ARTICLE_JUDGMENT_RELATION {
        string relation_id PK
        string case_id FK
        string article_id FK
        int article_number FK
        text evidence_text
        text article_excerpt
        string relation_status
        string index_eligibility
    }
    ARTICLE_APPROVAL {
        int article_number PK
        string article_id FK
        string decision
        string reviewer
        date review_date
        text note
    }
```

An article may relate to many judgments, and a judgment may relate to many articles. The relation entity resolves this many-to-many association and preserves supporting excerpts. The approval register is modeled as at most one effective approval per article number, matching the runtime dictionary keyed by article number.

### 3.3 Data dictionary

| Entity | Key fields and types | Description / constraints |
|---|---|---|
| Legal article | article_id: string; article_number: integer; text: string | Stable ID and unique article number; legal text should not be empty. |
| Article metadata | chapter/section: nullable string; page_range: string; source_reference: object | Preserve origin and warnings; some metadata has known extraction defects. |
| Judgment | case_id: string; appeal_number/judicial_year: string; session_date: date string; facts/merits/ruling: text | Identifies a judgment and retains citation, URL and verification details. |
| Relation | relation_id: string; case_id/article_id: string; article_number: integer; excerpt_coverage: numeric | Links an existing judgment and article; supports evidence-based traceability. |
| Approval | article_number: integer; article_id: string; decision/reviewer: string; review_date: ISO date; note: text; supporting_judgments: string | Approved decisions require a valid ISO date and nonempty reviewer in the implementation. |
| Index metadata | index_verification_status/index_eligibility/index_reason: string; include_in_rag: boolean | Controls verified retrieval eligibility; does not by itself establish legal validity. |

Identifiers and foreign-key-like references are validated through the data preparation and quality checks, rather than enforced by a relational DBMS.

### 3.4 Runtime case data model

```mermaid
flowchart LR
    D[Input document] --> P[Parsed documents and pages]
    P --> C[Selected case]
    C --> U[Case understanding]
    U --> E[Evidence map]
    U --> R[Research results]
    R --> V[Verified sources and citation reports]
    C --> X[Contradictions]
    C --> L[Legal reasoning]
    E --> F[Final report]
    V --> F
    X --> F
    L --> F
    F --> Q[Final citation check]
    Q --> O[PDF and JSON exports]
```

The actual CaseState is a typed Python dictionary. It contains input_path, case_id, parsed, case, document, legal_info, case_understanding, evidence_map, research, citation_reports, verified_sources, contradictions, legal_reasoning, final_report, trace and errors. Session state tracks the selected input and case, analysis results and chat history. These objects are not persistent relational entities.

### 3.5 Retrieval and verification rules

The checked-in quality report records 549 articles, 12 judgments and 26 relations, with 22 distinct linked articles. At that baseline, all 549 articles await owner approval; 10 judgments and 13 relations are eligible for RAG; 2 judgments and 13 relations are excluded. The checked-in approval register contains pending decisions, not evidence of completed human approval.

A valid approval can promote an article to Eligible in the runtime copy. The case research RAG excludes unverified sources by default. The separate LegalSearch assistant can search all article texts and explicitly marks those not approved for reliance. Agent 7 checks citations before report publication. No result should be represented as independently confirmed law simply because it appears in the dataset.

![Verification design](diagrams/verification.png)

### 3.6 Integrity, privacy and future improvements

- Maintain unique article numbers, judgment IDs and relation IDs; check that associations reference existing records.
- Preserve source references, eligibility flags, review notes and metadata warnings.
- Do not automatically resolve ambiguous Arabic text, missing direct judgment URLs or source conflicts.
- Keep API secrets and generated outputs outside version control. Public users should not upload confidential documents: server-side storage and the absence of an implemented authentication/retention system limit privacy guarantees.
- Proposed production extension: migrate to PostgreSQL with unique and foreign-key constraints, reviewer audit history, authenticated per-user case isolation, encrypted storage, retention controls and an indexed retrieval layer. These are future recommendations, not implemented features.

## 4. UI/UX Design

### 4.1 User-centered design objectives
The interface prioritizes Arabic readers, minimal setup, clear next actions, readable legal sources and visible uncertainty. Case analysis and legal search share one Streamlit workspace. The UI uses a wide RTL layout, a hidden sidebar, navy-and-gold visual hierarchy, status banners, tables, expandable details, KPI cards and charts.

### 4.2 Information architecture

```mermaid
flowchart TD
    Home["Legal AI workspace"] --> Analysis["Case analysis"]
    Home --> Chat["Legal assistant"]
    Analysis --> Input["Demo or file upload"]
    Input --> Read["Read document"]
    Read --> Select["Select detected case"]
    Select --> Run["Analyze case"]
    Run --> Results["Results dashboard"]
    Results --> Tabs["Nine result tabs"]
    Results --> Export["PDF or JSON export"]
    Chat --> KB["Knowledge base scope"]
    Chat --> Current["Current case scope"]
    KB --> Answer["Excerpts and source status"]
    Current --> Answer
```

### 4.3 Screen specifications

| Screen / area | Key interface elements | User value |
|---|---|---|
| Workspace header | Arabic product title and two horizontal workspace options | Immediate navigation between analysis and legal assistant |
| Case input | Demo/upload selector, file picker, read action | Low-friction onboarding and supported file selection |
| Case selection | Detected case ID, type and page count; analyze button | Avoid analyzing the wrong case |
| Results overview | Verification banner and six KPI cards | Summarize strengths, weaknesses, risks, sources, contradictions and successful steps |
| Result tabs | Report, agent execution, case understanding, evidence, legal sources, contradictions, reasoning, final verification, document/OCR | Progressive disclosure of complex analysis |
| Report export | PDF and JSON download controls | Share or inspect the draft in appropriate formats |
| Legal assistant | Knowledge-base/current-case scope, chat input, clear chat, expandable article references | Contextual research and transparent approval labels |
| Error and empty states | Disabled actions, informational prompts, loading spinners and error messages | Guide the user and explain failed or unavailable steps |

### 4.4 Low-fidelity wireframes

These schematic wireframes document the existing layout concept; they are not screenshots or an independently tested redesign.

**Case analysis workspace — desktop layout (Arabic RTL)**

```text
┌──────────────────────────────────────────────────────────────┐
│           ⚖  المستشار القانوني الذكي | Legal AI              │
├──────────────────────────────────────────────────────────────┤
│        [ المساعد القانوني ]         [ تحليل قضية ]            │
├──────────────────────────────────────────────────────────────┤
│     [ Upload document / Demo ]          ملف القضية            │
│ [ Analyze ]       [ Select case ]         [ Read document ]  │
├──────────────────────────────────────────────────────────────┤
│                 Source verification status                    │
│ [Steps] [Contradictions] [Sources] [Risks] [Weaknesses] [Strengths]│
│        [ Download JSON ]         [ Download PDF ]             │
├──────────────────────────────────────────────────────────────┤
│       Report | Agents | Facts | Evidence | Sources | ...     │
│                    Selected result content                   │
└──────────────────────────────────────────────────────────────┘
```

**Legal assistant workspace**

```text
┌──────────────────────────────────────────────────────────────┐
│                      المساعد القانوني                        │
│          [ Current case ]       [ Knowledge base ]           │
│                         [ New chat ]                         │
├──────────────────────────────────────────────────────────────┤
│                           User question                      │
│                 Answer and relevant excerpts                 │
│             [ Expand article / review status ]               │
│             [ Source reference / related context ]           │
├──────────────────────────────────────────────────────────────┤
│                     اكتب سؤالك القانوني هنا…                  │
└──────────────────────────────────────────────────────────────┘
```

### 4.5 Visual design system

| Element | Actual design / intended usage |
|---|---|
| Navy (#14213D) | Primary text, header and visual hierarchy |
| Gold (#B08D57) | Accent, borders and emphasis |
| Light surfaces (#F7F8FA / #FBFAF7) | Main application background and configured theme |
| White (#FFFFFF) | Cards and content panels |
| Amiri | Arabic typeface distributed with the project |
| Red (#B3261E), amber (#C77700), green (#2E7D32) | High, medium and low risk indicators; retain textual labels |
| Layout | RTL, wide desktop workspace, horizontally scrollable tabs and reduced KPI columns on smaller screens |

Accessibility intentions: meaningful Arabic labels, readable hierarchy, textual status in addition to color, explicit errors and keyboard-compatible standard Streamlit controls. Formal WCAG conformance and full mobile-device testing have not been established.

### 4.6 User journey and usability acceptance checks

| Scenario | Expected behavior |
|---|---|
| First-time demo | Select fictional sample, read it, select a case and run analysis. |
| Unsupported or unreadable input | Show a helpful error or no-case message rather than inventing analysis. |
| New document selected | Clear stale case-analysis state so old results are not shown for a new input. |
| Current-case chat without analysis | Explain that a case must first be analyzed or knowledge-base scope selected. |
| Pending legal article | Display review status and source information, not a misleading approval claim. |
| Complete analysis | Show report and final citation status; make PDF/JSON available. |

Try the actual interface at [Legal AI Live Demo](https://legal-ai-depi-mh.streamlit.app/).

## 5. Implementation references and validation

| Reference | Evidence |
|---|---|
| [Streamlit application](../app.py) | Screen controls, RTL styling, state handling, result tabs, legal assistant and downloads |
| [LangGraph workflow](../legal_ai_workflow.py) | Agent orchestration, CaseState, source approval and retrieval logic |
| [Legal search](../legal_search.py) | Article search, case-context queries and approval status |
| [Report generation](../report_pdf.py) | Arabic PDF export |
| [Agent notebooks](../agents/) | Original team agent implementations required at runtime |
| [Data quality report](../knowledge_base/data_quality_report.json) | Entity counts, eligibility and documented source limitations |
| [Automated tests](../test_app.py) and [review tests](../test_article_review.py) | Integration smoke-test and source-review test definitions |
| [GitHub Actions](https://github.com/mohamedhesham6239/legal-ai/actions) | Automated Linux smoke-test runs and current results |

The documentation describes the published implementation, with planning estimates and future recommendations explicitly labeled. The project owner reported that the deployed application analyzed a case successfully. This is not a certification of legal correctness, source completeness, accessibility, security or production readiness.
