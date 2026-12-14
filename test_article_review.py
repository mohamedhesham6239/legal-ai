"""Local regression tests: all data is read-only, no external model or OCR needed."""
import json
import unittest
from pathlib import Path
from copy import deepcopy
from legal_search import LegalSearch
from article_review import collect_article_previews, approval_label

ROOT = Path(__file__).resolve().parent
class LegalSearchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = {n: json.loads((ROOT/'knowledge_base'/(n+'.json')).read_text(encoding='utf-8')) for n in ('articles','judgments','relations')}
        cls.search = LegalSearch(cls.kb)
    def test_all_articles_searchable(self):
        self.assertEqual(len(self.search.articles),549)
        for n in self.search.articles:
            answer=self.search.answer(f'المادة {n}')
            self.assertEqual(answer['article_numbers'],[n])
            self.assertEqual(answer['rows'][0]['text'],self.search.articles[n]['text'])
    def test_distinct_commercial_topics(self):
        for q,n in [('خطاب الضمان امتناع البنك عن الوفاء للمستفيد',358),('الحساب المشترك السحب بموافقة اصحابه',308),('عقد وكالة العقود الكتابة والاجر',180),('التضامن بين الكفلاء في الدين التجاري',47),('عيب المبيع نقص الكمية الاخطار',101),('تقادم دعاوى رجوع حامل الشيك',531)]:
            with self.subTest(q=q):self.assertIn(n,self.search.answer(q)['article_numbers'])
    def test_case_links_later_page(self):
        state={'document':{'pages':[{'page_number':1,'text':'مذكرة عامة'},{'page_number':12,'text':'الحساب المشترك والسحب بموافقة اصحابه جميعا.'}]}}
        rows=collect_article_previews(state,self.kb)
        row=next(r for r in rows if r['article_number']==308)
        self.assertIn(12,row['pages']);self.assertIn('الحساب المشترك',row['evidence'][0]['quote'])
        self.assertTrue(row['judgment_relations']);self.assertTrue(all(r['case_id'] in self.search.judgments for r in row['judgment_relations']))
        self.assertFalse(row['approved']);self.assertIn('بانتظار الاعتماد',approval_label(row))
    def test_case_chat(self):
        state={'document':{'pages':[{'page_number':4,'text':'الحساب المشترك والسحب بموافقة اصحابه جميعا.'}]}}
        answer=self.search.answer('ما هي المواد المرتبطة بالقضية الحالية؟',state)
        self.assertIn(308,answer['article_numbers'])
        answer=self.search.answer('المادة 308',state)
        self.assertIn(4,answer['rows'][0]['pages'])
        follow=self.search.answer('وضح المادة دي',state,answer)
        self.assertEqual(follow['article_numbers'],[308])
    def test_scope_and_missing(self):
        for q in ['هل الجو جميل اليوم','المادة 999','المادة 101 من القانون المدني','جريمة القتل','ما المواد المرتبطة بالقضية الحالية؟']:
            self.assertFalse(self.search.answer(q)['rows'],q)
    def test_explicit_multiple(self):
        self.assertEqual(self.search.answer('المواد ١٠١ و٩٦')['article_numbers'],[101,96])
    def test_no_approval_mutation(self):
        before=deepcopy(self.kb)
        self.search.answer('خطاب الضمان')
        self.assertEqual(self.kb,before)
        self.assertTrue(all(not a['include_in_rag'] for a in self.kb['articles']))
    def test_other_law_mentions(self):
        self.assertEqual(collect_article_previews({'case':{'fields':{'article_mentions':[69],'other_law_article_mentions':[69]}}},self.kb),[])
    def test_case_report_json_serializable(self):
        rows=self.search.case_search({'document':{'text':'تقادم دعاوى رجوع حامل الشيك على الساحب'}})
        self.assertTrue(rows);json.dumps(rows,ensure_ascii=False)
if __name__=='__main__': unittest.main()
