"""The same pages read by Docling, an open document reader, and put through the same code as Patram's.

  python eval/rival.py                       replay and compare
  python eval/rival.py --live                read the pages now (pip install docling, in its own environment)
  python eval/rival.py --name Patram1.5-7B-8bit     compare with the 8-bit run instead

Two scores for each reader. "In its row" uses Dihadi's own table code, which was written with Patram's
output in view. "On the page" only asks whether the printed figure appears in any table cell that was
read, so it owes nothing to our code. Only pages both have read are counted.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from orders import FIELDS, READ, compare, printed, read  # noqa: E402

from dihadi.pages import orders  # noqa: E402
from dihadi.patram import Reader  # noqa: E402
from dihadi.table import parse_tables  # noqa: E402

VERSION = "2.159.2"
# A general vision-language model of about Patram's size, for a third opinion. It was not trained on Patram's prompt, so it
# is asked for the same thing in full.
OTHERS = {"qwen": dict(model="Qwen/Qwen3-VL-8B-Instruct", revision="0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"),
          "qwen25": dict(model="Qwen/Qwen2.5-VL-7B-Instruct", revision="cc594898137f460bfe9f0759e9844b3ce807cfb5")}
IN_FULL = "Extract all text from this page. Write every table as an HTML table, with rowspan and colspan where cells are merged. Copy all figures exactly as printed."
# Qwen3-VL also has a short prompt it was trained on for whole pages, given in its makers' notebook (cookbooks/document_parsing.ipynb).
OTHERS["qwen_own"] = OTHERS["qwen"]
OWN = "qwenvl html"


class Other(Reader):
    """The same door, with the prompt written out in full, or with the model's own prompt."""

    def __init__(self, *a, own: bool = False, **kw):
        super().__init__(*a, **kw)
        self.prompt = OWN if own else IN_FULL

    def ask_many(self, calls, max_new_tokens=2048, tag=""):
        out = super().ask_many([(self.prompt if p == READ else p, im) for p, im in calls], max_new_tokens, tag)
        return [re.sub(r' data-(?:bbox|polygon)="[^"]*"', "", t) for t in out]  # places on the page, which would pass for figures it read


class Docling:
    """Its defaults cannot read Indian letters, so those pages get its model for the script: "devanagari", or "ka" for Kannada."""
    batch, setup = 1, f"docling {VERSION}, defaults for a scanned page"

    def __init__(self, script: str = ""):
        from docling.document_converter import DocumentConverter, ImageFormatOption

        self.reader = DocumentConverter()
        if script:
            from docling.datamodel.base_models import InputFormat
            from docling.datamodel.pipeline_options import PdfPipelineOptions, RapidOcrOptions

            how = ImageFormatOption(pipeline_options=PdfPipelineOptions(ocr_options=RapidOcrOptions(lang=[script])))
            self.reader = DocumentConverter(format_options={InputFormat.IMAGE: how})
            self.setup = f"docling {VERSION}, RapidOCR {script}"

    def __call__(self, calls, n):
        import io

        from docling.datamodel.base_models import DocumentStream

        out = []
        for _, image in calls:
            d = self.reader.convert(DocumentStream(name="page.jpg", stream=io.BytesIO(image))).document
            parts = [x.export_to_html(d) if hasattr(x, "export_to_html") and type(x).__name__ == "TableItem" else getattr(x, "text", "") for x, _ in d.iterate_items()]
            out.append(("\n\n".join(p for p in parts if p), 0, 0))
        return out


def figures(text: str) -> set[float]:
    cells = [c for t in parse_tables(text) for row in t.body for c in row]
    return {float(m.replace(",", "")) for c in cells for m in re.findall(r"\d[\d,]*(?:\.\d+)?", str(c)) if m.replace(",", "")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--name", help="Patram's recording file, when it is not the published model at full precision")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    a = ap.parse_args()
    readers = {"Docling": Reader(a.recordings, Docling() if a.live else None, model="docling", revision=VERSION), "Patram 1.5": Reader(a.recordings, None, name=a.name)}
    facts = json.loads((ROOT / "data/labels/facts.json").read_text())
    on_page = 0
    tot, row, page, n, worst = 0, dict.fromkeys(readers, 0), dict.fromkeys(readers, 0), 0, []
    for o in orders():
        whole = {name: read(o, rd) for name, rd in readers.items()}
        for p in o["pages"]:
            fs = [f for f in facts if f["doc"] == o["id"] and f["page"] == p]
            got = {name: w[p] for name, w in whole.items() if p in w}
            if a.live:
                print(o["id"], p, flush=True)
            if len(got) < len(readers) or not fs:
                continue
            n, want = n + 1, [v for f in fs for v in printed(f)]
            tot, on_page, marks = tot + sum(f[k] is not None for f in fs for k in FIELDS), on_page + len(want), {}
            for name, page_ in got.items():
                r = compare(fs, page_.rates)[0]
                s = sum(v in figures(page_.text) for v in want)
                row[name], page[name], marks[name] = row[name] + r, page[name] + s, s
            worst.append((marks["Docling"] - marks["Patram 1.5"], o["id"], p, len(want), marks))
    if a.live:
        for m in json.loads((ROOT / "data/altered/altered.json").read_text()):
            readers["Docling"].ask(READ, (ROOT / "data/altered" / m["file"]).read_bytes(), 6000, "altered")
    if not tot:
        return print("No page has been read by both yet.")
    print(f"{tot} labelled figures on {n} pages read by both, {on_page} of them printed there (the rest follow from others)\n{'':14}{'in its row':>12}{'on the page':>13}")
    for name in readers:
        print(f"{name:14}{100 * row[name] / tot:11.1f}%{100 * page[name] / on_page:12.1f}%   ({on_page - page[name]} missing or misread)")
    print("Pages where they differ, by figures found on the page:")
    for d, i, p, w, m in sorted(worst):
        if d:
            print(f"  {i} p{p}: Patram {m['Patram 1.5']}, Docling {m['Docling']}, of {w}")
    (ROOT / f"results/rival{'_' + a.name if a.name else ''}.json").write_text(json.dumps(dict(pages=n, figures=tot, printed=on_page, in_its_row=row, on_the_page=page), indent=1))


if __name__ == "__main__":
    main()
