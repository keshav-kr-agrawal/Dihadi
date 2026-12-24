"""From a table on an order to wage-rate records that know the cell they came from."""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import asdict, dataclass, field, replace

from .hindi import english
from .table import Cell, Table, is_value, number

CATEGORIES = [
    "unskilled", "semi-skilled", "skilled", "highly skilled",
    "non-matriculate", "matriculate", "graduate",
]


def category(text: str) -> str | None:
    """The skill class a row label names, with its grade kept: 'SKILLED-II' -> 'skilled ii'."""
    t = re.sub(r"[\s\-–_/.()]+", " ", english(text).lower()).strip()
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
_LONG = re.compile(r"\b(\d{1,2})\s*(?:st|nd|rd|th|ª?t)?\s*(?:day\s+)?(?:of\s+)?([a-z]{3,9})\.?,?\s+(\d{4})\b", re.I)


def dates(text: str) -> list[dt.date]:
    found = []
    t = re.sub(r"(?<=\d)\s+(?=[./]\s*\d)|(?<=[./])\s+(?=\d)", "", text)
    for m in _DATE.finditer(t):
        d, mo, y = int(m[1]), int(m[2]), int(m[3])
        found.append((m.start(), d, mo, y + 2000 if y < 100 else y))
    for m in _LONG.finditer(t):
        mo = _MONTHS.get(m[2][:3].lower())
        if mo:
            found.append((m.start(), int(m[1]), mo, int(m[3])))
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
        r"(?:w\.? ?e\.? ?f\.?|with effect from|effective (?:from|for)|payable from|period (?:starting )?from|come into force (?:on|from))\W{0,4}(.{0,40})",
    ]
    hits: list[dt.date] = []
    for p in pats:
        for m in re.finditer(p, t, re.I):
            ds = dates(m[1])
            if ds:
                hits.append(ds[0])
    if not hits and signed and re.search(r"with immediate effect", t, re.I):
        return dt.date.fromisoformat(signed)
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
NOT_WAGE = re.compile(r"food|lodging|index|points?|s(?:l|r|\.)?\.? ?no\b|serial|increase of", re.I)


def _role(head: str) -> tuple[str, str] | None:
    """(kind, period) for a column, from the headers stacked above it."""
    h = head
    if NOT_WAGE.search(h) or re.search(r"per\W{0,3}hour|hourly", h, re.I) and not (DAY.search(h) or MONTH.search(h)):
        return None
    period = "day" if DAY.search(h) else "month" if MONTH.search(h) else ""
    has_total = re.search(r"total (min|wage|rate)|with v\.?d|including|after adding|incl", h, re.I)
    if DA.search(h) and not has_total:
        return ("da_total" if re.search(r"total|cumulat|previous", h, re.I) else "da"), period
    whole = re.search(r"basic min\w*\.? rates?", h, re.I)  # the full wage where a state fixes it without an allowance
    if OLD.search(h) and not has_total and not whole:
        return "base", period
    if NEW.search(h) or period:
        return "total", period
    return None


_SUM = re.compile(r"^\D{0,6}(\d[\d,]*(?:\.\d+)?)\D{0,8}\+\D{0,8}(\d[\d,]*(?:\.\d+)?)\D{0,8}=\D{0,8}(\d[\d,]*(?:\.\d+)?)\D*$")


def _sum(text: str) -> tuple[float, float, float] | None:
    """'523 + 317 = 840', a whole sum inside one cell."""
    m = _SUM.match(text.strip())
    return tuple(float(x.replace(",", "")) for x in m.groups()) if m else None


_WORK = re.compile(r"(?:employed|working) in\s+(?:employments? in\s+)?(.{4,400}?)\s*(?:w\.? ?e\.? ?f|shall|on the basis|:|\.\s|\.?$|\n)", re.I)


def work_named(page_text: str) -> str:
    """The kind of work a whole page is about, when it says 'employees employed in Agriculture'."""
    for m in _WORK.finditer(re.sub(r"<[^>]+>", " \n", re.sub(r"</?(?:b|i|u|strong|em|su[bp])>", "", page_text))):
        w = " ".join(m[1].split())
        if not re.search(r"\bstate\b|scheduled|\ball\b|union territory|\boffices?\b|government", w, re.I):
            return w
    return ""


