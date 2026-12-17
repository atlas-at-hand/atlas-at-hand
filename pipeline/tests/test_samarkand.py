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
