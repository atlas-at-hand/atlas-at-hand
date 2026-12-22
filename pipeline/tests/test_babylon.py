"""What Babylon has that other cities do not: a river that left its bed, so that some houses end where it runs now and others wait
until the old bed is dry, and a city that was sacked, destroyed and left, whose houses become heaps of clay."""

import numpy as np
import pytest
import shapely

from atlas.derivations.babylon import fabric, river, trees
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.BABYLON):
        yield


def _globe(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def _geography() -> dict:
    return {"river": {"old": {"until": 700, "joins": _globe(-200, -2000), "points": [[*_globe(0, 9000), 150], [*_globe(0, -2100), 150]]}, "ponds_from": 1890, "dug": [],
                      "canals": [{"name": "Canal", "from": -1750, "to": 40, "width": 30, "points": [_globe(0, 500), _globe(3000, 500)]}]}}


def _waters() -> Waters:
    # Today's river runs a kilometre further west, and meets the old bed in the south.
    today = shapely.union_all([shapely.box(-1050, -2000, -950, 13000), shapely.box(-1050, -2100, 80, -1950), shapely.box(-60, -13000, 60, -1950)])
    return river.waters(_geography(), today, today)


def test_the_river_leaves_its_old_bed():
    waters = _waters()
    old, new = shapely.Point(0, 3000), shapely.Point(-1000, 3000)
    assert waters.before(-560).contains(old) and not waters.before(-560).contains(new)
    assert waters.before(699).contains(old)
    assert waters.before(701).contains(new) and not waters.before(701).contains(old)
    # South of the place where they meet there is water in every age.
    assert all(shape.contains(shapely.Point(0, -9000)) for _, shape in waters.ages)
    canal = shapely.Point(2000, 500)
    assert not waters.before(-1800).contains(canal) and waters.before(-560).contains(canal) and not waters.before(100).contains(canal)


def test_houses_end_when_the_river_comes_and_wait_until_it_has_gone():
    waters = _waters()
    west = Building(shapely.box(-1010, 100, -1000, 110), "mudbrick", 4, -500, 900, seed=5)
    bed = Building(shapely.box(-5, 100, 5, 110), "mudbrick", 4, 600, 1200, seed=5)
    never = Building(shapely.box(-5, 120, 5, 130), "mudbrick", 4, -500, 400, seed=5)
    dry = Building(shapely.box(500, 100, 510, 110), "mudbrick", 4, -500, 1200, seed=5)
    kept = river.on_land([west, bed, never, dry], waters)
    assert kept == [west, bed, dry]
    assert west.end <= 701 and 700 <= bed.start <= 760 and (dry.start, dry.end) == (-500, 1200)


def test_the_sacked_and_the_abandoned_city_become_heaps_until_a_new_house_comes():
    lot = shapely.box(0, 0, 14, 14)
    sacked = Building(lot, "mudbrick", 4, -1700, -1592, seed=7)
    rebuilt = Building(lot, "mudbrick", 4, -1570, -1400, seed=8)
    heaps = fabric.heaps([sacked, rebuilt])
    assert [(h.start, h.end, h.kind) for h in heaps] == [(-1592, -1570, "ruin")]
    empty = [Building(shapely.box(k * 20, 0, k * 20 + 12, 12), "mudbrick", 4, -400, 50, seed=k + 1) for k in range(200)]
    left = fabric.heaps(empty)
    assert 0.2 * len(empty) < len(left) < 0.5 * len(empty)
    assert all(h.end - h.start >= fabric.LAY[0] and not h.paved for h in left)


def test_only_the_quarters_that_were_dug_keep_the_feet_of_their_walls():
    houses = [Building(shapely.box(x, 0, x + 14, 14), "mudbrick", 4, -560, 60, seed=3) for x in (0, 500)]
    area = [_globe(-50, -50), _globe(-50, 50), _globe(50, 50), _globe(50, -50)]
    feet = fabric.feet(houses, [{"area": area, "from": 1908, "to": 2005}])
    assert [(f.start, f.end, f.height) for f in feet] == [(1908, 2005, fabric.FEET)]


def test_no_palm_stands_in_the_water_of_its_time():
    waters = _waters()
    rows = np.array([[0, 3000, 9, 1, -500, 300], [0, 3000, 9, 1, 800, 1500], [-1000, 3000, 9, 1, -500, 300], [-1000, 3000, 9, 1, 500, 900]], float)
    assert trees._dry(rows, waters)[:, 4].tolist() == [800, -500]


def test_the_content_keeps_its_buildings_out_of_the_old_river():
    geography, entries = place.content("geography"), place.content("landmarks")
    old = geography["river"]["old"]
    bed = river.course(old["points"])
    allowed = {"west-outwork", "hanging-gardens"}
    ancient = [e for e in entries if "at" in e and place.year(e["phases"][0][0]) < 100]
    wet = {e["id"] for e in ancient if bed.contains(shapely.Point(place.spot(e["at"])))}
    assert wet <= allowed
    # The seven piers of the bridge stand in the river.
    bridge = next(b for b in geography["bridges"] if b["name"] == "Bridge over the Euphrates")
    assert bed.contains(shapely.Point(place.spot(bridge["at"])))
