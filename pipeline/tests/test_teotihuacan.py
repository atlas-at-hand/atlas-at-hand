"""Teotihuacan: the compounds on their grid, the rivers in their canals, and the platforms."""

import numpy as np
import pytest
import shapely

from atlas.derivations import teotihuacan
from atlas.derivations.city import landmarks, place, today
from atlas.derivations.hue.water import ages
from atlas.derivations.teotihuacan import fabric, water
from atlas.derivations.teotihuacan.modern import dated
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.TEOTIHUACAN):
        yield


@pytest.fixture(scope="module")
def geography():
    with place.visit(place.TEOTIHUACAN):
        return place.content("geography")


@pytest.fixture(scope="module")
def houses(geography):
    with place.visit(place.TEOTIHUACAN):
        _, whole = water.today([], [], geography)
        return fabric.city(geography, whole.buffer(4))


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def standing(houses, kind: str, year: int) -> int:
    return sum(b.kind == kind and b.start <= year < b.end for b in houses)


def test_the_city_has_about_two_thousand_compounds_at_its_height_and_none_before_or_long_after(houses):
    assert 1800 < standing(houses, "teotihuacano", 450) < 2600
    assert standing(houses, "teotihuacano", 100) == 0
    assert standing(houses, "teotihuacano", 800) == 0
    # Houses of adobe come first, and smaller ones stand in the ruins.
    assert standing(houses, "adobe", 150) > 3000
    assert 0 < standing(houses, "adobe", 750) < 2500


def test_every_compound_turns_with_the_avenue(houses):
    for b in [b for b in houses if b.kind == "teotihuacano" and shapely.area(shapely.Polygon(b.shape.exterior)) > 3000][:200]:
        (x0, y0), (x1, y1) = list(b.shape.exterior.coords)[:2]
        assert np.degrees(np.arctan2(x1 - x0, y1 - y0)) % 90 == pytest.approx(15.5, abs=0.2)


def test_a_compound_keeps_its_patios_open_and_its_walls_stand_as_ruins_for_a_while():
    rng = np.random.default_rng(3)
    block = fabric.Block(0, 0, 56, 56, 15.5)
    shape = fabric.compound(block, (0, 1, 0, 1), rng)
    assert len(shape.interiors) == 4
    assert 0.6 < shape.area / 56**2 < 0.95
    plan = {"compounds": [[200, 0], [201, 1], [550, 1], [551, 0]], "houses": [[-100, 0], [100, 0]], "after": [[600, 0], [700, 0]]}
    built = fabric._block(block, plan, shapely.Polygon(), rng)
    ends = {b.end for b in built if b.kind == "teotihuacano"}
    ruins = [b for b in built if b.kind == "ruin"]
    assert ruins and all(b.start in ends and 120 <= b.end - b.start < 420 and b.height < 2.5 for b in ruins)


def test_nothing_is_built_on_closed_ground():
    geography = {"city": {
        "grid": {"at": spot(0, 0), "turn": 15.5, "step": 61, "lane": 4.5, "reach": 600},
        "grounds": [{"name": "All", "share": 1.0, "area": [spot(-600, -600), spot(600, -600), spot(600, 600), spot(-600, 600)]}],
        "compounds": [[200, 0], [300, 1], [600, 0]], "houses": [[-100, 0], [100, 1], [300, 0]], "after": [[600, 0], [700, 1], [900, 0]],
    }}
    avenue = shapely.LineString([(-900, -200), (900, 260)]).buffer(24)
    built = fabric.city(geography, avenue)
    assert len(built) > 300
    assert not any(avenue.intersects(b.shape) for b in built)
    # A compound beside the avenue is cut to fit instead of left out.
    beside = [b for b in built if b.kind == "teotihuacano" and b.shape.distance(avenue) < 4]
    assert len(beside) > 10


def test_the_san_juan_runs_in_its_old_bed_until_the_city_leads_it_into_the_grid(geography):
    _, whole = water.today([], [], geography)
    waters = ages(whole, water.made(geography, [], whole), [])
    canal, old = (shapely.Point(place.spot(p)) for p in ([19.68510, -98.84400], [19.68071, -98.84800]))
    line = place.line(geography["rivers"]["drawn"][0]["line"])
    bed = place.line(geography["waters"]["wet"][0]["line"])
    middle, before = line.interpolate(line.project(canal)), bed.interpolate(bed.project(old))
    # The old bed winds between the points it is drawn through.
    assert waters.before(50).distance(before) < 40 < waters.before(50).distance(middle)
    assert waters.before(300).contains(middle) and waters.before(300).distance(before) > 40


