"""Change one printed digit at a time and see which changes the orders' own sums notice.

Runs on the labels, so it measures the checks and not the model. Every whole number on every labelled
row is changed in every possible single-digit way.
"""
from __future__ import annotations

import json
import pathlib
import sys
from collections import Counter
from dataclasses import replace

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from dihadi import checks  # noqa: E402
from dihadi.rates import Rate  # noqa: E402


def load(state: str | None = None) -> dict[tuple, list[Rate]]:
    pages: dict[tuple, list[Rate]] = {}
    for f in json.loads((ROOT / "data/labels/facts.json").read_text()):
        if state and f["state"] != state:
            continue
        r = Rate(f["category"], f["label"], f["effective"], f["day"], f["month"], f["base"], f["base_date"], f["da"], f["base_period"], scope=f["scope"])
        pages.setdefault((f["state"], f["doc"], f["page"], f["table"]), []).append(r)
    return pages


def changes(v: float):
    s = str(int(v))
    for i, ch in enumerate(s):
        for d in "0123456789":
            if d != ch and not (i == 0 and d == "0"):
                yield float(s[:i] + d + s[i + 1:])


def misprinted(r: Rate) -> bool:
    """Rows where the printed page is itself wrong are left out: there is no true value to alter."""
    t = r.month if r.base_period == "month" else r.day
    return None not in (r.base, r.da, t) and abs(r.base + r.da - t) > 0.02


def careful_forgeries(pages, state):
    """Pages that still add up: one part is moved by whole rupees a day, and the totals follow it."""
    tot, got, newest = Counter(), Counter(), Counter()
    last = max(r.effective for rs in pages.values() for r in rs)
    for k, rates in pages.items():
        others = [r for q, rs in pages.items() if q[:3] != k[:3] for r in rs]
        days = checks.month_days(rates)
        for r in rates:
            if None in (r.base, r.da, r.month, r.day) or misprinted(r) or not days or r.base_period != "month":
                continue
            for part in ("base", "da"):
                for step in (*range(-60, 0), *range(1, 61)):
                    d = step * days
                    if getattr(r, part) + d <= 0:
                        continue
                    x = replace(r, **{part: getattr(r, part) + d}, month=r.month + d, day=r.day + step)
                    mates = [x if q is r else q for q in rates]
                    if any(not c.ok for c in checks.on_the_page(x, days, checks.rounds_exactly(mates, days))):
                        continue  # not careful enough
                    hit = any(not c.ok for c in checks.verify(x, mates, others, others))
                    tot[part] += 1
                    got[part] += hit
                    if r.effective == last:
                        newest[part + "_n"] += 1
                        newest[part] += hit
    if tot:
        print(f"\n{state}: forged pages that still add up, caught only by comparing with the other orders")
        for part, name in (("base", "starting rate moved"), ("da", "allowance moved")):
            print(f"  {name:22} {got[part]:5} of {tot[part]:5} caught   on the newest order {newest[part]} of {newest[part + '_n']}")
    return dict(total=dict(tot), caught=dict(got), newest=dict(newest))


def main():
    out = {}
    for state in sorted({k[0] for k in load()}):
        pages = load(state)
        tot, on_page, linked, missed = Counter(), Counter(), Counter(), []
        for k, rates in pages.items():
            others = [r for q, rs in pages.items() if q[:3] != k[:3] for r in rs]
            days = checks.month_days(rates)
            exact = checks.rounds_exactly(rates, days)
            for r in rates:
                if misprinted(r):
                    continue
                for f in ("base", "da", "month", "day"):
                    v = getattr(r, f)
                    if f == "base" and r.effective == "2020-10-01":
                        continue  # the same printed cell as the April 2020 total, counted there
                    if v is None or not float(v).is_integer():
                        continue
                    for bad in changes(v):
                        x = replace(r, **{f: bad})
                        tot[f] += 1
                        a = any(not c.ok for c in checks.on_the_page(x, days, exact))
                        b = a or any(not c.ok for c in checks.verify(x, [x if q is r else q for q in rates], others, others))
                        on_page[f] += a
                        linked[f] += b
                        if not b:
                            missed.append((k[1], r.category, r.effective, f, v, bad))
        n = sum(tot.values())
        if n:
            out[state] = dict(changes=n, caught_on_page=sum(on_page.values()), caught_with_chain=sum(linked.values()),
                              by_field={f: [tot[f], on_page[f], linked[f]] for f in tot}, missed=missed)
            print(f"{state:28} {n:6} changes   caught by the page's own sums {100 * sum(on_page.values()) / n:5.1f}%   with the other orders {100 * sum(linked.values()) / n:5.1f}%")
    d = out.get("Delhi")
    if d:
        print("\nDelhi, by the figure that was changed: total, caught on the page, caught with the chain")
        for f, v in d["by_field"].items():
            print(f"  {f:6} {v}")
        print("  examples that got through:", d["missed"][:4])
        out["Delhi"]["careful"] = careful_forgeries(load("Delhi"), "Delhi")
    p = ROOT / "results"
    p.mkdir(exist_ok=True)
    (p / "altered_digits.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
