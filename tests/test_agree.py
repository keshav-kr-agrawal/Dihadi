"""The second reader for an order nobody has checked, and the name of the state on one."""
import json
import pathlib

import pytest

from dihadi import pages
from dihadi.__main__ import state_named
from dihadi.agree import agrees, script_of
from dihadi.patram import NotRecorded, Reader
from dihadi.rates import Rate

ROOT = pathlib.Path(__file__).parents[1]
READ = "Extract all text from this page."


def rate(category, day=None, month=None):
    return Rate(category=category, label=category, day=day, month=month)


@pytest.mark.parametrize("theirs,same", [
    ([rate("unskilled", 710, 18456)], True),
    ([rate("unskilled", 710), rate("unskilled", None, 18456)], True),  # the two wages may stand in two tables
    ([rate("skilled", 710, 18456)], False),  # the right figure, beside another worker
    ([rate("unskilled", 710)], False),
    ([], False),
])
def test_docling_must_have_every_wage_beside_the_same_class(theirs, same):
    assert agrees(dict(category="unskilled", day=710, month=18456), theirs) == same


def test_the_script_is_told_from_the_text():
    assert script_of("अकुशल श्रमिक " * 20) == "devanagari"
    assert script_of("ಕರ್ನಾಟಕ ಸರ್ಕಾರ " * 20) == "ka"
    assert script_of("Unskilled worker " * 20) == ""


def test_the_state_is_named_right():
    """Of our own orders. The few that never name their state in words Patram read are left for the asker to say."""
    rd, wrong, silent = Reader(ROOT / "recordings"), [], []
    for o in pages.orders() + json.loads((ROOT / "data/orders/unseen.json").read_text(encoding="utf-8")):
        texts = []
        for p in range(1, pages.length(o["id"]) + 1):
            try:
                texts.append(rd.ask(READ, pages.picture(o["id"], p, ROOT / "data/pages", replay=True), 6000))
            except (NotRecorded, FileNotFoundError):
                pass
        got = state_named(texts)
        if got is None:
            silent.append(o["id"])
        elif not got.startswith(o["state"]):
            wrong.append((o["id"], got))
    assert not wrong and len(silent) <= 3
