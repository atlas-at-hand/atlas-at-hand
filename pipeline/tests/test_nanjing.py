"""What Nanjing has that no other city has: the Ming walls split into what stands and what is gone, and a river whose
islands are areas of land."""

import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.nanjing import ming_walls, waters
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
