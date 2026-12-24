"""Pages typed out by hand must give exactly the figures in the labels, and nothing else."""
import json, pathlib, sys
R = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(R), str(R / "eval"), str(R / "tests")]
import pytest
import pages
from orders import compare
from dihadi.rates import read_rates
from dihadi.table import parse_tables

FACTS = json.loads((R / "data/labels/facts.json").read_text())


@pytest.mark.parametrize("key", pages.TYPED, ids=lambda k: k[0])
def test_typed(key):
    text = pages.TYPED[key]
    facts = [f for f in FACTS if (f["doc"], f["page"]) == key]
    right, total, extra, wrong = compare(facts, read_rates(parse_tables(text), text))
    assert (wrong, extra) == ([], 0)
