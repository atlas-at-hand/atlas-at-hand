"""Córdoba: the squares of IGN's ground, the looks of today's buildings, the houses of each age, and the river's mills."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.city.landmarks import footprint
from atlas.derivations.cordoba import fabric, modern
from atlas.importers import ign_mdt, ign_mdt_cordoba


@pytest.fixture(autouse=True)
def cordoba():
    with place.visit(place.CORDOBA):
        yield


def test_the_squares_of_the_ground_cover_the_citys_and_differ_from_madrids():
    names = [d.name for d in ign_mdt_cordoba.DOWNLOADS]
    assert len(names) == ign_mdt.COUNT ** 2 and len(set(names)) == len(names)
    assert ign_mdt_cordoba.DOWNLOADS[0].url != ign_mdt.DOWNLOADS[0].url
    # The squares reach from the first corner across the whole ground, in metres of UTM zone 30.
    side = ign_mdt.COUNT * ign_mdt.SIDE
    assert side >= 2 * place.HALF
    assert "327500" in ign_mdt_cordoba.DOWNLOADS[0].url


@pytest.mark.parametrize(("start", "floors", "use", "kinds"), [
    (1850, 2, "", {"whitewashed", "plastered"}), (1930, 2, "house", {"whitewashed", "villa"}), (1965, 5, "", {"redbrick", "council"}),
    (1975, 2, "industrial", {"hall"}), (1700, 1, "church", {"church"})])
def test_todays_houses_look_their_age(start, floors, use, kinds):
    from atlas.derivations.madrid.modern import House

    house = House("h", shapely.box(0, 0, 20, 20), start, floors, "", {"building": use or "apartments"}, [])
    assert modern.look(house, np.random.default_rng(0))[0] in kinds


@pytest.mark.parametrize(("start", "kinds"), [(50, {"domus", "insula"}), (600, {"rammed"}), (950, {"whitewashed", "courtyard"}),
                                              (1400, {"whitewashed", "courtyard"}), (1700, {"whitewashed", "plastered"})])
def test_each_age_builds_its_own_houses(start, kinds):
    rng = np.random.default_rng(3)
    made = {fabric.house("medina", shapely.box(0, 0, 14, 18), start, start + 100, rng).kind for _ in range(30)}
    assert made <= kinds and made


def test_a_water_wheel_takes_only_its_spot_in_the_river():
    land = footprint({"kind": "noria", "diameter": 14, "width": 1.2}, "whole", 10.0, 20.0, 60.0, None)
    assert land.area < 20 and land.contains(shapely.Point(10, 20))
