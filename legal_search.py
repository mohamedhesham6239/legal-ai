"""Local, read-only full-corpus retrieval. Approval rules remain in the original RAG.
Search candidates are not legal conclusions. Quotes are copied from the bundled data.
"""
import math
import re
from collections import Counter, defaultdict

DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789')
STOP = set('في من على الي عن ان او و او اي هذا هذه ذلك تلك التي الذي التى ما لا لم لن هل كيف ماذا متي متى كم هو هي هم كان كانت تكون يكون يجوز القانون الماده المواد ماده مواد رقم قانون التجاره تجاري تجاريه تجارى مصر المصري مصري مصريه احكام حكم نص وفقا وفق طبقا بحسب خلال بعد قبل عند حال اذا كل ايه ازاي عايز عاوزه ممكن اشرح وضح قولي قول لي لى انا عندي عندى فيه فيها بالنسبه بخصوص بتاع بتاعه اريد عاوز السؤال القضيه قضيه الدعوي دعوي المدعي المدعى عليه عليها الطرف اطراف شركه شركتين'.split())


def normalize(text):
    text = str(text or '').translate(DIGITS).translate(str.maketrans('أإآٱىةؤئ', 'اااايهوي'))
    return re.sub(r'[\u064b-\u065f\u0670\u0640]', '', text).lower()


# Language-level synonyms, not topic-to-article mappings.
ALIASES = {'بدون': 'دون', 'رصيد': 'رصيد', 'امتناع': 'امتنع', 'امتنع': 'امتنع',
           'اخطار': 'خطر', 'يخطر': 'خطر', 'اخطر': 'خطر', 'كميته': 'كميه',
           'عيوب': 'عيب', 'عيبا': 'عيب', 'شيكات': 'شيك', 'التزام': 'التزام'}
STOP = {normalize(w) for w in STOP} | set('علي الي منه منها بهم له لها بين بما مما بان انه انها كما ولا ولم وان اوجه الحاليه الحالي محتاج اعرف عرف حكم احكام سؤال مرتبط مرتبطه مناسبه جريمه عقوبه'.split())


def stem(word):
    for prefix in ('وال', 'بال', 'فال', 'كال', 'لل', 'ال'):
        if word.startswith(prefix) and len(word) - len(prefix) >= 3:
            word = word[len(prefix):]; break
    if len(word) >= 6 and word.endswith(('ات', 'ون', 'ين', 'ان', 'ها', 'هم')):
        word = word[:-2]
    return ALIASES.get(word, word)


def tokens(text):
    text = normalize(text)
    text = re.sub(r'شيك\s+(?:بدون|دون|بلا)\s+رصيد', 'شيك مقابل الوفاء رصيد', text)
    return [stem(w) for w in re.findall(r'[\u0621-\u064a]+', normalize(text)) if len(w) > 2 and w not in STOP and stem(w) not in STOP]


def segments(text):
    return [x.strip() for x in re.split(r'\n+|(?<=[.!؟؛])\s+', str(text or '')) if len(x.strip()) > 10]


def article_numbers(text):
    """Explicit references only, no amounts/dates or bare digits."""
    out = []
    for match in re.finditer(r'(?:الماده|المواد|ماده|مواد)\s*\(?\s*(\d{1,3})(?!\d)((?:\s*\)?\s*[,،و]\s*\(?\s*\d{1,3}(?!\d))*)', normalize(text)):
        out.extend(map(int, re.findall(r'\d+', match.group(1) + match.group(2))))
    return list(dict.fromkeys(out))


def approved(a):
    return a.get('index_eligibility') == 'Eligible' and bool(a.get('include_in_rag'))


