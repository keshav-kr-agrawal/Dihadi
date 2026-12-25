"""Which way of reading an order page gets the most figures right?

  python eval/ways.py            replay     python eval/ways.py --live     read the pages now

The formats are the ones Patram was trained to write. The small copies stand in for a photo that has been
forwarded a few times: the long side is cut to 1000 or 700 pixels and saved as a poor JPEG. A cropped copy is
the table alone, enlarged. "On the page" asks whether a labelled figure was read at all. "In its row" asks
whether Dihadi's code then gives it to the right worker, zone and period; dates are not counted here.
"""
from __future__ import annotations

import argparse
import copy
import json
import pathlib
import re
import sys

import cv2
import numpy as np

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from orders import FIELDS, READ, compare, printed  # noqa: E402

from rival import OTHERS, VERSION, Docling, Other  # noqa: E402

from dihadi.locate import ruled_tables  # noqa: E402
from dihadi.pages import orders, picture  # noqa: E402
from dihadi.patram import NotRecorded, Reader, key, made  # noqa: E402
from dihadi.rates import read_rates  # noqa: E402
from dihadi.table import Cell, Table, parse_tables  # noqa: E402

WAYS = {  # name: (prompt, long side or None, crop)
    "Plain reading, tables as HTML": (READ, None, False),
    "Whole page as Markdown": ("Parse this document to Markdown.", None, False),
    "Whole page as HTML": ("Parse this document page to HTML code.", None, False),
    "Whole page as JSON": ("Parse this document to JSON.", None, False),
    "Table cropped": (READ, None, True),
    "Small copy, 1000 px": (READ, 1000, False),
    "Small copy, 1000 px, table cropped and enlarged": (READ, 1000, True),
    "Small copy, 700 px": (READ, 700, False),
    "Small copy, 700 px, table cropped and enlarged": (READ, 700, True),
}
N = 6000


def view(image: bytes, side: int | None, crop: bool, name: str) -> bytes:
    if not side and not crop:
        return image
    im = cv2.imdecode(np.frombuffer(image, np.uint8), 1)
    if side:
        k = side / max(im.shape[:2])
        im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        im = cv2.imdecode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 40])[1], 1)
    if crop:
        # Lines are looked for on an enlarged copy, because thin rules vanish on a small one.
        big = cv2.resize(im, None, fx=2000 / max(im.shape[:2]), fy=2000 / max(im.shape[:2]), interpolation=cv2.INTER_CUBIC)
        tables, rot, _ = ruled_tables(big)
        boxes = [c for t in tables for r in t for c in r]
        if boxes:
            h, w = big.shape[:2]
            flat = cv2.warpAffine(big, rot, (w, h), borderValue=(255, 255, 255))
            x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
            x1, y1 = max(b[0] + b[2] for b in boxes), max(b[1] + b[3] for b in boxes)
            m = w // 60
            im = flat[max(0, y0 - m):y1 + m, max(0, x0 - m):x1 + m]
            k = min(2000 / im.shape[1], 2000 / im.shape[0])
            im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        else:
            im = big
    return made(cv2.imencode(".png", im)[1].tobytes(), f"{name}:{side}:{crop}")


