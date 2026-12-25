"""From a table on an order to wage-rate records that know the cell they came from."""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import asdict, dataclass, field, replace

from .hindi import english, is_hindi
from .table import Cell, Table, guess_header_rows, is_value, number

CATEGORIES = [
    "unskilled", "semi-skilled", "skilled", "highly skilled",
    "non-matriculate", "matriculate", "graduate",
]


_NUMBERED = re.compile(r"^\W*(?:\d{1,2}|[a-z]|[ivx]{1,4})\s*[.)]+\W*(?=[a-z]{3}|s/)", re.I)


def category(text: str) -> str | None:
    """The skill class a row label names, with its grade kept: 'SKILLED-II' -> 'skilled ii'.

    Some orders print the class and then every job in it. The class is what comes first.
    """
    t = _NUMBERED.sub("", english(text).lower())
    t = re.sub(r"^\W*\d\s+(?=(?:un|semi|highly)?\W?skilled)", "", t)  # '१ कुशल' is the first line, not grade 1
    t = re.sub(r"\bs ?[/.\-–] ?skilled", "semi skilled", t)  # 'S/skilled' and 'S-Skilled' are semi-skilled
    t = re.sub(r"\b(semi|un)[ \-–]*sk\b\.?", r"\1 skilled", t)
    t = re.sub(r"[\s\-–_/.()]+", " ", t).strip()
    return _class(re.match(r".{0,60}(?=\s|$)|.*", t)[0]) or _class(t)


def _class(t: str) -> str | None:
    grade = ""
    m = re.search(r"\b(ii|i|2|1|a|b)\b(?!\w)", t)
    if m and re.search(r"skilled|class", t):
        grade = {"1": " i", "2": " ii"}.get(m[1], " " + m[1])
    if re.search(r"\bnon ?matric", t):
        return "non-matriculate"
    if re.search(r"\bmatric", t):
        return "matriculate"
    if re.search(r"\bgraduat", t):
        return "graduate"
    if re.search(r"high(ly)? ?skill", t):
        return "highly skilled"
    if re.search(r"\bsemi ?skill", t):
        return "semi-skilled" + grade
    if re.search(r"\bun ?skill", t):
        return "unskilled" + (grade if grade in (" i", " ii") else "")
    if re.search(r"\bskill", t):
        return "skilled" + grade
    m = re.search(r"\bclass (iii|ii|i|iv)\b", t)
    if m:
        return "class " + m[1]
    m = re.search(r"\bstaff category ([a-d])\b", t)
    if m:
        return "staff " + m[1]
    return None


_DATE = re.compile(r"\b(\d{1,2})\s*[./\-]\s*(\d{1,2})\s*[./\-]\s*(\d{4}|\d{2})\b")
_MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
_LONG = re.compile(r"\b(\d{1,2})\s*(?:st|nd|rd|th|ª?t)?\s*(?:day\s+)?(?:of\s+)?([a-z]{3,9})\.?,?\s+(\d{4}|['’‘]\s?\d{2})\b", re.I)


def dates(text: str) -> list[dt.date]:
    found = []
    t = re.sub(r"(?<=\d)\s+(?=[./]\s*\d)|(?<=[./])\s+(?=\d)", "", text)
    for m in _DATE.finditer(t):
        d, mo, y = int(m[1]), int(m[2]), int(m[3])
        found.append((m.start(), d, mo, y + 2000 if y < 100 else y))
    for m in _LONG.finditer(t):
        mo = _MONTHS.get(m[2][:3].lower())
        if mo:
            y = int(re.sub(r"\D", "", m[3]))
            found.append((m.start(), int(m[1]), mo, y if y > 99 else y + (1900 if y > 40 else 2000)))
    out = []
    for _, d, mo, y in sorted(found):
        try:
            out.append(dt.date(y, mo, d))
        except ValueError:
            pass
    return out


def effective_date(page_text: str, signed: str | None = None) -> dt.date | None:
    """The 'with effect from' date in the running text, not the date the order was signed.

    An order that takes effect immediately names no date. Then, and only then, it is the day it was signed.
    """
    t = re.sub(r"\s+", " ", re.sub(r"</?su[pb]>", "", english(page_text)))
    pats = [
        r"(?:\bwages?(?: and v\.?d\.?a\.?)? from|w\.? ?e\.? ?f\.?|with effect from|effective (?:from|for)|payable from|(?:period|paid) (?:starting )?from|(?:come into force|take effect) (?:on|from)(?: the)?)\W{0,4}(.{0,40})",
    ]
    hits: list[dt.date] = []
    for p in pats:
        for m in re.finditer(p, t, re.I):
            ds = dates(m[1])
            if ds:
                hits.append(ds[0])
    if not hits and signed and re.search(r"with immediate effect", t, re.I):
        return dt.date.fromisoformat(signed)
    if not hits and (m := re.search(r"\bfrom (\S{6,10}) to (\S{6,10})", t, re.I)) and dates(m[1]) and dates(m[2]) and re.search(r"minimum wages?", t[: m.start()], re.I):
        hits = dates(m[1])  # 'TOTAL MINIMUM WAGES ... FROM 1.1.2025 TO 30.6.2025'
    return max(hits) if hits else None


@dataclass
class Ref:
    """One printed cell: which table on the page, and where in it."""
    table: int
    row: int
    col: int
    text: str


@dataclass
class Rate:
    category: str
    label: str
    effective: str | None = None
    day: float | None = None
    month: float | None = None
    base: float | None = None  # the figure this order starts from
    base_date: str | None = None
    da: float | None = None  # what it adds, same period as base
    base_period: str = "month"
    total_only: bool = True  # False when the order prints parts but no total
    scope: str = ""
    zone: str = ""
    days: int | None = None  # days in a month, when the order shows it by printing both
    refs: dict[str, Ref] = field(default_factory=dict)
    doubts: list[str] = field(default_factory=list)

    def json(self) -> dict:
        return asdict(self)


