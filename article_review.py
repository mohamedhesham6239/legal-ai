"""Read-only full-corpus legal review, separate from verified RAG sources."""
from legal_search import LegalSearch


def collect_article_previews(state, kb):
    return LegalSearch(kb).case_search(state)


def approval_label(row):
    if row['retrieved_verified']:
        return 'مصدر مسترجع مع مقتطف اجتاز مراجعة الاستشهاد'
    if row['approved']:
        return 'معتمد في قاعدة المعرفة — لم يتحقق Agent 7 من انطباقه هنا'
    return 'بانتظار الاعتماد — نص من قاعدة المشروع وليس استشهادًا موثقًا'
