"""Fez: the river and its covered stretches, the walls of the map, the lesser mosques, the trees in the courts, the looks of today's houses, the edges of the growing city, the blocks of the ville nouvelle and the graves."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, place, today
from atlas.derivations.city.buildings import TREES, Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.damascus import river as damascus_river
from atlas.derivations.fez import fabric, modern, mosques, river, trees, walls
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def fez():
    with place.visit(place.FEZ):
        yield


def line(points: list[tuple[float, float]], **tags) -> Feature:
    """A line of the map through points in metres."""
    return Feature("w1", tags, globe(shapely.LineString(points)))


def globe(shape):
    return shapely.transform(shape, lambda c: np.column_stack(place.to_globe(c[:, 0], c[:, 1])))


RIVER = {"main": {"names": ["Oued Fes"], "width": 7}, "widths": {"river": 6, "stream": 5, "canal": 4}, "covered": 1950, "ponds_from": 1975, "canals": []}


def test_the_river_is_as_wide_as_its_entry_and_open_before_it_was_covered():
    features = [line([(-500, 0), (0, 0)], waterway="river", name="Oued Fes"),
                line([(0, 0), (500, 0)], waterway="river", name="Oued Fes", tunnel="culvert"),
                line([(0, 300), (400, 300)], waterway="stream")]
    running, piped, water = river.today(features, [], RIVER)
    assert running.contains(shapely.Point(-200, 3)) and not running.contains(shapely.Point(-200, 5))
    assert piped.contains(shapely.Point(200, 0)) and not running.contains(shapely.Point(200, 0))
    # A stream without a name is dry most of the year.
    assert not water.contains(shapely.Point(200, 300))
    waters = damascus_river.waters({"river": RIVER}, running, piped, water)
    assert waters.before(1900).contains(shapely.Point(200, 0)) and not waters.before(1960).contains(shapely.Point(200, 0))


def test_a_wall_takes_the_lines_of_the_map_inside_its_area():
    inside, outside = line([(0, 0), (100, 0)], barrier="city_wall"), line([(2000, 0), (2100, 0)], barrier="city_wall")
    area = [[float(v) for v in place.to_globe(x, y)][::-1] for x, y in ((-50, -50), (150, -50), (150, 50), (-50, 50))]
    geography = {"walls": [{"name": "Walls", "within": area}, {"name": "Lost wall", "points": []}]}
    found = walls(geography, [inside, outside])["walls"]
    assert len(found[0]["lines"]) == 1 and found[0]["lines"][0].length == pytest.approx(100, abs=1)
    assert "lines" not in found[1]


def test_lesser_mosques_turn_their_backs_to_mecca():
    hall = shapely.affinity.rotate(shapely.box(380, 490, 410, 515), 25)
    rows = [today.Outline("w1", {"building": "mosque"}, hall, hall.centroid)]
    flat = ground.Ground(np.full((64, 64), 350.0), np.full((64, 64), 350.0))
    found, names, land = mosques.minor(rows, flat, shapely.Point(0, 0).buffer(2000), shapely.Polygon())
    assert names == {"w1"} and len(land) == 1
    assert abs((found[0]["turn"] - mosques.FRONT + 180) % 360 - 180) <= 45
    assert found[0]["shape"]["kind"] == "jamaa" and found[0]["shape"]["minaret"]["height"] > found[0]["shape"]["height"]


def test_old_houses_with_a_court_may_have_trees_in_it_while_they_stand():
    houses = [Building(courtyard(shapely.box(x, 0, x + 24, 24), 6), "adobe", 9, 1400, 1950) for x in range(0, 6000, 30)]
    rows = trees.courts(houses, np.random.default_rng(1))
    assert 0 < len(rows) < 4 * len(houses)
    assert set(rows[:, 3].tolist()) <= {TREES["round"], TREES["cypress"], TREES["palm"]}
    assert (rows[:, 4] >= 1405).all() and (rows[:, 5] == 1950).all()
    # Houses of our time have no trees in their courts.
    assert not len(trees.courts([Building(courtyard(shapely.box(0, 0, 24, 24), 6), "polykatoikia", 9, 1990, place.NOW)], np.random.default_rng(1)))


def test_houses_of_the_medina_are_whitewashed_and_those_of_the_mellah_have_balconies():
    row = today.Outline("w1", {"building": "yes"}, shapely.box(0, 0, 12, 12), shapely.Point(6, 6))
    rng = np.random.default_rng(3)
    medina = {modern.looks(row, 1900, 9, crowded=False, old=True, jewish=False, rng=rng)[0] for _ in range(50)}
    mellah = {modern.looks(row, 1900, 9, crowded=False, old=True, jewish=True, rng=rng)[0] for _ in range(50)}
    assert medina == {"adobe", "mudbrick"} and "bayed" in mellah
    assert modern.looks(row, 1990, 9, crowded=True, old=False, jewish=False, rng=rng)[0] == "dusty"


def test_the_landmarks_stand_dry_of_the_channels():
    """No landmark stands in a hand-drawn channel while it holds water."""
    waters = damascus_river.waters(place.content("geography"), shapely.Polygon(), shapely.Polygon(), shapely.Polygon())
    for entry in place.content("landmarks"):
        if "at" not in entry:
            continue
        at = shapely.Point(place.spot(entry["at"]))
        begins = -100_000
        for until, water in waters.ages:
            for start, end, *_ in entry["phases"]:
                if place.year(start) < until and place.year(end) > begins:
                    assert not water.buffer(4).contains(at), f"{entry['id']} stands in a channel before {until}"
            begins = until


def test_the_edge_of_a_drawn_outline_of_the_city_is_ragged():
    rng = np.random.default_rng(5)
    # Far from every edge, a house keeps its year.
    assert all(modern.ragged(1950, [(1960, True, 2000.0)], rng) == 1950 for _ in range(50))
    # Near the edge, some houses inside come after the outline's year and some outside before it.
    inside = [modern.ragged(1950, [(1960, True, 10.0)], rng) for _ in range(200)]
    outside = [modern.ragged(1990, [(1960, False, 10.0)], rng) for _ in range(200)]
    assert any(year > 1960 for year in inside) and any(year == 1950 for year in inside)
    assert any(year <= 1960 for year in outside) and any(year == 1990 for year in outside)


def test_a_large_outline_of_the_ville_nouvelle_is_cut_into_the_wings_of_a_block_around_its_court():
    block = shapely.box(0, 0, 60, 50)
    rows = [today.Outline("w1", {"building": "yes"}, block, block.centroid), today.Outline("w2", {"building": "yes"}, shapely.box(200, 0, 220, 20), shapely.Point(210, 10))]
    wings = modern.wings(rows, shapely.box(-100, -100, 300, 100))
    cut = [w for w in wings if w.name.startswith("w1-")]
    assert len(cut) > 4 and any(w.name == "w2" for w in wings)
    assert not shapely.union_all([w.shape for w in cut]).contains(shapely.Point(30, 25))
    assert shapely.union_all([w.shape for w in cut]).area == pytest.approx(block.area - 36 * 26, rel=0.05)


def test_graves_are_low_and_small():
    rng = np.random.default_rng(2)
    graves = [fabric.house("tombs", shapely.box(0, 0, 8, 8), 1500, place.NOW, rng) for _ in range(200)]
    assert sum(g.height < 1.5 for g in graves) > 180 and all(g.shape.area < 50 for g in graves)
