"""The questions outsiders wrote, and the orders added after the tests were frozen."""
import datetime as dt, json, pathlib, sys
ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT)]
from dihadi.ask import understand
from dihadi.patram import Reader
from dihadi.served import served

TODAY = dt.date(2026, 12, 25)


def ask(q):
    return understand(q, TODAY)


def test_pay_that_is_not_for_a_day_or_a_month_is_asked_about():
    for q in ("Noida helper, 2400 a week", "पटना में हेल्पर, हफ़्ते के 2400", "80 per hour cleaning in Panaji", "ek shirt ka 22 rupaya deta h, tailor hu, tiruppur", "15 दिन काम किया 6000 रुपये दिया उदयपुर में",
              "हर शनिवार को 3200 मिलते हैं, राजकोट में हेल्पर हूँ", "जोधपुर में ट्रक चलाता हूँ, एक ट्रिप का 2500 देते हैं"):
        x = ask(q)
        assert x.unclear_pay and x.paid is None, q


def test_pay_in_words_and_thousands():
    for q, want in (("Delhi helper 15k per month", (15000, "month")), ("दिल्ली में हेल्पर, पंद्रह हज़ार महीना", (15000, "month")), ("up helper saadhe chaar sau roz", (450, "day")), ("सवा चार सौ रुपये दिहाड़ी, अमृतसर", (425, "day"))):
        x = ask(q)
        assert (x.paid, x.period) == want, q


def test_where_someone_works_not_where_they_are_from():
    for q, want in (("main bihar se hu, delhi me helper hu, 600 roz", "Delhi"), ("बिहार का हूँ, गुजरात में काम करता हूँ, हेल्पर 450 रोज़", "Gujarat"), ("My native is Assam, working in Delhi as guard", "Delhi")):
        assert ask(q).state == want, q
    x = ask("Bihar Delhi helper 500 roz")
    assert x.state is None and set(x.among) == {"Bihar", "Delhi"}


def test_outside_questions_are_never_misread():
    for file in ("asked.tsv", "asked_2.tsv"):
        for line in (ROOT / "data/questions" / file).read_text(encoding="utf-8").splitlines():
            _, q, state, grade, pay, period = line.split("\t")
            x = ask(q)
            assert x.state in (None, state), q
            assert grade.endswith("?") or x.category in (None, grade), q
            assert x.paid is None or (pay not in ("-", "ASK") and (x.paid, x.period) == (float(pay), period)), q


def test_later_orders_give_the_labelled_rates():
    labels = json.loads((ROOT / "data/labels/unseen.json").read_text(encoding="utf-8"))
    flat = json.dumps(labels)
    orders = served(Reader(ROOT / "recordings", None))
    assert len(orders) == 10
    for o in orders:
        assert o.rates and o.id in flat
        for _, r in o.rates:
            assert any(f["doc"] == o.id and f["category"] == r.category and (r.day is None or r.day == f["day"] or f["day"] is None) and (r.month is None or r.month == f["month"] or f["month"] is None) for f in labels), (o.id, r)
