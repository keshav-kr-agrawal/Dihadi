"""Order pages as pictures. Pages with rates or dates are kept as files; the rest are rendered when needed.

A rendered page is known to the recordings by its order and number, since renderers differ in the last bit.
"""
from __future__ import annotations

import json
import pathlib

from .patram import made

ROOT = pathlib.Path(__file__).parents[1]
ORDERS = ROOT / "data/orders"
LONG_SIDE = 2000
SIDEWAYS = {("punjab_2025-03", 2): -90, ("punjab_2024-03", 3): -90, ("punjab_2024-03", 8): -90, ("madhya-pradesh_2026-10", 6): 90, ("madhya-pradesh_2026-10", 9): 90, ("maharashtra_2026-07", 1): -90, ("maharashtra_2026-07", 2): -90}


def orders() -> list[dict]:
    return json.loads((ORDERS / "orders.json").read_text(encoding="utf-8"))


def length(order: str) -> int:
    known = json.loads((ORDERS / "lengths.json").read_text(encoding="utf-8")).get(order)
    if known:  # so that saved readings can be replayed without the PDFs
        return known
    import pymupdf

    with pymupdf.open(ORDERS / f"{order}.pdf") as d:
        return len(d)


def picture(order: str, page: int, folder: pathlib.Path = ROOT / "data/pages", replay: bool = False) -> bytes:
    """The kept picture if there is one, otherwise rendered now. Sideways pages are turned upright.

    With replay, a page that is not kept is only named, which is all a recording needs.
    """
    p = folder / f"{order}_p{page}.jpg"
    if p.exists():
        return p.read_bytes()
    if replay:
        return made(b"-", f"{order}:{page}")
    import pymupdf

    with pymupdf.open(ORDERS / f"{order}.pdf") as d:
        pg = d[page - 1]
        z = LONG_SIDE / max(pg.rect.width, pg.rect.height)
        turn = SIDEWAYS.get((order, page), 0)
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(z, z).prerotate(turn), colorspace=pymupdf.csRGB, alpha=False)
        return made(pix.tobytes("jpg", jpg_quality=92), f"{order}:{page}")
