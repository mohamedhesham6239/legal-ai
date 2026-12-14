"""Legal AI — Case Reasoning & Strategy Engine (Egyptian Commercial Law No. 17/1999).

Arabic (RTL) Streamlit dashboard for the integrated LangGraph workflow in legal_ai_workflow.py
(the same code as Legal_AI_Integration.ipynb).

Run from this folder:  streamlit run app.py
"""
import hashlib
import json
from dataclasses import asdict, is_dataclass
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from report_pdf import build_report_pdf
from article_review import approval_label

PROJECT_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = PROJECT_DIR / "uploads"
SAMPLE_FILE = PROJECT_DIR / "data" / "demo_case.txt"
UPLOAD_TYPES = ["pdf", "png", "jpg", "jpeg", "tif", "tiff", "bmp", "docx", "txt"]

NAVY, GOLD = "#14213D", "#B08D57"
LEVEL_AR = {"high": "مرتفع", "medium": "متوسط", "low": "منخفض"}
LEVEL_COLOR = {"مرتفع": "#B3261E", "متوسط": "#C77700", "منخفض": "#2E7D32"}
STATUS_AR = {
    "citations_verified": ("المصادر موثقة", "#2E7D32", "كل الجمل المنقولة مدعومة وكل المصادر المذكورة معتمدة."),
    "verified_with_pending_articles": ("موثق — مع مواد بانتظار الاعتماد", "#C77700",
                                       "الجمل المنقولة مدعومة، لكن التقرير يذكر مواد لم يعتمدها صاحب قاعدة المعرفة بعد."),
    "no_verified_sources": ("لا توجد مصادر موثقة", "#6B6B6B", "لم يجب أي مصدر معتمد عن مسائل هذه القضية."),
    "needs_review": ("يحتاج مراجعة", "#B3261E", "يوجد استشهاد غير مدعوم أو مصدر غير موجود أو مستبعد أو من قانون آخر."),
}
CASE_TYPE_AR = {"lawsuit": "صحيفة دعوى", "case_file": "حكم / ملف قضية", "unknown": "غير محدد"}
STEP_INFO = {
    "process_documents": ("معالجة المستندات و OCR", "Document Parser + OCR"),
    "agent1_case_understanding": ("فهم القضية", "Agent 1"),
    "agent2_evidence": ("تحليل الأدلة", "Agent 2"),
    "agent3_research": ("البحث القانوني (RAG)", "Agent 3"),
    "agent7_citations": ("التحقق من استشهادات البحث", "Agent 7"),
    "agent4_contradictions": ("كشف التناقضات", "Agent 4"),
    "agent5_reasoning": ("الاستدلال القانوني", "Agent 5"),
    "agent6_report": ("الاستراتيجية والتقرير", "Agent 6"),
    "agent7_final_check": ("التحقق النهائي من التقرير", "Agent 7"),
}

st.set_page_config(page_title="محرك الاستدلال القانوني", page_icon="⚖️", layout="wide", initial_sidebar_state="collapsed")
st.markdown(f"""<style>
html, body, .stApp, [data-testid="stMarkdownContainer"] {{direction: rtl; text-align: right;}}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {{display: none;}}
[data-testid="stMainBlockContainer"] {{padding-top: 2rem; max-width: 1400px;}}
.stApp {{background: #F7F8FA; color: #14213D;}}
.stTabs [data-baseweb="tab-list"] {{overflow-x: auto;}}
@media(max-width: 900px) {{.kpis {{grid-template-columns: repeat(3, 1fr) !important;}}}}
code, pre, .mono {{font-family: monospace !important; direction: ltr; font-size: 0.8rem;}}
[data-testid="stSidebar"] {{background: #F1EEE6; border-left: 4px solid {GOLD};}}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{color: {NAVY};}}
[data-testid="stSidebar"] .stButton button {{background: {NAVY}; color: #fff; border: none; font-weight: 700;}}
[data-testid="stSidebar"] .stButton button:hover {{background: {GOLD}; color: {NAVY};}}
.stTabs [data-baseweb="tab-list"] {{flex-direction: row-reverse; justify-content: flex-end; gap: 0.3rem;}}
.stTabs [data-baseweb="tab"] {{font-size: 1.05rem;}}
.banner {{background: linear-gradient(90deg, {NAVY}, #23345e); color: #fff; border-radius: 14px; padding: 1.2rem 1.6rem;
          border-bottom: 4px solid {GOLD}; margin-bottom: 1rem;}}
.banner h1 {{color: #fff; margin: 0; font-size: 2rem;}}
.banner p {{color: #E8DFC9; margin: 0.2rem 0 0 0; font-size: 1.05rem;}}
.kpis {{display: grid; grid-template-columns: repeat(6, 1fr); gap: 0.7rem; margin: 0.6rem 0 1rem 0;}}
.kpi {{background: #fff; border: 1px solid #E4DCCB; border-top: 4px solid {GOLD}; border-radius: 10px; padding: 0.6rem 0.8rem;}}
.kpi .v {{font-size: 1.9rem; font-weight: 700; color: {NAVY}; line-height: 1.2;}}
.kpi .l {{color: #6B6B6B; font-size: 0.95rem;}}
.status {{border-radius: 10px; padding: 0.7rem 1rem; color: #fff; margin-bottom: 0.4rem;}}
.status b {{font-size: 1.2rem;}}
.box {{background: #fff; border: 1px solid #E4DCCB; border-right: 5px solid {GOLD}; border-radius: 8px;
       padding: 0.8rem 1rem; margin-bottom: 0.7rem; line-height: 1.9; font-size: 1.05rem;}}
table.lt {{width: 100%; border-collapse: collapse; direction: rtl; font-size: 0.98rem; margin-bottom: 0.8rem; background: #fff;}}
table.lt th {{background: {NAVY}; color: #fff; padding: 0.45rem 0.6rem; text-align: right; font-weight: 700;}}
table.lt td {{border-bottom: 1px solid #ECE6DA; padding: 0.4rem 0.6rem; vertical-align: top; text-align: right; line-height: 1.7;}}
table.lt tr:nth-child(even) td {{background: #FAF8F3;}}
.pill {{display: inline-block; border-radius: 999px; padding: 0.05rem 0.6rem; color: #fff; font-size: 0.85rem;}}
.steps {{display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.7rem;}}
.step {{background: #fff; border: 1px solid #E4DCCB; border-radius: 10px; padding: 0.7rem 0.9rem;}}
.step .t {{font-weight: 700; color: {NAVY}; font-size: 1.05rem;}}
.step .a {{color: {GOLD}; font-size: 0.9rem;}}
.step .s {{margin-top: 0.3rem; color: #444; font-size: 0.95rem;}}
</style>""", unsafe_allow_html=True)


