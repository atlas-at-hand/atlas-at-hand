"""Damascus: the water of each time, the orchards and courts, and the years and looks of today's houses."""

from types import SimpleNamespace

import numpy as np
import pytest
import shapely

from atlas.derivations.baghdad import mosques
from atlas.derivations.city import ground, place, today
from atlas.derivations.city.buildings import TREES, Building
from atlas.derivations.city.lots import courtyard
from atlas.derivations.city.trees import Planting
from atlas.derivations.damascus import FRONT, fabric, modern, river, trees


@pytest.fixture(autouse=True)
def damascus():
    with place.visit(place.DAMASCUS):
        yield


def flat(z=690.0):
    return ground.Ground(np.full((64, 64), z), np.full((64, 64), z))


def geography(**river_):
    return {"river": {"canals": [], "covered": 1930, "ponds_from": 1970, **river_}}


def test_water_in_a_pipe_today_is_open_before_it_was_covered():
    running, piped = shapely.box(-1000, -5, 1000, 5), shapely.box(1000, -4, 1500, 4)
    pond = shapely.Point(0, 600).buffer(80)
    waters = river.waters(geography(), running, piped, shapely.union_all([running, pond]))
    middle, pipe, lake = shapely.Point(0, 0), shapely.Point(1200, 0), shapely.Point(0, 600)
    assert waters.before(-500).contains(middle) and waters.before(-500).contains(pipe)
    assert waters.before(1929).contains(pipe) and not waters.before(1940).contains(pipe)
    assert not waters.before(1960).contains(lake)
    # Today's water is all that the map shows today.
    assert waters.today.contains(lake) and not waters.today.contains(pipe)


def test_a_canal_is_water_from_the_year_it_was_dug_and_open_today_only_where_the_map_has_it():
    with_canal = geography(canals=[{"name": "Yazid", "from": 680, "to": "now", "width": 7, "points": [[33.52, 36.27], [33.52, 36.29], [33.52, 36.31]]}])
    open_, covered = shapely.Point(place.spot([33.52, 36.29])), shapely.Point(place.spot([33.52, 36.28]))
    running = open_.buffer(30)
    waters = river.waters(with_canal, running, shapely.Polygon(), running)
    assert not waters.before(600).contains(covered) and waters.before(700).contains(covered) and waters.before(1929).contains(covered)
    assert not waters.today.contains(covered) and waters.today.contains(open_)


def test_the_canals_leave_the_landmarks_dry():
    """No landmark stands in a canal of the geography while it holds water."""
    waters = river.waters(place.content("geography"), shapely.Polygon(), shapely.Polygon(), shapely.Polygon())
    for entry in place.content("landmarks"):
        if "at" not in entry:
            continue
        at = shapely.Point(place.spot(entry["at"]))
        for start, end, *_ in entry["phases"]:
            begins = -100_000
            for until, water in waters.ages:
                if place.year(start) < until and place.year(end) > begins:
                    assert not water.buffer(4).contains(at), f"{entry['id']} stands in a canal before {until}"
                begins = until


def test_lesser_mosques_turn_their_backs_to_mecca():
    hall = shapely.affinity.rotate(shapely.box(380, 490, 410, 515), 15)
    rows = [today.Outline("w1", {"building": "mosque"}, hall, hall.centroid)]
    found, names, _ = mosques.minor(rows, flat(), shapely.Point(0, 0).buffer(2000), shapely.Polygon(), front=FRONT, minaret="mamluk")
    assert names == {"w1"}
    assert abs((found[0]["turn"] - FRONT + 180) % 360 - 180) <= 45
    assert found[0]["shape"]["minarets"][0]["style"] == "mamluk"


def test_an_orchard_ends_when_a_house_of_today_comes():
    valley = shapely.box(-400, -400, 400, 400)
    house = Building(shapely.box(-10, -10, 10, 10), "dusty", 10, 1985, place.NOW)
    planting = Planting(shapely.Polygon(), [house], seed=4)
    trees.orchards(planting, valley, [house])
    rows = planting.all()
    assert len(rows) > 100
    near = np.hypot(rows[:, 0], rows[:, 1]) < trees.REACH - 1
    assert near.any() and (rows[near, 5] <= 1985).all()
    assert (rows[~near, 5] == place.NOW).any()


def test_a_court_has_a_tree_while_its_house_stands():
    houses = [Building(courtyard(shapely.box(x, 0, x + 20, 20), 4.5), "bayed", 8, 1500, 1860) for x in range(0, 2000, 40)]
    rows = trees.courts(houses, np.random.default_rng(1))
    assert 10 < len(rows) < len(houses)
    assert (rows[:, 4] >= 1500).all() and (rows[:, 5] == 1860).all() and set(rows[:, 3]) <= {TREES["round"], TREES["cypress"]}


@pytest.mark.parametrize(("year", "crowded", "old", "kinds"), [
    (1800, False, True, {"bayed", "mudbrick"}), (1935, False, False, {"khedival", "villa"}),
    (1980, True, False, {"dusty"}), (1995, False, False, {"polykatoikia", "dusty"})])
def test_todays_houses_look_their_age(year, crowded, old, kinds):
    row = today.Outline("w1", {"building": "yes"}, shapely.box(0, 0, 14, 14), shapely.Point(7, 7))
    found = {modern.looks(row, year, 12, crowded=crowded, old=old, rng=np.random.default_rng(seed))[0] for seed in range(20)}
    assert found <= kinds


def test_the_old_town_thins_into_gardens_towards_its_edge_but_not_along_its_roads():
    square = [[33.50, 36.29], [33.50, 36.33], [33.53, 36.33], [33.53, 36.29]]
    geography = {"towns": [{"name": "Walled city", "style": "old", "area": [[33.509, 36.30], [33.509, 36.31], [33.513, 36.31], [33.513, 36.30]]},
                           {"name": "Outside", "style": "old", "area": square}]}
    road = SimpleNamespace(shape=shapely.LineString([place.to_globe(-3000, -1500), place.to_globe(-3000, 1500)]), tags={"highway": "primary"})
    fray = fabric.Fray(geography, [road])
    edge = shapely.Polygon([place.spot(p) for p in square]).bounds
    x = np.linspace(edge[0] + 2, edge[2] - 2, 4000)
    deep = fray.shares(np.full(4000, (edge[0] + edge[2]) / 2), np.linspace(-300, 300, 4000))
    rim = fray.shares(x, np.full(4000, edge[1] + 20))
    assert (deep == 0).all() and rim.mean() > 0.6
    along = fray.shares(np.full(50, -3000.0), np.linspace(edge[1] + 5, edge[1] + 50, 50))
    assert along.max() < 0.15
