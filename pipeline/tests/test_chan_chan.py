"""What Chan Chan has that other cities do not: a river turned from its course, quarters of small rooms between the palaces, and
ruins that programs take for houses."""

import numpy as np
import pytest
import shapely

from atlas.derivations import chan_chan
from atlas.derivations.chan_chan import fabric, modern, water
from atlas.derivations.city import landmarks, place, today
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def here():
    with place.visit(place.CHAN_CHAN):
        yield


def latlon(x: float, y: float) -> list[float]:
    return [float(v) for v in place.to_globe(x, y)][::-1]


def corners(box: tuple[float, float, float, float]) -> list[list[float]]:
    w, s, e, n = box
    return [latlon(w, s), latlon(e, s), latlon(e, n), latlon(w, n)]


def feature(shape, **tags) -> Feature:
    globe = shapely.transform(shape, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))
    return Feature(tags.pop("id", "w1"), tags, globe)


SEA = shapely.box(-13_000, -13_000, -5_000, 13_000)


def test_the_river_leaves_its_old_course_in_the_year_it_was_turned():
    new = shapely.LineString([(-5_000, 0), (5_000, 0)]).buffer(17)
    courses = [{"name": "Moche", "until": 1605, "points": [latlon(-2_000, 0), latlon(0, 600), latlon(2_000, 0)], "reach": corners((-1_900, -100, 1_900, 100))}]
    waters = water.waters(SEA, new, courses)
    old, turned, far = shapely.Point(0, 600), shapely.Point(0, 0), shapely.Point(-4_000, 0)
    assert waters.years == [1605, water.DYKED]
    assert waters.before(1500).contains(old) and not waters.before(1500).contains(turned)
    assert waters.before(1700).contains(turned) and not waters.before(1700).contains(old)
    assert all(waters.before(y).contains(far) for y in (1500, 1700, 2000))
    # Its bed was wider before the dykes.
    bank = shapely.Point(-3_500, 24)
    assert waters.before(1700).contains(bank) and not waters.before(2000).contains(bank)


def test_a_river_that_the_map_has_only_as_a_line_gets_a_bed():
    line = feature(shapely.LineString([(0, 0), (900, 0)]), waterway="river", name="Río Moche")
    other = feature(shapely.LineString([(0, 500), (900, 500)]), waterway="river", name="Río Seco")
    banks = feature(shapely.box(200, 10, 300, 60), water="river")
    dry = feature(shapely.box(0, 480, 900, 520), water="river")
    bed = water.river([line, other, banks, dry])
    assert bed.contains(shapely.Point(400, water.BED / 2 - 1)) and bed.contains(shapely.Point(250, 50))
    assert not bed.intersects(shapely.Point(400, 500))


def test_old_streets_are_earth_until_asphalt_came():
    way = {"from": 1540, "to": 2030, "width": 8, "surface": "asphalt", "points": [[0, 0], [9, 0]]}
    earth, asphalt = chan_chan.surfaced(way)
    assert (earth["from"], earth["to"], earth["surface"]) == (1540, chan_chan.ASPHALT, "earth")
    assert (asphalt["from"], asphalt["to"], asphalt["surface"]) == (chan_chan.ASPHALT, 2030, "asphalt")
    assert chan_chan.surfaced({**way, "from": 1970}) == [{**way, "from": 1970}]


def test_households_of_craftspeople_are_small_low_rooms_wall_to_wall_inside_their_lot():
    rng = np.random.default_rng(1)
    lot = shapely.geometry.polygon.orient(shapely.affinity.rotate(shapely.box(0, 0, 14, 11), 20))
    rooms = [b for _ in range(20) for b in fabric.cluster(lot, 1200, 1470, rng)]
    assert len(rooms) > 60
    assert all(b.height < 3 and b.shape.area < 45 and lot.buffer(0.3).contains(b.shape) for b in rooms)
    assert {b.kind for b in rooms} == {"quincha", "hut"}


def test_a_lesser_lord_has_a_high_wall_around_his_rooms():
    lot = shapely.geometry.polygon.orient(shapely.box(0, 0, 40, 34))
    wall, rooms = fabric.lordly(lot, 1200, 1470, np.random.default_rng(1))
    assert wall.height > rooms.height and shapely.Polygon(wall.shape.exterior).contains(rooms.shape)


def test_houses_change_when_the_spanish_come():
    rng = np.random.default_rng(3)
    lot = shapely.geometry.polygon.orient(shapely.box(0, 0, 24, 20))
    assert {b.kind for _ in range(30) for b in fabric.house("core", lot, 1300, 1530, rng)} == {"adobe"}
    core = [b for _ in range(40) for b in fabric.house("core", lot, 1700, 1759, rng)]
    assert {b.kind for b in core} == {"adobe", "mudbrick", "bayed"}


def test_what_programs_take_for_houses_in_the_ruins_is_left_out(monkeypatch):
    square = shapely.box(0, 0, 10, 10)
    rows = [today.Outline(name, {"building": "yes"}, shape, shape.centroid) for name, shape in
            [("google-1.0.0", square), ("w7.0.0", square), ("google-2.0.0", shapely.affinity.translate(square, 500, 0))]]
    monkeypatch.setattr(modern.lima, "outlines", lambda *_: rows)
    left = modern.outlines(None, [feature(square, id="w7", building="yes")], set(), [corners((-50, -50, 50, 50))])
    assert [r.name for r in left] == ["w7.0.0", "google-2.0.0"]


def test_the_palaces_do_not_stand_on_one_another():
    palaces = [e for e in place.content("landmarks") if e["shape"]["kind"] == "ciudadela" and "at" in e]
    grounds = [landmarks.footprint(e["shape"], "whole", *place.spot(e["at"]), e["turn"], None) for e in palaces]
    assert len(grounds) >= 9
    assert all(a.intersection(b).area < 0.02 * min(a.area, b.area) for i, a in enumerate(grounds) for b in grounds[:i])
