"""What Troy has that other cities do not: a bay that the rivers filled, a mound whose towns burned one after another, and lots
that follow other streets after the Greeks came."""

import numpy as np
import pytest
import shapely

from atlas.derivations import troy
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.troy import fabric, water
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.TROY):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def ring(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return [spot(x0, y0), spot(x1, y0), spot(x1, y1), spot(x0, y1)]


def _ground(height) -> ground.Ground:
    def grid(half: float, cells: int) -> np.ndarray:
        x, y = ground.centres(half, cells)
        return height(x, y).astype(float)
    return ground.Ground(grid(place.HALF, 520), grid(place.INNER, 512))


def test_the_bay_shrinks_to_the_north_and_leaves_the_hills_dry():
    # A plain at 2 metres with a hill in it.
    heights = _ground(lambda x, y: np.where(np.hypot(x + 2000, y - 4000) < 600, 30.0, 2.0))
    front = lambda y: [spot(-6500, y), spot(0, y)]  # noqa: E731
    geography = {
        "ridge": ring(-12000, -5000, -6000, 6000), "tongue": ring(-4000, 6500, -3700, 6800), "besik": {"until": "1000 BCE", "below": 4, "area": ring(-9000, -8000, -8000, -7000)}, "rivers_from": {},
        "bay": [{"until": "2000 BCE", "below": 7, "front": front(-1000)}, {"until": 300, "below": 5, "front": front(2500)}],
    }
    sea = shapely.box(-13000, 8000, 13000, 13000)
    waters = water.ages(geography, sea, shapely.Polygon(), {}, heights)
    assert waters.years == [-1999, -999, 300]
    early, late = waters.before(-2500), waters.before(100)
    old_shore, hill, inlet = shapely.Point(-2000, 1000), shapely.Point(-2000, 4000), shapely.Point(-8500, -7500)
    assert early.contains(old_shore) and not late.contains(old_shore) and not waters.today.contains(old_shore)
    assert not early.contains(hill) and late.contains(shapely.Point(-2000, 6000))
    assert waters.before(-1500).contains(inlet) and not late.contains(inlet)


def test_the_old_bay_loses_its_dykes_and_nothing_else_changes():
    heights = _ground(lambda x, y: 4 + 3.0 * (np.abs(x) < 30) + 20.0 * (np.abs(x - 6000) < 60))
    flat = water.levelled(heights, shapely.box(-1500, -1500, 1500, 1500))
    assert heights.at(0, 0)[0] > 6 and flat.at(0, 0)[0] < 5.5
    assert flat.at(6000, 0)[0] == heights.at(6000, 0)[0]


def test_a_stream_that_the_map_does_not_have_is_an_error():
    stream = Feature("w1", {"waterway": "stream"}, shapely.LineString([(26.2, 39.95), (26.21, 39.95)]))
    assert water.beds([stream], {"w1": 20})["w1"].area > 10_000
    with pytest.raises(ValueError, match="w2"):
        water.beds([stream], {"w1": 20, "w2": 10})


def test_a_town_is_split_where_its_streets_change():
    early, late = fabric.split([{"name": "Town", "levels": [["1200 BCE", 0.8], ["600 BCE", 0.4], [100, 0.9]]}])
    (before,), (after,) = early, late
    assert before["levels"][-1] == after["levels"][0] and before["levels"][-1][0] == fabric.SPLIT
    assert 0.4 < before["levels"][-1][1] < 0.8 and after["levels"][-1] == [100, 0.9]
    # A town of one age alone keeps its ground in the other, empty.
    (gone,) = fabric.split([{"name": "Village", "levels": [[1700, 0], [1800, 1]]}])[0]
    assert [share for _, share in gone["levels"]] == [0, 0]


def test_a_burned_town_leaves_heaps_until_the_next_one_and_footings_where_it_was_dug():
    geography = {
        "towns": [{"name": "Citadel", "style": "city", "exact": True, "lot": 150, "area": ring(-80, -80, 80, 80),
                   "levels": [["1400 BCE", 0], ["1390 BCE", 0.9], ["1182 BCE", 0.9], ["1178 BCE", 0]]}],
        "excavated": [{"area": ring(-80, -80, 0, 80), "from": 1893}], "streets": [], "ditches": [],
    }
    houses = fabric.towns(geography, _ground(lambda x, _: x * 0 + 30))
    heaps = [h for h in houses if h.kind == "ruin"]
    footings = [h for h in houses if h.kind == "inca"]
    lived = [h for h in houses if h.kind not in ("ruin", "inca")]
    assert lived and heaps and footings
    assert max(h.end for h in lived) <= -1179 + 62
    assert all(h.start < h.end <= -1179 + 62 + fabric.HEAPS[1] for h in heaps)
    assert all(h.start == 1893 and h.end == place.NOW and h.shape.centroid.x < 1 for h in footings)


def test_the_landmarks_that_troy_brought_take_their_land():
    hall = {"kind": "megaron", "width": 14, "depth": 30, "height": 8, "porch": 9}
    assert landmarks.footprint(hall, "whole", 0, 0, 0, None).area == pytest.approx(14 * 30)
    assert "megaron" in landmarks.LEVEL and {"megaron", "ramp", "trench", "horse"} <= landmarks.KINDS


def test_the_city_s_names_and_its_oldest_cover_reach_its_first_years():
    assert [n["until"] for n in troy.NAMES] == sorted(n["until"] for n in troy.NAMES)
    first, step = troy.OLD_YEARS
    assert first < -2999 and first + 254 * step >= troy.LATER
