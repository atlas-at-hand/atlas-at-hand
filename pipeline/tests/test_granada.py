"""Granada: the squares of IGN's ground, the houses of each age, the caves, the Gran Vía and the waters of each age."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.granada import fabric, waters
from atlas.importers import ign_mdt, ign_mdt_cordoba, ign_mdt_granada
from atlas.importers.osm import Feature


@pytest.fixture(autouse=True)
def granada():
    with place.visit(place.GRANADA):
        yield


def test_the_squares_of_the_ground_cover_the_citys_and_differ_from_madrids_and_cordobas():
    names = [d.name for d in ign_mdt_granada.DOWNLOADS]
    assert len(names) == ign_mdt.COUNT ** 2 and len(set(names)) == len(names)
    assert ign_mdt_granada.DOWNLOADS[0].url not in (ign_mdt.DOWNLOADS[0].url, ign_mdt_cordoba.DOWNLOADS[0].url)
    assert ign_mdt.COUNT * ign_mdt.SIDE >= 2 * place.HALF
    assert "431500" in ign_mdt_granada.DOWNLOADS[0].url


@pytest.mark.parametrize(("style", "start", "kinds"), [
    ("hill", -500, {"adobe"}), ("medina", 50, {"domus"}), ("medina", 600, {"rammed"}), ("medina", 1100, {"whitewashed", "courtyard"}),
    ("alhambra", 1400, {"whitewashed", "courtyard"}), ("castilian", 1600, {"whitewashed", "plastered"}),
    ("castilian", 1880, {"whitewashed", "plastered"}), ("cave", 1700, {"whitewashed"})])
def test_each_age_builds_its_own_houses(style, start, kinds):
    rng = np.random.default_rng(3)
    made = [fabric.house(style, shapely.box(0, 0, 14, 18), start, start + 100, rng) for _ in range(30)]
    assert {b.kind for b in made} <= kinds


def test_a_cave_house_is_low():
    rng = np.random.default_rng(5)
    assert all(fabric.house("cave", shapely.box(0, 0, 10, 10), 1700, 1900, rng).height < 4 for _ in range(30))


def test_the_waters_keep_the_rivers_before_the_ponds_and_each_reservoir_after_its_year():
    lon, lat = place.GRANADA.lon, place.GRANADA.lat
    genil = Feature("w1", {"waterway": "river", "name": "Río Genil"}, shapely.LineString([(lon - 0.02, lat), (lon + 0.02, lat)]))
    pond = Feature("w2", {"natural": "water"}, shapely.box(lon - 0.01, lat + 0.02, lon - 0.009, lat + 0.021))
    lake = Feature("w3", {"natural": "water"}, shapely.box(lon + 0.01, lat + 0.04, lon + 0.02, lat + 0.05))
    bed = place.plane(genil.shape).buffer(15)
    now = shapely.union_all([bed, place.plane(pond.shape), place.plane(lake.shape)])
    found = waters.waters({"dug": [{"osm": "w3", "from": 1956}]}, [genil, pond, lake], now)
    ages = dict(found.ages)
    assert ages[1956].area == pytest.approx(bed.area, rel=0.01)
    assert ages[1960].area == pytest.approx(bed.area, rel=0.01)
    assert found.today.area == pytest.approx(now.area)
