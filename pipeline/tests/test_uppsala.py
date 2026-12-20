"""Uppsala: the water of each age as the land rose, faster than at Stockholm, and the content inside the plane."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, place
from atlas.derivations.stockholm import waters as stockholm
from atlas.derivations.uppsala import waters


@pytest.fixture(autouse=True)
def uppsala():
    with place.visit(place.UPPSALA):
        yield


def test_the_water_falls_faster_than_at_stockholm():
    levels = [stockholm.rise(year, waters.RISE) for year in (-1000, 0, 800, 1273, 1500, 1800, 2026)]
    assert levels == sorted(levels, reverse=True)
    assert levels[-1] == 0
    for year in (-1000, 500, 1000, 1300, 1700):
        assert stockholm.rise(year, waters.RISE) > stockholm.rise(year)
    # Stockholm's own curve is the default.
    assert stockholm.rise(1300) == stockholm.rise(1300, stockholm.RISE)


def _ramp() -> ground.Ground:
    """Ground that rises one metre for every 500 metres north of a lake in the south."""
    def grid(half, cells):
        x, y = ground.centres(half, cells)
        return np.clip((y + 8000) / 500, 0, None)
    return ground.Ground(grid(place.HALF, 260), grid(place.INNER, 64))


def test_the_lake_reached_further_north_with_uppsalas_curve():
    lake = shapely.box(-place.HALF, -place.HALF, place.HALF, -8000)
    # About 5.8 metres higher before 1000, so the shore lay 2.9 km further north.
    wet = stockholm.Rising(_ramp(), _ramp(), lake, waters.RISE).water(1000)
    assert wet.contains(shapely.Point(0, -5300)) and not wet.contains(shapely.Point(0, -4800))
    assert not stockholm.Rising(_ramp(), _ramp(), lake).water(1000).contains(shapely.Point(0, -5300))


def test_the_landmarks_and_stages_lie_in_the_plane():
    for entry in place.content("landmarks"):
        if "at" in entry:
            x, y = place.spot(entry["at"])
            assert max(abs(x), abs(y)) < place.HALF, entry["id"]
    for stage in place.content("stages"):
        x, y = place.spot(stage["view"]["at"])
        assert max(abs(x), abs(y)) < place.HALF, stage["title"]
