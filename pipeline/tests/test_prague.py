"""Prague: how today's houses look, when a town reached a place, and the houses of the 19th century that are gone."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.prague import fabric, modern
from atlas.importers import ipr_praha


@pytest.fixture(autouse=True)
def prague():
    with place.visit(place.PRAGUE):
        yield


def house(start, height, use="apartments", x=200.0, area=400.0, old=False, roof=ipr_praha.SLOPED, above=0):
    side = area**0.5
    return modern.House(f"w{start}{use}{x}", {"building": use}, shapely.box(x, 0, x + side, side), x, 0.0, start, height, above, roof, old)


@pytest.mark.parametrize(("start", "height", "use", "roof", "old", "kind"), [
    (1842, 14, "apartments", ipr_praha.SLOPED, True, "biedermeier"), (1900, 18, "apartments", ipr_praha.SLOPED, False, "gruenderzeit"),
    (1930, 18, "apartments", ipr_praha.SLOPED, False, "gemeindebau"), (1955, 20, "apartments", ipr_praha.SLOPED, False, "stalinka"),
    (1975, 30, "apartments", ipr_praha.FLAT, False, "panel"), (1912, 8, "house", ipr_praha.SLOPED, False, "villa"),
    (1970, 10, "industrial", ipr_praha.FLAT, False, "hall"), (2005, 60, "office", ipr_praha.FLAT, False, "glass")])
def test_todays_houses_look_their_age(start, height, use, roof, old, kind):
    assert modern._look(house(start, height, use, roof=roof, old=old), np.random.default_rng(0))[0] == kind


def towns() -> fabric.Towns:
    geography = {
        "towns": [{"name": "Old Town", "area": [[50.0880, 14.4180], [50.0880, 14.4240], [50.0850, 14.4240], [50.0850, 14.4180]], "levels": [[920, 0], [1100, 0.3], [1300, 0.9]]}],
        "village": [[900, 0], [1300, 0.4], [1842, 0.8]],
    }
    return fabric.Towns(geography, {})


def test_a_house_of_1842_stands_from_when_its_town_reached_its_place():
    found, rng = towns(), np.random.default_rng(3)
    inside = shapely.Point(place.spot([50.0865, 14.4210]))
    years = [found.reached(inside, rng) for _ in range(80)]
    assert 920 <= min(years) and max(years) <= 1300
    assert found.of(inside).name == "Old Town" and found.of(shapely.Point(9000, 9000)).name == "village"


def test_old_houses_get_a_baroque_front_and_medieval_houses_before_it():
    old = house(fabric.SURVEYED, 14, old=True, x=float(place.spot([50.0865, 14.4210])[0]))
    old.y = float(place.spot([50.0865, 14.4210])[1])
    old.shape = shapely.box(old.x, old.y, old.x + 15, old.y + 20)
    before = fabric.kept([old], towns(), shapely.Polygon())
    assert fabric.BAROQUE[0] <= old.start <= fabric.SURVEYED
    assert before and all(b.end <= old.start for b in before) and min(b.start for b in before) < 1300


def test_a_later_house_among_old_ones_had_one_of_the_old_city_before_it():
    old = [house(1880 + i % 20, 18, x=float(30 * i)) for i in range(12)]
    late = house(1975, 20, x=150.0)
    gone = fabric.lost([*old, late])
    assert len(gone) == 1 and gone[0].kind == "gruenderzeit" and gone[0].end == 1975 and 1870 <= gone[0].start <= 1905


def test_the_river_has_more_water_before_the_cut_of_1928():
    from atlas.derivations.city.shores import Waters
    from atlas.derivations.moscow import waters as moscow
    geography = {"rivers": {"channels": {"old": [[50.1000, 14.4600, 100], [50.1050, 14.4650, 100]]}, "ponds": {}, "ages": [{"until": 1927, "channels": ["old"]}, {"until": "now"}]}}
    today = shapely.box(0, 0, 50, 50)
    found: Waters = moscow.waters(geography, today, [(1928, shapely.box(0, 0, 50, 50))])
    (until, before), (_, now) = found.ages
    assert until == 1927 and before.area > 50_000 and not before.intersects(shapely.box(10, 10, 40, 40)) and now.equals(today)


def test_a_later_house_on_land_built_by_1880_had_a_house_of_the_suburbs_before_it():
    late = house(1960, 20, x=150.0)
    growth = {1840: shapely.Polygon(), 1880: shapely.box(100, -50, 300, 100), 1920: shapely.box(-500, -500, 500, 500)}
    gone = fabric.lost([late], growth)
    assert len(gone) == 1 and gone[0].end == 1960 and 1845 < gone[0].start <= 1880


def test_a_ramparts_ditch_lies_away_from_what_it_guards():
    from atlas.derivations import prague
    from atlas.derivations.city import landmarks
    east = place.spot([50.0865, 14.4300])
    line = {"name": "Bastions", "surface": "rampart", "width": 12, "height": 9, "ditch": [1, 14],
            "points": [[east[0], -100.0, 0, 9], [east[0], 100.0, 0, 9]]}
    geography = {"walls": [{"name": "Bastions", "surface": "rampart", "around": [50.0865, 14.4130]}]}
    (found,) = prague._ramparts(geography, [line])
    # Going north, the right is east, away from the town in the west.
    assert found["ditch"] == [1, 14] and landmarks.outside(shapely.LineString([(0, -100), (0, 100)]), (-50, 0)) == 1
    assert prague._reach(found) > 6 + 3 + 9
