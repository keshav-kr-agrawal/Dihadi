"""Worker questions, end to end. Expected answers were written by hand from the labels.

  python eval/questions.py --from labels     tests the question side alone, on figures read by eye
  python eval/questions.py                   uses what Patram read (needs its recordings)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from dihadi.answer import Book, Order  # noqa: E402
from dihadi.pages import orders  # noqa: E402
from dihadi.rates import Rate  # noqa: E402

TODAY = dt.date(2026, 12, 24)


def from_labels() -> Book:
    book = {o["id"]: Order(o["id"], o["state"], o["title"], o["signed"], o["source"]) for o in orders()}
    for f in json.loads((ROOT / "data/labels/facts.json").read_text()):
        keep = {k: f[k] for k in ("category", "label", "effective", "day", "month", "base", "base_date", "da", "base_period", "scope", "zone")}
        book[f["doc"]].rates.append((f["page"], Rate(**keep)))
    return Book(list(book.values()))


def from_patram(folder: str, name: str | None = None, pages: dict | None = None) -> Book:
    """Pages that Patram has not read yet are left out, and said so."""
    from dihadi.patram import Reader
    from orders import read

    reader, out, missing = Reader(folder, None, name=name), [], []
    for o in orders():
        x = Order(o["id"], o["state"], o["title"], o["signed"], o["source"])
        got = read(o, reader)
        missing += [f"{o['id']} p{p}" for p in o["pages"] if p not in got]
        for p, page in got.items():
            if pages is not None:
                pages[o["id"], p] = page
            x.rates += [(p, r) for r in page.rates]
        out.append(x)
    if missing:
        print(f"Not read yet: {len(missing)} pages, for example {missing[0]}", file=sys.stderr)
    return Book(out)


def with_later(folder: str, pages: dict | None = None) -> Book:
    """What the phone page answers from: the 41 orders, and the later ones that were read after the tests were frozen."""
    from dihadi.patram import Reader
    from dihadi.served import served

    return Book(from_patram(folder, None, pages).orders + served(Reader(folder, None), pages))


def judge(book: Book, q: str, want: str) -> tuple[bool, str, str]:
    a = book.answer(q, TODAY)
    kind, *rest = want.split()
    rate = a.rate[a.kind] if a.rate else None
    got = {"not_found": "nf", "need": "need " + ",".join(a.need)}.get(a.status) or f"{a.status} {a.order} {rate:.10g}" + (f" {a.short_by:.10g}" if a.status == "below" else "")
    if a.status == "need" and a.order:
        got = f"choose {a.order}"
    return got == want, got, a.status


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", choices=["labels", "patram"], default="patram")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    ap.add_argument("--name", help="recording file, when it is not the published model at full precision")
    ap.add_argument("--later", action="store_true", help="the orders added after the tests were frozen, with their own questions")
    a = ap.parse_args()
    book = with_later(a.recordings) if a.later else from_labels() if a.src == "labels" else from_patram(a.recordings, a.name)
    qs = [l.rsplit(" | ", 1) for l in (ROOT / f"data/questions/{'served' if a.later else 'questions'}.txt").read_text(encoding="utf-8").splitlines() if l and l[0] != "#"]
    right, total, bad, invented, wrong_rate = Counter(), Counter(), [], 0, 0
    for q, want in qs:
        ok, got, status = judge(book, q, want.strip())
        k = want.split()[0]
        total[k] += 1
        right[k] += ok
        invented += k == "nf" and status in ("below", "meets", "ended", "rate")
        wrong_rate += not ok and k != "nf" and status in ("below", "meets", "ended", "rate")
        if not ok:
            bad.append(dict(question=q, expected=want.strip(), got=got))
    names = dict(below="paid less than the order", meets="paid enough", ended="paid enough on an order that has ended", rate="asks for the rate", choose="must ask which rate", need="must ask for what is missing", nf="not covered")
    for k in total:
        print(f"{names[k]:30} {right[k]:3} of {total[k]:3}")
    print(f"\nAll {len(qs)} questions: {sum(right.values())} right. Rates invented for places not covered: {invented}. Wrong rates shown: {wrong_rate}.")
    for b in bad:
        print("  ", b["question"], "| expected", b["expected"], "| got", b["got"])
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / f"results/questions_{'later' if a.later else a.src}.json").write_text(json.dumps(dict(source=a.src, right=dict(right), total=dict(total), invented=invented, wrong_rate=wrong_rate, wrong=bad), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
