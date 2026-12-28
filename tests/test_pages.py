"""The page counts kept beside the orders are those of the PDFs, where the PDF is here (the zip leaves them out)."""
import json
import pathlib

from dihadi import pages


def test_kept_page_counts_match_the_pdfs():
    import pymupdf

    kept = json.loads((pages.ORDERS / "lengths.json").read_text(encoding="utf-8"))
    assert {o["id"] for o in pages.orders()} <= set(kept)
    for f in pathlib.Path(pages.ORDERS).glob("*.pdf"):
        with pymupdf.open(f) as d:
            assert kept[f.stem] == len(d), f.name
