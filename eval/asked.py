"""Is a question understood? 150 ordinary questions in Hindi, Hinglish and English.

They were written and labelled by another AI model that had not seen the code or its word lists.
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
FROZEN = "2b964af"
TODAY = dt.date(2026, 12, 24)


def understand(blind: bool):
    if not blind:
        sys.path.insert(0, str(ROOT))
        from dihadi.ask import understand
        return understand
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "then").mkdir()
    (d / "then/__init__.py").write_text("")
    for f in ("ask", "languages"):
        (d / f"then/{f}.py").write_bytes(subprocess.run(["git", "show", f"{FROZEN}:dihadi/{f}.py"], cwd=ROOT, capture_output=True, check=True).stdout)
    sys.path.insert(0, str(d))
    return importlib.import_module("then.ask").understand


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blind", action="store_true")
    ap.add_argument("--show", type=int, default=0, help="how many of the rest to print")
    a = ap.parse_args()
    read, out, rest = understand(a.blind), Counter(), []
    lines = [l.split("\t") for l in (ROOT / "data/questions/asked.tsv").read_text(encoding="utf-8").splitlines()]
    for lang, q, state, grade, pay, period in lines:
        x = read(q, TODAY)
        got = [x.state or "-", x.category or "-", "ASK" if x.unclear_pay else f"{x.paid:.10g}" if x.paid else "-", x.period if x.paid else "-"]
        want = [state, got[1] if grade.endswith("?") else grade, "-" if pay == "-" else pay if pay == "ASK" else f"{float(pay):.10g}", period]
        # Left open: the page asks. A rate shown without the pay that was given is not wrong, but the pay is lost, so it counts as neither.
        wrong = [g != w and g not in ("-", "ASK") for g, w in zip(got, want)]
        kind = "understood" if got == want else "misread" if any(wrong) else "asked for a detail"
        out[lang, kind] += 1
        if kind != "understood":
            rest.append((kind, q, "expected " + " ".join(want), "got " + " ".join(got)))
    names = dict(hi="Hindi", hin="Hinglish", en="English")
    print(("Blind, with the code of commit " + FROZEN if a.blind else "Today's rules") + f": {len(lines)} questions\n")
    for k in names:
        print(f"  {names[k]:9}" + "   ".join(f"{w} {out[k, w]:3}" for w in ("understood", "asked for a detail", "misread")))
    total = {w: sum(v for (_, x), v in out.items() if x == w) for w in ("understood", "asked for a detail", "misread")}
    print("  All      " + "   ".join(f"{w} {v:3}" for w, v in total.items()))
    for r in sorted(rest, reverse=True)[:a.show]:
        print("   ", " | ".join(r))
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / f"results/asked{'_blind' if a.blind else ''}.json").write_text(json.dumps(total, indent=1))


if __name__ == "__main__":
    main()
