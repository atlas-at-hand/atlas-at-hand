"""Warsaw: what the wars ended and the ruins they left, the houses of the rebuilt Old Town before and after 1944, and how
today's houses look."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.today import Outline
from atlas.derivations.warsaw import modern, war


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.WARSAW):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def square(half):
    return [latlon(-half, -half), latlon(half, -half), latlon(half, half), latlon(-half, half)]


def event(name, year, share, area, **more):
    return {"name": name, "year": year, "share": share, "until": year + 1, "rebuilt": 0, "area": area, **more}


def razed():
    return event("The razing", 1944, 1.0, square(500), cleared=[1946, 1950])


def ghetto():
    return event("The ghetto", 1943, 1.0, square(100), cleared=[1950, 1955], rubble=True)


def test_a_house_inside_an_area_ends_with_it_and_one_outside_stands():
    destruction = war.War([razed()])
    rng = np.random.default_rng(0)
    assert list(destruction.spans(shapely.Point(0, 0), 1900, place.NOW, rng)) == [(1900, 1944, destruction.events[0])]
    assert list(destruction.spans(shapely.Point(2000, 0), 1900, place.NOW, rng)) == [(1900, place.NOW, None)]


def test_a_house_built_after_the_event_is_not_ended_by_it():
    destruction = war.War([razed()])
    assert list(destruction.spans(shapely.Point(0, 0), 1950, place.NOW, np.random.default_rng(0))) == [(1950, place.NOW, None)]


def test_only_the_first_event_of_a_year_counts_for_a_place():
    inner = event("Inner", 1944, 1.0, square(100))
    destruction = war.War([inner, razed()])
    assert [e.name for e in destruction.at(shapely.Point(0, 0))] == ["Inner"]
    assert [e.name for e in destruction.at(shapely.Point(300, 0))] == ["The razing"]


def house(start=1900, end=1944, size=20.0):
    return Building(shapely.box(0, 0, size, size), "gruenderzeit", 18.0, start, end, seed=7)


def test_a_burned_house_leaves_a_lower_shell_until_its_rubble_is_cleared():
    destruction = war.War([razed()])
    ruins = war.ruins([(house(), destruction.events[0])] * 20, [])
    assert ruins and all(r.kind == "ruin" and r.start == 1944 and 1946 <= r.end <= 1950 for r in ruins)
    assert max(r.height for r in ruins) < 18.0 + 1e-6
    # Shells: their walls cover a ring of the house, not its whole ground.
    assert all(r.shape.area < 400 * 0.5 for r in ruins)


def test_the_ghetto_leaves_heaps_of_rubble():
    destruction = war.War([ghetto()])
    ruins = war.ruins([(house(end=1943), destruction.events[0])], [])
    assert len(ruins) == 1 and ruins[0].height <= 3.5 and ruins[0].shape.area > 300


def test_a_house_that_ended_before_the_war_leaves_no_ruin():
    destruction = war.War([razed()])
    assert war.ruins([(house(end=1930), destruction.events[0])], []) == []


def test_a_ruin_ends_when_a_new_house_takes_its_ground():
    destruction = war.War([ghetto()])
    later = Building(shapely.box(5, 5, 15, 15), "flats", 15.0, 1948, place.NOW)
    ruins = war.ruins([(house(end=1943), destruction.events[0])], [later])
    assert [r.end for r in ruins] == [1948]


def outline(use="apartments", area=600.0, **tags):
    side = area**0.5
    return Outline("w1", {"building": use, **tags}, shapely.box(0, 0, side, side), shapely.Point(side / 2, side / 2))


def test_a_house_of_the_old_town_stands_before_the_war_and_after_its_rebuilding():
    geography = {"rebuilt": [{"name": "Old Town", "since": [1610, 1790], "rebuilt": [1949, 1957], "area": square(200)}]}
    destruction = war.War([razed()])
    ended = []
    made = modern._twice(outline(), modern.rebuilt_parts(geography)[0], 4, 12.0, destruction, np.random.default_rng(1), ended)
    before, after = made
    assert 1610 <= before.start < 1790 and before.end == 1944
    assert 1949 <= after.start < 1957 and after.end == place.NOW
    assert before.kind == after.kind and before.height == after.height
    assert ended == [(before, destruction.events[0])]


@pytest.mark.parametrize(("year", "use", "levels", "zone", "kind"), [
    (1700, "apartments", 3, "old", "biedermeier"), (1500, "apartments", 3, "old", "medieval"),
    (1850, "apartments", 3, "south", "biedermeier"), (1900, "apartments", 5, "south", "gruenderzeit"),
    (1930, "apartments", 5, "praga", "gemeindebau"), (1953, "apartments", 6, "north", "stalinka"),
    (1975, "apartments", 11, None, "panel"), (1930, "house", 1, None, "villa"), (2020, "office", 30, None, "glass"),
    (1900, "church", None, "south", "church")])
def test_todays_houses_look_their_age(year, use, levels, zone, kind):
    assert modern.looks(outline(use), year, 12.0, levels, zone, np.random.default_rng(0))[0] == kind


def test_tagged_height_wins():
    assert modern.looks(outline(height="31"), 1900, 12.0, None, None, np.random.default_rng(0))[1] == 31
