import datetime as dt, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1])]
import pages
from dihadi.answer import Book, Order, rs
from dihadi.ask import understand
from dihadi.rates import read_rates
from dihadi.table import parse_tables

TODAY = dt.date(2026, 12, 24)


def order(id, state, page):
    return Order(id, state, id, "", "", [(1, r) for r in read_rates(parse_tables(page), page)])


BOOK = Book([order("d25", "Delhi", pages.DELHI_2025), order("d24", "Delhi", pages.DELHI_2024), order("d20", "Delhi", pages.DELHI_2020),
             order("as", "Assam", pages.ASSAM), order("mz", "Mizoram", pages.MIZORAM), order("ch", "Chandigarh", pages.CHANDIGARH)])


def test_the_question_from_the_plan():
    a = BOOK.answer("मैं दिल्ली में मज़दूर हूँ, मुझे ₹600 रोज़ मिलते हैं। क्या यह सही है?", TODAY)
    assert (a.status, a.short_by, a.order, a.kind) == ("below", 110, "d25", "day")
    assert a.rate["refs"]["day"]["text"] == "710"
    assert {c["name"] for c in a.checks} == {"step", "day", "chain"} and all(c["ok"] for c in a.checks)
    assert "illegal" not in a.say_en.lower() and "अवैध" not in a.say


def test_hinglish_and_devanagari_digits():
    assert BOOK.answer("dilli mein helper ko 650 roz milta hai, sahi hai kya", TODAY).short_by == 60
    assert BOOK.answer("दिल्ली में हेल्पर को ७२० रुपये रोज", TODAY).status == "meets"


def test_the_date_picks_the_order():
    a = BOOK.answer("What was the unskilled daily wage in Delhi in November 2024?", TODAY)
    assert (a.status, a.order, a.rate["day"]) == ("rate", "d24", 695)
    assert BOOK.answer("Delhi unskilled wage in May 2020", TODAY).rate["day"] == 589


def test_monthly_pay():
    a = BOOK.answer("Delhi mein skilled worker, salary 20000 mahina", TODAY)
    assert (a.kind, a.short_by) == ("month", 2411)


def test_never_invents_a_rate():
    a = BOOK.answer("बिहार में मज़दूर को 400 रोज़ मिलते हैं", TODAY)
    assert a.status == "not_found" and a.rate is None and "₹" not in a.say
    assert BOOK.answer("Delhi unskilled wage in 2015", TODAY).status == "not_found"


def test_asks_instead_of_guessing():
    assert BOOK.answer("मुझे 600 रोज़ मिलते हैं, क्या यह सही मजदूरी है?", TODAY).need == ["state", "category"]


def test_assam_trap():
    a = BOOK.answer("असम में मज़दूर को 300 रोज़", TODAY)  # 240 a day is printed, and is not the answer
    assert a.status == "below" and a.short_by == round(10138.75 / 30 - 300, 2) and a.kind == "month"


def test_a_page_that_disagrees_with_itself_is_not_vouched_for():
    bad = Book([order("d25", "Delhi", pages.DELHI_2025.replace(">710<", ">770<")), order("d24", "Delhi", pages.DELHI_2024)])
    assert bad.answer("Delhi unskilled 600 per day", TODAY).status == "doubtful"


def test_asks_when_the_answer_depends_on_the_kind_of_work():
    a = BOOK.answer("Mizoram unskilled 400 a day", TODAY)
    assert a.status == "need" and a.need == ["scope"]
    assert {o["rate"] for o in a.options} == {420, 380}
    q = understand("Mizoram unskilled 400 a day", TODAY)
    q.scope = "PUBLIC MOTOR TRANSPORT EMPLOYEES"
    assert BOOK.answer(q, TODAY).status == "meets"
    # Below every rate on the order: no need to ask.
    assert BOOK.answer("Mizoram unskilled 300 a day", TODAY).status == "below"


def test_money_and_question_parts():
    assert rs(18456) == "₹18,456" and rs(1234567.5) == "₹12,34,567.50"
    q = understand("In Gurugram a mason got Rs. 750/- per day on 01/06/2025", TODAY)
    assert (q.state, q.category, q.paid, q.period, str(q.on)) == ("Haryana", "skilled", 750, "day", "2025-06-01")


def test_an_assistant_is_not_taken_for_the_craftsman():
    from dihadi.ask import understand

    assert understand("दिल्ली में सहायक मिस्त्री हूँ").category == understand("assistant electrician in Delhi").category == "semi-skilled"
    assert understand("दिल्ली में राजमिस्त्री हूँ").category == understand("electrician in Delhi").category == "skilled"


def test_a_table_whose_headings_do_not_fit_is_read_by_adding():
    from dihadi.rates import ADDED, read_rates
    from dihadi.table import parse_tables

    row = "<tr>" + "<td>{}</td>" * 4 + "</tr>"
    rows = "".join(row.format(*x) for x in (("Unskilled", 5750, 5271, 11021), ("Semi-skilled", 6325, 5798, 12123), ("Skilled", 7085, 6495, 13580)))
    odd = "Wages payable from 01.10.2025<table><tr><th>Category</th><th>Minimum wage</th><th>x</th><th>y</th></tr>" + rows + "</table>"
    got = read_rates(parse_tables(odd), odd)
    assert [(r.category, r.month, r.base, r.da, r.effective) for r in got] == [("unskilled", 11021, 5750, 5271, "2025-10-01"), ("semi-skilled", 12123, 6325, 5798, "2025-10-01"), ("skilled", 13580, 7085, 6495, "2025-10-01")]
    assert all(r.doubts == [ADDED] for r in got)
    wrong = odd.replace("5271", "271").replace("5798", "798").replace("6495", "1495")  # nothing adds up, and 5,750 is a possible wage
    assert [r.month for r in read_rates(parse_tables(wrong), wrong)] == [5750, 6325, 7085]
