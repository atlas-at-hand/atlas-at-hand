"""Mandalay: cities that were built in a year, groves that last, the houses of teak and bamboo, and the shapes of the royal cities."""

import numpy as np
import pytest
import shapely

from atlas.derivations import mandalay
from atlas.derivations.city import landmarks, place, quarters
from atlas.derivations.hanoi import trees
from atlas.derivations.mandalay import houses, water
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.MANDALAY):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def square(x: float, y: float, side: float) -> list[list[float]]:
    return [spot(x, y), spot(x + side, y), spot(x + side, y + side), spot(x, y + side)]


def test_a_town_without_slack_is_built_in_the_year_its_levels_say():
    town = {"name": "Town", "area": square(0, 0, 500), "levels": [[1858, 0], [1859, 1], [1886, 1], [1887, 0]]}
    (sudden,), (slow,) = quarters.quarters([{**town, "slack": 1}]), quarters.quarters([town])
    spans = {start for i in range(50) for start, _ in sudden.spans(0.5, np.random.default_rng(i))}
    assert spans == {1859}
    assert len({start for i in range(50) for start, _ in slow.spans(0.5, np.random.default_rng(i))}) > 3


def test_a_grove_that_is_still_there_is_not_planted_for_ever():
    grove = {"area": square(0, 0, 1000), "spread": 1000, "from": 1860, "to": "now"}
    geography = {"groves": [grove], "gardens": [], "walls": []}
    planted = trees.plant([], [], geography, shapely.Polygon(), [], [])
    # About a thousand spots, each planted in 1860 and 1940.
    assert 1200 < len(planted) <= 2000
    ended = trees.plant([], [], {**geography, "groves": [{**grove, "to": 1985}]}, shapely.Polygon(), [], [])
    assert len(ended) == len(planted)


def test_houses_are_of_bamboo_until_the_british_come():
    rng = np.random.default_rng(1)
    lot = shapely.box(0, 0, 25, 25)
    early = [houses.house("bamboo", lot, 1800, 1850, rng).kind for _ in range(300)]
    late = [houses.house("bamboo", lot, 1910, 1960, rng).kind for _ in range(300)]
    assert "plastered" not in early and 0.2 < late.count("plastered") / 300 < 0.4
    assert early.count("kayabuki") > 270
    with pytest.raises(ValueError, match="no house of style"):
        houses.house("palace", lot, 1800, 1850, rng)


def test_a_river_is_flowing_water_and_a_tank_is_too_small():
    lon, lat = place.to_globe(*np.array(shapely.box(0, 0, 400, 300).exterior.coords).T)
    river = Feature("w1", {"natural": "water", "water": "river"}, shapely.Polygon(np.column_stack([lon, lat])))
    lake, tank = shapely.box(1000, 0, 1200, 200), shapely.box(2000, 0, 2020, 20)
    rivers, whole = water.today([river], [lake, tank])
    assert rivers.contains(shapely.Point(200, 150)) and not rivers.intersects(lake)
    assert whole.contains(shapely.Point(1100, 100)) and not whole.intersects(tank)


def test_a_town_inside_a_wall_takes_its_ground_and_every_town_moves_fast():
    geography = mandalay.content()
    walls = {w["name"]: w["points"] for w in geography["walls"]}
    inside = [t for t in geography["towns"] if "inside" in t]
    assert inside and all(t["area"] == walls[t["inside"]] for t in inside)
    assert all(t["slack"] == 1 for t in geography["towns"])


def test_no_house_is_cleared_for_the_pavilions_and_only_a_strip_for_the_bridge():
    towers = [[-1000, 0, 8, 20], [0, 0, 10, 28], [1000, 0, 8, 20]]
    assert landmarks.footprint({"kind": "turrets", "towers": towers, "foot": 7}, "whole", 0, 0, 0, None).area < 20
    path = [[0, 0], [600, 0], [600, 600]]
    bridge = landmarks.footprint({"kind": "teak", "path": path, "width": 2.4, "height": 5.5}, "whole", 0, 0, 0, None)
    assert bridge.area < 1200 * 10


def test_the_royal_city_has_twelve_gates_and_forty_eight_pavilions():
    walls = [e for e in place.content("landmarks") if e["id"].startswith("walls-")]
    assert len(walls) == 4
    assert all(len(e["shape"]["towers"]) >= 12 for e in walls)


def test_streets_are_of_earth_until_they_are_tarred():
    road = {"points": [[0, 0], [10, 0]], "width": 13, "surface": "asphalt", "from": mandalay.STREETS, "to": 2026}
    rail = {**road, "surface": "rail", "from": 1889}
    earth, tar, same = mandalay.paths([road, rail])
    assert (earth["from"], earth["to"], earth["surface"]) == (1859, mandalay.PAVED, "earth")
    assert (tar["from"], tar["surface"]) == (mandalay.PAVED, "asphalt") and same is rail
    # A road outside the city has a path before it, but one through a quarter of today does not.
    path, later = mandalay.paths([{**road, "from": 1960}])
    assert (path["from"], path["to"], path["width"]) == (mandalay.PATHS_FROM, 1960, 4) and later["from"] == 1960
    assert len(mandalay.paths([{**road, "from": 1995}])) == 1
