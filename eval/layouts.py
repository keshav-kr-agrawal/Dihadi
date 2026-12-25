"""The blind scores of eval/unseen.py, split by whether the order's layout was already known, and with the rows that got a wrong wage.

A layout counts as known when the code had been written on another issue of the same order that looks the same. Delhi's
order of October 2018 lists its rates differently from the later ones, so it counts as new.
"""
import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).parents[1]
KNOWN = {"delhi_2019-10", "assam_2024-12", "meghalaya_2025-04"}
FIELDS = ("base", "da", "month", "day")


def main():
    labels = json.loads((ROOT / "data/labels/unseen.json").read_text(encoding="utf-8"))
    orders = {(o["id"], o["set"]): o for o in json.loads((ROOT / "data/orders/unseen.json").read_text(encoding="utf-8"))}
    print("Three blind tests together, every order\n")
    print(f"  {'':9}{'known layouts, placed':>26}{'new layouts, placed':>26}{'rows with a wrong wage':>26}")
    for reader, tail in (("Patram", ""), ("Docling", "_docling")):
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
