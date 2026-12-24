"""An order is read as a whole, because its pages lean on each other.

A long table runs over the page without repeating its headings, and the date the rates start from is
often printed on another page than the rates. Pages without rates are opened only when that date is missing.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .rates import Rate, category, effective_date, read_rates
from .table import Table, is_value, parse_tables


@dataclass
class Page:
    text: str
    tables: list[Table]
    rates: list[Rate]


def _runs_on(t: Table) -> bool:
    """True when a table opens straight away with a worker's row, so its headings are on the page before."""
    top = [c.text for c in t.grid[0]] if t.grid else []
    return any(category(x) for x in top) and any(is_value(x) for x in top)


def read_order(pages: list[int], ask: Callable[[int], str | None], length: int = 0, signed: str | None = None) -> dict[int, Page]:
    """ask(page) gives the text of a page, or None when it has not been read. `length` is the number of pages in the file."""
    out: dict[int, Page] = {}
    last: Table | None = None
    for p in pages:
        text = ask(p)
        if text is None:
            continue
        ts = parse_tables(text)
        if ts and last and ts[0].n_cols == last.n_cols and _runs_on(ts[0]):
            # Cells keep their own row numbers, so each still points at the page it is printed on.
            ts[0] = Table(last.grid[:last.n_header] + ts[0].grid, last.caption, last.before, last.n_header)
        last = ts[-1] if ts else None
        out[p] = Page(text, ts, read_rates(ts, text))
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
