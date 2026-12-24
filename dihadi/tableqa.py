"""Patram reads the table, a small query works out the answer.

The parsed table goes into an in-memory SQLite database. Patram writes one SELECT for the
question; the database runs it. If the query fails or finds nothing, that is reported, never
papered over.
"""
from __future__ import annotations

import re
import sqlite3
import time
from dataclasses import dataclass

from .table import Table

_NUMISH = re.compile(r"^\W*[-−(]?\s*[$€£₹]?\s*(\d[\d,]*(?:\.\d+)?|\.\d+)")


def as_number(text: str) -> float | None:
    """Leading number of a cell: '$ (1,234.5)' -> -1234.5, '12 seats' -> 12."""
    t = text.strip()
    m = _NUMISH.match(t)
    if not m:
        return None
    v = float(m[1].replace(",", ""))
    return -v if re.match(r"^\W*[-−(]", t) and re.match(r"^[^\d]*[-−(]", t) else v


def column_names(t: Table) -> list[str]:
    names: list[str] = []
    for c in range(t.n_cols):
        n = re.sub(r"\W+", "_", t.header_path(c).lower()).strip("_")[:48].strip("_") or f"col{c + 1}"
        if n[0].isdigit():
            n = "c_" + n
        base, k = n, 2
        while n in names or n in ("row_id",):
            n, k = f"{base}_{k}", k + 1
        names.append(n)
    return names


@dataclass
class Db:
    con: sqlite3.Connection
    names: list[str]
    numeric: list[bool]
    table: Table

    def schema(self, rows: int = 60) -> str:
        """What the model sees: typed columns, then the rows as printed."""
        cols = ", ".join(n + (" REAL" if k else " TEXT") for n, k in zip(self.names, self.numeric))
        out = [f"CREATE TABLE t (row_id INTEGER, {cols});", " | ".join(["row_id"] + self.names)]
        for i, r in enumerate(self.table.body[:rows]):
            out.append(" | ".join([str(i + 1)] + [" ".join(c.text.split()) for c in r]))
        if len(self.table.body) > rows:
            out.append(f"... {len(self.table.body) - rows} more rows")
        return "\n".join(out)


def load(t: Table) -> Db:
    names = column_names(t)
    vals = [[" ".join(c.text.split()) for c in r] for r in t.body]
    numeric = []
    for c in range(t.n_cols):
        filled = [v[c] for v in vals if c < len(v) and v[c].strip(" -–—")]
        numeric.append(bool(filled) and sum(as_number(x) is not None for x in filled) * 10 >= 8 * len(filled))
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE t (" + ", ".join(["row_id INTEGER"] + [f'"{n}" ' + ("REAL" if k else "TEXT COLLATE NOCASE") for n, k in zip(names, numeric)]) + ")")
    for i, v in enumerate(vals):
        v = v + [""] * (len(names) - len(v))
        con.execute(f"INSERT INTO t VALUES ({','.join('?' * (len(names) + 1))})", [i + 1] + [as_number(x) if k else x for x, k in zip(v, numeric)])
    con.commit()
    return Db(con, names, numeric, t)


def extract_sql(reply: str) -> str | None:
    m = re.search(r"```(?:sql|sqlite)?\s*(.*?)```", reply, re.S | re.I)
    s = (m[1] if m else reply).strip()
    m = re.search(r"\b(select|with)\b.*", s, re.S | re.I)
    return m[0].split(";")[0].strip() if m else None


def nearest(db: Db, sql: str) -> str:
    """Point a quoted name at the cell it means: 'shogun v vera' finds 'Shogun vs. Vera'."""
    from rapidfuzz import fuzz

    def fix(m):
        col, op, lit = m[1].strip('"').lower(), m[2], m[3].replace("''", "'")
        if col not in db.names or db.numeric[db.names.index(col)]:
            return m[0]
        cells = {" ".join(r[db.names.index(col)].text.split()) for r in db.table.body if db.names.index(col) < len(r)}
        if any(c.lower() == lit.lower() for c in cells) or not cells:
            return m[0]
        best = max(cells, key=lambda c: fuzz.token_sort_ratio(c.lower(), lit.lower()))
        if fuzz.token_sort_ratio(best.lower(), lit.lower()) < 75:
            inside = [c for c in cells if lit.lower() in c.lower()]
            return f"{m[1]} LIKE '%{m[3]}%'" if inside and op == "=" else m[0]
        return f"{m[1]} {op} '" + best.replace("'", "''") + "'"

    return re.sub(r"""("?\w+"?)\s*(=|!=|<>)\s*'((?:[^']|'')*)'""", fix, sql)


def run(db: Db, sql: str, seconds: float = 2.0) -> list[str]:
    """Run one read-only SELECT. Raises on anything else, on errors, and on queries that hang."""
    if not re.match(r"\s*(select|with)\b", sql, re.I):
        raise ValueError("only SELECT is run")
    end = time.monotonic() + seconds
    db.con.set_progress_handler(lambda: time.monotonic() > end, 5000)
    db.con.execute("PRAGMA query_only=ON")
    out: list[str] = []
    cur = db.con.execute(nearest(db, sql))
    cols = [d[0].lower() for d in cur.description]
    for row in cur.fetchmany(60):
        for name, v in zip(cols, row):
            if v is None:
                continue
            s = _printed(db, name, v) or _show(v)
            if s:
                out.append(s)
    return out


def _printed(db: Db, name: str, v) -> str | None:
    """A number taken straight from a column is given back the way the table prints it."""
    if name not in db.names or not isinstance(v, float):
        return None
    c = db.names.index(name)
    return next((" ".join(r[c].text.split()) for r in db.table.body if c < len(r) and as_number(r[c].text) == v), None)


def _show(v) -> str:
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else f"{round(v, 4):g}" if abs(v) < 1e6 else f"{v:.4f}".rstrip("0")
    return str(v).strip()


def join(values: list[str], kind: str) -> str:
    if kind == "vtabfact":
        v = (values[0] if values else "").lower()
        return "true" if v in ("1", "true", "yes") or (v.isdigit() and int(v) > 0) else "false"
    seen = list(dict.fromkeys(values))
    return "||".join(seen) if kind.startswith("vwtq") else " ".join(seen)
