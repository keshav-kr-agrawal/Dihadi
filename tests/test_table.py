from dihadi.table import parse_tables


def test_heading_cell_marked_too_tall():
    """As Patram wrote it: two cells said to be two rows tall push the column names off the table."""
    t = parse_tables('<table><tr><th rowspan="2">Category</th><th rowspan="2">Rates as on</th><th rowspan="2">D.A</th><th colspan="2">Rates from</th></tr>'
                     '<tr><th>(Rupees)</th><th>(Rupees)</th><th>Per-month</th><th>Per-Day</th></tr>'
                     '<tr><td>Skilled</td><td>1</td><td>2</td><td>3</td><td>4</td></tr><tr><td>Unskilled</td><td>1</td><td>2</td><td>3</td><td>4</td></tr></table>')[0]
    assert t.n_cols == 5 and t.header_path(4) == "Rates from | Per-Day" and t.header_path(2) == "D.A | (Rupees)"
