import datetime as dt

from dihadi.answer import Book, Order
from dihadi.rates import Rate


def test_two_rates_for_the_same_work_are_not_vouched_for():
    rates = [(1, Rate("skilled", "Skilled", "2026-04-01", month=m)) for m in (8000.0, 8500.0)]
    x = Book([Order("x", "Delhi", "x", "", "", rates)]).answer("Delhi skilled worker, 8200 a month", dt.date(2026, 12, 24))
    assert x.status == "doubtful" and x.rate is None
