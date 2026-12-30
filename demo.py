"""Offline ranking, routing and privacy-preserving trace demonstration."""
import json
import math
import re
from collections import Counter
from pathlib import Path
from time import perf_counter
from evaluate import aggregate

ROOT = Path(__file__).parent
DATA = json.loads((ROOT / "fixture.json").read_text(encoding="utf8"))
DOCS = DATA["docs"]
THRESHOLD = 0.49


def tokenize(text):
    return [s for s in re.findall(r"[a-z0-9]+", text.lower())
            if s not in {"what","the","is","an","a","i","of","do","how","can",
                         "when","for","to","are","in","on","my","and","me","does","where"}]


def retrieve(query, expanded=False):
    terms = set(tokenize(query))
    if expanded:
        terms.update(DATA["aliases"].get(t,t) for t in list(terms))
    docs = {key: Counter(tokenize(value)) for key,value in DOCS.items()}
    avg = sum(map(lambda d: sum(d.values()), docs.values())) / len(docs)
    scores = {}
    for key, bag in docs.items():
        total = 0
        for t in sorted(terms):
            freq = bag[t]
            df = sum(t in d for d in docs.values())
            idf = math.log(1 + (len(docs)-df+.5)/(df+.5))
            total += idf * freq*2.2 / (freq + 1.2*(.25+.75*sum(bag.values())/avg))
        if total:
            scores[key] = total
    return sorted(scores,key=lambda d:(-scores[d],d))


def run(query, mode="fusion"):
    start = perf_counter()
    if mode not in {"bm25","fusion"}:
        raise ValueError("unknown mode")
    blocked = re.search(DATA["review_pattern"], query, flags=re.I)
    base = [] if blocked else retrieve(query)
    alt = [] if blocked else retrieve(query, True)
    if mode == "fusion":
        fused = Counter()
        for ranking in [base, alt]:
            for i, key in enumerate(ranking,1):
                fused[key] += 1/(60+i)
        ranked = sorted(fused,key=lambda d:(-fused[d],d))
    else:
        ranked = base
    words = set(tokenize(query))
    matching = set(tokenize(DOCS[ranked[0]])) if ranked else set()
    confidence = sum(t in matching or DATA["aliases"].get(t) in matching for t in words)/max(1,len(words))
    if blocked or confidence < THRESHOLD:
        route, ranked = "review", []
    else:
        route = "draft"
    trace = dict(mode=mode, threshold=THRESHOLD, confidence=round(confidence,4),
                 reason="policy" if blocked else "low_overlap" if route=="review" else "matched",
                 route=route, ranked=ranked[:2], elapsed_ms=round(1000*(perf_counter()-start),3))
    return trace


def report(mode):
    cases = []
    for q in DATA["questions"]:
        trace = run(q["query"],mode)
        cases.append({**q,**trace})
    return aggregate(cases,2)


if __name__ == "__main__":
    print(json.dumps({key: report(key) for key in ["bm25","fusion"]},indent=2))
