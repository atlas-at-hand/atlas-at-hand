"""What Shanghai has that no other city has: terraces along lanes, quarters that burn, and creeks that became streets."""

import numpy as np
import pytest
import shapely

from atlas.derivations import shanghai
from atlas.derivations.city import place, shores
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.quarters import Quarter
from atlas.derivations.seoul import waters
from atlas.derivations.shanghai import fabric


@pytest.fixture(autouse=True)
def visit():
    with place.visit(place.SHANGHAI):
        yield


def lanes(levels: list[tuple[int, float]], slack: int = 1) -> list[Building]:
    years, shares = np.array(levels, float).T
    quarter = Quarter("Lanes", shapely.box(0, 0, 90, 80), years.astype(int), shares, 100, slack)
    return fabric.terraces(quarter, shapely.Polygon(), lambda q, pieces, rng: np.zeros(len(pieces)), np.random.default_rng(1), garden=False, gardens=[])


def test_the_houses_of_a_block_leave_lanes_between_their_rows():
    block = shapely.box(0, 0, 90, 80)
    houses = list(fabric.rows(block, np.random.default_rng(1)))
    ground = shapely.union_all(houses)
    assert block.buffer(0.1).contains(ground)
    # They stand side by side without covering each other, and fill most of the block.
    assert ground.area == pytest.approx(sum(h.area for h in houses), rel=0.01)
    assert 0.5 < ground.area / block.area < 0.85


def test_a_quarter_that_burned_leaves_walls_for_a_few_years():
    made = lanes([(1900, 0), (1905, 1), (1931, 1), (1932, 1), (1933, 0)])
    ruins = fabric.burned(made, 1932, np.random.default_rng(1))
    assert made and all(1932 <= b.end <= 1933 for b in made)
    assert 0 < len(ruins) < len(made)
    assert all(r.kind == "ruin" and r.start in (1932, 1933) and 3 <= r.end - r.start < 9 for r in ruins)


def test_old_houses_that_still_stood_in_1990_go_one_by_one_as_the_city_is_rebuilt():
    made = lanes([(1900, 0), (1905, 1), (1990, 1)])
    assert {b.end for b in made if b.end > 1980} <= set(range(1985, 2015))


def test_every_part_of_the_quarters_is_made_once():
    square = [[31.230, 121.480], [31.230, 121.482], [31.232, 121.482], [31.232, 121.480]]
    east = [[a, b + 0.003] for a, b in square]
    towns = [{"name": n, "style": "lilong", "levels": [[1900, 0], [1910, 1], [1990, 1]], "area": a} for n, a in (("West", square), ("East", east))]
    whole = fabric.towns({"towns": towns, "gardens": []}, [], shapely.Polygon())
    parts = [b for part in (0, 1) for b in fabric.towns({"towns": towns, "gardens": []}, [], shapely.Polygon(), part, 2)]
    assert [(b.shape.wkt, b.start, b.end) for b in whole] == [(b.shape.wkt, b.start, b.end) for b in parts]


def test_a_house_waits_until_the_creek_under_it_is_filled_and_ends_where_one_is_dug():
    creek, canal = shapely.box(0, 0, 20, 200), shapely.box(100, 0, 120, 200)
    water = shores.Waters(canal, [(1914, creek), (1930, shapely.Polygon())])
    on_creek, on_canal, dry = (Building(shapely.box(x, 50, x + 10, 60), "shikumen", 7, 1900, 1950) for x in (5, 105, 60))
    houses = shanghai._dry([on_creek, on_canal, dry], water)
    assert [(b.start, b.end) for b in houses] == [(1915, 1950), (1900, 1931), (1900, 1950)]


def test_the_moat_runs_all_the_way_round_outside_the_wall():
    geography = place.content("geography")
    moat = waters._entry(next(e for e in geography["waters"]["entries"] if e["name"] == "The moat"), {})
    wall = place.line(geography["walls"][0]["points"])
    assert moat.disjoint(wall)
    [inner] = moat.interiors
    assert shapely.Polygon(inner).contains(wall)