# ---------------------------------------------------------------- small helpers
def plain(value):
    return asdict(value) if is_dataclass(value) and not isinstance(value, type) else value


def pill(text, color):
    return f'<span class="pill" style="background:{color}">{escape(str(text))}</span>'


def html_table(rows, columns):
    """columns: [(key, Arabic header)]. Values already containing HTML must be wrapped with Html()."""
    if not rows:
        st.caption("لا يوجد.")
        return
    head = "".join(f"<th>{escape(title)}</th>" for _, title in columns)
    body = ""
    for row in rows:
        row = plain(row)
        cells = []
        for key, _ in columns:
            value = row.get(key, "")
            if isinstance(value, Html):
                cells.append(f"<td>{value}</td>")
            else:
                if isinstance(value, (list, tuple)):
                    value = "، ".join(str(v) for v in value)
                cells.append(f"<td>{escape(str(value))}</td>")
        body += "<tr>" + "".join(cells) + "</tr>"
    st.markdown(f'<table class="lt"><tr>{head}</tr>{body}</table>', unsafe_allow_html=True)


class Html(str):
    """Marks a table value as trusted HTML (built here, never from user text)."""


def box(text):
    st.markdown(f'<div class="box">{escape(str(text)).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)


def bar_chart(frame, x, y, color_field=None, colors=None, title=""):
    # right-to-left: labels on the right and bars growing to the left
    encoding = {"x": alt.X(f"{x}:Q", title=None, scale=alt.Scale(reverse=True)),
                "y": alt.Y(f"{y}:N", sort="-x", title=None,
                           axis=alt.Axis(orient="right", labelLimit=320, labelFontSize=14, labelFont="Amiri"))}
    if color_field:
        domain = list(colors)
        encoding["color"] = alt.Color(f"{color_field}:N", scale=alt.Scale(domain=domain, range=[colors[d] for d in domain]),
                                      legend=None)
    else:
        encoding["color"] = alt.value(NAVY)
    chart = alt.Chart(frame).mark_bar(cornerRadiusEnd=4).encode(**encoding, tooltip=list(frame.columns)).configure_title(
        font="Amiri", fontSize=16, anchor="end", color=NAVY)
    st.altair_chart(chart.properties(title=title, height=max(120, 34 * len(frame))), width="stretch")


@st.cache_resource(show_spinner="جارٍ تحميل الوكلاء وقاعدة المعرفة وفهرس البحث (أول مرة فقط)…")
def load_workflow():
    import legal_ai_workflow
    return legal_ai_workflow


def saved_upload(uploaded):
    data = uploaded.getvalue()
    UPLOAD_DIR.mkdir(exist_ok=True)
    path = UPLOAD_DIR / f"{hashlib.md5(data).hexdigest()[:12]}_{Path(uploaded.name).name}"
    if not path.exists():
        path.write_bytes(data)
    return path


def workflow_graph():
    nodes = [("process_documents", "معالجة المستندات و OCR")] + [(k, f"{v[1]}\\n{v[0]}") for k, v in STEP_INFO.items()
                                                                  if k != "process_documents"]
    lines = ['digraph G { rankdir=TB; bgcolor="transparent"; node [shape=box, style="rounded,filled", fillcolor="#FFFFFF", '
             f'color="{GOLD}", fontname="Amiri", fontsize=13, fontcolor="{NAVY}"]; edge [color="{NAVY}"];']
    lines += [f'{key} [label="{label}"];' for key, label in nodes]
    edges = [("process_documents", "agent1_case_understanding"), ("process_documents", "agent4_contradictions"),
             ("process_documents", "agent5_reasoning"), ("agent1_case_understanding", "agent2_evidence"),
             ("agent1_case_understanding", "agent3_research"), ("agent3_research", "agent7_citations"),
             ("agent2_evidence", "agent6_report"), ("agent7_citations", "agent6_report"),
             ("agent4_contradictions", "agent6_report"), ("agent5_reasoning", "agent6_report"),
             ("agent6_report", "agent7_final_check")]
    lines += [f"{a} -> {b};" for a, b in edges] + ["}"]
    return "\n".join(lines)


def step_summary(name, state):
    """One line describing what each step produced."""
    try:
        if name == "process_documents":
            return f"{len(state['case']['pages'])} صفحة · OCR: {'نعم' if state['document']['ocr_used'] else 'لا'}"
        if name == "agent1_case_understanding":
            cu = state["case_understanding"]
            return f"{len(cu.parties)} أطراف · {len(cu.claims)} طلبات · {len(cu.legal_issues)} مسائل قانونية"
        if name == "agent2_evidence":
            em = state["evidence_map"]
            return f"{len(em.evidence)} أدلة · {len(em.links)} روابط · {len(em.missing_documents)} مستندات ناقصة"
        if name == "agent3_research":
            answered = sum(r["status"] == "answered" for r in state["research"])
            return f"{answered} من {len(state['research'])} أسئلة أجيب عنها من مصادر معتمدة"
        if name == "agent7_citations":
            return f"{len(state['verified_sources'])} مصادر اجتازت التحقق"
        if name == "agent4_contradictions":
            summary = state["contradictions"]["summary"]
            return f"{summary['contradictions_count']} تناقضات · {summary['needs_review_count']} تحتاج مراجعة"
        if name == "agent5_reasoning":
            reasoning = state["legal_reasoning"]
            return f"{len(reasoning['strengths'])} قوة · {len(reasoning['weaknesses'])} ضعف · {len(reasoning['legal_risks'])} مخاطر"
        if name == "agent6_report":
            report = state["final_report"]
            return f"{len(report['strategies'])} استراتيجيات · {len(report['next_steps'])} خطوات"
        if name == "agent7_final_check":
            return STATUS_AR[state["final_report"]["verification_status"]][0]
    except (KeyError, TypeError):
        return "لا توجد مخرجات"
    return ""


def render_article(article):
    st.caption(approval_label(article))
    st.markdown("**نص المادة كما ورد في قاعدة المعرفة:**")
    box(article["text"])
    st.markdown("**سبب العرض:**")
    for reason in article["reasons"]:
        st.write("• " + reason)
    if article.get("excerpt"):
        st.markdown("**المقتطف الأقرب للمسألة:**")
        box(article["excerpt"])
    for evidence in article.get("evidence", []):
        st.caption(f"واقعة من المستند — صفحة {evidence['page'] if evidence['page'] is not None else 'غير محددة'}")
        box(evidence["quote"])
        st.caption("وجه الربط النصي: " + ("، ".join(evidence['matched_terms']) or "إحالة إلى المادة"))
    if article.get("related_articles"):
        st.write("إحالات داخل نص المادة: " + "، ".join(map(str, article["related_articles"])))
    for relation in article.get("judgment_relations", []):
        st.markdown("**ارتباط بحكم في قاعدة البيانات:** " + (relation.get("citation") or relation["case_id"]))
        st.caption(f"{relation['relation_id']} · {relation.get('type') or ''} · {'معتمد في القاعدة' if relation['approved'] else 'للمراجعة فقط — غير معتمد'}")
        if relation.get("topic"):
            st.write(relation["topic"])
        if relation.get("evidence_text"):
            box(relation["evidence_text"])
        if relation.get("other_articles"):
            st.caption("مواد أخرى مرتبطة بنفس الحكم: " + "، ".join(map(str, relation["other_articles"])))
        if relation.get("source_url"):
            st.write("رابط المصدر المسجل (قد يكون صفحة بحث):", relation["source_url"])
    if article["pages"]:
        st.caption("صفحات القضية ذات الصلة: " + "، ".join(map(str, article["pages"])))
    st.caption(f"المصدر: {article['source'] or 'قاعدة المعرفة'} | صفحة القانون: {article['page_range'] or 'غير محددة'} | صف البيانات: {article['workbook_row'] or 'غير محدد'} | {article['article_id']}")
    if article["official_url"]:
        st.write("رابط المصدر المسجل:", article["official_url"])
    if not article["approved"]:
        st.caption("يجب مراجعة النص الرسمي الساري وتعديلاته قبل الاستناد إلى هذه المادة.")


# ---------------------------------------------------------------- main workspace
st.markdown('<div class="banner"><h1>⚖️ المستشار القانوني الذكي</h1>'
            '<p>Legal AI · تحليل القضايا التجارية وفق قاعدة قانون التجارة المصري</p></div>',
            unsafe_allow_html=True)
wf = load_workflow()
workspace = st.radio("مساحة العمل", ["تحليل قضية", "المساعد القانوني"], horizontal=True, label_visibility="collapsed", key="workspace")
if workspace == "المساعد القانوني":
    st.markdown("### المساعد القانوني")
    st.caption("اسأل عن مادة، موضوع تجاري، أو القضية المحللة. البحث محلي في جميع مواد قاعدة المعرفة؛ الإجابات مقتطفات وروابط نصية، وليست فتوى أو حكمًا قضائيًا.")
    active_state = st.session_state.get("state") or {}
    active_case = active_state.get("case") or {}
    scope = st.radio("نطاق البحث", ["قاعدة المعرفة", "القضية الحالية"], horizontal=True,
                     index=1 if active_case else 0, key="chat_scope")
    if scope == "القضية الحالية" and not active_case:
        st.info("لم يتم تحليل قضية بعد. ارجع إلى تحليل قضية أو اختر قاعدة المعرفة.")
        st.stop()
    context = active_state if scope == "القضية الحالية" else {}
    history_key = (scope, st.session_state.get("analyzed_for") if context else None)
    if st.session_state.get("chat_history_key") != history_key:
        st.session_state["chat_history_key"] = history_key
        st.session_state["legal_chat"] = []
    if context:
        st.caption(f"سياق المحادثة: {active_case.get('document_name', '')} · {active_case.get('case_id', '')}")
    if st.button("محادثة جديدة", key="clear_chat"):
        st.session_state["legal_chat"] = []
    history = st.session_state["legal_chat"]
    if not history:
        st.info("جرّب: ماذا تنص المادة 101؟ أو ما أحكام خطاب الضمان؟ أو ما المواد المرتبطة بالقضية الحالية؟")
    for turn in history:
        with st.chat_message("user"):
            st.write(turn["question"])
        with st.chat_message("assistant"):
            st.write(turn["answer"]["message"])
            for i, article in enumerate(turn["answer"]["rows"]):
                with st.expander(f"المادة {article['article_number']} — {'معتمدة في القاعدة' if article['approved'] else 'للمراجعة'}", expanded=i == 0):
                    render_article(article)
    question = st.chat_input("اكتب سؤالك القانوني هنا…", key="legal_chat_input")
    if question and question.strip():
        previous = history[-1]["answer"] if history else None
        answer = wf.full_legal_search.answer(question.strip(), context, previous)
        history.append({"question": question.strip(), "answer": answer})
        st.rerun()
    st.stop()
with st.container(border=True):
    st.markdown("#### ملف القضية")
    source_col, file_col = st.columns([1, 2])
    with source_col:
        source = st.radio("مصدر المستند", ["ملف تجريبي", "رفع ملف"], key="source", horizontal=True)
    with file_col:
        if source == "ملف تجريبي":
            input_path = SAMPLE_FILE
            st.caption("قضية افتراضية للتجربة — ليست قضية حقيقية")
        else:
            uploaded = st.file_uploader("ارفع مستند القضية", type=UPLOAD_TYPES, key="upload")
            input_path = saved_upload(uploaded) if uploaded else None
    if st.session_state.get("cases_for") != str(input_path):
        st.session_state.pop("cases", None)
        st.session_state.pop("state", None)
        st.session_state.pop("analyzed_for", None)
    read_col, select_col, run_col = st.columns([1, 3, 1], vertical_alignment="bottom")
    with read_col:
        if st.button("قراءة المستند", key="read", disabled=not input_path, width="stretch"):
            st.session_state.pop("state", None)
            st.session_state.pop("cases", None)
            try:
                with st.spinner("جارٍ قراءة المستند…"):
                    st.session_state["cases"] = wf.list_cases(input_path)
                    st.session_state["cases_for"] = str(input_path)
                if not st.session_state["cases"]:
                    st.warning("لم يتم العثور على قضية قابلة للتحليل.")
            except Exception as exc:
                st.error(f"تعذرت قراءة المستند: {exc}")
    cases = st.session_state.get("cases") or []
    case_id = None
    with select_col:
        if cases:
            labels = {f"{cid} — {CASE_TYPE_AR.get(ctype, ctype)} — {len(pages)} صفحة": cid for cid, ctype, pages in cases}
            default = next((i for i, (_, ctype, _) in enumerate(cases) if ctype == "lawsuit"), 0)
            case_id = labels[st.selectbox("القضية", list(labels), index=default, key="case")]
        else:
            st.caption("اقرأ المستند لتحديد القضية.")
    with run_col:
        if st.button("تحليل القضية", type="primary", key="run", disabled=not case_id, width="stretch"):
            st.session_state.pop("state", None)
            try:
                with st.spinner("جارٍ تحليل القضية بواسطة الوكلاء…"):
                    st.session_state["state"] = wf.analyze_case_file(input_path, case_id)
                    st.session_state["analyzed_for"] = (str(input_path), case_id)
            except Exception as exc:
                st.error(f"تعذر التحليل: {exc}")

state = st.session_state.get("state") if st.session_state.get("analyzed_for") == (str(input_path), case_id) else None
if not state:
    st.info("اختر المستند، ثم اقرأه واضغط تحليل القضية لعرض النتائج والمواد القانونية.")
    with st.expander("عن النظام"):
        st.graphviz_chart(workflow_graph())
    st.stop()

if state.get("errors"):
    st.error("فشلت بعض الخطوات: " + "؛ ".join(state["errors"]))
if "final_report" not in state:
    st.error("لم يُنتج تقرير (لا يوجد نص مقروء في هذه القضية).")
    st.stop()

report = dict(state["final_report"])
article_previews = report.get("article_previews", [])
report["article_previews"] = article_previews
check = report.get("final_citation_check")
if not check:
    st.error("لم تكتمل مراجعة الاستشهادات؛ راجع أخطاء التنفيذ وأعد التحليل.")
    st.stop()
case = state["case"]
status_title, status_color, status_text = STATUS_AR[report["verification_status"]]
st.markdown(f'<div class="status" style="background:{status_color}"><b>حالة التحقق من المصادر: {status_title}</b>'
            f'<br>{status_text}</div>', unsafe_allow_html=True)

kpis = [("نقاط القوة", len(report["strengths"])), ("نقاط الضعف", len(report["weaknesses"])), ("المخاطر", len(report["risks"])),
        ("المصادر الموثقة", len(report["legal_sources"])), ("التناقضات", len(report["contradictions"])),
        ("الخطوات الناجحة", f"{sum(s['status'] == 'ok' for s in state['trace'])}/{len(state['trace'])}")]
st.markdown('<div class="kpis">' + "".join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{escape(l)}</div></div>'
                                           for l, v in kpis) + "</div>", unsafe_allow_html=True)

