"""Stockholm: the water of each age as the land rose, and what may stand on it."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, place
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.stockholm import waters


@pytest.fixture(autouse=True)
def stockholm():
    with place.visit(place.STOCKHOLM):
        yield


def test_the_water_falls_as_the_land_rises():
    levels = [waters.rise(year) for year in (-1000, 0, 1000, 1250, 1500, 1800, 2026)]
    assert levels == sorted(levels, reverse=True)
    assert levels[0] == 14 and levels[-1] == 0
    assert 2.5 < waters.rise(1300) < 3.5


def _ramp() -> ground.Ground:
    """Ground that rises one metre for every 500 metres east of a sea in the west, with a basin far inland."""
    def grid(half, cells):
        x, y = ground.centres(half, cells)
        z = np.clip((x + 5000) / 500, 0, None)
        return np.where(np.hypot(x - 6000, y) < 800, 0.5, z)
    return ground.Ground(grid(place.HALF, 260), grid(place.INNER, 64))


def test_the_sea_reaches_only_low_ground_that_joins_it():
    sea = shapely.box(-place.HALF, -place.HALF, -5000, place.HALF)
    rising = waters.Rising(_ramp(), _ramp(), sea)
    wet = rising.water(1000)
    # About 4.8 metres above today's sea lay under water, so the shore was about 2.4 km further east.
    assert wet.contains(shapely.Point(-3000, 0)) and not wet.contains(shapely.Point(-2000, 0))
    # A low basin that the sea cannot reach stays dry.
    assert not wet.contains(shapely.Point(6000, 0))
    assert not rising.water(1800).contains(shapely.Point(-4000, 0))


def test_houses_wait_for_the_land():
    sea = shapely.box(-place.HALF, -place.HALF, -5000, place.HALF)
    geography = {"fills": [], "dug": [], "lost": []}
    ages = waters.waters(geography, [], sea, waters.Rising(_ramp(), _ramp(), sea))
    dry = Dry(ages)
    since = dry.many(np.array([[-4800, 0], [-1000, 0], [9000, 0]]))
    assert since[0] > since[1] > -9999 and since[2] == -9999


def test_a_canal_is_land_until_it_is_dug():
    sea = shapely.box(-place.HALF, -place.HALF, -5000, place.HALF)
    canal = shapely.box(-5000, -30, 5000, 30)
    corners = [place.to_globe(x, y)[::-1] for x, y in canal.exterior.coords[:-1]]
    geography = {"fills": [], "dug": [{"name": "canal", "from": 1834, "areas": [corners]}], "lost": []}
    ages = waters.waters(geography, [], sea.union(canal), waters.Rising(_ramp(), _ramp(), sea.union(canal)))
    # The ground beside the canal is 18 metres up, above every old sea.
    assert not ages.before(-1000).contains(shapely.Point(4000, 0))
    assert ages.before(1834).contains(shapely.Point(4000, 0)) is False
    assert ages.before(1840).contains(shapely.Point(4000, 0))
