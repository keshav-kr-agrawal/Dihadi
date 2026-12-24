"""An order is read as a whole, because its pages lean on each other.

A long table runs over the page without repeating its headings, and the date the rates start from is
often printed on another page than the rates. Pages without rates are opened only when that date is missing.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from .rates import Rate, category, effective_date, is_wage_heading, read_rates, set_notes_aside, work_named
from .second import listed, worth_asking
from .table import Table, is_value, parse_tables


@dataclass
class Page:
    text: str
    tables: list[Table]
    rates: list[Rate]


def _runs_on(t: Table) -> bool:
    """True when nothing at the top of a table says what its columns are, so its headings are on the page before."""
    top = [c.text for c in t.grid[0]] if t.grid else []
    if any(category(x) for x in top) and any(is_value(x) for x in top):
        return True
    if len({x for x in top if re.fullmatch(r"\W*(?:zone|area)?\W*(?:i{1,3}|iv|[a-d])\W*", x, re.I) or category(x)}) > 1:
        return False  # it has headings of its own: zones, or classes of worker
    named = any(len(x) < 150 and is_wage_heading(x) for c in range(t.n_cols) for x in t.header_path(c).split(" | "))
    return not named and any(category(c.text) for r in t.grid for c in r) and any(is_value(c.text) for r in t.grid for c in r[1:])


def read_order(pages: list[int], ask: Callable[[int], str | None], length: int = 0, signed: str | None = None, again: Callable[[int], str] | None = None) -> dict[int, Page]:
    """again(page) asks Patram for its own list of rates, for a page the rules cannot place. ask(page) gives the text of a page, or None when it has not been read. `length` is the number of pages in the file."""
    out: dict[int, Page] = {}
    last: Table | None = None
    work = ""
    for p in pages:
        text = ask(p)
        if text is None:
            continue
        ts = parse_tables(text)
        goes_on = False
        for i, t in enumerate(ts):
            set_notes_aside(t)
            if last and t.n_cols == last.n_cols and _runs_on(t):
                # Cells keep their own row numbers, so each still points at the page it is printed on.
                goes_on = goes_on or i == 0
                ts[i] = Table(last.grid[:last.n_header] + t.grid, last.caption, last.before, last.n_header, last.notes)
            last = ts[i]
        work = work_named(text) or (work if goes_on else "")
        out[p] = Page(text, ts, read_rates(ts, text, work))
        if again and worth_asking(ts, out[p].rates):
            out[p].rates = listed(again(p), text, ts)
    if any(r.effective is None for pg in out.values() for r in pg.rates):
        date = next((d for pg in out.values() if (d := effective_date(pg.text, signed))), None)
        for p in range(1, length + 1):
            if date:
                break
            if p not in pages and (text := ask(p)):
                date = effective_date(text, signed)
        for pg in out.values():
            for r in pg.rates:
                r.effective = r.effective or (str(date) if date else None)
    return out
