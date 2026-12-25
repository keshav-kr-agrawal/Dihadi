"""TableVQA-Bench: does Patram answer better when it only reads, and code does the working out?

  python eval/tablevqa.py --n 100              replay the recorded answers and print the table
  python eval/tablevqa.py --n 100 --live       ask the model for whatever is not recorded yet

Three ways of answering the same question from the same picture:
  alone   the picture and the question, with the benchmark's own prompt
  text    Patram reads the table, then answers from its own reading
  code    Patram reads the table, writes one SELECT, and SQLite works out the answer
'code' falls back to 'alone' when there is no table, no query, or no result, and says how often.

The first 100 questions (seed 28) are the deciding test and the only ones prompts may be changed
on. Everything after them is the test set.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import sys
import urllib.request
from collections import Counter

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval/third_party")]
import tablevqa_scorer as official  # noqa: E402

from dihadi import tableqa  # noqa: E402
from dihadi.patram import Reader  # noqa: E402
from dihadi.table import parse_tables  # noqa: E402

REV = "17e291af2b1cbc9340509a0412a6f1c05b0a76b5"
FILES = {"vwtq": "vwtq-00000-of-00001-764eb826ab450a91", "vwtq_syn": "vwtq_syn-00000-of-00001-2daaa7285aca2c1d",
         "vtabfact": "vtabfact-00000-of-00001-ecd1dbae37761ddd", "fintabnetqa": "fintabnetqa-00000-of-00001-c337fe9eb7a70460"}

_WTQ = ("You should answer the question with a single word.\nExample: \nQuestion: what was the only year mr. wu competed in the olympic games?\nAnswer: 2004\n"
        "Question: which township in pope county, arkansas has the least amount of water area?\nAnswer: Freeman\n"
        "If you have multiple answers, please separate them with || marks. Example: Apple||Banana||Tomato\n\n")
_FACT = ("You should only answer true or false.\nExample: \nStatement: the milwaukee buck win 6 game in the 2010 - 11 season\nAnswer: True\n"
         "Statement: only the top team score above the average of 8.8\nAnswer: False\n\n")
_FIN = ("You should answer the question within a single word or few words.\nIf units can be known, the answer should include units such as $, %, million and etc.\n"
        "Example: \nQuestion: What were the total financing originations for the fiscal year ended October 31, 2004?\nAnswer: $3,852 million\n"
        "Question: What is the time period represented in the table?\nAnswer: October 31\n"
        "Question: What was the percentage of net sales for selling, general and administrative expenses in 2006?\nAnswer: 34.2%\n")
ASK = {"vwtq": ("You are asked to answer questions asked on {w}.\n" + _WTQ, "Question"), "vtabfact": ("You are asked to answer whether the statement is True or False based on given {w}\n" + _FACT, "Statement"),
       "fintabnetqa": ("You are asked to answer questions asked on {w}.\n" + _FIN, "Question")}
ASK["vwtq_syn"] = ASK["vwtq"]

READ = "Extract all text from this page."  # a prompt the model was trained on; tables come back as HTML

SQL = """Write one SQLite query that answers the {kind} about the table t.

Examples
Question: how many players scored more than 10 goals?
SQL: SELECT COUNT(*) FROM t WHERE goals > 10
Question: which team is listed after the lions?
SQL: SELECT team FROM t WHERE row_id = (SELECT row_id FROM t WHERE team = 'Lions') + 1
Question: what is the difference in points between the first and last placed team?
SQL: SELECT MAX(points) - MIN(points) FROM t
Question: who has the most wins?
SQL: SELECT player FROM t ORDER BY wins DESC LIMIT 1
Statement: there are 3 more games in may than in june
SQL: SELECT (SELECT COUNT(*) FROM t WHERE month = 'May') - (SELECT COUNT(*) FROM t WHERE month = 'June') = 3
Statement: the match in paris had 2000 people
SQL: SELECT EXISTS (SELECT 1 FROM t WHERE city = 'Paris' AND crowd = 2000)