left, right, _ = st.columns([1, 1, 3])
left.download_button("⬇ تقرير PDF", build_report_pdf(report, case["case_id"]), file_name=f"legal_report_{case['case_id']}.pdf",
                     mime="application/pdf", key="download_pdf", width="stretch")
right.download_button("⬇ تقرير JSON", json.dumps(report, ensure_ascii=False, indent=2, default=plain),
                      file_name=f"final_report_{case['case_id']}.json", mime="application/json", key="download",
                      width="stretch")

tabs = st.tabs(["التقرير", "حالة تنفيذ الوكلاء", "فهم القضية", "الأدلة", "المواد والمصادر القانونية", "التناقضات",
                "التحليل القانوني", "التحقق النهائي", "المستند و OCR"])

# ---------------------------------------------------------------- report
with tabs[0]:
    st.markdown("### ملخص القضية")
    box(report["case_summary"])
    st.markdown("### الخلاصة")
    box(report["conclusion"])
    st.markdown("### المواد القانونية ذات الصلة")
    if article_previews:
        st.caption("نصوص من قاعدة المشروع؛ راجع حالة الاعتماد وشروط التطبيق. النص الكامل في تبويب المواد والمصادر القانونية.")
        for article in article_previews:
            with st.expander(f"المادة {article['article_number']} — {'معتمدة في القاعدة' if article['approved'] else 'تحتاج اعتماد'}"):
                render_article(article)
    else:
        st.caption("لم تُحدد مواد ذات صلة من البيانات الحالية.")
    for warning in report["warnings"]:
        if warning == wf.EMBEDDING_STATUS["fallback_warning"]:
            warning = ("النموذج متعدد اللغات paraphrase-multilingual-MiniLM-L12-v2 لم يمكن تحميله على هذا الجهاز، فاستخدم "
                       "البحث الهجين البديل LSA. ضع نسخة من النموذج في models/ أو اسمح بتنزيله لاستعادته.")
        st.warning(warning)

    chart_left, chart_right = st.columns(2)
    with chart_left:
        risks = pd.DataFrame([{"المستوى": LEVEL_AR.get(r["level"], r["level"])} for r in report["risks"]])
        if not risks.empty:
            counts = risks.value_counts().reset_index(name="العدد")
            bar_chart(counts, "العدد", "المستوى", "المستوى", LEVEL_COLOR, "توزيع المخاطر حسب المستوى")
    with chart_right:
        balance = pd.DataFrame([{"البند": "نقاط القوة", "العدد": len(report["strengths"])},
                                {"البند": "نقاط الضعف", "العدد": len(report["weaknesses"])},
                                {"البند": "المستندات الناقصة", "العدد": len(report["missing_documents"])}])
        bar_chart(balance, "العدد", "البند", "البند", {"نقاط القوة": "#2E7D32", "نقاط الضعف": "#B3261E",
                                                        "المستندات الناقصة": "#C77700"}, "ميزان القضية")

    st.markdown("### الاستراتيجيات المقترحة")
    for strategy in report["strategies"]:
        level = LEVEL_AR.get(strategy["priority"], strategy["priority"])
        with st.expander(f"{strategy['title']} — أولوية {level}"):
            box(f"الهدف: {strategy['objective']}\n{strategy['description']}")
            for action in strategy["required_actions"]:
                st.markdown(f"- {action}")
    st.markdown("### الخطوات التالية")
    html_table([{**s, "priority": Html(pill(LEVEL_AR.get(s["priority"], s["priority"]),
                                             LEVEL_COLOR.get(LEVEL_AR.get(s["priority"]), NAVY)))} for s in report["next_steps"]],
               [("id", "رقم"), ("priority", "الأولوية"), ("action", "الإجراء"), ("source_ids", "المصدر")])
    st.markdown("### المخاطر القانونية")
    html_table([{**r, "level": Html(pill(LEVEL_AR.get(r["level"], r["level"]), LEVEL_COLOR.get(LEVEL_AR.get(r["level"]), NAVY)))}
                for r in report["risks"]],
               [("id", "رقم"), ("level", "المستوى"), ("description", "الخطر"), ("mitigation", "المعالجة"), ("source_ids", "المصدر")])
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("### نقاط القوة")
        html_table(report["strengths"], [("id", "رقم"), ("description", "النقطة"), ("source_ids", "المصدر")])
    with col_b:
        st.markdown("### نقاط الضعف")
        html_table(report["weaknesses"], [("id", "رقم"), ("description", "النقطة"), ("source_ids", "المصدر")])
    st.caption(f"مدمج من Agent 5: {report['merged_from_agent5']} — المعرفات التي تبدأ بـ A5- أدلة من Agent 5.")

