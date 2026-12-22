"""Susa: the pits of the excavators filled, the palace on its terrace, the river beside the mounds, and the heaps after a sack."""

import numpy as np
import pytest
import shapely

from atlas.derivations import susa
from atlas.derivations.city import ground, landmarks, place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.shores import Waters
from atlas.derivations.susa import fabric, modern, river
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.SUSA):
        yield


def entry(name: str) -> dict:
    return next(e for e in place.content("landmarks") if e["id"] == name)


def footprint(name: str) -> shapely.Polygon:
    e = entry(name)
    x, y = place.spot(e["at"])
    return landmarks.footprint(landmarks.placed(e["shape"], x, y, None, name), "whole", x, y, e["turn"], None)


def test_a_pit_in_a_mound_is_filled_to_its_rim_and_nothing_is_lowered_or_changed_outside():
    x, y = ground.centres(400.0, 160)
    away = np.hypot(x, y)
    # A mound 20 metres high and 300 wide with a pit of 80 metres in its middle.
    grid = np.where(away < 40, 5.0, np.clip((190 - away) / 40, 0, 1) * 20)
    mound = shapely.Point(0, 0).buffer(150)
    out = susa.filled(grid, 400.0, mound, 130)
    assert out[away < 30].min() > 17
    assert (out >= grid).all()
    assert np.array_equal(out[away > 155], grid[away > 155])


def test_the_terrace_of_darius_carries_his_palace_and_the_apadana():
    terrace = place.area(next(f for f in place.content("geography")["levelled"] if "palace" in f["name"])["area"])
    # The sources give the levelled ground on the mound 12 hectares at most.
    assert 60_000 < terrace.area < 130_000
    for name in ("palace-of-darius", "apadana"):
        shape = footprint(name)
        assert shape.difference(terrace.buffer(12)).area < 0.05 * shape.area, name
    assert footprint("palace-of-darius").intersection(footprint("apadana")).area < 400
    assert footprint("palace-of-darius").area == pytest.approx(246 * 155, rel=0.02)


def test_the_temples_of_the_acropolis_stand_on_it_and_not_in_each_other():
    mound = place.area(next(t for t in place.content("geography")["towns"] if t["name"] == "Acropolis")["area"])
    names = ("temple-of-inshushinak", "temple-of-ninhursag", "ziggurat", "shutruk-nahhunte-temple", "lagamal-temple", "simut-temple")
    shapes = [footprint(name) for name in names]
    for i, shape in enumerate(shapes):
        assert shape.difference(mound).area < 0.02 * shape.area, names[i]
        for j in range(i):
            assert shape.intersection(shapes[j]).area < 1, (names[i], names[j])


def test_canals_and_ponds_come_with_the_dams_and_the_river_is_always_there():
    def line(name: str, kind: str, x: float) -> Feature:
        return Feature(name, {"waterway": kind}, shapely.LineString([place.to_globe(x, -2000), place.to_globe(x, 2000)]))

    recipe = {"streams": [{"name": "Shaur", "width": 24, "osm": ["w1"]}], "canals": {"from": 1963, "width": 14}, "ponds_from": 1985}
    pond = shapely.box(3000, 0, 3100, 100)
    rivers, waters = river.waters([line("w1", "river", -600), line("w2", "canal", 900), line("w3", "ditch", 1500)], [pond], recipe)
    assert rivers.area == pytest.approx(24 * 4000, rel=0.03)
    assert waters.before(-3000).area == pytest.approx(rivers.area)
    assert waters.before(1970).area == pytest.approx((24 + 14) * 4000, rel=0.03)
    assert waters.today.intersects(pond)
    assert not waters.today.intersects(shapely.Point(1500, 0))


def test_houses_that_ended_with_ashurbanipal_leave_heaps_until_the_next_house():
    lot = shapely.box(0, 0, 12, 12)
    houses = [Building(lot, "mudbrick", 4, -700, -645, seed=1), Building(lot, "mudbrick", 4, -600, -500, seed=2),
              Building(shapely.box(40, 0, 52, 12), "mudbrick", 4, -900, -800, seed=3)]
    left = fabric.heaps(houses)
    assert len(left) == 1
    assert left[0].kind == "ruin" and left[0].start == -645 and left[0].end <= -600


def test_nothing_is_built_on_the_water():
    waters = Waters(shapely.box(-20, -500, 20, 500), [])
    made = fabric.villages({"villages": [{"name": "A", "at": list(reversed(place.to_globe(0, 0))), "radius": 100, "levels": [[-1000, 0.8], [1000, 0.8]]}]}, waters, shapely.Polygon())
    assert made
    # `on_land` looks at the middle of each house, so one may reach over the bank.
    assert not any(waters.today.contains(b.shape.centroid) for b in made)


def test_the_town_grows_as_its_people_do_and_from_the_tomb():
    rng = np.random.default_rng(1)
    away = rng.uniform(0, 3000, 4000)
    years = modern.grown(np.full(4000, 1990), away)
    assert (years < 1951).mean() == pytest.approx(0.035, abs=0.015)
    assert (years <= 2006).mean() == pytest.approx(0.78, abs=0.03)
    assert np.corrcoef(years, away)[0, 1] > 0.8


def test_the_first_stage_opens_the_city_and_the_first_houses_stand_in_it():
    stages = place.content("stages")
    assert place.year(stages[0]["year"]) == place.SUSA.first
    first = [t for t in place.content("geography")["towns"] if place.year(t["levels"][0][0]) <= place.SUSA.first]
    assert {t["name"] for t in first} == {"Acropolis", "Mound of the Apadana"}
    assert susa.OLD_YEARS[0] < place.SUSA.first and susa.OLD_YEARS[0] + 255 * susa.OLD_YEARS[1] > susa.LATER
