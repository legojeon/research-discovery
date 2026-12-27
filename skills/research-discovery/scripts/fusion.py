"""Fuse independent ranked lists without allowing score units or tail ties to dominate."""
from collections import defaultdict
import heapq


def top(scores, depth=100):
    return heapq.nsmallest(depth,(i for i,s in scores.items() if s>0),key=lambda i:(-scores[i],i))


def fuse(*lists, depth=100):
    points = defaultdict(float)
    for order in lists:
        for rank, idx in enumerate(dict.fromkeys(order),1):
            if rank>depth:
                break
            points[idx] += 1/(60+rank)
    return sorted(points,key=lambda i:(-points[i],i))


def cosine_top(values, depth=100):
    import numpy as np
    if len(values)<=depth:
        chosen=range(len(values))
    else:
        threshold = np.partition(values,-depth)[-depth]
        chosen = (int(i) for i in np.flatnonzero(values>=threshold))
    return sorted(chosen,key=lambda i:(-float(values[i]),i))[:depth]


def rerank(papers, query, abstract=None, encoder=None):
    """Rank titles using the same lists and depths as the v3 evaluation."""
    if __package__:
        from .retrieve import Index
        from .semantic import Encoder
    else:
        from retrieve import Index
        from semantic import Encoder
    rows=list(papers)
    original=Index(rows)
    title_index=Index([{"title":r["title"]} for r in rows])
    backend=encoder if encoder is not None else Encoder()
    docs=backend.encode([r["title"] for r in rows])
    queries=[query]+([abstract] if abstract else [])
    vectors=backend.encode(queries)
    orders=[]
    signals={}
    for n,text in enumerate(queries):
        values=docs @ vectors[n]
        lexical=title_index.scores(text)
        sparse=top(lexical)
        dense=cosine_top(values)
        orders.append(fuse(sparse,dense))
        if not n:
            signals={'title_bm25':sparse,'title_cosine':dense}
    combined=fuse(*orders) if abstract else orders[0]
    # Keep the original v2 full-metadata ordering available, including unscored rows.
    old=original.scores(query)
    tail=sorted(range(len(rows)),key=lambda i:(-old.get(i,0),i))
    ranks={k:{i:j for j,i in enumerate(order,1)}
           for k,order in dict(**signals,v2=tail,hybrid=combined).items()}
    chosen=set(combined)
    for idx in combined+[i for i in tail if i not in chosen]:
        yield dict(rows[idx],original_rank=idx+1,bm25=round(old.get(idx,0),6),
                   retrieval_mode="hybrid+abstract" if abstract else "hybrid",
                   retrieval_ranks={k:order.get(idx) for k,order in ranks.items()})
