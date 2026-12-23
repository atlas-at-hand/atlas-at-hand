"""Palenque: the forest taken off the park, groups of houses as large as they were counted, and pastures in the plain."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.palenque import fabric, modern, relief, trees
from atlas.derivations.city.today import Outline
from atlas.derivations.tikal import trees as forest


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.PALENQUE):
        yield


def surface(shape) -> ground.Ground:
    """A ground whose heights are `shape(x, y)`, in small grids."""
    return ground.Ground(*(np.asarray(shape(*ground.centres(half, 650)), "float32") for half in (place.HALF, place.INNER)))


def spot(x: float, y: float) -> list[float]:
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


def area(x: float, y: float, side: float) -> list[list[float]]:
    return [spot(*p) for p in ((x, y), (x + side, y), (x + side, y + side), (x, y + side))]


def test_the_forest_is_taken_off_the_park_but_not_off_the_plain_or_the_clearing():
    park, clearing = shapely.box(-3000, -3000, 0, 0), shapely.box(-1700, -1700, -1300, -1300)
    top = surface(lambda x, y: 100 + np.where((x < 0) & (x > -3000) & (y < 0) & (y > -3000) & ~((np.abs(x + 1500) < 200) & (np.abs(y + 1500) < 200)), relief.COVER, 0))
    bare = relief.bare(top, park, clearing)
    at = bare.at(np.array([-700.0, -1500.0, 1500.0]), np.array([-700.0, -1500.0, 1500.0]))
    assert at == pytest.approx(100, abs=1)


def test_plazas_lie_level_against_the_great_plaza():
    flat = surface(lambda x, y: np.full_like(x, 150.0))
    levels = [{"area": area(-100, -100, 200), "height": 0}, {"area": area(300, 0, 80), "height": 13}]
    out = relief.levelled(flat, levels, 144, (0.0, 0.0))
    at = out.at(np.array([0.0, 340.0, 1200.0]), np.array([0.0, 40.0, 1200.0]))
    assert at == pytest.approx([144, 157, 150], abs=0.2)


AGES = {"all": [[0, 0.0], [600, 0.5], [750, 1.0], [800, 1.0], [900, 0.0]]}


def test_each_group_has_as_many_houses_as_were_counted_around_courts():
    geography = {"ages": AGES, "settled": [{"name": "Group", "at": spot(-1000, 0), "reach": 110, "houses": 70, "age": "all"}], "rural": []}
    houses, lived = fabric.houses(geography, surface(lambda x, y: np.full_like(x, 150.0)), shapely.box(-1000, -20, -800, 20))
    alive = lambda year: sum(b.start <= year < b.end for b in houses)  # noqa: E731
    assert 60 <= alive(790) <= 72 and alive(600) < alive(790) and alive(1000) == 0
    assert 2 <= alive(790) / len(lived) <= 5
    middles = np.array([b.shape.centroid.coords[0] for b in houses])
    assert (np.hypot(middles[:, 0] + 1000, middles[:, 1]) < 150).all()
    assert {b.kind for b in houses} <= {"kayabuki", "adobe"}


def test_no_house_stands_on_a_steep_slope():
    geography = {"ages": AGES, "settled": [{"name": "Group", "at": spot(0, 0), "reach": 200, "houses": 60, "age": "all"}], "rural": []}
    houses, _ = fabric.houses(geography, surface(lambda x, y: np.where(x > 0, x * 0.9, 0)), shapely.Polygon())
    assert houses and max(b.shape.centroid.x for b in houses) < 40


def test_the_town_of_1567_has_houses_in_its_first_year():
    houses = fabric.town(place.content("geography"), shapely.Polygon())
    assert 20 < sum(b.start <= 1567 < b.end for b in houses) < 200
    assert not any(b.start < 1560 for b in houses)


def test_the_forest_is_cut_around_the_given_middle():
    clearing = {"years": [1, 800], "shares": [{"at": 0, "cut": [0.5, 1.0]}, {"at": 5000, "cut": [0.0, 0.0]}]}
    x = np.array([-1200.0, 9000.0])
    cut = forest.cut(clearing, x, np.zeros(2), np.array([0.4, 0.4]), (-1200.0, 0.0))
    assert cut[0] == 1 and np.isinf(cut[1])


def test_pastures_come_in_the_20th_century_and_leave_the_park():
    park = shapely.box(-6000, -6000, 0, 0)
    cleared = trees.pastures(place.content("geography"), surface(lambda x, y: np.full_like(x, 40.0)), park)
    land = shapely.union_all([s for s, *_ in cleared])
    assert land.intersection(park.buffer(-150)).area == 0
    assert 0.8 < land.difference(park).area / (4 * place.HALF**2 - park.area) < 0.97
    before = shapely.union_all([s for s, start, _ in cleared if start < 1940]).area
    assert before < 0.2 * land.area
    # The fields of the town of 1567 come first.
    x, y = place.spot([17.50914, -91.98006])
    assert min(start for s, start, _ in cleared if s.contains(shapely.Point(x, y))) < 1700


def test_a_house_of_today_does_not_depend_on_those_made_before_it():
    x, y = place.spot(place.content("geography")["later"][0]["areas"][0][0])
    rows = [Outline(f"h{i}", {"building": "yes"}, shapely.box(x + i, y, x + i + 9, y + 9), shapely.Point(x + i + 4, y + 4)) for i in range(-60, 60)]
    one, other = modern.dated(place.content("geography")), modern.dated(place.content("geography"))
    assert [one(row, 1980, 5.0).start for row in rows] == [other(row, 1980, 5.0).start for row in rows[::-1]][::-1]


def test_most_houses_of_today_have_roofs_of_iron():
    rng = np.random.default_rng(1)
    row = Outline("a", {"building": "yes"}, shapely.box(0, 0, 10, 9), shapely.Point(5, 4))
    kinds = [modern.looks(row, 3, rng)[0] for _ in range(400)]
    assert 0.6 < kinds.count("jutaku") / 400 < 0.9
    assert modern.looks(Outline("b", {"building": "church"}, shapely.box(0, 0, 20, 30), shapely.Point(10, 15)), 3, rng)[0] == "church"


def test_the_stair_of_a_temple_reaches_out_of_its_front():
    shape = {"kind": "mansard", "width": 30, "depth": 24, "height": 12, "top": [24, 11], "back": 0, "temple": [20, 8, 6], "stair": 9}
    west, south, east, north = landmarks.footprint(shape, "whole", 0, 0, 0, None).bounds
    assert east - west == pytest.approx(30, abs=1) and south == pytest.approx(-12, abs=1) and north > 12.9


def test_the_houses_of_the_palace_stand_on_its_platform():
    entries = {e["id"]: e for e in place.content("landmarks")}
    palace = entries["palace"]
    x, y = place.spot(palace["at"])
    platform = place.rectangle(x, y, palace["shape"]["width"], palace["shape"]["depth"], palace["turn"])
    houses = [e for e in entries.values() if e["id"].startswith("palace-house") or e["id"] == "palace-tower"]
    assert len(houses) == 14
    for house in houses:
        assert house["shape"]["lift"] == palace["shape"]["height"], house["id"]
        own = place.rectangle(*place.spot(house["at"]), house["shape"].get("width", 7), house["shape"].get("depth", 7), house["turn"])
        assert platform.buffer(1).contains(own), house["id"]


def test_each_building_has_one_look_a_year_and_all_say_what_is_estimated():
    entries = place.content("landmarks")
    assert 100 <= len(entries) <= 150
    for entry in entries:
        years = [(place.year(p[0]), place.year(p[1])) for p in entry["phases"]]
        assert all(a < b for a, b in years) and all(b <= c for (_, b), (c, _) in zip(years, years[1:], strict=False)), entry["id"]
        if entry["evidence"] == "inferred":
            assert "estimate" in entry["text"] or "guess" in entry["text"], entry["id"]
