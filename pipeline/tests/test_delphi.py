"""What Delphi has that other cities do not: terraces cut into a steep slope, walls that hold them up, a plain that was kept bare, and an old
shore."""

import numpy as np
import pytest
import shapely
from scipy.spatial import cKDTree

from atlas.derivations import delphi
from atlas.derivations.city import ground, landmarks, lots, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.delphi import fabric, modern, relief, trees
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.DELPHI):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def ring(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return [spot(x0, y0), spot(x1, y0), spot(x1, y1), spot(x0, y1)]


def _ground(height) -> ground.Ground:
    def grid(half: float, cells: int, middle=(0.0, 0.0)) -> np.ndarray:
        x, y = ground.centres(half, cells, middle)
        return height(x, y).astype(float)
    return ground.Ground(grid(place.HALF, 1300), grid(place.INNER, 1024, place.DELPHI.fine), place.DELPHI.fine)


def slope() -> ground.Ground:
    # Half a metre up for each metre north.
    return _ground(lambda x, y: 570 + (y - 2480) * 0.5)


def test_a_terrace_is_level_and_the_slope_beside_it_stays():
    heights = relief.terraced(slope(), [{"name": "Temple", "z": 576.5, "area": ring(2660, 2450, 2760, 2510)}])
    x, y = np.meshgrid(np.arange(2672, 2750, 7.0), np.arange(2462, 2500, 7.0))
    assert np.abs(heights.at(x.ravel(), y.ravel()) - 576.5).max() < 0.05
    assert heights.at(2700, 2420)[0] == pytest.approx(540, abs=0.3) and heights.at(2700, 2550)[0] == pytest.approx(605, abs=0.3)
    assert heights.fine == place.DELPHI.fine


def test_a_way_climbs_between_the_heights_of_its_points():
    way = {"name": "Way", "width": 16, "points": [[*spot(2700, 2480), 560], [*spot(2800, 2480), 570]]}
    heights = relief.terraced(slope(), [way])
    assert heights.at(2750, 2480)[0] == pytest.approx(565, abs=0.3)
    assert heights.at(2720, 2480)[0] == pytest.approx(562, abs=0.3)


def test_two_treasuries_side_by_side_each_keep_their_height():
    low, high = shapely.box(2700, 2480, 2706, 2489), shapely.box(2716, 2484, 2722, 2493)
    heights = relief.seated(slope(), [(low, 571.0), (high, 575.0)])
    for shape, z in ((low, 571.0), (high, 575.0)):
        assert np.abs(heights.at(*np.array(shape.exterior.coords).T) - z).max() < 0.8


def test_a_retaining_wall_has_an_even_top_and_a_foot_below_the_ground():
    entry = {"name": "Wall", "from": "540 BCE", "to": "now", "width": 1, "top": 576.6, "points": [spot(2660, 2449), spot(2760, 2449)]}
    heights = relief.terraced(slope(), [{"name": "Temple", "z": 576.5, "area": ring(2660, 2450, 2760, 2510)}])
    wall, = relief.retaining([entry], heights)
    x, y, low, high = np.array(wall["points"]).T
    assert (high == 576.6).all() and (low < heights.at(x, y - 5) - 1).all() and wall["from"] == -539


def test_no_tree_stands_on_the_holy_plain_while_it_is_apollos():
    heights = _ground(lambda x, y: x * 0 + 40.0)
    sacred = {"from": "590 BCE", "to": 390, "area": ring(-4000, -3000, 0, 3000)}
    waters = Waters(shapely.box(-12_900, -12_900, -12_800, -12_800), [])
    standing = [Building(shapely.box(5000, 5000, 5010, 5010), "villa", 4, 1980, place.NOW)]
    grove = Feature("w1", {"landuse": "orchard"}, shapely.Polygon([spot(x, y)[::-1] for x, y in ((-3000, 0), (-1000, 0), (-1000, 1500), (-3000, 1500))]))
    planted, stands = trees.plant([grove], [], waters, standing, standing, shapely.box(9000, 9000, 9100, 9100), sacred, heights)
    # Rows hold x, y, height, kind, from, to.
    inside = (planted[:, 0] > -3900) & (planted[:, 0] < -100) & (np.abs(planted[:, 1]) < 2900)
    during = (planted[:, 4] < 380) & (planted[:, 5] > -580)
    assert inside.sum() > 200 and not (inside & during).any() and (~inside & during).any()
    assert len(stands) and stands[:, 6].min() >= 1500 and (stands[:, 7] == place.NOW).all()


def test_the_villages_fill_slopes_and_the_towns_take_turns():
    geography = {
        "towns": [{"name": "Kastri", "style": "village", "lot": 210, "area": ring(2650, 2400, 2850, 2540), "levels": [[1400, 0], [1450, 0.6], [1891, 0.6], [1894, 0]]}],
        "excavated": [], "streets": [],
    }
    houses = fabric.towns(geography, slope())
    assert len(houses) > 20 and max(h.end for h in houses) <= 1902
    assert {h.kind for h in houses} <= {"medieval", "house", "plastered"}


def test_a_village_stands_on_the_ruins_of_an_older_town_but_not_on_its_neighbour():
    town = {"area": ring(0, 0, 100, 100), "levels": [["700 BCE", 0], [100, 0.5], [600, 0]]}
    village = {"area": ring(50, 0, 150, 100), "levels": [[1000, 0], [1500, 0.5], [1890, 0]]}
    beside = {"area": ring(100, 0, 200, 100), "levels": [[1400, 0], [1500, 0.5], [1890, 0]]}
    assert [round(a.area, -2) for a in fabric.own_ground([town, village, beside])] == [10_000, 10_000, 5_000]


def test_the_town_middles_have_flats_and_delphi_does_not():
    assert modern.nearness(shapely.Point(modern.MIDDLES[0])) == 1 and modern.nearness(shapely.Point(2090, 2160)) == 0


def test_lanes_take_their_years_from_the_houses_along_them():
    lane = Feature("w1", {"highway": "residential"}, shapely.LineString([spot(x, 0)[::-1] for x in (0, 100)]))
    big = Feature("w2", {"highway": "secondary"}, shapely.LineString([spot(x, 50)[::-1] for x in (0, 100)]))
    middles = np.array([[x, 10.0] for x in range(0, 120, 8)])
    ways = modern.lanes([lane, big], cKDTree(middles), np.full(len(middles), 1885), shapely.Polygon())
    assert [(w["from"], w["to"], w["surface"]) for w in ways] == [(1880, 1940, "earth"), (1940, place.NOW, "asphalt")]


def test_the_landmarks_that_delphi_brought_take_their_land():
    new = {"treasury", "peripteros", "votive", "exvoto", "stadion", "castalia", "grotto"}
    assert new <= landmarks.KINDS and new & landmarks.LEVEL == {"treasury", "peripteros", "stadion"}
    house = landmarks.footprint({"kind": "treasury", "width": 6, "depth": 9, "height": 5}, "whole", 0, 0, 0, None)
    assert 50 < house.area < 110


def test_the_hand_written_places_hold_together():
    geography = place.content("geography")
    years = [year for year, _ in lots.outlines(geography["later"])]
    assert years == sorted(years)
    first, step = delphi.OLD_YEARS
    assert first <= place.DELPHI.first and first + 254 * step >= delphi.LATER
    # The temple stands on its terrace, and the polygonal wall ends at the terrace's edge.
    level = {t["name"]: t for t in geography["terraces"]}
    temple = next(e for e in place.content("landmarks") if e["id"] == "temple-apollo")
    assert place.area(level["Terrace of the temple"]["area"]).contains(shapely.Point(place.spot(temple["at"])))
    # Whoever climbs the Sacred Way never goes down by more than a step.
    way = [p[2] for name in ("Lower Sacred Way", "Upper Sacred Way") for p in level[name]["points"]]
    assert all(b >= a - 0.6 for a, b in zip(way, way[1:]))
