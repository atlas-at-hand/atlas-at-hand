import numpy as np

from atlas.derivations.modern_roads import by_ways
from atlas.derivations.road_network import ends, grown, routes

# Four towns on a line at 0, 1, 2 and 3 degrees east, a way around between the first two, and a road into the hills.
A, B, C, D, HILL, AROUND = (0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0), (1.0, 1.0), (0.5, 0.4)
LINES = [np.array(line) for line in ([A, B], [B, C], [C, D], [B, HILL], [A, AROUND], [AROUND, B])]
KM = np.array([111.0, 111, 111, 111, 71, 71])


def network():
    joints, places = ends(LINES)
    return joints, places, lambda at: int(np.flatnonzero((np.abs(places - at) < 0.01).all(axis=1))[0])


def test_ends_that_nearly_meet_are_one_crossing():
    joints, places = ends([np.array([A, B]), np.array([(1.001, 0.0), C]), np.array([(1.01, 0.0), D])])
    assert len(places) == 5
    assert joints[0, 1] == joints[1, 0] != joints[2, 0]


def test_towns_join_by_the_shortest_way_in_the_year_of_the_later_one():
    joints, places, at = network()
    ways, years = routes(joints, len(places), KM, np.array([at(A), at(B), at(C)]), np.array([1700, 1750, 1800]), places)
    assert {(tuple(sorted(way.tolist())), int(year)) for way, year in zip(ways, years)} == {((0,), 1750), ((1,), 1800), ((0, 1), 1800)}


def test_ways_avoid_roads_that_are_closed_to_them():
    joints, places, at = network()
    ways, _ = routes(joints, len(places), np.where(np.arange(6) == 0, np.inf, KM), np.array([at(A), at(B)]), np.array([1700, 1750]), places)
    assert [sorted(way.tolist()) for way in ways] == [[4, 5]]


def test_a_way_opens_as_a_whole():
    year = np.array([1700.0, 1800, 1820, 1500, 1900])
    sure = np.array([False, False, False, True, False])
    # A road that is known to be older stays so, and one in no way keeps its own year.
    assert by_ways(year, [np.array([0, 1, 2, 3])], sure).tolist() == [1750, 1750, 1750, 1500, 1900]


def test_a_road_waits_for_one_that_leads_to_it():
    joints, places, at = network()
    year = np.array([1800.0, 1700, 1650, 1820, 1720, 1900])
    start = np.arange(6) == 0
    known = np.arange(6) == 4
    # The start keeps its year, those behind it wait, and a known year stands.
    assert grown(joints, len(places), year, start, known).tolist() == [1800, 1800, 1800, 1820, 1720, 1900]


def test_an_island_begins_with_its_own_earliest_road():
    joints, places = ends([np.array([A, B]), np.array([(9.0, 0.0), (9.5, 0.0)]), np.array([(9.5, 0.0), (9.9, 0.0)])])
    none = np.zeros(3, bool)
    assert grown(joints, len(places), np.array([1850.0, 1900, 1870]), np.arange(3) == 0, none).tolist() == [1850, 1900, 1870]
