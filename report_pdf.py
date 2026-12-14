"""Arabic PDF export of the final report (Agent 6 report after Agent 7's final citation check).

Uses ReportLab with the Amiri font (static/fonts, SIL Open Font License). Arabic letters are joined with
arabic-reshaper and put in visual order with python-bidi. Lines are wrapped in logical order first and each line is
then reordered, so multi-line paragraphs read correctly from right to left.
"""
from datetime import datetime
from article_review import approval_label
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)

FONT_DIR = Path(__file__).resolve().parent / "static" / "fonts"
pdfmetrics.registerFont(TTFont("Amiri", str(FONT_DIR / "Amiri-Regular.ttf")))
pdfmetrics.registerFont(TTFont("Amiri-Bold", str(FONT_DIR / "Amiri-Bold.ttf")))

NAVY, GOLD, GREY = colors.HexColor("#14213D"), colors.HexColor("#B08D57"), colors.HexColor("#F4F1EA")
LEVEL_COLORS = {"high": colors.HexColor("#B3261E"), "medium": colors.HexColor("#C77700"), "low": colors.HexColor("#2E7D32")}
LEVEL_AR = {"high": "مرتفع", "medium": "متوسط", "low": "منخفض"}
STATUS_AR = {
    "citations_verified": ("المصادر موثقة", colors.HexColor("#2E7D32")),
    "verified_with_pending_articles": ("موثق مع مواد بانتظار الاعتماد", colors.HexColor("#C77700")),
    "no_verified_sources": ("لا توجد مصادر موثقة", colors.HexColor("#6B6B6B")),
    "needs_review": ("يحتاج مراجعة", colors.HexColor("#B3261E")),
}
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 16 * mm
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN


def style(name, size=11, bold=False, color=colors.black, align=TA_RIGHT, leading=None, space_after=3):
    return ParagraphStyle(name, fontName="Amiri-Bold" if bold else "Amiri", fontSize=size, leading=leading or size * 1.55,
                          textColor=color, alignment=align, spaceAfter=space_after)


BODY, SMALL = style("body"), style("small", 9, color=colors.HexColor("#444444"))
H1 = style("h1", 20, True, NAVY, TA_CENTER, space_after=2)
H2 = style("h2", 14, True, NAVY, space_after=4)
CELL, CELL_BOLD = style("cell", 9.5, space_after=0), style("cellb", 9.5, True, colors.white, space_after=0)


def visual_lines(text, font, size, width):
    """Wrap logical Arabic text to the width, then reshape and reorder each line for display."""
    lines = []
    for paragraph in str(text or "").splitlines() or [""]:
        current = ""
        for word in paragraph.split():
            candidate = f"{current} {word}".strip()
            if current and pdfmetrics.stringWidth(arabic_reshaper.reshape(candidate), font, size) > width:
                lines.append(current)
                current = word
            else:
                current = candidate
        lines.append(current)
    return [get_display(arabic_reshaper.reshape(line)) for line in lines]


def para(text, paragraph_style=BODY, width=CONTENT_WIDTH):
    lines = visual_lines(text, paragraph_style.fontName, paragraph_style.fontSize, width - 4)
    return Paragraph("<br/>".join(escape(line) for line in lines), paragraph_style)


def section(title):
    """Section title with a gold rule; kept on the same page as the content that follows."""
    parts = [Spacer(1, 4 * mm), para(title, H2),
             Table([[""]], colWidths=[CONTENT_WIDTH], rowHeights=[1.2],
                   style=[("LINEABOVE", (0, 0), (-1, -1), 1.2, GOLD)]), Spacer(1, 2 * mm)]
    for part in parts:
        part.keepWithNext = True
    return parts


