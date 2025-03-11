"""Deterministic extractive retrieval with source locations."""
from collections import Counter
from pathlib import Path
import math
import re

STOP = set("a an and are as at be by can do does for from have how i in is it its me of on or please s should tell that the their this to was we what when where which who why will with would".split())


def terms(s):
    return [w for w in re.findall(r'[^\W_]+', s.casefold()) if w not in STOP]


def pages(folder):
    for path in sorted(Path(folder).rglob('*')):
        if not path.is_file() or path.is_symlink():
            continue
        src = path.relative_to(folder).as_posix()
        suffix = path.suffix.lower()
        if suffix in ['.md', '.txt']:
            yield src, 1, path.read_text(encoding='utf-8-sig')
        elif suffix == '.pdf':
            from pypdf import PdfReader
            for i, page in enumerate(PdfReader(path).pages):
                yield src, i + 1, page.extract_text() or ''
        elif suffix == '.docx':
            from docx import Document
            yield src, 1, '\n'.join(p.text for p in Document(path).paragraphs)


def segment(text, size, backend):
    if backend == 'faiss':
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        return RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=size//6).split_text(text)
    words = text.split()
    chunks = []
    while words:
        keep, n = [], 0
        for w in words:
            if keep and n + len(w) > size:
                break
            keep.append(w)
            n += len(w) + 1
        chunks.append(' '.join(keep))
        if len(keep) == len(words):
            break
        words = words[max(1, len(keep) - len(keep)//6):]
    return chunks


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', text) if s.strip() and not s.startswith('#')]


class Index:
    def __init__(self, folder, size=240, backend='local'):
        if size < 32:
            raise ValueError('Chunk size must be at least 32 characters')
        self.pages = list(pages(folder))
        self.chunks = []
        self.lines = []
        for src, page, text in self.pages:
            for j, sentence in enumerate(sentences(text), 1):
                self.lines.append(dict(source=src, page=page, sentence=j, text=sentence))
            for j, chunk in enumerate(segment(text, size, backend), 1):
                self.chunks.append(dict(source=src, page=page, chunk=j, text=chunk))
        df = Counter(w for c in self.chunks for w in set(terms(c['text'])))
        self.weights = {w: 1 + math.log((1 + len(self.chunks)) / (1 + n)) for w, n in df.items()}
        self.vectors = [self.vector(c['text']) for c in self.chunks]
        self.faiss = None
        if backend == 'faiss' and df:
            import faiss
            import numpy as np
            self.vocab = {w:i for i, w in enumerate(sorted(df))}
            self.faiss = faiss.IndexFlatIP(len(df))
            for v in self.vectors:
                self.faiss.add(self.dense(v))

    def vector(self, text):
        counts = Counter(terms(text))
        v = {w: (1 + math.log(n)) * self.weights.get(w, 1.) for w, n in counts.items()}
        length = math.sqrt(sum(t*t for t in v.values())) or 1
        return {k: v/length for k,v in v.items()}

    def dense(self, v):
        import numpy as np
        out = np.zeros((1, len(self.vocab)), dtype='float32')
        for w, x in v.items():
            if w in self.vocab:
                out[0, self.vocab[w]] = x
        return out

    def search(self, question, k=4):
        if k < 1:
            raise ValueError('k must be positive')
        v = self.vector(question)
        if self.faiss is not None:
            scores, ids = self.faiss.search(self.dense(v), min(k, len(self.chunks)))
            ranked = zip(scores[0], ids[0])
        else:
            ranked = sorted(((sum(t * row.get(w, 0) for w,t in v.items()), i)
                             for i,row in enumerate(self.vectors)), reverse=True)[:k]
        return [dict(self.chunks[i], score=round(float(score), 6)) for score,i in ranked if score > 0]


def route(index, question):
    keys = set(terms(question))
    if not keys or keys <= {'help', 'more', 'details', 'explain', 'project', 'about'}:
        return dict(route='clarify', reason='Please name a topic or specify the fact you need.', evidence=[])
    hits = index.search(question, 6)
    candidates = []
    for hit in hits:
        for line in index.lines:
            if line['source'] != hit['source'] or line['page'] != hit['page']:
                continue
            if ' '.join(line['text'].split()) not in ' '.join(hit['text'].split()):
                continue
            found = set(terms(line['text']))
            score = len(keys & found) / len(keys)
            if score and line not in [c[2] for c in candidates]:
                candidates.append((score, -len(found - keys), line))
    candidates.sort(key=lambda x: x[:2], reverse=True)
    if not candidates:
        return dict(route='decline', reason='No matching evidence in the indexed text.', evidence=[])
    best = candidates[0][0]
    evidence = [dict(line, coverage=score) for score, _, line in candidates if score == best][:4]
    if best < 1:
        return dict(route='retrieve_more', reason='Only some query terms are supported. Add sources or rephrase.', evidence=evidence)
    dates = {tuple(re.findall(r'\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|august|september|october|november|december)\b', e['text'].casefold())) for e in evidence} - {()}
    if len(dates)>1 and re.search(r'\bwhen\b',question,re.I):
        return dict(route='clarify',reason='Time expressions disagree. Specify the applicable version.',evidence=evidence)
    numbers = {tuple(re.findall(r'\b\d+\b', e['text'])) for e in evidence} - {()}
    if len(numbers) > 1 or len({bool(re.search(r'\b(no|never|not)\b', e['text'], re.I)) for e in evidence}) > 1:
        return dict(route='clarify', reason='Matching passages may conflict. Specify the source or version.', evidence=evidence)
    if re.search(r'\bwhen\b', question, re.I) and not re.search(
        r'\d|\b(today|tomorrow|yesterday|monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|august|september|october|november|december|weekly|daily|monthly)\b', evidence[0]['text'], re.I
    ):
        return dict(route='retrieve_more', reason='No clear time expression in the best passage.', evidence=evidence)
    if re.search(r'\b(why|how)\b', question, re.I) and not re.search(r'\b(because|due to|by|using|steps)\b', evidence[0]['text'], re.I):
        return dict(route='retrieve_more', reason='The passage may not explain the requested cause or method.', evidence=evidence)
    return dict(route='answer', reason='A complete sentence covers all content terms.', evidence=evidence, answer=evidence[0]['text'])


def resolve(folder, index, question, size, backend):
    """Retry evidence broken by boundaries, preserving the first decision for audit."""
    first=route(index,question)
    attempts=[dict(size=size,decision=first['route'],reason=first['reason'])]
    result=first
    if first['route'] in ('decline','retrieve_more') and index.search(question,1) and size<4096:
        wider=min(4096,max(size*3,512))
        second=route(Index(folder,wider,backend),question)
        attempts.append(dict(size=wider,decision=second['route'],reason=second['reason']))
        if second['route'] in ('answer','clarify') or not first['evidence']:
            result=second
    return dict(**result,attempts=attempts)
