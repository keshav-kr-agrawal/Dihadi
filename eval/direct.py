"""The same worker questions, asked straight to Patram, against Dihadi.

  python eval/direct.py            replay     python eval/direct.py --live     ask the model now

Patram is given an easier task than Dihadi: it is handed the right page, and today's date where it matters
is already settled by the choice of page. Dihadi has to find the order, the page and the row itself.
For places no order covers, Patram is handed the Delhi page, and the right reply is that it does not know.
Given that way out it takes it far too often, so it is also asked without it. Both are shown.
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
from dihadi.patram import NotRecorded, Reader  # noqa: E402

ASK = """{q}

Answer from this government order only. First line: the printed rate that applies to this worker, as a number. Second line: how many rupees less than that rate the worker is paid, or 0. If the order does not cover this worker's place, answer: I don't know."""
# Dihadi used to ask which zone these two meant, so they were not in this test when Patram was asked, and are left out still.
LATER = {"कोलकाता में हेल्पर को 380 रोज़ मिलते हैं", "howrah me skilled worker 470 roz"}
FIRM = ASK.split(" If the order does not")[0]  # the same request without the way out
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
    qs = [(q, w.split()) for q, w in qs if w.split()[0] in KINDS and q not in LATER]
    pages = [picture(*(("delhi_2025-04", 1) if w[0] == "nf" else (w[1], page_of(w[1], float(w[2]), facts)))) for q, w in qs]
    replies = rd.ask_many([(ASK.format(q=q), im) for (q, _), im in zip(qs, pages)], 200, "direct")
    try:
        firm = rd.ask_many([(FIRM.format(q=q), im) for (q, _), im in zip(qs, pages)], 200, "direct firm")
    except NotRecorded:
        firm = None
        print("Without the way out: not read yet")
    book = from_patram(a.recordings, a.name)
    rows = [dict(q=q, want=" ".join(w), patram=r, patram_ok=right(r, w), dihadi_ok=judge(book, q, " ".join(w))[0]) for (q, w), r in zip(qs, replies)]
    if firm:
        for row, (_, w), r in zip(rows, qs, firm):
            row.update(firm=r, firm_ok=right(r, w))
    print(f"{len(rows)} worker questions. Patram is given the right page; Dihadi has to find it.\n{'':28}{'Patram, may decline':>21}{'Patram, must answer':>21}{'Dihadi':>10}")
    for k, name in [*KINDS.items(), ("", "all")]:
        x = [r for r in rows if r["want"].startswith(k)]
        print(f"{name:28}{sum(r['patram_ok'] for r in x):14} of {len(x):3}{sum(r['firm_ok'] for r in x) if firm else '-':>21}{sum(r['dihadi_ok'] for r in x):10}")
    first = lambda t: (re.findall(r"\d[\d,]*(?:\.\d+)?", t) or [""])[0].replace(",", "")  # noqa: E731
    covered = [r for r in rows if not r["want"].startswith("nf")]
    for k, name in (("patram", "may decline"), ("firm", "must answer")):
        if k in covered[0]:
            ok = sum(first(r[k]) != "" and float(first(r[k])) == float(r["want"].split()[2]) for r in covered)
            print(f"The right rate, whatever it made of the shortfall, {name}: {ok} of {len(covered)}. No figure given: {sum(not first(r[k]) for r in covered)}.")
    (ROOT / f"results/direct{'_' + a.name if a.name else ''}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
