"""Is the right cell marked? A second program reads every marked cell, and the two are compared.

  python eval/marks.py              trace every cell again and compare with what was read there
  python eval/marks.py --live       read the cells now (pip install rapidocr onnxruntime opencv-python)

Patram says which row and column a figure is in, and dihadi/locate.py finds that cell from the ruled lines. RapidOCR then
reads only what is inside the box. It knows nothing of the figure expected there. Where it read something else, the cell
was looked at by eye, and what is printed there is written down as "seen".
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from questions import with_later  # noqa: E402

from dihadi.__main__ import corners  # noqa: E402
from dihadi.locate import ruled_tables  # noqa: E402
from dihadi.pages import picture  # noqa: E402

SAVED = ROOT / "recordings/marked_cells.json"


def trace(job):
    (doc, p), page, rates = job
    im, out = cv2.imdecode(np.frombuffer(picture(doc, p), np.uint8), 1), []
    traced = ruled_tables(im)
    for r in rates:
        for k in ("day", "month"):
            if k in r.refs and getattr(r, k) is not None:
                c = corners(im, page, vars(r.refs[k]), traced)
                out.append((doc, p, getattr(r, k), c and [[round(v) for v in q] for q in c]))
    return out


def start():
    global ocr
    from rapidocr import RapidOCR

    ocr = RapidOCR()


def cut(image: np.ndarray, box) -> np.ndarray:
    q = np.array(box, np.float32)
    w, h = int(np.linalg.norm(q[1] - q[0])), int(np.linalg.norm(q[3] - q[0]))
    flat = cv2.warpPerspective(image, cv2.getPerspectiveTransform(q, np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32)), (w, h))
    g = min(3, h // 10)
    return cv2.copyMakeBorder(flat[g:h - g, g:w - g][:130], 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=(255, 255, 255))


def read(job) -> list[str]:
    """What stands in each box of a page, read as one line, as a small page, and enlarged."""
    (doc, p), boxes = job
    im, out = cv2.imdecode(np.frombuffer(picture(doc, p), np.uint8), 1), []
    for b in boxes:
        x = cut(im, b)
        ways = [ocr(x, use_det=False, use_cls=False), ocr(x), ocr(cv2.resize(x, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC))]
        out.append([" ".join(w.txts or []) if w is not None else "" for w in ways])
    return out


def same(text: str, value: float) -> bool:
    text = re.sub(r"(?<=\d)[, ]+(?=\d{2,3}\b)", "", text)
    return any(abs(float(m) - value) < 0.006 for m in re.findall(r"\d+(?:\.\d+)?", text))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    pages: dict = {}
    book = with_later(str(ROOT / "recordings"), pages)
    jobs = [((o.id, p), pages[o.id, p], [r for q, r in o.rates if q == p]) for o in book.orders for p in sorted({p for p, _ in o.rates})]
    with ProcessPoolExecutor() as pool:
        cells = [c for page in pool.map(trace, jobs) for c in page]
    marked = [c for c in cells if c[3]]
    saved = {json.dumps([s["order"], s["page"], s["box"]]): s for s in json.loads(SAVED.read_text())} if SAVED.exists() else {}
    key = lambda c: json.dumps([c[0], c[1], c[3]])  # noqa: E731
    if a.live:
        todo: dict = {}
        for c in marked:
            if key(c) not in saved:
                todo.setdefault((c[0], c[1]), []).append(c[3])
        with ProcessPoolExecutor(initializer=start) as pool:
            for (doc, p), boxes, texts in zip(todo, todo.values(), pool.map(read, todo.items())):
                for b, t in zip(boxes, texts):
                    saved[json.dumps([doc, p, b])] = dict(order=doc, page=p, box=b, read=t)
        used = {key(c) for c in marked}
        SAVED.write_text("[\n" + ",\n".join(json.dumps(s, ensure_ascii=False) for k, s in sorted(saved.items()) if k in used) + "\n]\n")
    by_ocr, by_eye, wrong, unread = 0, 0, [], []
    for c in marked:
        s = saved.get(key(c))
        if not s:
            unread.append(c)
        elif any(same(t, c[2]) for t in s["read"]):
            by_ocr += 1
        elif "seen" in s and same(s["seen"], c[2]):
            by_eye += 1
        else:
            (wrong if "seen" in s else unread).append(c)
    print(f"Figures Dihadi answers from                  {len(cells):4}\n  shown with their cell marked               {len(marked):4}\n    the second reader read the same figure   {by_ocr:4}")
    print(f"    it did not; the same when seen by eye    {by_eye:4}\n    a different figure is in the box         {len(wrong):4}\n    not looked at                            {len(unread):4}\n  shown on the page without a mark           {len(cells) - len(marked):4}")
    for c in wrong + unread:
        print("   ", *c[:3], saved.get(key(c), {}).get("read"))
    (ROOT / "results/marks.json").write_text(json.dumps(dict(figures=len(cells), marked=len(marked), by_ocr=by_ocr, by_eye=by_eye, wrong=len(wrong), not_looked_at=len(unread)), indent=1))


if __name__ == "__main__":
    main()
