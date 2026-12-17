"""Vienna: when the town reached a place, how today's houses look, and the houses of the 19th century that are gone."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import place
from atlas.derivations.vienna import fabric, modern


@pytest.fixture(autouse=True)
def vienna():
    with place.visit(place.VIENNA):
        yield


def zones() -> fabric.Zones:
    return fabric.Zones(
        tenth=shapely.box(-100, -100, 100, 100), twelfth=shapely.box(-300, -300, 300, 300), walled=shapely.box(-600, -600, 600, 600),
        villages=[(1156, 1529, shapely.box(2000, 0, 2200, 200))], mapped=shapely.box(1000, -1000, 1500, 1000))


@pytest.mark.parametrize(("x", "y", "low", "high"), [(0, 0, 950, 1100), (200, 0, 1100, 1200), (500, 0, 1200, 1300), (2100, 100, 1096, 1196),
                                                     (1200, 0, 1684, fabric.MAPPED), (5000, 5000, fabric.MAPPED, fabric.SURVEYED)])
def test_the_town_reaches_a_place_from_the_oldest_ring_out(x, y, low, high):
    rng = np.random.default_rng(1)
    years = [zones().reached(shapely.Point(x, y), rng) for _ in range(50)]
    assert low <= min(years) and max(years) <= high


def house(start, height, type_=0, use="apartments", x=200.0, area=400.0):
    side = area**0.5
    return modern.House(f"w{start}{type_}{x}", {"building": use}, shapely.box(x, 0, x + side, side), x, 0.0, start, height, type_)


@pytest.mark.parametrize(("start", "height", "type_", "use", "kind"), [
    (1895, 20, 10, "apartments", "gruenderzeit"), (1928, 18, 19, "apartments", "gemeindebau"), (1760, 9, 2, "farm", "biedermeier"),
    (1912, 9, 24, "villa", "villa"), (1990, 90, 30, "office", "glass"), (1965, 12, 32, "industrial", "hall")])
def test_todays_houses_look_their_age(start, height, type_, use, kind):
    assert modern._look(house(start, height, type_, use), np.random.default_rng(0))[0] == kind


def test_a_later_house_among_old_ones_had_one_of_the_old_city_before_it():
    old = [house(1880 + i % 20, 18, x=float(30 * i)) for i in range(12)]
    late = [house(1955, 20, x=150.0), house(1990, 20, x=210.0)]
    gone = fabric.lost([*old, *late])
    assert len(gone) == 2 and all(b.kind == "gruenderzeit" for b in gone)
    bombed, rebuilt = sorted(gone, key=lambda b: b.end)
    # The bombs ended the one that a house of the 1950s followed, and a later house the other.
    assert 1944 <= bombed.end <= 1945 and rebuilt.end == 1990
    assert all(1870 <= b.start <= 1900 for b in gone)


def test_no_lost_house_in_the_country():
    assert fabric.lost([house(1880, 10, x=0.0), house(1990, 10, x=40.0)]) == []
