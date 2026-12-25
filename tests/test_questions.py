"""The questions outsiders wrote, and the orders added after the tests were frozen."""
import datetime as dt, json, pathlib, sys
ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT)]
from dihadi.answer import Book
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


def test_money_held_back_is_not_the_pay():
    for q, want in (("noida me helper, 500 roz, 100 rupaye khane ke kat lete hain", 500), ("500 में से 100 काट लेते हैं, दिल्ली मजदूर", 500), ("100 काटकर 500 देते हैं दिल्ली हेल्पर रोज़", 500), ("Delhi helper 500 a day but they cut 100 for food", 500),
                    ("they cut 100 from my 750 daily, Delhi helper", 750), ("Delhi helper 600 a day, 1000 advance liya", 600), ("দিল্লি হেল্পার, রোজ 500, 100 টাকা কেটে নেয়", 500), ("350 रोज गन्ना काटता हूँ बिहार मजदूर", 350), ("कटनी में मजदूर 400 रोज", 400)):
        x = ask(q)
        assert x.paid == want and not x.unclear_pay, q
    assert ask("Delhi helper, they deduct 100").unclear_pay


def test_a_part_of_a_day_is_asked_about_and_a_long_day_is_noted():
    for q in ("Delhi helper 4 hours a day 400 rupees", "part time cleaner Delhi 300 a day", "आधा दिन काम, 300 रोज़, दिल्ली हेल्पर"):
        assert ask(q).unclear_pay, q
    assert ask("Delhi helper 700 a day, 2 hours overtime").paid == 700
    assert ask("Gurgaon guard, 12 hour duty, 14000 month").hours == 12


def test_days_worked_in_a_month():
    assert ask("Carpenter in Delhi, only 15 days a month, 500 a day").days == 15
    x = ask("महीने में 15 दिन काम, 9000 महीना, पटना मजदूर")
    assert x.unclear_pay and x.paid is None
    assert ask("26 days a month 9000 helper patna").paid == 9000


def test_an_order_that_has_ended_never_says_the_pay_is_enough():
    book = Book(served(Reader(str(ROOT / "recordings"), None, name="Patram1.5-7B")))
    for q in ("helper in Noida, 450 a day", "Patna helper 450 roz", "Raipur helper 460 a day", "भोपाल में बेलदार 900 रोज़", "Ranchi construction helper 600 a day"):
        x = book.answer(q, TODAY)
        assert x.status == "ended" and "newer one" in x.say_en, q
    assert book.answer("helper in Noida, 450 a day in January 2026", TODAY).status == "meets"
    for o in json.loads((ROOT / "data/orders/places.json").read_text())["ended"].values():
        assert (ROOT / f"data/orders/{o['next']}.pdf").exists()


def test_railway_or_mine_work_is_asked_about():
    book = Book(served(Reader(str(ROOT / "recordings"), None, name="Patram1.5-7B")))
    assert book.answer("railway station cleaner, Patna, 430", TODAY).need == ["sphere"]
    assert book.answer("railway station cleaner, Patna, 430, state rate", TODAY).status == "ended"
