import pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).parents[1])]
import pytest
from dihadi import tableqa as q
from dihadi.patram import NotRecorded, Reader
from dihadi.table import parse_tables

T = parse_tables("""| Year | Team | Points | Prize |
|---|---|---|---|
| 2001 | Reds | 1,204 | $ 3.5 |
| 2002 | Blues | 998 | $ (1.0) |
| 2003 | Reds | 40 | – |""")[0]


def test_query_over_a_parsed_table():
    db = q.load(T)
    assert db.names == ["year", "team", "points", "prize"]
    assert q.run(db, "SELECT SUM(points__num) FROM t WHERE team='Reds'") == ["1244"]
    assert q.run(db, "SELECT prize FROM t ORDER BY points__num DESC LIMIT 1") == ["$ 3.5"]
    assert q.as_number("$ (1.0)") == -1.0


def test_only_reads():
    db = q.load(T)
    with pytest.raises(ValueError):
        q.run(db, "DROP TABLE t")
    with pytest.raises(Exception):
        q.run(db, "WITH RECURSIVE a(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM a) SELECT COUNT(*) FROM a", seconds=0.2)


def test_sql_is_found_in_a_reply():
    assert q.extract_sql("Here:\n```sql\nSELECT team FROM t;\n```") == "SELECT team FROM t"
    assert q.extract_sql("I cannot tell") is None
    assert q.join(["1"], "vtabfact") == "true" and q.join(["a", "a", "b"], "vwtq") == "a||b"


def test_replay_never_skips_quietly(tmp_path):
    class Fake:
        batch, setup = 2, "fake"
        def __call__(self, calls, n):
            return [(p.upper(), 1, 1) for p, _ in calls]
    live = Reader(tmp_path, Fake())
    assert live.ask_many([("a", None), ("b", b"img"), ("a", None)]) == ["A", "B", "A"]
    assert Reader(tmp_path).ask("b", b"img") == "B"
    with pytest.raises(NotRecorded):
        Reader(tmp_path).ask("c")
