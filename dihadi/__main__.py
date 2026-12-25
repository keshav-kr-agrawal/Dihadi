"""Ask a question from the command line.

  python -m dihadi "दिल्ली में हेल्पर हूँ, ₹600 रोज़ मिलते हैं"          from the orders already read
  python -m dihadi "Helper, 600 a day" --file order.pdf            from your own order: a PDF, a scan or a photo

Reading a new file needs Patram: a GPU with 16 GB, a server at DIHADI_VLLM_URL, or a slow CPU with 16 GB.
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import pathlib
import re
import sys

import cv2
import numpy as np

from . import locate
from .answer import Book, Order
from .ask import STATES, understand
from .hindi import is_marathi
from .second import ASK as LIST, DOUBT, disagrees, look
from .pages import LONG_SIDE, length, orders, picture
from .patram import NotRecorded, Reader
from .served import served
from .whole import Page, read_order

ROOT = pathlib.Path(__file__).parents[1]
READ = "Extract all text from this page."


def pictures(file: pathlib.Path) -> list[bytes]:
    """The pages of a PDF, or one photo, no larger than Dihadi's own pages."""
    if file.suffix.lower() == ".pdf":
        import pymupdf

        with pymupdf.open(file) as d:
            return [p.get_pixmap(matrix=pymupdf.Matrix(*[LONG_SIDE / max(p.rect.width, p.rect.height)] * 2), alpha=False).tobytes("jpg", jpg_quality=92) for p in d]
    im = cv2.imdecode(np.frombuffer(file.read_bytes(), np.uint8), 1)
    if im is None:
        raise SystemExit(f"{file} is not a PDF or a picture.")
    k = min(1.0, LONG_SIDE / max(im.shape[:2]))
    return [cv2.imencode(".jpg", cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tobytes()]


def state_named(texts: list[str]) -> str | None:
    """The state an order names most often. Orders by the central government are told by their own words."""
    t = " ".join(texts)
    if re.search(r"Government of India|Ministry of Labour|Chief Labour Commissioner", t, re.I):
        return "Central"
    n = {s: len(re.findall(r"\b(?:" + w.split("|")[0] + r")\b", t, re.I)) for s, w in STATES.items()}
    best = max(n, key=n.get)
    return best if n[best] else None


def corners(image: np.ndarray, page: Page, ref: dict, traced=None) -> list | None:
    t = page.tables[ref["table"]]
    own = max(c.row for r in t.body for c in r) + 1  # rows printed on this page, without headings borrowed from the last one
    n = t.n_cols  # a last column with nothing in it is not one the page has
    while n > ref["col"] + 1 and not any(c.text.strip() for r in t.body for c in r if c.col == n - 1):
        n -= 1
    traced = traced or locate.ruled_tables(image)
    at = lambda k: locate.find_cell(image, k, own - 1 - ref["row"], n - 1 - ref["col"], len(t.body), n, traced, t.n_header)  # noqa: E731
    found = at(ref["table"])
    if found is None and len(traced[0]) != len(page.tables):  # a heading read as a table of its own shifts the count
        fits = [q for k in range(len(traced[0])) if (q := at(k)) is not None]
        found = fits[0] if len(fits) == 1 else None
    return found


def mark(image: bytes, page: Page, ref: dict, out: pathlib.Path) -> bool:
    im = cv2.imdecode(np.frombuffer(image, np.uint8), 1)
    q = corners(im, page, ref)
    if q is not None:
        cv2.polylines(im, [np.array(q, np.int32)], True, (40, 40, 220), 6)
    cv2.imwrite(str(out), im)
    return q is not None


def main():
    ap = argparse.ArgumentParser(prog="python -m dihadi", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question")
    ap.add_argument("--file", type=pathlib.Path, help="your own wage order: PDF, scan or photo")
    ap.add_argument("--state", help="the state, when the order does not name it")
    ap.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today(), help="answer as on this date, YYYY-MM-DD")
    ap.add_argument("--name", help="recording file, when it is not the published model at full precision")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("marked.png"), help="where to save the page with the figure marked")
    a = ap.parse_args()
    q = understand(a.question, a.today)
    if a.file:
        from .live import connect

        images = pictures(a.file)
        rd = Reader(ROOT / "my_recordings", connect())
        whole = read_order(list(range(1, len(images) + 1)), lambda p: rd.ask(READ, images[p - 1], 6000, a.file.name),
                           again=lambda p: rd.ask(LIST, images[p - 1], 6000, a.file.name))
        state = a.state or state_named([pg.text for pg in whole.values()]) or q.state or "This order"
        rates = [(p, r) for p, pg in whole.items() for r in pg.rates]
        if not rates:
            sys.exit(f"No wage rates were found on the {len(images)} pages of {a.file.name}.")
        for _, r in rates:
            if not r.effective:  # the order names no date, so it is taken to be in force, and that is said
                r.effective = str(a.today)
                r.doubts.append("no date")
        print(f"{a.file.name}: {len(rates)} rates read on {len(images)} pages, for {state}" + (", with no starting date found" if any("no date" in r.doubts for _, r in rates) else ""))
        books = Book([Order(a.file.name, state, a.file.name, "", str(a.file), rates)])
        if q.state is None:
            q = dataclasses.replace(q, state=state)
        find = lambda order, p: (images[p - 1], whole[p])  # noqa: E731
    else:
        rd, books, got = Reader(a.recordings, None, name=a.name), [], {}
        for o in orders():
            def ask(p, o=o):
                try:
                    return rd.ask(READ, picture(o["id"], p, replay=True), 6000)
                except NotRecorded:
                    return None
            got[o["id"]] = read_order(o["pages"], ask, length(o["id"]), o["signed"])
            books.append(Order(o["id"], o["state"], o["title"], o["signed"], o["source"], [(p, r) for p, pg in got[o["id"]].items() for r in pg.rates]))
        books = Book(books + served(rd, more := {}))
        for (i, p), pg in more.items():
            got.setdefault(i, {})[p] = pg
        find = lambda order, p: (picture(order, p), got[order][p])  # noqa: E731
    x = books.answer(q, a.today)
    if a.file and x.rate and is_marathi(" ".join(pg.text for pg in whole.values())):  # the second look let 33 wrong wages through on Marathi pages
        x = dataclasses.replace(x, status="doubtful", short_by=None, say="यह आदेश मराठी में है। पत्रम मराठी के छोटे अंक अक्सर ग़लत पढ़ता है, इसलिए दिहाड़ी यह दर पक्की नहीं बता सकती। निशान वाला खाना खुद देखें।",
                                say_en="This order is in Marathi, whose small digits Patram often misreads, so Dihadi will not vouch for the rate. Please look at the marked cell yourself.")
    elif a.file and x.rate and disagrees(rd.ask(look(x.rate["refs"][x.kind]["text"]), images[x.page - 1], 120, "second look"), x.rate["category"])[0]:
        x = dataclasses.replace(x, status="doubtful", short_by=None, say="पत्रम ने यह अंक दोबारा देखा, तो जवाब अलग आया। इसलिए दिहाड़ी यह दर पक्की नहीं बता सकती। निशान वाला खाना खुद देखें।",
                                say_en="Patram looked at this figure a second time and gave another answer, so Dihadi will not vouch for the rate. Please look at the marked cell yourself.")
    print("\n" + x.say + "\n" + x.say_en)
    for o in x.options:
        print("  -", ", ".join(str(v) for k, v in o.items() if k != "rate" and v), "₹" + f"{o['rate']:,.10g}" if "rate" in o else "")
    if x.rate:
        order = next(o for o in books.orders if o.id == x.order)
        print(f"\nFrom {order.title}, page {x.page}. {order.url}")
        for c in x.checks:
            print("  ok " if c["ok"] else "  NO ", c["says"])
        if a.file:
            print("  !   Nobody has checked how Dihadi reads this order. Look at the marked cell before you rely on it.")
        if DOUBT in x.rate.get("doubts", ()):
            print("  !  ", DOUBT)
        for n in x.notes:
            print("  -", n)
        found = mark(*find(x.order, x.page), x.rate["refs"][x.kind], a.out)
        print(f"The page is saved as {a.out}" + (", with the figure marked in red." if found else ". The cell could not be marked, so look for the figure yourself."))


if __name__ == "__main__":
    main()
