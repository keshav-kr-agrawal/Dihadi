"""Can Patram place the figures itself? It is asked to rewrite each page as one plain list of rates.

  python eval/flat.py            replay     python eval/flat.py --live     ask the model now

There is one prompt, written before any answer was seen and not changed after. The answers are scored the same
way as Dihadi's own rules: a figure counts only with the right worker, area, kind of work and start date.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from unseen import FIELDS, SETS, compare  # noqa: E402

from dihadi import pages  # noqa: E402
from dihadi.hindi import english  # noqa: E402
from dihadi.patram import NotRecorded, Reader  # noqa: E402
from dihadi.rates import Rate, _zone, category, dates  # noqa: E402
from dihadi.table import number, parse_tables  # noqa: E402

COLUMNS = ["Worker class", "Area or zone", "Kind of work", "Start date", "Starting rate", "Dearness allowance", "Total per month", "Total per day"]
ASK = ("List every minimum wage rate printed on this page as one HTML table with exactly these columns: " + ", ".join(COLUMNS) + ". "
       "Write one row for each worker class, area and start date. Copy the figures exactly as printed. "
       "Write dates as DD.MM.YYYY. Leave a cell empty if the page does not print it. If the page prints no rates, answer: none.")


def rates(reply: str) -> list[Rate]:
    out = []
    for t in parse_tables(reply):
        for row in t.grid:
            c = [x.text for x in row] + [""] * 8
            cat = category(c[0])
            if not cat or not any(re.search(r"\d", x) for x in c[4:8]):
                continue
            d = dates(english(c[3]))
            where = re.fullmatch(r"\W*(i{1,3}|iv|[a-d])\W*", c[1], re.I)
            out.append(Rate(cat, c[0], str(d[0]) if d else None, number(c[7]), number(c[6]), number(c[4]), da=number(c[5]), scope=c[2],
                            zone=_zone(english(c[1])) or (f"Area {where[1].upper()}" if where else c[1])))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    ap.add_argument("--show", type=int, default=0)
    a = ap.parse_args()
    backend = None
    if a.live:
        from dihadi.live import connect

        backend = connect()
    rd = Reader(a.recordings, backend)
    orders = json.loads((ROOT / "data/orders/unseen.json").read_text())
    facts = json.loads((ROOT / "data/labels/unseen.json").read_text(encoding="utf-8"))
    see = lambda o, p: pages.picture(o["id"], p, ROOT / "data/pages", replay=not a.live)  # noqa: E731
    if a.live:
        rd.ask_many([(ASK, see(o, p)) for o in orders for p in o["pages"]], 6000, "flat")
    rd.backend, out = None, {}
    for s, title in SETS.items():
        R = T = X = waiting = 0
        lines, bad = [], []
        for o in [o for o in orders if o["set"] == s]:
            r = t = x = 0
            for p in o["pages"]:
                try:
                    got = rates(rd.ask(ASK, pages.picture(o["id"], p, ROOT / "data/pages", replay=True), 6000))
                except NotRecorded:
                    waiting += 1
                    continue
                a1, b1, c1, w = compare([f for f in facts if f["doc"] == o["id"] and f["page"] == p], got)
                r, t, x, bad = r + a1, t + b1, x + c1, bad + w
            lines.append(f"  {o['id']:26}{r:5} of {t:4}" + (f"   {x} rows not labelled" if x else ""))
            R, T, X = R + r, T + t, X + x
        if waiting:
            print(f"{title}: {waiting} pages not read yet")
        if T:
            print(f"\n{title}, listed by Patram itself: {T} labelled figures\n  In the right row, column and date     {100 * R / T:.1f}%")
            print("\n".join(lines))
            for w in bad[:a.show]:
                print("     ", *w)
            out[s] = dict(figures=T, in_its_row=R, extra=X, wrong=bad)
    if out:
        (ROOT / "results/flat.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
