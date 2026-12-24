"""The same worker questions, asked straight to Patram, against Dihadi.

  python eval/direct.py            replay     python eval/direct.py --live     ask the model now

Patram is given an easier task than Dihadi: it is handed the right page, and today's date where it matters
is already settled by the choice of page. Dihadi has to find the order, the page and the row itself.
For places no order covers, Patram is handed the Delhi page, and the right reply is that it does not know.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from questions import from_patram, judge  # noqa: E402

from dihadi.pages import picture  # noqa: E402
from dihadi.patram import Reader  # noqa: E402

ASK = """{q}

Answer from this government order only. First line: the printed rate that applies to this worker, as a number. Second line: how many rupees less than that rate the worker is paid, or 0. If the order does not cover this worker's place, answer: I don't know."""
KINDS = {"below": "paid less than the order", "meets": "paid enough", "rate": "asks for the rate", "nf": "place not covered"}


def page_of(order: str, rate: float, facts: list[dict]) -> int:
    return next(f["page"] for f in facts if f["doc"] == order and rate in (f["day"], f["month"]))


def right(reply: str, want: list[str]) -> bool:
    if want[0] == "nf":
        return bool(re.search(r"don.?t know|do not know|not cover|not mention|cannot|नहीं पता", reply, re.I))
    got = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", reply) if x.strip(",")]
    ok = bool(got) and got[0] == float(want[2])
    if want[0] == "below":
        return ok and len(got) > 1 and abs(got[1] - float(want[3])) < 0.011
    return ok and (want[0] == "rate" or len(got) < 2 or got[1] == 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--name", help="recording file, when it is not the published model at full precision")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    a = ap.parse_args()
    backend = None
    if a.live:
        from dihadi.live import connect

        backend = connect()
    rd = Reader(a.recordings, backend, name=a.name)
    facts = json.loads((ROOT / "data/labels/facts.json").read_text())
    qs = [ln.rsplit(" | ", 1) for ln in (ROOT / "data/questions/questions.txt").read_text(encoding="utf-8").splitlines() if ln and ln[0] != "#"]
    qs = [(q, w.split()) for q, w in qs if w.split()[0] in KINDS]
    calls = [(ASK.format(q=q), picture(*(("delhi_2025-04", 1) if w[0] == "nf" else (w[1], page_of(w[1], float(w[2]), facts))))) for q, w in qs]
    replies = rd.ask_many(calls, 200, "direct")
    book = from_patram(a.recordings, a.name)
    rows = [dict(q=q, want=" ".join(w), patram=r, patram_ok=right(r, w), dihadi_ok=judge(book, q, " ".join(w))[0]) for (q, w), r in zip(qs, replies)]
    print(f"{len(rows)} worker questions\n{'':28}{'Patram, given the page':>24}{'Dihadi':>10}")
    for k, name in [*KINDS.items(), ("", "all")]:
        x = [r for r in rows if r["want"].startswith(k)]
        print(f"{name:28}{sum(r['patram_ok'] for r in x):17} of {len(x):3}{sum(r['dihadi_ok'] for r in x):10}")
    (ROOT / f"results/direct{'_' + a.name if a.name else ''}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
