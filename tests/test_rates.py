import sys, pathlib
sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1])]
import pages
from dihadi import checks
from dihadi.rates import category, effective_date, read_rates
from dihadi.table import number, parse_tables


def rates(page):
    return read_rates(parse_tables(page), page)


def one(page, cat, **kw):
    return [r for r in rates(page) if r.category == cat and all(getattr(r, k) == v for k, v in kw.items())]


def test_delhi_reads_every_part():
    r, = one(pages.DELHI_2025, "unskilled")
    assert (r.base, r.da, r.month, r.day) == (18066, 390, 18456, 710)
    assert (r.effective, r.base_date) == ("2025-04-01", "2024-10-01")
    assert r.refs["day"].text == "710" and r.refs["day"].col == 4 and r.refs["day"].row == 2


def test_two_periods_in_one_table():
    a, = one(pages.DELHI_2020, "unskilled", effective="2020-04-01")
    b, = one(pages.DELHI_2020, "unskilled", effective="2020-10-01")
    assert (a.base, a.da, a.month, a.day) == (14842, 468, 15310, 589)
    assert (b.da, b.month, b.day) == (182, 15492, 596)


def test_assam_basic_wage_is_not_the_wage_due():
    r, = one(pages.ASSAM, "unskilled")
    assert r.day is None and r.month == 10138.75
    assert (r.base, r.da, r.days) == (7200, 2938.75, 30)
    assert all(c.ok for c in checks.on_the_page(r, None))


def test_odisha_uses_the_total_allowance():
    r, = one(pages.ODISHA, "unskilled")
    assert (r.base, r.da, r.day, r.base_period, r.effective) == (450, 12, 462, "day", "2025-04-01")


def test_mizoram_keeps_the_kind_of_work():
    got = {(r.scope, r.category): r.day for r in rates(pages.MIZORAM)}
    assert got[("PUBLIC MOTOR TRANSPORT EMPLOYEES", "unskilled")] == 380
    assert got[("ROADS & BUILDING OPERATIONS", "skilled ii")] == 570


def test_chandigarh_newest_rate():
    r, = one(pages.CHANDIGARH, "unskilled", effective="2025-04-01")
    assert (r.month, r.day) == (14394, 554)


def test_checks_catch_a_changed_digit():
    prev, now = rates(pages.DELHI_2024), rates(pages.DELHI_2025)
    r = now[0]
    assert [c.name for c in checks.verify(r, now, prev)] == ["step", "day", "chain"]
    assert all(c.ok for c in checks.verify(r, now, prev))
    r.base, r.month = 18006, 18396  # altered so that the page still adds up
    failed = [c.name for c in checks.verify(r, now, prev) if not c.ok]
    assert "chain" in failed


def test_labels():
    assert category("SKILLED -II") == "skilled ii"
    assert category("Semi-Skilled/Unskilled Supervisory") == "semi-skilled"
    assert category("Matriculate but not graduate") == "matriculate"
    assert category("Un- skilled") == "unskilled"
    assert number("Rs. 18,456/-") == 18456 and number("01.04.2025") is None and number("Rs. 41.61") == 41.61


def test_effective_date_is_not_the_signing_date():
    assert str(effective_date("Dated: 15/04/2025 ... hereby declares ... which shall be payable for all categories w.e.f 01.04.2025.")) == "2025-04-01"
