"""Can Patram place the figures itself? It is asked to rewrite each page as one plain list of rates.

  python eval/flat.py            replay     python eval/flat.py --live     ask the model now

There is one prompt, written before any answer was seen and not changed after. The answers get the same two scores
as Dihadi's own rules. The strict one wants the right worker, area, kind of work, start date and column. It is hard on
a list that leaves out a date the page does not print, so the second one, added after the answers were seen, only asks
that the figure stands on a row for the right worker class.

The last line is what Dihadi does with such a list when its own rules find nothing on a page: it keeps only the rows
the page itself agrees with. Those checks were written after these answers were seen, so that score is not blind.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from unseen import FIELDS, READ, SETS, compare, compare_loosely, figures  # noqa: E402

from dihadi import pages  # noqa: E402
from dihadi.hindi import english  # noqa: E402
from dihadi.patram import NotRecorded, Reader  # noqa: E402
from dihadi.rates import Rate, _zone, amount, category, dates  # noqa: E402
from dihadi.second import ASK, listed  # noqa: E402
from dihadi.table import parse_tables  # noqa: E402

def rates(reply: str) -> tuple[list[Rate], list]:
    """The rows as rates, and each row's worker class with every figure on it."""
    out, rows = [], []
    for t in parse_tables(reply):
        for row in t.grid:
            c = [x.text for x in row] + [""] * 8
            cat = category(c[0])
            if not cat or not any(re.search(r"\d", x) for x in c[4:8]):
                continue
            d = dates(english(c[3]))
            where = re.fullmatch(r"\W*(i{1,3}|iv|[a-d])\W*", c[1], re.I)
            rows.append((cat, figures(" ".join(c[4:8]))))
            out.append(Rate(cat, c[0], str(d[0]) if d else None, amount(c[7]), amount(c[6]), amount(c[4]), da=amount(c[5]), scope=c[2],
                            zone=_zone(english(c[1])) or (f"Area {where[1].upper()}" if where else c[1])))
    return out, rows


def same(f: dict, g: Rate) -> bool:
    """The wage shown is a printed total for this class of worker. A daily rate may differ in its paise."""
    return f["category"].split()[0] == g.category.split()[0] and all(
        getattr(g, k) is None or f[k] is None or abs(getattr(g, k) - f[k]) < (1 if k == "day" else 0.01) for k in ("month", "day"))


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
        R = T = X = L = K = G = W = waiting = 0
        lines, bad = [], []
        for o in [o for o in orders if o["set"] == s]:
            r = t = x = 0
            for p in o["pages"]:
                try:
                    image = pages.picture(o["id"], p, ROOT / "data/pages", replay=True)
                    reply, text = rd.ask(ASK, image, 6000), rd.ask(READ, image, 6000)
                    got, rows = rates(reply)
                except NotRecorded:
                    waiting += 1
                    continue
                fs = [f for f in facts if f["doc"] == o["id"] and f["page"] == p]
                a1, b1, c1, w = compare(fs, got)
                L += compare_loosely(fs, rows)
                kept = listed(reply, text, parse_tables(text))
                K += len(kept)
                G += compare_loosely(fs, [(g.category, {getattr(g, k) for k in FIELDS}) for g in kept])
                W += sum(not any(same(f, g) for f in fs) for g in kept)
                r, t, x, bad = r + a1, t + b1, x + c1, bad + w
            lines.append(f"  {o['id']:26}{r:5} of {t:4}" + (f"   {x} rows not labelled" if x else ""))
            R, T, X = R + r, T + t, X + x
        if waiting:
            print(f"{title}: {waiting} pages not read yet")
        if T:
            print(f"\n{title}, listed by Patram itself: {T} labelled figures\n  In the right row, column and date     {100 * R / T:.1f}%\n  On a row for the right worker class   {100 * L / T:.1f}%\n  The same, after checking the page     {100 * G / T:.1f}%   ({K} rows kept, {W} with a wrong wage)")
            print("\n".join(lines))
            for w in bad[:a.show]:
                print("     ", *w)
            out[s] = dict(figures=T, in_its_row=R, right_worker=L, checked_right_worker=G, checked_rows=K, checked_wrong=W, extra=X, wrong=bad)
    if out:
        (ROOT / "results/flat.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
