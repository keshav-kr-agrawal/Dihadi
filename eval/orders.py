"""How well are the rates on real wage orders read? Compared with labels made by eye.

  python eval/orders.py            replay     python eval/orders.py --live     read the pages now
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from dihadi.pages import length, orders, picture  # noqa: E402
from dihadi.patram import NotRecorded, Reader  # noqa: E402
from dihadi.whole import Page, read_order  # noqa: E402

READ = "Extract all text from this page."  # one of the prompts the model was trained on; tables come back as HTML
FIELDS = ("base", "da", "month", "day")


def read(o: dict, reader: Reader) -> dict[int, Page]:
    """One order as a reader sees it. Pages it has not read are left out."""
    def ask(p):
        try:
            return reader.ask(READ, picture(o["id"], p, replay=reader.backend is None), 6000, f"order:{o['id']}:{p}")
        except NotRecorded:
            return None
    return read_order(o["pages"], ask, length(o["id"]), o["signed"])


def printed(f: dict) -> list[float]:
    """The figures of a label that stand on the page. Assam prints its allowance in two parts and never their sum."""
    return [f[k] for k in FIELDS if f[k] is not None and not (k == "da" and f["doc"].startswith("assam"))]


def norm(s: str) -> str:
    return "".join(ch for ch in s.lower() if ch.isalnum())


def same_work(a: str, b: str) -> bool:
    """The label may be shorter than the page: 'Construction' for 'Construction or maintenance of roads'."""
    a, b = norm(a), norm(b)
    return a[:14] == b[:14] or bool(a and b) and (a.startswith(b) or b.startswith(a))


def compare(facts: list[dict], rates: list) -> tuple[int, int, int, list]:
    """Figures right, figures labelled, figures read that no label supports."""
    right = total = extra = 0
    wrong, used = [], set()
    for f in facts:
        got = [(i, r) for i, r in enumerate(rates) if i not in used and r.category == f["category"] and r.effective == f["effective"] and r.zone == f["zone"] and (not f["scope"] or same_work(r.scope, f["scope"]))]
        i, r = min(got, key=lambda g: sum(getattr(g[1], k) != f[k] for k in FIELDS), default=(None, None))
        used.add(i)
        for k in FIELDS:
            if f[k] is None:
                continue
            total += 1
            v = getattr(r, k) if r else None
            if v == f[k]:
                right += 1
            else:
                wrong.append((f["doc"], f["page"], f["category"], f["zone"], f["effective"], k, f[k], v))
    extra = sum(1 for i, r in enumerate(rates) if i not in used)
    return right, total, extra, wrong


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    ap.add_argument("--name", help="recording file, when it is not the published model at full precision")
    ap.add_argument("--only", default="", help="comma-separated order ids")
    a = ap.parse_args()
    backend = None
    if a.live:
        from dihadi.live import connect

        backend = connect()
    reader = Reader(a.recordings, backend, name=a.name)
    if a.live:  # several at once, where the server allows it
        reader.ask_many([(READ, picture(o["id"], p)) for o in orders() if not a.only or o["id"] in a.only.split(",") for p in o["pages"]], 6000, "order")
    facts = json.loads((ROOT / "data/labels/facts.json").read_text())
    R = T = X = waiting = 0
    bad = []
    for o in orders():
        if a.only and o["id"] not in a.only.split(","):
            continue
        r = t = x = 0
        got = read(o, reader)
        waiting += len(o["pages"]) - len(got)
        for p, page in got.items():
            fs = [f for f in facts if f["doc"] == o["id"] and f["page"] == p]
            if not fs:
                continue
            a1, b1, c1, w = compare(fs, page.rates)
            r, t, x = r + a1, t + b1, x + c1
            bad += w
        if not t:
            continue
        print(f"{o['id']:26} {r:4} of {t:4} figures right" + (f"   {x} rows read that are not labelled" if x else ""))
        R, T, X = R + r, T + t, X + x
    if waiting:
        print(f"{waiting} pages not read yet")
    if not T:
        return
    print(f"\nAll pages read: {R} of {T} figures right ({100 * R / T:.1f}%), {X} unlabelled rows read")
    for w in bad[:40]:
        print("  ", *w)
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / f"results/orders{'_' + a.name if a.name else ''}.json").write_text(json.dumps(dict(right=R, total=T, extra=X, wrong=bad), indent=1))


if __name__ == "__main__":
    main()
