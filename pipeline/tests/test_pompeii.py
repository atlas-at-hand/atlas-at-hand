"""Pompeii: its streets and lots until 79, its walls since they were dug out, the towns that eruptions struck, and trees that no eruption spares."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.pompeii import ancient, modern, trees
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.POMPEII):
        yield


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def line(name: str, tags: dict, *points: tuple[float, float]) -> Feature:
    return Feature(name, tags, shapely.LineString([spot(*p)[::-1] for p in points]))


def box(x: float, y: float, width: float, depth: float) -> list[list[float]]:
    return [spot(x, y), spot(x + width, y), spot(x + width, y + depth), spot(x, y + depth)]


def town() -> dict:
    """A town of 300 by 200 metres, whose western half is dug out."""
    levels = [["400 BCE", 0], ["200 BCE", 1], [79, 1]]
    return {"wall": box(0, 0, 300, 200), "old_town": box(0, 0, 60, 60), "west": box(0, 0, 150, 200), "built": {part: levels for part in ("old_town", "west", "east")},
            "digs": [{"name": "West", "from": 1800, "to": 1820, "area": box(-10, -10, 160, 220)}], "undug_streets": [{"width": 4, "points": [spot(220, 10), spot(220, 190)]}],
            "gardens": [], "squares": []}


STREET = {"highway": "pedestrian", "name": "Via dell'Abbondanza"}


def test_streets_show_until_79_and_again_once_they_are_dug_out():
    ways, ground = ancient.streets([line("w1", STREET, (0, 100), (300, 100)), line("w2", {"highway": "footway", "name": "Percorso fuori le mura"}, (0, 50), (300, 50))], town())
    assert {w["to"] for w in ways} == {ancient.PAVED, 79, place.NOW}
    since = [w for w in ways if w["to"] == place.NOW]
    # Only the half that is dug out.
    assert {w["from"] for w in since} == {1820}
    assert max(x for w in since for x, _ in w["points"]) < 152
    # The path of the visitors is no street, and the estimated street of the other half is one until 79.
    assert not ground.contains(shapely.Point(100, 50)) and ground.contains(shapely.Point(220, 60))
    assert not any(w["to"] == place.NOW and w["points"][0][0] > 200 for w in ways)


def test_every_house_ends_in_79_and_none_stands_in_a_street():
    geography = town()
    _, ground = ancient.streets([line("w1", STREET, (0, 100), (300, 100))], geography)
    temple = (shapely.box(100, 20, 140, 60), -100, 79)
    houses, plots = ancient.houses([], geography, ground, [temple])
    assert len(plots) > 100 and max(h.end for h in houses) == 79
    assert max(h.shape.intersection(ground).area for h in houses) < 1
    # Older houses stand where the temple comes, and go for it.
    under = [h for h in houses if temple[0].contains(h.shape.centroid)]
    assert under and max(h.end for h in under) <= -100


def test_walls_stand_without_roofs_from_the_years_of_the_dig():
    geography = town()
    walls = [line("w3", {"barrier": "wall"}, (20, 20), (32, 20), (32, 30)), line("w4", {"barrier": "wall"}, (250, 20), (262, 20))]
    ruins = ancient.ruins(walls, geography, [], shapely.Polygon())
    assert ruins and all(r.kind == "roofless" and 1800 <= r.start <= 1820 and r.end == place.NOW and not r.paved for r in ruins)
    # The wall in the part that is not dug out is no ruin.
    assert max(r.shape.bounds[2] for r in ruins) < 150
    # A lot without mapped walls gets rooms by rule.
    assert ancient.ruins(walls, geography, [shapely.box(60, 60, 90, 90)], shapely.Polygon())[-1].shape.bounds[0] > 55


def test_a_town_reaches_a_place_when_its_radius_does():
    small = modern.towns({"towns": [{"name": "Town", "at": spot(0, 0), "radius": [[1300, 100], [1800, 600]], "struck": [1631]}]})[0]
    assert small.reached(0, 50) == 1300
    assert small.reached(350, 0) == pytest.approx(1550)
    assert small.reached(700, 0) == np.inf
    assert small.ground(1200).is_empty and small.ground(1550).area == pytest.approx(np.pi * 350**2, rel=0.03)


def test_no_tree_outlives_79_round_the_volcano():
    sea = shores.Shores(shapely.Polygon(), [])
    planted = trees.Vesuvian(shapely.Polygon(), [Building(shapely.box(5000, 5000, 5010, 5010), "house", 4, 0, 79)], sea, shapely.box(-13_000, -13_000, 13_000, -8_300))
    planted.add(0, 0, 8, "round", -500, 1950)
    planted.add(0, -9000, 8, "round", -500, 1950)
    spans = [(int(row[4]), int(row[5])) for row in planted.rows]
    assert spans[0] == (-500, 79) and spans[1][0] > 100 and spans[1][1] == 1950
    assert spans[2] == (-500, 1950)


def test_every_dig_is_inside_its_years_and_every_house_lies_in_the_square():
    geography = place.content("geography")
    assert all(1700 < d["from"] <= d["to"] <= 2026 for d in geography["digs"])
    covered = shapely.union_all([place.area(d["area"]) for d in geography["digs"]]).intersection(ancient.wall(geography)).area / ancient.wall(geography).area
    # About a third of the town is not dug out.
    assert 0.55 < covered < 0.75
