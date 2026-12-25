"""How well are orders read that were not used while the table code was written?

The labels were made and committed before any reader saw these pages. The blind scores use the code exactly as it
stood before those pages were scored: commit 2647487 for the English orders, 0abeda7 for the Hindi ones, whose
code was written on Haryana, Uttar Pradesh and Jharkhand only. The rules were then corrected on all of these, and
tested blind a second time on three more orders, with commit 28f36b3, and a third time on two more, with b4877e0, when
Patram's own list had been added for pages the rules cannot place. The fourth test is nine orders
from 2026 with commit 3d54368. Orders found at the same time that list trades instead of worker classes (Kerala,
Tamil Nadu, Himachal Pradesh) were left out, before any was read. Every later score is not blind.
The fifth test is fourteen orders found, chosen and labelled by an AI model that had not seen the code or any result.
They were put into two groups before a reader saw them: orders of a kind the code had never met, and other issues of known ones.

  python eval/unseen.py --blind    the blind scores, with the old code taken from the repository's history
  python eval/unseen.py            the code as it is now
  python eval/unseen.py --live     read the pages now
"""
from __future__ import annotations

import argparse
import inspect
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).parents[1]
READ = "Extract all text from this page."
BLIND = {"english": "2647487", "hindi": "0abeda7", "new layout": "28f36b3", "next issue": "28f36b3", "third": "b4877e0",
         "known again": "3d54368", "fourth": "3d54368",
         "fifth": "c7bc35a", "fifth-known": "c7bc35a"}
FIELDS = ("base", "da", "month", "day")
SETS = {"english": "English orders", "hindi work": "Hindi orders the code was written on", "hindi": "Hindi orders kept apart",
        "new layout": "Second test: states and layouts new to the corrected code", "next issue": "Second test: the next issue of orders it knows",
        "third": "Third test: new layouts, with Patram's own list where the rules find nothing",
        "known again": "Fourth test: 2026 orders of six states it knows, some with a new layout", "fourth": "Fourth test: orders in Marathi and Kannada",
        "fifth": "Fifth test: states and kinds of order not seen before", "fifth-known": "Fifth test: other issues of orders from states it knows"}


def norm(s: str) -> str:
    return "".join(ch for ch in (s or "").lower() if ch.isalnum())


def fits(f: dict, r) -> bool:
    """Same worker, same start date, same area, and the kind of work if the label names one. A | divides two names of one area."""
    where = any(z == r.zone or not z.isascii() and norm(z) in norm(r.zone) for z in f["zone"].split("|"))
    return r.category == f["category"] and r.effective == f["effective"] and where and norm(f["scope"]) in norm(r.scope)


def compare(facts: list[dict], rates: list) -> tuple[int, int, int, list]:
    right = total = 0
    wrong, used = [], set()
    for f in facts:
        got = [(i, r) for i, r in enumerate(rates) if i not in used and fits(f, r)]
        i, r = min(got, key=lambda g: sum(f[k] is not None and getattr(g[1], k) != f[k] for k in FIELDS), default=(None, None))
        used.add(i)
        for k in FIELDS:
            if f[k] is not None:
                total += 1
                v = getattr(r, k) if r else None
                right += v == f[k]
                if v != f[k]:
                    wrong.append((f["doc"], f["page"], f["category"], f["zone"], f["effective"], k, f[k], v))
    return right, total, sum(i not in used for i in range(len(rates))), wrong


def compare_loosely(facts: list[dict], rows: list[tuple[str, set]]) -> int:
    """Figures found on a row for the right worker class. The column, area, kind of work and date are all ignored,
    so a reader loses nothing for leaving out a date the page does not print. One printed row can answer for one label."""
    want = [{f[k] for k in FIELDS if f[k] is not None} for f in facts]
    pairs = sorted((len(w - v), i, j) for i, (f, w) in enumerate(zip(facts, want)) for j, (c, v) in enumerate(rows) if c == f["category"])
    done, used, right = set(), set(), 0
    for miss, i, j in pairs:
        if i not in done and j not in used:
            done.add(i)
            used.add(j)
            right += sum(facts[i][k] in rows[j][1] for k in FIELDS if facts[i][k] is not None)
    return right


def same(f: dict, g) -> bool:
    """The wage shown is a printed total for this class of worker. A daily rate may differ in its paise."""
    return f["category"].split()[0] == g.category.split()[0] and all(
        getattr(g, k) is None or f[k] is None or abs(getattr(g, k) - f[k]) < (1 if k == "day" else 0.01) for k in ("month", "day"))


def figures(text: str) -> set[float]:
    import re

    return {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text) if x.replace(",", "")}