# ---------------------------------------------------------------- agent execution
with tabs[1]:
    st.markdown("### حالة تنفيذ كل خطوة")
    ran = {step["step"]: step for step in state["trace"]}
    cards = []
    for name, (title, agent) in STEP_INFO.items():
        step = ran.get(name)
        if step is None:
            badge, seconds = pill("لم يعمل", "#6B6B6B"), "—"
        elif step["status"] == "ok":
            badge, seconds = pill("✔ نجح", "#2E7D32"), f"{step['seconds']:.2f} ث"
        else:
            badge, seconds = pill("✖ فشل", "#B3261E"), f"{step['seconds']:.2f} ث"
        cards.append(f'<div class="step"><div class="t">{escape(title)}</div><div class="a">{escape(agent)} · {seconds}</div>'
                     f'<div>{badge}</div><div class="s">{escape(step_summary(name, state) if step else "")}</div></div>')
    st.markdown('<div class="steps">' + "".join(cards) + "</div>", unsafe_allow_html=True)
    timing = pd.DataFrame([{"الخطوة": f"{STEP_INFO[s['step']][1]} — {STEP_INFO[s['step']][0]}", "الثواني": s["seconds"],
                            "الحالة": "نجح" if s["status"] == "ok" else "فشل"} for s in state["trace"]])
    bar_chart(timing, "الثواني", "الخطوة", "الحالة", {"نجح": NAVY, "فشل": "#B3261E"}, "زمن تنفيذ كل خطوة (ثانية)")
    st.markdown("#### مسار العمل")
    st.graphviz_chart(workflow_graph())

