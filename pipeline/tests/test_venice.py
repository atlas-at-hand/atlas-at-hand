"""Venice: the islands of the city grow out of the lagoon, the houses before today's, and today's looks."""

import itertools

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.today import Outline
from atlas.derivations.venice import fabric, modern, waters


@pytest.fixture(autouse=True)
def venice():
    with place.visit(place.VENICE):
        yield


def outline(name: str, x: float, area: float = 100.0, use: str = "yes", **tags) -> Outline:
    side = area**0.5
    shape = shapely.geometry.polygon.orient(shapely.box(x, 0, x + side, side))
    return Outline(name, {"building": use, **tags}, shape, shape.centroid)


def test_the_islands_are_lagoon_until_the_town_reaches_them():
    lon, lat = place.to_globe(np.array([0.0]), np.array([0.0]))
    middle = [float(lat[0]), float(lon[0])]
    square = [[middle[0] - 0.01, middle[1] - 0.015], [middle[0] - 0.01, middle[1] + 0.015], [middle[0] + 0.01, middle[1] + 0.015], [middle[0] + 0.01, middle[1] - 0.015]]
    geography = {
        "core": square,
        "growth": [{"year": 700, "circles": [{"at": middle, "radius": 200}]}, {"year": 1300, "circles": [{"at": middle, "radius": 500}]}],
        "fills": [{"name": "A strip", "year": 1600, "area": [[middle[0] + 0.006, middle[1] - 0.003], [middle[0] + 0.006, middle[1] + 0.003], [middle[0] + 0.008, middle[1] + 0.003], [middle[0] + 0.008, middle[1] - 0.003]]}],
    }
    # Today the land is a square of 1.5 km in a lagoon.
    land = shapely.box(-750, -750, 750, 1000)
    water = shapely.box(-5000, -5000, 5000, 5000).difference(land)
    ages = waters.waters(geography, water, {})
    early, middle_ages, later = ages.before(800), ages.before(1400), ages.before(1700)
    assert not early.contains(shapely.Point(0, 0)) and early.contains(shapely.Point(650, 0))
    assert not middle_ages.contains(shapely.Point(150, 0)) and middle_ages.contains(shapely.Point(0, 755))
    assert not later.contains(shapely.Point(0, 755))


def test_wooden_houses_burn_and_brick_ones_follow():
    rng = np.random.default_rng(3)
    lot = shapely.geometry.polygon.orient(shapely.box(0, 0, 6, 15))
    made = fabric.houses_on(lot, 900, 1700, [976], rng)
    assert made[0].kind == "wooden" and made[0].start == 900 and made[0].end == 976
    assert all(a.end <= b.start for a, b in itertools.pairwise(made))
    assert all(b.kind == "venetian" for b in made[1:])
    assert made[-1].end == 1700


def test_old_houses_in_the_city_are_venetian_and_the_mainland_is_of_our_time():
    rng = np.random.default_rng(1)
    assert modern.looks(outline("w1", 0), 1650, None, True, rng)[0] == "venetian"
    assert modern.looks(outline("w2", 9000, area=400, use="apartments"), 1965, None, False, rng)[0] == "flats"
    assert modern.looks(outline("w3", 9000, area=4000, use="industrial"), 1965, None, False, rng)[0] == "hall"


def test_sheds_far_from_the_city_are_left_out():
    kept = modern.outlines([outline("w1", 0, area=20), outline("w2", 8000, area=20), outline("w3", 8000, area=200)])
    assert [o.name for o in kept] == ["w1", "w3"]
