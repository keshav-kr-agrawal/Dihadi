import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "eval"))
from unseen import compare_loosely  # noqa: E402


def label(cat, month, day=None):
    return dict(category=cat, base=None, da=None, month=month, day=day)


def test_loose_score_wants_the_right_worker_only():
    facts = [label("skilled", 9000, 346), label("unskilled", 7000)]
    assert compare_loosely(facts, [("skilled", {346, 9000}), ("unskilled", {7000})]) == 3
    assert compare_loosely(facts, [("unskilled", {346, 9000}), ("skilled", {7000})]) == 0


def test_one_row_answers_for_one_label():
    facts = [label("skilled", 9000), label("skilled", 9000)]
    assert compare_loosely(facts, [("skilled", {9000})]) == 1


def test_a_poor_match_does_not_take_a_good_row():
    facts = [label("skilled", 1), label("skilled", 9000)]
    assert compare_loosely(facts, [("skilled", {9000})]) == 1
