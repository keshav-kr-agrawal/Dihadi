import pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).parents[1])]
import cv2, numpy as np
from dihadi.locate import find_cell, ruled_tables

X, Y = [100, 300, 500, 700, 900], [100, 160, 220, 280, 340, 400]


def draw(merged=(), broken=False):
    """One heading row and four body rows of four cells. `merged` is a (first, last) body row joined in the first column."""
    im = np.full((600, 1000), 255, np.uint8)
    for y in Y:
        cv2.line(im, (X[0], y), (X[-1], y), 0, 2)
    for x in X:
        cv2.line(im, (x, Y[0]), (x, Y[-1]), 0, 2)
    for a, b in merged:
        im[Y[a + 1] + 4:Y[b + 2] - 3, X[0] + 4:X[1] - 3] = 255
    if broken:  # a stamp breaks every box of the last row open into its neighbour, and the foot of the frame too
        for x in X[1:-1]:
            im[Y[-2] + 20:Y[-2] + 32, x - 5:x + 6] = 255
    return im


def middle(im, row_from_end, n_header=1):
    q = find_cell(im, 0, row_from_end, 0, 4, 4, n_header=n_header)
    return None if q is None else (sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4)


def test_every_row_of_a_plain_table():
    im = draw()
    for k in range(4):
        x, y = middle(im, k)
        assert abs(x - 800) < 6 and abs(y - (370 - 60 * k)) < 6


def test_a_merged_cell_does_not_move_its_row():
    for span in ((0, 2), (1, 3), (0, 3), (1, 2)):
        im = draw([span])
        for k in range(4):
            x, y = middle(im, k)
            assert abs(y - (370 - 60 * k)) < 6, (span, k, y)


def test_a_last_row_that_cannot_be_traced_is_never_replaced_by_the_one_above():
    im = draw(broken=True)
    for k in range(4):
        at = middle(im, k)
        assert at is None or abs(at[1] - (370 - 60 * k)) < 6


def test_no_table_no_mark():
    assert find_cell(np.full((600, 1000), 255, np.uint8), 0, 0, 0, 4, 4) is None and ruled_tables(np.full((600, 1000), 255, np.uint8))[0] == []