# ---------------------------------------------------------------- Agent 1
with tabs[2]:
    cu = state["case_understanding"]
    st.markdown(f"**نوع القضية:** {cu.case_type}")
    st.markdown("### الأطراف")
    html_table([{"name": p.name, "role": p.role, "quote": p.source.quote} for p in cu.parties],
               [("name", "الاسم"), ("role", "الصفة"), ("quote", "من النص")])
    st.markdown("### الطلبات")
    html_table([{"id": c.id, "text": c.text, "page": c.source.page} for c in cu.claims],
               [("id", "رقم"), ("text", "الطلب"), ("page", "الصفحة")])
    st.markdown("### المبالغ")
    html_table([{"value": f"{a.value:,.0f}", "currency": a.currency, "quote": a.source.quote} for a in cu.amounts],
               [("value", "المبلغ"), ("currency", "العملة"), ("quote", "من النص")])
    st.markdown("### التسلسل الزمني")
    html_table([{"date": e.date, "text": e.text} for e in cu.timeline], [("date", "التاريخ"), ("text", "الواقعة")])
    st.markdown("### المسائل القانونية")
    html_table([{"id": i.id, "question": i.question, "claims": i.claim_ids} for i in cu.legal_issues],
               [("id", "رقم"), ("question", "المسألة"), ("claims", "الطلبات")])