DAY = re.compile(r"per\W{0,3}da[yv]?\b|\bdaily\b|\bper\W{0,3}diem\b|\ba day\b|/ ?day|\bp\.? ?d\.?\b", re.I)
MONTH = re.compile(r"per\W{0,3}month|\bmonthly\b|/ ?month|\bp\.? ?m\.?\b|\(pm\)", re.I)
DA = re.compile(r"\bv\.? ?d\.? ?a\.?s?(?=\W|$)|\bd\.? ?a\.?s?(?=\W|$)|dearness|special allow", re.I)
OLD = re.compile(r"rates? as on|old rate|existing|previous|last revised|vide notif|rates notified|\bbasic\b|\bbase\b", re.I)
NEW = re.compile(r"rates? from|new rate|revised|total|with v|including|after adding|minimum (rate|wage)|wages?", re.I)
NOT_WAGE = re.compile(r"^\W*(?:v\.?)?d\.?a\.? rate\W*$|food|lodging|index|points?|s(?:l|r|\.)?\.? ?no\b|serial|increase of", re.I)


def _role(head: str) -> tuple[str, str] | None:
    """(kind, period) for a column, from the headers stacked above it."""
    h = head
    if DA.match(h) and re.search(r"for \d+ points", h, re.I):
        h = re.sub(r"for \d+ points", "", h, flags=re.I)  # 'VDA for 565 Points' is money, 'CPI points' are not
    if NOT_WAGE.search(h) or re.search(r"per\W{0,3}hour|hourly", h, re.I) and not (DAY.search(h) or MONTH.search(h)):
        return None
    period = "day" if DAY.search(h) else "month" if MONTH.search(h) else ""
    has_total = re.search(r"total (min|wage|rate)|with v\.?d|including|after adding|incl|(?:allowance|\bv?da\b)\s*\+\s*(?:basic|minimum)", h, re.I)
    if DA.search(h) and not has_total:
        return ("da_total" if re.search(r"total|cumulat|previous", h, re.I) else "da"), period
    whole = re.search(r"basic min\w*\.? rates?", h, re.I)  # the full wage where a state fixes it without an allowance
    if OLD.search(h) and not has_total and not whole:
        return "base", period
    if NEW.search(h) or period:
        return "total", period
    return None


def is_wage_heading(head: str) -> bool:
    return bool(DAY.search(h := english(head)) or MONTH.search(h) or DA.search(h) or re.search(r"\bwages?\b|\brates?\b", h, re.I))


_SUM = re.compile(r"^\D{0,6}(\d[\d,]*(?:\.\d+)?)\D{0,8}\+\D{0,8}(\d[\d,]*(?:\.\d+)?)\D{0,8}=\D{0,8}(\d[\d,]*(?:\.\d+)?)\D*$")


def _sum(text: str) -> tuple[float, float, float] | None:
    """'523 + 317 = 840', a whole sum inside one cell."""
    m = _SUM.match(text.strip())
    return tuple(float(x.replace(",", "")) for x in m.groups()) if m else None


def amount(text: str) -> float | None:
    """The one amount in a cell. 'Rs 200 x 30 = 6000' and '366 + 7 + 15 = 388' print their working, and then the amount."""
    v = number(text)
    return v if v is not None or "=" not in text else number(text.rsplit("=", 1)[1])


_WORK = re.compile(r"(?:employed|working) in\s+(?:employments? in\s+)?(.{4,400}?)\s*(?:w\.? ?e\.? ?f|shall|on the basis|:|\.\s|\.?$|\n)", re.I)


def work_named(page_text: str) -> str:
    """The kind of work a whole page is about, when it says 'employees employed in Agriculture'."""
    for m in _WORK.finditer(re.sub(r"<[^>]+>", " \n", re.sub(r"</?(?:b|i|u|strong|em|su[bp])>", "", page_text))):
        w = " ".join(m[1].split())
        if not re.search(r"\bstate\b|scheduled|\ball\b|union territory|\boffices?\b|government", w, re.I):
            return w
    m = re.match(r"\W*[A-Z][A-Z ]{3,30}? ?[-–] ?([A-Z][A-Z ,&]{5,120})\n", re.sub(r"<[^>]+>", "", page_text))  # 'ANDHRAPRADESH - FACTORY' as the title
    if m:
        return " ".join(m[1].split())
    m = re.search(r"^\W*\d{1,3}\.\s*([A-Z][a-z]+(?: [\w,&]+){1,8})\W*\n+\W*Notification No", re.sub(r"<[^>]+>", "", page_text), re.M)  # a handbook's numbered heading
    if m:
        return m[1]
    m = re.search(r"<b>\s*(?:\d{1,2}\.\s*)([A-Z][A-Z ,&/\n]{12,200})\.?\s*</b>", page_text)  # a numbered heading in capitals
    return " ".join(m[1].split()) if m and re.search(r"minimum (?:rates? of )?wage", page_text, re.I) else ""


def work_above(before: str) -> str:
    """'SCHEDULE II Employment in Public Motor Transport', printed as the heading of a table."""
    t = " ".join(before.split())
    m = re.search(r"([A-Z][A-Z &/,]{3,60}?)\s+Rs\.?\s*[\d.,]+\s+Special Allowance$", t)  # Maharashtra's summary: 'BAKERIES Rs.5538.00 Special Allowance'
    if m:
        return m[1]
    if m := re.search(r"(?:^|\s|>)\d\s*\.\s*([^.:<>\d]{4,70}?)\s*:\W*$", t):  # '1. Gem & Jewellery Units (Residuary Employment):-'
        return m[1]
    m = re.search(r"अनुसूची\s*[-–]\s*[\u0905-\u0939]\s+(?:\(([^)]{3,40})\)|(?:किसी\s+)?((?:(?!अनुसूची\s*[-–]).){3,80}?)\s+में\s+(?:नियोजन|कार्यरत|मासिक))(?!.*अनुसूची\s*[-–])", t)
    if m:  # Madhya Pradesh: a lettered schedule each for 67 kinds of work, slate pencils, printing, government offices and farms
        return (m[1] or m[2]).strip()
    m = (re.search(r"employment (?:in|on|of)\s+([^.:;]{4,120})$", t, re.I) or re.search(r"employment of\s*[\"“]\s*([^\"”]{4,120})[\"”]", t, re.I)
         or re.search(r"([\u0900-\u097f][\u0900-\u097f ,/]{2,80}?)\s+में\s*नियोजन(?!\S*\s*में)", t))
    return m[1].strip() if m and not re.search(r"\bstate\b|scheduled|अनुसूचित|\ball\b", m[1], re.I) else ""


