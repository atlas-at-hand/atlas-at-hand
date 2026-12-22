"""Mohenjo-daro: a city cut along the compass whose houses are rebuilt after floods, left, buried and dug out again, a river that
moved away, and mounds that keep their height."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.today import Outline
from atlas.derivations.mohenjo_daro import fabric, modern, paths, river, trees
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.MOHENJO_DARO):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def square(x: float, y: float, side: float) -> list[list[float]]:
    return [spot(x, y), spot(x + side, y), spot(x + side, y + side), spot(x, y + side)]


@pytest.fixture
def town() -> dict:
    return {"towns": [{"name": "Block", "slack": 2, "area": square(0, 0, 240), "levels": [[-2500, 0], [-2499, 0.9], [-1900, 0.9], [-1780, 0]]}],
            "excavated": [{"name": "Dug", "from": 1926, "area": square(-10, -10, 130)}]}


def test_the_dug_quarter_shows_its_walls_from_the_year_of_the_digging(town):
    houses = fabric.towns(town, shapely.Polygon())
    ancient = [b for b in houses if b.kind != "ruin" and b.start < 0]
    walls = [b for b in houses if b.start == 1926]
    heaps = [b for b in houses if b.kind == "ruin"]
    assert len(ancient) > 300 and len(walls) > 200 and heaps
    # Nothing stands above the ground between the last heap and the excavators.
    assert max(b.end for b in heaps) < -1400
    assert not [b for b in houses if -1400 < b.start < 1926]
    assert all(b.end == place.NOW and b.shape.interiors and b.height < 3.5 for b in walls)
    x, y = np.array([b.shape.centroid.coords[0] for b in walls]).T
    assert x.max() < 135 and y.max() < 135


def test_houses_lie_along_the_compass_and_do_not_overlap(town):
    houses = [b for b in fabric.towns(town, shapely.Polygon()) if b.kind != "ruin" and b.start <= -2250 < b.end]
    for b in houses:
        edges = np.abs(np.diff(np.array(b.shape.exterior.coords), axis=0))
        assert (edges.min(axis=1) < 0.01).all()
    whole = shapely.union_all([b.shape for b in houses])
    assert whole.area == pytest.approx(sum(b.shape.area for b in houses), rel=1e-6)
    # Lanes and courts stay open.
    assert 0.5 < whole.area / 240**2 < 0.9


def test_houses_are_built_anew_after_each_flood():
    lives = [fabric.lives(-2499, -1800, np.random.default_rng(i)) for i in range(60)]
    for spans in lives:
        assert spans[0][0] == -2499 and all(a[1] == b[0] for a, b in zip(spans, spans[1:], strict=False))
        for flood in fabric.FLOODS:
            assert any(flood - 25 <= end <= flood + 40 for _, end in spans)


def test_a_village_of_today_keeps_no_made_up_house_in_our_time():
    entry = {"name": "Village", "at": spot(0, 0), "radius": 90, "levels": [[1700, 0], [1720, 0.3], [1965, 0.5], [2025, 0]]}
    houses = fabric.villages({"villages": [entry]}, shapely.Polygon())
    assert len(houses) > 20 and {b.kind for b in houses} == {"mudbrick"}
    assert all(1690 <= b.start < b.end <= 2026 for b in houses)


def test_the_mounds_keep_the_height_that_satellites_measured():
    def grids(high: float) -> ground.Ground:
        out = []
        for half, cells in ((place.HALF, 1300), (place.INNER, 1024)):
            x, y = ground.centres(half, cells)
            out.append(np.where(np.hypot(x, y) < 300, 47 + high, 47.0))
        return ground.Ground(*out)

    made = river.relief(grids(9), grids(5), shapely.Point(0, 0).buffer(600))
    assert made.at(np.array([0.0]), np.array([0.0]))[0] == pytest.approx(56, abs=0.2)
    assert made.at(np.array([2500.0]), np.array([0.0]))[0] == pytest.approx(47, abs=0.1)


def test_canals_drawn_as_lines_are_water_as_wide_as_they_are():
    lon, lat = place.to_globe(np.array([0.0, 3000.0]), np.array([0.0, 0.0]))
    line = shapely.LineString(np.column_stack([lon, lat]))
    canals = [Feature("w1", {"waterway": "canal", "name:en": "Rice Canal"}, line), Feature("w2", {"waterway": "canal"}, shapely.affinity.translate(line, 0, 0.02))]
    rivers, whole = river.today(canals, [shapely.box(0, 3000, 200, 3200), shapely.box(0, 4000, 10, 4010)], {"Rice Canal": 60.0})
    assert rivers.is_empty
    assert whole.contains(shapely.Point(1500, 25)) and not whole.contains(shapely.Point(1500, 35))
    assert whole.contains(shapely.Point(100, 3100)) and not whole.intersects(shapely.box(0, 4000, 10, 4010))


def test_the_walls_that_programs_took_for_houses_are_left_out(monkeypatch):
    rows = [Outline("a", {"building": "yes"}, shapely.box(0, 0, 10, 10), shapely.Point(5, 5)),
            Outline("b", {"building": "yes", "name": "Museum"}, shapely.box(20, 0, 30, 10), shapely.Point(25, 5)),
            Outline("c", {"building": "yes"}, shapely.box(900, 0, 910, 10), shapely.Point(905, 5))]
    monkeypatch.setattr(modern.baghdad, "outlines", lambda *_: rows)
    assert [r.name for r in modern.outlines(None, [], set(), shapely.box(-100, -100, 100, 100))] == ["b", "c"]


def test_roads_are_cart_tracks_before_they_are_tarred():
    road = {"from": 1970, "to": place.NOW, "width": 8, "surface": "asphalt", "points": [[0, 0], [10, 0]]}
    rail = {**road, "from": 1890, "surface": "rail"}
    track, tar, line = paths([road, rail])
    assert (track["surface"], track["to"], track["width"]) == ("earth", 1970, 4) and tar["from"] == 1970 and line == rail


def test_the_woods_follow_the_river_and_keep_out_of_the_city():
    course = {"name": "River", "from": -2800, "to": -1900, "width": 100, "woods": True, "line": [spot(3000, -9000), spot(3000, 9000)]}
    geography = {"waters": {"wet": [course]}, "groves": [], "villages": []}

    class Waters:
        ages = [(-1900, place.line(course["line"]).buffer(50))]
        today = shapely.Polygon()

    town = shapely.box(-600, -900, 400, 100)
    planted = trees.plant([], geography, Waters(), [], [], town)
    assert len(planted) > 3000 and not shapely.contains_xy(town, planted[:, 0], planted[:, 1]).any()
    early = planted[(planted[:, 5] < -1500) & (planted[:, 4] <= -2100) & (planted[:, 5] > -2100)]
    # Those of the river's age stand near it, and none in its water.
    away = np.abs(early[:, 0] - 3000)
    assert len(early) > 2000 and np.median(away) < 1200 and away.min() > 50


def test_every_building_of_the_city_is_gone_before_the_stupa_and_open_after_its_digging():
    for entry in place.content("landmarks"):
        if entry["shape"]["kind"] != "harappan" or place.year(entry["phases"][0][0]) > 0:
            continue
        looks = {look: (place.year(a), place.year(b)) for a, b, look in entry["phases"]}
        assert -2500 < looks["whole"][0] < looks["whole"][1] <= -1849, entry["id"]
        assert looks["ruin"][1] < -1600, entry["id"]
        assert "floor" not in looks or 1922 <= looks["floor"][0] <= 1950, entry["id"]


def test_the_new_shapes_take_their_own_ground():
    assert landmarks.footprint({"kind": "khuhi", "diameter": 2, "height": 3}, "whole", 0, 0, 0, None).area == pytest.approx(np.pi, rel=0.05)
    assert landmarks.footprint({"kind": "harappan", "width": 30, "depth": 10, "height": 6}, "whole", 0, 0, 90, None).bounds == pytest.approx((-5, -15, 5, 15), abs=0.01)


def test_no_quarter_takes_the_ground_of_another():
    """What two areas hold belongs to the first, whose houses may be long gone."""
    areas = [(t["name"], place.area(t["area"])) for t in place.content("geography")["towns"]]
    for i, (name, area) in enumerate(areas):
        for other, shape in areas[i + 1:]:
            assert area.intersection(shape).area < 0.12 * min(area.area, shape.area), f"{name} and {other}"
