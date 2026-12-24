import sys, pathlib
sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1])]
import pages
from dihadi import checks
from dihadi.checks import verify
from dihadi.rates import Rate, category, effective_date, read_rates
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
    assert (b.base, b.da, b.month, b.day) == (15310, 182, 15492, 596)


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


def test_zones_and_stacked_cells():
    a, b = rates(pages.WEST_BENGAL)
    assert (a.zone, a.month, a.day, b.zone, b.month, b.day) == ("Zone A", 10329, 397, "Zone B", 9760, 375)
    assert a.effective == "2025-07-01"
    assert {(r.effective, r.month, r.day) for r in rates(pages.PUNJAB)} == {("2024-09-01", 10996.04, 422.92), ("2025-03-01", 11389.64, 438.06)}


def test_the_misprint_in_a_signed_order():
    now, nxt = rates(pages.DELHI_2024_P2), rates(pages.DELHI_2025_T2)
    r = next(x for x in now if x.category == "matriculate")
    found = checks.verify(r, now, nxt, nxt)
    assert [c.name for c in found if not c.ok] == ["step", "next"]
    assert checks.settles(r, found, nxt) == 21917
    c = checks.verify(nxt[0], nxt, now)[-1]
    assert (c.name, c.ok) == ("chain", True) and "prints ₹21,927" in c.says  # the newer order is not blamed


def test_a_page_of_misreadings_is_still_checked():
    from dihadi.rates import Rate

    # Docling on two altered scans: with most rows misread, the daily rate used to go unchecked.
    page = [Rate("unskilled", "", "2023-04-01", 663, 442), Rate("graduate", "", "2023-04-01", 8771, 22744, 22146, "2022-10-01", 598)]
    assert checks.month_days(page) is None
    assert not any(c.ok for r in page for c in checks.on_the_page(r, None) if c.name == "day")
    page = [Rate("a", "", "2021-04-01", 8.75, 17537), Rate("b", "", "2021-04-01", 742, 19291)]
    assert [c.ok for r in page for c in checks.on_the_page(r, checks.month_days(page))] == [False, True]


def test_an_order_is_read_as_a_whole():
    from dihadi.whole import read_order

    head = "<table><tr><th>Category</th><th>Per month</th><th>Per day</th></tr><tr><td>Unskilled</td><td>10329</td><td>397</td></tr></table>"
    more = "<table><tr><td>Skilled</td><td>12499</td><td>481</td></tr></table>"
    pages = {1: head, 2: more, 3: "Copy to all.", 4: "These rates shall come into force from the 17<sup>th</sup> Day of October, 2022"}
    opened = []
    got = read_order([1, 2], lambda p: (opened.append(p), pages[p])[1], length=9)
    assert [(p, r.category, r.month, r.day, r.effective) for p in got for r in got[p].rates] == [(1, "unskilled", 10329, 397, "2022-10-17"), (2, "skilled", 12499, 481, "2022-10-17")]
    assert got[2].rates[0].refs["day"].row == 0 and opened == [1, 2, 3, 4]  # the cell is on page 2, and nothing is read after the date is found


def test_a_figure_that_was_not_read_is_reported():
    page = [Rate("unskilled", "", month=17_000, day=654), Rate("semi-skilled", "", month=18_000, day=692), Rate("skilled", "", month=19_000)]
    assert [c.name for c in verify(page[2], page, []) if not c.ok] == ["gap"]
    assert all(c.ok for c in verify(page[0], page, []))


def test_immediate_effect_means_the_day_it_was_signed():
    assert str(effective_date("revised with immediate effect.", "2019-06-14")) == "2019-06-14"
    assert effective_date("Dated 14 June 2019", "2019-06-14") is None


def test_the_copy_list_does_not_name_the_work():
    from dihadi.rates import work_named

    assert work_named("necessary directions for workers employed in the offices of the Government of Delhi\n") == ""
    assert work_named("payable to the employees working in Agriculture w.e.f. 01.10.2026") == "Agriculture"


def test_class_in_a_row_of_its_own_and_a_table_that_goes_on():
    from dihadi.whole import read_order
    a = '<table><tr><th rowspan="2">Category of Workers</th><th colspan="2">Revised Wages w.e.f. 01.04.2025</th></tr><tr><th>Daily</th><th>Monthly</th></tr><tr><td colspan="3">UN-SKILLED WORKERS:</td></tr><tr><td>Sweeper/ Peon</td><td>425</td><td>12,750</td></tr></table>'
    b = '<table><tr><th>SKILLED WORKERS:</th><th>Rupees</th><th>Rupees</th></tr><tr><td>Mason Grade-I</td><td>493</td><td>14,790</td></tr></table>'
    got = read_order([1, 2], {1: a, 2: b}.get, 2)
    assert [(r.category, r.effective, r.day, r.month) for p in got.values() for r in p.rates] == [("unskilled", "2025-04-01", 425, 12750), ("skilled", "2025-04-01", 493, 14790)]


def test_columns_are_found_by_what_adds_up():
    t = '<table><tr><th>Category</th><th>Basic rate per month</th><th>Cumulative existing VDA rate per month</th><th>Gross increase amount of VDA since Jan 2016 per month</th><th>New rate w.e.f. 01.01.2025 per month</th></tr><tr><td>A). Skilled</td><td>13800</td><td>20632</td><td>7412</td><td>21212</td></tr><tr><td>B). Unskilled</td><td>7500</td><td>11215</td><td>4028</td><td>11528</td></tr></table>'
    assert [(r.category, r.base, r.da, r.month) for r in read_rates(parse_tables(t), t)] == [("skilled", 13800, 7412, 21212), ("unskilled", 7500, 4028, 11528)]


