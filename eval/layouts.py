"""The blind scores of eval/unseen.py added up: all five tests, then the first three split by whether the layout was already known.

The fourth test is not split, because nobody wrote down which of its layouts looked known before its scores were seen.

A layout counts as known when the code had been written on another issue of the same order that looks the same. Delhi's
order of October 2018 lists its rates differently from the later ones, so it counts as new.
"""
import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).parents[1]
KNOWN = {"delhi_2019-10", "assam_2024-12", "meghalaya_2025-04"}
FIELDS = ("base", "da", "month", "day")
FOUR = ("english", "hindi", "new_layout", "next_issue", "third", "known_again", "fourth")
GROUPS = (("Five blind tests together, every order", (*FOUR, "fifth", "fifth-known"), 2056), ("The first four", FOUR, 1405),
          ("The fifth, after learning from the first four: states and kinds of order not seen before", ("fifth",), 299),
          ("The fifth: other issues of orders from states it knows", ("fifth-known",), 352))
READERS = (("Patram", ""), ("Docling", "_docling"), ("Qwen3-VL", "_qwen"))


def main():
    labels = json.loads((ROOT / "data/labels/unseen.json").read_text(encoding="utf-8"))
    orders = {(o["id"], o["set"]): o for o in json.loads((ROOT / "data/orders/unseen.json").read_text(encoding="utf-8"))}
    of = lambda a, b: f"{a} of {b}, {100 * a / b:.1f}%"  # noqa: E731
    out = {}
    for title, sets, total in GROUPS:
        print(f"{title}\n\n  {'':9}{'figures read':>26}{'placed right':>26}{'rows with a wrong wage':>26}")
        for reader, tail in READERS:
            files = [ROOT / f"results/unseen_blind_{s}{tail}.json" for s in sets]
            if not all(f.exists() for f in files):
                print(f"  {reader:9} not read yet")
                continue
            rs = [r for f in files for r in json.loads(f.read_text(encoding="utf-8")).values()]
            t = {k: sum(r[k] for r in rs) for k in ("figures", "on_page", "in_its_row", "right_worker", "rows", "wrong_wage")}
            assert t["figures"] == total, t
            out.setdefault(title, {})[reader] = t
            print(f"  {reader:9}{of(t['on_page'], t['figures']):>26}{of(t['in_its_row'], t['figures']):>26}{of(t['wrong_wage'], t['rows']):>26}")
        print()
    (ROOT / "results/blind.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("The first three, by layout\n")
    print(f"  {'':9}{'known layouts, placed':>26}{'new layouts, placed':>26}{'rows with a wrong wage':>26}")
    for reader, tail in READERS:
        got = {True: [0, 0], False: [0, 0]}
        rows = wrong = 0
        for s in ("english", "hindi", "new layout", "next issue", "third"):
            r = json.loads((ROOT / f"results/unseen_blind_{s.replace(' ', '_')}{tail}.json").read_text(encoding="utf-8"))[s]
            rows, wrong = rows + r["rows"], wrong + r["wrong_wage"]
            missed, total = collections.Counter(w[0] for w in r["wrong"]), collections.Counter()
            for f in labels:
                if (o := orders.get((f["doc"], s))) and f["page"] in o["pages"]:
                    total[f["doc"]] += sum(f[k] is not None for k in FIELDS)
            assert sum(total.values()) == r["figures"], (s, total, r["figures"])
            for d, n in total.items():
                k = got[d in KNOWN or s == "next issue"]
                k[0], k[1] = k[0] + n - missed[d], k[1] + n
        cell = lambda g: f"{g[0]} of {g[1]}, {100 * g[0] / g[1]:.1f}%"  # noqa: E731
        print(f"  {reader:9}{cell(got[True]):>26}{cell(got[False]):>26}{f'{wrong} of {rows}':>26}")


if __name__ == "__main__":
    main()
