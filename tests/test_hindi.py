from dihadi.hindi import english
from dihadi.rates import category, effective_date, read_rates
from dihadi.table import parse_tables

HARYANA = '<table><tr><th>क्रम संख्या</th><th>श्रेणी</th><th>मूल वेतन (अधिसूचना दिनांक 21.10.2015 के अनुसार) (रू0)</th><th>दिनांक 01.01.2025 से लागू न्यूनतम वेतन (रू0) (क)</th><th>मंहगाई भत्ता 01.07.2025 से लागू (रू0) (ख)</th><th>दिनांक 01.07.2025 से लागू न्यूनतम वेतन (रू0) (क+ख)</th><th>दैनिक वेतन (रू0)</th></tr><tr><td>1.</td><td>अकुशल</td><td>7600.00</td><td>11257.12</td><td>17.48</td><td>11274.60</td><td>433.64</td></tr><tr><td rowspan="2">2.</td><td rowspan="2">अर्धकुशल (ए) (बी)</td><td>7980.00</td><td>11819.94</td><td>18.35</td><td>11838.29</td><td>455.32</td></tr><tr><td>8379.00</td><td>12410.91</td><td>19.27</td><td>12430.18</td><td>478.08</td></tr></table>'


def test_worker_classes_in_every_spelling():
    for w, c in {"अकुशल": "unskilled", "अर्द्धकुशल": "semi-skilled", "अर्धकुशल": "semi-skilled", "अर्द्वकुशल": "semi-skilled",
                 "कुशल": "skilled", "उच्च कुशल": "highly skilled", "अतिकुशल": "highly skilled", "मैट्रिक से कम": "non-matriculate",
                 "मैट्रिक लेकिन स्नातक नहीं": "matriculate", "स्नातक या ऊपर": "graduate"}.items():
        assert category(w) == c, w


def test_start_date_in_hindi():
    assert str(effective_date("दिनांक 01.10.2025 से लागू न्यूनतम मजदूरी की दरें")) == "2025-10-01"
    assert str(effective_date("दिनांक 01 अप्रैल, 2024 से")) == "2024-04-01"


def test_a_hindi_table():
    rs = read_rates(parse_tables(HARYANA), HARYANA)
    assert [(r.category, r.effective, r.base, r.da, r.month, r.day) for r in rs] == [
        ("unskilled", "2025-07-01", 11257.12, 17.48, 11274.60, 433.64),
        ("semi-skilled a", "2025-07-01", 11819.94, 18.35, 11838.29, 455.32),
        ("semi-skilled b", "2025-07-01", 12410.91, 19.27, 12430.18, 478.08)]


def test_english_is_left_alone():
    assert english("Total V.D.A. per month") == "Total V.D.A. per month"


def test_two_grades_in_one_row_and_an_area_above_the_table():
    one = '<table><tr><th>श्रेणी</th><th>न्यूनतम वेतन प्रति माह</th></tr><tr><td>कुशल (ए) (बी)</td><td>10000.00\n12000.00</td></tr></table>'
    assert [(r.category, r.month) for r in read_rates(parse_tables(one), one)] == [("skilled a", 10000), ("skilled b", 12000)]
    t = '"B" श्रेणी के क्षेत्र ("A" श्रेणी को छोड़कर) हेतु <u>मासिक दरें</u>' + '<table><tr><th>कोटि</th><th>\'क\' श्रेणी के नियोजन हेतु दैनिक दरें कुल</th></tr><tr><td>कुशल</td><td>13050</td></tr></table>'
    r, = read_rates(parse_tables(t), t)
    assert (r.zone, r.scope, r.month, r.day) == ("Area B", "क", 13050, None)