def read_rates(tables: list[Table], page_text: str = "", work: str = "") -> list[Rate]:
    """Every wage rate in a page's tables. Columns are understood from their headers alone."""
    out: list[Rate] = []
    page_eff = effective_date(page_text)
    page_work = work_named(page_text) or work
    area = ""
    for ti, t in enumerate(tables):
        set_notes_aside(t)
        t = _classes_down(_parts_across(t))
        area = _area_above(t) or area
        cat_col = _category_column(t)
        if cat_col is None:
            continue
        first = len(out)
        if (own := _own_sums(ti, t, cat_col, page_text)) is not None:
            out += [replace(r, effective=str(page_eff) if page_eff else None) for r in own]
            continue
        work = work_above(t.before) or page_work
        heads = {c: english(t.header_path(c)) for c in range(t.n_cols) if c != cat_col}
        _dates_by_side(heads, cat_col)
        lowest = _lowest_of_four(t, cat_col)
        roles = {c: _role(h) for c, h in heads.items()}
        for c in roles:
            cells = [x for x in (r[c].text for r in t.body if c < len(r)) if x.strip()]
            if cells and sum(_sum(x) is not None for x in cells) * 2 > len(cells):
                roles[c] = ("total", (roles[c] or ("", ""))[1] or "sum")
        for c in [c for c in roles if c - 1 in roles and all(r[c] is r[c - 1] or not r[c].text and not r[c - 1].text for r in t.body if c < len(r))]:
            roles[c] = None  # one column of wide cells, not two columns
        _plain_zones(t, heads, roles)
        titled = _TITLE.search(english(t.before))
        if titled and len({r[1] for r in roles.values() if r and r[1]}) < 2:  # 'Monthly rates' right above the table
            roles = {c: r and (r[0], "month" if titled[1].lower().endswith(("month", "monthly")) else "day") for c, r in roles.items()}
        for c, x in roles.items():
            if x and x[0] == "total" and not x[1]:  # '503.00 per day': the period is printed in the cells
                per = [("day" if DAY.search(q) else "month") if DAY.search(q) or MONTH.search(q) else "" for r in t.body if c < len(r) if number(q := english(r[c].text)) is not None]
                if per and per[0] and len(set(per)) == 1:
                    roles[c] = ("total", per[0])
        _parts_are_not_totals(roles, heads)
        totals = [c for c, r in roles.items() if r and r[0] == "total"]
        near = effective_date(t.before)
        blocks = _periods(roles, heads, totals)
        for _, _, cols in blocks:
            _start_that_adds_up(t, cols)
            _find_what_adds_up(t, roles, cols)
        blocks = _dated_above(blocks, t.before)
        zones = [c for c in heads if re.fullmatch(r"\W*(?:name of )?(?:zone|area)\b.{0,10}", heads[c], re.I) and c > cat_col]
        stacked = [cols["stack"] for _, _, cols in blocks if "stack" in cols]
        below: dict[int, list[list[Cell]]] = {}
        body = [q for r in t.body for q in _one_worker_each(r, cat_col)]
        for r in body:
            if cat_col < len(r):
                below.setdefault(r[cat_col].row, []).append(r)
        under = ""
        for r in body:
            if cat_col >= len(r) or stacked and r is not below[r[cat_col].row][0]:
                continue
            label = r[cat_col].text
            if category(label) and (len(label) < 50 or r[cat_col].colspan == t.n_cols) and not any(re.search(r"\d", c.text) for c in r if c is not r[cat_col]):
                under = label  # the class stands in a row of its own, above the jobs it covers
                continue
            if under and label and (label.isupper() or label.endswith(":")) and not any(re.search(r"\d", c.text) for c in r if c is not r[cat_col]):
                under = ""  # 'OFFICE STAFF:' ends the class above it
                continue
            label = under or label
            cat = category(label) or ("unskilled" if r[cat_col] is lowest else None)
            if not cat and re.search(r"clerical|office staff", english(label), re.I) and cat_col + 1 < len(r) and not is_value(r[cat_col + 1].text):
                cat = category(r[cat_col + 1].text)  # Haryana: 'clerical staff' beside 'below matric', 'matric', 'graduate'
            if not cat:
                continue
            grades, mates = re.findall(r"\(\s*([a-d])\s*\)", english(label), re.I), below[r[cat_col].row]
            if len(grades) > 1 and len(grades) == len(mates):  # 'Semi-skilled (A) (B)' beside two rows of figures
                cat = category(re.sub(r"\(\s*[a-d]\s*\)", "", english(label), flags=re.I)) + " " + grades[[x is r for x in mates].index(True)].lower()
            after = any(roles.get(c) for c in range(cat_col))  # the class is printed behind the figures, the jobs in front of them
            if after:
                jobs = next((c.text for c in r[:cat_col] if len(re.findall(r"[^\W\d]", c.text)) > 3 and not is_value(c.text)), "")
                label = f"{label}: {jobs}" if jobs else label
            row_scope = work if after else _scope(r, cat_col, heads) or work
            before: Rate | None = None
            for eff, zone, cols in blocks:
                group = _GROUP.search(heads[min(c for k, c in cols.items() if isinstance(c, int))]) if any(isinstance(c, int) for c in cols.values()) else None
                scope = " ".join(x for x in (row_scope, group and group[1]) if x)
                near_zone = [c for c in zones if c < min((c for c in cols.values() if isinstance(c, int)), default=0)]
                if near_zone and (z := re.fullmatch(r"\W*([A-Dअबवस])\W*", r[near_zone[-1]].text)):
                    if is_hindi(zone):  # the heading that told two blocks apart names the kind of work, not the place
                        scope = " ".join(x for x in (scope, zone.split(" | ")[0]) if x)
                    zone = "Zone " + {"अ": "A", "ब": "B", "व": "B", "स": "C"}.get(z[1], z[1])
                zone = zone or area
                rate = Rate(cat, label, scope=scope, zone=zone)
                if r[cat_col] is lowest:
                    rate.doubts.append("The class of this row could not be read. It is taken as unskilled, the lowest of the four rows.")
                if set(cols) & {"stack"}:
                    # Monthly over daily, inside one cell or in rows that share the worker's cell.
                    vs, at = [], []
                    for q in below[r[cat_col].row]:
                        for x in re.findall(r"\d[\d,]*(?:\.\d+)?", q[cols["stack"]].text):
                            vs.append(float(x.replace(",", "")))
                            at.append(q[cols["stack"]])
                    if len(vs) >= 2 and vs[0] > vs[1]:
                        rate.month, rate.day = vs[0], vs[1]
                        rate.effective = str(eff or near or page_eff) if (eff or near or page_eff) else None
                        rate.refs = {"month": _ref(ti, at[0]), "day": _ref(ti, at[1])}
                        out.append(rate)
                    continue
                added = [d for c in cols.get("da", []) for d in dates(heads[c])]
                when = eff or max([d for d in (near, *added) if d], default=page_eff)  # an undated total holds the newest allowance
                rate.effective = str(when) if when else None
                basic = {}
                for kind, c in cols.items():
                    if kind == "other_bases":
                        continue
                    if kind == "da":
                        vs = [amount(r[k].text) if k < len(r) else None for k in c]
                        if vs and None not in vs:
                            rate.da = round(sum(vs), 2)
                            rate.refs["da"] = _ref(ti, r[c[-1]])
                        continue
                    parts = _sum(r[c].text) if c < len(r) else None
                    v = parts[2] if parts else amount(r[c].text) if c < len(r) else None
                    if v is None:
                        continue
                    if kind in ("base_day", "base_month"):
                        basic[kind[5:]] = (v, c)
                        continue
                    if parts:
                        rate.base, rate.da, _ = parts
                        if kind == "sum":  # no period printed: nobody's monthly wage is under 2,000
                            kind = "day" if v < 2000 else "month"
                        rate.base_period = kind
                        rate.refs["base"] = rate.refs["da"] = _ref(ti, r[c])
                    elif kind == "sum":
                        continue
                    setattr(rate, kind, v)
                    rate.refs[kind] = _ref(ti, r[c])
                if len(basic) == 2 and basic["day"][0]:
                    n = basic["month"][0] / basic["day"][0]
                    rate.days = round(n) if abs(n - round(n)) < 0.05 and 24 <= n <= 31 else None
                if basic:
                    want = "month" if rate.month is not None else "day" if rate.day is not None else next(iter(basic))
                    if want in basic:
                        rate.base, c = basic[want]
                        rate.base_period = want
                        rate.refs["base"] = _ref(ti, r[c])
                        ds = dates(heads[c])
                        rate.base_date = str(ds[0]) if ds else None
                if rate.base is None and rate.da is not None and before and before.month is not None:
                    # Two half-years in one table: the second starts from the first one's total.
                    rate.base, rate.base_date, rate.base_period = before.month, before.effective, "month"
                    rate.refs["base"] = before.refs["month"]
                before = rate
                for c in cols.get("other_bases", []):
                    ds, v = dates(heads[c]), number(r[c].text) if c < len(r) else None
                    if ds and v and re.search(r"total", heads[c], re.I):
                        k = roles[c][1] or "month"
                        out.append(Rate(cat, label, str(ds[0]), scope=scope, zone=zone, refs={k: _ref(ti, r[c])}, **{k: v}))
                if rate.base_date and rate.da is None and len(basic) == 2 and len(blocks) == 1:
                    # Old rate beside new, both whole: the old one is the rate for its own dates.
                    out.append(Rate(cat, label, rate.base_date, basic["day"][0], basic["month"][0], scope=scope, zone=zone, refs={k: _ref(ti, r[basic[k][1]]) for k in basic}))
                if rate.day is None and rate.month is None:
                    if rate.base is None:
                        continue
                    rate.total_only = False
                    rate.doubts.append("The order prints the parts of the wage but no total.")
                out.append(rate)
        if _misfit(out[first:], sums := _sums(t, cat_col)):
            out[first:] = _by_adding(ti, t, cat_col, sums, near or page_eff, area, work)
    said = re.search(r"above rates.{0,40}? effective from\W{0,3}(.{6,30})", re.sub(r"\s+", " ", re.sub(r"</?\w+>", "", page_text)), re.I)
    if said and (ds := dates(said[1])) and len({r.effective for r in out}) == 1:  # Meghalaya: the heading still names the half-year before
        for r in out:
            r.effective = str(ds[0])
    for r in out:
        if r.effective and r.effective[5:] in ("03-31", "06-30", "09-30", "12-31"):  # the last day of a half-year is when rates end
            r.effective = str(page_eff) if page_eff and str(page_eff)[5:] != r.effective[5:] else None
    return out