def _rates(html, text=""):
    from dihadi.rates import read_rates
    from dihadi.table import parse_tables

    return read_rates(parse_tables(html), text or html)


def _row(*cells):
    return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


def test_notes_above_the_headings_and_class_behind_the_figures():
    """Andhra Pradesh: index and dates first, two zones side by side, the class in the last column."""
    t = "ANDHRAPRADESH - SHOPS AND OFFICES\n<table>" + "".join([
        _row("CPI points notified", "01-04-2025", "1886", "", "", "", "", ""), _row("VDA to be paid from", "01-04-2025", "to", "30-09-2025", "1361", "", "", ""),
        _row("Name of the Category", "Basic Wage", "Basic Wage", "VDA", "VDA", "Total Wage", "Total Wage", "SKILL Category"),
        _row("SHOPS", "Zone-I", "Zone-II", "Zone-I", "Zone-II", "Zone-I", "Zone-II", ""),
        _row("Manager", 5557, 5138, 8710, 8710, 14267, 13848, ""), _row("Electrician", 4520, 4302, 8710, 8710, 13230, 13012, "SKILLED"),
        _row("Peon", 3700, 3370, 8710, 8710, 12410, 12080, "UN-SKILLED")]) + "</table>"
    got = {(r.category, r.zone): (r.base, r.da, r.month, r.effective, r.scope) for r in _rates(t)}
    assert got == {("skilled", "Zone I"): (4520, 8710, 13230, "2025-04-01", "SHOPS AND OFFICES"), ("skilled", "Zone II"): (4302, 8710, 13012, "2025-04-01", "SHOPS AND OFFICES"),
                   ("unskilled", "Zone I"): (3700, 8710, 12410, "2025-04-01", "SHOPS AND OFFICES"), ("unskilled", "Zone II"): (3370, 8710, 12080, "2025-04-01", "SHOPS AND OFFICES")}


def test_a_heading_ends_the_class_above_it():
    t = "<table>" + "".join([_row("Sl.", "Name", "Basic Wage", "VDA", "Total Wage"), _row(1, 2, 3, 4, 5), _row("IV", "UN-SKILLED:", "", "", ""),
                             _row(1, "Peon", 3263, 8438, 11701), _row("V", "OFFICE STAFF:", "", "", ""), _row(1, "Manager", 5749, 8438, 14187)]) + "</table>"
    assert [(r.category, r.month) for r in _rates(t)] == [("unskilled", 11701)]


def test_columns_that_only_name_zones():
    t = "Fixation of Wages for month:\nTable.1\n<table>" + _row("Skill Category", "Zone-I", "Zone-II") + _row("(1)", "(2)", "(3)") + _row("Unskilled", "₹16,000", "₹15,000") + _row("Skilled", "₹18,500", "₹17,500") + "</table>"
    assert [(r.category, r.zone, r.month) for r in _rates(t)] == [("unskilled", "Zone I", 16000), ("unskilled", "Zone II", 15000), ("skilled", "Zone I", 18500), ("skilled", "Zone II", 17500)]


def test_a_rate_per_index_point_is_not_a_wage():
    t = "<table>" + _row("Name", "Basic Wage", "VDA RATE", "VDA", "Total Wage") + _row("Skilled", 8322, "9.80", 10182, 18504) + _row("Unskilled", 5822, "6.85", 7117, 12939) + "</table>"
    assert [(r.base, r.da, r.month) for r in _rates(t)] == [(8322, 10182, 18504), (5822, 7117, 12939)]


def test_basic_allowance_and_total_under_each_other():
    """Karnataka: only the total is the wage, and the class stands in a row of its own."""
    t = "<table>" + _row("", "", "ZONE-I", "ZONE-I", "ZONE-II", "ZONE-II") + _row("", "", "PER MONTH", "PER DAY", "PER MONTH", "PER DAY") + '<tr><td colspan="6">HIGH SKILLED WORKERS</td></tr>' + "".join([
        _row("Pharmacist", "Basic", "15,423.40", "593.21", "14,688.95", "564.96"), _row("Supervisor", "VDA", "4113.60", "158.22", "4113.60", "158.22"),
        _row("others", "Total", "19,537.00", "751.43", "18,802.55", "723.18")]) + "</table>"
    got = _rates(t)
    assert [(r.category, r.zone, r.base, r.da, r.month, r.day) for r in got] == [("highly skilled", "Zone I", 15423.4, 4113.6, 19537, 751.43), ("highly skilled", "Zone II", 14688.95, 4113.6, 18802.55, 723.18)]
    assert (got[0].refs["month"].row, got[0].refs["month"].col) == (5, 2)


def test_classes_across_the_top():
    """Maharashtra: 'S-Skilled' is semi-skilled, and the figure still points at its printed cell."""
    t = "BAKERIES Rs.5538.00 Special Allowance<table>" + _row("Zone", "Skilled", "S-Skilled", "Un-Sk.") + _row("I", 15638, 14738, 13788) + _row("II", 15288, 14338, 13438) + "</table>"
    got = {(r.category, r.zone): (r.month, r.scope, r.refs["month"].row, r.refs["month"].col) for r in _rates(t)}
    assert got[("semi-skilled", "Zone II")] == (14338, "BAKERIES", 2, 2) and got[("unskilled", "Zone I")] == (13788, "BAKERIES", 1, 3) and len(got) == 6
