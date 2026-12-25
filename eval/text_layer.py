"""How many of the pages are real scans, and what does the PDF's own text give?

  python eval/text_layer.py

A page counts as a scan when one picture, or several side by side, cover more than half of it. Some scans carry text that
the scanner's own OCR left behind. The other pages were typed, so their text can be copied from the file. Patram, Docling,
Qwen and Tesseract always get the page as a picture, never this text.
"""
import json
import pathlib
import sys
from collections import defaultdict

import pymupdf

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from orders import FIELDS, READ, printed  # noqa: E402
from plain_ocr import TESSERACT  # noqa: E402
from rival import OTHERS, VERSION, Other  # noqa: E402
from ways import N, figures  # noqa: E402

from dihadi.pages import orders, picture  # noqa: E402
from dihadi.patram import NotRecorded, Reader  # noqa: E402

MARATHI = "maharashtra_2026-07", "maharashtra_2023-07"
DIGITS = str.maketrans("०१२३४५६७८९೦೧೨೩೪೫೬೭೮೯", "0123456789" * 2)


def own_text(order: str, page: int) -> tuple[str, str]:
    with pymupdf.open(ROOT / f"data/orders/{order}.pdf") as d:
        pg = d[page - 1]
        covered = sum(abs(pymupdf.Rect(i["bbox"]) & pg.rect) for i in pg.get_image_info()) / abs(pg.rect)
        text = pg.get_text().translate(DIGITS)
    return "scans" if covered > .5 and len(text.strip()) <= 200 else "scans with text left by a scanner" if covered > .5 else "typed pages", text


def main():
    rec = ROOT / "recordings"
    by = {"Patram 1.5": lambda s: Reader(rec), "Docling": lambda s: Reader(rec, model={"": "docling", "devanagari": "docling-hindi", "ka": "docling-kannada"}[s], revision=VERSION),
          "Qwen3-VL 8B": lambda s: Other(rec, None, **OTHERS["qwen"]), "Tesseract": lambda s: Reader(rec, model="tesseract-hindi" if s == "devanagari" else "tesseract", revision=TESSERACT)}
    known, unseen = (json.loads((ROOT / f"data/labels/{f}.json").read_text(encoding="utf-8")) for f in ("facts", "unseen"))
    sets = {"The five blind tests": [(o["id"], p, o.get("script") or ("devanagari" if o["set"].startswith("hindi") else ""), [f[k] for f in unseen if (f["doc"], f["page"]) == (o["id"], p) for k in FIELDS if f[k] is not None])
                                     for o in json.loads((ROOT / "data/orders/unseen.json").read_text(encoding="utf-8")) if o["set"] != "hindi work" for p in o["pages"]],
            "The orders the code was written on": [(o["id"], p, "", [v for f in known if (f["doc"], f["page"]) == (o["id"], p) for v in printed(f)]) for o in orders() for p in o["pages"]]}
    out, held = {}, {}
    for title, pages in sets.items():
        got = defaultdict(lambda: defaultdict(int))
        for d, p, script, want in pages:
            if not want:
                continue
            kind, text = own_text(d, p)
            kinds = [kind, "all"] + ["both kinds of scan, no Marathi"] * (kind != "typed pages" and d not in MARATHI)
            for k in kinds:
                got[k]["pages"] += 1
                got[k]["figures"] += len(want)
                got[k]["the PDF's own text"] += sum(v in figures(text) for v in want)
            for who, reader in by.items():
                rd = held.setdefault((who, script), reader(script))
                try:
                    found = figures(rd.ask(READ, picture(d, p, ROOT / "data/pages", replay=True), N))
                except NotRecorded:
                    found = None
                for k in kinds:
                    got[k][who] = None if found is None or got[k][who] is None else got[k][who] + sum(v in found for v in want)
        names = ["the PDF's own text", *by]
        print(f"\n{title}: labelled figures found\n{'':36}{'pages':>6}{'figures':>9}" + "".join(f"{n:>20}" for n in names))
        for k in ("scans", "scans with text left by a scanner", "both kinds of scan, no Marathi", "typed pages", "all"):
            r = got[k]
            share = ["not read" if r[n] is None else f"{100 * r[n] / r['figures']:.1f}%" for n in names]
            print(f"  {k:34}{r['pages']:6}{r['figures']:9}" + "".join(f"{x:>20}" for x in share))
        out[title] = {k: dict(v) for k, v in got.items()}
    (ROOT / "results/text_layer.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
