"""A second reader for an order nobody has checked: Docling reads the same page, and a rate is vouched for only when both agree.

Two readers that work differently seldom make the same mistake. In the blind tests 12 of the 290 wages this let through were wrong
amounts, against 42 of 265 when Patram was asked a second time. It does not check the area or the start date (eval/second_look.py).

Docling is best kept in an environment of its own, because it wants other versions of the same libraries:

  python -m venv docling && docling/bin/pip install docling==2.159.2 rapidocr==3.10.1 onnxruntime==1.32.0
  export DIHADI_DOCLING=docling/bin/python
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

VERSION = "2.159.2"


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
        from docling.datamodel.base_models import DocumentStream

        out = []
        for _, image in calls:
            d = self.reader.convert(DocumentStream(name="page.jpg", stream=io.BytesIO(image))).document
            parts = [x.export_to_html(d) if hasattr(x, "export_to_html") and type(x).__name__ == "TableItem" else getattr(x, "text", "") for x, _ in d.iterate_items()]
            out.append(("\n\n".join(p for p in parts if p), 0, 0))
        return out


def script_of(text: str) -> str:
    """The letters a page is in, going by what Patram read."""
    return "ka" if len(re.findall("[\u0c80-\u0cff]", text)) > 100 else "devanagari" if len(re.findall("[\u0900-\u097f]", text)) > 100 else ""


def second_reader():
    """Turns pictures into Docling's text, here or in the environment DIHADI_DOCLING names. None when Docling is not installed."""
    python = os.environ.get("DIHADI_DOCLING") or (sys.executable if importlib.util.find_spec("docling") else None)
    if not python:
        return None

    def read(images: list[bytes], script: str) -> list[str]:
        with tempfile.TemporaryDirectory() as d:
            files = [pathlib.Path(d, f"{i}.png") for i in range(len(images))]
            for f, im in zip(files, images):
                f.write_bytes(im)
            out = pathlib.Path(d, "said.json")
            subprocess.run([python, __file__, script or "-", out, *files], check=True, stdout=subprocess.DEVNULL)
            return json.loads(out.read_text(encoding="utf-8"))
    return read


def wages(rates) -> set[tuple]:
    return {(r.category.split()[0], v) for r in rates for v in (r.day, r.month) if v}


def agrees(rate: dict, theirs) -> bool:
    """Docling's text puts every wage of this rate beside the same class of worker."""
    have = wages(theirs)
    return all((rate["category"].split()[0], rate[k]) in have for k in ("day", "month") if rate[k])


if __name__ == "__main__":
    script, out, *files = sys.argv[1:]
    said = Docling("" if script == "-" else script)([("", pathlib.Path(f).read_bytes()) for f in files], 0)
    pathlib.Path(out).write_text(json.dumps([t for t, _, _ in said]), encoding="utf-8")
