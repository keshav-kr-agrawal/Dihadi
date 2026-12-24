"""Change one printed digit on a real scan, have Patram read the page, and see whether Dihadi notices.

  python eval/altered_pages.py            replay     python eval/altered_pages.py --live     read the pages now

The pages are made by data/altered/build.py. An alteration is caught when Dihadi refuses to give that
row's rate as sound. The untouched pages go through the same checks, to count false alarms.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from orders import READ  # noqa: E402
from rival import VERSION  # noqa: E402

from dihadi import checks  # noqa: E402
from dihadi.pages import orders, picture  # noqa: E402
from dihadi.patram import NotRecorded, Reader  # noqa: E402
from dihadi.rates import read_rates  # noqa: E402
from dihadi.table import parse_tables  # noqa: E402

FIELDS = ("base", "da", "month", "day")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--name", help="recording file, when it is not the published model at full precision")
    ap.add_argument("--reader", choices=["patram", "docling"], default="patram")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    a = ap.parse_args()
    backend = None
    if a.live:
        from dihadi.live import connect

        backend = connect()
    who = dict(model="docling", revision=VERSION) if a.reader == "docling" else dict(name=a.name)
    rd, folder = Reader(a.recordings, backend, **who), ROOT / "data/altered"
    read = lambda image: (lambda t: read_rates(parse_tables(t), t))(rd.ask(READ, image, 6000, "altered"))  # noqa: E731
    made = sorted(json.loads((folder / "altered.json").read_text()), key=lambda m: (m["file"][-5], m["file"]))
    if a.live:  # several at once, where the server allows it
        rd.ask_many([(READ, (folder / m["file"]).read_bytes()) for m in made], 6000, "altered")
    clean = {}
    for o in orders():
        if o["id"].startswith("delhi"):
            for p in o["pages"]:
                try:
                    clean[o["id"], p] = read(picture(o["id"], p))
                except NotRecorded:
                    pass
    truth = {(f["doc"], f["page"], f["category"], f["effective"]): f for f in json.loads((ROOT / "data/labels/facts.json").read_text())}

    def sound(r, page, doc):
        own = checks.on_the_page(r, days := checks.month_days(page), checks.rounds_exactly(page, days), page)
        others = [x for (d, _), rs in clean.items() if d != doc for x in rs]
        return all(c.ok for c in own), all(c.ok for c in checks.verify(r, page, others, others))

    out, rows, waiting = Counter(), [], 0
    for m in made:
        try:
            page = read((folder / m["file"]).read_bytes())
        except NotRecorded:
            waiting += 1
            continue
        r = next((r for r in page if r.category == m["category"] and r.effective == m["effective"]), None)
        got = getattr(r, m["field"]) if r else None
        as_read = "row not read" if r is None else "read as altered" if got == m["altered"] else "read as it was before" if got == m["printed"] else "misread"
        own, linked = sound(r, page, m["doc"]) if r else (False, False)
        out["pages"] += 1
        out[as_read] += 1
        out["caught by the page's own sums"] += not own
        out["caught with the other orders too"] += not linked
        rows.append(dict(m, got=got, reading=as_read, caught=not linked))
    alarms = checked = unread = noticed = 0
    for (doc, p), page in clean.items():
        for r in page:
            f = truth.get((doc, p, r.category, r.effective))
            if not f or None in (f["base"], f["da"], f["month"]) or f["base"] + f["da"] != f["month"]:
                continue
            good, right = sound(r, page, doc)[1], all(getattr(r, k) == f[k] for k in FIELDS)
            checked, unread = checked + right, unread + (not right)
            alarms, noticed = alarms + (right and not good), noticed + (not right and not good)
    n = out["pages"]
    print(f"{a.reader.title()}, altered scans: one digit changed on each of {n} Delhi pages" + (f" ({waiting} more not read yet)" if waiting else ""))
    for k in ("read as altered", "read as it was before", "misread", "row not read", "caught by the page's own sums", "caught with the other orders too"):
        print(f"  {k:36} {out[k]:4} of {n}")
    print(f"Untouched pages: {alarms} false alarms on {checked} rows read correctly; {noticed} of {unread} misread rows caught")
    for r in rows:
        if not r["caught"]:
            print("  got through:", r["file"], r["field"], r["printed"], "->", r["altered"], "read", r["got"])
    if n:
        (ROOT / f"results/altered_pages{'_docling' if a.reader == 'docling' else '_' + a.name if a.name else ''}.json").write_text(json.dumps(dict(out, false_alarms=alarms, untouched_rows=checked, misread_rows=unread, misread_caught=noticed, rows=rows), indent=1))


if __name__ == "__main__":
    main()
