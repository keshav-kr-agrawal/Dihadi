"""Bengali, Punjabi, Odia and Assamese questions written by someone who had not seen the word lists."""
import datetime as dt
import pathlib

from dihadi import languages
from dihadi.ask import understand

TODAY = dt.date(2026, 12, 24)
ROWS = [x.split("\t") for x in (pathlib.Path(__file__).parents[1] / "data/questions/four_languages.tsv").read_text(encoding="utf-8").splitlines() if x.strip()]


def test_a_question_is_understood_or_asked_about_but_never_misread():
    right = 0
    for lang, text, state, grade, paid, period, month in ROWS:
        a = understand(text, TODAY)
        got = [a.state or "-", a.category or "-", f"{a.paid:g}" if a.paid else "-", a.period, "-" if a.on == TODAY else a.on.strftime("%Y-%m")]
        want = [state, grade, paid, period, month.strip()]
        assert all(g == w or g == "-" for g, w in zip(got, want)), (text, want, got)
        assert a.lang == lang or {a.lang, lang} == {"bn", "as"}, text
        right += got == want
    assert right >= 170, right


def test_every_name_is_there_in_every_language():
    for lang, n in languages.NAMES.items():
        assert len(n["states"].split("|")) == len(languages.STATES) and len(n["grades"].split("|")) == len(languages.GRADES), lang
        assert len(n["months"].split("|")) == 12 and len(n["jobs"].split("|")) == sum(len(j) for _, j in languages.JOBS), lang


def test_the_owner_is_not_the_gardener():
    assert understand("আমার মালিক রোজ 350 টাকা দেয়", TODAY).category is None


def test_a_helper_is_a_helper_whoever_they_help():
    for q in ("राजमिस्त्री का हेल्पर", "helper of an electrician", "রাজমিস্ত্রির হেল্পার", "ਬਿਜਲੀ ਮਿਸਤਰੀ ਦਾ ਹੈਲਪਰ"):
        assert understand(q, TODAY).category == "unskilled", q
