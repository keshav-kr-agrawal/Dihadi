"""From a worker's question, in Hindi, Hinglish or English, to the right order among every page of all of them.

  python eval/search.py            replay     python eval/search.py --live FOLDER_OR_MODEL     embed what is not recorded

Three ways: matching words (BM25), Param 2 Embedding, and Dihadi's own reading of the place and the date.
Finding the state is one thing and finding the order in force on the day is another, so both are counted.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import sys
from collections import Counter

import numpy as np

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from all_pages import texts  # noqa: E402
from questions import TODAY, from_patram  # noqa: E402

from dihadi.pages import orders  # noqa: E402
from dihadi.param2 import Embedder  # noqa: E402
from dihadi.patram import Reader  # noqa: E402


def words(t: str) -> list[str]:
    return re.findall(r"[a-z]{2,}|\d+|[\u0900-\u097F]+", re.sub(r"<[^>]+>", " ", t).lower())


def bm25(qs: list[str], docs: list[str], k: float = 1.2, b: float = 0.75) -> np.ndarray:
    tf = [Counter(words(d)) for d in docs]
    n = [sum(c.values()) for c in tf]
    avg, df = sum(n) / len(n), Counter(w for c in tf for w in c)
    return np.array([[sum(math.log(1 + (len(docs) - df[w] + 0.5) / (df[w] + 0.5)) * c[w] * (k + 1) / (c[w] + k * (1 - b + b * m / avg)) for w in set(words(q)) if w in c) for c, m in zip(tf, n)] for q in qs])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", help="folder or name of the embedding model")
    ap.add_argument("--name", help="Patram's recording file, when it is not the published model at full precision")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    a = ap.parse_args()
    pages = {k: t for k, t in texts(Reader(a.recordings, None, name=a.name)).items() if len(t) > 40}
    where, docs = list(pages), list(pages.values())
    state = {o["id"]: o["state"] for o in orders()}
    qs = [ln.rsplit(" | ", 1) for ln in (ROOT / "data/questions/questions.txt").read_text(encoding="utf-8").splitlines() if ln and ln[0] != "#"]
    qs = [(q, w.split()[1]) for q, w in qs if w.split()[0] in ("below", "meets", "rate", "choose")]
    emb = Embedder(pathlib.Path(a.recordings) / "param2.npz", a.live)
    book = from_patram(a.recordings, a.name)
    asked = [q for q, _ in qs]
    ranks = {"Matching words": bm25(asked, docs), "Param 2 Embedding": emb(asked, query=True) @ emb(docs).T}
    hindi = [bool(re.search(r"[\u0900-\u097F]", q)) for q in asked]
    out = {}
    print(f"{len(qs)} questions ({sum(hindi)} in Hindi script), {len(docs)} pages of {len(state)} orders\n{'':24}{'right state first':>18}{'  in Hindi':>10}{'right order first':>19}{'in first five':>15}")
    for name, s in ranks.items():
        got = []
        for i, (_, want) in enumerate(qs):
            found = [where[j][0] for j in np.argsort(-s[i], kind="stable")] if s[i].max() > 0 else [""]
            seen = list(dict.fromkeys(found))
            got.append((state.get(seen[0]) == state[want], seen[0] == want, want in seen[:5]))
        out[name] = [sum(g[k] for g in got) for k in range(3)]
        print(f"{name:24}{out[name][0]:18}{sum(g[0] for g, h in zip(got, hindi) if h):10}{out[name][1]:19}{out[name][2]:15}")
    got = [(book.answer(q, TODAY).order or "", w) for q, w in qs]
    d = [sum(state.get(g) == state[w] for g, w in got), sum(g == w for g, w in got)]
    print(f"{'Dihadi':24}{d[0]:18}{sum(state.get(g) == state[w] for (g, w), h in zip(got, hindi) if h):10}{d[1]:19}{'':>15}")
    (ROOT / f"results/search{'_' + a.name if a.name else ''}.json").write_text(json.dumps(dict(questions=len(qs), pages=len(docs), ways=out, dihadi=d), indent=1))


if __name__ == "__main__":
    main()