def read_rates(tables: list[Table], page_text: str = "") -> list[Rate]:
    """Every wage rate in a page's tables. Columns are understood from their headers alone."""
    out: list[Rate] = []
    page_eff = effective_date(page_text)
    page_work = work_named(page_text)
    area = ""
    for ti, t in enumerate(tables):
        area = _area_above(t) or area
        cat_col = _category_column(t)
        if cat_col is None:
            continue
        heads = {c: english(t.header_path(c)) for c in range(t.n_cols) if c != cat_col}
        roles = {c: _role(h) for c, h in heads.items()}
        for c in roles:
            cells = [x for x in (r[c].text for r in t.body if c < len(r)) if x.strip()]
            if cells and sum(_sum(x) is not None for x in cells) * 2 > len(cells):
                roles[c] = ("total", (roles[c] or ("", ""))[1] or "sum")
        titled = _TITLE.search(english(t.before))
        if titled and len({r[1] for r in roles.values() if r and r[1]}) < 2:  # 'Monthly rates' right above the table
            roles = {c: r and (r[0], "month" if titled[1].lower().endswith(("month", "monthly")) else "day") for c, r in roles.items()}
        _parts_are_not_totals(roles, heads)
        totals = [c for c, r in roles.items() if r and r[0] == "total"]
        near = effective_date(t.before)
        blocks = _periods(roles, heads, totals)
        for _, _, cols in blocks:
            _start_that_adds_up(t, cols)
        stacked = [cols["stack"] for _, _, cols in blocks if "stack" in cols]
        below: dict[int, list[list[Cell]]] = {}
        body = [q for r in t.body for q in _one_worker_each(r, cat_col)]
        for r in body:
            if cat_col < len(r):
                below.setdefault(r[cat_col].row, []).append(r)
        for r in body:
            if cat_col >= len(r) or stacked and r is not below[r[cat_col].row][0]:
                continue
            label = r[cat_col].text
            cat = category(label)
            if not cat:
                continue
            grades, mates = re.findall(r"\(\s*([a-d])\s*\)", english(label), re.I), below[r[cat_col].row]
            if len(grades) > 1 and len(grades) == len(mates):  # 'Semi-skilled (A) (B)' beside two rows of figures
                cat = category(re.sub(r"\(\s*[a-d]\s*\)", "", english(label), flags=re.I)) + " " + grades[[x is r for x in mates].index(True)].lower()
            row_scope = _scope(r, cat_col, heads) or page_work
            before: Rate | None = None
            for eff, zone, cols in blocks:
                group = _GROUP.search(heads[min(c for k, c in cols.items() if isinstance(c, int))]) if any(isinstance(c, int) for c in cols.values()) else None
                scope = " ".join(x for x in (row_scope, group and group[1]) if x)
                zone = zone or area
                rate = Rate(cat, label, scope=scope, zone=zone)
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
                rate.effective = str(eff or near or page_eff) if (eff or near or page_eff) else None
                basic = {}
                for kind, c in cols.items():
                    if kind == "other_bases":
                        continue
                    if kind == "da":
                        vs = [number(r[k].text) if k < len(r) else None for k in c]
                        if vs and None not in vs:
                            rate.da = round(sum(vs), 2)
                            rate.refs["da"] = _ref(ti, r[c[-1]])
                        continue
                    parts = _sum(r[c].text) if c < len(r) else None
                    v = parts[2] if parts else number(r[c].text) if c < len(r) else None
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
    return out


_TITLE = re.compile(r"\b(per day|daily|per month|monthly)\s*(?:rates?|wages?|minimum wages?)?\W*$", re.I)
_GROUP = re.compile(r"['\"‘’“”]([कखगघ])['\"‘’“”]?\s*श्रेणी")  # Jharkhand sorts employments into groups क and ख


def _area_above(t: Table) -> str:
    """The one area named in the text above a table: '"A" category areas shall be paid ...'."""
    found = {z for m in re.finditer(r"\b(?:zone|area)\W{0,3}(?:iv|iii|ii|i|[A-D])\b", english(t.before)) if (z := _zone(m[0]))}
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


def _ref(ti: int, c: Cell) -> Ref:
    return Ref(ti, c.row, c.col, c.text)


def _category_column(t: Table) -> int | None:
    best, hits = None, 0
    for c in range(min(t.n_cols, 6)):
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
    das = [c for c, r in roles.items() if r and r[0] in ("da", "da_total")]
    if not das:
        return
    first = min(das)
    if any(r and r[0] == "total" and c > first for c, r in roles.items()):
        for c, r in roles.items():
            if r and r[0] == "total" and c < first:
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
        for g in groups:
            if g[0] == eff and g[1] == zone and period not in g[2]:
                g[2][period] = c
                break
        else:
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
    left = -1
    for _, _, cols in sorted(groups, key=lambda g: min(g[2].values(), default=0)):
        first = min(cols.values(), default=10**6)
        das = []
        for c in sorted(roles):
            if left < c < first and roles[c]:
                kind, period = roles[c]
                if kind == "base":
                    k = "base_" + (period or "month")
                    if k in cols:  # an earlier full rate and the basic wage can both stand to the left
                        cols.setdefault("other_bases", []).append(cols[k])
                    cols[k] = c
                elif kind == "da":
                    das.append(c)
                elif kind == "da_total":
                    # 'Total V.D.A.' already holds the new part; 'previous VDAs' does not.
                    das = [c] if re.search(r"total", heads[c], re.I) else das + [c]
        left = max((c for c in cols.values() if isinstance(c, int)), default=left)
        if das:
            cols["da"] = das
    return groups
