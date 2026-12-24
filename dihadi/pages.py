"""Order pages as pictures. The same PDF always gives the same picture, so recordings stay valid."""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).parents[1]
ORDERS = ROOT / "data/orders"
LONG_SIDE = 2000


def orders() -> list[dict]:
    return json.loads((ORDERS / "orders.json").read_text(encoding="utf-8"))


def length(order: str) -> int:
    import pymupdf

    with pymupdf.open(ORDERS / f"{order}.pdf") as d:
        return len(d)


def picture(order: str, page: int, folder: pathlib.Path = ROOT / "data/pages") -> bytes:
    """The committed picture if there is one, otherwise rendered now. Sideways pages are turned upright."""
    p = folder / f"{order}_p{page}.jpg"
    if p.exists():
        return p.read_bytes()
    import pymupdf

    with pymupdf.open(ORDERS / f"{order}.pdf") as d:
        pg = d[page - 1]
        z = LONG_SIDE / max(pg.rect.width, pg.rect.height)
        turn = {("punjab_2025-03", 2): -90}.get((order, page), 0)
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(z, z).prerotate(turn), colorspace=pymupdf.csRGB, alpha=False)
    folder.mkdir(parents=True, exist_ok=True)
    pix.save(p, jpg_quality=92)
    return p.read_bytes()
