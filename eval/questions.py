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
from dihadi.pages import orders, picture  # noqa: E402
from dihadi.rates import Rate, read_rates  # noqa: E402
from dihadi.table import parse_tables  # noqa: E402

TODAY = dt.date(2026, 12, 24)


def from_labels() -> Book:
    book = {o["id"]: Order(o["id"], o["state"], o["title"], o["signed"], o["source"]) for o in orders()}
    for f in json.loads((ROOT / "data/labels/facts.json").read_text()):
        keep = {k: f[k] for k in ("category", "label", "effective", "day", "month", "base", "base_date", "da", "base_period", "scope", "zone")}
        book[f["doc"]].rates.append((f["page"], Rate(**keep)))
    return Book(list(book.values()))


def from_patram(folder: str, name: str | None = None, texts: dict | None = None) -> Book:
    """Pages that Patram has not read yet are left out, and said so."""
    from dihadi.patram import NotRecorded, Reader
    from orders import READ

    reader, out, missing = Reader(folder, None, name=name), [], []
    for o in orders():
        x = Order(o["id"], o["state"], o["title"], o["signed"], o["source"])
        for p in o["pages"]:
            try:
                text = reader.ask(READ, picture(o["id"], p), 6000, "order")
            except NotRecorded:
                missing.append(f"{o['id']} p{p}")
                continue
            if texts is not None:
                texts[o["id"], p] = text
            x.rates += [(p, r) for r in read_rates(parse_tables(text), text)]
        out.append(x)
    if missing:
        print(f"Not read yet: {len(missing)} pages, for example {missing[0]}", file=sys.stderr)
    return Book(out)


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
    a = ap.parse_args()
    book = from_labels() if a.src == "labels" else from_patram(a.recordings, a.name)
    qs = [l.rsplit(" | ", 1) for l in (ROOT / "data/questions/questions.txt").read_text(encoding="utf-8").splitlines() if l and l[0] != "#"]
    right, total, bad, invented, wrong_rate = Counter(), Counter(), [], 0, 0
    for q, want in qs:
        ok, got, status = judge(book, q, want.strip())
        k = want.split()[0]
        total[k] += 1
        right[k] += ok
        invented += k == "nf" and status in ("below", "meets", "rate")
        wrong_rate += not ok and k != "nf" and status in ("below", "meets", "rate")
        if not ok:
            bad.append(dict(question=q, expected=want.strip(), got=got))
    names = dict(below="paid less than the order", meets="paid enough", rate="asks for the rate", choose="must ask which rate", need="must ask for what is missing", nf="not covered")
    for k in total:
        print(f"{names[k]:30} {right[k]:3} of {total[k]:3}")
    print(f"\nAll {len(qs)} questions: {sum(right.values())} right. Rates invented for places not covered: {invented}. Wrong rates shown: {wrong_rate}.")
    for b in bad:
        print("  ", b["question"], "| expected", b["expected"], "| got", b["got"])
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / f"results/questions_{a.src}.json").write_text(json.dumps(dict(source=a.src, right=dict(right), total=dict(total), invented=invented, wrong_rate=wrong_rate, wrong=bad), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
