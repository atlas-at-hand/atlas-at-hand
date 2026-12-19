"""Naples: how today's houses look their age, the houses before them on their lots, and the quarters the Risanamento
cleared."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.naples import fabric, modern


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.NAPLES):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


@pytest.mark.parametrize(("year", "kind"), [(-400, "house"), (900, "byzantine"), (1300, "medieval"), (1650, "palazzo"),
                                            (1840, "neoclassical"), (1900, "umbertine"), (1955, "flats"), (1975, "polykatoikia")])
def test_houses_look_their_age(year, kind):
    assert modern.kind_of(year, np.random.default_rng(0)) == kind


def test_tagged_height_wins_and_tall_new_ones_are_glass():
    rng = np.random.default_rng(0)
    assert modern.looks({"building": "apartments", "height": "31"}, 600, 1900, mean=0, rng=rng) == ("umbertine", 31.0)
    assert modern.looks({"building": "office", "height": "118"}, 900, 1994, mean=0, rng=rng) == ("glass", 118.0)
    assert modern.looks({"building": "church"}, 900, 1600, mean=0, rng=rng)[0] == "church"


def test_houses_before_end_with_the_bombs_and_follow_the_share_of_built_lots():
    lot = shapely.box(0, 0, 12, 18)
    full = (np.array([-1000, 2000]), np.array([1.0, 1.0]))
    houses = list(modern.before(lot, 1700, 1960, [modern.BOMBS], full, np.random.default_rng(3)))
    assert houses and all(h.start >= 1700 and h.end <= 1960 for h in houses)
    assert not any(h.start < modern.BOMBS < h.end for h in houses)
    assert any(h.end == modern.BOMBS for h in houses)
    empty = (np.array([-1000, 2000]), np.array([0.0, 0.0]))
    assert list(modern.before(lot, 1700, 1960, [], empty, np.random.default_rng(3))) == []


def test_the_risanamento_clears_its_quarters():
    area = [latlon(x, y) for x, y in [(0, 0), (300, 0), (300, 200), (0, 200)]]
    geography = {"lost": [{"name": "Pendino", "levels": [[900, 0.5], [1300, 0.9], [1888, 0.9]], "area": area}]}
    houses = fabric.lost(geography, shapely.Polygon())
    assert len(houses) > 50
    assert max(h.end for h in houses) < modern.RISANAMENTO + 21
    assert {h.kind for h in houses} >= {"medieval", "palazzo"}
