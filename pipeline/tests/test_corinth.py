"""What Corinth has that other cities do not: a canal cut through the land in 1893, a Roman grid laid over a Greek city, and
towns of six ages on the same ground."""

import numpy as np
import pytest
import shapely
from PIL import Image
from scipy import ndimage

from atlas.derivations import corinth
from atlas.derivations.city import ground, place
from atlas.derivations.corinth import fabric, water


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.CORINTH):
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
    return ground.Ground(grid(place.HALF, 1300), grid(place.INNER, 512))


# A canal from north to south, 7 km east of the middle, through land between two seas.
def canal() -> dict:
    return {"line": [spot(7000, 3000), spot(7000, -3000)], "width": 24.6, "cut": 44, "dug": 1882, "open": 1893}


def test_the_canal_is_land_until_it_opens_and_then_a_narrow_straight_water():
    seas = shapely.box(4000, 3000, 10000, 9000).union(shapely.box(4000, -9000, 10000, -3000))
    # The map draws the canal's banks unevenly, wider than they are.
    mapped = seas.union(shapely.box(6975, -3000, 7030, 3000))
    changes = water.ages({"canal": canal(), "shores": []}, [], [], mapped)
    middle, bank = shapely.Point(7000, 0), shapely.Point(7022, 0)
    before, after = changes.water(1892), changes.water(1893)
    assert not before.intersects(middle.buffer(20)) and after.contains(middle)
    assert not after.contains(bank) and after.geom_type == "Polygon"
    assert before.contains(shapely.Point(7000, 5000))
    assert after.intersection(shapely.box(6900, -1000, 7100, 1000)).area == pytest.approx(24.6 * 2000, rel=0.01)


def test_the_ground_before_the_canal_is_whole_and_todays_has_a_trench():
    # The model of the ground shows the cut as a soft valley in a ridge 60 metres high.
    model = _ground(lambda x, y: 60.0 * np.clip(np.abs(x - 7000) / 50, 0, 1))
    before, after = water.cut(model, {"canal": canal()})
    assert before.at(7000, 0)[0] > 55 and after.at(7000, 0)[0] < 1
    assert after.at(7000 + 12, 0)[0] < corinth.SEA_BELOW
    assert after.at(7000 + 60, 0)[0] > 50
    # Away from the canal nothing changes, and neither does the finer ground in the middle.
    assert before.at(6000, 0)[0] == after.at(6000, 0)[0] == model.at(6000, 0)[0]
    assert np.array_equal(before.inner, model.inner)


def test_the_banks_of_the_canal_in_the_land_picture_run_straight(tmp_path):
    slanted = {"canal": {"line": [spot(5000, 3000), spot(9000, -3000)], "width": 24.6, "cut": 44, "dug": 1882, "open": 1893}}
    path = tmp_path / "land.webp"
    ground.write_land(path, [water.axis(slanted).buffer(12.3)], [], [])
    water.straighten(path, slanted)
    red = np.array(Image.open(path))[..., 0].astype(float)
    # Along both banks the map finds the edge of the water within a few metres.
    line = water.axis(slanted)
    for side in (-12.3, 12.3):
        points = np.array([line.parallel_offset(side).interpolate(d).coords[0] for d in range(400, 6000, 37)])
        step = 2 * place.HALF / red.shape[0]
        edge = ndimage.map_coordinates(red, [(place.HALF - points[:, 1]) / step - 0.5, (points[:, 0] + place.HALF) / step - 0.5], order=1)
        assert np.abs(edge - 128).max() < 8


