"""Later orders, read after the tests were frozen and answered from as well.

They stay out of data/orders/orders.json, so that every test still runs on the 41 orders it was written for.
data/orders/served.json holds what the wage tables themselves leave unsaid and a person took from the order's other pages:
which work a page is for, what "Area A" means, and how many days make a month. "only" keeps one area of a page, and
"leave_out" drops a kind of work, here Chhattisgarh's daily rates for government departments.
"""
from __future__ import annotations

import json

from .answer import Order
from .pages import ORDERS, length, picture
from .patram import NotRecorded
from .rates import Rate
from .second import ASK
from .whole import read_order

READ = "Extract all text from this page."


def one_row(rates: list[Rate], days: int | None) -> list[Rate]:
    """Some orders print the daily rates in one table and the monthly ones in the next. Together they are one row."""
    out: list[Rate] = []
    for r in rates:
        r.days = r.days or days
        for o in out:
            if (o.category, o.label, o.scope, o.zone, o.effective) == (r.category, r.label, r.scope, r.zone, r.effective) and o.day and r.month and not o.month and not r.day:
                o.month, o.refs = r.month, {**r.refs, **o.refs}
                break
        else:
            out.append(r)
    return out


def served(reader, pages: dict | None = None) -> list[Order]:
    known = json.loads((ORDERS / "unseen.json").read_text(encoding="utf-8"))
    out = []
    for s in json.loads((ORDERS / "served.json").read_text(encoding="utf-8")):
        o = next(k for k in known if k["id"] == s["id"] and s.get("set", k["set"]) == k["set"])

        def ask(p, prompt=READ, o=o):
            try:
                return reader.ask(prompt, picture(o["id"], p, replay=True), 6000)
            except NotRecorded:
                return None
        x = Order(o["id"], o["state"], s["title"], o["signed"], o["source"], names=s.get("hi", {}), no_farm=s.get("no_farm", False))
        for p, page in read_order(s.get("pages", o["pages"]), ask, length(o["id"]), o["signed"], again=lambda p: ask(p, ASK)).items():
            name, only = s.get("rename", {}), s.get("only", {}).get(str(p))
            page.rates = [r for r in page.rates if (not only or r.zone == only) and not ("leave_out" in s and s["leave_out"] in r.scope)]
            for r in page.rates:
                r.scope, r.zone = (s.get(k, {}).get(str(p), name.get(v, v)) for k, v in (("scope", r.scope), ("zone", r.zone)))
            x.rates += [(p, r) for r in one_row(page.rates, s.get("days"))]
            if pages is not None:
                pages[o["id"], p] = page
        out.append(x)
    return out