# ---------------------------------------------------------------- Agent 2
with tabs[3]:
    evidence_map = state["evidence_map"]
    st.markdown("### الأدلة")
    html_table(evidence_map.evidence, [("id", "رقم"), ("kind", "النوع"), ("page", "الصفحة"), ("text", "النص")])
    st.markdown("### ربط الأدلة بالطلبات")
    links = [plain(link) for link in evidence_map.links]
    html_table(links, [("evidence_id", "الدليل"), ("claim_id", "الطلب"), ("stance", "الاتجاه"), ("strength", "القوة"),
                       ("reason", "السبب")])
    if links:
        strength = pd.DataFrame(links)["strength"].value_counts().reset_index()
        strength.columns = ["القوة", "العدد"]
        bar_chart(strength, "العدد", "القوة", title="قوة روابط الأدلة")
    st.markdown("### المستندات الناقصة")
    html_table(evidence_map.missing_documents, [("claim_id", "الطلب"), ("description", "المستند"), ("reason", "السبب")])

# ---------------------------------------------------------------- Agents 3 and 7
with tabs[4]:
    st.markdown("### نصوص المواد القانونية")
    if article_previews:
        st.caption(f"{len(article_previews)} مادة مرشحة من البحث في كامل قاعدة المعرفة ({len(wf.knowledge_base['articles'])} مادة). هذا القسم منفصل عن المصادر التي اجتازت التحقق؛ لا يعني ترشيح المادة انطباقها.")
        if any(not a["approved"] for a in article_previews):
            st.warning("بعض النصوص غير معتمدة في قاعدة المشروع؛ تعرض للاطلاع فقط. يجب مراجعة النص الرسمي وتعديلاته.")
        for index, article in enumerate(article_previews):
            with st.expander(f"المادة {article['article_number']} — {'معتمدة في القاعدة' if article['approved'] else 'تحتاج اعتماد'}", expanded=index == 0):
                render_article(article)
    else:
        st.info("لا توجد مواد محددة من بيانات هذه القضية.")
    st.markdown("### نتائج البحث القانوني والتحقق من الاستشهادات")
    for result, citation_report in zip(state["research"], state["citation_reports"]):
        answered = result["status"] == "answered"
        with st.expander(("✅ " if answered else "⚪ ") + result["question"], expanded=answered):
            st.caption(f"الحالة: {'أجيب عنه' if answered else 'لا توجد معلومات كافية'} · التغطية {result['coverage']}")
            if result["answer_text"]:
                box(result["answer_text"])
            else:
                st.markdown("لا يوجد مصدر معتمد يغطي: " + "، ".join(result["missing_terms"]))
            st.markdown(f"**تحقق Agent 7:** {citation_report['summary']['by_status'] or 'لا استشهادات'} · "
                        f"خطر الهلوسة: {citation_report['hallucination_risk']}")
    st.markdown("### المصادر المرسلة إلى التقرير النهائي")
    for verified in state["verified_sources"]:
        with st.expander(verified["citation"]):
            st.caption(f"{verified['source_id']} | {verified['verification_status']} | Agent 7: {', '.join(verified['agent7_status'])}")
            for quote in verified["quotes"]:
                box(quote)
            for question in verified["questions"]:
                st.caption("المسألة: " + question)
    if not state["verified_sources"]:
        st.caption("لا توجد مقتطفات اجتازت التحقق لهذه القضية.")

