"""Where people probably went before the roads that have a source."""

import numpy as np

from atlas.derivations.old_ways import LATER, YEARS, gaps, joins
from atlas.derivations.road_use import STILL


def test_a_town_joins_once_its_land_is_settled():
    places = np.array([[10.0, 50.0], [20.0, 50.0], [30.0, 50.0], [10.0, 50.0]])

    def land(year):
        # Much from the start, much from year 0 on, never anything, and as the second.
        return np.array([5.0, 5.0 if year >= 0 else 0.0, 0.0, 5.0 if year >= 0 else 0.0])

    years = joins(places, np.array([0, 0, 0, 1.0]), land)
    assert YEARS[0] <= years[0] <= YEARS[1]
    assert YEARS[YEARS.index(0) - 1] < years[1] <= 0
    assert np.isinf(years[2])
    # A small town joins later than a large one.
    assert years[3] == years[1] + LATER


def test_thinly_settled_land_counts_by_what_it_held_in_1800():
    held = lambda year: np.array([1.0 if year >= 1000 else 0.05])
    assert 900 < joins(np.array([[10.0, 50.0]]), np.zeros(1), held)[0] <= 1000


def test_an_estimated_way_gives_way_to_a_known_road():
    assert gaps(500.4, 1820, None) == [(500, 1819)]
    assert gaps(np.inf, 1820, None) == []
    # A Roman road from 100 to 700, and one that people still use.
    assert gaps(-500, 1820, (100, 700)) == [(-500, 99), (701, 1819)]
    assert gaps(-500, 1820, (100, STILL)) == [(-500, 99)]
    assert gaps(90, 1820, (100, STILL)) == []
