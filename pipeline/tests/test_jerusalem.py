"""Jerusalem: the pools of each time, the barrier, the groves, and the years and looks of today's houses."""

from types import SimpleNamespace

import numpy as np
import pytest
import shapely

from atlas.derivations.baghdad import mosques
from atlas.derivations.city import ground, place, today
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.trees import Planting
from atlas.derivations.jerusalem import FRONT, NAMES, barrier, fabric, modern, trees, waters


@pytest.fixture(autouse=True)
def jerusalem():
    with place.visit(place.JERUSALEM):
        yield


def flat(z=760.0):
    return ground.Ground(np.full((64, 64), z), np.full((64, 64), z))


def test_a_pool_holds_water_only_in_its_years_and_a_dry_one_is_not_todays():
    geography = {"pools": [{"name": "Old", "from": -701, "to": 70, "area": [[31.7706, 35.2345], [31.7707, 35.2352], [31.7702, 35.2353], [31.7701, 35.2346]]},
                           {"name": "Still", "from": -100, "to": "now", "area": [[31.6905, 35.1755], [31.6912, 35.1769], [31.6902, 35.1775], [31.6896, 35.1762]]}]}
    old, still = (shapely.Point(place.spot(p)) for p in ([31.77040, 35.23490], [31.69035, 35.17655]))
    mapped = old.buffer(40)
    found = waters(geography, [mapped])
    assert not found.before(-800).contains(old) and found.before(0).contains(old) and not found.before(100).contains(old)
    assert found.before(0).contains(still) and found.today.contains(still)
    # The map's water over a pool that is gone is not today's.
    assert not found.today.contains(old)


def test_the_pools_leave_the_landmarks_dry():
    found = waters(place.content("geography"), [])
    for entry in place.content("landmarks"):
        if "at" not in entry:
            continue
        at = shapely.Point(place.spot(entry["at"]))
        for start, end, *_ in entry["phases"]:
            begins = -100_000
            for until, water in found.ages:
                if place.year(start) < until and place.year(end) > begins:
                    assert not water.buffer(3).contains(at), f"{entry['id']} stands in a pool before {until}"
                begins = until


def test_only_the_concrete_parts_of_the_barrier_are_drawn():
    line = shapely.LineString([place.to_globe(-2000, 3000), place.to_globe(-1500, 3200)])
    features = [SimpleNamespace(shape=line, tags={"barrier": "wall", "name": "Separation Barrier"}),
                SimpleNamespace(shape=line, tags={"barrier": "fence", "name": "Separation Barrier"}),
                SimpleNamespace(shape=line, tags={"barrier": "wall", "name": "Garden wall"})]
    found = barrier(features)
    assert len(found) == 1 and found[0].length == pytest.approx(line_length(line), rel=0.01)


def line_length(line):
    return place.plane(line).length


def test_the_city_has_its_old_names_in_order():
    assert [n["until"] for n in NAMES] == sorted(n["until"] for n in NAMES)
    assert NAMES[-1]["name"] == "Aelia Capitolina"


def test_lesser_mosques_turn_their_backs_to_mecca():
    hall = shapely.affinity.rotate(shapely.box(380, 490, 410, 515), 15)
    rows = [today.Outline("w1", {"building": "mosque"}, hall, hall.centroid)]
    found, names, _ = mosques.minor(rows, flat(), shapely.Point(0, 0).buffer(2000), shapely.Polygon(), front=FRONT, minaret="syrian")
    assert names == {"w1"}
    assert abs((found[0]["turn"] - FRONT + 180) % 360 - 180) <= 45


def test_a_grove_ends_when_a_house_of_today_comes():
    hills = shapely.box(-400, -400, 400, 400)
    house = Building(shapely.box(-10, -10, 10, 10), "polykatoikia", 12, 1985, place.NOW)
    # Groves are laid out by chance, so several plantings together have trees near the house.
    plantings = [Planting(shapely.Polygon(), [house], seed=seed) for seed in range(12)]
    for planting in plantings:
        trees.groves(planting, hills, [house])
    rows = np.concatenate([planting.all() for planting in plantings])
    assert len(rows) > 50
    near = np.hypot(rows[:, 0], rows[:, 1]) < trees.REACH - 1
    assert near.any() and (rows[near, 5] <= 1985).all()
    assert (rows[~near, 5] == place.NOW).any()


@pytest.mark.parametrize(("year", "crowded", "old", "kinds"), [
    (1500, False, True, {"bayed", "mudbrick"}), (1935, False, False, {"khedival", "villa"}),
    (1985, True, False, {"dusty"}), (1995, False, False, {"polykatoikia", "slab"})])
def test_todays_houses_look_their_age(year, crowded, old, kinds):
    row = today.Outline("w1", {"building": "yes"}, shapely.box(0, 0, 14, 14), shapely.Point(7, 7))
    found = {modern.looks(row, year, 12, crowded=crowded, old=old, rng=np.random.default_rng(seed))[0] for seed in range(20)}
    assert found <= kinds


def test_graves_are_low_and_leave_the_ground_unpaved():
    lot = shapely.box(0, 0, 8, 8)
    rng = np.random.default_rng(3)
    for style in ("graves", "tombs"):
        houses = [fabric.house(style, lot, 1800, 1900, rng) for _ in range(30)]
        assert all(not b.paved for b in houses)
        assert np.median([b.height for b in houses]) < 2.5
