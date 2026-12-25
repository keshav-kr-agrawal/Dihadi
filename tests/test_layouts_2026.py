"""The layouts first met in the 2026 orders, on small made-up tables."""
from dihadi.hindi import english
from dihadi.rates import dates, read_rates
from dihadi.table import number, parse_tables


def rows(html):
    return read_rates(parse_tables(html), "")


def test_three_zones_written_as_lines_in_one_cell():
    got = rows('<table><tr><th rowspan="2">क्र.</th><th rowspan="2">पदश्रेणी</th><th rowspan="2">जोन</th><th colspan="2">वेतन</th></tr><tr><th>मासिक</th><th>दैनिक</th></tr>'
               '<tr><td rowspan="3">1.</td><td rowspan="3">अकुशल श्रमिक</td><td>अ\nव\nस</td><td>11402\n11142\n10882</td><td>439\n429\n419</td></tr>'
               '<tr><td rowspan="3">2.</td><td rowspan="3">कुशल श्रमिक</td><td>अ\nब\nस</td><td>12832\n12572\n12312</td><td>494\n484\n474</td></tr></table>')
    assert [(r.category, r.zone, r.month, r.day) for r in got][:4] == [("unskilled", "Zone A", 11402, 439), ("unskilled", "Zone B", 11142, 429), ("unskilled", "Zone C", 10882, 419), ("skilled", "Zone A", 12832, 494)]
    assert len(got) == 6


def test_two_figures_in_one_cell_are_not_one_number():
    assert all(r.day is None or r.day < 2000 for r in rows("<table><tr><th>Category</th><th>Daily wage</th></tr><tr><td>Unskilled</td><td>380<br>371</td></tr><tr><td>Skilled</td><td>500</td></tr></table>"))
    assert number("18 456") == 18456


def test_the_day_a_rate_ends_is_not_the_day_it_starts():
    assert [str(d) for d in dates(english("परिवर्तनीय मंहगाई भत्ता दिनांक 01.10.2026 से दिनांक 31.03.2027 तक"))] == ["2026-10-01"]


def test_an_area_named_only_above_its_table():
    t = "<table><tr><th>श्रेणी</th><th>मूल मजदूरी</th><th>मंहगाई भत्ता</th><th>कुल योग</th></tr><tr><td>अकुशल</td><td>{}</td><td>5</td><td>{}</td></tr></table>"
    got = rows("दरें (श्रेणी-प्रथम)" + t.format(12885, 12890) + "दरें (श्रेणी-द्वितीय)" + t.format(12241, 12246))
    assert [(r.zone, r.month) for r in got] == [("श्रेणी-प्रथम", 12890), ("श्रेणी-द्वितीय", 12246)]


def test_a_class_that_could_not_be_read_is_said_so():
    t = "<table><tr><th>Class</th><th>Monthly wage</th></tr>" + "".join(f"<tr><td>{c}</td><td>{v}</td></tr>" for c, v in (("{}", "{}"), ("Semi-skilled", 10500), ("Skilled", 12000), ("Highly skilled", 13000))) + "</table>"
    low = [r for r in rows(t.format("Listed", 9500)) if r.category == "unskilled"]
    assert low and low[0].doubts
    assert not [r for r in rows(t.format("Listed", 12500)) if r.category == "unskilled"]  # not the lowest: nothing is guessed


def test_a_basic_wage_that_stays_is_no_misreading_but_one_changed_figure_is():
    from dihadi.checks import verify
    from dihadi.rates import Rate

    def page(on, since, rows):
        return [Rate(category=c, label=c, effective=on, base_date=since, base=b, da=d, month=b + d) for c, b, d in rows]

    old = page("2026-04-01", None, [("unskilled", 12885.0, 805.0), ("semi-skilled", 14173.0, 886.0), ("skilled", 15876.0, 992.0)])
    new = page("2026-10-01", "2026-04-01", [("unskilled", 12885.0, 999.0), ("semi-skilled", 14173.0, 1098.0), ("skilled", 15876.0, 1230.0)])
    assert all(c.ok for r in new for c in verify(r, new, old, old)) and all(c.ok for r in old for c in verify(r, old, new, new))
    new[0].base, new[0].month = 12985.0, 13984.0  # altered so that the page's own sum still agrees
    assert any(not c.ok for c in verify(new[0], new, old, old))


def test_punjabi_headings():
    got = rows("<table><tr><th>ਸੈਡੀਆਂ</th><th>1.9.2023 ਤੋਂ ਲਾਗੂ\nਮਾਸਿਕ/ਰੋਜ਼ਾਨਾ/ ਪ੍ਰਤੀ ਘੰਟਾ</th><th>1.3.2024 ਤੋਂ ਲਾਗੂ\nਮਾਸਿਕ/ਰੋਜ਼ਾਨਾ/ ਪ੍ਰਤੀ\nਘੰਟਾ</th></tr>"
               "<tr><td>ਅਣ-ਸਿਖਿਆਤ (Un-skilled)</td><td>10736.75\n412.95\n51.61</td><td>10899.82\n419.22\n52.40</td></tr></table>")
    assert [(r.category, r.effective, r.month, r.day) for r in got] == [("unskilled", "2023-09-01", 10736.75, 412.95), ("unskilled", "2024-03-01", 10899.82, 419.22)]


def test_the_date_below_the_table_wins_over_an_old_heading():
    t = "<table><tr><th>Category</th><th>Minimum wage + Revised VDA payable w.e.f. 1<sup>st</sup> October, 2023</th></tr><tr><td>Unskilled</td><td>₹300/- + 117= ₹417/-</td></tr><tr><td>Skilled</td><td>₹380/- + 147 = ₹527/-</td></tr></table>"
    end = "<b>The above rates of minimum wages are effective from 1<sup>st</sup> April, 2024.</b>"
    assert {r.effective for r in read_rates(parse_tables(t), t)} == {"2023-10-01"}
    assert {(r.effective, r.day) for r in read_rates(parse_tables(t + end), t + end)} == {("2024-04-01", 417), ("2024-04-01", 527)}


def test_each_lettered_schedule_keeps_its_own_kind_of_work():
    t = "<table><tr><th>वर्ग</th><th>कुल वेतन प्रतिमाह</th></tr><tr><td>अकुशल</td><td>%d</td></tr></table>"
    got = rows("अनुसूची - अ\n67 अनुसूचित नियोजन में मासिक वेतन की दरें" + t % 11800 + "अनुसूची -स\nकिसी मुद्रणालय में नियोजन\nमासिक दरें" + t % 11900 + "अनुसूची -द\n(कृषि नियोजन)\nछः माही में मंहगाई भत्ता" + t % 9496)
    assert [(r.scope, r.month) for r in got] == [("67 अनुसूचित नियोजन", 11800), ("मुद्रणालय", 11900), ("कृषि नियोजन", 9496)]
