import numpy as np

from atlas.gl_check import compare


def test_only_cells_near_sea_level_may_differ():
    base = np.array([[0.4, 50.0, -50.0, 10.0]])
    delta = np.zeros_like(base)
    classes = np.array([[1, 1, 0, 3]], np.uint8)
    # Bit 7 is land. The first cell is drawn as sea, 0.4 m from sea level.
    drawn = np.array([[1, 129, 0, 3]], np.uint8)
    cells, _, worst, unexplained, wrong = compare(base, delta, classes, True, drawn)
    assert (cells, round(worst, 1), unexplained, wrong) == (1, 0.4, 0, 0)
    drawn = np.array([[129, 1, 0, 2]], np.uint8)
    assert compare(base, delta, classes, True, drawn)[3:] == (1, 1)
    # Without the rule for floating ice, the last cell is land.
    assert compare(base, delta, classes, False, np.array([[129, 129, 0, 3]], np.uint8))[0] == 1
