"""Local hybrid title ranking with BM25 fallback and complete source retention."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import unicodedata


STOP = set("a an the of from in for with and or to at as how this that their using via based through by using on towards toward into under over from approach system novel new study".split())
ALIASES = {
    "millimeterwave": "mmwave", "millimetrewave": "mmwave", "wlan": "wifi",
    "uwb": "ultrawideband", "imu": "inertial", "ppg": "photoplethysmography",
    "csi": "channelstateinformation", "ecg": "electrocardiogram",
}


def tokens(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"\b(mm|millimet(?:er|re))[- ]?wave\b", "mmwave", text)
    text = re.sub(r"\bwi[- ]fi\b", "wifi", text)
    text = re.sub(r"\bultra[- ]?wide[- ]?band\b", "ultrawideband", text)
    text = re.sub(r"\bchannel state information\b", "channelstateinformation", text)
    for t in re.findall(r"[^\W_]+", text):
        if len(t) < 2 or t in STOP:
            continue
        if len(t) > 4 and t.endswith("s") and not t.endswith(("ss", "us", "is")):
            t = t[:-1]
        yield ALIASES.get(t, t)


class Index:
    def __init__(self, papers):
        self.data = list(papers)
        if not self.data or any(not isinstance(p, dict) or not isinstance(p.get("title"), str)
                                or not p["title"].strip() for p in self.data):
            raise ValueError("provide a nonempty list of titled papers")
        self.postings = defaultdict(list)
        self.length = []
        for i, p in enumerate(self.data):
            counts = Counter(tokens(p["title"] + " " + (p.get("abstract") or "")))
            self.length.append(sum(counts.values()))
            for word, n in counts.items():
                self.postings[word].append((i, n))
        self.mean = sum(self.length) / len(self.data) or 1

    def scores(self, query):
        result = defaultdict(float)
        for word in sorted(set(tokens(query))):
            postings = self.postings.get(word, ())
            idf = math.log((len(self.data) + 1) / (len(postings) + .5))
            for i, tf in postings:
                result[i] += idf * (2.2 * tf) / (tf + 1.2 * (.25 + .75 * self.length[i] / self.mean))
        return result

    def ranked(self, query):
        values = self.scores(query)
        for i in sorted(range(len(self.data)), key=lambda i: (-values.get(i, 0), i)):
            yield dict(self.data[i], original_rank=i+1, bm25=round(values.get(i, 0), 6))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pool", type=Path)
    p.add_argument("--query", required=True)
    p.add_argument("--mode", choices=("auto","hybrid"), default="auto")
    p.add_argument("--imwut-abstract", type=Path,
                   help="UTF-8 query abstract for IMWUT literature retrieval only")
    opt = p.parse_args()
    try:
        rows = json.loads(opt.pool.read_text(encoding="utf-8"))
        if isinstance(rows, dict):
            rows = rows["papers"]
        if not list(tokens(opt.query)):
            raise ValueError("use substantive search terms")
        index = Index(rows)
        abstract = opt.imwut_abstract.read_text(encoding="utf-8").strip() if opt.imwut_abstract else None
        if opt.imwut_abstract and not abstract:
            p.error("the second query requires a nonempty abstract and hybrid mode")
        try:
            from fusion import rerank
            ranked = list(rerank(rows,opt.query,abstract))
        except (ImportError,OSError,ValueError,RuntimeError) as exc:
            if opt.mode=="hybrid" or opt.imwut_abstract:
                p.error(f"local semantic model unavailable: {exc}")
            import sys
            print(f"Using BM25 only. Local semantic model unavailable: {exc}", file=sys.stderr)
            ranked=[dict(r,retrieval_mode="bm25") for r in index.ranked(opt.query)]
        print(json.dumps(ranked, ensure_ascii=False, indent=2))
    except (TypeError, ValueError, KeyError, OSError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
