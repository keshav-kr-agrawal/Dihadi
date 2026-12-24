"""The orders check themselves, and each other.

Three sums are printed on almost every Delhi order and none of them needs a model:
  step    last rate + dearness allowance = new rate
  day     monthly rate / 26 = daily rate
  chain   the rate this order starts from is the rate the previous order ended on
A misread or altered digit has to survive all three to go unnoticed.
"""
from __future__ import annotations

from dataclasses import dataclass

from .rates import Rate

MONTH_DAYS = (26, 30)


@dataclass
class Check:
    name: str
    ok: bool
    says: str
    cells: tuple[str, ...] = ()


def _rs(v: float) -> str:
    return f"₹{v:,.0f}" if float(v).is_integer() else f"₹{v:,.2f}"


def month_days(rates: list[Rate]) -> int | None:
    """26 or 30, whichever this order uses. Learned from the order, never assumed."""
    votes = {}
    for d in MONTH_DAYS:
        votes[d] = sum(1 for r in rates if r.day and r.month and abs(r.month / d - r.day) <= 1.0)
    best = max(votes, key=votes.get)
    pairs = sum(1 for r in rates if r.day and r.month)
    return best if pairs and votes[best] * 2 > pairs else None


def on_the_page(rate: Rate, days: int | None) -> list[Check]:
    out = []
    total = rate.month if rate.base_period == "month" else rate.day
    if rate.base is not None and rate.da is not None and total is not None:
        want = rate.base + rate.da
        ok = abs(want - total) < 1.01 if not (float(want).is_integer() and float(total).is_integer()) else want == total
        out.append(Check("step", ok, f"{_rs(rate.base)} + {_rs(rate.da)} = {_rs(want)}, and the order prints {_rs(total)}", ("base", "da", rate.base_period)))
    if days and rate.day is not None and rate.month is not None:
        want = rate.month / days
        out.append(Check("day", abs(want - rate.day) <= 1.0, f"{_rs(rate.month)} over {days} days is ₹{want:,.2f}, and the order prints {_rs(rate.day)}", ("month", "day")))
    return out


def chain(rate: Rate, earlier: list[Rate]) -> Check | None:
    """Compare the starting figure with the same category's total in the order it cites."""
    if rate.base is None or not rate.base_date:
        return None
    prev = [e for e in earlier if e.category == rate.category and e.scope == rate.scope and e.zone == rate.zone and e.effective == rate.base_date]
    if not prev:
        return None
    p = prev[0]
    was = p.month if rate.base_period == "month" else p.day
    if was is None:
        return None
    return Check("chain", was == rate.base, f"The order for {rate.base_date} ended at {_rs(was)}, and this one starts from {_rs(rate.base)}", ("base",))


def verify(rate: Rate, same_page: list[Rate], earlier: list[Rate], later: list[Rate] = ()) -> list[Check]:
    checks = on_the_page(rate, month_days(same_page))
    c = chain(rate, list(earlier))
    if c:
        checks.append(c)
    for nxt in later:  # the next order quotes this one's total, so it is a witness too
        if nxt.category == rate.category and nxt.scope == rate.scope and nxt.base_date and nxt.base_date == rate.effective and nxt.base is not None:
            total = rate.month if nxt.base_period == "month" else rate.day
            if total is not None:
                checks.append(Check("next", nxt.base == total, f"The next order starts from {_rs(nxt.base)}, and this one ends at {_rs(total)}", (nxt.base_period,)))
                break
    return checks
