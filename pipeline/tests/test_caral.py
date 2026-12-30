"""What Caral has that other cities do not: plazas dug into the ground, mounds taken out of the model of heights on a terrace, a valley
floor found from the river's height, and houses of cane that give way to stone."""

import numpy as np
import pytest
import shapely

from atlas.derivations import caral
from atlas.derivations.caral import fabric, mounds, water
from atlas.derivations.city import ground, landmarks, place
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def here():
    with place.visit(place.CARAL):
        yield


def feature(shape, **tags) -> Feature:
    globe = shapely.transform(shape, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))
    return Feature(tags.pop("id", "w1"), tags, globe)


def slope(at) -> ground.Ground:
    """A made-up ground whose height is a function of metres east and north."""
    x, y = ground.centres(place.HALF, 512)
    ix, iy = ground.centres(place.INNER, 512, place.CARAL.fine)
    return ground.Ground(at(x, y), at(ix, iy), place.CARAL.fine)


def test_the_mounds_are_taken_out_and_the_slope_of_the_ground_stays():
    mound = shapely.box(-60, -40, 60, 40)
    plain = slope(lambda x, y: 350 + 0.02 * x)
    hill = slope(lambda x, y: 350 + 0.02 * x + 15 * ((np.abs(x) < 60) & (np.abs(y) < 40)))
    assert hill.inner.max() - plain.inner.max() > -1 and np.abs(hill.inner - plain.inner).max() > 14
    assert np.abs(mounds.without(hill, [mound]).inner - plain.inner).max() < 0.5


def test_a_hole_is_dug_for_each_plaza_and_its_edge_lies_under_the_ring():
    shape = {"kind": "supe", "width": 60, "depth": 40, "height": 9, "plaza": [0, 60, 36, 21, 1.6, 1.4]}
    # The front faces south, so the plaza lies south of the building.
    mark = {"at": [-170.0, 300.0, 350.0], "turn": 180.0, "shape": shape, "phases": [{"from": 0, "to": 1, "look": "whole"}]}
    [(x, y, inner, outer, floor)] = mounds.plazas([mark, {**mark, "shape": {"kind": "block"}, "phases": []}])
    assert (x, y) == (pytest.approx(-170), pytest.approx(240)) and (inner, outer, floor) == (10.5, 18, pytest.approx(348.4))
    flat = slope(lambda x, y: 350 + 0 * x)
    dug = mounds.dug(flat, [mark])
    gx, gy = ground.centres(place.INNER, 512, place.CARAL.fine)
    away = np.hypot(gx - x, gy - y)
    assert (dug.inner[away < inner] < floor).all() and (dug.inner[away > outer] == 350).all()
    assert (dug.all == 350).all()


def test_a_plaza_that_only_a_later_phase_has_is_dug_too():
    mark = {"at": [0, 0, 100], "turn": 0, "shape": {"kind": "supe"}, "phases": [{"shape": {"kind": "supe", "plaza": [0, 30, 20, 10, 1, 1]}}]}
    assert len(mounds.plazas([mark])) == 1


def test_the_valley_is_the_level_ground_little_higher_than_the_river():
    river = water.rivers([feature(shapely.LineString([(-9_000, 0), (9_000, 0)]), waterway="river", name="Río Supe"),
                          feature(shapely.LineString([(-9_000, 6_000), (9_000, 6_000)]), waterway="canal", name="Canal")])
    assert river.contains(shapely.Point(0, 5)) and not river.contains(shapely.Point(0, 6_000))
    # The floor rises gently for 600 metres, and a terrace lies 25 metres above it on the south side.
    floor = water.floor(slope(lambda x, y: 300 + np.abs(y) * 0.01 + 25 * (y < -600) + 200 * (y > 1_000)), river)
    assert floor.contains(shapely.Point(0, 500)) and floor.contains(shapely.Point(3_000, -400))
    assert not floor.contains(shapely.Point(0, -800)) and not floor.contains(shapely.Point(0, 1_200))