# ---------------------------------------------------------------- Agent 4
with tabs[5]:
    summary = state["contradictions"]["summary"]
    st.markdown(f"**الوقائع المستخرجة:** {summary['facts_count']} · **التناقضات:** {summary['contradictions_count']} · "
                f"**تحتاج مراجعة:** {summary['needs_review_count']}")
    st.markdown("### التناقضات")
    html_table([{"fact": c["fact_type_label"], "event": c["event_label"], "difference": c["difference"],
                 "severity": c["severity"], "values": [x["value"] for x in c["claims"]]}
                for c in state["contradictions"]["contradictions"]],
               [("fact", "الواقعة"), ("event", "الحدث"), ("values", "القيم"), ("difference", "الفرق"), ("severity", "الخطورة")])
    st.markdown("### تحتاج مراجعة")
    html_table([{"fact": c["fact_type_label"], "event": c["event_label"], "difference": c["difference"],
                 "reasons": c.get("review_reasons", []), "values": [x["value"] for x in c["claims"]]}
                for c in state["contradictions"]["needs_review"]],
               [("fact", "الواقعة"), ("event", "الحدث"), ("values", "القيم"), ("difference", "الفرق"), ("reasons", "السبب")])

# ---------------------------------------------------------------- Agent 5
with tabs[6]:
    reasoning = state["legal_reasoning"]
    box(reasoning["conclusion"])
    for key, title in (("strengths", "نقاط القوة"), ("weaknesses", "نقاط الضعف"), ("legal_risks", "المخاطر القانونية"),
                       ("counterarguments", "الدفوع المحتملة")):
        st.markdown(f"### {title}")
        rows = [{**item, "level": LEVEL_AR.get(str(item.get("level", "")).lower(), item.get("level", ""))} for item in reasoning[key]]
        columns = [("id", "رقم"), ("point", "النقطة"), ("basis", "الأساس")]
        if key == "legal_risks":
            columns.insert(1, ("level", "المستوى"))
            columns.append(("mitigation", "المعالجة"))
        if key == "counterarguments":
            columns = [("id", "رقم"), ("point", "الدفع"), ("response_to_check", "ما يجب التحقق منه"), ("basis", "الأساس")]
        html_table(rows, columns)
    st.markdown("### الجمل المستشهد بها")
    html_table(reasoning["evidence"], [("evidence_id", "المعرف"), ("page_number", "الصفحة"), ("section", "القسم"),
                                       ("quote", "النص")])
    if reasoning["missing_information"]:
        st.warning("معلومات ناقصة: " + "، ".join(reasoning["missing_information"]))