def test_the_streets_of_the_colony_run_two_ways_leave_the_forum_free_and_last_longer_inside_the_late_wall():
    entry = {"from": "44 BCE", "to": 420, "late": 750, "at": spot(0, 0), "bearing": 0, "apart": [40, 120], "width": 5,
             "area": ring(-300, -300, 300, 300), "open": ring(-60, -60, 60, 60), "walled": ring(100, -300, 300, 300)}
    streets = fabric.grid(entry)
    lines = [place.line(s["points"]) for s in streets]
    assert not any(line.intersects(place.area(entry["open"]).buffer(-2)) for line in lines)
    assert {s["to"] for s in streets} == {420, 750}
    assert all(line.centroid.x > 99 for s, line in zip(streets, lines, strict=True) if s["to"] == 750)
    along = [line for line in lines if abs(line.coords[0][0] - line.coords[-1][0]) < 1]
    across = [line for line in lines if abs(line.coords[0][1] - line.coords[-1][1]) < 1]
    assert len(along) > len(across) > 4 and len(along) + len(across) == len(lines)


def _towns() -> dict:
    area = ring(-150, -150, 150, 150)
    return {
        "gardens": [], "excavated": [{"area": ring(-150, -150, 0, 150), "from": 1955}],
        "towns": [
            {"name": "Greek", "style": "greek", "area": area, "levels": [["500 BCE", 0], ["400 BCE", 0.9], ["147 BCE", 0.9], ["145 BCE", 0]]},
            {"name": "Roman", "style": "roman", "area": area, "levels": [["45 BCE", 0], [100, 0.9], [300, 0.9], [400, 0]]},
        ],
    }


def test_the_houses_that_mummius_ended_are_heaps_until_the_colony_builds():
    houses = fabric.towns(_towns(), [], _ground(lambda x, _: x * 0 + 80))
    greek = [h for h in houses if h.kind not in ("ruin", "roofless") and h.start < -100]
    roman = [h for h in houses if h.kind not in ("ruin", "roofless") and h.start > -100]
    heaps = [h for h in houses if h.kind == "ruin"]
    assert greek and roman and heaps
    assert max(h.end for h in greek) <= -145 + 12
    assert all(h.start < h.end <= h.start + fabric.HEAPS[1] for h in heaps)
    # Two houses never stand in one place in one year, though the two towns have other lots.
    tree = shapely.STRtree([h.shape for h in roman])
    for h in greek:
        for i in tree.query(h.shape, predicate="intersects"):
            assert h.end <= roman[i].start


def test_the_footings_lie_open_only_where_and_since_the_excavators_dug():
    houses = fabric.towns(_towns(), [], _ground(lambda x, _: x * 0 + 80))
    open_ones = [h for h in houses if h.kind == "roofless"]
    assert open_ones and all(h.start == 1955 and h.end == place.NOW and h.shape.centroid.x < 1 for h in open_ones)


def test_every_town_has_a_style_with_an_age_and_the_oldest_cover_reaches_the_first_year():
    styles = {style for age in fabric.AGES for style in age}
    assert {t["style"] for t in place.content("geography")["towns"]} == styles
    first, step = corinth.OLD_YEARS
    assert first < place.CORINTH.first and first + 254 * step >= corinth.LATER


def test_every_wall_street_and_bridge_runs_forwards_in_time():
    geography = place.content("geography")
    for part in ("walls", "streets", "bridges", "squares", "gardens", "groves", "quarters"):
        for entry in geography[part]:
            assert place.year(entry["from"]) < place.year(entry["to"]), entry["name"]


def test_a_road_over_the_isthmus_is_whole_until_the_canal_opens():
    road = {"name": "Over", "from": -600, "to": 2000, "width": 5, "points": [spot(6000, 0), spot(8000, 0)]}
    aside = {"name": "Beside", "from": -600, "to": 2000, "width": 5, "points": [spot(5000, 0), spot(6000, 0)]}
    wet = water.axis({"canal": canal()}).buffer(12.3)
    (before, dry), (after, cut) = water.crossing([road, aside], {"canal": canal()}, wet)
    assert [(s["name"], s["from"], s["to"]) for s in before] == [("Over", -600, 1893)]
    assert [(s["name"], s["from"], s["to"]) for s in after] == [("Over", 1893, 2000), ("Beside", -600, 2000)]
    assert dry.is_empty and cut is wet
