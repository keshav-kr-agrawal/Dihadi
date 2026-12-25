"""Turn the HTML or Markdown that Patram writes into a plain grid of cells.

Merged cells are repeated into every position they cover, and each position remembers the
cell it came from, so an answer can always be traced back to one printed cell.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser


@dataclass(frozen=True)
class Cell:
    text: str
    row: int  # where the printed cell starts
    col: int
    rowspan: int = 1
    colspan: int = 1
    header: bool = False


@dataclass
class Table:
    grid: list[list[Cell]]
    caption: str = ""
    before: str = ""  # the text printed just above the table
    n_header: int = field(default=-1)
    notes: int = 0  # rows of information printed inside the table, above its headings

    def __post_init__(self):
        if self.n_header < 0:
            self.n_header = guess_header_rows(self.grid)

    @property
    def n_rows(self) -> int:
        return len(self.grid)

    @property
    def n_cols(self) -> int:
        return max((len(r) for r in self.grid), default=0)

    @property
    def body(self) -> list[list[Cell]]:
        return self.grid[self.n_header:]

    def header_path(self, col: int) -> str:
        """Every header text above a column, top to bottom, without repeats."""
        out: list[str] = []
        for r in self.grid[self.notes : self.n_header]:
            if col < len(r) and r[col].text and r[col].text not in out:
                out.append(r[col].text)
        return " | ".join(out)


_NUM = re.compile(r"\d")
_VALUE = re.compile(r"^\W*(?:rs\.?|inr|₹|\$)?\W*[\d][\d,. ]*\s*(?:/-|/|-|%|p\.?[md]\.?|per (?:day|month))?\W*$", re.I)
_DATEISH = re.compile(r"\b\d{1,2}[./-]\d{1,2}[./-]\d{2,4}\b")


def is_value(text: str) -> bool:
    if re.fullmatch(r"[^\d]{0,6}\d[\d,.]*[^\d=]{1,16}\d[\d,.]*\D{0,8}=\D{0,8}\d[\d,.]*\D{0,4}", text.strip()):  # 523 + 317 = 840
        return True
    return bool(_VALUE.match(text.strip())) and not _DATEISH.search(text)


def guess_header_rows(grid: list[list[Cell]]) -> int:
    """Rows printed as headers, or else the rows above the first row that carries values."""
    if not grid:
        return 0
    n = 0
    for r in grid:
        if r and all(c.header for c in r):
            n += 1
        else:
            break
    if n == len(grid):
        n = 0
    numbered = False
    for i, r in enumerate(grid):
        rest = [c.text for c in r[1:]] or [c.text for c in r]
        filled = [t for t in rest if t.strip()]
        if numbered:
            return max(i, n) if n <= i else n  # nothing under the row that numbers the columns is a heading
        if i and len(r) > 1 and r[0].colspan == len(r) and not re.search(r"\d", r[0].text) and r[0].text:
            return i  # one cell across the whole table divides its rows, and is not a heading of its columns
        values = [t for t in filled if is_value(t)]
        if i < 3 and len(filled) > 1 and all(re.fullmatch(r"\W*(?:FY ?)?(?:19|20)\d\d\W*", t) for t in filled) and not re.search(r"\d", r[0].text):
            continue  # a row of years above a table of figures is a header
        numbering = filled and [re.sub(r"\D", "", t) for t in filled] == [
            str(k) for k in range(int(re.sub(r"\D", "", filled[0]) or 0), int(re.sub(r"\D", "", filled[0]) or 0) + len(filled))
        ] and len(filled) > 1 and int(re.sub(r"\D", "", filled[0]) or 9) <= 3
        numbered = numbering and len(filled) == len(rest) > 2 and re.fullmatch(r"\W*[01]?\W*", r[0].text)
        if filled and len(values) * 2 >= len(filled) and not numbering:
            return max(i, n) if n <= i else n
    return max(n, 1) if len(grid) > 1 else 0


def _too_tall(rows: list[list[tuple[str, int, int, bool]]]) -> list[list[tuple[str, int, int, bool]]]:
    """Mend a heading cell marked taller than it is printed.

    It shows as a second heading row that sticks out past the table by exactly the cells that were pushed aside.
    The width is taken from the plain rows below. Cells are shortened from the right until the row fits.
    """
    plain = [sum(c[2] for c in r) for r in rows if r and all(c[1] == 1 for c in r)]
    if len(rows) < 4 or not plain or len(rows[0]) < 2:
        return rows
    width = max(set(plain), key=plain.count)
    tall = [i for i, c in enumerate(rows[0]) if c[1] > 1]
    out = sum(rows[0][i][2] for i in tall) + sum(c[2] for c in rows[1]) - width
    if out <= 0 or sum(c[2] for c in rows[0]) != width or plain.count(width) < 2:
        return rows
    first = list(rows[0])
    for i in reversed(tall):
        if out <= 0:
            break
        text, _, cs, head = first[i]
        first[i] = (text, 1, cs, head)
        out -= cs
    return [first, *rows[1:]] if out == 0 else rows


def _lines_apart(rows: list) -> list:
    """Chhattisgarh's zones, written as three lines inside each cell of one row, are three rows.

    Only when one cell holds nothing but zone letters, a line each, and at least two others hold that many figures.
    Every other cell of the row stands beside all of the lines.
    """
    out = []
    for r in rows:
        lines = [[x.strip() for x in c[0].split("\n") if x.strip()] for c in r]
        n = next((len(x) for x in lines if len(x) > 1 and all(re.fullmatch(r"[A-Dअबवस]", v) for v in x)), 0)
        split = [bool(n) and len(x) == n and (all(map(is_value, x)) or all(len(v) == 1 for v in x)) for x in lines]
        if sum(split) < 3:
            out.append(r)
            continue
        for k in range(n):
            out.append([(x[k], 1, c[2], c[3]) if cut else (c[0], n, c[2], c[3]) for c, x, cut in zip(r, lines, split) if cut or not k])
    return out


def _expand(rows: list[list[tuple[str, int, int, bool]]]) -> list[list[Cell]]:
    rows = _too_tall(rows)
    grid: list[dict[int, Cell]] = [{} for _ in rows]
    for ri, row in enumerate(rows):
        ci = 0
        for text, rs, cs, head in row:
            while ci in grid[ri]:
                ci += 1
            rs = max(1, min(rs, len(rows) - ri))
            cell = Cell(text, ri, ci, rs, max(1, cs), head)
            for a in range(rs):
                for b in range(cell.colspan):
                    grid[ri + a].setdefault(ci + b, cell)
            ci += cell.colspan
    width = max((max(r) + 1 for r in grid if r), default=0)
    return [[r.get(c) or Cell("", ri, c) for c in range(width)] for ri, r in enumerate(grid)]


class _HTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables: list[dict] = []
        self.stack: list[dict] = []
        self.loose: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            t = {"rows": [], "cell": None, "caption": "", "incap": False, "before": " ".join(self.loose)[-600:], "thead": False}
            self.stack.append(t)
            self.tables.append(t)
            self.loose = []
        elif not self.stack:
            if tag in ("br", "p", "div", "h1", "h2", "h3", "li"):
                self.loose.append("\n")
            return
        t = self.stack[-1]
        if tag == "tr":
            t["cell"] = None
            t["rows"].append([])
        elif tag in ("td", "th"):
            if not t["rows"]:
                t["rows"].append([])

            def span(k):
                m = re.search(r"\d+", a.get(k) or "1")
                return min(int(m[0]) if m else 1, 60) or 1

            t["cell"] = [[], span("rowspan"), span("colspan"), tag == "th" or t["thead"]]
            t["rows"][-1].append(t["cell"])
        elif tag == "br" and t["cell"]:
            t["cell"][0].append("\n")
        elif tag == "caption":
            t["incap"] = True
        elif tag == "thead":
            t["thead"] = True

    def handle_endtag(self, tag):
        if not self.stack:
            return
        t = self.stack[-1]
        if tag == "table":
            self.stack.pop()
        elif tag in ("td", "th", "tr"):
            t["cell"] = None
        elif tag == "caption":
            t["incap"] = False
        elif tag == "thead":
            t["thead"] = False

    def handle_data(self, data):
        if not self.stack:
            self.loose.append(data)
            return
        t = self.stack[-1]
        if t["incap"]:
            t["caption"] += data
        elif t["cell"]:
            t["cell"][0].append(data)


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _two_figures(text: str) -> str:
    """'380' over '371' in one cell stays two figures. Joined by a space they would read as 380371."""
    lines = [x.strip() for x in text.split("\n") if x.strip()]
    apart = len(lines) > 1 and all(number(x) and number(x) >= 100 for x in lines) and number(" ".join(lines)) is not None
    return " / ".join(lines) if apart else text


def from_html(text: str) -> list[Table]:
    p = _HTML()
    p.feed(text)
    p.close()
    out = []
    for t in p.tables:
        rows = _lines_apart([[("".join(c[0]), c[1], c[2], c[3]) for c in r] for r in t["rows"] if r])
        rows = [[(_clean(_two_figures(c[0])), *c[1:]) for c in r] for r in rows]
        if rows:
            out.append(Table(_expand(rows), _clean(t["caption"]), _clean(t["before"])))
    return out


def from_markdown(text: str) -> list[Table]:
    out, block, before = [], [], []

    def flush():
        nonlocal block
        rows = [[_clean(re.sub(r"\*\*|`", "", c).replace("\\|", "|")) for c in re.split(r"(?<!\\)\|", ln.strip().strip("|"))] for ln in block]
        rule = [i for i, r in enumerate(rows) if r and all(re.fullmatch(r":?-+:?", c) for c in r)]
        if len(rows) >= 2 and rule:
            k = rule[0]
            body = [r for i, r in enumerate(rows) if i not in rule]
            out.append(Table(_expand([[(c, 1, 1, i < k) for c in r] for i, r in enumerate(body)]), "", _clean(" ".join(before))[-600:]))
            before.clear()
        block = []

    for ln in text.splitlines():
        if ln.strip().startswith("|") or (block and "|" in ln):
            block.append(ln)
        else:
            if block:
                flush()
            before.append(ln)
    if block:
        flush()
    return out


def parse_tables(text: str) -> list[Table]:
    """Whatever Patram returned: HTML tables if there are any, otherwise Markdown."""
    text = re.sub(r"^```\w*\s*|\s*```$", "", text.strip())
    return from_html(text) if re.search(r"<table", text, re.I) else from_markdown(text)


_AMOUNT = re.compile(r"\d[\d, ]*(?:\.\d+)?")


def number(text: str) -> float | None:
    """The amount in a money cell: 'Rs. 18,456/-' -> 18456.0. None when it is not one number."""
    t = text.replace("₹", " ").strip()
    if _DATEISH.search(t):
        return None
    t = re.sub(r"/\s*-|/$", "", t)
    m = _AMOUNT.findall(t)
    if len(m) != 1:
        return None
    s = m[0].replace(",", "").strip()
    if " " in s:  # '1 8456' is a scanning gap, '18 456' too; both are one number
        s = s.replace(" ", "")
    try:
        return float(s)
    except ValueError:
        return None
