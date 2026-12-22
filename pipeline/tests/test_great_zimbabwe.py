"""What Great Zimbabwe has that other cities do not: dry-stone walls that fall and leave their foot, round houses in groups, a
city whose size was argued over, clay pits full of water, and a lake that is only as old as its dam."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.great_zimbabwe import fabric, modern, stones, water, ways
from atlas.derivations.city.today import Outline
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.GREAT_ZIMBABWE):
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


FLAT = _ground(lambda x, _: x * 0 + 1100.0)


def test_south_of_the_equator_north_is_still_up():
    x, y = place.spot([-20.24, 30.93])
    assert x == pytest.approx(0, abs=1) and 1000 < y < 1200


def test_a_wall_falls_when_its_people_leave_but_the_great_enclosure_stands():
    geography = {"stones": [{"group": "hill", "name": "Hill", "from": 1100, "height": 4, "ruin": 1, "left": 1650}, {"group": "great", "name": "Great", "from": 1330}]}
    traced = {"hill": [{"width": 1.2, "points": [spot(0, 0), spot(30, 0)]}, {"width": 1, "height": 6, "points": [spot(0, 9), spot(30, 9)]}],
              "great": [[[*spot(0, 50), 2, 5], [*spot(20, 50), 5, 11], [*spot(30, 60), 5, 10]]]}
    walls = stones.lines(geography, traced, FLAT)
    whole, rest, high, _, *great = walls
    assert (whole["from"], whole["to"], rest["from"], rest["to"]) == (1100, 1650, 1650, place.NOW)
    assert whole["height"] > 3.7 and rest["height"] < 1.4 and high["height"] > 5.6
    assert len(great) == 2 and {w["to"] for w in great} == {place.NOW} and great[0]["points"][-1][3] == pytest.approx(1111, abs=0.2)
    (_, start, end), *_ = stones.strips(walls)
    assert (start, end) == (1100, 1650)


def test_the_houses_are_round_and_stand_in_groups_as_many_as_the_share_says():
    geography = {"towns": [{"name": "City", "area": ring(-200, -200, 200, 200), "levels": [[1200, 0], [1300, 0.25], [1450, 0.25], [1500, 0]]}]}
    houses = [b for b in fabric.towns(geography, shapely.Polygon(), FLAT) if b.start <= 1400 < b.end]
    lots = 160_000 / fabric.LOT
    assert 0.13 * lots < len(houses) < 0.3 * lots
    assert all(b.kind == "hut" and b.shape.area < 32 for b in houses)
    at = np.array([b.shape.centroid.coords[0] for b in houses])
    nearest = np.sort(np.hypot(*(at[:, None] - at[None]).T), axis=0)[1]
    # By chance alone the nearest house would be half of one over the root of their density away.
    assert np.median(nearest) < 0.8 * 0.5 / np.sqrt(len(houses) / 160_000) + 6


def test_no_house_stands_on_a_cliff():
    cliff = _ground(lambda x, _: 1100 + np.clip(x, 0, 60) * 1.5)
    geography = {"towns": [{"name": "City", "area": ring(-100, -100, 160, 100), "levels": [[1200, 0], [1210, 1], [1500, 1]]}]}
    x = np.array([b.shape.centroid.x for b in fabric.towns(geography, shapely.Polygon(), cliff)])
    assert (x < 0).any() and not ((x > 18) & (x < 42)).any()


def test_a_homestead_is_a_ring_of_huts_with_a_pen_and_a_path():
    geography = {"villages": [{"name": "V", "at": spot(3000, -3000), "from": 1850, "to": 1940, "huts": 5}], "homesteads": [{"count": 6, "from": [1100, 1150], "to": [1300, 1350]}]}
    lake = shapely.box(-13000, 0, 13000, 13000)
    houses, pens, places = fabric.homesteads(geography, lake, shapely.Point(0, 0).buffer(500), FLAT)
    assert len(pens) == len(places) == 7
    assert sum(b.start <= 1900 < b.end for b in houses) == 5
    assert not any(lake.contains(b.shape.centroid) for b in houses)
    paths = ways.footpaths(places, [(0.0, -1000.0)], shapely.Polygon())
    for p in places:
        ends = [w for w in paths if np.allclose(w["points"][0], p["at"], atol=0.1)]
        assert min(w["from"] for w in ends) == p["from"] and max(w["to"] for w in ends) >= p["to"] - 20


def test_the_pits_fill_and_silt_up_and_the_lake_is_as_old_as_its_dam():
    lake = shapely.box(4000, 2000, 9000, 7000)
    geography = {"dam": {"year": 1960}, "rivers": [{"name": "Mutirikwe", "width": 30, "points": [spot(6000, 9000), spot(6500, 0)]}], "pits": {"years": [1050, 1650], "areas": [ring(100, 100, 160, 160)]}}
    waters = water.ages(geography, [lake, shapely.box(-50, -50, -40, -40)])
    pit, shore, bed = shapely.Point(130, 130), shapely.Point(4500, 2500), shapely.Point(6500, 100).buffer(20)
    assert waters.years == [1050, 1650, 1960]
    assert waters.before(1400).contains(pit) and not waters.before(1000).contains(pit) and not waters.today.contains(pit)
    assert waters.today.contains(shore) and not waters.before(1900).contains(shore)
    assert all(waters.before(y).intersects(bed) for y in (1000, 1400, 1900))
    assert not waters.today.intersects(shapely.box(-60, -60, -30, -30))


def test_programs_do_not_make_houses_of_the_ruins():
    here, away = shapely.box(0, 0, 8, 8), shapely.box(900, 0, 908, 8)
    rows = [Outline("a", {"building": "yes"}, here, here.centroid), Outline("b", {"building": "yes", "name": "Museum"}, here, here.centroid), Outline("c", {"building": "yes"}, away, away.centroid)]
    assert [r.name for r in modern.kept(rows, shapely.box(-100, -100, 100, 100))] == ["b", "c"]


def test_a_later_house_had_a_hut_before_it():
    house = lambda x, start: Building(shapely.box(x, -900, x + 7, -893), "farm", 3, start, place.NOW)  # noqa: E731
    huts = fabric.before([house(i * 20.0, 2000) for i in range(200)] + [house(-500, 1920)], shapely.Point(0, 0).buffer(10))
    assert 40 < len(huts) < 120
    assert all(1890 <= h.start < h.end == 2000 and h.kind == "hut" for h in huts)


def test_roads_are_of_earth_until_they_are_sealed():
    road = Feature("w1", {"highway": "primary", "name": "Morgenster Road"}, shapely.LineString([spot(0, 0)[::-1], spot(500, 0)[::-1]]))
    geography = {"ways": {"named": {"Morgenster Road": 1895}, "kinds": {"path": 1900}, "other": 1950, "sealed": 1965}}
    first, later = ways.today([road], geography, shapely.Polygon())
    assert (first["from"], first["to"], first["surface"]) == (1895, 1965, "earth")
    assert (later["from"], later["to"], later["surface"]) == (1965, place.NOW, "asphalt")


def test_the_shapes_that_great_zimbabwe_brought_take_their_land():
    assert {"daga", "stonecone", "monoliths", "boulders"} <= landmarks.KINDS if isinstance(landmarks.KINDS, set) else set(landmarks.KINDS)
    tower = landmarks.footprint({"kind": "stonecone", "diameter": 5.5, "height": 9, "crown": 2}, "whole", 0, 0, 0, None)
    assert tower.area == pytest.approx(np.pi * 2.75**2, rel=0.05)
