"""Legal AI — Case Reasoning & Strategy Engine: the integrated workflow.

Generated from Legal_AI_Integration.ipynb (same code as its cells). Importing this module loads the team's
agents from agents/, builds the search index and compiles the LangGraph workflow.
"""


# ===== Imports and project paths =====
import contextlib
import io
import json
import re
import sys
import time
import types
from collections import Counter
from copy import deepcopy
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, TypedDict

import nbformat
import openpyxl

import os
from legal_search import LegalSearch

PROJECT_DIR = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
ENV_FILE = PROJECT_DIR / ".env"
if ENV_FILE.exists():  # optional settings (see .env.example); real environment variables win
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())
AGENTS_DIR = PROJECT_DIR / "agents"
KB_DIR = PROJECT_DIR / "knowledge_base"
DATASET_XLSX = PROJECT_DIR / "data" / "cassation_commercial_dataset_FINAL_FIXED_4.xlsx"
CASE_PDF = PROJECT_DIR / "data" / "demo_case.txt"
OUTPUT_DIR = PROJECT_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)
MODELS_DIR = Path(os.environ.get("LEGAL_AI_MODELS_DIR") or PROJECT_DIR / "models")
APPROVALS_FILE = Path(os.environ.get("LEGAL_AI_APPROVALS_FILE") or PROJECT_DIR / "approvals" / "article_approvals.csv")
if os.environ.get("TESSERACT_CMD"):  # e.g. C:\Program Files\Tesseract-OCR\tesseract.exe on Windows
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = os.environ["TESSERACT_CMD"]
print("Project folder:", PROJECT_DIR)


# ===== Check the project files =====
TEAM_NOTEBOOKS = {
    "rag": "01_RAG.ipynb",
    "agent1": "Agent 1.ipynb",
    "agent2": "Agent 2.ipynb",
    "agent3": "Agent 3.ipynb",
    "agent4": "Agent 4.ipynb",
    "ocr": "Agent 5 OCR.ipynb",
    "document_parser": "Agent 5 Document_Parser.ipynb",
    "agent5": "Agent5.ipynb",
    "agent6": "Agent 6.ipynb",
    "agent7": "Agent 7.ipynb",
}
required_files = [AGENTS_DIR / name for name in TEAM_NOTEBOOKS.values()]
required_files += [KB_DIR / f"{name}.json" for name in ("articles", "judgments", "relations")]
required_files += [DATASET_XLSX, CASE_PDF]
missing_files = [str(path.relative_to(PROJECT_DIR)) for path in required_files if not path.exists()]
assert not missing_files, f"Missing project files: {missing_files}"
print("All", len(required_files), "required files found.")


# ===== Notebook loader =====
LOADED_CELLS = {}


def load_notebook_module(module_name, notebook_file, cells, prelude="", extra=None):
    """Execute the given code cells of a notebook as a new module registered under module_name."""
    notebook = nbformat.read(AGENTS_DIR / notebook_file, as_version=4)
    module = types.ModuleType(module_name)
    module.__file__ = str(AGENTS_DIR / notebook_file)
    module.__dict__.update(extra or {})
    sys.modules[module_name] = module  # lets other notebooks use "from module_name import ..."
    if prelude:
        exec(compile(prelude, f"<{module_name} prelude>", "exec"), module.__dict__)
    for index in cells:
        source_cell = notebook.cells[index]
        assert source_cell.cell_type == "code", f"{notebook_file} cell {index} is not a code cell"
        code = "\n".join(line for line in source_cell.source.splitlines() if not line.lstrip().startswith(("%", "!")))
        exec(compile(code, f"<{notebook_file} cell {index}>", "exec"), module.__dict__)
    LOADED_CELLS[module_name] = (notebook_file, list(cells))
    return module


# ===== Load RAG and hybrid search (01_RAG) =====
rag = load_notebook_module("rag", TEAM_NOTEBOOKS["rag"], cells=[4, 6, 8, 10, 14, 18, 20, 22, 26, 28, 30])
print("rag:", [name for name in ("tokenize", "build_chunks", "HybridSearch", "load_embedder") if hasattr(rag, name)])


# ===== Load OCR and Document Parser (Agent 5 OCR, Agent 5 Document_Parser) =====
ocr = load_notebook_module("ocr", TEAM_NOTEBOOKS["ocr"], cells=[2, 4, 6, 8, 10, 12])
# Bug fix: the parser's '%run "01_OCR.ipynb"' points to the old file name (now "Agent 5 OCR.ipynb"),
# so the OCR functions it needs are imported from the loaded ocr module instead.
document_parser = load_notebook_module("document_parser", TEAM_NOTEBOOKS["document_parser"],
                                       cells=[2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34],
                                       prelude="from ocr import RECORD_ID_PATTERN, clean_ocr_text, run_ocr\n")
print("ocr:", hasattr(ocr, "run_ocr"), "| document_parser:", hasattr(document_parser, "parse_pdf"))


# ===== Fix OCR — percentages =====
import cv2
import pytesseract

