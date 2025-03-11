import argparse
import json
import re
from pathlib import Path
from retrieval import Index, terms, route, resolve
from report import save


def options():
    p = argparse.ArgumentParser()
    p.add_argument('--docs', type=Path, default=Path('docs'))
    p.add_argument('--out', type=Path, default=Path('outputs'))
    p.add_argument('--backend', choices=['local', 'faiss'], default='local')
    p.add_argument('--size', type=int, default=240)
    p.add_argument('mode', choices=['ask', 'summary', 'actions'], default='ask', nargs='?')
    p.add_argument('question', nargs='?', default='When is the Atlas release scheduled?')
    return p.parse_args()


def extract(index, mode):
    if mode == 'actions':
        return [r for r in index.lines if re.search(r'\b(must|shall|will|todo|action|needs? to)\b', r['text'], re.I)]
    selected, seen = [], set()
    rows = sorted(index.lines, key=lambda r: sum(index.weights.get(t, 0) for t in set(terms(r['text']))) /
                  max(1, len(r['text'].split()))**.5, reverse=True)
    for r in rows:
        if r['source'] not in seen:
            selected.append(r)
            seen.add(r['source'])
    return selected[:5]


if __name__ == '__main__':
    a = options()
    index = Index(a.docs, a.size, a.backend)
    result = resolve(a.docs,index,a.question,a.size,a.backend) if a.mode == 'ask' else {a.mode: extract(index, a.mode)}
    save(a.out, result)


    import csv
    evidence=result.get('evidence',result.get(a.mode,[]))
    with (a.out/'sources.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f)
        writer.writerow(['source','page','sentence','text'])
        writer.writerows([e['source'],e['page'],e['sentence'],e['text']] for e in evidence)
    lines=['# '+a.mode.title()]
    if a.mode=='ask':
        lines.extend([a.question,result.get('answer',result['reason']),'Decision = '+result['route']])
    lines+=['## Source passages']+[f"- {e['source']} (page {e['page']}, sentence {e['sentence']}) — {e['text']}" for e in evidence]
    (a.out/'answer.md').write_text('\n\n'.join(lines)+'\n',encoding='utf8')
