"""Umeå: the sea of each age as the land rose, the farms of the villages along their roads, and what may stand on it."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, place
from atlas.derivations.st_petersburg.waters import Dry
from atlas.derivations.umea import fabric, waters
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def umea():
    with place.visit(place.UMEA):
        yield


def test_the_sea_falls_as_the_land_rises():
    levels = [waters.rise(year) for year in (-1000, 0, 1000, 1300, 1622, 1888, 2026)]
    assert levels == sorted(levels, reverse=True)
    assert levels[-1] == 0
    # About 8 mm a year in the last centuries, faster before.
    assert 0.7 < waters.rise(1900) / 125 * 100 < 1.2
    assert waters.rise(1000) > 8


def _ramp() -> ground.Ground:
    """Ground that rises one metre for every 500 metres east of a sea in the west, with a lake far inland at 20 metres; the east end stands higher than the sea ever rose."""
    def grid(half, cells):
        x, y = ground.centres(half, cells)
        z = np.clip((x + 5000) / 500, 0, None)
        return np.where(np.hypot(x - 6000, y) < 800, 20.0, z)
    return ground.Ground(grid(place.HALF, 260), grid(place.INNER, 64))


def test_the_sea_reaches_only_low_ground_that_joins_it():
    sea = shapely.box(-place.HALF, -place.HALF, -5000, place.HALF)
    lake = shapely.Point(6000, 0).buffer(800)
    rising = waters.Rising(_ramp(), _ramp(), shapely.union_all([sea, lake]), sea)
    wet = rising.water(1000)
    # The sea stood several metres higher, so the shore lay kilometres further east; the lake far up stays a lake.
    level = waters.rise(1000)
    assert wet.contains(shapely.Point(-5000 + 500 * (level - 1), 0)) and not wet.contains(shapely.Point(-5000 + 500 * (level + 1), 0))
    assert not wet.contains(shapely.Point(6000, 0))


def test_today_s_lakes_stay_water_in_every_age():
    sea = shapely.box(-place.HALF, -place.HALF, -5000, place.HALF)
    lake = shapely.Point(6000, 0).buffer(800)
    whole = shapely.union_all([sea, lake])
    geography = {"fills": [], "dug": [], "lost": []}
    ages = waters.waters(geography, [], whole, waters.Rising(_ramp(), _ramp(), whole, sea))
    assert all(shape.contains(shapely.Point(6000, 0)) for _, shape in ages.ages)
    dry = Dry(ages)
    since = dry.many(np.array([[-4800, 0], [-1000, 0], [12000, 0]]))
    assert since[0] > since[1] > -9999 and since[2] == -9999


def test_a_village_thins_out_along_its_roads():
    road = Feature("w1", {"highway": "unclassified"}, shapely.LineString([place.to_globe(x, 0) for x in (-3000, 3000)]))
    entry = {"name": "By", "at": list(place.to_globe(0, 0))[::-1], "radius": 600, "levels": [[1500, 0], [1600, 0.6], [1900, 0.6]]}
    farms = fabric.villages([entry], [road], shapely.Polygon(), Dry(waters.shores.Waters(shapely.Polygon(), [(place.NOW, shapely.Polygon())])))
    x = np.array([b.shape.centroid.x for b in farms if b.start < 1800])
    y = np.array([b.shape.centroid.y for b in farms])
    assert len(x) > 20
    # The farms stand beside the road, none on it, and more of them near the middle than further out.
    assert np.all(np.abs(y) > 3) and np.all(np.abs(y) < 60)
    assert (np.abs(x) < 400).sum() > (np.abs(x) > 800).sum() > 0 or (np.abs(x) > 800).sum() == 0
