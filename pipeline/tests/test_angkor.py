"""What Angkor has that no other city has: a forest kilometres wide that the model of the surface measured instead of the
ground, and medieval houses on mounds beside ponds, on a grid inside the enclosures and that empty after the court left."""

import numpy as np
import pytest
import shapely

from atlas.derivations.angkor import fabric, relief
from atlas.derivations.city import ground, place


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.ANGKOR):
        yield


def _grid(half: float, cells: int, forest, bank, pond) -> np.ndarray:
    """A plain at 20 m rising to the north, with a forest 30 m high, a bank 4 m high and a pond whose cells differ."""
    x, y = ground.centres(half, cells)
    out = 20 + y / 1000
    out = np.where(shapely.contains_xy(forest, x, y), out + 30, out)
    out = np.where(shapely.contains_xy(bank, x, y), out + 4, out)
    return np.where(shapely.contains_xy(pond, x, y), out + np.random.default_rng(1).uniform(-1, 1, out.shape), out)


def test_the_forest_comes_off_the_ground_but_banks_and_level_water_stay():
    forest = shapely.box(-4000, -4000, -1000, -1000)
    bank = shapely.box(2000, -6000, 2100, 6000)
    pond = shapely.box(-5000, 3000, -4000, 4000)
    surface = ground.Ground(_grid(place.HALF, 260, forest, bank, pond), _grid(place.INNER, 128, forest, bank, pond))
    heights, canopy = relief.bare(surface, surface, [], [pond])
    assert abs(heights.at(-2500, -2500)[0] - (20 - 2.5)) < 2
    assert canopy.at(-2500, -2500)[0] > 25 and canopy.at(6000, -6000)[0] < relief.CANOPY
    assert heights.at(2050, 0)[0] > 22.5
    x, y = ground.centres(place.HALF, 260)
    inside = shapely.contains_xy(pond.buffer(-200), x, y)
    assert np.ptp(heights.all[inside]) < 1e-6


def test_houses_stand_on_a_grid_of_ponds_and_empty_with_their_zone():
    lat, lon = place.ANGKOR.lat, place.ANGKOR.lon
    zone = {"name": "Enclosure", "pattern": "grid", "block": 100, "mounds": [4, 5],
            "area": [[lat + 0.004, lon - 0.004], [lat + 0.004, lon + 0.004], [lat - 0.004, lon + 0.004], [lat - 0.004, lon - 0.004]],
            "levels": [[1100, 0], [1150, 0.9], [1300, 0.9], [1400, 0]]}
    houses, ponds, gardens = fabric.medieval({"settled": [zone]}, shapely.Polygon())
    # About 0.8 km by 0.9 km in blocks of 100 m, with a pond in each.
    assert 50 < len(ponds) < 90
    assert len(houses) > 4 * len(ponds) and gardens
    assert min(h.start for h in houses) >= 1100 and max(h.end for h in houses) <= 1420
    # In 1250 nearly all mounds are lived on, and no house stands in a pond.
    standing = [h for h in houses if h.start <= 1250 < h.end]
    assert len(standing) > 3 * len(ponds)
    water = shapely.union_all([shape for shape, _, _ in ponds])
    assert not any(water.intersects(h.shape) for h in standing)