MARATHI = "Small Marathi digits are often misread, १ for ९ above all. Check the marked cell."


def _own_sums(ti: int, t: Table, cat_col: int, page_text: str) -> list[Rate] | None:
    """Maharashtra's Marathi summary prints basic + allowance = total for zone 1, then 2, then 3, on every row. Its small
    Marathi digits are often misread and its headings often shifted, so a wage is given only when its own sum holds,
    and its zone is its place in the row. A sum can hold and still be misread, when १ was taken for ९ in two of its
    figures, so every one of these wages carries a warning. None when this is some other table."""
    if "परिमंडळ" not in page_text:
        return None
    found, held, seen = [], 0, 0
    for r in t.grid:
        if cat_col >= len(r) or not (cat := category(r[cat_col].text)):
            continue
        cells = [c for i, c in enumerate(r) if i > cat_col and c is not r[i - 1] and amount(c.text)]
        if len(cells) % 3 or not 1 <= len(cells) // 3 <= 3:
            continue  # a figure is missing, or the row has places other than the three zones
        for z in range(len(cells) // 3):
            a, b, c = cells[3 * z: 3 * z + 3]
            x, y, w = amount(a.text), amount(b.text), amount(c.text)
            seen += 1
            if abs(x + y - w) < 1:
                held += 1
                found.append(Rate(cat, r[cat_col].text, None, month=w, base=x, da=y, scope=_scope(r, cat_col, {}), zone=f"परिमंडळ {z + 1}",
                                  refs={"base": _ref(ti, a), "da": _ref(ti, b), "month": _ref(ti, c)}, doubts=[MARATHI]))
    return found if seen >= 3 and held else None


def _sums(t: Table, cat_col: int) -> tuple[list[list[Cell]], list[tuple[int, int, int]], list[tuple[int, int]]]:
    """What the figures themselves say about the columns: the rows of worker classes, every a + b = c that holds in
    all of them, and every month and day of the same wage, 26 or 30 days apart."""
    rows = [r for r in t.body if cat_col < len(r) and category(r[cat_col].text) and sum(amount(c.text) is not None for c in r) > 1]
    if len(rows) < 3:
        return rows, [], []
    v = {c: x for c in range(t.n_cols) if c != cat_col and None not in (x := [amount(r[c].text) if c < len(r) else None for r in rows]) and len(set(x)) > 1}
    for c in range(t.n_cols):  # an allowance can be the same for every class, so it need not differ
        if c != cat_col and c not in v and all(c < len(r) and amount(r[c].text) for r in rows):
            v[c] = [amount(r[c].text) for r in rows]
    adds = [(a, b, c) for c in v for a in v for b in v if len({a, b, c}) == 3 and v[a][0] >= v[b][0] > 0 and all(abs(x + y - z) < 1 for x, y, z in zip(v[a], v[b], v[c]))]
    pairs = [(m, d) for m in v for d in v if m != d and any(all(y and abs(x / k - y) < 1 for x, y in zip(v[m], v[d])) for k in (26, 30))]
    return rows, adds, pairs


def _misfit(rates: list[Rate], sums) -> bool:
    """The headings do not sit over their columns: most wages found are no possible wage, or the table itself adds something to them."""
    rows, adds, _ = sums
    whole = {(r.refs[k].row, r.refs[k].col) for r in rates for k in ("day", "month") if k in r.refs}
    part = {(r[x].row, r[x].col) for a, b, c in adds for r in rows if (r[c].row, r[c].col) not in whole for x in (a, b)}

    def bad(r: Rate) -> bool:
        if r.base and r.da and any(abs(r.base + r.da - v) < 1 for v in (r.day, r.month) if v):
            return False  # its parts add up, so the headings fit, and a bad figure beside them is a misread digit
        return (r.day is not None and not 40 <= r.day <= 3000 or r.month is not None and not 1000 <= r.month <= 90000 or bool(r.day and r.month) and not 20 <= r.month / r.day <= 31.5
                or any((r.refs[k].row, r.refs[k].col) in part for k in ("day", "month") if k in r.refs) or r.day is None and r.month is None and bool(adds))
    return not rates and bool(adds) or sum(map(bad, rates)) * 2 > len(rates)


ADDED = "The headings of this table do not stand over their columns, so the wage was found by adding. Check the marked cell."


def _by_adding(ti: int, t: Table, cat_col: int, sums, near, area: str, work: str) -> list[Rate]:
    """The wages of a table whose headings cannot be used: the figures that others add up to. Only when it is clear
    which date each belongs to, or there is one wage for each class."""
    rows, adds, pairs = sums
    ends = {c: (a, b) for a, b, c in adds}
    starts = list(dict.fromkeys(d for r in t.grid[:t.n_header] for c in r for d in dates(english(c.text))[:1]))
    days = {d for _, d in pairs}
    last = [c for c in ends if c not in days and not any(c in (a, b) for a, b, _ in adds)] or [c for c in ends if not any(c in (a, b) for a, b, _ in adds)]
    last.sort()
    if len(last) > 1 and len(starts) != len(last) or not last:
        return []
    out = []
    for i, c in enumerate(last):
        when = starts[i] if len(last) > 1 else near or max(starts, default=None)
        size = sorted(amount(r[c].text) for r in rows)[len(rows) // 2]
        kind = "month" if size > 3000 else "day"
        day = next((d for m, d in sorted(pairs, key=lambda p: (p[1] < c, abs(p[1] - c))) if m == c), None)
        for r in rows:
            a, b = ends[c]
            rate = Rate(category(r[cat_col].text), r[cat_col].text, str(when) if when else None, base=amount(r[a].text), da=amount(r[b].text), base_period=kind,
                        scope=work, zone=area, refs={"base": _ref(ti, r[a]), "da": _ref(ti, r[b]), kind: _ref(ti, r[c])}, doubts=[ADDED], **{kind: amount(r[c].text)})
            if kind == "month" and day is not None:
                rate.day, rate.refs["day"] = amount(r[day].text), _ref(ti, r[day])
            out.append(rate)
    return out


_TITLE = re.compile(r"\b(per day|daily|per month|monthly)\s*(?:rates?|wages?|minimum wages?)?\W*$", re.I)
_GROUP = re.compile(r"['\"‘’“”]([कखगघ])['\"‘’“”]?\s*(?:श्रेणी|category)", re.I)  # Jharkhand sorts employments into groups क and ख


def set_notes_aside(t: Table) -> None:
    """Andhra Pradesh prints the index and the dates in the first rows of the table, above the headings."""
    if t.notes or category(" ".join(c.text for c in t.grid[0])):
        return
    for i, r in enumerate(t.grid[:9]):
        texts = {c.text for c in r if c.text}
        if len(texts) > 2 and not any(is_value(x) for x in texts) and sum(is_wage_heading(x) and len(x) < 60 for x in texts) > 1:
            above = [[c.text for k, c in enumerate(q) if c.text and (not k or c is not q[k - 1])] for q in t.grid[:i]]
            told = sum(any(is_value(x) or re.fullmatch(r"[\d./-]{6,10}", x) for x in q[1:]) for q in above)
            if told and told >= len(above) - 1:  # 'Per point rate: shown against each category' has no figure
                t.notes, t.n_header = i, i + guess_header_rows(t.grid[i:])
                t.before = "\n".join([t.before, *(" ".join(q) for q in above)])
            return


_PART = {"basic": "Basic wage", "vda": "VDA", "da": "VDA", "total": "Total wage"}


def _parts_across(t: Table) -> Table:
    """Karnataka prints Basic, VDA and Total one under the other. Side by side they are one row for each worker."""
    name = lambda c: _PART.get(re.sub(r"[^a-z]", "", c.text.lower()))  # noqa: E731
    k = next((k for k in range(min(t.n_cols, 4)) if sum(name(r[k]) == "Total wage" for r in t.grid) and sum(name(r[k]) == "VDA" for r in t.grid)), None)
    if k is None:
        return t
    first = next(i for i, r in enumerate(t.grid) if name(r[k]))
    top = [r for r in t.grid[:first] if not (r[0].text and all(c is r[0] or not c.text for c in r))]  # headings, without the class rows
    wide = [c for c in range(t.n_cols) if c > k]
    head = [[*r[: k + 1], *(r[c] for c in wide for _ in range(3))] for r in top]
    blank = Cell("", 0, 0)
    head.append([*(blank for _ in range(k + 1)), *(Cell(p, 0, c) for c in wide for p in ("Basic wage", "VDA", "Total wage"))])
    body, held, label = [], {}, None
    for r in t.grid[len(top) if first == len(top) else 0 :]:
        if any(r is x for x in top):
            continue
        if part := name(r[k]):
            label = label or r[:k]
            if part in held:
                held = {}  # a part is missing: nothing is guessed
            held[part] = r
            if part == "Total wage":
                body.append([*label, r[k], *(held[p][c] if p in held else blank for c in wide for p in ("Basic wage", "VDA", "Total wage"))])
                held, label = {}, None
        elif r[0].text and all(c is r[0] or not c.text for c in r):
            body.append([*r[: k + 1], *(r[c] if r[c] is r[0] else blank for c in wide for _ in range(3))])
    return Table(head + body, t.caption, t.before, len(head))


def _classes_down(t: Table) -> Table:
    """Maharashtra prints the classes across the top and the zones down the side. Turned on its side it is like the rest."""
    if t.notes or len(t.grid) < 2:
        return t
    top, down = t.grid[0], [r[0].text for r in t.grid[1:]]
    cols = [c for c in range(1, t.n_cols) if len(top[c].text) < 30 and category(top[c].text)]
    roman = lambda x: re.fullmatch(r"\W*(?:zone\W*)?(i{1,3}|iv|[a-d])\W*", x, re.I)  # noqa: E731
    named = re.fullmatch(r"\W*(zone|area)s?\W*", top[0].text, re.I)
    if len(cols) > 1 and named and all(roman(x) for x in down if x):
        rows = [r for r in t.grid[1:] if r[0].text]
        head = [Cell("Category", 0, 0), *(replace(r[0], text=f"{named[1].title()} {roman(r[0].text)[1].upper()}") for r in rows)]
        return Table([head, *([top[c], *(r[c] for r in rows)] for c in cols)], t.caption, t.before, 1)
    said = {_role(english(x)) and _role(english(x))[0] for x in down}
    if len({category(top[c].text) for c in cols}) == len(cols) > 1 and not category(top[0].text) and {"da", "total"} <= said | {"da" if re.search("allowance", english(x), re.I) else None for x in down}:
        rows = t.grid[1:]  # Basic, allowance and total down the side, as SEEPZ prints them
        for i in range(2, len(rows)):
            if all(None not in (v := [amount(rows[k][c].text) for k in (i - 2, i - 1, i)]) and abs(v[0] + v[1] - v[2]) < 1 for c in cols):
                rows = rows[: i + 1]  # below the wage stands house rent, which another law asks for
                break
        return Table([[Cell("Category", 0, 0), *(r[0] for r in rows)], *([top[c], *(r[c] for r in rows)] for c in cols)], t.caption, t.before, 1)
    if named and sum(bool(roman(c.text)) for c in top[1:]) > 1 and any(category(x) for x in down):  # 'Zone | I | II | III'
        return Table([[top[0], *(replace(c, text=f"{named[1].title()} {m[1].upper()}") if (m := roman(c.text)) else c for c in top[1:])], *t.grid[1:]], t.caption, t.before, 1)
    return t


def _plain_zones(t: Table, heads: dict, roles: dict) -> None:
    """Telangana's columns say only 'Zone-I'. That they are wages, and for a month, is in the title above the table."""
    title = english(t.before)[-200:]
    if any(roles.values()) or not re.search(r"\bwages?\b|\brates?\b|\ballowance\b", title, re.I):
        return
    for c, h in heads.items():
        vs = [v for r in t.body if c < len(r) and (v := amount(r[c].text)) is not None]
        if _zone(h) and len(vs) * 2 > len(t.body):
            per = "month" if re.search(r"\bmonth(?:ly)?\b", title, re.I) else "day" if re.search(r"\b(?:day|daily)\b", title, re.I) else ""
            roles[c] = ("total", per or ("day" if max(vs) < 2000 else "month"))  # nobody's monthly wage is under 2,000


def _dates_by_side(heads: dict[int, str], cat_col: int) -> None:
    """Madhya Pradesh prints the old half-year left of the classes and the new one right. A heading cell read one column
    too wide would put a new date over an old figure, so one odd date next to the classes gives way to its own side."""
    right = [c for c in heads if c > cat_col]
    if len(right) > 3 and not dates(heads[right[-1]]) and len({str(dates(heads[c])[:1]) for c in right[:-1]}) == 1 and dates(heads[right[0]]):
        heads[right[-1]] += " | " + dates(heads[right[0]])[0].strftime("%d.%m.%Y")  # read one column too narrow
    side = [c for c in heads if c < cat_col]
    ds = [dates(heads[c]) for c in side]
    if len(side) > 3 and all(ds) and any(dates(h) for c, h in heads.items() if c > cat_col):
        first = [d[0] for d in ds]
        if len(set(first[:-1])) == 1 and first[-1] != first[0]:
            heads[side[-1]] = re.sub(r"\d{1,2}[./-]\d{1,2}[./-]\d{4}", first[0].strftime("%d.%m.%Y"), heads[side[-1]], count=1)


def _lowest_of_four(t: Table, cat_col: int) -> Cell | None:
    """The first row, when its class could not be read and semi-skilled, skilled and highly skilled follow at rising rates."""
    if len(t.body) != 4 or any(cat_col >= len(r) for r in t.body):
        return None
    names, top = [category(r[cat_col].text) for r in t.body], [max((amount(c.text) or 0 for c in r), default=0) for r in t.body]
    cell = t.body[0][cat_col]
    return cell if names == [None, "semi-skilled", "skilled", "highly skilled"] and cell.text and top == sorted(set(top)) else None


def _area_above(t: Table) -> str:
    """The one area named in the text above a table: '"A" category areas shall be paid ...'."""
    if m := re.search(r"\(\s*श्रेणी\W{0,3}(प्रथम|द्वितीय|तृतीय)\s*\)\W*$", t.before):  # Uttar Pradesh, from April 2026
        return f"श्रेणी-{m[1]}"
    found = {z for m in re.finditer(r"\b(?:zone|area)\W{0,3}(?:iv|iii|ii|i|[A-D])\b", english(t.before)) if (z := _zone(m[0]))}
    found = found or {f"Area {x}" for x in re.findall(r"[\"'“‘]([A-D])[\"'”’]\s*category\s*areas?\b", t.before, re.I)}
    return found.pop() if len(found) == 1 else ""


def _one_worker_each(r: list[Cell], cat_col: int) -> list[list[Cell]]:
    """'Semi-skilled (A) (B)' with two figures in every cell of the row is two rows. Each keeps the printed cell it is in."""
    if cat_col >= len(r):
        return [r]
    n = len(re.findall(r"\(\s*[a-d]\s*\)", english(r[cat_col].text), re.I))
    cells = [re.findall(r"\d[\d,]*(?:\.\d+)?", c.text) for c in r]
    filled = [k for k, v in enumerate(cells) if k > cat_col and v]
    if n < 2 or r[cat_col].rowspan > 1 or not filled or any(len(cells[k]) != n for k in filled):
        return [r]
    return [[replace(c, text=cells[k][i]) if k in filled else c for k, c in enumerate(r)] for i in range(n)]


def _start_that_adds_up(t: Table, cols: dict) -> None:
    """Of several figures an allowance could be added to, the one that gives the printed total in most rows."""
    for k in ("month", "day"):
        if "base_" + k not in cols or k not in cols or "da" not in cols or not cols.get("other_bases"):
            continue

        def fits(c):
            n = 0
            for r in t.body:
                v = [number(r[i].text) if i < len(r) else None for i in (c, *cols["da"], cols[k])]
                n += None not in v and abs(sum(v[:-1]) - v[-1]) < 1
            return n
        old = cols["base_" + k]
        best = max([old, *cols["other_bases"]], key=fits)
        if fits(best) > fits(old):
            cols["base_" + k] = best
            cols["other_bases"] = [c for c in [old, *cols["other_bases"]] if c != best]


def _find_what_adds_up(t: Table, roles: dict, cols: dict) -> None:
    """When start + allowance does not give the printed total, look for the two columns that do."""
    for k in ["month"] if "month" in cols else ["day"]:
        if k not in cols or "da" not in cols and "base_" + k not in cols:
            continue
        rows = [[amount(c.text) for c in r] + [None] * (t.n_cols - len(r)) for r in t.body]

        def fits(b, das):
            n = 0
            for v in rows:
                x = [v[i] for i in (b, *das, cols[k])]
                n += None not in x and abs(sum(x[:-1]) - x[-1]) < 1
            return n
        whole = sum(v[cols[k]] is not None for v in rows)
        if whole < 2 or fits(cols.get("base_" + k, cols[k]), cols.get("da", [])) * 2 > whole:
            continue
        near = [c for c in range(cols[k]) if roles.get(c) and roles[c][1] in ("", k)]
        best = max(((fits(b, [d]), b, d) for b in near for d in near if b != d and roles[d][0].startswith("da") and roles[b][0] != "da"), default=(0, 0, 0), key=lambda x: x[0])
        if best[0] * 5 >= whole * 4:
            cols["base_" + k], cols["da"] = best[1], [best[2]]
            cols.pop("other_bases", None)
            return


def _dated_above(blocks: list, before: str) -> list:
    """Two blocks of columns side by side, and above the table the two spans of dates they are for."""
    if len(blocks) < 2 or any(eff for eff, _, _ in blocks) or len({z for _, z, _ in blocks}) > 1:
        return blocks
    starts = [d[0] for m in re.finditer(r"with effect from (\S+)", english(before)) if (d := dates(m[1]))]
    return [(d, z, c) for d, (_, z, c) in zip(starts, blocks)] if len(starts) == len(blocks) else blocks


def _ref(ti: int, c: Cell) -> Ref:
    return Ref(ti, c.row, c.col, c.text)


def _category_column(t: Table) -> int | None:
    best, hits = None, 0
    for c in range(t.n_cols):
        n = len({r[c].row for r in t.body if c < len(r) and category(r[c].text)})
        if n > hits:
            best, hits = c, n
    return best


NOTICE = re.compile(r"notification|\bnos?\b.*\bdate", re.I)  # a column that names the notice behind a rate, not the work


def _scope(row: list[Cell], cat_col: int, heads: dict) -> str:
    parts = []
    for c in range(cat_col):
        txt = row[c].text
        if txt and not re.fullmatch(r"\W*\w{0,4}\W*", txt) and not category(txt) and not is_value(txt) and not NOTICE.search(heads.get(c, "")):
            parts.append(txt)
    return " ".join(parts)


def _parts_are_not_totals(roles, heads) -> None:
    """Assam prints 'Wage per day 240' beside 'Total Wages per month 10138.75'.

    240 is only the basic part. So when an allowance column is followed by a total, any wage
    column to the left of the first allowance is a part, whatever its header calls itself.
    """
    plain = {c: [w for x in h.split(" | ") if len(w := re.sub(r"[\d\W]|with effect from", "", x)) > (12 if dates(x) else 0)] for c, h in heads.items()}
    order = [c for c in sorted(roles) if roles[c]]
    starts = [c for c in order if plain[c] and plain[c] == plain[order[0]]] or [0]  # a second period repeats the first one's headings
    for a, b in zip(starts, [*starts[1:], 10**6]):
        block = {c: r for c, r in roles.items() if r and a <= c < b}
        das = [c for c, r in block.items() if r[0] in ("da", "da_total")]
        if das and any(r[0] == "total" and c > min(das) for c, r in block.items()):
            for c, r in block.items():
                if r[0] == "total" and c < min(das):
                    roles[c] = ("base", r[1])


def _zone(head: str) -> str:
    m = re.search(r"\b(zone|area|class)\W{0,3}(iv|iii|ii|i|[a-d]|\d)\b", head, re.I)
    if m:
        return f"{m[1].title()} {m[2].upper()}"
    m = re.search(r"(?:^|[\s'‘’\"(])([A-D])['‘’\")]*(?:\s+(?i:area))?\W*$", head) if re.search(r"\barea\b", head, re.I) else None
    if m:
        return f"Area {m[1]}"
    m = re.search(r"\b(above|below) ground\b", head, re.I)
    return f"{m[1].title()} ground" if m else ""


def _periods(roles, heads, totals) -> list[tuple[dt.date | None, str, dict]]:
    """Group columns into effective periods and zones. Delhi's 2020 order prints two periods in one table."""
    groups: list[tuple[dt.date | None, str, dict]] = []
    for c in totals:
        ds = dates(heads[c])
        eff, zone = ds[0] if ds else None, _zone(heads[c])
        # Punjab stacks the monthly, daily and hourly rate inside one cell.
        stacked = re.search(r"monthly\W+daily|month\W+day", heads[c], re.I)
        period = "stack" if stacked else roles[c][1] or "month"
        if groups and re.search(r"rounded", heads[c], re.I) and groups[-1][0] == eff:
            groups[-1][2][period] = c  # the same rate again, rounded: that is the one paid
            continue
        for g in groups:
            same = g[1] == zone or not zone and " | " in g[1] and is_hindi(g[1]) and g[1].split(" | ")[0] == heads[c].split(" | ")[0]
            if g[0] == eff and same and period not in g[2]:
                g[2][period] = c
                break
        else:
            if any(g[0] == eff and g[1] == zone for g in groups) and not zone and not _GROUP.search(heads[c]) and is_hindi(heads[c]):
                zone = heads[c]  # nothing but the heading tells the two apart
                first = next(i for i, g in enumerate(groups) if g[0] == eff and not g[1])
                if heads[groups[first][2].get(period, c)] != zone:
                    groups[first] = (eff, heads[groups[first][2].get(period, c)], groups[first][2])
                else:
                    zone = ""
            groups.append((eff, zone, {period: c}))
    if not groups:
        if not any(r and r[0] == "base" for r in roles.values()):
            return []
        groups = [(None, "", {})]
    dated = [g for g in groups if g[0]]
    undated = [g for g in groups if not g[0]]
    if dated and undated:  # an undated total beside dated ones belongs to the newest
        for g in undated:
            for k, c in g[2].items():
                max(dated, key=lambda x: x[0])[2].setdefault(k, c)
        groups = dated
    begin = min((min(g[2].values()) for g in groups if g[2]), default=0)
    apart = {c: _zone(heads[c]) for c, r in roles.items() if r and r[0] in ("base", "da") and c < begin}
    if len(groups) > 1 and len({z for z in apart.values() if z}) > 1 and all(z for _, z, _ in groups):
        # Andhra Pradesh: starting rate for both zones, allowance for both zones, then the total for both zones.
        for _, zone, cols in groups:
            mine = [c for c, z in apart.items() if z in ("", zone)]
            for c in mine:
                if roles[c][0] == "base":
                    cols["base_" + (roles[c][1] or ("day" if "day" in cols and "month" not in cols else "month"))] = c
            if das := [c for c in mine if roles[c][0] == "da"]:
                cols["da"] = das
        return groups
    left = -1
    for _, _, cols in sorted(groups, key=lambda g: min(g[2].values(), default=0)):
        first = min(cols.values(), default=10**6)
        das = []
        for c in sorted(roles):
            if left < c < first and roles[c]:
                kind, period = roles[c]
                if kind == "base":
                    k = "base_" + (period or ("day" if "day" in cols and "month" not in cols else "month"))
                    if k in cols:  # an earlier full rate and the basic wage can both stand to the left
                        cols.setdefault("other_bases", []).append(cols[k])
                    cols[k] = c
                elif kind == "da":
                    das.append(c)
                elif kind == "da_total":
                    # 'Total V.D.A.' already holds the new part; 'previous VDAs' does not.
                    das = [c] if re.search(r"total", heads[c], re.I) else das + [c]
        left = max((c for c in cols.values() if isinstance(c, int)), default=left)
        if das:  # with a monthly and a daily allowance printed, only one of them belongs in the sum
            cols["da"] = [c for c in das if roles[c][1] in ("", "month" if "month" in cols else "day")] or das
    return groups
