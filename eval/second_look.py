"""On a layout the code does not know, can a second look by Patram catch a wage given to the wrong worker?

  python eval/second_look.py            replay     python eval/second_look.py --live     ask now

Takes every wage the frozen code gave in the blind tests, right or wrong. Patram is asked, about the figure alone, which
class of worker its row is for, what its column is called, and whether it is a part of the wage or the total. It is not told what our code said. The wage is held back when
Patram names another class, or says the figure is only a part of the wage. Two pictures are tried: the whole page, and,
where the ruled lines allow it, only the heading and the row. This rule was written down before the first answer came in.
"""
from __future__ import annotations

import argparse
import inspect
import json
import pathlib
import random
import subprocess
import sys
import tempfile
from collections import Counter
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).parents[1]
sys.path.append(str(ROOT / "eval"))
from unseen import BLIND, READ, fits, same  # noqa: E402

MARATHI = "maharashtra_2023-07", "maharashtra_2026-07"  # Patram cannot read their digits. Split off after the answers were seen


def given(kind: str, code: str, reader_name: str = "patram") -> None:
    """Runs with the frozen code: prints every wage it gives from one reader's text, with the cell each came from."""
    sys.path.insert(0, code)
    from dihadi import pages
    from dihadi.patram import NotRecorded, Reader
    from dihadi.whole import read_order

    def docling(model):
        from rival import VERSION

        return Reader(ROOT / "recordings", None, model=model, revision=VERSION)
    pages.ORDERS, out = ROOT / "data/orders", []
    of = {"": docling("docling"), "devanagari": docling("docling-hindi"), "ka": docling("docling-kannada")} if reader_name == "docling" else None
    for o in json.loads((ROOT / "data/orders/unseen.json").read_text()):
        if o["set"] != kind:
            continue

        reader = of[o.get("script") or ("devanagari" if kind.startswith("hindi") else "")] if of else Reader(ROOT / "recordings", None)

        def ask(p, prompt=READ, o=o, reader=reader):
            try:
                return reader.ask(prompt, pages.picture(o["id"], p, ROOT / "data/pages", replay=True), 6000)
            except NotRecorded:
                return None
        more = {}
        if not of and "again" in inspect.signature(read_order).parameters:
            from dihadi.second import ASK as LIST

            more["again"] = lambda p: ask(p, LIST)
        for p, page in read_order(o["pages"], ask, pages.length(o["id"]), o["signed"], **more).items():
            for r in page.rates:
                k = "day" if r.day is not None and "day" in r.refs else "month"
                if k in r.refs:
                    out.append(dict(set=kind, order=o["id"], page=p, category=r.category, day=r.day, month=r.month, base=r.base, da=r.da, effective=r.effective, zone=r.zone, scope=r.scope, label=r.label, ref=vars(r.refs[k])))
    print(json.dumps(out))


def strip(image, table: dict, tables, traced):
    """The table's heading and the row of one figure, one above the other. None where the lines cannot be followed."""
    import cv2
    import numpy as np

    from dihadi.__main__ import corners

    q = corners(image, SimpleNamespace(tables=tables), table, traced)
    if q is None:
        return None
    m = traced[1]
    pts = (np.array([m @ np.array([x, y, 1.0]) for x, y in q]))
    y0, y1, mid = pts[:, 1].min(), pts[:, 1].max(), pts[:, 1].mean()
    for rows in traced[0]:
        boxes = [b for r in rows for b in r]
        if boxes and min(b[1] for b in boxes) <= mid <= max(b[1] + b[3] for b in boxes):
            flat = cv2.warpAffine(image, m, (image.shape[1], image.shape[0]), borderValue=(255, 255, 255))
            x0, x1, top = min(b[0] for b in boxes), max(b[0] + b[2] for b in boxes), min(b[1] for b in boxes)
            n = tables[table["table"]].n_header
            low = max((b[1] + b[3] for r in rows[:max(1, n)] for b in r), default=top)
            low = min(low, int(y0))
            parts = [flat[max(0, top - 4):low + 3, max(0, x0 - 4):x1 + 4], flat[int(y0) - 3:int(y1) + 4, max(0, x0 - 4):x1 + 4]]
            return cv2.imencode(".png", np.vstack([p for p in parts if p.size]))[1].tobytes()
    return None


def both_read(rows: list[dict], theirs: list[dict]) -> list[bool]:
    """The rule in dihadi/agree.py: Docling's text gives the same wages to the same class of worker on the same page."""
    cls = lambda r: (r["order"], r["page"], r["category"].split()[0])  # noqa: E731
    have = {(cls(r), v) for r in theirs for v in (r["day"], r["month"]) if v}
    return [all((cls(r), v) in have for v in (r["day"], r["month"]) if v) for r in rows]


