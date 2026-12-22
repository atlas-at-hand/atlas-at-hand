"""Siena: how today's houses look their age, the towers and their end in 1549, the ghetto that was cleared, the quarters that emptied and the floor of the Campo."""

import numpy as np
import pytest
import shapely

from atlas.derivations import siena
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.siena import fabric, modern


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.SIENA):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


@pytest.mark.parametrize(("year", "kind"), [(-400, "house"), (800, "house"), (1150, "medieval"), (1300, "senese"), (1750, "senese"), (1900, "umbertine"), (1975, "flats")])
def test_houses_look_their_age(year, kind):
    assert modern.kind_of(year, np.random.default_rng(0)) == kind


def test_large_old_buildings_are_convents_and_tagged_heights_win():
    rng = np.random.default_rng(0)
    assert modern.looks({"building": "yes"}, 3000, 1600, mean=0, town=True, rng=rng)[0] == "senese"
    assert modern.looks({"building": "industrial"}, 3000, 1980, mean=0, town=False, rng=rng)[0] == "hall"
    assert modern.looks({"building": "apartments", "height": "31"}, 600, 1900, mean=0, town=True, rng=rng) == ("umbertine", 31.0)


def test_towers_lose_their_tops_in_1549():
    rng = np.random.default_rng(2)
    houses = [Building(shapely.box(0, 0, 9, 9), "medieval", 12, 1150, 1700, seed=1) for _ in range(40)]
    towers = [part for house in houses for part in modern.towered(house, rng, 1.0)]
    assert {t.kind for t in towers} == {"tower"}
    assert max(t.height for t in towers if t.end <= modern.CUT) > 35
    assert all(t.height <= modern.CUT_TO for t in towers if t.end > modern.CUT)
    later = Building(shapely.box(0, 0, 9, 9), "senese", 12, 1400, 1700, seed=1)
    assert modern.towered(later, rng, 1.0) == [later]


def test_lean_centuries_leave_lots_empty():
    lots, years = [shapely.box(20 * i, 0, 20 * i + 9, 12) for i in range(200)], (np.array([1200, 1346, 1350, 1700]), np.array([1.0, 1.0, 0.5, 0.5]))
    rng = np.random.default_rng(3)
    houses = [h for lot in lots for h in modern.before(lot, 1200, 1800, years, rng)]
    full, lean = (sum(h.start <= year < h.end for h in houses) for year in (1300, 1650))
    assert full > 180
    assert lean < 0.7 * full


def test_quarters_outside_empty_after_the_plague():
    area = [latlon(x, y) for x, y in [(0, 0), (300, 0), (300, 200), (0, 200)]]
    houses = fabric.emptied({"emptied": [{"name": "Santa Maria", "levels": [[1200, 0.0], [1320, 0.6], [1347, 0.6], [1400, 0.0]], "area": area}]}, shapely.Polygon())
    assert len([h for h in houses if h.start <= 1340 < h.end]) > 20
    assert not [h for h in houses if h.end > 1450]


def test_the_floor_of_the_campo_lies_on_the_ground():
    class Slope:
        def at(self, x, y):
            return np.atleast_1d(np.asarray(x) * 0.1 + 5)

    mark = {"at": [100, 0, 15], "phases": [], "shape": {"kind": "conca", "rays": [[[0, 0, 0], [40, 10, 0]]]}}
    siena.settle(mark, Slope())
    assert mark["shape"]["rays"] == [[[0, 0, 0.0], [40, 10, 4.0]]]
