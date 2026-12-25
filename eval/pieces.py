"""Does cutting a page into three enlarged strips help on the pages Patram read worst, the Marathi and Kannada orders?

  python eval/pieces.py                           replay
  python eval/pieces.py --live [--reader docling] read the strips now
  python eval/pieces.py --set fifth               the same cut, on pages from states and kinds of order not seen when it was chosen

Each strip has the page's full width at 3,000 pixels and overlaps the next one. A labelled figure counts as read when it
stands anywhere in the text of the page, or of its strips. Decided before any strip was read: one way of cutting, no others.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from orders import FIELDS, READ  # noqa: E402
from rival import VERSION, Docling  # noqa: E402
from ways import figures  # noqa: E402

from dihadi import pages  # noqa: E402
from dihadi.patram import NotRecorded, Reader, made  # noqa: E402

WIDE, STRIPS, OVERLAP = 3000, 3, 0.08


def strips(order: str, page: int, live: bool) -> list[bytes]:
    names = [f"{order}:{page}:strip {i + 1} of {STRIPS}" for i in range(STRIPS)]
    if not live:
        return [made(b"-", n) for n in names]
    import pymupdf

    with pymupdf.open(pages.ORDERS / f"{order}.pdf") as d:
        pg, turn, out = d[page - 1], pages.SIDEWAYS.get((order, page), 0), []
        z = WIDE / (pg.rect.height if turn else pg.rect.width)
        m = pymupdf.Matrix(z, z).prerotate(turn)
        whole = pg.rect * m
        for i, n in enumerate(names):
            h = whole.height / STRIPS
            part = pymupdf.Rect(whole.x0, whole.y0 + h * (i - OVERLAP), whole.x1, whole.y0 + h * (i + 1 + OVERLAP)) & whole
            out.append(made(pg.get_pixmap(matrix=m, clip=part * ~m, colorspace=pymupdf.csRGB, alpha=False).tobytes("jpg", jpg_quality=92), n))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--reader", choices=["patram", "docling"], default="patram")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    ap.add_argument("--set", choices=["fourth", "fifth"], default="fourth")
    a = ap.parse_args()
    todo = [(o, p) for o in json.loads((ROOT / "data/orders/unseen.json").read_text(encoding="utf-8")) if o["set"] == a.set for p in o["pages"]]
    facts = json.loads((ROOT / "data/labels/unseen.json").read_text(encoding="utf-8"))
    docling = {k: Reader(a.recordings, model=f"docling-{n}", revision=VERSION) for k, n in (("devanagari", "hindi"), ("ka", "kannada"))}
    docling[""] = Reader(a.recordings, model="docling", revision=VERSION)
    readers = {"Patram 1.5": lambda o, r=Reader(a.recordings): r, "Docling": lambda o: docling[o.get("script", "")]}
    if a.live and a.reader == "patram":
        from dihadi.live import connect

        r = readers["Patram 1.5"](None)
        r.backend = connect()
        r.ask_many([(READ, s) for o, p in todo for s in strips(o["id"], p, True)], 6000, "strips")
    elif a.live:
        for k, r in docling.items():
            r.backend = Docling(k)
            r.ask_many([(READ, s) for o, p in todo if o.get("script", "") == k for s in strips(o["id"], p, True)], 6000, "strips")
    out = {}
    print(f"Labelled figures read on the {'Marathi and Kannada pages' if a.set == 'fourth' else 'new states and kinds of order'}\n\n{'':12}{'page':28}{'figures':>8}{'whole page':>12}{'three strips':>14}")
    for name, of in readers.items():
        try:
            for o, p in todo:
                want = [f[k] for f in facts if f["doc"] == o["id"] and f["page"] == p for k in FIELDS if f[k] is not None]
                whole = figures(of(o).ask(READ, pages.picture(o["id"], p, ROOT / "data/pages", replay=True), 6000))
                cut = set().union(*(figures(t) for t in of(o).ask_many([(READ, s) for s in strips(o["id"], p, False)], 6000)))
                n = out.setdefault(name, {})[f"{o['id']} p{p}"] = dict(figures=len(want), whole=sum(v in whole for v in want), strips=sum(v in cut for v in want))
                print(f"{name:12}{o['id'] + ' p' + str(p):28}{n['figures']:8}{n['whole']:12}{n['strips']:14}")
        except NotRecorded as e:
            print(f"{name:12}not read yet: {str(e).split(' answers')[0]} strips missing")
    (ROOT / "results" / ("pieces.json" if a.set == "fourth" else "pieces_fifth.json")).write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
