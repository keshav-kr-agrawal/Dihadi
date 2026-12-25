"""Is a question understood? 390 ordinary questions in Hindi, Hinglish and English, in three rounds.

They were written and labelled by an AI model that had not seen the code or its word lists. The second round was written
after the rules were corrected on the first, and the third, with many dates and denials, after they were corrected on both.
A question counts as misread only when something is taken wrongly. Leaving a thing open makes the page ask, which is safe.

  python eval/asked.py             today's rules        python eval/asked.py --blind     the rules as they were at the first run
"""
import argparse
import datetime as dt
import importlib
import json
import pathlib
import subprocess
import sys
import tempfile
from collections import Counter

ROOT = pathlib.Path(__file__).parents[1]
ROUNDS = [("asked.tsv", "2b964af"), ("asked_2.tsv", "0a6d236"), ("asked_3.tsv", "d2eb231")]  # the questions, and the code they were first run on
KINDS = "understood", "asked for a detail", "misread"
TODAY = dt.date(2026, 12, 24)
# The questions about a day in the past, and the month asked about; every other question is about today. The date was not
# scored at first. A judge's test showed that "since January 2023" was read as January 2023, so it was added afterwards.
PAST = {"2022 में मैं दिल्ली में पेंटर": "2022-12", "2021 me bhopal": "2021-12", "in 2020 i was working": "2020-12", "pichle mahine 26 din": "2026-11"}


def understand(commit: str | None):
    if not commit:
        sys.path.insert(0, str(ROOT))
        from dihadi.ask import understand
        return understand
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "then").mkdir()
    (d / "then/__init__.py").write_text("")
    for f in ("ask", "languages"):
        (d / f"then/{f}.py").write_bytes(subprocess.run(["git", "show", f"{commit}:dihadi/{f}.py"], cwd=ROOT, capture_output=True, check=True).stdout)
    sys.path.insert(0, str(d))
    for m in ("then", "then.ask", "then.languages"):
        sys.modules.pop(m, None)
    return importlib.import_module("then.ask").understand


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blind", action="store_true")
    ap.add_argument("--show", type=int, default=0, help="how many of the rest to print")
    a = ap.parse_args()
    saved = {}
    for n, (file, commit) in enumerate(ROUNDS, 1):
        read, out, rest = understand(commit if a.blind else None), Counter(), []
        lines = [l.split("\t") for l in (ROOT / "data/questions" / file).read_text(encoding="utf-8").splitlines()]
        for lang, q, state, grade, pay, period, *month in lines:
            x = read(q, TODAY)
            got = [x.state or "-", x.category or "-", "ASK" if x.unclear_pay else f"{x.paid:.10g}" if x.paid else "-", x.period if x.paid else "-"]
            want = [state, got[1] if grade.endswith("?") else grade, "-" if pay == "-" else pay if pay == "ASK" else f"{float(pay):.10g}", period]
            got.append(str(x.on)[:7])
            month = [m for m in month if m != "-"] or [m for k, m in PAST.items() if q.startswith(k)]
            want.append(month[0] if month else str(TODAY)[:7])
            wrong = [g != w and g not in ("-", "ASK") for g, w in zip(got, want)]
            kind = KINDS[0] if got == want else KINDS[2] if any(wrong) else KINDS[1]
            out[lang, kind] += 1
            if kind != KINDS[0]:
                rest.append((kind, q, "expected " + " ".join(want), "got " + " ".join(got)))
        print(f"Round {n}, {len(lines)} questions, " + (f"blind, with the code of commit {commit}" if a.blind else "with today's rules"))
        total = {w: sum(v for (_, x), v in out.items() if x == w) for w in KINDS}
        for k, name in dict(hi="Hindi", hin="Hinglish", en="English").items():
            print(f"  {name:9}" + "   ".join(f"{w} {out[k, w]:3}" for w in KINDS))
        print("  All      " + "   ".join(f"{w} {v:3}" for w, v in total.items()))
        for r in sorted(rest, reverse=True)[:a.show]:
            print("   ", " | ".join(r))
        saved[file] = total
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / f"results/asked{'_blind' if a.blind else ''}.json").write_text(json.dumps(saved, indent=1))


if __name__ == "__main__":
    main()
