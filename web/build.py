"""Writes web/data.js: every rate that was read, its checks, and where its cell is on the page.

  python web/build.py                   from Patram's recordings (what the site uses)
  python web/build.py --from labels     from the hand-made labels, for testing the browser code only
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from dihadi import answer, ask, checks, languages  # noqa: E402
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


def traced_page(k):
    im = cv2.imdecode(np.frombuffer(picture(*k), np.uint8), 1)
    return k, im, ruled_tables(im)


def names() -> dict:
    """What each language calls the states, grades, months and jobs."""
    out = dict(hi=dict(state={**answer.HI_STATE}, grade=answer.HI_CLASS, month=answer.HI_MONTH, job="मज़दूर|हेल्पर|बेलदार|सफ़ाई कर्मी|चौकीदार|माली|चपरासी|सहायक मिस्त्री|सेल्समैन|राजमिस्त्री|बिजली मिस्त्री|प्लंबर|बढ़ई|पेंटर|वेल्डर|ड्राइवर"),
               en=dict(state={s: s for s in languages.STATES} | {"Central": "Central government"}, grade={g: g for g in languages.GRADES},
                       month="January February March April May June July August September October November December".split(), job="|".join(j for _, js in languages.JOBS for j in js)))
    for k, n in languages.NAMES.items():
        out[k] = dict(state=dict(zip(languages.STATES, n["states"].split("|"))) | {"Central": n["central"]}, grade=dict(zip(languages.GRADES, n["grades"].split("|"))), month=n["months"].split("|"), job=n["jobs"])
    for n in out.values():
        jobs = iter(n["job"].split("|"))
        n["job"] = {g: [next(jobs) for _ in js] for g, js in languages.JOBS}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", default="patram")
    ap.add_argument("--out", default=str(ROOT / "web/data.js"))
    ap.add_argument("--words", action="store_true", help="only refresh the words, and keep the rates already there")
    a = ap.parse_args()
    if a.words:
        old = json.loads(pathlib.Path(a.out).read_text(encoding="utf-8").split("const DATA = ", 1)[1].split(";\nif (typeof", 1)[0])
        return write(a.out, old["rows"], old["orders"])
    from questions import from_labels, with_later

    pages: dict = {}
    book = from_labels() if a.src == "labels" else with_later(str(ROOT / "recordings"), pages)
    first = {o["id"] for o in orders()}
    if a.src != "labels":
        with ProcessPoolExecutor() as pool:
            cache = {k: (im, pages[k], traced) for k, im, traced in pool.map(traced_page, sorted({(o.id, p) for o, p, r in book.rows if r.day or r.month}))}
    out, used = [], {}
    for o, p, r in book.rows:
        if not (r.day or r.month):
            continue
        found = book.verify(o, p, r)
        others = [x for y, _, x in book.rows if y.state == o.state and y.id != o.id]
        row = dict(o=o.id, p=p, c=r.category, l=r.label, e=r.effective, d=r.day, m=r.month, n=r.days, s=r.scope, z=r.zone,
                   k=[equation(c, r) for c in found if "same basic wage" not in c.says], right=checks.settles(r, found, others), mp=r.base_period)
        if a.src != "labels":
            im, pg, traced = cache[o.id, p]
            row["b"] = {k: b for k in ("day", "month") if k in r.refs and (b := box(im, pg, r.refs[k], traced))}
            row["ref"] = {k: r.refs[k].text for k in ("day", "month") if k in r.refs}
        out.append(row)
        used.setdefault(o.id, dict(state=o.state, title=o.title, signed=o.signed, pages={}, **(dict(url=o.url) if o.id in first else dict(later=1, url=f"../data/orders/{o.id}.pdf", hi=o.names, nofarm=o.no_farm))))
        if a.src != "labels":
            h, w = cache[o.id, p][0].shape[:2]
            used[o.id]["pages"][p] = [w, h]
            light = ROOT / f"web/pages/{o.id}_p{p}.webp"  # about 100 KB, a seventh of the scan, for a slow connection
            if not light.exists():
                light.parent.mkdir(exist_ok=True)
                small = cv2.resize(cache[o.id, p][0], (1200, round(h * 1200 / w)), interpolation=cv2.INTER_AREA)
                cv2.imwrite(str(light), small, [cv2.IMWRITE_WEBP_QUALITY, 55])
    write(a.out, out, used)
    marked = sum(1 for r in out if r.get("b"))
    print(len(out), "rates from", len(used), "orders,", marked, "with their cell marked")


def write(path, out, used):
    data = dict(rows=out, orders=used, states=ask.STATES, classes=ask.CLASSES, jobs=ask.JOBS, months=ask.MONTHS, pay=[ask._MONTHLY, ask._DAILY, ask._MONEY, ask._IN_MONTH], central=[ask.CENTRAL, ask.MAYBE_CENTRAL, ask.AREA_A, ask.STATE_OWN], work=ask.WORK, trades=ask.TRADES,
                names=names(), count=dict(keep=ask.KEEP, drop=ask.DROP, mine=ask.MINE, less=[ask.BACK, ask.CUTS, ask.OUT_OF], shared=[ask.SHARED, ask.EACH], nrega=ask.NREGA, owed=ask.OWED, near=[ask.NEAR, ask.NEAR_BEFORE], time=ask.TIME, day24=ask.DAY_24, samehour=ask.SAME_HOUR, clockwords=ask.CLOCK_WORDS, onpaper=ask.ON_PAPER, parts=ask.DAY_PARTS, school=ask.SCHOOL, unsure=ask.UNSURE, yearwords=ask.YEAR_WORDS, countwords=ask.COUNT_WORDS, lastmonth=ask.LAST_MONTH, helps=[ask.WITH, ask.WITH_BEFORE], notplace=[ask._NOT_PLACE, ask.PLACE_NOT, ask.PLACE_NOT_BEFORE], other=ask.OTHER, weak=ask._WEAK, days=ask._N_DAYS, hours=ask._N_HOURS, words=ask._WORDS, hundred=ask._HUNDRED, thousand=ask._THOUSAND, after=ask._AFTER, numbers=ask.NUMBERS, half=ask._HALF, whole=ask._WHOLE, now=ask._NOW, wages=ask.WAGES, since=ask._SINCE, began=ask.BEGAN, from_=ask.SINCE, yearsago=ask.YEARS_AGO, lastyear=ask.LAST_YEAR, over=ask.OVER, still=ask.STILL, denied=[ask.NOT_AFTER, ask.NOT_BEFORE], labour=ask.LABOUR_AT, cut=[ask.CUT_AFTER, ask.CUT_BEFORE, ask.SURE_CUT], partday=ask.PART_DAY, morehours=ask.MORE_HOURS, worked=ask.DAYS_WORKED),
                places={k: v if k != "towns" else {s: {z: ask._nfc(w) for z, w in x.items()} for s, x in v.items()} for k, v in answer.PLACES.items() if k != "about"},
                where=[ask.HOME_AFTER, ask.HOME_BEFORE, ask.WORK_AFTER, ask.WORK_BEFORE])
    pathlib.Path(path).write_text("const DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\nif (typeof module !== 'undefined') module.exports = DATA;\n", encoding="utf-8")


if __name__ == "__main__":
    main()
