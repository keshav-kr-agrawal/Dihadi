"""Makes altered scans: one printed digit in a table is replaced by another digit cut from the same table.

  python data/altered/build.py

Which figure and which digit is drawn at random (seed 28), before any model sees the page. Each altered
page is saved beside altered.json, which says what was printed and what it says now, and carries a strip
at the top and bottom saying it is not a government order.
"""
from __future__ import annotations

import json
import pathlib
import random
import sys

import cv2
import numpy as np

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from dihadi import locate  # noqa: E402
from dihadi.pages import picture  # noqa: E402

COLS = {"Delhi": ("base", "da", "month", "day")}  # the last four columns of each table, left to right


def glyphs(flat: np.ndarray, box, digits: int):
    """The digits of one cell, left to right, or None if they cannot be told apart cleanly."""
    x, y, w, h = [int(round(v)) for v in box]
    m = 3
    cell = flat[y + m:y + h - m, x + m:x + w - m]
    if cell.size == 0:
        return None
    _, ink = cv2.threshold(cell, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    n, _, st, _ = cv2.connectedComponentsWithStats(ink)
    parts = sorted((a, b, c, d) for a, b, c, d, ar in st[1:n] if ar > 12 and d > 8)
    if not parts:
        return None
    tall = max(p[3] for p in parts)
    parts = [p for p in parts if p[3] > 0.8 * tall]
    if len(parts) < digits or any(p[2] > 1.05 * p[3] for p in parts[:digits]):
        return None
    parts = parts[:digits]
    if any(b[0] - a[0] > 2.2 * tall for a, b in zip(parts, parts[1:])):
        return None
    return [(x + m + a, y + m + b, c, d) for a, b, c, d in parts]


def paste(flat: np.ndarray, to, src) -> np.ndarray:
    out, p = flat.copy(), 2
    x, y, w, h = to
    a, b, c, d = src
    paper = int(np.median(flat[y - 2:y + h + 2, x - 2:x + w + 2][flat[y - 2:y + h + 2, x - 2:x + w + 2] > 150]))
    out[y - p + 1:y + h + p - 1, x - p + 1:x + w + p - 1] = paper
    g = flat[b - p:b + d + p, a - p:a + c + p]
    nx, ny = x + (w - c) // 2, y + h - d
    spot = out[ny - p:ny + d + p, nx - p:nx + c + p]
    spot[:] = np.minimum(spot, np.where(g > 175, 255, g))
    return out


def stamp(page: np.ndarray) -> np.ndarray:
    h, w = page.shape
    strip = np.full((64, w), 40, np.uint8)
    cv2.putText(strip, "TEST COPY. NOT A GOVERNMENT ORDER.", (24, 44), cv2.FONT_HERSHEY_SIMPLEX, 1.2, 255, 3, cv2.LINE_AA)
    return np.vstack([strip, page, strip])


def main():
    rnd, facts, made = random.Random(28), json.loads((ROOT / "data/labels/facts.json").read_text()), []
    pages: dict = {}
    for f in facts:
        if f["state"] in COLS:  # the one row the government itself misprinted has no true value to alter
            f["skip"] = None not in (f["base"], f["da"], f["month"]) and f["base"] + f["da"] != f["month"]
            pages.setdefault((f["doc"], f["page"]), {}).setdefault(f["table"], []).append(f)
    for old in HERE.glob("*.jpg"):
        old.unlink()
    for (doc, page), tables in sorted(pages.items()):
        colour = cv2.imdecode(np.frombuffer(picture(doc, page), np.uint8), 1)
        found, rot, _ = locate.ruled_tables(colour)
        gray = cv2.cvtColor(colour, cv2.COLOR_BGR2GRAY)
        flat = cv2.warpAffine(gray, rot, gray.shape[::-1], borderValue=255)
        cells, bank = [], {}
        for ti, facts_here in tables.items():
            if ti >= len(found):
                continue
            rows = [r for r in found[ti] if len(r) >= 5][-len(facts_here):]
            if len(rows) != len(facts_here):
                continue
            for f, row in zip(facts_here, rows):
                for k, box in zip(COLS[f["state"]], row[-4:]):
                    if f["skip"] or f[k] is None or not float(f[k]).is_integer():
                        continue
                    s = str(int(f[k]))
                    g = glyphs(flat, box, len(s))
                    if g:
                        cells.append((f, k, s, g))
                        for ch, q in zip(s, g):
                            bank.setdefault(ch, []).append(q)
        for n in range(4):
            if not cells:
                break
            f, k, s, g = rnd.choice(cells)
            i = rnd.randrange(len(s))
            options = [d for d in bank if d != s[i] and not (i == 0 and d == "0")]
            d = rnd.choice(sorted(options))
            src = min(bank[d], key=lambda q: abs(q[3] - g[i][3]))
            name = f"{doc}_p{page}_{n + 1}.jpg"
            cv2.imwrite(str(HERE / name), stamp(paste(flat, g[i], src)), [cv2.IMWRITE_JPEG_QUALITY, 90])
            made.append(dict(file=name, doc=doc, page=page, category=f["category"], effective=f["effective"], field=k, printed=int(s), altered=int(s[:i] + d + s[i + 1:]), box=[int(g[i][0]), int(g[i][1]) + 64, int(g[i][2]), int(g[i][3])]))
    (HERE / "altered.json").write_text(json.dumps(made, indent=1))
    print(len(made), "altered pages from", len({(m["doc"], m["page"]) for m in made}), "of", len(pages))


if __name__ == "__main__":
    main()
