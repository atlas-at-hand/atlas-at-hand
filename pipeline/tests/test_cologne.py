"""Cologne: districts that fill up through time, the houses of each age, the town and its ruins around Great Saint Martin,
the years of today's houses, and that the hand-written content holds together."""

import itertools

import numpy as np
import pytest
import shapely

from atlas.derivations.city import landmarks, place
from atlas.derivations.city.quarters import Quarter
from atlas.derivations.city.today import Outline
from atlas.derivations import cologne
from atlas.derivations.cologne import fabric, modern
from atlas.derivations.warsaw import war


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.COLOGNE):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def square(half, x=0.0, y=0.0):
    return [latlon(x - half, y - half), latlon(x + half, y - half), latlon(x + half, y + half), latlon(x - half, y + half)]


def districts():
    return [{"name": "Old", "old": True, "levels": [[950, 0], [1000, 0.6], [1900, 0.9]], "area": square(100)},
            {"name": "The New Town", "levels": [[1881, 0], [1900, 0.8]], "area": square(500)}]


def test_the_first_district_that_holds_a_place_says_when_the_city_reached_it():
    reached = fabric.Reached(fabric.districts(districts()))
    assert reached.year(shapely.Point(0, 0)) == 1000
    assert reached.year(shapely.Point(300, 0)) == 1900
    assert reached.year(shapely.Point(900, 0)) is None


def test_a_house_of_a_district_stands_on_after_its_last_level():
    ends = [end for _, end in fabric.districts(districts())[0].quarter.spans(0.3, np.random.default_rng(0))]
    assert min(ends) >= place.NOW


def test_piers_are_not_islands_but_islands_are():
    river = shapely.box(0, 0, 1000, 1000).difference(shapely.box(100, 100, 120, 130)).difference(shapely.box(400, 400, 500, 500))
    assert cologne.without_piers(river).area == pytest.approx(1_000_000 - 10_000)


def test_a_wider_rhine_leaves_out_the_harbours_dug_later():
    with place.visit(place.COLOGNE):
        geography = place.content("geography")
        river, basin = shapely.box(-9000, -9000, 9000, 9000), shapely.box(9000, -300, 9400, 300)
        geography["rivers"] = {"channels": {}, "ponds": {}, "ages": [{"until": 1000}, {"until": "now"}],
                               "banks": [{"until": 1000, "by": 20, "area": [[50.80, 6.60], [50.80, 7.30], [51.10, 7.30], [51.10, 6.60]]}]}
        found = cologne.waters(geography, shapely.union_all([river, basin]), [(1880, basin)])
        assert found.before(1000).contains(shapely.Point(9015, 2000))
        assert not found.before(1000).contains(shapely.Point(9100, 0))
        assert found.before(place.NOW).contains(shapely.Point(9100, 0))


def quarter(name):
    return Quarter(name, shapely.box(0, 0, 100, 100), np.array([0, 1]), np.array([0.0, 1.0]), 400)


@pytest.mark.parametrize(("name", "start", "kinds"), [
    ("The first farmers", -5250, {"danish_thatched"}), ("Oppidum Ubiorum", 5, {"danish_thatched"}), ("The colony, east", 120, {"domus", "house"}),
    ("Divitia", 315, {"house"}), ("The Frankish town", 600, {"house", "danish_thatched"}), ("The Frankish town", 800, {"timbered"})])
def test_houses_before_the_medieval_streets_look_their_age(name, start, kinds):
    rng = np.random.default_rng(1)
    made = {fabric._early(quarter(name), shapely.box(0, 0, 20, 24), start, start + 90, rng).kind for _ in range(60)}
    assert made == kinds


def test_the_first_farmers_long_houses_run_from_north_west_to_south_east():
    house = fabric._early(quarter("The first farmers"), shapely.box(0, 0, 30, 30), -5250, -5150, np.random.default_rng(2))
    a, b, c, _ = np.array(house.shape.minimum_rotated_rectangle.exterior.coords)[:4]
    long = max((b - a, c - b), key=lambda side: np.hypot(*side))
    assert long[0] * long[1] < 0


