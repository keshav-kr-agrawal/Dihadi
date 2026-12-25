import cv2
import numpy as np
import pytest

import dihadi.__main__ as main
from dihadi.second import disagrees, listed
from dihadi.table import parse_tables


def _table(*rows):
    return "<table>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"


HEAD = ("Worker class", "Area", "Work", "Start date", "Starting rate", "Dearness allowance", "Total per month", "Total per day")
PAGE = _table(("Grade", "A", "B", "C"), ("Skilled", 8000, 500, 8500), ("Unskilled", 7000, 400, 7400))


def _kept(*rows, page=PAGE):
    return [(r.category, r.base, r.da, r.month, r.day) for r in listed(_table(HEAD, *rows), page, parse_tables(page))]


def test_a_row_the_page_agrees_with_is_kept_and_points_at_its_cell():
    r = listed(_table(HEAD, ("Skilled", "", "", "", 8000, 500, 8500, "")), PAGE, parse_tables(PAGE))[0]
    assert (r.month, r.refs["month"].row, r.refs["month"].col) == (8500, 1, 3) and r.doubts


def test_a_figure_for_another_class_or_not_on_the_page_is_dropped():
    assert _kept(("Unskilled", "", "", "", 8000, 500, 8500, "")) == []
    assert _kept(("Skilled", "", "", "", 8000, 600, 8600, "")) == []


def test_basic_pay_is_not_offered_as_the_wage():
    assert _kept(("Skilled", "", "", "", "", "", 8000, "")) == []


def test_a_daily_wage_in_the_monthly_column_is_put_right():
    page = _table(("Grade", "Rate"), ("Skilled", 541), ("Unskilled", 502))
    assert _kept(("Skilled", "", "", "", "", "", 541, ""), page=page) == [("skilled", None, None, None, 541)]


def test_the_page_gives_the_class_when_the_list_names_only_the_job():
    page = _table(("Name", "Total", "Class"), ("Mason", 13648, "SKILLED"), ("Clerk", 13012, "OTHER"))
    assert _kept(("Mason", "", "", "", "", "", 13648, ""), ("Clerk", "", "", "", "", "", 13012, ""), page=page) == [("skilled", None, None, 13648, None)]


def test_an_order_is_asked_about_again_only_when_the_rules_find_nothing():
    from dihadi.whole import read_order

    asked = []
    known = "with effect from 01.10.2026" + _table(("Category", "Total wage per month"), ("Skilled", 8500), ("Unskilled", 7400))
    again = lambda p: asked.append(p) or _table(HEAD, ("Skilled", "", "", "", 8000, 500, 8500, ""))  # noqa: E731
    got = read_order([1, 2], lambda p: {1: known, 2: PAGE}[p], again=again)
    assert asked == [2] and [(r.month, r.effective) for r in got[2].rates] == [(8500, "2026-10-01")] and len(got[1].rates) == 2


def test_a_second_look_that_names_another_class_or_a_part_of_the_wage_speaks_against_it():
    assert disagrees("Skilled | Total | total", "unskilled") == (True, "skilled")
    assert disagrees("अकुशल | मूल वेतन | मूल", "unskilled")[0]
    assert disagrees("Unskilled | Per day | total", "unskilled") == (False, "unskilled")
    assert disagrees("I cannot find it", "unskilled") == (False, None)


@pytest.mark.parametrize("second, want", [
    ("Unskilled | Per day | total", "₹100 a day"), ("Skilled | Per day | total", "will not vouch"), ("मराठी", "in Marathi, whose small digits")])
def test_your_own_order_is_looked_at_twice(second, want, tmp_path, monkeypatch, capsys):
    note = "अकुशल आणि कुशल कामगारांना किमान वेतन देय आहे. परिमंडळ नुसार दर. परिमंडळ १. " if second == "मराठी" else ""
    page = note + "GOVERNMENT OF NCT OF DELHI. Rates with effect from 01.10.2025" + _table(("Category", "Per month", "Per day"), ("Unskilled", 18200, 700), ("Semi-skilled", 20800, 800), ("Skilled", 23400, 900))
    asked = []

    def patram(calls, n):
        asked.extend(c[0] for c in calls)
        return [(second if c[0].startswith("Find the figure 700") else page, 0, 0) for c in calls]
    monkeypatch.setattr("dihadi.live.connect", lambda: patram)
    monkeypatch.setattr(main, "ROOT", tmp_path)
    photo = tmp_path / "order.png"
    photo.write_bytes(cv2.imencode(".png", np.full((400, 300, 3), 255, np.uint8))[1].tobytes())
    monkeypatch.setattr("sys.argv", ["dihadi", "Helper in Delhi, 600 a day", "--file", str(photo), "--today", "2025-12-01", "--out", str(tmp_path / "marked.png")])
    main.main()
    said = capsys.readouterr().out
    assert want in said and ("₹100" in said) == (want == "₹100 a day") and len(asked) == (1 if note else 2), said
