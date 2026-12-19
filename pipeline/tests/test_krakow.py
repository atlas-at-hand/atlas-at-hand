"""Kraków: the moat outside the town wall, and the mounds taken out of today's ground until their year."""

import numpy as np
import pytest
import shapely

from atlas.derivations import krakow
from atlas.derivations.city import ground, place
from atlas.derivations.krakow import waters


@pytest.fixture(autouse=True)
def city():
    with place.visit(place.KRAKOW):
        yield


def test_the_moat_runs_outside_the_wall():
    ring = [[50.0640, 19.9350], [50.0640, 19.9400], [50.0600, 19.9400], [50.0600, 19.9350], [50.0640, 19.9350]]
    moat = waters.moats({"walls": [{"points": ring, "width": 3, "moat": 20}]})
    town = place.area(ring)
    assert 0.8 * town.length * 20 < moat.area < 1.3 * town.length * 20
    assert not moat.intersects(town.buffer(-1))
    assert moat.within(town.buffer(40))


def test_a_mound_is_taken_out_of_the_slope_it_stands_on():
    cells = 1300
    x, y = ground.centres(place.HALF, cells)
    slope = 200 + 0.01 * x
    at = [50.0549, 19.8932]
    mx, my = place.spot(at)
    mound = np.clip(34 - np.hypot(x - mx, y - my) * 0.8, 0, None)
    inner = np.full((16, 16), 200.0)
    flat = krakow._without_mounds(ground.Ground(slope + mound, inner), [{"at": at, "flatten": 45}, {"at": at}])
    near = np.hypot(x - mx, y - my) < 60
    assert np.abs(flat.all[near] - slope[near]).max() < 0.5
    assert (flat.inner == inner).all()
