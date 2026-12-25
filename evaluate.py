"""Prints every table in the write-up and the README from recorded readings. No GPU needed, about two minutes.
The first run also downloads TableVQA-Bench, about 140 MB.

  python evaluate.py                            the published model
  python evaluate.py --name Patram1.5-7B-8bit   the 8-bit run on a CPU
"""
import argparse
import os
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", help="recording file, when it is not the published model at full precision")
    a = ap.parse_args()
    name = ["--name", a.name] if a.name else []
    steps = [
        ("Reading the figures on real orders", ["eval/orders.py", *name]),
        ("Orders the code had never seen: blind", ["eval/unseen.py", "--blind", "--show", "0"]),
        ("The same orders with Docling: blind", ["eval/unseen.py", "--blind", "--show", "0", "--reader", "docling"]),
        ("The same orders with Qwen3-VL 8B: blind", ["eval/unseen.py", "--blind", "--show", "0", "--reader", "qwen"]),
        ("Qwen3-VL with its makers' own prompt", ["eval/qwen_prompts.py"]),
        ("The same orders after the code was corrected: not blind", ["eval/unseen.py", "--show", "0"]),
        ("The blind scores added up, and split into known and new layouts", ["eval/layouts.py"]),
        ("Unseen orders, listed by Patram itself", ["eval/flat.py"]),
        ("A second look by Patram at every wage given in the blind tests", ["eval/second_look.py"]),
        ("Marathi and Kannada pages in three strips", ["eval/pieces.py"]),
        ("The fifth test's new states in three strips", ["eval/pieces.py", "--set", "fifth"]),
        ("Patram and Docling on the same pages", ["eval/rival.py", *name]),
        ("Figures read, with a plain OCR program beside them", ["eval/plain_ocr.py"]),
        ("Real scans and typed pages apart, with the PDF's own text beside the readers", ["eval/text_layer.py"]),
        ("Altered scans, first run", ["eval/altered_pages.py", "--first"]),
        ("Altered scans, after the fix", ["eval/altered_pages.py", *name]),
        ("Altered scans, read by Docling", ["eval/altered_pages.py", "--reader", "docling"]),
        ("Every possible single-digit change, on the labels", ["eval/altered_digits.py"]),
        ("Is the right cell marked?", ["eval/marks.py"]),
        ("Labels made twice", ["eval/labels_twice.py"]),
        ("Outside questions: blind", ["eval/asked.py", "--blind"]),
        ("Outside questions with today's rules: not blind", ["eval/asked.py"]),
        ("Our questions, from Patram's readings", ["eval/questions.py", "--from", "patram", *name]),
        ("Our questions, from hand-made labels", ["eval/questions.py", "--from", "labels"]),
        ("Questions on the states added later", ["eval/questions.py", "--later"]),
        ("Dihadi against asking Patram directly", ["eval/direct.py"]),
        ("Ways of reading a page", ["eval/ways.py"]),
        ("The same pages and copies with Docling", ["eval/ways.py", "--reader", "docling"]),
        ("The same copies with Qwen3-VL 8B", ["eval/ways.py", "--reader", "qwen"]),
        ("Finding the right order", ["eval/search.py"]),
        ("TAT-DQA, a public benchmark: finding the page, and answering from it", ["eval/find_page.py"]),
        ("TableVQA-Bench, a public benchmark: all 1,500 questions", ["eval/tablevqa.py", "--n", "1500", "--alone"]),
        ("Its first 100 questions, three ways of answering", ["eval/tablevqa.py"]),
        *[(f"The same benchmark, answered from Patram's reading and from Docling's, first {n}", ["eval/readers.py", "--n", str(n)]) for n in (100, 200, 300, 500)],
        ("Should Patram write queries?", ["eval/deciding_test.py"]),
    ]
    run = lambda cmd: subprocess.run([sys.executable, *cmd], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})  # noqa: E731
    failed = []
    with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        for (title, _), p in zip(steps, pool.map(run, [cmd for _, cmd in steps])):
            print(f"\n\n=== {title}\n\n{p.stdout}", end="", flush=True)
            if p.returncode:
                failed.append(title)
    print("\n\nEvery table printed." if not failed else f"\n\nNot printed: {', '.join(failed)}")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
