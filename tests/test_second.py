from dihadi.second import listed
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