def rtl_table(headers, rows, widths, level_column=None):
    """A table whose first column is on the right. widths are fractions of the page width (right to left)."""
    widths = [w * CONTENT_WIDTH for w in widths]
    data = [[para(h, CELL_BOLD, w) for h, w in zip(headers, widths)][::-1]]
    for row in rows:
        data.append([para(value, CELL, w) for value, w in zip(row, widths)][::-1])
    table = Table(data, colWidths=widths[::-1], repeatRows=1)
    commands = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9C2B2")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GREY]),
                ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if level_column is not None:
        column = len(headers) - 1 - level_column
        for index, row in enumerate(rows, 1):
            level = next((key for key, value in LEVEL_AR.items() if value == row[level_column]), None)
            if level:
                commands.append(("TEXTCOLOR", (column, index), (column, index), LEVEL_COLORS[level]))
    table.setStyle(TableStyle(commands))
    return table


def short(text, limit=260):
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + " …"


def decorate(canvas, document):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, PAGE_HEIGHT - 9 * mm, PAGE_WIDTH, 9 * mm, stroke=0, fill=1)
    canvas.setFillColor(GOLD)
    canvas.rect(0, PAGE_HEIGHT - 10 * mm, PAGE_WIDTH, 1 * mm, stroke=0, fill=1)
    canvas.setFont("Amiri", 9)
    canvas.setFillColor(colors.white)
    canvas.drawRightString(PAGE_WIDTH - MARGIN, PAGE_HEIGHT - 6.3 * mm,
                           get_display(arabic_reshaper.reshape("محرك الاستدلال والاستراتيجية القانونية — قانون التجارة 17 لسنة 1999")))
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(MARGIN, 8 * mm, f"{document.page}")
    canvas.drawRightString(PAGE_WIDTH - MARGIN, 8 * mm, get_display(arabic_reshaper.reshape(
        "مسودة أولية مولدة آليًا — تخضع لمراجعة المحامي المختص ولا تعد رأيًا قانونيًا نهائيًا")))
    canvas.restoreState()