def json_tables(text: str) -> list[Table]:
    """Every list of like records in a JSON reply, as a table with the keys for headings."""
    m = re.search(r"[\[{].*[\]}]", re.sub(r"```\w*", "", text), re.S)
    try:
        d = json.loads(m[0]) if m else None
    except ValueError:
        return []
    out = []

    def flat(v, path=()):
        if isinstance(v, dict):
            return [x for k, w in v.items() for x in flat(w, path + (str(k).replace("_", " "),))]
        return [(" ".join(path), "" if v is None else str(v))]

    def walk(v):
        if isinstance(v, str) and "<table" in v:
            out.extend(parse_tables(v))
        elif isinstance(v, dict):
            for w in v.values():
                walk(w)
        elif isinstance(v, list) and v:
            if all(isinstance(r, dict) for r in v) and len(v) > 1:
                rows = [flat({k: w for k, w in r.items() if not isinstance(w, list)}) for r in v]
                keys = list(dict.fromkeys(k for r in rows for k, _ in r))
                if len(keys) > 1:
                    grid = [[Cell(k, 0, c, header=True) for c, k in enumerate(keys)]]
                    grid += [[Cell(dict(r).get(k, ""), i + 1, c) for c, k in enumerate(keys)] for i, r in enumerate(rows)]
                    out.append(Table(grid))
            elif all(isinstance(r, list) for r in v) and len(v) > 1:
                w = max(len(r) for r in v)
                out.append(Table([[Cell(str(r[c]) if c < len(r) and r[c] is not None else "", i, c) for c in range(w)] for i, r in enumerate(v)]))
            for w in v:
                walk(w)

    walk(d)
    return out


def figures(text: str) -> set[float]:
    return {float(m.replace(",", "")) for m in re.findall(r"\d[\d,]*(?:\.\d+)?", text) if m.replace(",", "")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--name", help="recording file, when it is not the published model at full precision")
    ap.add_argument("--reader", choices=["patram", "docling", "qwen", "qwen25"], default="patram", help="Docling reads only the pictures, not the other formats")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    a = ap.parse_args()
    backend = None
    if a.live and a.reader == "docling":
        backend = Docling()
    elif a.live:
        from dihadi.live import connect

        backend = connect()
    rd = Reader(a.recordings, backend, **(dict(model="docling", revision=VERSION) if a.reader == "docling" else dict(name=a.name)))
    if a.reader in OTHERS:
        rd = Other(a.recordings, backend, **OTHERS[a.reader])
    facts = json.loads((ROOT / "data/labels/facts.json").read_text())

    def shot(d: str, p: int, prompt: str, side: int | None, crop: bool) -> bytes:
        """The picture itself is only made when the model is about to look at it."""
        if side or crop:
            stub = made(b"-", f"{d}:{p}:{side}:{crop}")
            if not a.live or key(rd.model, rd.revision, prompt, stub, N) in rd.seen:
                return stub
        return view(picture(d, p), side, crop, f"{d}:{p}")

    todo = [(o["id"], p) for o in orders() for p in o["pages"]]
    todo = [(d, p, [f for f in facts if f["doc"] == d and f["page"] == p]) for d, p in todo]
    todo = [x for x in todo if x[2]]
    total = sum(f[k] is not None for _, _, fs in todo for f in fs for k in FIELDS)
    on_page = sum(len(printed(f)) for _, _, fs in todo for f in fs)
    result = {}
    print(f"{total} labelled figures on {len(todo)} pages\n{'':50}{'on the page':>12}{'in its row':>12}")
    for way, (prompt, side, crop) in WAYS.items():
        if a.reader != "patram" and prompt != READ or a.reader in OTHERS and crop:
            continue
        try:
            texts = rd.ask_many([(prompt, shot(d, p, prompt, side, crop)) for d, p, _ in todo], N, f"way:{way}")
        except NotRecorded as e:
            print(f"{way:50} not read yet ({e})")
            continue
        page = row = 0
        for text, (_, _, fs) in zip(texts, todo):
            rates = copy.deepcopy(read_rates(json_tables(text) if "JSON" in prompt else parse_tables(text), text))
            dates = {f["effective"] for f in fs}
            for r in rates:  # the date may be on a part of the page this way does not see
                if len(dates) == 1:
                    r.effective = next(iter(dates))
            row += compare(fs, rates)[0]
            page += sum(v in figures(text) for f in fs for v in printed(f))
        result[way] = dict(on_the_page=page, in_its_row=row, total=total, printed=on_page)
        print(f"{way:50}{100 * page / on_page:11.1f}%{100 * row / total:11.1f}%", flush=True)
    if result:
        (ROOT / f"results/ways{'_' + a.reader if a.reader != 'patram' else '_' + a.name if a.name else ''}.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
