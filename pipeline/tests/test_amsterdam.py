"""Amsterdam: the houses before today's on the old lots, the farms along the dikes, today's looks and the strips of the polders."""

import itertools

import numpy as np
import pytest
import shapely

from atlas.derivations.amsterdam import fabric, modern, strips
from atlas.derivations.city import place
from atlas.derivations.city.ground import COVER_CELLS
from atlas.derivations.city.lots import Growth


@pytest.fixture(autouse=True)
def amsterdam():
    with place.visit(place.AMSTERDAM):
        yield


def house(start, height=12.0, use="apartments", x=0.0, area=90.0, roof="slanted"):
    side = area**0.5
    return modern.House(f"w{start}{use}{x}", {"building": use}, shapely.geometry.polygon.orient(shapely.box(x, 0, x + side, side)), x, 0.0, start, height, roof)


@pytest.mark.parametrize(("start", "height", "use", "x", "kind"), [
    (1650, 14, "apartments", 0, "canal"), (1925, 15, "apartments", 3000, "council"), (1995, 80, "office", 6000, "glass"),
    (1965, 30, "apartments", 6000, "slab"), (1970, 8, "house", 7000, "semi"), (1975, 9, "industrial", 7000, "hall")])
def test_todays_houses_look_their_age(start, height, use, x, kind):
    assert modern.look(house(start, height, use, x=x), np.random.default_rng(0))[0] in ({kind, "villa"} if kind == "semi" else {kind})


def test_a_year_of_the_register_that_is_no_year_comes_from_the_neighbours():
    starts = np.array([0, 1650, 1660, 1670])
    modern._from_neighbours(starts, np.array([[0, 0], [10, 0], [20, 0], [30, 0]], float))
    assert starts[0] == 1660


def test_wooden_houses_burn_and_brick_ones_follow():
    rng = np.random.default_rng(3)
    lot = shapely.geometry.polygon.orient(shapely.box(0, 0, 6, 15))
    made = fabric.houses_on(lot, 1300, 1700, [1452], rng)
    assert made[0].kind == "wooden" and made[0].start == 1300
    assert all(a.end <= b.start for a, b in itertools.pairwise(made))
    assert any(b.end == 1452 for b in made) and all(b.kind == "canal" for b in made if b.start > 1452)
    assert made[-1].end == 1700


def test_houses_before_todays_start_when_the_town_came():
    growth = Growth([{"year": 1400, "areas": [[[52.372, 4.890], [52.372, 4.896], [52.375, 4.896], [52.375, 4.890]]]}], np.random.default_rng(1), before=40)
    fires = fabric.Fires([])
    inside, outside, new = house(1700, x=0.0), house(1700, x=5000.0), house(1395, x=10.0)
    made = fabric.before([inside, outside, new], growth, fires, shapely.Polygon())
    assert made and all(1360 <= b.start and b.end <= 1700 for b in made)
    assert all(b.shape.centroid.x < 100 for b in made)


def test_a_large_building_stood_on_several_old_lots():
    big = house(1960, area=900.0)
    lots = fabric._lots(big.shape, np.random.default_rng(2))
    assert 4 <= len(lots) <= 12 and sum(p.area for p in lots) == pytest.approx(900, rel=0.05)


def test_farms_stand_along_their_dike():
    dike = shapely.LineString([(0, 0), (3000, 0)])
    made = fabric.farms([(dike, 1300, 1900)], shapely.Polygon())
    assert 6 <= len({b.shape.centroid.coords[0] for b in made}) <= 25
    assert all(abs(b.shape.centroid.y) < 30 and b.kind == "farm" and 1300 <= b.start < b.end <= 1900 for b in made)


def test_ditches_cut_meadows_into_strips():
    meadow = shapely.box(-1000, -1000, 1000, 1000)
    ditches = shapely.union_all([shapely.LineString([(x, -1000), (x, 1000)]) for x in range(-950, 1000, 50)])
    alpha = strips.strips([meadow], ditches)
    step = 2 * place.HALF / COVER_CELLS
    middle = alpha[int((place.HALF - 500) / step):int((place.HALF + 500) / step), int((place.HALF - 500) / step):int((place.HALF + 500) / step)]
    assert (middle == 0).mean() > 0.1 and len(np.unique(middle[middle > 0])) > 10
    assert alpha[0, 0] == 255