def build_report_pdf(report, case_id="", output_path=None):
    """Render the final report as an Arabic PDF. Returns the PDF bytes (and writes them if output_path is given)."""
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=MARGIN, leftMargin=MARGIN, topMargin=16 * mm,
                                 bottomMargin=16 * mm, title=f"Legal AI report {case_id}", author="Legal AI")
    check = report.get("final_citation_check", {})
    status_text, status_color = STATUS_AR.get(report.get("verification_status"), ("غير محدد", colors.grey))
    story = [para("تقرير التحليل القانوني والاستراتيجية", H1),
             para(f"رقم القضية: {case_id}   |   نوع القضية: {report.get('case_type', '')}   |   تاريخ الإصدار: "
                  "\u202a" + f"{datetime.now():%Y-%m-%d}" + "\u202c", style("meta", 10, color=colors.HexColor("#555555"), align=TA_CENTER))]
    badge = Table([[para(f"حالة التحقق من المصادر: {status_text}", style("badge", 12, True, colors.white, TA_CENTER, space_after=0))]],
                  colWidths=[CONTENT_WIDTH * 0.7], style=[("BACKGROUND", (0, 0), (-1, -1), status_color),
                                                          ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)])
    story += [Spacer(1, 3 * mm), badge]
    counts = [("نقاط القوة", len(report["strengths"])), ("نقاط الضعف", len(report["weaknesses"])),
              ("المخاطر", len(report["risks"])), ("المصادر الموثقة", len(report["legal_sources"])),
              ("التناقضات", len(report["contradictions"]))]
    summary_row = [para(f"{label}\n{value}", style("kpi", 11, True, NAVY, TA_CENTER, space_after=0), CONTENT_WIDTH / 5)
                   for label, value in counts][::-1]
    story += [Spacer(1, 3 * mm), Table([summary_row], colWidths=[CONTENT_WIDTH / 5] * 5,
                                       style=[("BOX", (0, 0), (-1, -1), 0.6, GOLD), ("INNERGRID", (0, 0), (-1, -1), 0.4, GOLD),
                                              ("BACKGROUND", (0, 0), (-1, -1), GREY)])]

    story += section("ملخص القضية") + [para(report["case_summary"])]
    story += section("الخلاصة") + [para(report["conclusion"])]
    story += section("الأطراف والطلبات")
    story.append(rtl_table(["الطرف", "الصفة"], [[p["name"], p["role"]] for p in report["parties"]], [0.6, 0.4]))
    if report["claims"]:
        story += [Spacer(1, 2 * mm), rtl_table(["رقم", "الطلب", "الصفحة"],
                                               [[c["id"], short(c["text"], 400), c["source"].get("page", "")] for c in report["claims"]],
                                               [0.08, 0.8, 0.12])]
    if report["amounts"]:
        story += [Spacer(1, 2 * mm), rtl_table(["المبلغ", "العملة"],
                                               [[f"{a['value']:,.0f}", a["currency"]] for a in report["amounts"]], [0.5, 0.5])]
    if report["legal_issues"]:
        story += section("المسائل القانونية")
        story.append(rtl_table(["رقم", "المسألة"], [[i["id"], i["question"]] for i in report["legal_issues"]], [0.1, 0.9]))

    story += section("نقاط القوة والضعف")
    story.append(rtl_table(["رقم", "نقطة القوة", "المصدر"],
                           [[s["id"], s["description"], "، ".join(s["source_ids"])] for s in report["strengths"]] or [["—", "لا يوجد", ""]],
                           [0.08, 0.72, 0.2]))
    story += [Spacer(1, 2 * mm), rtl_table(["رقم", "نقطة الضعف", "المصدر"],
                                           [[w["id"], w["description"], "، ".join(w["source_ids"])] for w in report["weaknesses"]]
                                           or [["—", "لا يوجد", ""]], [0.08, 0.72, 0.2])]

    story += section("المخاطر القانونية")
    story.append(rtl_table(["رقم", "المستوى", "الخطر", "المعالجة المقترحة"],
                           [[r["id"], LEVEL_AR.get(r["level"], r["level"]), r["description"], short(r["mitigation"], 200)]
                            for r in report["risks"]] or [["—", "", "لا توجد مخاطر مسجلة", ""]],
                           [0.07, 0.11, 0.47, 0.35], level_column=1))

    story += section("الاستراتيجيات المقترحة")
    for strategy in report["strategies"]:
        block = [para(f"{strategy['title']}  ({LEVEL_AR.get(strategy['priority'], strategy['priority'])})",
                      style("st", 11.5, True, NAVY)),
                 para(f"الهدف: {strategy['objective']}"), para(strategy["description"], SMALL)]
        block += [para(f"• {action}", SMALL) for action in strategy["required_actions"]]
        story.append(KeepTogether(block + [Spacer(1, 2 * mm)]))

    story += section("الخطوات التالية")
    story.append(rtl_table(["رقم", "الأولوية", "الإجراء"],
                           [[s["id"], LEVEL_AR.get(s["priority"], s["priority"]), s["action"]] for s in report["next_steps"]],
                           [0.08, 0.12, 0.8], level_column=1))

    story += section("المصادر القانونية الموثقة")
    if report["legal_sources"]:
        for source in report["legal_sources"]:
            block = [para(f"{source['citation']} — الحالة: {source['verification_status']} / {source['index_eligibility']}",
                          style("src", 11, True, NAVY))]
            block += [para(f"«{short(quote, 500)}»", SMALL) for quote in source["quotes"]]
            story.append(KeepTogether(block + [Spacer(1, 2 * mm)]))
    else:
        story.append(para("لم يُعثر على مصدر معتمد في قاعدة المعرفة يجيب عن مسائل هذه القضية."))

    if report.get("article_previews"):
        story += section("نصوص المواد القانونية للمراجعة")
        story.append(para("هذه النصوص من قاعدة المشروع، وليست تأكيدًا لصحة النص الساري أو انطباقه. المواد غير المعتمدة لا تدخل في المصادر الموثقة."))
        for article in report["article_previews"]:
            heading = para(f"المادة {article['article_number']} — {approval_label(article)}", style("article", 11, True, NAVY))
            heading.keepWithNext = True
            story += [heading, para(article["text"]), para("سبب العرض: " + "؛ ".join(article["reasons"]), SMALL),
                      para(f"المصدر: {article['source'] or 'قاعدة المعرفة'} | صفحة القانون: {article['page_range'] or '—'} | صف البيانات: {article['workbook_row'] or '—'}", SMALL)]
            for evidence in article.get('evidence', []):
                story.append(para(f"واقعة من المستند — صفحة {evidence.get('page') or 'غير محددة'}: {evidence['quote']}", SMALL))
                story.append(para("وجه الربط النصي: " + "، ".join(evidence.get('matched_terms', [])), SMALL))
            if article.get('related_articles'):
                story.append(para("إحالات داخل النص: " + "، ".join(map(str, article['related_articles'])), SMALL))
            for relation in article.get('judgment_relations', []):
                story.append(para(f"ارتباط مسجل: {relation.get('citation') or relation['case_id']} | {relation['relation_id']} | " + ('معتمد في القاعدة' if relation['approved'] else 'للمراجعة فقط'), SMALL))
                if relation.get('topic'):
                    story.append(para(relation['topic'], SMALL))
            if article['pages']:
                story.append(para("صفحات القضية ذات الصلة: " + "، ".join(map(str, article['pages'])), SMALL))
            story.append(Spacer(1, 2 * mm))

    story += section("التحقق النهائي من الاستشهادات (Agent 7)")
    story.append(para(f"الجمل المنقولة المدعومة: {check.get('source_quotes_supported', 0)} من {check.get('source_quotes_checked', 0)}"))
    mention_rows = [[name, "معتمد" if status == "approved" else
                     ("بانتظار اعتماد صاحب قاعدة المعرفة" if "Pending" in status else status)]
                    for name, status in check.get("mentions", {}).items()]
    if mention_rows:
        story.append(rtl_table(["المصدر المذكور في التقرير", "الحالة"], mention_rows, [0.5, 0.5]))
    for problem in check.get("problems", []):
        story.append(para(f"• {problem}", SMALL))

    if report["contradictions"] or report["missing_documents"]:
        story += section("التناقضات والمستندات الناقصة")
        if report["contradictions"]:
            story.append(rtl_table(["رقم", "الوصف", "الخطورة"],
                                   [[c["id"], c["description"], LEVEL_AR.get(c["severity"], c["severity"])]
                                    for c in report["contradictions"]], [0.08, 0.77, 0.15], level_column=2))
        if report["missing_documents"]:
            story.append(rtl_table(["الطلب", "المستند الناقص", "السبب"],
                                   [[m["claim_id"], m["description"], m["reason"]] for m in report["missing_documents"]],
                                   [0.1, 0.35, 0.55]))

    notes = list(report.get("warnings", []))
    notes += [f"تصحيح OCR في الصفحة {c['page_number']}: «{c['ocr_text']}» صُحّح إلى «{c['corrected']}»" for c in report.get("ocr_corrections", [])]
    embedding = report.get("embedding_status", {})
    notes.append(f"نموذج التضمين المستخدم: {embedding.get('embedding_model', '—')}؛ إعادة الترتيب: {embedding.get('reranker', '—')}")
    story += section("ملاحظات فنية")
    story += [para(f"• {note}", SMALL) for note in notes]

    document.build(story, onFirstPage=decorate, onLaterPages=decorate)
    pdf = buffer.getvalue()
    if output_path:
        Path(output_path).write_bytes(pdf)
    return pdf


if __name__ == "__main__":
    import json
    import sys
    source = Path(sys.argv[1])
    data = json.loads(source.read_text(encoding="utf-8"))
    target = source.with_suffix(".pdf")
    build_report_pdf(data, source.stem.replace("final_report_", ""), target)
    print("written", target)
