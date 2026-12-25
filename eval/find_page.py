"""Read, then retrieve, on public documents: which page of 271 answers the question, and what does it say?

  python eval/find_page.py                   replay the recorded readings and answers
  python eval/find_page.py --live            Patram reads the pages, then answers 500 questions from the page that was found
  python eval/find_page.py --live --reader docling

TAT-DQA's test set: 1,663 questions written by people on pages of company reports. Every page is read once. A question's
words are matched with the words of each page (BM25, k1 1.5, b 0.75, fixed before any page was read). For 500
questions drawn at random (seed 28), Patram then sees the picture of the page that was found, and only that page, and answers.
An answer counts if it is the published one: the same number to two decimals, whatever its scale, or the same words.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import re
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from dihadi.patram import NotRecorded, Reader, key, made  # noqa: E402

READ, MAX = "Extract all text from this page.", 4096
ASK = ("Answer the question from this page. Give only the answer: a number, or a few words copied from the page. "
       "If there are several answers, separate them with ||.\nQuestion: {q}\nAnswer:")
REV = "b46fea43695e14697510104a3331d9e88683a416"  # vidore/tatdqa_test


def pictures(folder: pathlib.Path) -> dict[str, bytes]:
    import urllib.request

    import pyarrow.parquet as pq

    out = {}
    for i in (0, 1):
        f = folder / f"tatdqa_{i}.parquet"
        if not f.exists():
            part = f.with_suffix(f".{random.random()}")
            urllib.request.urlretrieve(f"https://huggingface.co/datasets/vidore/tatdqa_test/resolve/{REV}/data/test-0000{i}-of-00002.parquet", part)
            part.replace(f)
        for x in pq.read_table(f, columns=["image", "image_filename"]).to_pylist():
            out[x["image_filename"].split("/")[-1][:-4]] = x["image"]["bytes"]
    return out


def words(text: str) -> list[str]:
    text = re.sub(r"(?<=\d),(?=\d)", "", re.sub(r"<[^>]+>", " ", text.lower()))
    return re.findall(r"\d+(?:\.\d+)?|[^\W\d_]+", text)


class Index:
    def __init__(self, texts: dict[str, str]):
        self.tf = {p: Counter(words(t)) for p, t in texts.items()}
        self.long = {p: sum(c.values()) for p, c in self.tf.items()}
        self.mean = sum(self.long.values()) / len(self.long)
        self.df = Counter(w for c in self.tf.values() for w in c)

    def best(self, question: str, n: int = 5) -> list[str]:
        score, total = Counter(), len(self.tf)
        for w in set(words(question)) & self.df.keys():
            idf = math.log(1 + (total - self.df[w] + .5) / (self.df[w] + .5))
            for p, c in self.tf.items():
                if c[w]:
                    score[p] += idf * c[w] * 2.5 / (c[w] + 1.5 * (.25 + .75 * self.long[p] / self.mean))
        return [p for p, _ in sorted(score.items(), key=lambda x: (-x[1], x[0]))[:n]]


def number(s: str) -> float | None:
    s = re.sub(r"[\s$€£¥,]|(?:thousand|million|billion|percent|%|s?hares|years?)", "", str(s).lower())
    m = re.fullmatch(r"(\()?-?(\d+(?:\.\d+)?|\.\d+)\)?", s)
    return m and round(float(m[2]) * (-1 if m[1] or s.startswith("-") else 1), 2)


def right(said: str, gold) -> bool:
    gold = gold if isinstance(gold, list) else [gold]
    plain = lambda s: number(s) if number(s) is not None else " ".join(w for w in words(str(s)) if w not in ("a", "an", "the"))  # noqa: E731
    return Counter(map(plain, said.strip().split("||"))) == Counter(map(plain, map(str, gold)))


def once(said: str) -> str:
    """The same answer given twice, "0.3 || 0.3", counted once."""
    return "||".join(dict.fromkeys(x.strip() for x in said.split("||")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--reader", choices=["patram", "docling", "tesseract"], help="which one to run live")
    ap.add_argument("--part", type=int, nargs=2, default=(0, 1), help="read only every n-th page: which, of how many")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    ap.add_argument("--data", default=str(ROOT / "data/benchmarks"))
    a = ap.parse_args()
    from plain_ocr import TESSERACT, Tesseract
    from rival import VERSION, Docling

    d = json.loads((ROOT / "data/questions/tatdqa.json").read_text(encoding="utf-8"))
    pages, questions = d["pages"], d["questions"]
    readers = {"Patram 1.5": Reader(a.recordings), "Docling": Reader(a.recordings, model="docling", revision=VERSION), "Tesseract": Reader(a.recordings, model="tesseract", revision=TESSERACT)}
    raw = {}
    if a.live:
        pathlib.Path(a.data).mkdir(parents=True, exist_ok=True)
        raw = pictures(pathlib.Path(a.data))
    picture = {p: made(raw.get(p, b"-"), f"tatdqa:{p}") for p in pages}
    calls = [(READ, picture[p]) for p in pages]
    if a.live:
        rd = readers[{"docling": "Docling", "tesseract": "Tesseract"}.get(a.reader, "Patram 1.5")]
        if a.reader == "docling":
            rd.backend = Docling()
        elif a.reader == "tesseract":
            rd.backend = Tesseract()
        else:
            from dihadi.live import connect

            rd.backend = connect()
        rd.ask_many(calls[a.part[0]::a.part[1]], MAX, "find_page")
        if a.part[1] > 1:
            return

    print(f"TAT-DQA test: {len(questions):,} questions, {len(pages)} pages of company reports\n")
    found, out = {}, {}
    print(f"{'Pages read by':14}{'right page first':>18}{'in the first 5':>16}{'nDCG@5':>9}")
    for name, rd in readers.items():
        try:
            index = Index(dict(zip(pages, rd.ask_many(calls, MAX))))
        except NotRecorded as e:
            print(f"{name:14}  not read yet: {str(e).split(' answers')[0]} pages missing")
            continue
        found[name] = [index.best(q[1]) for q in questions]
        rank = [b.index(q[0]) if q[0] in b else None for b, q in zip(found[name], questions)]
        out[name] = dict(first=sum(r == 0 for r in rank) / len(rank), in5=sum(r is not None for r in rank) / len(rank), ndcg5=sum(1 / math.log2(r + 2) for r in rank if r is not None) / len(rank))
        print(f"{name:14}{100 * out[name]['first']:17.1f}%{100 * out[name]['in5']:15.1f}%{100 * out[name]['ndcg5']:9.1f}")
    print("Published on this set, nDCG@5 (ColPali paper, table 2): BM25 on OCR text 62.7, ColPali 65.8. Their page count and word splitting may differ from ours.")

    some = sorted(random.Random(28).sample(range(len(questions)), 500))
    patram = readers["Patram 1.5"]
    # The answers were asked where Docling's readings were not at hand: a row needs an answer for every page it found.
    have = lambda p, i: patram.backend or key(patram.model, patram.revision, ASK.format(q=questions[i][1]), picture[p], 200) in patram.seen  # noqa: E731
    found = {n: f for n, f in found.items() if n == "Patram 1.5" or all(have(p, i) for i in some for p in f[i][:1])}
    asked = {(p, i) for f in found.values() for i in some for p in f[i][:1]} | {(questions[i][0], i) for i in some}
    order = sorted(asked, key=lambda x: (x[1], x[0]))
    try:
        said = dict(zip(order, patram.ask_many([(ASK.format(q=questions[i][1]), picture[p]) for p, i in order], 200, "find_page answer")))
    except NotRecorded as e:
        print("\nAnswers: not asked yet,", str(e).split(" answers")[0])
    else:
        kinds = {"copied from the page": ("span", "multi-span"), "worked out from it": ("arithmetic", "count")}
        print(f"\nPatram's answer from the picture of the page, {len(some)} questions" + "".join(f"{k:>24}" for k in ["all", *kinds]))
        rows = {f"page found by {n}": lambda i, n=n: (found[n][i] or [""])[0] for n in found} | {"the right page given": lambda i: questions[i][0]}
        for name, page in rows.items():
            ok = {i: right(said.get((page(i), i), ""), questions[i][2]) for i in some}
            both = sum(ok[i] and page(i) == questions[i][0] for i in some)
            cells = [f"{100 * sum(ok[i] for i in w) / len(w):.1f}%" for w in (some, *([i for i in some if questions[i][3] in k] for k in kinds.values()))]
            again = sum(right(once(said.get((page(i), i), "")), questions[i][2]) for i in some)
            out["answers, " + name] = dict(right=sum(ok.values()), right_and_cited=both, right_repeats_once=again, n=len(some))
            print(f"  {name:48}" + "".join(f"{c:>24}" for c in cells) + f"   right, with the right page cited: {both}; repeats counted once: {100 * again / len(some):.1f}%")
        print("  Our prompt offered || for several answers, and Patram often gave one answer twice. Counting repeats once was added after seeing the answers.")
    (ROOT / "results").mkdir(exist_ok=True)
    if out:
        (ROOT / "results/find_page.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
