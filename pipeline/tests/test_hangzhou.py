"""What Hangzhou has that no other city has: water kept to an area, and the houses of the lower Yangtze."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.hangzhou import fabric
from atlas.derivations.seoul import waters


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.HANGZHOU):
        yield


def test_a_water_kept_within_an_area_keeps_only_its_part_inside():
    lat, lon = place.HANGZHOU.lat, place.HANGZHOU.lon
    west = [[lat - 0.01, lon - 0.01], [lat + 0.01, lon - 0.01], [lat + 0.01, lon], [lat - 0.01, lon]]
    whole = waters._entry({"channel": [[lat, lon - 0.005, 100], [lat, lon + 0.005, 100]]}, {})
    part = waters._entry({"channel": [[lat, lon - 0.005, 100], [lat, lon + 0.005, 100]], "within": west}, {})
    assert 0.4 < part.area / whole.area < 0.6
    assert part.bounds[2] <= 1


def test_houses_are_huts_then_of_rammed_earth_then_of_brick_under_dark_tiles():
    rng = np.random.default_rng(1)
    lot = shapely.box(0, 0, 14, 18)
    assert fabric.house("hut", lot, -5999, -5000, rng).kind == "hut"
    assert fabric.house("town", lot, 600, 700, rng).kind == "rammed"
    later = {fabric.house("town", lot, 1200, 1276, rng).kind for _ in range(40)}
    assert later == {"yashiki", "siheyuan"}
