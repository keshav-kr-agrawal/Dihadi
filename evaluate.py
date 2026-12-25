"""Prints every table in the write-up from recorded readings. No GPU needed.

  python evaluate.py                            the published model
  python evaluate.py --name Patram1.5-7B-8bit   the 8-bit run on a CPU
"""
import argparse
import pathlib
import subprocess
import sys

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
        ("The same orders after the code was corrected: not blind", ["eval/unseen.py", "--show", "0"]),
        ("Unseen orders, listed by Patram itself", ["eval/flat.py"]),
        ("Patram and Docling on the same pages", ["eval/rival.py", *name]),
        ("Altered scans", ["eval/altered_pages.py", *name]),
        ("Every possible single-digit change, on the labels", ["eval/altered_digits.py"]),
        ("Worker questions, from Patram's readings", ["eval/questions.py", "--from", "patram", *name]),
        ("Worker questions, from hand-made labels", ["eval/questions.py", "--from", "labels"]),
        ("Dihadi against asking Patram directly", ["eval/direct.py"]),
        ("Ways of reading a page", ["eval/ways.py"]),
        ("The same pages and copies with Docling", ["eval/ways.py", "--reader", "docling"]),
        ("Finding the right order", ["eval/search.py"]),
        ("TableVQA-Bench, a public benchmark: all 1,500 questions", ["eval/tablevqa.py", "--n", "1500", "--alone"]),
        ("Its first 100 questions, three ways of answering", ["eval/tablevqa.py"]),
        ("The same benchmark, answered from Patram's reading and from Docling's", ["eval/readers.py", "--n", "300"]),
        ("Should Patram write queries?", ["eval/deciding_test.py"]),
    ]
    failed = []
    for title, cmd in steps:
        print(f"\n\n=== {title}\n", flush=True)
        if subprocess.run([sys.executable, *cmd], cwd=ROOT).returncode:
            failed.append(title)
    print("\n\nEvery table printed." if not failed else f"\n\nNot printed: {', '.join(failed)}")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
