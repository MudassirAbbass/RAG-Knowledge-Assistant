"""Reproducible reference experiment. The model files are pinned by SHA-256."""
import base64
import csv
import functools
import io
import json
import os
import re
import secrets
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
import app
from fetch_assets import ASSETS, FILES

INFO = {'action': 'Find evidence',
 'dataset': 'SQuAD 1.1',
 'desc': 'Ask a question and inspect the strongest matching sentence.',
 'ink': '#94502e',
 'label': 'Search the corpus',
 'max': 0.95,
 'min': 0.1,
 'model': 'MiniLM L6 · int8',
 'parameter': 'Minimum similarity',
 'query': 'Which NFL team represented the AFC at Super Bowl 50?',
 'step': 0.01,
 'symbol': 'book',
 'task': 'squad',
 'tint': '#f6eee1',
 'title': 'Source desk',
 'value': 0.45}
N = app.PROJECT


def ready():
    return all((ASSETS/k).is_file() for k in FILES)


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-8)


def create_session(data):
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    opts.enable_cpu_mem_arena = False
    return ort.InferenceSession(data, sess_options=opts, providers=["CPUExecutionProvider"])


def execute(root, body):
    query = body.get("query", INFO["query"])
    if not isinstance(query, str) or len(query)>1200:
        raise ValueError("Invalid prompt")
    slider = float(body.get("value", INFO["value"]))
    if not INFO["min"] <= slider <= INFO["max"]:
        raise ValueError("Parameter outside bounds")
    key = time.strftime("%Y%m%d%H%M%S")+"-"+secrets.token_hex(6)
    folder = root/key
    target = folder/"result"
    target.mkdir(parents=True)
    start = time.perf_counter()
    report = experiment(query.strip(), slider, target)
    report.update(source=INFO["dataset"], model=INFO["model"], parameter=slider, query=query,
                  elapsed_ms=round(1000*(time.perf_counter()-start)), assets={k:v[1] for k,v in FILES.items()})
    app.write(target/"report.json",report)
    with (target/"results.csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream)
        for row in [report["columns"], *report["rows"]]:
            writer.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")) else v for v in row])
    meta=dict(project=N,id=key,created=time.strftime("%Y-%m-%d %H:%M:%S"),kind="study")
    result=dict(**meta,report=report,files=sorted(x.name for x in target.iterdir()))
    app.write(folder/"record.json",meta)
    app.write(folder/"study.json",result)
    return result


from tokenizers import Tokenizer


@functools.lru_cache(maxsize=1)
def encoder():
    tokenizer = Tokenizer.from_file(str(ASSETS/"tokenizer.json"))
    tokenizer.enable_padding()
    tokenizer.enable_truncation(max_length=128)
    path = str(ASSETS/"model.onnx")
    if N in (2,9):
        import onnx
        model = onnx.load(path)
        for layer in range(5):
            node = f"/encoder/layer.{layer}/output/LayerNorm/Add_1_output_0"
            model.graph.output.append(onnx.helper.make_tensor_value_info(node,onnx.TensorProto.FLOAT,[None,None,384]))
        path = model.SerializeToString()
    return tokenizer, create_session(path)


def encode(texts):
    tokenizer, session = encoder()
    vectors = []
    for start in range(0,len(texts),8):
        batch = tokenizer.encode_batch(texts[start:start+8])
        ids = np.asarray([item.ids for item in batch],np.int64)
        mask = np.asarray([item.attention_mask for item in batch],np.int64)
        outputs = session.run(None,{"input_ids":ids,"attention_mask":mask,"token_type_ids":np.zeros_like(ids)})
        layers = outputs[1:]+outputs[:1] if N in (2,9) else outputs[:1]
        pooled = [(x*mask[:,:,None]).sum(1)/mask.sum(1,keepdims=True) for x in layers]
        vectors.append(unit(np.stack(pooled,axis=1)))
    return np.concatenate(vectors,axis=0)


@functools.lru_cache(maxsize=1)
def corpus():
    with (ASSETS/"squad.json").open(encoding="utf8") as stream:
        articles=json.load(stream)["data"][:24]
    items=[]
    for a in articles:
        p=a["paragraphs"][0]
        qa=p["qas"][0]
        items.append((a["title"].replace("_"," "),p["context"],qa["question"],qa["answers"][0]["text"]))
    return items,encode([i[1] for i in items])[:,-1]


def experiment(query, cutoff, target):
    items, vectors = corpus()
    if N in (4,11):
        questions=[q.strip() for q in query.splitlines() if q.strip()][:8] or [items[0][2]]
        scores=encode(questions)[:,-1]@vectors.T
        rows, bars=[],[]
        for q,sim in zip(questions,scores):
            first,second=sim.argsort()[-2:][::-1]
            title,passage,_,_=items[first]
            best=float(sim[first])
            bars.append(max(best,0))
            if len(q.split())<3:
                route="Clarify"
            elif best < cutoff-0.16:
                route="Decline"
            elif best < cutoff:
                route="Retrieve more"
            elif best-sim[second]<0.025:
                route="Clarify"
            else:
                route="Answer"
            if N==4:
                quote="Insufficient evidence"
                if route=="Answer":
                    sentences=re.split(r"(?<=[.!?])\s+",passage)[:15]
                    rank=encode(sentences)[:,-1]@encode([q])[0,-1]
                    if rank.max()>=cutoff:
                        quote=sentences[int(rank.argmax())]
                    else:
                        route="Retrieve more"
                rows.append([q,route,quote,title,round(best,3)])
            else:
                rows.append([q,route,title,round(best,3),round(float(best-sim[second]),3)])
        return dict(metrics={"Questions":len(rows),"Answer":sum(r[1]=="Answer" for r in rows),"Sources":len(items)},
                    columns=["Question","Decision","Passage","Source","Score"] if N==4 else ["Question","Route","Top source","Score","Margin"],
                    rows=rows,chart=bars,caption="Top passage similarity per question",
                    note="Search covers the first paragraph of 24 SQuAD articles. A retrieved quotation is a candidate for review. Similarity cannot establish factual support.")
    questions=[i[2] for i in items]
    original=encode(questions)[:,-1]
    alternative=(query or "Find a passage about")[:160]
    if N==6:
        second=encode([alternative+" "+q for q in questions])[:,-1]@vectors.T
    else:
        short=encode([" ".join(i[1].split()[:int(cutoff)]) for i in items])[:,-1]
        second=original@short.T
    first=original@vectors.T
    rows=[]
    hits=[0,0]
    chart=[]
    for i,(a,b) in enumerate(zip(first,second)):
        rank=[int(np.where((-v).argsort()==i)[0][0])+1 for v in (a,b)]
        for j,v in enumerate((a,b)):
            hits[j]+=int(rank[j]==1 and (N==7 or v.max()>=cutoff))
        chart.append(float(b[i]))
        if N==7:
            rows.append([items[i][0],len(items[i][1].split()),*rank,round(float(b[i]-a[i]),3)])
        else:
            rows.append([questions[i],items[i][0],items[a.argmax()][0] if a.max()>=cutoff else "Abstain",
                        items[b.argmax()][0] if b.max()>=cutoff else "Abstain",*rank])
    return dict(metrics={"Original":f"{hits[0]}/24","Variant":f"{hits[1]}/24","Score drops":int(sum(b<a for a,b in zip(first.diagonal(),second.diagonal())))},
                columns=["Source","Words","Full rank","Short rank","Δ similarity"] if N==7 else ["Query","Expected","A","B","Rank A","Rank B"],
                rows=rows,chart=chart,caption="Variant similarity to the labelled paragraph",
                note="Top-1 retrieval on one labelled question per article. The variant changes "+("the query prefix. This measures retrieval, not generation." if N==6 else "the passage word budget. The tokenizer also caps each input at 128 tokens."))
