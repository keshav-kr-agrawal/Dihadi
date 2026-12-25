"""The orders check themselves, and each other.

Three sums are printed on almost every Delhi order and none of them needs a model:
  step    last rate + dearness allowance = new rate
  day     monthly rate / 26 = daily rate
  chain   the rate this order starts from is the rate the previous order ended on
A misread or altered digit has to survive all three to go unnoticed. A figure that could not be read at all is reported too.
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
    return best if votes[best] else None  # one row within a rupee is enough, or a page of misreadings would go unchecked


def rounds_exactly(rates: list[Rate], days: int | None) -> bool:
    """True when most rows on the page round the daily rate the ordinary way, so ₹1 off is an error."""
    pairs = [r for r in rates if r.day and r.month]
    good = sum(1 for r in pairs if days and int(r.month / days + 0.5) == r.day)
    return len(pairs) > 1 and good * 2 > len(pairs)


def on_the_page(rate: Rate, days: int | None, exact: bool = False, mates: list[Rate] = ()) -> list[Check]:
    out = []
    total = rate.month if rate.base_period == "month" else rate.day
    if rate.base is not None and rate.da is not None and total is not None:
        want = rate.base + rate.da
        ok = abs(want - total) < (0.51 if float(total).is_integer() and not float(want).is_integer() else 0.006)  # a whole-rupee total of paise is rounded
        out.append(Check("step", ok, f"{_rs(rate.base)} + {_rs(rate.da)} = {_rs(want)}, and the order prints {_rs(total)}", ("base", "da", rate.base_period)))
    if days and rate.day is not None and rate.month is not None:
        want = rate.month / days
        paise = any(r.day and not float(r.day).is_integer() for r in mates or [rate])
        ok = abs(want - rate.day) < 0.011 if paise else int(want + 0.5) == rate.day if exact else abs(want - rate.day) <= 1.0
        out.append(Check("day", ok, f"{_rs(rate.month)} over {days} days is ₹{want:,.2f}, and the order prints {_rs(rate.day)}", ("month", "day")))
    elif rate.day and rate.month and not 20 <= rate.month / rate.day <= 31.5:  # no order pays a month as so few or so many days
        out.append(Check("day", False, f"{_rs(rate.month)} over 26 days is ₹{rate.month / 26:,.2f}, and the order prints {_rs(rate.day)}", ("month", "day")))
    lost = missing(rate, mates)
    if lost:
        out.append(Check("gap", False, f"Most other rows on this page have a figure for {' and '.join(NAMES[k] for k in lost)}, and this row's could not be read", tuple(lost)))
    return out


NAMES = {"base": "the starting rate", "da": "the allowance", "month": "the monthly rate", "day": "the daily rate"}


def missing(rate: Rate, mates: list[Rate]) -> list[str]:
    """Figures that were not read in this row though most rows like it have them. An unread figure must not pass in silence."""
    like = [r for r in mates if r is not rate and r.effective == rate.effective and r.zone == rate.zone and r.scope == rate.scope]
    return [k for k in NAMES if len(like) > 1 and getattr(rate, k) is None and sum(getattr(r, k) is not None for r in like) * 2 > len(like)]


def basic_stays(page: list[Rate], others: list[Rate]) -> bool:
    """Uttar Pradesh leaves the basic wage alone and moves only the allowance.

    True when most rows of the page start from the very figure the neighbouring order starts from. Learned from the whole
    page, so that one altered figure cannot excuse itself.
    """
    pairs = [r.base == o.base for r in page for o in others if r.base and r.da and o.base and o.da and (o.category, o.scope, o.zone, o.base_period) == (r.category, r.scope, r.zone, r.base_period)
             and (o.effective == r.base_date or o.base_date == r.effective)]
    return len(pairs) > 1 and sum(pairs) * 2 > len(pairs)


def chain(rate: Rate, earlier: list[Rate], stays: bool = False) -> Check | None:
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
    if was != rate.base and p.base is not None and p.da is not None and p.base + p.da == rate.base:
        # The slip is in the older order: its own sum gives the figure this one starts from.
        return Check("chain", True, f"The order for {rate.base_date} prints {_rs(was)}, but its own sum gives {_rs(rate.base)}, which is where this one starts", ("base",))
    if stays and p.base == rate.base:
        return Check("chain", True, f"The order for {rate.base_date} starts from the same basic wage, {_rs(rate.base)}", ("base",))
    return Check("chain", was == rate.base, f"The order for {rate.base_date} ended at {_rs(was)}, and this one starts from {_rs(rate.base)}", ("base",))


def verify(rate: Rate, same_page: list[Rate], earlier: list[Rate], later: list[Rate] = ()) -> list[Check]:
    days = month_days(same_page)
    checks = on_the_page(rate, days, rounds_exactly(same_page, days), same_page)
    stays = basic_stays(same_page, [*earlier, *later])
    c = chain(rate, list(earlier), stays)
    if c:
        checks.append(c)
    for nxt in later:  # the next order quotes this one's total, so it is a witness too
        if nxt.category == rate.category and nxt.scope == rate.scope and nxt.zone == rate.zone and nxt.base_date and nxt.base_date == rate.effective and nxt.base is not None:
            total = rate.month if nxt.base_period == "month" else rate.day
            if total is not None and not (stays and nxt.base == rate.base):  # the same basic wage in both says nothing about this total
                checks.append(Check("next", nxt.base == total, f"The next order starts from {_rs(nxt.base)}, and this one ends at {_rs(total)}", (nxt.base_period,)))
                break
    return checks


def settles(rate: Rate, checks: list[Check], later: list[Rate]) -> float | None:
    """When the printed total is wrong, the sum on this page and the next order may both name the right one.

    Delhi's October 2024 order prints 21,927 for matriculates. 21,813 + 104 is 21,917, and the
    April 2025 order starts from 21,917. Two witnesses that never saw each other agree.
    """
    failed = {c.name for c in checks if not c.ok}
    if not {"step", "next"} <= failed or rate.base is None or rate.da is None:
        return None
    total = rate.base + rate.da
    for n in later:
        if n.category == rate.category and n.scope == rate.scope and n.zone == rate.zone and n.base_date == rate.effective and n.base == total:
            return total
    return None
