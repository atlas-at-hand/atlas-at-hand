"""Hanoi: the dikes, the river before them, the lakes that came and went, and the tube houses of the old quarter."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.quarters import Quarter
from atlas.derivations.hanoi import fabric, river


@pytest.fixture(autouse=True)
def hanoi():
    with place.visit(place.HANOI):
        yield


def test_each_dike_is_a_bank_in_each_phase_of_its_raising():
    geography = {
        "dikes": [{"name": "Right", "from": 1108, "pieces": [[[21.00, 105.85], [21.03, 105.86]], [[21.06, 105.86]]]},
                  {"name": "Left", "from": 1248, "pieces": [[[21.00, 105.88], [21.06, 105.89]]]}],
        "dike_phases": [[1108, 1803, 3.5, 18], [1803, 1971, 5, 24], [1971, "now", 7, 32]],
    }
    walls = river.dikes(geography)
    assert [(w["name"], w["from"], w["to"]) for w in walls] == [
        ("Right", 1108, 1803), ("Right", 1803, 1971), ("Right", 1971, place.NOW),
        ("Left", 1248, 1803), ("Left", 1803, 1971), ("Left", 1971, place.NOW),
    ]
    assert all(w["surface"] == "bank" for w in walls) and walls[2]["height"] == 7
    # The pieces join into one line, in their order.
    assert len(walls[0]["lines"][0].coords) == 3


def spot(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def test_the_river_ran_closer_to_the_dike_before():
    # A river 400 m wide, and a dike 1 km west of it.
    water = shapely.box(1000, -6000, 1400, 6000)
    geography = {
        "dikes": [{"name": "Right", "from": 1108, "pieces": [[spot(0, -6000), spot(0, 6000)]]}],
        "river": {"between": [20.99, 21.08], "ages": [{"until": 1500, "from_dike": 100}, {"until": 1888, "from_dike": 600}]},
    }
    (first, early), (second, later) = river.banks(geography, water)
    assert (first, second) == (1500, 1888)
    assert early.contains(shapely.Point(300, 0)) and not later.contains(shapely.Point(300, 0))
    assert later.contains(shapely.Point(800, 0)) and not early.contains(shapely.Point(50, 0))
    # Beyond the reach written for it, the river is today's.
    assert not early.contains(shapely.Point(300, 9000))


def test_lakes_come_and_go():
    geography = {"waters": {"made": [], "made_in": [], "gone": [
        {"name": "Pond", "from": -299, "to": 1890, "area": [[21.030, 105.840], [21.030, 105.842], [21.028, 105.842], [21.028, 105.840]]},
        {"name": "Stream", "from": -299, "to": 1889, "width": 20, "line": [[21.03, 105.84], [21.03, 105.85]]},
    ]}, "walls": []}
    pond, stream = river.lakes([], geography)
    assert (pond.start, pond.end) == (-299, 1890) and pond.shape.area > 20_000
    assert stream.shape.contains(shapely.Point(place.spot([21.03, 105.845])))
    whole = shapely.box(-5000, -5000, 5000, 5000)
    waters = river.waters(shapely.Polygon(), whole, [], [pond, stream])
    at = pond.shape.representative_point()
    assert waters.before(1800).contains(at) and not waters.before(1900).contains(at)


def test_tube_houses_line_the_streets_on_narrow_lots():
    street = shapely.LineString([(-200, 0), (200, 0)])
    area = shapely.box(-200, -40, 200, 40)
    quarter = Quarter("Old quarter", area, np.array([1010, 1500, 1800]), np.array([0.2, 0.8, 0.9]), 120)
    houses = fabric._tubes(quarter, [street], shapely.Polygon(), np.random.default_rng(1), 5)
    assert houses
    fronts = [b for b in houses if b.shape.distance(street) < 5 and b.start < 1700]
    assert len(fronts) > 40
    # Each lot is a few metres along the street and deeper than wide.
    widths = [b.shape.bounds[2] - b.shape.bounds[0] for b in fronts]
    assert 2.5 < float(np.median(widths)) < 7
    assert all(b.kind == "courtyard" for b in fronts) and all(b.start >= 1010 for b in houses)
    # None stands in the street.
    assert not any(b.shape.intersects(street.buffer(2.5)) for b in houses)


def test_a_lake_drawn_as_a_square_gets_a_natural_shore():
    square = shapely.box(0, 0, 400, 400)
    lake = river.natural(square, "Pond")
    # About as large, but with no corner and no straight side left.
    assert 0.85 < lake.area / square.area < 1.05
    assert not lake.buffer(5).contains(shapely.Point(0, 0))
    side = np.array([lake.exterior.distance(shapely.Point(200 + d, 0)) for d in range(-150, 151, 50)])
    assert side.std() > 3
    assert river.natural(square, "Pond").equals(lake)


def test_a_moat_lies_outside_its_wall():
    ring = [spot(x, y) for x, y in ((-200, -200), (200, -200), (200, 200), (-200, 200), (-200, -200))]
    water = river.moat({"points": ring, "width": 20, "moat": 12})
    # Outside the bank's foot, 11 to 23 metres from the wall's line, and nowhere inside.
    assert water.contains(shapely.Point(217, 0)) and water.contains(shapely.Point(0, -217))
    assert not water.intersects(shapely.box(-205, -205, 205, 205).buffer(-1))


def test_each_moat_comes_and_goes_at_an_age_of_the_water():
    walls = [w for w in place.content("geography")["walls"] if "moat" in w]
    assert walls
    for wall in walls:
        assert wall["from"] - 1 in river.AGES, wall["name"]
        assert wall["to"] == "now" or wall["to"] - 1 in river.AGES, wall["name"]
