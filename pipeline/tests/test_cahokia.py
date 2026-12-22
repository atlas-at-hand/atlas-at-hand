"""What Cahokia has that other cities do not: mounds that the ground model still holds, ponds read from the low ground, a
Native city laid out by rule, and quarters of St. Louis whose streets are gone."""

import numpy as np
import pytest
import shapely

from atlas.derivations import cahokia
from atlas.derivations.cahokia import fabric, relief, roads, trees, waters
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.shores import Waters
from atlas.derivations.moscow.waters import Dry
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.CAHOKIA):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def ring(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return [spot(x0, y1), spot(x1, y1), spot(x1, y0), spot(x0, y0)]


def _ground(height) -> ground.Ground:
    def grid(half: float, cells: int) -> np.ndarray:
        x, y = ground.centres(half, cells)
        return height(x, y).astype(float)
    return ground.Ground(grid(place.HALF, 1300), grid(place.INNER, 1024))


def _dry() -> Dry:
    return Dry(Waters(shapely.Polygon(), [(place.NOW, shapely.Polygon())]))


def test_a_mound_leaves_the_ground_it_stands_on_and_a_pit_fills_to_the_river():
    heights = _ground(lambda x, y: 126 + x / 1000 + 12 * (np.hypot(x - 500, y) < 60) - 126 * (np.hypot(x + 6000, y) < 100))
    flat = relief.without(heights, [shapely.Point(500, 0).buffer(90)])
    assert heights.at(500, 0)[0] > 138 and flat.at(500, 0)[0] == pytest.approx(126.5, abs=0.2)
    assert flat.at(1500, 0)[0] == heights.at(1500, 0)[0]
    assert flat.at(-6000, 0)[0] == relief.LOWEST


def test_ponds_fill_the_low_ground_of_their_area_for_their_years():
    heights = _ground(lambda x, y: 127 - 3.0 * (np.hypot(x, y) < 150) - 3.0 * (np.hypot(x - 3000, y) < 150))
    river = shapely.box(-13000, -13000, -11000, 13000)
    geography = {"fills": [{"name": "Pits", "from": 1060, "year": 1400, "below": 125.5, "area": ring(-400, -400, 400, 400)},
                           {"name": "Creek", "year": 1920, "width": 20, "line": [spot(-5000, 2000), spot(0, 2000)]}]}
    pond, other, creek, lake = shapely.Point(0, 0), shapely.Point(3000, 0), shapely.Point(-2000, 2000), shapely.box(5000, 5000, 5500, 5500)
    found = waters.waters(geography, river.union(lake), [(1962, lake)], heights)
    assert not found.before(1000).contains(pond) and found.before(1200).contains(pond) and not found.before(1500).contains(pond)
    assert not found.before(1200).contains(other)
    assert found.before(1200).contains(creek) and not found.today.contains(creek)
    assert not found.before(1950).contains(lake.centroid) and found.today.contains(lake.centroid)


def test_a_creek_bends_between_its_points_and_keeps_its_ends():
    points = np.array([[0.0, 0.0], [3000.0, 0.0]])
    bent = waters.course(points, 50)
    assert np.allclose(bent[[0, -1]], points) and 20 < np.abs(bent[:, 1]).max() <= 50


def test_woods_end_where_a_town_comes_near():
    geography = {"growth": [{"year": 1766, "areas": [ring(0, 0, 500, 500)]}], "villages": [{"at": spot(5000, 0), "radius": 300, "kind": "native", "levels": [[950, 0], [1050, 0.5]]}, {"at": spot(-5000, 0), "radius": 300, "levels": [[1801, 0], [1830, 0.1]]}]}
    stand = [0, 0, 20, 1, 1, 55, -1100, 1850]
    rows = np.array([[250, 250, *stand[2:]], [5000, 0, *stand[2:]], [-5000, 0, *stand[2:]], [250, 250, *stand[2:6], 1770, 1850]], float)
    assert trees.before_towns(rows, geography)[:, 7].tolist() == [1764, 1850, 1828]


def test_a_park_on_a_cleared_quarter_gets_its_trees_after_the_clearing():
    geography = {"lost": [{"to": 1940, "corners": ring(0, 0, 100, 100)}]}
    rows = np.array([[50, 50, 9, 0, 1890, 9999], [50, 50, 9, 0, 1770, 1820], [500, 50, 9, 0, 1890, 9999]], float)
    assert trees.after_clearing(rows, geography)[:, 4].tolist() == [1940 + trees.PLANTED, 1770, 1890]


def test_the_native_city_fills_empties_and_has_small_houses_on_its_grid():
    geography = {"streets": [], "early": [{"name": "Quarter", "lot": 400, "slack": 5, "levels": [[1049, 0], [1056, 0.5], [1100, 0.8], [1250, 0.3], [1350, 0]], "area": ring(-300, -300, 300, 300)}]}
    houses = fabric.early(geography, shapely.Polygon(), _dry())
    count = {year: sum(h.start <= year < h.end for h in houses) for year in (1040, 1110, 1250, 1370)}
    assert count[1040] == 0 and count[1110] > 2 * count[1250] > 0 and count[1370] == 0
    assert all(h.kind == "hut" and 15 < h.shape.area < 70 for h in houses)
    assert max(h.end - h.start for h in houses) <= fabric.POLES[1] + 90


def test_a_cleared_quarter_has_blocks_and_streets_until_it_was_cleared():
    entry = {"name": "Gone", "from": 1862, "to": 1960, "across": 4, "down": 2, "zone": "south", "corners": ring(-400, -100, 400, 100)}
    blocks, streets = fabric.lost_blocks([entry])
    assert len(blocks) == 8 and len(streets) == 5 + 3
    assert all(s["from"] == 1862 and s["to"] == 1960 for s in streets)
    growth = fabric.Growth([{"year": 1862, "areas": [ring(-500, -500, 500, 500)]}], np.random.default_rng(1), before=2)
    zones = {name: shapely.prepared.prep(shapely.Polygon()) for name in ("downtown", "south", "north", "eastside")}
    houses, _ = fabric.lined([], blocks, {"fires": [], "lost": [entry]}, growth, shapely.Polygon(), _dry(), zones)
    assert len(houses) > 40 and max(h.end for h in houses) <= 1960


def test_an_interstate_clears_its_ground_before_it_opens():
    line = shapely.LineString([spot(0, 0)[::-1], spot(2000, 0)[::-1]])
    ways, cleared = roads.interstates([Feature("w1", {"highway": "motorway", "ref": "I 55;I 70"}, line)])
    assert [w["from"] for w in ways] == [1962]
    (land, start, end), = cleared
    assert start == 1962 - roads.CLEARED and end == place.NOW and land.contains(shapely.Point(1000, 20))
    assert roads.year({"ref": "I 70"}, shapely.Point(-7000, -500)) == 2014
    assert roads.year({"ref": "I 255"}, shapely.Point(3000, 0)) == 1986


def test_the_landmarks_that_cahokia_brought_take_their_land():
    mound = {"kind": "earthwork", "width": 95, "depth": 90, "height": 14, "form": "platform", "hall": [18, 9, 9]}
    assert landmarks.footprint(mound, "whole", 0, 0, 0, None).area == pytest.approx(95 * 90)
    assert landmarks.top(mound) == pytest.approx(23)
    assert "earthwork" in landmarks.LEVEL
    assert {"henge", "thatched", "post", "catenary", "deckarch", "steamboat", "bottle"} <= landmarks.KINDS
    legs = landmarks.footprint({"kind": "catenary", "width": 192, "height": 192, "foot": 16.5}, "whole", 0, 0, 0, None)
    assert not legs.contains(shapely.Point(0, 0)) and legs.area < 1500


def test_the_old_cover_reaches_from_the_first_villages_to_the_french():
    first, step = cahokia.OLD_YEARS
    assert first < 600 and first + 254 * step >= cahokia.LATER
