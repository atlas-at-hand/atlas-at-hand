"""New York: the tax roll's round years, the houses before today's, the growth of the town and the hand-written content."""

import numpy as np
import pytest
import shapely

from atlas.derivations.city import landmarks, place
from atlas.derivations.new_york import fabric, modern
from atlas.derivations.new_york.growth import Growth


@pytest.fixture(autouse=True)
def new_york():
    with place.visit(place.NEW_YORK):
        yield


def test_the_rolls_old_houses_spread_over_the_years_since_the_town_came():
    rng = np.random.default_rng(1)
    years = [modern._spread(1900, rng, 1830) for _ in range(2000)]
    assert min(years) >= 1840 and max(years) <= 1901
    assert np.mean(years) > 1870
    # Where the town came after 1895, the house went up with it.
    late = [modern._spread(1900, rng, 1912) for _ in range(200)]
    assert min(late) >= 1912 and max(late) < 1922


def test_round_years_spread_and_exact_ones_stay():
    rng = np.random.default_rng(2)
    spread = {modern._spread(1925, rng, 1850) for _ in range(500)}
    assert spread <= set(range(1921, 1930)) and len(spread) > 5
    assert modern._spread(1927, rng, 1850) == 1927
    assert modern._spread(2010, rng, 1850) == 2010


def test_houses_follow_the_styles_of_their_time():
    rng = np.random.default_rng(3)
    assert fabric.style(1630, False, False, rng)[0] == "wooden"
    assert fabric.style(1700, False, False, rng)[0] == "canal"
    assert fabric.style(1800, False, False, rng)[0] == "georgian"
    assert fabric.style(1850, False, False, rng)[0] == "victorian"
    assert fabric.style(1890, True, False, rng)[0] == "portland"
    assert fabric.style(1905, False, False, rng)[0] == "council"


def test_the_fire_of_1776_ends_the_houses_until_the_british_leave():
    rng = np.random.default_rng(4)
    lot = shapely.box(0, 0, 8, 25)
    for _ in range(50):
        found = fabric.on_lot(lot, 1740, 1900, [1776], lambda _: False, False, rng)
        burned = [h for h in found if h.end == 1776]
        assert burned, "a house stood when the fire came"
        after = [h for h in found if h.start > 1776]
        assert not after or after[0].start >= fabric.RUINS[1776][0]


def test_the_town_grows_from_the_fort_to_the_north_and_first_along_the_roads():
    geography = place.content("geography")
    growth = Growth(geography["growth"], geography["streets"], [], before=2)
    fort = shapely.Point(place.spot([40.7040, -74.0130]))
    harlem = shapely.Point(place.spot([40.8080, -73.9460]))
    assert growth.year(fort) <= 1640
    first = np.isfinite(growth.years) & (growth.years <= 1626)
    assert 0 < first.sum() * 400 < 60_000
    assert growth.year(harlem) > 1850
    road = shapely.LineString([place.spot(p) for p in next(s for s in geography["streets"] if s["name"] == "The Bloomingdale Road")["points"]])
    along = [road.interpolate(d) for d in np.linspace(0, road.length, 60)]
    beside = [shapely.Point(p.x + 300, p.y) for p in along]
    years = [[growth.year(p) for p in points] for points in (along, beside)]
    assert all(y is not None for y in years[0] + years[1])
    assert np.mean(years[0]) < np.mean(years[1]) - 5


def test_the_liberty_stands_in_its_star():
    shape = landmarks.footprint({"kind": "liberty", "height": 93, "pedestal": 47, "star": 100}, "standing", 0, 0, 0, None)
    assert shape.area == pytest.approx(np.pi * 50**2, rel=0.01)


def test_the_twin_towers_fall_in_2001_and_their_pools_stand_where_they_stood():
    entries = {e["id"]: e for e in place.content("landmarks")}
    for tower, pool in (("wtc-north", "memorial-north"), ("wtc-south", "memorial-south")):
        assert place.year(entries[tower]["phases"][-1][1]) == 2001
        assert place.year(entries[pool]["phases"][0][0]) == 2011
        assert entries[tower]["at"] == entries[pool]["at"]
    assert place.year(entries["one-wtc"]["phases"][0][0]) == 2014
    assert entries["statue-of-liberty"]["shape"]["kind"] == "liberty"


def test_streets_begin_once_the_water_has_left_them():
    from atlas.derivations import new_york as derivation
    from atlas.derivations.city.shores import Waters

    pond = shapely.box(-50, -50, 50, 50)
    waters = Waters(shapely.Polygon(), [(1811, pond), (2100, shapely.Polygon())])
    roads = [{"from": 1800, "to": 2026, "points": [[-100, 0], [100, 0]]}, {"from": 1800, "to": 2026, "points": [[-100, 80], [100, 80]]}]
    across, beside = derivation._dry(roads, waters)
    assert across["from"] == 1811
    assert beside["from"] == 1800
