"""Are the labels right? 14 pages, drawn at random from different orders, were labelled a second time.

  python eval/labels_twice.py

The second labeller was an AI model working from the pictures alone, without our labels, code or readings. Each daily and
monthly wage in our labels is looked up in its row for the same worker.
"""
import json
import pathlib
import re

LABELS = pathlib.Path(__file__).parents[1] / "data/labels"


def worker(s: str) -> str:
    s = re.sub(r"[^a-z]", "", s.lower())
    return next((g for g in ("semi", "high", "unsk", "nonmat", "skilled") if g in s), s[:6])


def main():
    ours = json.loads((LABELS / "facts.json").read_text(encoding="utf-8")) + json.loads((LABELS / "unseen.json").read_text(encoding="utf-8"))
    second = json.loads((LABELS / "second.json").read_text(encoding="utf-8"))
    pages, same, near, other = {(x["doc"], x["page"]) for x in second}, 0, [], []
    for f in ours:
        if (f["doc"], f["page"]) not in pages:
            continue
        rows = [x for x in second if (x["doc"], x["page"]) == (f["doc"], f["page"]) and worker(x["worker"]) == worker(f["category"]) and x["from"] in (None, f["effective"])]
        want = {k: f[k] for k in ("month", "day") if f[k] is not None}
        x = min(rows, key=lambda x: sum(abs((x[k] or 1e9) - v) for k, v in want.items()), default={})
        for k, v in want.items():
            gap = abs((x.get(k) or 1e9) - v)
            line = f"{f['doc']} p{f['page']} {f['category']} {k}: ours {v}, second {x.get(k)}"
            if gap < 0.011:
                same += 1
            else:
                (near if gap <= 0.5 else other).append(line)
    print(f"{same + len(near) + len(other)} daily and monthly wages on {len(pages)} pages labelled twice\n  the same                      {same:4}\n  the same but for rounding     {len(near):4}\n  different                     {len(other):4}")
    print("\n".join("    " + x for x in near + other))


if __name__ == "__main__":
    main()