def by_order(rows: list[dict], held: list[bool], agreed: list[bool]) -> None:
    """The same count for each order, because wrong wages come in bunches: one misread layout spoils a whole table."""
    n = {}
    for r, h, a in zip(rows, held, agreed):
        c, k = n.setdefault((r["set"], r["order"]), Counter()), "right" if r["right"] else "wrong"
        c[k], c[k, "asked again"], c[k, "Docling"] = c[k] + 1, c[k, "asked again"] + (not h), c[k, "Docling"] + a
    cell = lambda c, k: f"{c[k]:>12}{c[k, 'asked again']:>14}{c[k, 'Docling']:>9}" if c[k] else " " * 34 + "-"  # noqa: E731
    print(f"{'':42}{'wrong wages':>12}{'kept: asked':>14}{'Docling':>9}{'right wages':>12}{'kept: asked':>14}{'Docling':>9}")
    for (kind, order), c in n.items():
        print(f"  {order:27}{kind:13}" + cell(c, "wrong") + cell(c, "right"))
    draw, shares = random.Random(1), {}
    lots = [c for (_, order), c in n.items() if order not in MARATHI]
    for _ in range(4000):
        t = sum((draw.choice(lots) for _ in lots), Counter())
        for name, w, g in (("no check", t["wrong"], t["right"]), *((k, t["wrong", k], t["right", k]) for k in ("asked again", "Docling"))):
            shares.setdefault(name, []).append(100 * w / max(1, w + g))
    print("\nShare of wages wrong, Marathi left out, whole orders drawn again and again (95% intervals): " + ", ".join(f"{k} {sorted(v)[100]:.1f} to {sorted(v)[-101]:.1f}%" for k, v in shares.items()) + "\n")


def how_right(rows: list[dict], facts: list[dict], ways: dict[str, list[bool]], out: dict) -> None:
    """"Right" above means the right amount for the class of worker. An answer also names an area, a kind of work and a start
    date. Here each wage is held to all of them. "Not named" is a gap the answer shows, "named wrongly" is a mistake."""
    from collections import defaultdict

    said = defaultdict(set)
    for r in rows:  # one description with two wages: Dihadi refuses to choose, see Book.answer
        said[r["order"], r["category"], r["effective"], r["zone"], r["scope"], r["label"]].add((r["month"], r["day"]))
    kinds = []
    for r in rows:
        g = SimpleNamespace(**r)
        mine = [f for f in facts if f["doc"] == r["order"] and f["page"] == r["page"] and same(f, g)]
        blank = lambda f: fits({**f, "zone": f["zone"] if g.zone else "", "scope": f["scope"] if g.scope else "", "effective": f["effective"] if g.effective else None}, g)  # noqa: E731
        kinds.append("wrong" if not mine else "all right" if any(fits(f, g) for f in mine) else "not named" if any(blank(f) for f in mine) else "named wrongly")
    two = [len(said[r["order"], r["category"], r["effective"], r["zone"], r["scope"], r["label"]]) > 1 for r in rows]
    print("\nThe same wages, held to the area, the kind of work and the start date as well")
    print(f"  {'':52}{'wages':>6}{'wrong amount':>14}{'area, work or date':>20}{'':>16}{'all right':>11}\n  {'':52}{'':>6}{'or class':>14}{'named wrongly':>20}{'not named':>16}")
    for name, kept in ways.items():
        for tail, ok in (("", kept), (", one wage to a description", [k and not t for k, t in zip(kept, two)])):
            n = Counter(k for k, y in zip(kinds, ok) if y)
            out["held to everything: " + name + tail] = dict(n)
            print(f"  {name + tail:52}{sum(n.values()):6}{n['wrong']:14}{n['named wrongly']:20}{n['not named']:16}{n['all right']:11}")


