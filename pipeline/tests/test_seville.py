"""Seville: the squares of IGN's ground, the years of today's houses, the houses of each age, and the river that moved through the town."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.landmarks import KINDS, footprint
from atlas.derivations.city.shores import Waters
from atlas.derivations.madrid.modern import House
from atlas.derivations.seville import fabric, modern
from atlas.importers import ign_mdt, ign_mdt_seville


@pytest.fixture(autouse=True)
def seville():
    with place.visit(place.SEVILLE):
        yield


def test_the_squares_of_the_ground_cover_the_citys():
    names = [d.name for d in ign_mdt_seville.DOWNLOADS]
    assert len(names) == ign_mdt.COUNT ** 2 and len(set(names)) == len(names)
    assert ign_mdt_seville.COUNT * ign_mdt_seville.SIDE >= 2 * place.HALF


def test_a_year_of_today_follows_the_growing_city_and_the_floors():
    rng = np.random.default_rng(1)
    assert modern.year(None, 1988, 2, rng) == 1988
    old = [modern.year(1200, 1970, 2, rng) for _ in range(200)]
    assert min(old) >= 1700 and 0.4 < np.mean(np.array(old) < 1936) < 0.7
    assert min(modern.year(1200, 1970, 6, rng) for _ in range(50)) >= modern.CONCRETE
    assert {modern.year(1958, 1957, 2, rng) for _ in range(20)} == {1958}


@pytest.mark.parametrize(("start", "floors", "use", "kinds"), [
    (1850, 2, "", {"whitewashed", "plastered"}), (1930, 5, "", {"plastered", "umbertine"}), (1965, 5, "", {"redbrick", "council"}),
    (1975, 2, "industrial", {"hall"}), (1700, 1, "church", {"church"})])
def test_todays_houses_look_their_age(start, floors, use, kinds):
    house = House("h", shapely.box(0, 0, 20, 20), start, floors, "", {"building": use or "apartments"}, [])
    assert modern.look(house, np.random.default_rng(0))[0] in kinds


@pytest.mark.parametrize(("style", "start", "kinds"), [
    ("hut", -2800, {"hut"}), ("medina", -600, {"adobe"}), ("roman", 130, {"domus"}), ("medina", 600, {"rammed"}),
    ("medina", 1180, {"whitewashed", "courtyard"}), ("triana", 1600, {"whitewashed", "plastered"})])
def test_each_age_builds_its_own_houses(style, start, kinds):
    rng = np.random.default_rng(3)
    made = {fabric.house(style, shapely.box(0, 0, 14, 18), start, start + 100, rng).kind for _ in range(30)}
    assert made <= kinds and made


def test_no_house_stands_in_the_river_of_its_time():
    river, elsewhere = shapely.box(0, 0, 100, 100), shapely.box(500, 0, 600, 100)
    water = Waters(elsewhere, [(1000, elsewhere), (1500, river), (1800, elsewhere)])

    def house(x, start, end):
        return Building(shapely.box(x, 10, x + 10, 20), "domus", 5.0, start, end)

    made = fabric.dry([house(10, 900, 1300), house(10, 1200, 1400), house(10, 1400, place.NOW), house(300, 900, 1300), house(505, 900, 1300)], water)
    # The first ends as the river comes, the second never stood, the third begins as it leaves, and the fourth stays.
    assert [(b.start, b.end) for b in made] == [(900, 1001), (1501, place.NOW), (900, 1300), (1001, 1300)]


def test_its_own_landmarks_take_their_ground():
    shapes = {"giralda": {"side": 13.6, "height": 98, "crown": "belfry"}, "torreoro": {"diameter": 15.2, "height": 36.8},
              "hispalense": {"width": 82, "depth": 118, "height": 37}, "hemiciclo": {"width": 262, "reach": 158, "depth": 17, "height": 16, "towers": 72},
              "setas": {"width": 72, "depth": 150, "height": 26}}
    assert shapes.keys() <= KINDS
    area = {kind: footprint({"kind": kind, **shape}, "whole", 0.0, 0.0, 0.0, None).area for kind, shape in shapes.items()}
    assert area["giralda"] == pytest.approx(13.6 ** 2) and area["hispalense"] == pytest.approx(82 * 118)
    assert area["hemiciclo"] < 262 * 158
