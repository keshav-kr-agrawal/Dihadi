"""Find the printed cell on the scan, from the table's own ruled lines.

No model guesses the box. The ruled lines are traced, each closed box between them becomes a
cell, and boxes are matched to the rows and columns Patram read. If the counts do not agree,
nothing is marked: the page is shown without a box rather than with a wrong one.
"""
from __future__ import annotations

import cv2
import numpy as np

Box = tuple[int, int, int, int]  # x, y, w, h in page pixels


def _lines(gray: np.ndarray) -> np.ndarray:
    ink = cv2.adaptiveThreshold(cv2.GaussianBlur(gray, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 9)
    h, w = gray.shape
    # Short strokes, so a slightly tilted rule still survives as a chain of pieces.
    a = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (max(18, w // 45), 1)))
    b = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(18, w // 45))))
    a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (w // 30, 5)))
    b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (5, w // 30)))
    return cv2.dilate(cv2.bitwise_or(a, b), np.ones((3, 3), np.uint8))


def deskew_angle(gray: np.ndarray) -> float:
    """Tilt of the long, nearly level lines, in degrees."""
    edges = cv2.Canny(gray, 60, 180)
    segs = cv2.HoughLinesP(edges, 1, np.pi / 1440, 120, minLineLength=gray.shape[1] // 5, maxLineGap=12)
    if segs is None:
        return 0.0
    ang = [np.degrees(np.arctan2(y2 - y1, x2 - x1)) for x1, y1, x2, y2 in segs.reshape(-1, 4)]
    ang = [a for a in ang if abs(a) < 8]
    return float(np.median(ang)) if ang else 0.0


def ruled_tables(page: np.ndarray) -> tuple[list[list[list[Box]]], np.ndarray, list[bool]]:
    """Tables top to bottom, each a list of rows, each a list of cell boxes left to right."""
    gray = page if page.ndim == 2 else cv2.cvtColor(page, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    rot = cv2.getRotationMatrix2D((w / 2, h / 2), deskew_angle(gray), 1.0)
    flat = cv2.warpAffine(gray, rot, (w, h), borderValue=255)
    lines = _lines(flat)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(lines)
    tables = []
    for i in range(1, n):
        x, y, bw, bh, area = stats[i]
        if bw < w * 0.25 or bh < h * 0.03 or bh > h * 0.95:
            continue
        frame = (lab[y:y + bh, x:x + bw] == i).astype(np.uint8)
        m, _, st, _ = cv2.connectedComponentsWithStats(1 - frame, connectivity=4)
        cells = [(x + a, y + b, c, d) for a, b, c, d, ar in st[1:m]
                 if c > w * 0.012 and d > h * 0.006 and ar > 0.6 * c * d and a > 0 and b > 0 and a + c < bw and b + d < bh]
        if len(cells) < 4:
            continue
        rows = _rows(cells)
        low, tall = max(c[1] + c[3] for c in cells), np.median([c[3] for c in rows[-1]])
        rest = frame[low - y + 4:, :]  # what is left of the frame under the last row
        inner = [c[0] - x for c in rows[-1][1:]]
        go_on = sum(rest[:, max(0, e - 6):e + 5].max(axis=1).mean() > 0.6 for e in inner) if len(rest) > 0.5 * tall else 0
        tables.append((y, rows, go_on > len(inner) / 2))  # the columns go on, so a last row was not traced
    tables.sort(key=lambda t: t[0])
    return [t[1] for t in tables], rot, [t[2] for t in tables]


def _rows(cells: list[Box]) -> list[list[Box]]:
    """Rows by vertical centre. A cell merged over several rows joins the one its middle falls in."""
    rows: list[list[Box]] = []
    for c in sorted(cells, key=lambda c: c[1] + c[3] / 2):
        mid = c[1] + c[3] / 2
        for r in rows:
            ys = [q[1] + q[3] / 2 for q in r]
            if abs(np.median(ys) - mid) < 0.45 * min(c[3], np.median([q[3] for q in r])):
                r.append(c)
                break
        else:
            rows.append([c])
    # A cell merged over two rows has its middle on the line between them. It is no row of its own.
    mids = [np.median([q[1] + q[3] / 2 for q in r]) for r in rows]
    rows = [r for r in rows if not all(sum(q[1] < m < q[1] + q[3] for m, o in zip(mids, rows) if o is not r and len(o) > len(r)) > 1 for q in r)]
    # In order of their shortest cells: a cell merged over several rows would pull its row too far up.
    return [sorted(r) for r in sorted(rows, key=lambda r: min((q[3], q[1] + q[3] / 2) for q in r)[1])]


def _back(box: Box, rot: np.ndarray) -> list[list[float]]:
    """The box's four corners on the original, still-tilted page."""
    x, y, w, h = box
    inv = cv2.invertAffineTransform(rot)
    return [[float(v) for v in inv @ np.array([px, py, 1.0])] for px, py in ((x, y), (x + w, y), (x + w, y + h), (x, y + h))]


def find_cell(page: np.ndarray, table: int, row_from_end: int, col_from_end: int, n_body: int, n_cols: int, traced=None, n_header: int = 1) -> list[list[float]] | None:
    """Corners of a body cell, counted from the bottom right, where headers cannot disturb the count.

    A stamp or a smudge can break one box open. Its row and column are still known from the
    neighbours, so the cell is taken as the crossing of the two.
    """
    tables, rot, cut = traced or ruled_tables(page)
    if table >= len(tables):
        return None
    rows = tables[table]
    if cut[table]:  # counting from the foot would be off by the row that is missing
        return None
    return _in_full_rows(rows, rot, row_from_end, col_from_end, n_body, n_cols) or _between_edges(rows, rot, row_from_end, col_from_end, n_body, n_cols, n_header)


def _bands(cells: list[Box], k: int) -> list[tuple[float, float]]:
    """The columns (k=0) or rows (k=1) of a table with merged cells: the smallest cells, one after the other, cover it."""
    out: list[list[Box]] = []
    for c in sorted(cells, key=lambda c: c[k + 2]):
        mid = c[k] + c[k + 2] / 2
        for b in out:
            lo, size = np.median([q[k] for q in b]), np.median([q[k + 2] for q in b])
            if abs(mid - lo - size / 2) < 0.4 * size and c[k + 2] < 1.4 * size:
                b.append(c)
                break
        else:
            if not any(c[k] <= np.median([q[k] + q[k + 2] / 2 for q in b]) <= c[k] + c[k + 2] for b in out):  # not a cell that spans others
                out.append([c])
    return sorted((float(np.median([q[k] for q in b])), float(np.median([q[k] + q[k + 2] for q in b]))) for b in out)


def _between_edges(rows, rot, row_from_end, col_from_end, n_body, n_cols, n_header) -> list[list[float]] | None:
    """For tables with merged cells, where no row has every cell of its own.

    Two rates printed in one box are read as two rows, which would push the count off by one. So the rows must add up
    exactly, unless the heading is so stacked that its own rows cannot be counted.
    """
    cells = [c for r in rows for c in r]
    cols, lines = _bands(cells, 0), _bands(cells, 1)
    if len(cols) != n_cols or len(lines) < n_body or row_from_end >= n_body or col_from_end >= n_cols:
        return None
    if len(lines) != n_body + n_header and n_header < 3:
        return None
    (x0, x1), (y0, y1) = cols[-1 - col_from_end], lines[-1 - row_from_end]
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    here = [c for c in cells if c[0] <= x <= c[0] + c[2] and c[1] <= y <= c[1] + c[3]]
    return _back(here[0], rot) if len(here) == 1 and here[0][2] < 1.3 * (x1 - x0) and here[0][3] < 1.6 * (y1 - y0) else None


def _in_full_rows(rows, rot, row_from_end, col_from_end, n_body, n_cols) -> list[list[float]] | None:
    if len(rows) < n_body or row_from_end >= n_body or col_from_end >= n_cols:
        return None
    body = rows[-n_body:]
    full = [r for r in body if len(r) == n_cols]
    if len(full) < max(1, n_body // 3):
        return None
    cols = [(np.median([r[k][0] for r in full]), np.median([r[k][0] + r[k][2] for r in full])) for k in range(n_cols)]
    row = body[-1 - row_from_end]
    lo, hi = cols[-1 - col_from_end]
    for b in row:
        if abs(b[0] - lo) < 0.25 * (hi - lo) and abs(b[0] + b[2] - hi) < 0.25 * (hi - lo) and b[3] < 1.6 * np.median([q[3] for q in row]):
            return _back(b, rot)
    single = [b for b in row if b[3] <= 1.6 * np.median([q[3] for q in row])]
    y0, y1 = np.median([b[1] for b in single]), np.median([b[1] + b[3] for b in single])
    return _back((lo, y0, hi - lo, y1 - y0), rot)
