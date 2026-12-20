"""Marrakesh: the rivers and the basins with their years, the outlines and walls taken from the map, the city's ochre and the palm grove."""

import numpy as np
import pytest
import shapely

from atlas.derivations import marrakesh
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting
from atlas.derivations.marrakesh import fabric, trees, water
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def here():
    with place.visit(place.MARRAKESH):
        yield


def globe(shape):
    return shapely.transform(shape, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))


def latlon(x: float, y: float) -> list[float]:
    return [float(v) for v in place.to_globe(x, y)][::-1]


RIVER = {"rivers": [{"names": ["Tensift"], "width": 30}], "ponds_from": 1975,
         "basins": [{"name": "Basin", "osm": "w2", "from": 1157, "to": "now"}, {"name": "Lost basin", "osm": "w3", "from": 1580, "to": 1700}]}
def features() -> list[Feature]:
    """A river with a name, a stream without one, and two basins."""
    return [Feature("w1", {"waterway": "river", "name": "Tensift"}, globe(shapely.LineString([(-1000, 3000), (1000, 3000)]))),
            Feature("w4", {"waterway": "stream"}, globe(shapely.LineString([(-1000, 2000), (1000, 2000)]))),
            Feature("w2", {"natural": "water"}, globe(shapely.box(0, 0, 200, 160))),
            Feature("w3", {"natural": "water"}, globe(shapely.box(1000, 0, 1100, 100)))]


def test_named_rivers_are_strips_and_basins_hold_water_in_their_years():
    pond = shapely.box(-2000, -2000, -1900, -1900)
    running, pools, whole = water.today(features(), [pond], RIVER)
    assert running.contains(shapely.Point(0, 3014)) and not running.contains(shapely.Point(0, 3017))
    # Streams without a name are too narrow to read as water.
    assert not whole.contains(shapely.Point(0, 2000))
    assert whole.contains(shapely.Point(100, 80)) and not whole.contains(shapely.Point(1050, 50))
    waters = water.waters(RIVER, running, pools, whole)
    assert not waters.before(1100).contains(shapely.Point(100, 80)) and waters.before(1200).contains(shapely.Point(100, 80))
    assert waters.before(1600).contains(shapely.Point(1050, 50)) and not waters.before(1800).contains(shapely.Point(1050, 50))
    # Today's ponds came late.
    assert not waters.before(1900).contains(shapely.Point(-1950, -1950)) and whole.contains(shapely.Point(-1950, -1950))


def test_entries_naming_a_feature_take_its_outline_and_a_ring_becomes_a_wall():
    geography = {"towns": [{"name": "Basin town", "osm": "w2"}, {"name": "Drawn", "area": [latlon(0, 0), latlon(10, 0), latlon(0, 10)]}],
                 "squares": [], "gardens": [{"name": "Garden", "osm": "w3"}], "walls": [{"name": "Garden wall", "ring": "w3"}]}
    found = marrakesh.outlined(geography, features())
    assert place.area(found["towns"][0]["area"]).area == pytest.approx(200 * 160, rel=0.02)
    assert found["towns"][1] == geography["towns"][1]
    assert "osm" not in found["gardens"][0] and "ring" not in found["walls"][0]
    assert found["walls"][0]["lines"][0].length == pytest.approx(400, rel=0.02)
    with pytest.raises(KeyError):
        water.outline(features(), "w9")


def test_houses_take_the_ochre_of_marrakesh_but_graves_keep_their_whitewash():
    square = shapely.box(0, 0, 10, 10)
    houses = [Building(square, "adobe", 7, 1500, 1900), Building(square, "mudbrick", 7, 1500, 1900),
              Building(square, "adobe", 0.8, 1500, place.NOW, paved=False), Building(square, "church", 12, 1930, place.NOW)]
    kinds = [b.kind for b in fabric.ochre(houses)]
    assert kinds == ["marrakshi", "marrakshi", "adobe", "church"]


def test_the_palm_grove_ends_where_todays_houses_come():
    planting = Planting(shapely.Polygon(), [], seed=1)
    standing = [Building(shapely.box(x, 0, x + 10, 10), "marrakshi", 7, 1990, place.NOW) for x in range(0, 400, 20)]
    trees.grove(planting, shapely.box(-1500, -1500, 1500, 1500), trees._near(standing))
    rows = planting.all()
    assert len(rows) > 1000
    by_houses = (np.abs(rows[:, 1] - 5) < 15) & (rows[:, 0] > 0) & (rows[:, 0] < 400)
    assert (rows[by_houses, 5] <= 1990).all() and (rows[~by_houses, 5] == place.NOW).any()
    assert (rows[:, 4] >= trees.PLANTED).all()


def test_the_names_on_the_map_are_of_kinds_the_map_knows():
    kinds = {q["kind"] for q in place.content("geography")["quarters"]}
    assert kinds <= {"hill", "quarter", "water"}
