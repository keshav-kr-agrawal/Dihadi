"""A plain OCR program, Tesseract, beside Patram and Docling: how many of the labelled figures does each one read?

  python eval/plain_ocr.py            replay
  python eval/plain_ocr.py --live     read the pages now (needs the tesseract program with its Hindi data)

A figure counts as read when it stands anywhere in the text a reader wrote. Tesseract gives lines of text without tables,
so there is no "placed" score for it.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from orders import FIELDS, READ, printed  # noqa: E402
from rival import VERSION  # noqa: E402
from ways import N, figures, view  # noqa: E402

from dihadi.pages import orders, picture  # noqa: E402
from dihadi.patram import NotRecorded, Reader, made  # noqa: E402

TESSERACT = "5"


class Tesseract:
    batch, setup = 16, "tesseract 5, page layout found by itself"

    def __init__(self, lang: str = "eng"):
        self.lang, self.setup = lang, f"{self.setup}, {lang}"

    def __call__(self, calls, n):
        run = lambda c: subprocess.run(["tesseract", "-", "-", "-l", self.lang], input=c[1], capture_output=True, check=True, env={**os.environ, "OMP_THREAD_LIMIT": "1"}).stdout.decode()  # noqa: E731
        with ThreadPoolExecutor(2) as pool:
            return [(t, 0, 0) for t in pool.map(run, calls)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    a = ap.parse_args()
    plain = lambda lang: Reader(a.recordings, Tesseract(lang) if a.live else None, model="tesseract" if lang == "eng" else "tesseract-hindi", revision=TESSERACT)  # noqa: E731
    english, hindi, patram = plain("eng"), plain("hin+eng"), Reader(a.recordings)
    docling = {k: Reader(a.recordings, model=m, revision=VERSION) for k, m in (("", "docling"), ("devanagari", "docling-hindi"), ("ka", "docling-kannada"))}

    facts = json.loads((ROOT / "data/labels/facts.json").read_text(encoding="utf-8"))
    known = [(o["id"], p, [v for f in facts if f["doc"] == o["id"] and f["page"] == p for v in printed(f)]) for o in orders() for p in o["pages"]]
    known = [x for x in known if x[2]]
    rows = []  # name, script of each page, pictures, wanted figures
    for name, side in (("Known orders, full size", None), ("Known orders, 1000 px", 1000), ("Known orders, 700 px", 700)):
        shot = lambda d, p, side=side: picture(d, p) if not side else view(picture(d, p), side, False, f"{d}:{p}") if a.live else made(b"-", f"{d}:{p}:{side}:False")  # noqa: E731
        rows.append((name, [("", shot(d, p), want) for d, p, want in known]))
    unseen = json.loads((ROOT / "data/orders/unseen.json").read_text(encoding="utf-8"))
    facts = json.loads((ROOT / "data/labels/unseen.json").read_text(encoding="utf-8"))
    for name, sets in (("Blind tests 1 to 3", ("english", "hindi", "new layout", "next issue", "third")), ("Blind test 4", ("known again", "fourth")), ("Blind test 5", ("fifth", "fifth-known"))):
        rows.append((name, [(o.get("script") or ("devanagari" if o["set"].startswith("hindi") else ""), picture(o["id"], p, ROOT / "data/pages", replay=not a.live), [f[k] for f in facts if f["doc"] == o["id"] and f["page"] == p for k in FIELDS if f[k] is not None])
                            for o in unseen if o["set"] in sets for p in o["pages"]]))
    out = {}
    print(f"Labelled figures found in what each reader wrote\n\n{'':28}{'figures':>9}{'Tesseract':>12}{'Docling':>12}{'Patram 1.5':>12}")
    for name, xs in rows:
        xs, line = [x for x in xs if x[2]], {}
        total = sum(len(w) for _, _, w in xs)
        for who, of in (("Tesseract", lambda s: hindi if s == "devanagari" else english), ("Docling", lambda s: docling[s]), ("Patram 1.5", lambda s: patram)):
            try:
                line[who] = sum(sum(v in found for v in w) for s, im, w in xs for found in [figures(of(s).ask(READ, im, N, "plain"))])
            except NotRecorded:
                line[who] = None
        out[name] = dict(line, figures=total)
        print(f"{name:28}{total:9}" + "".join(f"{'not read yet' if v is None else f'{100 * v / total:.1f}%':>12}" for v in line.values()), flush=True)
    (ROOT / "results/plain_ocr.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
