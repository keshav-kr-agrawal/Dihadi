"""The test that decided the design: given a perfect table, is Patram better off writing a query than answering?

  python eval/deciding_test.py            replay the recorded answers and print the table
  python eval/deciding_test.py --live     ask the model for whatever is not recorded yet

The first 100 shuffled TableVQA-Bench questions, the only ones prompts were tuned on. The query column
uses the benchmark's own tables, so a misread table cannot be the reason it loses. The tables are laid out by the code of commit bbe4391, taken from the
repository's history, because that is the layout the model was shown.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).parents[1]
CODE = "bbe4391"
if __name__ == "__main__" and "DIHADI_OLD" not in os.environ:  # start again with the old code in front of today's
    with tempfile.TemporaryDirectory() as old:
        got = subprocess.run(["git", "-C", str(ROOT), "archive", CODE, "dihadi"], capture_output=True)
        if got.returncode:
            sys.exit(f"Commit {CODE} is not in this copy. Clone with full history to replay this test.")
        subprocess.run(["tar", "-x", "-C", old], input=got.stdout, check=True)
        sys.exit(subprocess.run([sys.executable, __file__, *sys.argv[1:]], env={**os.environ, "DIHADI_OLD": old}).returncode)
sys.path[:0] = [os.environ.get("DIHADI_OLD", str(ROOT)), str(ROOT / "eval")]
from dihadi import tableqa  # noqa: E402  (before tablevqa, which would load the code as it is now)
from dihadi.patram import Reader  # noqa: E402
from dihadi.table import parse_tables  # noqa: E402

import tablevqa as T  # noqa: E402  isort: skip


def main():
    import pyarrow.parquet as pq

    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--name", default="deciding_test_8bit", help="recording file")
    a = ap.parse_args()
    backend = None
    if a.live:
        from dihadi.live import connect

        backend = connect()
    cache = ROOT / "data/benchmarks"
    xs = T.questions(cache)[:100]
    gold = {(n, r["qa_id"]): r["text_html_table"] for n in T.FILES for r in pq.read_table(cache / f"{n}.parquet", columns=["qa_id", "text_html_table"]).to_pylist()}
    rd, dbs, calls = Reader(ROOT / "recordings", backend, name=a.name), [], []
    for x in xs:
        db = tableqa.load(max(parse_tables(gold[x["set"], x["id"]]), key=lambda t: t.n_rows * t.n_cols))
        kind = "statement" if x["set"] == "vtabfact" else "question"
        dbs.append(db)
        calls.append((T.SQL.format(kind=kind, kind_cap=kind.title(), schema=db.schema(), shape=T.SHAPE[x["set"]], question=x["q"]), None))
    alone = rd.ask_many([(T.ask_text(x, "an image"), x["image"]) for x in xs], 128, "alone")
    code, ran = [], 0
    for x, db, reply, direct in zip(xs, dbs, rd.ask_many(calls, 300, "sql-gold"), alone):
        try:
            got = tableqa.run(db, tableqa.extract_sql(reply))
        except Exception:  # noqa: BLE001 - a query that does not run falls back to the direct answer
            got = []
        ran += bool(got)
        code.append(tableqa.join(got, x["set"]) if got else direct)
    m, n = T.score(xs, alone), T.score(xs, code)
    lo, hi = T.interval(m, n)
    out = dict(setup="Patram 1.5, language weights in 8 bits, CPU", questions=len(xs), alone=sum(m), query=sum(n), gain=sum(n) - sum(m), interval_95=[lo, hi],
               query_fixed=sum(q > p for p, q in zip(m, n)), query_broke=sum(q < p for p, q in zip(m, n)), query_gave_a_result=ran, bar=8)
    (ROOT / "results/deciding_test.json").write_text(json.dumps(out, indent=1))
    print("Deciding test: 100 TableVQA-Bench questions, official scorer, 8-bit weights")
    print(f"  Patram answers from the picture             {out['alone']}")
    print(f"  Patram writes a query over a perfect table  {out['query']}")
    print(f"  Gain {out['gain']:+d} points (95% interval {lo:+.0f} to {hi:+.0f}). Needed +8: {'passed' if out['gain'] >= 8 else 'not passed'}.")
    print(f"  The query fixed {out['query_fixed']} answers and broke {out['query_broke']}.")


if __name__ == "__main__":
    main()
