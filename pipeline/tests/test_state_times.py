import numpy as np
import pytest

from atlas.derivations.state_times import atoms, last_year, main_land, names_of, place


def square(west, south, size=10):
    """The steps of a ring from 0, 0."""
    return [[west, south], [0, size], [size, 0], [0, -size], [-size, 0]]


def test_a_year_shows_what_was_there_at_its_end():
    # October 1648, the start of 1700, and the last day of a year.
    assert [last_year(until) for until in (1648.1024, 1700, 1900.1231)] == [1647, 1699, 1899]
    assert names_of({"name": "New", "names": [[1700, "Old"]]}) == [("Old", -np.inf, 1699), ("New", 1700, np.inf)]


def test_an_area_cut_at_180_degrees_is_whole():
    sizes, middles, halves = atoms({"scale": [1, 1], "translate": [0, 0], "arcs": [square(170, 0), square(-180, 0)],
                                    "atoms": [{"arcs": [[[0]], [[1]]]}]})
    assert sizes[0] == pytest.approx(np.radians(20) * np.sin(np.radians(10)))
    assert abs(middles[0][0]) == 180 and tuple(halves[0]) == (10, 5)


def test_the_place_of_a_state_is_around_its_capital():
    # A homeland of two areas, and a larger colony far away.
    middles, halves, sizes = np.array([[0.0, 50], [3, 50], [-60, 50]]), np.ones((3, 2)), np.array([1.0, 1, 5])
    held = np.arange(3)
    assert list(main_land(held, sizes, middles, halves, (0, 51))) == [0, 1]
    assert list(main_land(held, sizes, middles, halves, None)) == [2]
    assert place(held, sizes, middles, halves, (0, 51))[:2] == [1.5, 50]