def test_the_bed_was_wider_before_the_fields_closed_in():
    waters = water.Waters(shapely.LineString([(-900, 0), (900, 0)]).buffer(8))
    assert waters.before(1500).area > 1.4 * waters.today.area and waters.before(2000).equals(waters.today)
    assert waters.today.difference(waters.before(1500)).area < 1


def test_the_first_houses_are_of_cane_and_later_ones_mostly_of_stone():
    lot = shapely.geometry.polygon.orient(shapely.box(0, 0, 18, 14))
    rng = np.random.default_rng(1)
    first = [b for _ in range(20) for b in fabric.house("great", lot, -2900, -2650, rng)]
    later = [b for _ in range(20) for b in fabric.house("great", lot, -2400, -2200, rng)]
    huts = [b for _ in range(20) for b in fabric.house("hut", lot, -2400, -2200, rng)]
    assert {b.kind for b in first} == {b.kind for b in huts} == {"quincha", "hut"}
    assert sum(b.kind == "adobe" for b in later) > 0.8 * len(later)
    assert all(b.height < 3.3 and lot.buffer(0.3).contains(b.shape) for b in first + later)


def test_the_walls_of_dug_quarters_lie_open_from_their_year_on():
    def latlon(x, y):
        return [float(v) for v in place.to_globe(x, y)][::-1]

    area = [latlon(-50, -50), latlon(50, -50), latlon(50, 50), latlon(-50, 50)]
    rng = np.random.default_rng(2)
    inside = shapely.geometry.polygon.orient(shapely.box(0, 0, 12, 12))
    outside = shapely.geometry.polygon.orient(shapely.box(100, 0, 112, 12))
    houses = [b for lot in (inside, outside) for _ in range(9) for b in fabric.house("great", lot, -2300, -2000, rng)]
    feet = fabric.laid_open(houses, [{"area": area, "from": 2000}])
    assert feet and all(b.kind == "roofless" and b.height == fabric.FEET and (b.start, b.end) == (2000, place.NOW) and b.shape.centroid.x < 50 for b in feet)
    # Only the walls stand, and the rooms between them are open.
    assert sum(len(b.shape.interiors) for b in feet) > 0.8 * len(feet)


def test_the_land_of_a_stepped_building_holds_its_stair_and_its_plaza():
    shape = {"kind": "supe", "width": 40, "depth": 30, "height": 10, "stairs": [[0, 12, 4, 10]], "plaza": [0, 50, 30, 18, 1, 1]}
    land = landmarks.footprint(shape, "whole", 0, 0, 180, None)
    assert land.contains(shapely.Point(0, -50)) and land.contains(shapely.Point(0, -20)) and not land.contains(shapely.Point(0, 30))
    assert "supe" in landmarks.KINDS & landmarks.LEVEL


def test_the_content_follows_the_periods_of_the_excavators():
    entries = {e["id"]: e for e in place.content("landmarks")}
    for name in ("piramide-mayor", "piramide-central", "piramide-galeria", "anfiteatro"):
        phases = entries[name]["phases"]
        assert phases[0][2] == "early" and phases[-1][2] == "floor" and phases[-2][:1] == ["1800 BCE"]
    # A round plaza came only with the great rebuilding, about 2600 BCE.
    assert "plaza" not in entries["piramide-mayor"]["phases"][0][3] and "plaza" in entries["piramide-mayor"]["phases"][1][3]
    assert min(place.year(s["year"]) for s in place.content("stages")) >= place.CARAL.first


def test_old_roads_are_earth_until_asphalt_came():
    way = {"from": 1935, "to": place.NOW, "width": 8, "surface": "asphalt", "points": [[0, 0], [9, 0]]}
    assert [w["surface"] for w in caral.surfaced(way)] == ["earth", "asphalt"]
    assert caral.surfaced({**way, "from": 1980}) == [{**way, "from": 1980}]


def test_a_road_is_earth_where_the_map_says_so_or_a_small_one_says_nothing():
    assert caral.sealed({"highway": "tertiary", "surface": "asphalt"}) and caral.sealed({"highway": "primary"}) and caral.sealed({"railway": "rail"})
    assert not caral.sealed({"highway": "primary", "surface": "unpaved"}) and not caral.sealed({"highway": "tertiary"})