Table
{schema}

{shape}
{kind_cap}: {question}
SQL:"""
SHAPE = {"vwtq": "Select only the answer. Return only the SQL.", "vtabfact": "The result must be 1 if the statement is true and 0 if it is false. Return only the SQL.",
         "fintabnetqa": "Select only the answer. Return only the SQL."}
SHAPE["vwtq_syn"] = SHAPE["vwtq"]


def questions(cache: pathlib.Path) -> list[dict]:
    import pyarrow.parquet as pq

    cache.mkdir(parents=True, exist_ok=True)
    out = []
    for name, f in FILES.items():
        p = cache / f"{name}.parquet"
        if not p.exists():
            part = p.with_suffix(f".{os.getpid()}")  # evaluate.py runs several steps at once, and each may be the first to need this
            urllib.request.urlretrieve(f"https://huggingface.co/datasets/terryoo/TableVQA-Bench/resolve/{REV}/data/{f}.parquet", part)
            part.replace(p)
        for r in pq.read_table(p, columns=["qa_id", "image", "question", "gt"]).to_pylist():
            out.append(dict(set=name, id=r["qa_id"], image=r["image"]["bytes"], q=r["question"], gt=r["gt"]))
    random.Random(28).shuffle(out)  # so that any first N is a fair mix of the four sets
    return out




def ask_text(x: dict, w: str, table: str = "") -> str:
    head, noun = ASK[x["set"]]
    return head.format(w=w) + (f"Table:\n{table}\n" if table else "") + f"{noun}: {x['q']}\nAnswer:"


def answers(reader: Reader, xs: list[dict]) -> tuple[dict[str, list[str]], Counter, list[dict]]:
    # The picture's own bytes are the recording key, so replay does not depend on an image library.
    out: dict[str, list[str]] = {}
    out["alone"] = reader.ask_many([(ask_text(x, "an image"), x["image"]) for x in xs], 128, "alone")
    html = reader.ask_many([(READ, x["image"]) for x in xs], 4096, "read")
    out["text"] = reader.ask_many([(ask_text(x, "a Table", h), None) for x, h in zip(xs, html)], 128, "text")
    dbs, calls = [], []
    for x, h in zip(xs, html):
        ts = parse_tables(h)
        db = tableqa.load(max(ts, key=lambda t: t.n_rows * t.n_cols)) if ts else None
        dbs.append(db)
        if db:
            kind = "statement" if x["set"] == "vtabfact" else "question"
            calls.append((SQL.format(kind=kind, kind_cap=kind.title(), schema=db.schema(), shape=SHAPE[x["set"]], question=x["q"]), None))
    replies = iter(reader.ask_many(calls, 300, "sql"))
    why, trace, code = Counter(), [], []
    for x, db, alone in zip(xs, dbs, out["alone"]):
        sql, got, reason = None, [], "answered by the query"
        if not db:
            reason = "no table read"
        else:
            sql = tableqa.extract_sql(next(replies))
            if not sql:
                reason = "no query written"
            else:
                try:
                    got = tableqa.run(db, sql)
                    reason = reason if got else "query found nothing"
                except Exception as e:  # noqa: BLE001 - any database error means the same thing here
                    reason = f"query failed: {type(e).__name__}"
        why[reason] += 1
        code.append(tableqa.join(got, x["set"]) if got else alone)
        trace.append(dict(id=x["id"], set=x["set"], q=x["q"], gt=x["gt"], sql=sql, reason=reason, alone=alone, code=code[-1]))
    out["code"] = code
    return out, why, trace


def score(xs: list[dict], preds: list[str]) -> list[int]:
    f = {"vwtq": official.evaluate_wtq, "vwtq_syn": official.evaluate_wtq, "vtabfact": official.evaluate_tabfact, "fintabnetqa": official.evaluate_fintabnet}
    out = []
    for x, p in zip(xs, preds):
        gt = int(x["gt"]) if x["set"] == "vtabfact" else x["gt"]
        try:
            data, _ = f[x["set"]]([dict(pred=p.strip(), gt=gt)], ["accuracy"])
            out.append(int(data[0]["scores"]["accuracy"] or 0))
        except Exception:  # noqa: BLE001 - the official scorer cannot parse it, so it is wrong
            out.append(0)
    return out


def interval(a: list[int], b: list[int], n: int = 4000) -> tuple[float, float]:
    """95% paired bootstrap interval for the gain, in points."""
    r, d = random.Random(0), [y - x for x, y in zip(a, b)]
    g = sorted(100 * sum(r.choices(d, k=len(d))) / len(d) for _ in range(n))
    return g[int(n * 0.025)], g[int(n * 0.975)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--alone", action="store_true", help="only the answers given straight from the picture")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    ap.add_argument("--cache", default=str(ROOT / "data/benchmarks"))
    a = ap.parse_args()
    backend = None
    if a.live:
        from dihadi.live import connect

        backend = connect()
        backend.batch = min(backend.batch, 4)  # the server stopped once on eight of these at a time
    xs = questions(pathlib.Path(a.cache))[a.start:a.start + a.n]
    if a.alone:
        rd, m = Reader(a.recordings, backend), []
        for i in range(0, len(xs), 40):
            part = xs[i:i + 40]
            m += score(part, rd.ask_many([(ask_text(x, "an image"), x["image"]) for x in part], 128, "alone"))
            if a.live:
                print(f"{i + len(part)} of {len(xs)}", flush=True)
        print(f"Patram alone on questions {a.start + 1} to {a.start + len(xs)} of 1,500: {100 * sum(m) / len(m):.1f}% right, official scorer")
        for s in FILES:
            b = [v for v, x in zip(m, xs) if x["set"] == s]
            print(f"  {s:12}{100 * sum(b) / max(len(b), 1):6.1f}%  of {len(b)}")
        (ROOT / f"results/tablevqa_alone_{a.start}_{len(xs)}.json").write_text(json.dumps(dict(n=len(xs), right=sum(m))))
        return
    preds, why, trace = answers(Reader(a.recordings, backend), xs)
    marks = {k: score(xs, v) for k, v in preds.items()}
    names = {"alone": "Patram alone", "text": "Patram reads, then answers from its reading", "code": "Patram reads, code works it out"}
    sets = ["vwtq", "vwtq_syn", "vtabfact", "fintabnetqa"]
    print(f"\nTableVQA-Bench, questions {a.start + 1} to {a.start + len(xs)} of 1,500, official scorer")
    print(f"{'':46}{'all':>7}" + "".join(f"{s:>13}" for s in sets))
    for k, m in marks.items():
        by = [[v for v, x in zip(m, xs) if x["set"] == s] for s in sets]
        print(f"{names[k]:46}{100 * sum(m) / len(m):7.1f}" + "".join(f"{100 * sum(b) / len(b):13.1f}" if b else f"{'-':>13}" for b in by))
    lo, hi = interval(marks["alone"], marks["code"])
    gain = 100 * (sum(marks["code"]) - sum(marks["alone"])) / len(xs)
    print(f"\nGain from code: {gain:+.1f} points (95% interval {lo:+.1f} to {hi:+.1f})")
    print("How the code answers came about:", dict(why))
    if a.start == 0 and a.n == 100:
        print("The plan's bar is +8 points:", "passed" if gain >= 8 else "not passed, so the claim changes and the product stays")
    p = ROOT / "results"
    p.mkdir(exist_ok=True)
    (p / f"tablevqa_{a.start}_{len(xs)}.json").write_text(json.dumps(dict(marks={k: sum(m) for k, m in marks.items()}, n=len(xs), gain=gain, interval=[lo, hi], why=why, rows=[dict(t, **{f"ok_{k}": m[i] for k, m in marks.items()}) for i, t in enumerate(trace)]), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