def blind(reader: str, show: int) -> int:
    bad = 0
    for s, commit in BLIND.items():
        with tempfile.TemporaryDirectory() as d:
            old = subprocess.run(["git", "-C", str(ROOT), "archive", commit, "dihadi"], capture_output=True)
            if old.returncode:
                print(f"{SETS[s]}: commit {commit} is not in this copy. Clone with full history to replay it.")
                bad = 1
                continue
            subprocess.run(["tar", "-x", "-C", d], input=old.stdout, check=True)
            print(f"\nBlind, with the code of commit {commit}", flush=True)
            bad |= subprocess.run([sys.executable, __file__, "--set", s, "--code", d, "--reader", reader, "--show", str(show), "--save", f"unseen_blind_{s.replace(' ', '_')}" + (f"_{reader}" if reader != "patram" else "")]).returncode
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blind", action="store_true", help="replay the two blind scores")
    ap.add_argument("--save", help="name of the results file")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--recordings", default=str(ROOT / "recordings"))
    ap.add_argument("--reader", choices=["patram", "docling", "qwen", "qwen_own", "qwen25"], default="patram")
    ap.add_argument("--code", default=str(ROOT))
    ap.add_argument("--set", choices=list(SETS))
    ap.add_argument("--show", type=int, default=12, help="how many misses to print")
    a = ap.parse_args()
    if a.blind:
        sys.exit(blind(a.reader, a.show))
    sys.path.insert(0, a.code)
    from dihadi import pages
    from dihadi.patram import NotRecorded, Reader
    from dihadi.whole import read_order

    pages.ORDERS = ROOT / "data/orders"
    orders = [o for o in json.loads((ROOT / "data/orders/unseen.json").read_text()) if a.set in (None, o["set"])]
    facts = json.loads((ROOT / "data/labels/unseen.json").read_text(encoding="utf-8"))
    backend, known, hindi, kannada = None, {}, None, None
    if a.reader == "docling":
        sys.path.append(str(ROOT / "eval"))
        from rival import VERSION, Docling

        known = dict(model="docling", revision=VERSION)
        backend = Docling() if a.live else None
        hindi = Reader(a.recordings, Docling("devanagari") if a.live else None, model="docling-hindi", revision=VERSION)
        kannada = Reader(a.recordings, Docling("ka") if a.live else None, model="docling-kannada", revision=VERSION)
    elif a.live:
        from dihadi.live import connect

        backend = connect()
    reader = Reader(a.recordings, backend, **known)
    if a.reader.startswith("qwen"):
        sys.path.append(str(ROOT / "eval"))
        from rival import OTHERS, Other

        reader = Other(a.recordings, backend, own=a.reader == "qwen_own", **OTHERS[a.reader])
    of = lambda o: reader if not hindi else kannada if o.get("script") == "ka" else hindi if o["set"].startswith("hindi") or "script" in o else reader  # noqa: E731
    for rd in [reader, hindi, kannada] if hindi else [reader]:
        if a.live:
            if rd is reader and a.reader == "patram":
                from dihadi.second import ASK as LIST

                rd.ask_many([(LIST, pages.picture(o["id"], p, ROOT / "data/pages")) for o in orders for p in o["pages"]], 6000, "flat")
            rd.ask_many([(READ, pages.picture(o["id"], p, ROOT / "data/pages")) for o in orders if of(o) is rd for p in o["pages"] + o["also"]], 6000, "unseen")
        rd.backend = None

    out = {}
    for s, title in SETS.items():
        R = T = X = P = N = L = W = G = missing = 0
        lines, bad = [], []
        for o in orders:
            if o["set"] != s:
                continue

            def ask(p):
                try:
                    return of(o).ask(READ, pages.picture(o["id"], p, ROOT / "data/pages", replay=True), 6000)
                except NotRecorded:
                    return None
            more = {}
            if a.reader == "patram" and "again" in inspect.signature(read_order).parameters:
                from dihadi.second import ASK

                more["again"] = lambda p: reader.ask(ASK, pages.picture(o["id"], p, ROOT / "data/pages", replay=True), 6000)
            got = read_order(o["pages"], ask, pages.length(o["id"]), o["signed"], **more)
            missing += len(o["pages"]) - len(got)
            r = t = x = n = 0
            for p, page in got.items():
                fs = [f for f in facts if f["doc"] == o["id"] and f["page"] == p]
                a1, b1, c1, w = compare(fs, page.rates)
                L += compare_loosely(fs, [(g.category, {getattr(g, k) for k in FIELDS}) for g in page.rates])
                G += len(page.rates)
                W += sum(not any(same(f, g) for f in fs) for g in page.rates)
                seen = figures(page.text)
                n += sum(f[k] in seen for f in fs for k in FIELDS if f[k] is not None)
                r, t, x, bad = r + a1, t + b1, x + c1, bad + w
            if t:
                lines.append(f"  {o['id']:26}{n:5} on the page {r:5} in their row   of {t:4}" + (f"   {x} rows not labelled" if x else ""))
            R, T, X, N, P = R + r, T + t, X + x, N + n, P + len(got)
        if missing:
            print(f"{title}: {missing} pages not read yet")
        if T:
            print(f"\n{title}: {P} pages, {T} labelled figures\n  Read correctly somewhere on the page  {100 * N / T:.1f}%\n  In the right row, column and date     {100 * R / T:.1f}%\n  On a row for the right worker class   {100 * L / T:.1f}%\n  Rows given with a wrong wage          {W} of {G}")
            print("\n".join(lines))
            for w in bad[:a.show]:
                print("     ", *w)
            out[s] = dict(pages=P, figures=T, on_page=N, in_its_row=R, right_worker=L, rows=G, wrong_wage=W, extra=X, wrong=bad)
    if out:
        name = a.save or "unseen" + (f"_{a.reader}" if a.reader != "patram" else "")
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / f"results/{name}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
