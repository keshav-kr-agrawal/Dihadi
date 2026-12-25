"""Writes web/data.js: every rate that was read, its checks, and where its cell is on the page.

  python web/build.py                   from Patram's recordings (what the site uses)
  python web/build.py --from labels     from the hand-made labels, for testing the browser code only
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from dihadi import answer, ask, checks  # noqa: E402
from dihadi.__main__ import corners  # noqa: E402
from dihadi.locate import ruled_tables  # noqa: E402
from dihadi.pages import orders, picture  # noqa: E402


def equation(c, r) -> dict:
    rs = answer.rs
    if c.name == "step":
        t = r.month if r.base_period == "month" else r.day
        return dict(ok=c.ok, eq=f"{rs(r.base)} + {rs(r.da)} = {rs(r.base + r.da)}", printed=None if c.ok else rs(t))
    if c.name == "day":
        d = next(d for d in (26, 30) if f"over {d} days" in c.says)
        return dict(ok=c.ok, eq=f"{rs(r.month)} ÷ {d} = {rs(round(r.month / d, 2))}", printed=rs(r.day))
    if c.name == "gap":
        return dict(ok=False, gap=list(c.cells))
    return dict(ok=c.ok, link="before" if c.name == "chain" else "after", rate=rs(r.base if c.name == "chain" else (r.month if "month" in c.cells else r.day)))


def box(image: np.ndarray, page, ref, traced) -> list | None:
    q = corners(image, page, vars(ref), traced)
    h, w = image.shape[:2]
    return [[round(x / w, 4), round(y / h, 4)] for x, y in q] if q is not None else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", default="patram")
    ap.add_argument("--name", default=None, help="which recording file")
    ap.add_argument("--out", default=str(ROOT / "web/data.js"))
    a = ap.parse_args()
    from questions import from_labels, from_patram

    pages: dict = {}
    book = from_labels() if a.src == "labels" else from_patram(str(ROOT / "recordings"), a.name, pages)
    meta = {o["id"]: o for o in orders()}
    out, used, cache = [], {}, {}
    for o, p, r in book.rows:
        if not (r.day or r.month):
            continue
        found = book.verify(o, p, r)
        others = [x for y, _, x in book.rows if y.state == o.state and y.id != o.id]
        row = dict(o=o.id, p=p, c=r.category, l=r.label, e=r.effective, d=r.day, m=r.month, n=r.days, s=r.scope, z=r.zone,
                   k=[equation(c, r) for c in found], right=checks.settles(r, found, others), mp=r.base_period)
        if a.src != "labels":
            if (o.id, p) not in cache:
                im = cv2.imdecode(np.frombuffer(picture(o.id, p), np.uint8), 1)
                cache[o.id, p] = im, pages[o.id, p], ruled_tables(im)
            im, pg, traced = cache[o.id, p]
            row["b"] = {k: b for k in ("day", "month") if k in r.refs and (b := box(im, pg, r.refs[k], traced))}
            row["ref"] = {k: r.refs[k].text for k in ("day", "month") if k in r.refs}
        out.append(row)
        m = meta[o.id]
        used.setdefault(o.id, dict(state=o.state, title=m["title"], signed=m["signed"], url=m["source"], pages={}))
        if a.src != "labels":
            h, w = cache[o.id, p][0].shape[:2]
            used[o.id]["pages"][p] = [w, h]
            light = ROOT / f"web/pages/{o.id}_p{p}.webp"  # about 100 KB, a seventh of the scan, for a slow connection
            if not light.exists():
                light.parent.mkdir(exist_ok=True)
                small = cv2.resize(cache[o.id, p][0], (1200, round(h * 1200 / w)), interpolation=cv2.INTER_AREA)
                cv2.imwrite(str(light), small, [cv2.IMWRITE_WEBP_QUALITY, 55])
    data = dict(rows=out, orders=used, states=ask.STATES, classes=ask.CLASSES, jobs=ask.JOBS, months=ask.MONTHS, central=[ask.CENTRAL, ask.MAYBE_CENTRAL, ask.AREA_A], work=ask.WORK,
                hiState=answer.HI_STATE, hiClass=answer.HI_CLASS, hiMonth=answer.HI_MONTH)
    pathlib.Path(a.out).write_text("const DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\nif (typeof module !== 'undefined') module.exports = DATA;\n", encoding="utf-8")
    marked = sum(1 for r in out if r.get("b"))
    print(len(out), "rates from", len(used), "orders,", marked, "with their cell marked")


if __name__ == "__main__":
    main()