class LegalSearch:
    def __init__(self, kb):
        self.articles = {int(a['article_number']): a for a in kb['articles']}
        self.judgments = {j['case_id']: j for j in kb.get('judgments', [])}
        self.relations = defaultdict(list)
        for r in kb.get('relations', []):
            if int(r['article_number']) in self.articles:
                self.relations[int(r['article_number'])].append(r)
        self.counts, self.body, self.df = {}, {}, Counter()
        for n, a in self.articles.items():
            body = Counter(tokens(a['text']))
            self.body[n] = body
            # Topics from actual linked records, never a hard-coded article list.
            metadata = ' '.join(str(r.get('article_topic') or '') for r in self.relations[n])
            c = body + Counter(tokens(metadata))
            self.counts[n] = c
            self.df.update(c.keys())
        self.avgdl = sum(map(lambda c: sum(c.values()), self.counts.values())) / max(len(self.counts), 1)
        self.idf = {t: math.log(1 + (len(self.counts)-f+.5)/(f+.5)) for t, f in self.df.items()}

    def rank(self, query, limit=8, explicit=True):
        q = set(tokens(query))
        refs = article_numbers(query) if explicit else []
        results = []
        for n, c in self.counts.items():
            shared = q & c.keys()
            body_shared = q & self.body[n].keys()
            score = sum(self.idf[t] * c[t] * 2.2 / (c[t] + 1.2*(.25+.75*sum(c.values())/max(self.avgdl,1))) for t in shared)
            # Reject generic or single weak matches; explicit lookup always allowed.
            distinctive = any(self.idf[t] >= 3.3 for t in body_shared)
            if len(q) >= 3 and len(body_shared) < 2 and n not in refs: continue
            if n not in refs and (not body_shared or (len(body_shared) < 2 and not distinctive) or score < 2.3):
                continue
            results.append((n, score + (1000 if n in refs else 0), sorted(body_shared, key=lambda t: -self.idf[t])))
        results.sort(key=lambda x: (-x[1], x[0]))
        return results[:limit]

    def snippet(self, n, query):
        q = set(tokens(query))
        parts = segments(self.articles[n]['text'])
        return max(parts, key=lambda p: sum(self.idf.get(t,0) for t in q & set(tokens(p))), default=self.articles[n]['text'])

    def row(self, n, query, evidence=(), kinds=(), reasons=()):
        a = self.articles[n]; source = a.get('source_reference') or {}
        cross = [m for m in article_numbers(a['text']) if m != n and m in self.articles]
        relations = []
        for r in self.relations[n]:
            j = self.judgments.get(r['case_id'], {})
            relations.append({'relation_id': r['relation_id'], 'case_id': r['case_id'], 'topic': r.get('article_topic'),
                              'type': r.get('relation_type'), 'evidence_text': r.get('evidence_text'),
                              'citation': j.get('official_citation'), 'source_url': j.get('source_url'),
                              'status': r.get('index_eligibility'), 'judgment_status': j.get('index_eligibility'),
                              'approved': approved(r) and approved(j), 'other_articles': [int(x['article_number']) for x in self.relations_flat(r['case_id']) if int(x['article_number']) != n]})
        matched = sorted(set(tokens(query)) & self.body[n].keys(), key=lambda t: -self.idf[t])[:6]
        return {'article_number': n, 'article_id': a['article_id'], 'text': a['text'], 'excerpt': self.snippet(n, query),
                'page_range': a.get('page_range'), 'source': source.get('Law_Source'), 'workbook_row': source.get('Workbook_Row'),
                'official_url': source.get('Official_Text_URL'), 'index_eligibility': a.get('index_eligibility'),
                'approved': approved(a), 'retrieved_verified': 'retrieved' in kinds and approved(a),
                'reasons': list(reasons) or (['تشابه نصي في الكلمات: ' + '، '.join(matched)] if matched else ['إحالة صريحة إلى رقم المادة']),
                'pages': list(dict.fromkeys(e['page'] for e in evidence if e.get('page') is not None)),
                'kinds': list(kinds), 'evidence': list(evidence), 'matched_terms': matched,
                'related_articles': cross, 'judgment_relations': relations}

    def relations_flat(self, case_id):
        return [r for rs in self.relations.values() for r in rs if r['case_id'] == case_id]

    def case_pages(self, state):
        doc = state.get('document') or {}
        return [(p.get('page_number', p.get('page')), p.get('text') or '') for p in doc.get('pages', [])] or [(None, doc.get('text') or '')]

    def case_search(self, state, limit=14):
        hits = defaultdict(lambda: {'score': 0, 'evidence': [], 'kinds': set(), 'query': []})
        fields = (state.get('case') or {}).get('fields') or {}
        other = {str(n) for n in fields.get('other_law_article_mentions') or []}
        for page, text in self.case_pages(state):
            # Every page is searched, and short windows avoid drowning a legal issue in a long file.
            parts = segments(text)
            for i in range(0, len(parts), 1):
                part = parts[i]
                for n, score, matched in self.rank(part, 4, explicit='قانون التجاره' in normalize(part)):
                    if str(n) in other: continue
                    h = hits[n]; h['score'] = max(h['score'], score)
                    h['kinds'].add('mention' if score >= 1000 else 'search')
                    evidence = {'page': page, 'quote': part[:700], 'matched_terms': matched[:6], 'score': score}
                    h['evidence'] = sorted([e for e in h['evidence'] if e['page'] != page or e['score'] > score] + [evidence], key=lambda e: -e['score'])
                    seen_pages = set()
                    h['evidence'] = [e for e in h['evidence'] if not (e['page'] in seen_pages or seen_pages.add(e['page']))][:3]
                    h['query'].append(part[:700])
        for s in state.get('verified_sources') or []:
            for n,a in self.articles.items():
                if s.get('source_id') == a['article_id']:
                    hits[n]['score'] += 2000; hits[n]['kinds'].add('retrieved'); hits[n]['query'] += s.get('questions', [])
        for n in (fields.get('linked_articles') or []) + (fields.get('article_mentions') or []):
            if str(n) not in other and str(n).isdigit() and int(n) in self.articles:
                hits[int(n)]['score'] += 1000; hits[int(n)]['kinds'].add('mention')
        ordered = sorted(hits, key=lambda n: (-hits[n]['score'], n))[:limit]
        rows = []
        for n in ordered:
            h = hits[n]; reasons = []
            if 'retrieved' in h['kinds']: reasons.append('مصدر اجتاز مراجعة الاستشهاد في مسار البحث المعتمد.')
            if 'mention' in h['kinds']: reasons.append('ورد رقم المادة في المستند أو البيانات المستخرجة.')
            if 'search' in h['kinds']: reasons.append('مرشحة من البحث في كامل نصوص المواد؛ راجع الوقائع المقتبسة وشروط النص.')
            rows.append(self.row(n, ' '.join(h['query']), h['evidence'], sorted(h['kinds']), reasons))
        return rows

    def answer(self, question, state=None, previous=None):
        """Extractive chat: no external LLM, no invented citations or legal holdings."""
        state = state or {}; previous = previous or {}
        refs = article_numbers(question)
        absent = [n for n in refs if n not in self.articles]
        q = normalize(question)
        use_case = bool(re.search(r'قضيتي|قضيتنا|القضيه|ملفي|المستند|موقفي|موقفنا|المدعي|المدعى|الادله|التناقض', q))
        follow = bool(previous.get('article_numbers')) and (not tokens(question) or bool(re.search(r'الماده دي|الماده ديه|الماده السابقه|المواد دي|اشرحها|وضحها|علاقتها|اربطها|علاقتهم|كمل|تطبيقها|معناها|الفرق بينهم', q)))
        if re.search(r'القانون المدني|قانون العقوبات|قانون العمل|قانون الاحوال الشخصيه|قانون المرافعات|جريمه القتل|قتل عمد|طلاق|ميراث', q):
            return {'message': 'هذا السؤال يشير إلى موضوع أو قانون خارج نطاق قاعدة قانون التجارة رقم 17 لسنة 1999. لا يمكنني إسناد الإجابة إلى مادة من قانون آخر.', 'rows': [], 'article_numbers': []}
        if absent:
            return {'message': 'المواد غير الموجودة في قاعدة المشروع: ' + '، '.join(map(str,absent)) + '. لا يمكن تقديم نص لها.', 'rows': [], 'article_numbers': []}
        if use_case and not state.get('document') and not refs:
            return {'message': 'ارفع القضية واقرأها وحللها أولًا لربط السؤال بوقائعها. يمكنك أيضًا السؤال عن مادة أو موضوع قانوني عام.', 'rows': [], 'article_numbers': []}
        case_note = ''
        if use_case and state.get('document') and not refs:
            report = state.get('final_report') or {}
            if 'تناقض' in q:
                items = report.get('contradictions') or []
                case_note = 'التناقضات في التقرير: ' + ('؛ '.join(str(x.get('description') or x.get('difference') or x.get('fact') or x) for x in items[:6]) if items else 'لا توجد تناقضات مسجلة في التقرير الحالي.')
            elif 'ناقص' in q or 'ناقصه' in q:
                items = report.get('missing_documents') or []
                case_note = 'المستندات الناقصة في التقرير: ' + ('؛ '.join(str(x.get('description') or x.get('document') or x) for x in items[:6]) if items else 'لا توجد مستندات ناقصة مسجلة في التقرير الحالي.')
            elif 'ملخص' in q or 'موقف' in q:
                case_note = str(report.get('case_summary') or '')
        if refs:
            rows = [self.row(n, question, kinds=['mention']) for n in refs]
        elif follow:
            rows = [self.row(n, previous.get('question',question), kinds=['followup']) for n in previous['article_numbers'] if n in self.articles]
        elif use_case and (case_note or len(tokens(question)) <= 2 or re.search(r'مواد تنطبق|المواد المناسبه|المواد المرتبطه|حلل|موقفي|موقفنا|اربط|موقف المدعي|موقف المدعي عليه',q)):
            rows = self.case_search(state, limit=6)
        else:
            ranked = self.rank(question, 6)
            if ranked:
                ranked = [r for r in ranked if r[1] >= max(2.3, ranked[0][1]*.42)]
            rows = [self.row(n, question, kinds=['search']) for n, _, _ in ranked]
        if not rows:
            return {'message': (case_note + '\n\n' if case_note else '') + 'لم أجد نصًا مطابقًا بدرجة كافية داخل قانون التجارة الموجود في قاعدة المشروع. اكتب موضوعًا أدق أو رقم المادة. لن أختلق إجابة.', 'rows': [], 'article_numbers': []}
        # Add actual case excerpts that share distinctive terms with each selected article.
        if state.get('document'):
            for row in rows:
                if row['evidence']: continue
                n = row['article_number']; evidence = []
                for page, text in self.case_pages(state):
                    for part in segments(text):
                        overlap = set(tokens(part)) & self.body[n].keys()
                        value = sum(self.idf[t] for t in overlap)
                        if len(overlap) >= 2 and value >= 5:
                            evidence.append((value, {'page':page,'quote':part[:700],'matched_terms': sorted(overlap, key=lambda t:-self.idf[t])[:6]}))
                evidence.sort(key=lambda x:-x[0]); seen = set()
                for _, e in evidence:
                    if e['page'] not in seen:
                        row['evidence'].append(e); seen.add(e['page'])
                    if len(seen)>=2: break
                row['pages'] = [e['page'] for e in row['evidence'] if e['page'] is not None]
        return {'message': (case_note + '\n\n' if case_note else '') + 'هذه أقرب النصوص من قاعدة المشروع. أورد المقتطف كما هو، والربط بالوقائع إن وجد؛ الترشيح لا يثبت انطباق النص أو صحته الرسمية.', 'rows':rows, 'article_numbers':[r['article_number'] for r in rows], 'question':question}
