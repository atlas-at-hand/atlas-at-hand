"""What Hattusa has that other cities do not: a city that burned and lay under grass for three thousand years, whose
houses become heaps of burned brick and then footings of stone where the excavators cleared them, and quarters that
thin out at their edges and keep off steep ground."""

import numpy as np
import pytest
import shapely

from atlas.derivations.cairo.river import Dry
from atlas.derivations.city import ground, place
from atlas.derivations.city.shores import Waters
from atlas.derivations.hattusa import fabric


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.HATTUSA):
        yield


def _square(lat: float, lon: float, half: float) -> list[list[float]]:
    return [[lat + half, lon - half], [lat + half, lon + half], [lat - half, lon + half], [lat - half, lon - half]]


def _slope(steep_from: float) -> ground.Ground:
    """Level ground west of `steep_from` metres east of the middle, and a cliff east of it."""
    def grid(half: float, cells: int) -> np.ndarray:
        x, _ = ground.centres(half, cells)
        return 1000 + np.where(x > steep_from, (x - steep_from) * 0.8, 0)
    return ground.Ground(grid(place.HALF, 520), grid(place.INNER, 512))


def test_the_burned_city_becomes_heaps_and_then_footings_where_it_was_dug():
    lat, lon = place.HATTUSA.lat, place.HATTUSA.lon
    geography = {
        "towns": [{"name": "Lower City", "style": "city", "exact": True, "area": _square(lat, lon, 0.002),
                   "levels": [[-1650, 0], [-1600, 0.8], [-1181, 0.8], [-1179, 0]]}],
        "excavated": [{"area": _square(lat, lon - 0.001, 0.001), "from": 1960}],
    }
    dry = Dry(Waters(shapely.Polygon(), []))
    houses = fabric.towns(geography, dry, shapely.Polygon(), _slope(5000))
    city = [h for h in houses if h.kind in ("mudbrick", "adobe")]
    heaps = [h for h in houses if h.kind == "ruin"]
    footings = [h for h in houses if h.kind == "inca"]
    assert city and heaps and footings
    assert max(h.end for h in city) <= fabric.BURNED + 10
    assert all(fabric.BURNED - 30 <= h.start and h.end < fabric.BURNED + 200 and not h.paved for h in heaps)
    # Only the dug half keeps its footings, open from the year of the digging to today.
    assert all(h.start == 1960 and h.end == place.NOW and h.shape.centroid.x < 10 for h in footings)


def test_lots_near_the_edge_and_on_steep_ground_fill_last():
    quarter = fabric.Quarter("Town", shapely.box(-320, -320, 320, 320), np.array([0, 1]), np.array([0.0, 1.0]), 260)
    lots = [shapely.Point(x, y).buffer(8) for x in np.arange(-300, 301, 25) for y in np.arange(-300, 301, 25)]
    ranks = fabric.ranks(quarter, lots, np.random.default_rng(3), _slope(150))
    x = np.array([p.centroid.x for p in lots])
    y = np.array([p.centroid.y for p in lots])
    inner = (np.abs(x) < 100) & (np.abs(y) < 100)
    edge = (np.abs(y) > 260) & (x < 100)
    assert ranks[inner].mean() < ranks[edge].mean() - 0.1
    # The cliff in the east is never built on.
    assert (ranks[x > 200] > 1).all()


def test_anitta_leaves_heaps_until_a_new_house_takes_the_lot():
    from atlas.derivations.city.buildings import Building
    lot = shapely.box(0, 0, 12, 12)
    burned = Building(lot, "mudbrick", 4, -1800, -1700, seed=7)
    rebuilt = Building(lot, "mudbrick", 4, -1660, -1400, seed=8)
    elsewhere = Building(shapely.box(40, 0, 52, 12), "mudbrick", 4, -1800, -1702, seed=9)
    heaps = fabric.heaps([burned, rebuilt, elsewhere])
    assert [(h.start, h.end) for h in heaps if h.shape.centroid.x < 20] == [(-1700, -1660)]
    assert all(h.kind == "ruin" and not h.paved for h in heaps) and len(heaps) == 2
