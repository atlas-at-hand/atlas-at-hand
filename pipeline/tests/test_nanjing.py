"""What Nanjing has that no other city has: the Ming walls split into what stands and what is gone, the ground inside
them, the order in which lots fill, and a river whose islands are areas of land."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.quarters import Quarter
from atlas.derivations.nanjing import fabric, inside, ming_walls, waters
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.NANJING):
        yield


def _line(*points: tuple[float, float]) -> shapely.LineString:
    """A line of latitudes and longitudes, as OpenStreetMap's features hold it in longitude and latitude."""
    return shapely.LineString([(lon, lat) for lat, lon in points])


def test_the_ming_walls_stand_where_the_map_has_them_and_the_rest_of_the_ring_is_gone_after_its_year():
    west, east = (32.03, 118.78), (32.03, 118.80)
    middle = (32.03, 118.79)
    features = [
        Feature("w1", {"historic": "citywalls"}, _line(west, east)),
        Feature("w2", {"barrier": "city_wall", "historic": "citywalls"}, _line(west, middle)),
        # A copy across the river is no Ming wall.
        Feature("w161968059", {"barrier": "city_wall"}, _line((32.03, 118.70), (32.03, 118.71))),
    ]
    geography = {"walls": [{"name": "Ming city walls", "ming": True, "from": 1386, "gone": 1956, "width": 14, "height": 18},
                           {"name": "Other", "from": 920, "to": 1386, "width": 12, "height": 9, "points": [list(west), list(east)]}]}
    ming_walls(geography, features)
    standing, gone, other = geography["walls"]
    assert standing["to"] == "now" and gone["to"] == 1956 and "gone" not in standing and "ming" not in gone
    assert other["name"] == "Other"
    (wall,) = standing["lines"]
    assert wall.length == pytest.approx(place.plane(_line(west, middle)).length, rel=0.01)
    # What is gone starts a little past the standing wall's end and runs to the ring's.
    length = sum(line.length for line in gone["lines"])
    assert length == pytest.approx(place.plane(_line(middle, east)).length - 75, rel=0.02)


def test_land_in_the_river_of_an_age_is_dry_in_that_age_only():
    river = [[32.00, 118.70], [32.00, 118.74], [32.04, 118.74], [32.04, 118.70]]
    island = [[32.01, 118.71], [32.01, 118.73], [32.03, 118.73], [32.03, 118.71]]
    geography = {"waters": {"others": "4000 BCE", "entries": [
        {"name": "River", "from": "4000 BCE", "to": 1400, "area": river},
        {"name": "Island", "land": True, "from": 900, "to": 1400, "area": island},
    ]}}
    water = waters.waters([], geography, [shapely.Polygon()])
    ages = dict(water.ages)
    middle = shapely.Point(place.spot([32.02, 118.72]))
    assert ages[899].contains(middle)
    assert not ages[919].contains(middle) and ages[919].contains(shapely.Point(place.spot([32.005, 118.72])))
    assert ages[1399].contains(shapely.Point(place.spot([32.035, 118.735]))) and ages[1799].is_empty


def test_the_ground_inside_the_ming_walls_reaches_the_walls_across_the_gaps_of_the_map():
    corners = [(32.02, 118.76), (32.02, 118.80), (32.06, 118.80), (32.06, 118.76)]
    # The ring as four walls with a gap of about 100 metres at each corner.
    features = [Feature(f"w{i}", {"historic": "citywalls"}, _line(*shapely.LineString([a, b]).interpolate(0.03, normalized=True).coords,
                                                                    *shapely.LineString([a, b]).interpolate(0.97, normalized=True).coords))
                for i, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1], strict=True))]
    ground = inside(features)
    square = shapely.box(*place.plane(_line(corners[0], corners[2])).bounds)
    assert ground.area == pytest.approx(square.buffer(-7, join_style="mitre").area, rel=0.03)
    assert ground.contains(shapely.Point(place.spot([32.0205, 118.7605])))


def test_lots_along_a_street_and_far_from_the_edge_of_the_town_fill_first():
    town = shapely.box(-1000, -1000, 1000, 1000)
    street = shapely.LineString([(0, -1000), (0, 1000)])
    order = fabric.Order([{"name": "Town"}], [street], town, None, seed=1)
    lots = [shapely.box(x, y, x + 20, y + 20) for x in range(-980, 980, 40) for y in range(-980, 980, 40)]
    ranks = order(Quarter("Town", town, np.array([0, 1]), np.array([0.0, 1.0]), 400), lots, np.random.default_rng(1))
    x, y = shapely.get_coordinates(shapely.centroid(lots)).T
    near, far = np.abs(x) < 100, (np.abs(x) > 400) & (np.abs(x) < 700) & (np.abs(y) < 700)
    edge = (np.abs(x) > 400) & (np.maximum(np.abs(x), np.abs(y)) > 900)
    assert ranks[near].mean() < ranks[far].mean() < ranks[edge].mean()
    assert sorted(ranks) == pytest.approx((np.arange(len(lots)) + 0.5) / len(lots))
