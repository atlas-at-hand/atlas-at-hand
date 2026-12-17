"""Samarkand: the rowing canal of each time, the lesser mosques, the gardens of the old town and the looks of today's houses."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.samarkand import fabric, modern, mosques, river


@pytest.fixture(autouse=True)
def samarkand():
    with place.visit(place.SAMARKAND):
        yield


def flat(z=700.0):
    return ground.Ground(np.full((64, 64), z), np.full((64, 64), z))


def test_the_rowing_canal_is_water_only_after_it_was_dug():
    geography = {"river": {"canals": [], "covered": 1950, "ponds_from": 1965, "rowing": 2016}}
    running, rowing = shapely.box(-1000, -5, 1000, 5), shapely.box(3000, -40, 5000, 40)
    waters = river.waters(geography, running, shapely.Polygon(), shapely.union_all([running, rowing]), rowing)
    canal, stream = shapely.Point(4000, 0), shapely.Point(0, 0)
    assert waters.before(1500).contains(stream) and not waters.before(1500).contains(canal)
    assert not waters.before(2015).contains(canal)
    assert waters.today.contains(canal)


def test_lesser_mosques_turn_their_backs_to_mecca():
    hall = shapely.affinity.rotate(shapely.box(380, 490, 404, 512), 20)
    rows = [today.Outline("w1", {"building": "mosque"}, hall, hall.centroid)]
    found, names, _ = mosques.minor(rows, flat(), shapely.Point(0, 0).buffer(2000), shapely.Polygon())
    assert names == {"w1"}
    assert abs((found[0]["turn"] - mosques.FRONT + 180) % 360 - 180) <= 45


def test_the_old_town_thins_into_gardens_away_from_the_bazaar():
    geography = {"towns": [{"name": "Old city", "style": "old", "area": [[39.640, 66.955], [39.640, 66.995], [39.665, 66.995], [39.665, 66.955]]}]}
    gardens = fabric.Gardens(geography)
    near, far = place.spot([39.6580, 66.9780]), place.spot([39.6420, 66.9600])
    rng = np.random.default_rng(1)

    def houses(at):
        return [Building(shapely.box(at[0] + dx, at[1] + dy, at[0] + dx + 12, at[1] + dy + 12), "mudbrick", 5, 1500, 1700)
                for dx, dy in rng.uniform(-300, 300, (300, 2))]

    assert gardens.of(houses(near)).mean() < 0.1 < gardens.of(houses(far)).mean()
    # Houses of the 20th century have no gardens left out.
    late = [Building(b.shape, "mudbrick", 5, 1920, 2000) for b in houses(far)]
    assert not gardens.of(late).any()


@pytest.mark.parametrize(("year", "old", "russian", "kinds"), [
    (1850, True, False, {"mudbrick", "baghdadi"}),
    (1900, False, True, {"pastel", "khedival"}),
    (1975, False, False, {"panel"}),
])
def test_houses_take_the_looks_of_their_time_and_quarter(year, old, russian, kinds):
    shape = shapely.box(0, 0, 30, 20)
    row = today.Outline("w2", {"building": "apartments"}, shape, shape.centroid)
    found = {modern.looks(row, year, 14, old=old, russian=russian, rng=np.random.default_rng(seed))[0] for seed in range(20)}
    assert found <= kinds


class _Land:
    """No river anywhere."""

    def since(self, _):
        return None


def test_villages_fill_from_the_middle_along_their_lanes():
    geography = {"villages": [{"name": "Test", "at": [39.70, 66.95], "radius": 400, "levels": [[1000, 0.1], [1500, 0.4]]}]}
    village = fabric.villages(geography, _Land(), shapely.Polygon())
    middle = shapely.Point(place.spot([39.70, 66.95]))
    early = [h for h in village.houses if h.start <= 1050 < h.end]
    late = [h for h in village.houses if h.start >= 1100]
    assert sum(h.start <= 1450 < h.end for h in village.houses) > 1.5 * len(early) > 10
    assert np.mean([h.shape.distance(middle) for h in early]) < np.mean([h.shape.distance(middle) for h in late])
    # Every house has a walled garden of its years behind it.
    assert len(village.walls) == len(village.gardens) >= len(village.houses) - 2
    assert all(w.height < fabric.GARDEN_WALL for w in village.walls)


def test_pools_lie_in_the_old_city_and_keep_off_what_is_taken():
    area = [[39.640, 66.955], [39.640, 66.995], [39.665, 66.995], [39.665, 66.955]]
    geography = {"towns": [{"name": "Old city", "area": area}]}
    free = place.area(area).difference(shapely.Point(0, -790).buffer(300))
    found, trees = fabric.pools(geography, free)
    assert len(found) > 10 and len(trees) > 5 * len(found)
    for x, y, side, first, last in found:
        assert free.contains(shapely.Point(x, y).buffer(side / 2))
        assert fabric.DUG[0] <= first < fabric.DUG[1] and fabric.FILLED[0] <= last < fabric.FILLED[1]


def test_ruins_stand_only_in_their_years_and_not_on_houses():
    area = [[39.651, 66.960], [39.657, 66.960], [39.657, 66.967], [39.651, 66.967]]
    geography = {"towns": [{"name": "Kok Saray", "area": area, "ruins": [1720, 1870]}]}
    hall = Building(shapely.Point(place.spot([39.654, 66.9635])).buffer(40), "baghdadi", 8, 1500, 1800)
    found = fabric.ruins(geography, [hall], _Land())
    assert len(found) > 50
    assert all(1720 <= r.start and r.end <= 1870 and r.height < 3.5 for r in found)
    assert not any(r.shape.intersects(hall.shape) for r in found)


def test_quarters_fill_by_the_bazaar_and_the_lanes_first():
    spine = shapely.LineString([place.spot(p) for p in fabric.SPINES[0]])
    x, y = spine.interpolate(0.5, normalized=True).coords[0]
    pieces = [shapely.box(x + d, y - 6, x + d + 12, y + 6) for d in np.arange(-900, 900, 30.0)]
    fabric.SHARED.update(spines=spine, near=shapely.Polygon())
    try:
        found = fabric.ranks(fabric.Quarter("Old city", shapely.Polygon(), np.zeros(1), np.zeros(1), 300), pieces, np.random.default_rng(1))
    finally:
        fabric.SHARED.clear()
    far = shapely.distance(spine, shapely.points([p.centroid.coords[0] for p in pieces]))
    assert sorted(found.tolist()) == pytest.approx((np.arange(len(pieces)) + 0.5) / len(pieces))
    assert found[far < 150].mean() < found[far > 500].mean()


def test_lanes_leave_out_roundabouts_and_paths_in_rings():
    class Way:
        def __init__(self, tags, shape):
            self.tags, self.shape = tags, shape
    ring = shapely.LineString([(0, 0), (10, 0), (10, 10), (0, 0)])
    assert fabric._ring(Way({"highway": "footway"}, ring))
    assert fabric._ring(Way({"highway": "residential", "junction": "roundabout"}, shapely.LineString([(0, 0), (5, 5)])))
    assert not fabric._ring(Way({"highway": "residential"}, ring))
    assert not fabric._ring(Way({"highway": "footway"}, shapely.LineString([(0, 0), (5, 5)])))


def test_tall_and_large_buildings_without_a_year_come_after_the_low_town():
    shape = shapely.box(0, 0, 40, 40)
    rng = np.random.default_rng(3)
    assert modern._not_before(today.Outline("w1", {"building": "yes", "building:levels": "9"}, shape, shape.centroid), rng) >= modern.HIGH[1]
    big = shapely.box(0, 0, 50, 50)
    assert modern._not_before(today.Outline("w2", {"building": "yes"}, big, big.centroid), rng) >= modern.LARGE[1]
    small = shapely.box(0, 0, 10, 10)
    assert modern._not_before(today.Outline("w3", {"building": "yes"}, small, small.centroid), rng) == 0
