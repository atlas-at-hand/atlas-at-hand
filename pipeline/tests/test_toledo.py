"""Toledo: the houses before ours by age, the siege of the Alcázar, the cigarrales, the Tagus and its reservoir, and the content."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.toledo import fabric, waters
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def toledo():
    with place.visit(place.TOLEDO):
        yield


@pytest.mark.parametrize(("start", "kinds", "low", "high"), [
    (-400, {"adobe"}, 2.8, 3.6), (100, {"domus"}, 4, 7.5), (600, {"rammed", "domus"}, 3.6, 6), (900, {"courtyard"}, 3.8, 6.5),
    (1300, {"courtyard", "medieval"}, 4.5, 8), (1600, {"plastered", "courtyard"}, 6.5, 10.5), (1850, {"plastered"}, 8, 12.5)])
def test_the_houses_before_ours_look_their_age(start, kinds, low, high):
    rng = np.random.default_rng(3)
    for _ in range(20):
        house = fabric.house("medina", shapely.box(0, 0, 14, 18), start, start + 100, rng)
        assert house.kind in kinds and low <= house.height <= high


def test_the_houses_around_the_alcazar_end_in_the_siege_and_leave_ruins():
    near, far = Building(shapely.box(0, 0, 12, 12), "plastered", 9, 1700, 1980), Building(shapely.box(500, 0, 512, 12), "plastered", 9, 1700, 1980)
    after = fabric.siege([near, far], shapely.box(-50, -50, 50, 50))
    assert near.end == fabric.SIEGE and far.end == 1980
    ruins = [b for b in after if b is not near and b is not far]
    assert ruins and all(b.start == fabric.SIEGE and b.end <= fabric.SIEGE + 15 for b in ruins)


def test_the_cigarrales_stand_in_their_area_from_their_century():
    lat, lon = place.here().lat, place.here().lon
    area = [[lat - 0.002, lon - 0.002], [lat - 0.002, lon + 0.002], [lat + 0.002, lon + 0.002], [lat + 0.002, lon - 0.002]]
    found = fabric.cigarrales([{"name": "test", "from": 1550, "count": 12, "area": area}])
    outline = place.area(area)
    assert len(found) == 12
    assert all(outline.buffer(15).contains(b.shape) and 1550 <= b.start < 1700 and b.end == place.NOW for b in found)


def test_the_reservoir_holds_water_only_from_the_year_it_was_filled():
    tagus = shapely.LineString([(-3000, 0), (3000, 0)])
    pond = shapely.box(-200, 500, 200, 600)
    reservoir = shapely.box(-1000, -3000, 1000, -2000)
    features = [Feature("w1", {"waterway": "river", "name": "Río Tajo"}, shapely.LineString(np.column_stack(place.to_globe(*np.array(tagus.coords).T)))),
                Feature("r2", {"natural": "water"}, shapely.Polygon(np.column_stack(place.to_globe(*np.array(reservoir.exterior.coords).T))))]
    now = shapely.union_all([tagus.buffer(40), pond, reservoir])
    found = waters.waters({"dug": [{"name": "test", "osm": "r2", "from": 1972}]}, features, now)
    assert found.before(1900).area == pytest.approx(tagus.buffer(40).area, rel=0.01)
    assert found.before(1965).intersects(pond) and not found.before(1965).intersects(reservoir.buffer(-10))
    assert not found.before(1972).intersects(reservoir.buffer(-10)) and found.today.intersects(reservoir.buffer(-10))


def test_the_content_holds_together():
    stages = place.content("stages")
    years = [place.year(s["year"]) for s in stages]
    assert years == sorted(years) and 25 <= len(stages) <= 31
    landmarks = place.content("landmarks")
    assert len({m["id"] for m in landmarks}) == len(landmarks) >= 100
    geography = place.content("geography")
    for town in geography["towns"]:
        levels = [place.year(y) for y, _ in town["levels"]]
        assert levels == sorted(levels)