def test_named_rivers_of_the_map_get_their_width_and_other_lines_do_not(geography):
    here, there = [place.to_globe(np.array([-3000.0, -5000.0]), np.array([y, y])) for y in (-3000.0, -9000.0)]
    features = [Feature("w1", {"waterway": "river", "name": "Río San Juan"}, shapely.LineString(np.column_stack(here))),
                Feature("w2", {"waterway": "ditch", "name": "Zanja"}, shapely.LineString(np.column_stack(there)))]
    rivers, _ = water.today(features, [], geography)
    assert rivers.contains(shapely.Point(-4000, -3000)) and not rivers.contains(shapely.Point(-4000, -9000))


def test_a_house_in_an_old_town_is_mostly_younger_than_the_town(geography):
    make = dated(geography)
    x, y = place.spot(next(v for v in geography["villages"] if v["name"] == "San Juan Teotihuacán")["at"])
    rows = [today.Outline(f"h{i}", {"building": "yes"}, shapely.box(x, y, x + 10, y + 12), shapely.Point(x + 5, y + 6)) for i in range(300)]
    years = np.array([make(row, 1975, 5.0).start for row in rows])
    assert 0 < (years < 1900).mean() < 0.2
    assert np.median(years) > 1950
    assert years.max() < place.NOW


def test_a_house_of_today_does_not_depend_on_those_made_before_it(geography):
    # Several processes make the houses. These stand on ground that the towns reached later.
    old, *_, last = [shapely.union_all([place.area(points) for points in step["areas"]]) for step in geography["later"]]
    middle = last.difference(old.buffer(50)).representative_point()
    rows = [today.Outline(f"h{i}", {"building": "yes"}, middle.buffer(6), middle) for i in range(100)]
    one, other = dated(geography), dated(geography)
    assert [one(row, 1975, 5.0).start for row in rows] == [other(row, 1975, 5.0).start for row in rows[::-1]][::-1]


def test_the_platforms_and_compounds_have_a_floor_and_a_height():
    platform = {"kind": "talud", "width": 65, "depth": 60, "height": 19, "tiers": 6, "top": [20, 18], "tablero": True, "shrine": 7}
    assert landmarks.top(platform) == 26
    assert landmarks.footprint(platform, "whole", 0, 0, 15.5, None).area >= 65 * 60
    assert landmarks.footprint({"kind": "compound", "width": 60, "depth": 50, "height": 5, "patios": [3, 2]}, "ruin", 0, 0, 15.5, None).area == pytest.approx(3000)
    assert "talud" in landmarks.LEVEL and "compound" in landmarks.LEVEL
    assert landmarks.footprint({"kind": "balloons", "at": [[0, 0, 60, 16]]}, "whole", 0, 0, 0, None).area < 100


def test_the_pyramids_stand_one_behind_the_other_along_the_avenue():
    at = {e["id"]: place.spot(e["at"]) for e in place.content("landmarks") if "at" in e}
    turn = np.radians(15.5)
    across = {k: at[k][0] * np.cos(turn) - at[k][1] * np.sin(turn) for k in ("moon", "sun", "feathered-serpent", "ciudadela")}
    # The Moon closes the avenue, and the others stand east of it.
    assert across["moon"] == pytest.approx(64, abs=6)
    assert across["sun"] > across["moon"] + 150 and across["feathered-serpent"] > across["moon"] + 200
    assert across["ciudadela"] > across["moon"] + 20


def test_earth_roads_lead_to_the_towns_until_the_main_roads_are_built():
    road = {"points": [[0, 0], [10, 0]], "width": 9, "surface": "asphalt", "from": 1950, "to": 2026}
    (path,) = teotihuacan.paths([road, {**road, "from": 1995}, {**road, "surface": "rail", "from": 1866}])
    assert (path["from"], path["to"], path["width"], path["surface"]) == (teotihuacan.PATHS_FROM, 1950, 4, "earth")


def test_the_railway_has_one_track_until_the_second_is_laid():
    def rail(*points):
        return {"points": [list(p) for p in points], "width": 5, "surface": "rail", "from": 1866, "to": 2026}

    road = {**rail((0, 5), (900, 5)), "surface": "asphalt", "from": 1900}
    first, beside, away, link = rail((0, 0), (1000, 0)), rail((0, 6), (990, 6)), rail((500, 0), (500, 700)), rail((1000, 0), (1015, 3))
    assert [w["from"] for w in teotihuacan.single_track([beside, first, road, away, link])] == [teotihuacan.SECOND_TRACK, 1866, 1900, 1866, 1866]
