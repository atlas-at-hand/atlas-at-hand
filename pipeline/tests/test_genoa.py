"""Genoa: how today's houses look their age, the towers and their end, the bombs, the quarters that were torn down and the shores."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.genoa import fabric, modern


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.GENOA):
        yield


def latlon(x, y):
    lon, lat = place.to_globe(x, y)
    return [float(lat), float(lon)]


@pytest.mark.parametrize(("year", "kind"), [(-400, "house"), (900, "house"), (1250, "genoese_stone"), (1650, "genoese"), (1900, "umbertine"), (1955, "flats"), (1975, "polykatoikia")])
def test_houses_look_their_age(year, kind):
    assert modern.kind_of(year, np.random.default_rng(0)) == kind


def test_tagged_heights_win_and_tall_new_ones_are_glass():
    rng = np.random.default_rng(0)
    assert modern.looks({"building": "apartments", "height": "31"}, 600, 1900, mean=0, town=True, rng=rng) == ("umbertine", 31.0)
    assert modern.looks({"building": "office", "height": "102"}, 900, 1992, mean=0, town=True, rng=rng) == ("glass", 102.0)
    assert modern.looks({"building": "industrial"}, 3000, 1980, mean=0, town=False, rng=rng)[0] == "hall"
    # The painted houses of the old town are five to seven floors high.
    assert all(17 < modern.looks({"building": "yes"}, 250, 1600, mean=0, town=True, rng=rng)[1] < 28 for _ in range(50))


def test_an_edict_cuts_the_towers_in_1196():
    rng = np.random.default_rng(2)
    houses = [Building(shapely.box(0, 0, 8, 8), "genoese_stone", 14, 1150, 1700, seed=1) for _ in range(40)]
    parts = [part for house in houses for part in modern.towered(house, rng, 1.0)]
    assert len([p for p in parts if p.start == 1150 and p.kind == "tower"]) == 40
    assert max(p.height for p in parts if p.end <= modern.CUT) > 32
    assert all(p.height <= modern.CUT_TO for p in parts if p.end > modern.CUT)
    assert {p.kind for p in parts if p.end == 1700} == {"genoese_stone"}
    later = Building(shapely.box(0, 0, 9, 9), "genoese", 20, 1600, 1700, seed=1)
    assert modern.towered(later, rng, 1.0) == [later]


def test_houses_before_end_with_the_bombs_and_follow_the_share_of_built_lots():
    lot = shapely.box(0, 0, 12, 14)
    full = (np.array([-1000, 2000]), np.array([1.0, 1.0]))
    houses = list(modern.before(lot, 1400, 1960, [1684, 1942], full, np.random.default_rng(3), chance=0))
    assert houses and all(h.start >= 1400 and h.end <= 1960 for h in houses)
    assert not any(h.start < year < h.end for h in houses for year in (1684, 1942))
    empty = (np.array([-1000, 2000]), np.array([0.0, 0.0]))
    assert list(modern.before(lot, 1400, 1960, [], empty, np.random.default_rng(3))) == []


def test_lost_quarters_end_when_the_works_begin():
    area = [latlon(x, y) for x, y in [(0, 0), (260, 0), (260, 180), (0, 180)]]
    geography = {"lost": [{"name": "Piccapietra", "levels": [[1100, 0.3], [1300, 0.9], [1953, 0.9], [1954, 0]], "area": area}]}
    houses = fabric.lost(geography, shapely.Polygon())
    assert len([h for h in houses if h.start <= 1850 < h.end]) > 50
    assert max(h.end for h in houses) < 1965
    assert {h.kind for h in houses} >= {"genoese_stone", "genoese"}


def test_the_port_is_won_from_the_sea_step_by_step():
    fills = place.content("geography")["fills"]
    west = [latlon(x, y) for x, y in [(-14000, -14000), (14000, -14000), (14000, -5000), (-14000, -5000)]]
    assert len(west) == 4
    years = [place.year(f["year"]) for f in fills]
    assert min(years) < 1300 and max(years) > 1960
    shore = shores.shores(place.area(west), fills)
    airport = shapely.Point(place.spot([44.4135, 8.8400]))
    assert shore.before(1900).buffer(1).contains(airport)
    assert shore.land_since(airport) > 1950