@pytest.mark.parametrize(("start", "kinds"), [
    (1000, {"medieval", "timbered", "danish_thatched"}), (1400, {"medieval", "timbered"}), (1650, {"flemish", "plastered", "timbered"}),
    (1840, {"biedermeier"}), (1890, {"gruenderzeit"}), (1930, {"gemeindebau"})])
def test_houses_along_the_streets_look_their_age(start, kinds):
    rng = np.random.default_rng(3)
    assert {fabric._house(shapely.box(0, 0, 9, 14), start, start + 100, True, rng).kind for _ in range(80)} == kinds


def outline(use="apartments", area=300.0, **tags):
    side = area**0.5
    return Outline("w1", {"building": use, **tags}, shapely.box(0, 0, side, side), shapely.Point(side / 2, side / 2))


def test_a_house_by_great_saint_martin_stands_before_the_bombs_and_after_its_rebuilding():
    parts = modern.rebuilt_parts({"rebuilt": [{"name": "Martinsviertel", "since": [1500, 1700], "rebuilt": [1950, 1965], "area": square(200)}]})
    bombs = war.War([{"name": "The bombs", "year": modern.RAZED, "share": 1.0, "until": 1943, "rebuilt": 0, "cleared": [1947, 1955], "area": square(500)}])
    ended = []
    before, after = modern._twice(outline(), parts[0], 4, 12.0, bombs, np.random.default_rng(1), ended)
    assert 1500 <= before.start < 1700 and before.end == modern.RAZED
    assert 1950 <= after.start < 1965 and after.end == place.NOW
    assert ended == [(before, bombs.events[0])]


def test_a_house_is_no_older_than_the_city_around_it():
    reached = fabric.Reached(fabric.districts(districts()[1:]))
    zone = modern.Zone("New Town", 1.0, (1860, 1870), None)
    assert 1900 <= modern._year(outline(), zone, 0, 4, reached, np.random.default_rng(0)) < 1920


@pytest.mark.parametrize(("year", "use", "levels", "kind"), [
    (1850, "apartments", 3, "biedermeier"), (1900, "apartments", 4, "gruenderzeit"), (1930, "apartments", 4, "gemeindebau"), (1955, "apartments", 4, "flats"),
    (1973, "apartments", 15, "panel"), (2015, "office", 30, "glass"), (1900, "church", None, "church")])
def test_todays_houses_look_their_age(year, use, levels, kind):
    zone = modern.Zone("New Town", 0.3, (1882, 1914), None)
    assert modern.looks(outline(use), year, 12.0, levels, zone, np.random.default_rng(0))[0] == kind


def test_the_bridge_that_hangs_from_one_tower_takes_no_houses_and_the_churches_are_named_above_their_towers():
    bridge = {"kind": "schraegseil", "length": 691, "width": 30, "deck": 14, "high": 77, "at": 150}
    assert landmarks.footprint(bridge, "whole", 0, 0, 0, None).area < 20
    assert landmarks.top(bridge) == 77
    assert landmarks.top({"kind": "romanik", "width": 24, "depth": 56, "height": 30, "crossing": [15, 52, 75]}) == 75
    assert landmarks.top({"kind": "dom", "width": 86, "depth": 145, "height": 61, "tower": 157}) == 157


def test_bridges_that_were_blown_up_have_a_gap_in_their_years():
    for name, spans in place.content("geography")["bridge_years"].items():
        if isinstance(spans, list):
            for (_, end), (start, _) in itertools.pairwise(spans):
                assert place.year(end) < place.year(start), name


def test_the_roman_town_is_empty_of_new_houses_once_the_medieval_streets_have_theirs():
    geography = place.content("geography")
    first = min(place.year(d["levels"][0][0]) for d in geography["districts"])
    for entry in geography["early"]:
        assert place.year(entry["levels"][-1][0]) <= first + 200, entry["name"]
        assert entry["levels"][-1][1] == 0, entry["name"]