# ---------------------------------------------------------------- final check
with tabs[7]:
    st.markdown(f"**الجمل المنقولة المدعومة:** {check['source_quotes_supported']} من {check['source_quotes_checked']}")
    html_table([{**c, "supported": "نعم" if c["supported"] else "لا"} for c in check["source_checks"]],
               [("citation", "الاستشهاد"), ("source_id", "المعرف"), ("supported", "مدعوم"), ("issues", "ملاحظات")])
    mentions = [{"source": name, "status": "معتمد" if value == "approved" else
                 ("بانتظار اعتماد صاحب قاعدة المعرفة" if "Pending" in value else value)} for name, value in check["mentions"].items()]
    st.markdown("### المصادر المذكورة في التقرير")
    html_table(mentions, [("source", "المصدر"), ("status", "الحالة")])
    if mentions:
        chart = pd.DataFrame(mentions)["status"].value_counts().reset_index()
        chart.columns = ["الحالة", "العدد"]
        bar_chart(chart, "العدد", "الحالة", title="حالة اعتماد المصادر المذكورة")
    for problem in check["problems"]:
        st.warning("يحتاج مراجعة: " + problem)

# ---------------------------------------------------------------- document
with tabs[8]:
    document = state["document"]
    st.markdown(f"**{case['case_id']}** · {CASE_TYPE_AR.get(case['case_type'], case['case_type'])} · {case['document_name']} · "
                f"الصفحات {case['page_numbers']} · OCR: {'نعم' if document['ocr_used'] else 'لا'} · متوسط الثقة "
                f"{document['avg_confidence']}")
    if report["ocr_corrections"]:
        st.markdown("### تصحيحات OCR")
        html_table(report["ocr_corrections"], [("page_number", "الصفحة"), ("context", "الكلمة السابقة"),
                                               ("ocr_text", "قراءة OCR"), ("corrected", "بعد التصحيح")])
    for page in document["pages"]:
        with st.expander(f"الصفحة {page['page_number']} ({page['extraction_method']})"):
            image = (PROJECT_DIR / "outputs" / "rendered_pages" /
                     f"{Path(case['document_name']).stem}_page_{page['page_number']:03d}.png")
            if image.exists():
                st.image(str(image), width="stretch")
            box(page["text"])

# Technical diagnostics are available on demand, not in the sidebar.
with st.expander("معلومات النظام الفنية"):
    st.write("نماذج البحث:", wf.EMBEDDING_STATUS["embedding_model"], wf.EMBEDDING_STATUS["reranker"])
    if wf.EMBEDDING_STATUS["fallback_warning"]:
        st.warning("يستخدم النظام نموذج البحث البديل.")
    kb = wf.knowledge_base
    st.caption(f"{len(kb['articles'])} مادة · {len(kb['judgments'])} حكم · {len(kb['relations'])} علاقة · {wf.APPROVAL_STATUS['pending_articles']} مادة بانتظار الاعتماد")
