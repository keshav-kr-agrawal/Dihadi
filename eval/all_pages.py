"""Reads every page of every order, for the search test and for the job lists some orders print.

  python eval/all_pages.py            says what is recorded     python eval/all_pages.py --live     reads the rest
"""
from __future__ import annotations

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from orders import READ  # noqa: E402

from dihadi.pages import length, orders, picture  # noqa: E402
from dihadi.patram import NotRecorded, Reader  # noqa: E402


def texts(rd: Reader) -> dict[tuple[str, int], str]:
    """(order, page) -> what Patram read. Hindi copies of an order are pages like any other."""
    out = {}
    for o in orders():
        for p in range(1, length(o["id"]) + 1):
            try:
                out[o["id"], p] = rd.ask(READ, picture(o["id"], p, replay=True), 6000, f"order:{o['id']}:{p}")
            except NotRecorded:
                pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    a = ap.parse_args()
    if a.live:
        from dihadi.live import connect

        rd = Reader(a.recordings, connect())
        pages = [(o["id"], p) for o in orders() for p in range(1, length(o["id"]) + 1)]
        for i in range(0, len(pages), 16):
            rd.ask_many([(READ, picture(*x)) for x in pages[i:i + 16]], 6000, "page")
            print(min(i + 16, len(pages)), "of", len(pages), flush=True)
    else:
        rd = Reader(a.recordings)
    print(len(texts(rd)), "of", sum(length(o["id"]) for o in orders()), "pages read")


if __name__ == "__main__":
    main()
