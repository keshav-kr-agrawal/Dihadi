"""TableVQA-Bench again, to compare the readers: the same questions answered from Patram's reading and from Docling's.

  python eval/readers.py --n 100            replay
  python eval/readers.py --n 100 --live     ask Patram for what is not recorded (Docling's readings must be there)
  python eval/readers.py --n 100 --docling  read the tables with Docling (pip install docling, in its own environment)

Patram gives every answer, with the benchmark's own prompt and scorer. Only the text it answers from differs.
None of our table code is used, so neither reader is favoured by it. The answering model is Patram itself,
which may suit Patram's way of writing tables; both readers write them as HTML.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from rival import VERSION, Docling  # noqa: E402
from tablevqa import READ, ask_text, interval, questions, score  # noqa: E402

from dihadi.patram import Reader  # noqa: E402

SETS = ["vwtq", "vwtq_syn", "vtabfact", "fintabnetqa"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--docling", action="store_true")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    ap.add_argument("--tables", default=str(ROOT / "data/tables"), help="where Docling's readings are kept")
    ap.add_argument("--cache", default=str(ROOT / "data/benchmarks"))
    a = ap.parse_args()
    xs = questions(pathlib.Path(a.cache))[:a.n]
    tables = Reader(a.tables, Docling() if a.docling else None, model="docling", revision=VERSION)
    if a.docling:
        for i, x in enumerate(xs, 1):
            tables.ask(READ, x["image"], 4096, "table")
            if i % 20 == 0:
                print(f"{i} of {len(xs)}", flush=True)
        return
    backend = None
    if a.live:
        from dihadi.live import connect

        backend = connect()
        backend.batch = min(backend.batch, 4)
    rd = Reader(a.recordings, backend)
    read = {"Docling": tables.ask_many([(READ, x["image"]) for x in xs], 4096, "table"), "Patram": rd.ask_many([(READ, x["image"]) for x in xs], 4096, "read")}
    marks = {"Patram from the picture, no reading step": score(xs, rd.ask_many([(ask_text(x, "an image"), x["image"]) for x in xs], 128, "alone"))}
    for name, html in read.items():
        marks[f"From {name}'s reading"] = score(xs, rd.ask_many([(ask_text(x, "a Table", h), None) for x, h in zip(xs, html)], 128, "text" if name == "Patram" else "text docling"))
    print(f"\nTableVQA-Bench, the first {len(xs)} questions of 1,500, official scorer\n{'':44}{'all':>7}" + "".join(f"{s:>13}" for s in SETS))
    for k, m in marks.items():
        by = [[v for v, x in zip(m, xs) if x["set"] == s] for s in SETS]
        print(f"{k:44}{100 * sum(m) / len(m):7.1f}" + "".join(f"{100 * sum(b) / len(b):13.1f}" if b else f"{'-':>13}" for b in by))
    d, p = marks["From Docling's reading"], marks["From Patram's reading"]
    lo, hi = interval(d, p)
    print(f"\nPatram's reading against Docling's: {100 * (sum(p) - sum(d)) / len(xs):+.1f} points (95% interval {lo:+.1f} to {hi:+.1f})")
    (ROOT / f"results/readers_{len(xs)}.json").write_text(json.dumps(dict(n=len(xs), right={k: sum(m) for k, m in marks.items()}, gain=100 * (sum(p) - sum(d)) / len(xs), interval=[lo, hi]), indent=1))


if __name__ == "__main__":
    main()
