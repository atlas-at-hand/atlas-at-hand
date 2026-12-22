"""Florence: how today's houses look their age, the towers and their end in 1250, and the Old Market that was cleared."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.florence import fabric, modern


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.FLORENCE):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


@pytest.mark.parametrize(("year", "kind"), [(-400, "house"), (800, "house"), (1300, "medieval"), (1650, "tuscan"), (1900, "umbertine"), (1975, "flats")])
def test_houses_look_their_age(year, kind):
    assert modern.kind_of(year, np.random.default_rng(0)) == kind


def test_large_old_buildings_are_convents_and_large_new_ones_halls():
    rng = np.random.default_rng(0)
    assert modern.looks({"building": "yes"}, 3000, 1600, mean=0, rng=rng)[0] == "tuscan"
    assert modern.looks({"building": "office"}, 3000, 1980, mean=0, rng=rng)[0] == "hall"
    assert modern.looks({"building": "apartments", "height": "31"}, 600, 1900, mean=0, rng=rng) == ("umbertine", 31.0)


def test_towers_lose_their_tops_in_1250():
    rng = np.random.default_rng(2)
    houses = [Building(shapely.box(0, 0, 9, 9), "medieval", 12, 1150, 1400, seed=1) for _ in range(40)]
    towers = [part for house in houses for part in modern.towered(house, rng, 1.0)]
    assert {t.kind for t in towers} == {"tower"}
    assert max(t.height for t in towers if t.end <= modern.CUT) > 40
    assert all(t.height <= modern.CUT_TO for t in towers if t.end > modern.CUT)
    later = Building(shapely.box(0, 0, 9, 9), "medieval", 12, 1300, 1400, seed=1)
    assert modern.towered(later, rng, 1.0) == [later]


def test_houses_before_end_with_the_mines():
    lot, full = shapely.box(0, 0, 12, 18), (np.array([-1000, 2000]), np.array([1.0, 1.0]))
    houses = list(modern.before(lot, 1700, 1960, [modern.MINES], full, np.random.default_rng(3)))
    assert houses and all(h.start >= 1700 and h.end <= 1960 for h in houses)
    assert not any(h.start < modern.MINES < h.end for h in houses)
    assert any(h.end == modern.MINES for h in houses)


def test_the_old_market_is_cleared():
    area = [latlon(x, y) for x, y in [(0, 0), (300, 0), (300, 200), (0, 200)]]
    geography = {"lost": [{"name": "Mercato Vecchio", "levels": [[900, 0.5], [1300, 0.9], [1884, 0.9]], "area": area}]}
    houses = fabric.lost(geography, shapely.Polygon())
    assert len(houses) > 50
    assert max(h.end for h in houses) < modern.CLEARED + 8
    assert {h.kind for h in houses} >= {"medieval", "tuscan", "tower"}
