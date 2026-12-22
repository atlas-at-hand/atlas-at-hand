"""Bruges: the years of the inventory, houses that look their age, those before today's, and the creeks to the sea."""

import json

import numpy as np
import pytest
import shapely

from atlas.derivations.bruges import fabric, modern, roads, waters
from atlas.derivations.city import landmarks, place
from atlas.importers import onroerend_erfgoed


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.BRUGES):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def square(x, y, side):
    return [latlon(*p) for p in [(x, y), (x + side, y), (x + side, y + side), (x, y + side)]]


def house(use="house", side=9.0, top=0.0, low=0.0):
    return modern.House("w1", {"building": use}, shapely.box(0, 0, side, side), side / 2, side / 2, [1700], top, low, 1100)


def test_terms_of_the_inventory_span_their_part_of_a_century():
    terms = onroerend_erfgoed.TERMS
    assert terms[17] == (1600, 1700)
    assert terms[1023] == (1100, 1150)
    assert (terms[1049], terms[1054]) == ((1600, 1650), (1675, 1700))
    assert len({*terms}) == len(terms)


def test_a_building_keeps_the_narrowest_of_its_dates(tmp_path):
    outline = {"type": "Polygon", "coordinates": [[[3.22, 51.2], [3.23, 51.2], [3.23, 51.21], [3.22, 51.2]]]}
    (tmp_path / "o").write_text(json.dumps({"features": [{"properties": {"erfgoed_id": 5, "naam": None}, "geometry": outline}]}))
    (tmp_path / "d").write_text(json.dumps({"17": [5], "1049": [5], "19": [5, 6]}))
    [(number, name, _, spans)] = onroerend_erfgoed.buildings(tmp_path / "o", tmp_path / "d")
    assert (number, name, spans) == (5, "", [(1600, 1650), (1800, 1900)])


def test_a_core_and_a_later_front_are_two_forms_of_one_house():
    rng = np.random.default_rng(0)
    core, front = modern._years([(1200, 1300), (1800, 1900)], rng)
    assert 1420 <= core < 1500 and 1800 <= front < 1900
    assert len(modern._years([(1600, 1700)], rng)) == 1
    assert len(modern._years([(1600, 1650), (1650, 1700)], rng)) == 1


def test_houses_look_their_age():
    def looks(year):
        return {modern.look(house(), year, np.random.default_rng(i), True)[0] for i in range(60)}

    assert "flemish" in looks(1650) and looks(1650) <= {"flemish", "plastered"}
    assert "plastered" in looks(1820)
    assert modern.look(house("church", 30), 1300, np.random.default_rng(0), True) == ("church", True)
    assert modern.look(house("yes", 25, top=42), 1970, np.random.default_rng(0), False)[0] in ("slab", "glass")


def test_the_houses_of_the_beguinage_are_white():
    geography = {"growth": [{"areas": [square(-500, -500, 1000)]}] * 6, "white": square(-50, -50, 100)}
    far = modern.House("w2", {"building": "house"}, shapely.box(200, 200, 209, 209), 204, 204, [1700], 0, 0, 1100)
    here, there = modern.buildings([house(), far], geography)
    assert here.kind == "whitewashed" and there.kind != "whitewashed"


def test_houses_before_todays_are_of_wood_first_and_never_overlap_in_time():
    geography = {"burned": [], "occupied": [[1000, 1.0], [2000, 1.0]], "growth": [{"areas": [square(-500, -500, 1000)]}] * 3}
    today = house(side=8)
    today.starts = [1850]
    houses = sorted(fabric.before([today], geography, shapely.Polygon()), key=lambda b: b.start)
    assert houses[0].start == 1100 and 1850 - fabric.SHORTEST < houses[-1].end <= 1850
    assert all(a.end <= b.start for a, b in zip(houses, houses[1:], strict=False))
    assert "wood" in houses[0].kind and "wood" not in houses[-1].kind


def test_a_second_carriageway_is_left_out():
    street, beside, across = (shapely.LineString(p) for p in ([(0, 0), (200, 0)], [(10, 8), (190, 8)], [(100, -90), (100, 90)]))
    kept = roads.single([beside, street, across])
    assert street in kept and across in kept and beside not in kept


def test_a_creek_narrows_from_its_mouth():
    creek = waters._tapered(shapely.LineString([(0, 0), (4000, 0)]), 400, 40)

    def width(x):
        return creek.intersection(shapely.LineString([(x, -500), (x, 500)])).length

    assert width(100) > 330 and 35 < width(3950) < 60
    assert width(100) > width(1000) > width(2500) > width(3900)


def test_a_tower_beside_the_nave_is_part_of_the_ground_a_church_takes():
    shape = {"kind": "kerk", "width": 10, "depth": 40, "height": 12, "tower": {"at": [12, 0], "side": 8, "height": 30}}
    ground = landmarks.footprint(shape, "whole", 0, 0, 270, None)
    # The front faces west, so right of it is north.
    assert ground.contains(shapely.Point(0, 14)) and not ground.contains(shapely.Point(0, -14))


def test_parts_of_an_outline_in_degrees_are_refused():
    shape = {"kind": "outline", "height": 12, "towers": [{"at": [51.2092, 3.2885], "side": 14, "height": 24}]}
    with pytest.raises(ValueError, match="in metres"):
        landmarks.placed(shape, 0, 0, None, "male")
    fine = {**shape, "towers": [{"at": [-10.4, -5.7], "side": 14, "height": 24}]}
    assert landmarks.placed(fine, 0, 0, None, "male") == fine
