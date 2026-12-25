"""When the rules find no rates on a page that clearly has some, Patram is asked to list them itself.

The rules know the layouts they were written for. Patram's own list works on any layout but makes more mistakes, so
a row of it is kept only if the page's first reading agrees: all its figures must stand together in one printed row,
that row must not name another class of worker, and a printed sum must add up. Each kept figure points at its cell.

On an order nobody has checked, Patram is also asked a second time about the one figure Dihadi is about to give: whose
wage is it, and is it the whole wage? It is not told what the code said. When it names another class, or only a part of
the wage, the figure is held back. eval/second_look.py measures this on the blind tests.
"""
from __future__ import annotations

import re

from .hindi import english
from .rates import Rate, Ref, _zone, amount, category, dates, effective_date, work_named
from .table import Table, is_value, parse_tables

COLUMNS = ["Worker class", "Area or zone", "Kind of work", "Start date", "Starting rate", "Dearness allowance", "Total per month", "Total per day"]
ASK = ("List every minimum wage rate printed on this page as one HTML table with exactly these columns: " + ", ".join(COLUMNS) + ". "
       "Write one row for each worker class, area and start date. Copy the figures exactly as printed. "
       "Write dates as DD.MM.YYYY. Leave a cell empty if the page does not print it. If the page prints no rates, answer: none.")
PART = re.compile(r"\W*(?:basic(?: (?:wages?|pay|rate))?|v?\.?\s*d\.?\s*a\.?|(?:special|dearness|variable dearness) allowance)\W*", re.I)
DOUBT = "This page is laid out in a new way, so Patram listed the rates itself. Check the marked cell."

LOOK = ("Find the figure {v} in this table. For which class of worker is its row, what is the heading of its column, "
        "and is it the basic wage, an allowance or the total? Answer in this form: class | heading | basic, allowance or total")
ONLY_PART = re.compile(r"basic|मूल|allowance|\bv\.?d\.?a\b|\bd\.?a\b|भत्ता|per hour|hourly|प्रति घंट", re.I)


def look(figure: str) -> str:
    return LOOK.format(v=figure.strip()[:40])


def disagrees(reply: str, cat: str) -> tuple[bool, str | None]:
    """Whether the second look speaks against this figure being the wage of this class, and the class it named."""
    who, _, rest = reply.partition("|")
    named = category(who)
    return bool(named and named.split()[0] != cat.split()[0]) or bool(ONLY_PART.search(rest.rpartition("|")[2])), named


def worth_asking(tables: list[Table], rates: list[Rate]) -> bool:
    """No rates came out, yet some row or heading names a class of worker and the table holds figures."""
    return not rates and any(any(len(c.text) < 200 and category(c.text) for r in t.grid for c in r) and sum(is_value(c.text) for r in t.grid for c in r) > 1 for t in tables)


def _printed_row(want: dict, cat: str | None, tables: list[Table]) -> tuple[str, dict, tuple] | None:
    """The one printed row that holds all these figures, unless it is about another class: (class, cells, row)."""
    for ti, t in enumerate(tables):
        for ri, r in enumerate(t.grid):
            if any(PART.fullmatch(c.text) for c in r):
                continue  # this row holds one part of the wage, not the wage
            named = {k for c in r if (k := category(c.text)) and not is_value(c.text)}
            if cat and named and cat not in named or not cat and len(named) != 1:
                continue
            refs, used = {}, []
            for k, v in want.items():
                c = next((c for c in r if amount(c.text) == v and not any(c is x for x in used)), None)
                if c:
                    used.append(c)
                    refs[k] = Ref(ti, c.row, c.col, c.text)
            if len(refs) == len(want):
                return cat or named.pop(), refs, (ti, ri)
    return None


def listed(reply: str, page_text: str, tables: list[Table]) -> list[Rate]:
    kept, known = [], {str(d) for d in dates(english(page_text))}
    start, work = effective_date(page_text), work_named(page_text)
    for t in parse_tables(reply):
        for row in t.grid:
            c = [x.text for x in row] + [""] * 8
            v = {k: x for k, x in zip(("base", "da", "month", "day"), map(amount, c[4:8])) if x is not None}
            if "month" not in v and "day" not in v:
                if "base" not in v or "da" in v:
                    continue  # parts without a total: nothing to show a worker
                v = {"month": v["base"]}  # the page prints one figure for each worker, and it is the whole wage
            if "month" in v and "day" not in v and v["month"] < 2000:  # nobody's monthly wage is under 2,000
                v["day"] = v.pop("month")
            if "month" in v and "day" in v and not 20 <= v["month"] / v["day"] <= 31.5:
                continue
            period = "month" if "month" in v else "day"
            if "base" in v and abs(v["base"] + v.get("da", 0) - v[period]) >= 1:  # the total can stand alone, parts that do not add up cannot
                v = {k: x for k, x in v.items() if k in ("month", "day")}
            found = _printed_row(v, category(c[0]), tables)
            if not found:
                continue
            cat, refs, at = found
            d = [str(x) for x in dates(english(c[3])) if str(x) in known]
            kept.append((at, Rate(cat, c[0], str(start) if start else d[0] if d else None, scope=work or ("" if is_value(c[2]) else c[2]),
                                  zone=_zone(english(c[1])), base_period=period, refs=refs, doubts=[DOUBT], **v)))
    out = []
    for at, r in kept:
        # A larger figure in the same printed row that nothing explains means this may be only a part of the wage.
        said = {x for a, q in kept if a == at for x in (q.base, q.da, q.month, q.day)}
        row = [x for c in tables[at[0]].grid[at[1]] if len(c.text) < 60 and not category(c.text) and (x := amount(c.text)) is not None]
        if not any(x > (r.month or r.day) and x not in said for x in row) and not (r.month is None and any(x > r.day and x not in {r.base, r.da} for x in row if x > 2000)):
            out.append(r)
    paid: dict[tuple, set] = {}
    for r in out:
        paid.setdefault((r.category, r.label, r.scope, r.zone, r.effective), set()).add((r.month, r.day))
    return [r for r in out if len(paid[r.category, r.label, r.scope, r.zone, r.effective]) == 1]  # one description, two wages: neither is kept