def simpler(rows: list[dict], agreed: list[bool], out: dict) -> None:
    """Two checks that ask Patram nothing more. Added after a reviewer asked for them, when the results of the second look were known."""
    def adds_up(r):
        return bool(r["base"] and r["da"] and any(abs(r["base"] + r["da"] - v) < 1 for v in (r["month"], r["day"]) if v)) or bool(r["month"] and r["day"] and any(abs(r["month"] / d - r["day"]) < 1 for d in (26, 30)))
    print("Simpler checks on the same wages. A wage is given only when")
    for name, ok in (("Docling reads the same wage for the same class", agreed), ("the row's own sums hold", [adds_up(r) for r in rows])):
        for tail, some in (("", lambda r: True), (", Marathi left out", lambda r: r["order"] not in MARATHI)):
            here = [(r["right"], k) for r, k in zip(rows, ok) if some(r)]
            kept, bad, right = sum(k for _, k in here), sum(k and not g for g, k in here), sum(g for g, _ in here)
            out[name + tail] = {"given": kept, "wrong": bad, "all wrong": len(here) - right, "right ones held back": right - kept + bad, "right": right}
            print(f"  {name + tail:68}{kept:4} given, {bad:3} wrong ({100 * bad / max(1, kept):.1f}%), {right - kept + bad} of {right} right ones held back")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    ap.add_argument("--given", nargs=3, metavar=("SET", "CODE", "READER"))
    ap.add_argument("--show", type=int, default=0)
    a = ap.parse_args()
    if a.given:
        return given(*a.given)
    sys.path.insert(0, str(ROOT))
    import cv2
    import numpy as np

    from dihadi.locate import ruled_tables
    from dihadi.pages import picture
    from dihadi.patram import NotRecorded, Reader, made
    from dihadi.second import disagrees, look
    from dihadi.table import parse_tables

    rows, theirs = [], []
    for kind, commit in BLIND.items():  # the first run also asked about 60 wages from orders the code was written on; they are not blind and not counted
        with tempfile.TemporaryDirectory() as d:
            old = subprocess.run(["git", "-C", str(ROOT), "archive", commit, "dihadi"], capture_output=True, check=True)
            subprocess.run(["tar", "-x", "-C", d], input=old.stdout, check=True)
            for found, who in ((rows, "patram"), (theirs, "docling")):
                found += json.loads(subprocess.run([sys.executable, __file__, "--given", kind, d, who], capture_output=True, text=True, check=True).stdout)
    facts = json.loads((ROOT / "data/labels/unseen.json").read_text(encoding="utf-8"))
    for r in rows:
        r["right"] = any(same(f, SimpleNamespace(category=r["category"], day=r["day"], month=r["month"])) for f in facts if (f["doc"], f["page"]) == (r["order"], r["page"]))
    backend = None
    if a.live:
        from dihadi.live import connect

        backend = connect()
    rd, seen = Reader(a.recordings, backend), {}

    def pictures(r):
        k = r["order"], r["page"]
        if k not in seen:
            page = picture(*k, replay=not a.live)
            im = cv2.imdecode(np.frombuffer(picture(*k), np.uint8), 1)
            seen[k] = page, im, parse_tables(rd.ask(READ, picture(*k, replay=True), 6000)), ruled_tables(im)
        page, im, tables, traced = seen[k]
        s = strip(im, r["ref"], tables, traced)
        return page, s and made(s, f"strip:{k[0]}:{k[1]}:{r['ref']['table']}:{r['ref']['row']}")

    calls = {"Whole page": [], "Heading and row only": []}
    for r in rows:
        page, s = pictures(r)
        q = look(r["ref"]["text"])
        calls["Whole page"].append((r, (q, page)))
        if s:
            calls["Heading and row only"].append((r, (q, s)))
    calls["Whole page, Marathi left out"] = [c for c in calls["Whole page"] if c[0]["order"] not in MARATHI]
    print(f"{len(rows)} wages given in the blind tests, {sum(not r['right'] for r in rows)} of them wrong\n")
    out = {}
    agreed = both_read(rows, theirs)
    for way, todo in calls.items():
        try:
            said = rd.ask_many([c for _, c in todo], 120, f"second look: {way}")
        except NotRecorded as e:
            print(f"{way}: not asked yet ({e})")
            continue
        n = Counter()
        for (r, _), text in zip(todo, said):
            held, named = disagrees(text, r["category"])
            n["right" if r["right"] else "wrong", "held back" if held else "no answer" if not named else "let through"] += 1
            if a.show and (held == r["right"]):
                a.show -= 1
                print("   ", r["order"], r["page"], r["category"], r["ref"]["text"], "right" if r["right"] else "wrong", "|", text[:120])
        out[way] = {f"{k[0]}, {k[1]}": v for k, v in n.items()}
        for x in ("wrong", "right"):
            print(f"{way:30} {x} wages {sum(v for k, v in n.items() if k[0] == x):4}   held back {n[x, 'held back']:4}   let through {n[x, 'let through']:4}   Patram named no class {n[x, 'no answer']:4}")
        kept = [n[x, "let through"] + n[x, "no answer"] for x in ("right", "wrong")]
        print(f"{'':30} so {sum(kept)} of {len(todo)} are given, {kept[1]} of them wrong ({100 * kept[1] / sum(kept):.1f}%). Without the second look, {100 * sum(not r['right'] for r, _ in todo) / len(todo):.1f}% are wrong\n")
        if way == "Whole page":
            again = [not disagrees(x, r["category"])[0] for r, x in zip(rows, said)]
            by_order(rows, [not k for k in again], agreed)
    simpler(rows, agreed, out)
    how_right(rows, facts, {"Every wage": [True] * len(rows), "Patram asked again": again, "Docling must agree": agreed}, out)
    if out:
        (ROOT / "results/second_look.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