PERCENT_WORDS = {"بواقع", "بنسبة", "نسبة", "سعر", "فائدة", "الفائدة", "فوائد", "الفوائد", "عائد", "العائد", "قدرها"}
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def reread_number(image, left, top, width, height):
    """OCR one number again from its crop, enlarged, with digits and % only."""
    crop = image[max(0, top - 4):top + height + 4, max(0, left - 5):left + width + 5]
    crop = cv2.resize(crop, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    crop = cv2.copyMakeBorder(crop, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    return pytesseract.image_to_string(crop, lang="eng", config="--psm 7 -c tessedit_char_whitelist=0123456789%.").strip()


def repair_percentages(record):
    """Correct percentages misread by Arabic OCR on one page record of the document parser."""
    record.setdefault("ocr_corrections", [])
    image_path = Path(record.get("page_image") or "")
    if record.get("extraction_method") != "tesseract" or not image_path.is_file():
        return record
    image = ocr.preprocess_document(ocr.read_image(image_path))
    data = pytesseract.image_to_data(image, lang="ara", config="--oem 1 --psm 6", output_type=pytesseract.Output.DICT)
    words = [(i, data["text"][i].strip(" ،؛:.()»«")) for i in range(len(data["text"])) if data["text"][i].strip()]
    text = record["clean_text"]
    for position, (i, word) in enumerate(words):
        number = word.translate(ARABIC_DIGITS)
        neighbours = {words[p][1] for p in (position - 1, position + 1) if 0 <= p < len(words)}
        if not number.isdigit() or not neighbours & PERCENT_WORDS:
            continue
        reread = reread_number(image, data["left"][i], data["top"][i], data["width"][i], data["height"][i])
        digits = re.sub(r"[^0-9.]", "", reread)
        if "%" not in reread or not digits or digits == number:
            continue
        context = next(iter(neighbours & PERCENT_WORDS))
        corrected, count = re.subn(rf"({re.escape(context)}\s+){re.escape(word)}(?!\d)", rf"\g<1>{digits}%", text)
        if count:
            text = corrected
            record["ocr_corrections"].append({"document_id": record["document_id"], "page_number": record["page_number"],
                                              "context": context,
                                              "ocr_text": word, "corrected": f"{digits}%", "reread": reread})
    if record["ocr_corrections"]:
        record["clean_text"] = text
        record["fields"] = document_parser.extract_page_fields(text)
    return record


# ===== Load Agent 1 — Case Understanding =====
agent1 = load_notebook_module("agent1", TEAM_NOTEBOOKS["agent1"],
                              cells=[0, 2, 4, 7, 9, 11, 13, 15, 17, 19, 21, 25, 36, 39])
helpers_needed = ["iter_pages", "extract_parties", "extract_amounts", "extract_dates", "split_sentences", "sentence_at",
                  "_WORD", "call_llm_for_extraction"]
print("Agent 1 functions missing from the notebook:", [name for name in helpers_needed if not hasattr(agent1, name)])


# ===== Fix Agent 1 — missing helper functions =====
from datetime import date as _date

AGENT1_CURRENCIES = {"جنيه": "EGP", "جنيها": "EGP", "جنيهات": "EGP", "ج.م": "EGP", "EGP": "EGP",
                     "دولار": "USD", "USD": "USD", "يورو": "EUR"}
AGENT1_MULTIPLIERS = {"ألف": 1_000, "الف": 1_000, "مليون": 1_000_000}
AGENT1_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")


def _doc_name(doc):
    return doc.get("filename") or doc.get("document_id") or "unknown"


def iter_pages(doc):
    """Yield (document name, page number, page text) for one processed document or a list of them."""
    for one in doc if isinstance(doc, list) else [doc]:
        pages = one.get("pages") or [{"page_number": None, "text": one.get("text", "")}]
        for page in pages:
            yield _doc_name(one), page.get("page_number", page.get("sequence_number")), page.get("text") or ""


def split_sentences(text):
    """Sentences of a text as (start, end, sentence)."""
    return [(m.start(), m.end(), m.group().strip()) for m in re.finditer(r"[^.!؟?\n]+[.!؟?]*", text) if m.group().strip()]


def sentence_at(sentences, offset):
    """The sentence that contains the character offset."""
    return next((s for start, end, s in sentences if start <= offset < end), "")


_WORD = r"[^\W\d_]+"  # one word of letters (Arabic or Latin), no digits


def extract_parties(doc):
    """Parties written as 'المدعي: الاسم', plus the claimant/defendant found by the document parser."""
    roles = "|".join(re.escape(role) for role in sorted(agent1._ROLES, key=len, reverse=True))
    parties = []
    for name, page, text in iter_pages(doc):
        sentences = split_sentences(text)
        for match in re.finditer(rf"({roles})\s*[:：]\s*([^\n،؛.:]{{2,80}})", text):
            parties.append(agent1.Party(match.group(2).strip(), match.group(1),
                                        agent1.SourceRef(name, page, sentence_at(sentences, match.start()))))
        for role, key in (("المدعي", "claimant"), ("المدعى عليه", "defendant")):
            value = (doc.get("parser_fields") or {}).get(key) if isinstance(doc, dict) else None
            if value and value in text and not any(p.name == value for p in parties):
                parties.append(agent1.Party(value, role,
                                            agent1.SourceRef(name, page, sentence_at(sentences, text.find(value)))))
    return parties


def extract_amounts(doc):
    """Amounts like '1,200,000 جنيه' or '100 ألف جنيه' with their currency and source sentence."""
    currencies = "|".join(re.escape(c) for c in AGENT1_CURRENCIES)
    pattern = re.compile(rf"(\d[\d,]*(?:\.\d+)?)\s*(ألف|الف|مليون)?\s*({currencies})")
    amounts, seen = [], set()
    for name, page, text in iter_pages(doc):
        text = text.translate(AGENT1_DIGITS)
        sentences = split_sentences(text)
        for match in pattern.finditer(text):
            value = float(match.group(1).replace(",", "")) * AGENT1_MULTIPLIERS.get(match.group(2), 1)
            currency = AGENT1_CURRENCIES[match.group(3)]
            quote = sentence_at(sentences, match.start())
            if (value, currency, quote) not in seen:
                seen.add((value, currency, quote))
                amounts.append(agent1.Amount(value, currency, agent1.SourceRef(name, page, quote)))
    return amounts


def extract_dates(doc):
    """Valid dates (2025/03/10, 10/03/2025, 2025-03-10) as {'date': ISO date, 'source': SourceRef}."""
    found = []
    for name, page, text in iter_pages(doc):
        text = text.translate(AGENT1_DIGITS)
        sentences = split_sentences(text)
        for match in re.finditer(r"(?<!\d)(\d{1,4})[/-](\d{1,2})[/-](\d{1,4})(?!\d)", text):
            first, month, last = (int(x) for x in match.groups())
            year, day = (first, last) if first > 31 else (last, first)
            try:
                iso = _date(year, month, day).isoformat()
            except ValueError:
                continue  # not a real date (e.g. 31/02/2025): ignored instead of guessed
            if 1900 <= year <= 2100:
                found.append({"date": iso, "source": agent1.SourceRef(name, page, sentence_at(sentences, match.start()))})
    return found


def call_llm_for_extraction(full_text):
    raise RuntimeError("No LLM is configured for this project; Agent 1 uses its rule-based extraction.")


def split_into_sentences(text):
    """Agent 1's sentence splitter with one fix: re.MULTILINE, so '$' also matches at a line end. Without it a
    line that does not end with punctuation (a heading, or a sentence wrapped by OCR) was silently dropped."""
    sentences = []
    for match in re.compile(r"[^.!؟?\n]+(?:[.!؟?]+|$)", re.MULTILINE).finditer(text):
        sentence = match.group().strip()
        if sentence:
            start = match.start() + len(match.group()) - len(match.group().lstrip())
            sentences.append({"text": sentence, "start": start, "end": start + len(sentence)})
    return sentences


for helper in (iter_pages, split_sentences, sentence_at, extract_parties, extract_amounts, extract_dates,
               call_llm_for_extraction, split_into_sentences):
    setattr(agent1, helper.__name__, helper)
agent1._WORD = _WORD
print("Still missing:", [name for name in helpers_needed if not hasattr(agent1, name)] or "none")


# ===== Configure Agent 1 for commercial cases =====
agent1._CASE_KEYWORDS["تجارية"] += ["تجاري", "تجارية", "الدائرة التجارية", "قانون التجارة", "توريد"]
agent1.CLAIM_KEYWORDS += ["تطلب", "يطلب", "إلزام"]
agent1._ISSUE_RULES += [
    (("الفوائد", "فوائد", "العائد", "الفائدة"), "مدى استحقاق العائد أو الفائدة على الدين التجاري وسعرها وتاريخ بدء احتسابها؟"),
    (("شيك", "كمبيالة", "سند لأمر"), "ما مواعيد تقديم الورقة التجارية ومدة تقادم دعاوى الرجوع الناشئة عنها؟"),
]
print("commercial keywords:", agent1._CASE_KEYWORDS["تجارية"])


# ===== Load Agent 2 — Evidence Analysis =====
agent2 = load_notebook_module("agent2", TEAM_NOTEBOOKS["agent2"], cells=[1, 3, 5, 7, 9, 11, 13, 15],
                              extra={"extract_legal_information": agent1.extract_legal_information,
                                     "build_case_understanding": agent1.build_case_understanding})
print("agent2:", hasattr(agent2, "build_evidence_map"))


# ===== Fix Agent 2 — words with a one-letter prefix =====
original_evidence_tokens = agent2.evidence_tokens


def evidence_tokens_with_prefixes(text):
    tokens = original_evidence_tokens(text)
    extra = set()
    for token in tokens:
        if token[:1] in "وبلفك" and len(token) >= 4 and not token[1:].isdigit():
            word = token[1:]
            extra.add(word[2:] if word.startswith("ال") and len(word) > 4 else word)
    return tokens | extra


agent2.evidence_tokens = evidence_tokens_with_prefixes

demo_namespace = dict(agent2.__dict__)  # a copy: the demo's own extract_legal_information stays inside it
demo_source = nbformat.read(AGENTS_DIR / TEAM_NOTEBOOKS["agent2"], as_version=4).cells[17].source
with contextlib.redirect_stdout(io.StringIO()) as demo_output:
    exec(compile(demo_source, "<Agent 2 demo cell 17>", "exec"), demo_namespace)
print("\n".join(line for line in demo_output.getvalue().splitlines() if line.startswith(("PASS", "All "))))


# ===== Load Agent 3 — Legal Research =====
RAG_IMPORTS = ("import re\nfrom pathlib import Path\n"
               "from rag import HybridSearch, build_chunks, expand_query, load_knowledge_base, load_reranker, "
               "normalize_arabic, stem, tokenize\n")
agent3 = load_notebook_module("agent3", TEAM_NOTEBOOKS["agent3"], cells=[4, 6, 8, 10], prelude=RAG_IMPORTS)
print("agent3:", hasattr(agent3, "research"))


# ===== Load Agent 4 — Contradiction Detection =====
agent4 = load_notebook_module("agent4", TEAM_NOTEBOOKS["agent4"], cells=list(range(2, 33, 2)))
print("agent4:", hasattr(agent4, "analyze_case"))


# ===== Load Agent 5 — Legal Reasoning =====
# Bug fix: '%run "02_Document_Parser.ipynb"' points to an old file name; the parser module is imported instead.
agent5 = load_notebook_module("agent5", TEAM_NOTEBOOKS["agent5"], cells=list(range(2, 31, 2)),
                              prelude="from document_parser import *\n")
print("agent5:", hasattr(agent5, "analyze_case"))


# ===== Load Agent 6 — Strategy and Final Report =====
agent6 = load_notebook_module("agent6", TEAM_NOTEBOOKS["agent6"], cells=list(range(1, 16, 2)))
print("agent6:", hasattr(agent6, "generate_legal_report"))


# ===== Load Agent 7 — Citation Verification =====
agent7 = load_notebook_module("agent7", TEAM_NOTEBOOKS["agent7"], cells=list(range(4, 23, 2)), prelude=RAG_IMPORTS)
print("agent7:", hasattr(agent7, "verify_answer"))


# ===== Knowledge base and dataset check =====
knowledge_base = rag.load_knowledge_base(KB_DIR)
workbook = openpyxl.load_workbook(DATASET_XLSX, read_only=True)


def sheet_records(sheet_name):
    rows = list(workbook[sheet_name].iter_rows(values_only=True))
    return [dict(zip(rows[0], row)) for row in rows[1:] if any(value is not None for value in row)]


def same_text(first, second):
    return " ".join(str(first or "").split()) == " ".join(str(second or "").split())


dataset_judgments = {row["Case_ID"]: row for row in sheet_records("الأحكام_التجارية_RAG")}
dataset_relations = {(row["Case_ID"], int(row["رقم المادة (Article_Number)"])) for row in sheet_records("علاقات_الأحكام_بالمواد")}
dataset_articles = {int(row["Article_Number"]): row["Text"] for row in sheet_records("By_Article") if row["Article_Number"]}
kb_judgments = {j["case_id"]: j for j in knowledge_base["judgments"]}
kb_articles = {int(a["article_number"]): a["text"] for a in knowledge_base["articles"]}
dataset_checks = {
    "judgment IDs": set(dataset_judgments) == set(kb_judgments),
    "judgment statuses": all(dataset_judgments[i]["حالة التحقق (Verification_Status)"] == kb_judgments[i]["verification_status"]
                             for i in kb_judgments if i in dataset_judgments),
    "judgment texts": all(same_text(dataset_judgments[i][column], kb_judgments[i][key]) for i in kb_judgments if i in dataset_judgments
                          for column, key in (("الوقائع (Facts)", "facts"), ("الحيثيات (Merits)", "merits"), ("المنطوق (Ruling)", "ruling"))),
    "RAG decision vs eligibility": all((dataset_judgments[i]["RAG_Decision"] == "ALLOW_WITH_SOURCE") == (kb_judgments[i]["index_eligibility"] == "Eligible")
                                       for i in kb_judgments if i in dataset_judgments),
    "relations": dataset_relations == {(r["case_id"], int(r["article_number"])) for r in knowledge_base["relations"]},
    "article numbers": set(dataset_articles) == set(kb_articles),
    "article texts": all(same_text(dataset_articles[n], kb_articles[n]) for n in kb_articles if n in dataset_articles),
}
for name, records in knowledge_base.items():
    print(f"{name:10} {len(records):4} | {dict(Counter(r['index_eligibility'] for r in records))}")
for name, passed in dataset_checks.items():
    print(f"  {'OK  ' if passed else 'DIFF'} {name}")


# ===== Knowledge base approval policy =====
policy = Counter((kind, record["index_eligibility"], record["include_in_rag"])
                 for kind, records in knowledge_base.items() for record in records)
for (kind, eligibility, in_rag), count in sorted(policy.items()):
    print(f"{kind:10} {eligibility:24} include_in_rag={in_rag!s:5} {count:4}")
policy_violations = [r.get("article_id") or r.get("case_id") or r.get("relation_id")
                     for records in knowledge_base.values() for r in records
                     if r["include_in_rag"] and r["index_eligibility"] != "Eligible"]
assert not policy_violations, policy_violations

eligible_judgments = {j["case_id"] for j in knowledge_base["judgments"] if j["index_eligibility"] == "Eligible"}
approval_queue = {}
for relation in knowledge_base["relations"]:
    if relation["case_id"] in eligible_judgments:
        article = next(a for a in knowledge_base["articles"] if int(a["article_number"]) == int(relation["article_number"]))
        entry = approval_queue.setdefault(int(relation["article_number"]), {
            "article_number": int(relation["article_number"]), "article_id": article["article_id"],
            "current_status": article["index_eligibility"], "approved": False, "supporting_judgments": [],
            "relation_evidence": []})
        entry["supporting_judgments"].append(relation["case_id"])
        entry["relation_evidence"].append({"relation_id": relation["relation_id"], "relation_status": relation["relation_status"],
                                           "excerpt_check": relation.get("excerpt_check"), "evidence_text": relation["evidence_text"]})
approval_queue = sorted(approval_queue.values(), key=lambda e: (-len(e["supporting_judgments"]), e["article_number"]))
(OUTPUT_DIR / "article_approval_queue.json").write_text(json.dumps(approval_queue, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\napproved articles: 0 | articles proposed for owner review: {len(approval_queue)}",
      [e["article_number"] for e in approval_queue])

kb_article_status = {int(a["article_number"]): a["index_eligibility"] for a in knowledge_base["articles"]}


# ===== Owner approval register =====
import csv
from datetime import date as calendar_date

APPROVAL_COLUMNS = ["article_number", "article_id", "decision", "reviewer", "review_date", "note", "supporting_judgments"]


def write_approval_template(path, queue):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=APPROVAL_COLUMNS)
        writer.writeheader()
        for entry in queue:
            writer.writerow({"article_number": entry["article_number"], "article_id": entry["article_id"],
                             "decision": "Pending", "reviewer": "", "review_date": "", "note": "",
                             "supporting_judgments": " ".join(entry["supporting_judgments"])})


def load_owner_approvals(path):
    """Signed approvals {article_number: row} and the rows that were rejected as incomplete."""
    approved, invalid = {}, []
    if not path.exists():
        return approved, invalid
    with open(path, newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            if (row.get("decision") or "").strip().lower() != "approved":
                continue
            try:
                calendar_date.fromisoformat((row.get("review_date") or "").strip())
                number = int(row["article_number"])
            except ValueError:
                invalid.append(row)
                continue
            if not (row.get("reviewer") or "").strip():
                invalid.append(row)
                continue
            approved[number] = row
    return approved, invalid


def apply_owner_approvals(base, approved):
    """A copy of the knowledge base where only signed approved articles become Eligible."""
    updated = deepcopy(base)
    for article in updated["articles"]:
        row = approved.get(int(article["article_number"]))
        if row:
            article.update({"index_eligibility": "Eligible", "include_in_rag": True,
                            "index_verification_status": "Owner_Approved",
                            "owner_approval": {"reviewer": row["reviewer"].strip(), "review_date": row["review_date"].strip(),
                                               "note": (row.get("note") or "").strip()}})
    return updated


if not APPROVALS_FILE.exists():
    write_approval_template(APPROVALS_FILE, approval_queue)
owner_approvals, invalid_approvals = load_owner_approvals(APPROVALS_FILE)
knowledge_base = apply_owner_approvals(knowledge_base, owner_approvals)
full_legal_search = LegalSearch(knowledge_base)
kb_article_status = {int(a["article_number"]): a["index_eligibility"] for a in knowledge_base["articles"]}
APPROVAL_STATUS = {"register": str(APPROVALS_FILE.relative_to(PROJECT_DIR)) if APPROVALS_FILE.is_relative_to(PROJECT_DIR)
                   else str(APPROVALS_FILE),
                   "approved_articles": sorted(owner_approvals), "incomplete_rows": len(invalid_approvals),
                   "pending_articles": sum(a["index_eligibility"] != "Eligible" for a in knowledge_base["articles"])}
print(json.dumps(APPROVAL_STATUS, ensure_ascii=False))


# ===== Test the approval mechanism =====
import tempfile

with tempfile.TemporaryDirectory() as folder:
    test_register = Path(folder) / "approvals.csv"
    write_approval_template(test_register, approval_queue[:3])
    rows = list(csv.DictReader(open(test_register, encoding="utf-8-sig")))
    rows[0].update(decision="Approved", reviewer="Test Reviewer", review_date="2026-12-01")  # complete
    rows[1].update(decision="Approved", reviewer="", review_date="2026-12-01")              # no reviewer
    rows[2].update(decision="Approved", reviewer="Test Reviewer", review_date="01/12/2026")  # invalid date
    with open(test_register, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=APPROVAL_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    test_approved, test_invalid = load_owner_approvals(test_register)
    test_kb = apply_owner_approvals(knowledge_base, test_approved)
newly_eligible = [int(a["article_number"]) for a in test_kb["articles"]
                  if a["index_eligibility"] == "Eligible" and kb_article_status[int(a["article_number"])] != "Eligible"]
print("approved by the test register:", sorted(test_approved), "| ignored rows:", len(test_invalid),
      "| newly eligible:", newly_eligible)
assert newly_eligible == [int(rows[0]["article_number"])] and len(test_invalid) == 2
assert kb_article_status == {int(a["article_number"]): a["index_eligibility"] for a in knowledge_base["articles"]}


# ===== Embedding model and reranker =====
rag.LOCAL_MODEL_FOLDER = MODELS_DIR / "paraphrase-multilingual-MiniLM-L12-v2"
LOCAL_RERANKER_FOLDER = MODELS_DIR / "mmarco-mMiniLMv2-L12-H384-v1"


def load_project_embedder(texts):
    embedder = rag.load_embedder(texts)
    is_model = isinstance(embedder, rag.SentenceTransformerEmbedder)
    if is_model and not rag.LOCAL_MODEL_FOLDER.exists():
        embedder.model.save(str(rag.LOCAL_MODEL_FOLDER))  # offline copy for the next runs
    return embedder, is_model


def load_project_reranker():
    reranker = rag.load_reranker(str(LOCAL_RERANKER_FOLDER) if LOCAL_RERANKER_FOLDER.exists() else rag.RERANK_MODEL)
    if reranker is not None and not LOCAL_RERANKER_FOLDER.exists():
        reranker.save(str(LOCAL_RERANKER_FOLDER))
    return reranker


INCLUDE_UNVERIFIED_SOURCES = False  # verification policy: only Eligible records are searched
search_chunks = rag.build_chunks(knowledge_base, include_unverified=INCLUDE_UNVERIFIED_SOURCES)
embedder, multilingual_model_loaded = load_project_embedder([c["search_text"] for c in search_chunks])
reranker = load_project_reranker()
EMBEDDING_STATUS = {
    "embedding_model": embedder.name,
    "multilingual_model_loaded": multilingual_model_loaded,
    "reranker": rag.RERANK_MODEL if reranker is not None else "lexical reranking (fallback)",
    "fallback_warning": None if multilingual_model_loaded else (
        f"The multilingual model {rag.SEMANTIC_MODEL} could not be loaded here; the hybrid search used the offline "
        "LSA fallback. Save the model in models/ or allow the download to restore it."),
}
print(json.dumps(EMBEDDING_STATUS, ensure_ascii=False, indent=2))


# ===== Search index, citation index and article sources =====
search_index = rag.HybridSearch(search_chunks, embedder=embedder, reranker=reranker)
kb_index = agent7.build_kb_index(knowledge_base)
article_sources = agent5.load_legal_sources(DATASET_XLSX)
for number, source in article_sources.items():
    source["verification_status"] = kb_article_status.get(number, "Not_In_Knowledge_Base")  # never 'Verified' here
print("search:", len(search_index.chunks), "chunks | model:", search_index.embedder.name)
print("Agent 7 index:", len(kb_index["articles"]), "articles,", len(kb_index["judgments"]), "judgments")
print("Agent 5 article texts:", len(article_sources))


# ===== Fix Agent 4 — false date contradictions =====
def without_header(text):
    """Drop the lines before the first section heading (court, parties, notice date); keep the text if none."""
    lines = text.splitlines()
    first = next((i for i, line in enumerate(lines) if document_parser.section_heading(line.strip())), None)
    return "\n".join(lines[first:]) if first is not None else text


DOCUMENT_DATE = re.compile(r"مؤرخ\S*\s+(?:في\s+)?(\d{1,4})[/-](\d{1,2})[/-](\d{1,4})")


def is_document_date(claim):
    """True when the claim's value is written as the date of a document: '... مؤرخ في 2025/09/15'."""
    for match in DOCUMENT_DATE.finditer(claim["evidence"].translate(ARABIC_DIGITS)):
        first, month, last = (int(x) for x in match.groups())
        year, day = (first, last) if first > 31 else (last, first)
        if f"{year:04d}-{month:02d}-{day:02d}" == claim["normalized_value"]:
            return True
    return False


def review_document_dates(agent4_result):
    """Move date 'contradictions' between dates of different documents to needs_review (nothing is deleted)."""
    result = deepcopy(agent4_result)
    kept = []
    for item in result["contradictions"]:
        claims = item["claims"]
        if (item["fact_type"] == "date" and all(is_document_date(c) for c in claims)
                and len({(c["source_id"], c["sentence_index"]) for c in claims}) == len(claims)):
            item["review_reasons"] = ["القيم تواريخ مستندات مختلفة (مؤرخ في ...) وليست نفس الواقعة؛ تحتاج مراجعة."]
            result["needs_review"].append(item)
        else:
            kept.append(item)
    result["contradictions"] = kept
    severities = Counter(item["severity"] for item in kept)
    result["summary"].update({"contradictions_count": len(kept), "high": severities["High"],
                              "medium": severities["Medium"], "low": severities["Low"],
                              "needs_review_count": len(result["needs_review"])})
    return result


agent4_sample_namespace = dict(agent4.__dict__)
exec(compile(nbformat.read(AGENTS_DIR / TEAM_NOTEBOOKS["agent4"], as_version=4).cells[34].source, "<Agent 4 sample>", "exec"),
     agent4_sample_namespace)
agent4_sample = agent4_sample_namespace["CASE_CONTRADICTIONS"]
sample_cleaned = deepcopy(agent4_sample)
for sample_document in sample_cleaned["documents"]:
    for sample_page in sample_document.get("pages") or [sample_document]:
        sample_page["text"] = without_header(sample_page.get("text", ""))
before_fix = agent4.analyze_case(agent4_sample)["summary"]
after_fix = review_document_dates(agent4.analyze_case(sample_cleaned))["summary"]
print("Agent 4 sample, original:", before_fix)
print("Agent 4 sample, with the fix:", after_fix)
assert before_fix == after_fix


# ===== Shared state =====
import operator
from typing import Annotated


class CaseState(TypedDict, total=False):  # final_report also holds the final citation check
    # input
    input_path: str
    case_id: Optional[str]
    # document processing and OCR
    parsed: Dict[str, Any]            # document parser handoff: documents, pages and detected cases
    case: Dict[str, Any]              # the selected case (parser format, used by Agent 5)
    document: Dict[str, Any]          # the same case in Agent 1 document format
    # agents
    legal_info: Dict[str, Any]        # Agent 1 extraction
    case_understanding: Any           # Agent 1
    evidence_map: Any                 # Agent 2
    research: List[Dict[str, Any]]    # Agent 3, one result per question
    citation_reports: List[Dict[str, Any]]  # Agent 7, one report per Agent 3 answer
    verified_sources: List[Dict[str, Any]]  # sources that passed Agent 7
    contradictions: Dict[str, Any]    # Agent 4
    legal_reasoning: Dict[str, Any]   # Agent 5
    final_report: Dict[str, Any]      # Agent 6
    # bookkeeping
    trace: Annotated[List[Dict[str, Any]], operator.add]
    errors: Annotated[List[str], operator.add]


# ===== Adapter: input files to cases =====
PARSED_FILES = {}
IMAGE_SUFFIXES = document_parser.SUPPORTED_IMAGES


def text_file_records(path):
    """DOCX/TXT through Agent 1's processor, converted to the parser's page records."""
    processed = agent1.process_document(str(path))
    document_id = document_parser.make_document_id(path)
    records = []
    for number, page in enumerate(processed["pages"], 1):
        text = page.get("text") or ""
        records.append(document_parser.make_page_record(
            path, document_id, number, "", text, page.get("confidence", 1.0), f"{processed['file_type']}_text",
            list(dict.fromkeys(ocr.RECORD_ID_PATTERN.findall(text)))))
    return records


def parse_input_file(path):
    path = Path(path)
    if str(path) not in PARSED_FILES:
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            records = document_parser.parse_pdf(path, output_dir=OUTPUT_DIR / "rendered_pages")
        elif suffix in IMAGE_SUFFIXES:
            records = [document_parser.parse_image(path)]
        elif suffix in (".docx", ".txt"):
            records = text_file_records(path)
        else:
            raise ValueError(f"Unsupported file type: {path.name}")
        records = [repair_percentages(record) for record in records]
        PARSED_FILES[str(path)] = document_parser.build_handoff_payload(records)
        PARSED_FILES[str(path)]["ocr_corrections"] = [c for r in records for c in r.get("ocr_corrections", [])]
    return PARSED_FILES[str(path)]


def case_ocr_corrections(parsed, case):
    return [c for c in parsed.get("ocr_corrections", [])
            if c["document_id"] == case["document_id"] and c["page_number"] in case["page_numbers"]]


def select_case(parsed, case_id=None):
    """The requested case, otherwise the first lawsuit, otherwise the first case."""
    cases = parsed["cases"]
    if case_id:
        return next(c for c in cases if c["case_id"] == case_id)
    return next((c for c in cases if c["case_type"] == "lawsuit"), cases[0])


# ===== Adapter: case to Agent 1 and Agent 4 formats =====
def join_wrapped_lines(text):
    """OCR keeps the printed line breaks, so one sentence can be split over two lines. A line is joined with the
    next one unless it ends a sentence (. : ؛ ! ؟), or one of the two lines is a section heading or a list item."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    joined = []
    for line in lines:
        is_heading = document_parser.section_heading(line) is not None
        previous_is_heading = bool(joined) and document_parser.section_heading(joined[-1]) is not None
        if (joined and not is_heading and not previous_is_heading
                and not joined[-1].endswith((".", ":", "؛", "!", "؟", "?")) and not line.startswith(("-", "—"))):
            joined[-1] += " " + line
        else:
            joined.append(line)
    return "\n".join(joined)


def case_to_agent1_document(case, parsed):
    methods = {page["page_number"]: page for document in parsed["documents"] for page in document["pages"]
               if document["document_id"] == case["document_id"]}
    pages = []
    for page in case["pages"]:
        method = methods.get(page["page_number"], {}).get("extraction_method", "")
        pages.append({"page_number": page["page_number"], "text": join_wrapped_lines(page["clean_text"]),
                      "ocr_used": method not in ("pdf_text", "docx_text", "txt_text"),
                      "confidence": page.get("ocr_confidence") or 0.0, "extraction_method": method})
    return {
        "document_id": case["case_id"],
        "filename": case["document_name"],
        "file_type": Path(case["document_name"]).suffix.lstrip(".").lower(),
        "source": "Document Parser",
        "ocr_used": any(p["ocr_used"] for p in pages),
        "avg_confidence": round(sum(p["confidence"] for p in pages) / len(pages), 4) if pages else 0.0,
        "text": "\n".join(p["text"] for p in pages),
        "pages": pages,
        "parser_fields": case["fields"],
    }


def case_to_agent4_input(case):
    return {"case_id": case["case_id"],
            "documents": [{"source_id": case["document_name"],
                           "pages": [{"page": p["page_number"], "text": join_wrapped_lines(without_header(p["clean_text"]))}
                                     for p in case["pages"]]}]}


# ===== Adapter: research questions and verified sources =====
MAX_RESEARCH_QUESTIONS = 4


def research_questions(case_understanding, case):
    questions = [issue.question for issue in case_understanding.legal_issues]
    if case["fields"].get("legal_topic"):
        questions.append(case["fields"]["legal_topic"])
    return list(dict.fromkeys(questions))[:MAX_RESEARCH_QUESTIONS]


def case_facts_text(case_understanding, document):
    facts = " ".join(fact.text for fact in case_understanding.facts[:5])
    return facts or document["text"][:1500]


def verified_legal_sources(research_results, citation_reports):
    """Sources of Agent 3 answers whose citations Agent 7 found without serious issues. Each answer line is matched
    back to the Agent 3 point it came from, so a judgment and its relation (same citation) are not mixed up."""
    sources = {}
    for result, report in zip(research_results, citation_reports):
        points = {" ".join(p["text"].split()): p for p in result["points"]}
        records = {s["source_id"]: s for s in result["sources"]}
        for claim in report["claims"]:
            quote = " ".join(re.sub(r"\[[^\]]*\]", " ", claim["claim"]).strip(" -").split())
            point = points.get(quote)
            for check in claim["citations"]:
                if not point or set(check["issues"]) & agent7.SERIOUS_ISSUES or check["citation"] != point["citation"]:
                    continue
                record = records[point["source_id"]]
                entry = sources.setdefault(point["source_id"], {
                    "citation": point["citation"], "source_id": point["source_id"],
                    "verification_status": record["verification_status"],
                    "index_eligibility": record["index_eligibility"],
                    "questions": [], "quotes": [], "agent7_status": check["issues"] or ["supported"]})
                entry["questions"] = list(dict.fromkeys(entry["questions"] + [result["question"]]))
                entry["quotes"] = list(dict.fromkeys(entry["quotes"] + [quote]))
    return list(sources.values())


# ===== Adapter: Agent 4 and Agent 5 outputs for Agent 6 =====
def contradictions_for_agent6(agent4_result):
    items = []
    for number, item in enumerate(agent4_result.get("contradictions", []), 1):
        items.append({
            "id": f"CON{number}",
            "description": f"{item['fact_type_label']} - {item['event_label']}: {item['difference']}",
            "severity": item["severity"].lower(),
            "recommended_action": item.get("recommended_action"),
            "claims": item.get("claims", []),
        })
    return {"contradictions": items}


# ===== Merge Agent 5 into Agent 6 =====
RISK_ORDER = {"high": 0, "medium": 1, "low": 2}


def agent5_quotes(reasoning, basis):
    quotes = {e["evidence_id"]: e["quote"] for e in reasoning.get("evidence", [])}
    return " | ".join(quotes[b][:200] for b in basis if b in quotes)


def generate_report_with_reasoning(agent1_output, agent2_output, agent3_output, agent4_output, agent5_output):
    data = agent6.prepare_strategy_input(agent1_output, agent2_output, agent3_output, agent4_output, agent5_output)
    case_data = data["case_understanding"]
    strengths, weaknesses = agent6.analyze_case_strengths_weaknesses(data)
    risks = agent6.assess_legal_risks(data)
    reasoning = data["legal_reasoning"] or {}

    for item in reasoning.get("strengths", []):
        strengths.append(agent6.AssessmentPoint(f"S{len(strengths) + 1}", item["point"],
                                                "Agent 5: " + agent5_quotes(reasoning, item["basis"]),
                                                [f"A5-{b}" for b in item["basis"]]))
    for item in reasoning.get("weaknesses", []):
        weaknesses.append(agent6.AssessmentPoint(f"W{len(weaknesses) + 1}", item["point"],
                                                 "Agent 5: " + agent5_quotes(reasoning, item["basis"]),
                                                 [f"A5-{b}" for b in item["basis"]]))
    for item in reasoning.get("legal_risks", []):
        level = str(item.get("level", "medium")).lower()
        risks.append(agent6.LegalRisk(f"R{len(risks) + 1}", item["point"], level if level in RISK_ORDER else "medium",
                                      "Agent 5: " + agent5_quotes(reasoning, item["basis"]),
                                      item.get("mitigation") or "مراجعة المستندات المتعلقة بهذا الخطر.",
                                      [f"A5-{b}" for b in item["basis"]]))
    risks.sort(key=lambda risk: RISK_ORDER[risk.level])

    strategies = agent6.generate_legal_strategies(data, strengths, weaknesses, risks)
    next_steps = agent6.generate_next_steps(data, strategies, risks)
    conclusion = agent6.generate_conclusion(data, strengths, weaknesses, risks)
    report = agent6.LegalReport(
        case_summary=case_data.get("summary", "غير متاح"), case_type=case_data.get("case_type", "غير محدد"),
        parties=case_data["parties"], facts=case_data["facts"], claims=case_data["claims"], amounts=case_data["amounts"],
        timeline=case_data["timeline"], legal_issues=case_data["legal_issues"], strengths=strengths,
        weaknesses=weaknesses, evidence_map=data["evidence_map"], contradictions=data["contradictions"],
        legal_sources=data["legal_sources"], legal_reasoning=data["legal_reasoning"], risks=risks,
        missing_documents=data["evidence_map"]["missing_documents"], strategies=strategies, next_steps=next_steps,
        conclusion=conclusion, verification_status="pending", warnings=data["warnings"]).to_dict()
    report["merged_from_agent5"] = {key: len(reasoning.get(key, [])) for key in ("strengths", "weaknesses", "legal_risks")}
    return report


# ===== Final citation check after Agent 6 =====
REPORT_TEXT_FIELDS = ("case_summary", "strengths", "weaknesses", "risks", "strategies", "next_steps", "conclusion")


def report_texts(report):
    """All human-readable strings of the report sections that may mention a legal source."""
    texts = []

    def collect(value):
        if isinstance(value, str):
            texts.append(value)
        elif isinstance(value, dict):
            for item in value.values():
                collect(item)
        elif isinstance(value, list):
            for item in value:
                collect(item)

    for key in REPORT_TEXT_FIELDS:
        collect(report.get(key))
    reasoning = report.get("legal_reasoning") or {}
    for key in ("strengths", "weaknesses", "legal_risks", "counterarguments", "conclusion"):
        collect(reasoning.get(key))
    return texts


def check_final_report(report):
    source_checks = []
    for source in report["legal_sources"]:
        for quote in source["quotes"]:
            claim = agent7.verify_answer(f"- {quote} [{source['citation']}]", kb_index)["claims"][0]
            source_checks.append({"citation": source["citation"], "source_id": source["source_id"],
                                  "supported": claim["supported"],
                                  "issues": sorted({i for c in claim["citations"] for i in c["issues"]})})
    mentions = {}
    for text in report_texts(report):
        articles, other_law, case_ids, _ = agent7.find_citations(text)
        for number in articles:
            status = kb_article_status.get(number)
            mentions[f"المادة {number}"] = "not_found" if status is None else (
                "approved" if status == "Eligible" else f"not_approved ({status})")
        for number in other_law:
            mentions[f"المادة {number} (قانون آخر)"] = "other_law"
        for case_id in case_ids:
            record = kb_index["judgments"].get(case_id)
            mentions[case_id] = "not_found" if record is None else (
                "approved" if record["index_eligibility"] == "Eligible" else f"not_approved ({record['index_eligibility']})")
    problems = [f"{c['citation']}: {', '.join(c['issues']) or 'unsupported'}" for c in source_checks if not c["supported"]]
    problems += [f"{name}: {status}" for name, status in mentions.items()
                 if status != "approved" and not status.startswith("not_approved (Pending")]
    pending = [name for name, status in mentions.items() if status.startswith("not_approved (Pending")]
    if problems:
        status = "needs_review"
    elif not source_checks:
        status = "no_verified_sources"
    elif pending:
        status = "verified_with_pending_articles"
    else:
        status = "citations_verified"
    return {"source_quotes_checked": len(source_checks), "source_quotes_supported": sum(c["supported"] for c in source_checks),
            "source_checks": source_checks, "mentions": mentions, "problems": problems,
            "pending_approval": pending, "status": status}


# ===== Workflow nodes =====
def run_step(name, function):
    def node(state):
        started = time.time()
        try:
            update = function(state) or {}
            status, errors = "ok", []
        except Exception as error:
            update, status, errors = {}, "error", [f"{name}: {type(error).__name__}: {error}"]
        update["trace"] = [{"step": name, "status": status, "seconds": round(time.time() - started, 2)}]
        update["errors"] = errors
        return update
    return node


def process_documents(state):
    parsed = parse_input_file(state["input_path"])
    case = select_case(parsed, state.get("case_id"))
    return {"parsed": parsed, "case": case, "document": case_to_agent1_document(case, parsed)}


def agent1_case_understanding(state):
    legal_info = agent1.extract_legal_information_hybrid(state["document"], use_llm=False)
    return {"legal_info": legal_info,
            "case_understanding": agent1.build_case_understanding(state["document"], legal_info)}


def agent2_evidence(state):
    return {"evidence_map": agent2.build_evidence_map(state["document"], state["case_understanding"], state["legal_info"])}


def agent3_research(state):
    facts = case_facts_text(state["case_understanding"], state["document"])
    return {"research": [agent3.research(question, search_index, case_facts=facts)
                         for question in research_questions(state["case_understanding"], state["case"])]}


def agent7_citations(state):
    reports = [agent7.verify_answer(result["answer_text"], kb_index) for result in state["research"]]
    return {"citation_reports": reports, "verified_sources": verified_legal_sources(state["research"], reports)}


def agent4_contradictions(state):
    return {"contradictions": review_document_dates(agent4.analyze_case(case_to_agent4_input(state["case"])))}


def agent5_reasoning(state):
    return {"legal_reasoning": agent5.analyze_case(state["case"], article_sources)}


def agent6_report(state):
    report = generate_report_with_reasoning(
        state.get("case_understanding"), state.get("evidence_map"),
        {"legal_sources": state.get("verified_sources", [])},
        contradictions_for_agent6(state.get("contradictions", {})),
        state.get("legal_reasoning"))
    report["article_previews"] = full_legal_search.case_search(state)
    report["research_citation_checks"] = [r["summary"] for r in state.get("citation_reports", [])]
    report["embedding_status"] = EMBEDDING_STATUS
    report["ocr_corrections"] = case_ocr_corrections(state["parsed"], state["case"])
    if EMBEDDING_STATUS["fallback_warning"]:
        report["warnings"].append(EMBEDDING_STATUS["fallback_warning"])
    report["warnings"] += [f"Pipeline error: {e}" for e in state.get("errors", [])]
    return {"final_report": report}


def agent7_final_check(state):
    report = deepcopy(state["final_report"])
    report["final_citation_check"] = check_final_report(report)
    report["verification_status"] = report["final_citation_check"]["status"]
    return {"final_report": report}


# ===== LangGraph workflow =====
from langgraph.graph import END, START, StateGraph

STEPS = {
    "process_documents": process_documents,
    "agent1_case_understanding": agent1_case_understanding,
    "agent2_evidence": agent2_evidence,
    "agent3_research": agent3_research,
    "agent7_citations": agent7_citations,
    "agent4_contradictions": agent4_contradictions,
    "agent5_reasoning": agent5_reasoning,
    "agent6_report": agent6_report,
    "agent7_final_check": agent7_final_check,
}
workflow = StateGraph(CaseState)
for name, function in STEPS.items():
    workflow.add_node(name, run_step(name, function))

workflow.add_edge(START, "process_documents")
def after_documents(state):
    """Continue with the three independent agents only if a case with text was read."""
    if state.get("document", {}).get("text", "").strip():
        return ["agent1_case_understanding", "agent4_contradictions", "agent5_reasoning"]
    return END


workflow.add_conditional_edges("process_documents", after_documents,
                               ["agent1_case_understanding", "agent4_contradictions", "agent5_reasoning", END])
workflow.add_edge("agent1_case_understanding", "agent2_evidence")
workflow.add_edge("agent1_case_understanding", "agent3_research")
workflow.add_edge("agent3_research", "agent7_citations")
workflow.add_edge(["agent2_evidence", "agent7_citations", "agent4_contradictions", "agent5_reasoning"], "agent6_report")
workflow.add_edge("agent6_report", "agent7_final_check")
workflow.add_edge("agent7_final_check", END)
legal_ai_app = workflow.compile()
print(legal_ai_app.get_graph().draw_mermaid())


# ===== Workflow entry points =====
def list_cases(input_path):
    """Cases detected in a file: [(case_id, case_type, page_numbers)]."""
    return [(c["case_id"], c["case_type"], c["page_numbers"]) for c in parse_input_file(input_path)["cases"]]


def analyze_case_file(input_path, case_id=None):
    """Run the integrated LangGraph workflow on one case of a file and return the final shared state."""
    return legal_ai_app.invoke({"input_path": str(input_path), "case_id": case_id, "trace": [], "errors": []})
