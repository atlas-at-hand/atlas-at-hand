"""Berlin: reading the State of Berlin's maps, the years and looks of today's houses, and the houses before them."""

import numpy as np
import pytest
import shapely

from atlas.derivations.berlin import fabric, maps, modern
from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building


@pytest.fixture(autouse=True)
def berlin():
    with place.visit(place.BERLIN):
        yield


def picture(colour: tuple[int, int, int], size: int = 200) -> np.ndarray:
    """A map of white streets with a square block of one colour in the middle."""
    rgb = np.full((size, size, 3), 255, np.uint8)
    rgb[50:150, 50:150] = colour
    return rgb


@pytest.mark.parametrize(("colour", "built", "water"), [
    ((214, 156, 150), True, False),   # the pink of houses
    ((170, 150, 120), True, False),   # the brown of shops in the old town
    ((120, 190, 230), False, True),   # water
    ((230, 240, 110), False, False),  # the yellow-green of fields and gardens
    ((150, 200, 120), False, False),  # parks
    ((245, 170, 60), False, False),   # the court's palaces and gardens, which landmarks stand for
])
def test_a_map_is_read_by_its_colours(colour, built, water):
    land, wet, drawn = maps.classes(picture(colour))
    assert drawn[100, 100]
    assert land[100, 100] == built and wet[100, 100] == water
    # The white streets around the block are neither.
    assert not land[10, 10] and not wet[10, 10]


def test_grey_industry_inside_the_coloured_town_is_built():
    rgb = picture((214, 156, 150))
    rgb[85:115, 85:115] = (150, 150, 150)
    land, _, drawn = maps.classes(rgb)
    assert drawn[100, 100] and land[100, 100]


def test_the_map_of_1945_tells_destroyed_from_damaged():
    rgb = np.full((60, 60, 3), 255, np.uint8)
    rgb[5:25, 5:25] = (40, 70, 230)
    rgb[35:55, 35:55] = (160, 190, 245)
    destroyed, damaged = maps.damage(rgb)
    assert destroyed[15, 15] and not damaged[15, 15]
    assert damaged[45, 45] and not destroyed[45, 45]


def test_a_thick_line_thins_to_its_middle_and_traces_as_one():
    mask = np.zeros((80, 300), bool)
    mask[36:44, 10:290] = True
    thin = maps._thin(mask)
    rows, _ = np.nonzero(thin)
    assert set(rows.tolist()) <= {38, 39, 40, 41}
    found = maps.centrelines(thin, 1, longest=100)
    assert len(found) == 1 and found[0].length > 200


@pytest.mark.parametrize(("value", "count"), [(None, 0.0), (4, 4.0), ("1 - 3", 2.0)])
def test_the_survey_gives_small_counts_as_a_range(value, count):
    assert modern._count(value) == count


def test_within_a_block_pitched_roofs_take_the_oldest_decades():
    shapes = np.array([shapely.box(20 * i, 0, 20 * i + 15, 15) for i in range(4)], dtype=object)
    blocks = modern.Blocks(np.array([shapely.box(-10, -10, 100, 30)], dtype=object), np.zeros((1, len(modern.DECADES))), np.array([2]))
    blocks.counts[0, 0], blocks.counts[0, 7] = 2, 2
    pitched = np.array([False, True, False, True])
    starts, types = modern._block_years(shapes, pitched, np.full(4, 18.0), np.ones(4, bool), blocks, np.random.default_rng(1))
    assert (types == 2).all()
    assert (starts[pitched] <= 1900).all() and (starts[~pitched] >= 1961).all()


def house(start, height, block=0, use="apartments", east=False, pitched=True, area=400.0):
    side = area**0.5
    return modern.House(f"w{start}{block}{east}", {"building": use}, shapely.box(200, 0, 200 + side, side), 200.0, 0.0, start, height, pitched, block, east)


@pytest.mark.parametrize(("start", "height", "block", "use", "east", "kind"), [
    (1895, 20, 2, "apartments", False, "gruenderzeit"), (1928, 15, 10, "apartments", False, "gemeindebau"), (1955, 25, 0, "apartments", True, "stalinka"),
    (1975, 30, 9, "apartments", True, "panel"), (1975, 30, 9, "apartments", False, "slab"), (1912, 11, 24, "villa", False, "villa"),
    (1965, 12, 0, "industrial", False, "hall")])
def test_todays_houses_look_their_age_and_side(start, height, block, use, east, kind):
    assert modern._look(house(start, height, block, use, east), np.random.default_rng(0))[0] == kind


def test_a_farm_has_its_house_on_the_street_and_its_barn_behind():
    rng = np.random.default_rng(3)
    farm = fabric._farm(np.array([0.0, 0.0]), np.array([0.0, 1.0]), rng)
    house, barn = farm[0], farm[1]
    assert house.centroid.y < barn.centroid.y
    assert house.centroid.y > fabric.VILLAGE_STREET
    assert not house.intersects(barn)


def test_only_houses_that_the_bombs_ended_leave_shells_and_those_go():
    ended = [Building(shapely.box(30 * i, 0, 30 * i + 20, 14), "gruenderzeit", 18, 1890, 1944, seed=i) for i in range(30)]
    shells = fabric.ruins(ended)
    assert shells and all(s.kind == "ruin" and s.start == 1944 and fabric.CLEARED[0] <= s.end < fabric.CLEARED[1] for s in shells)
    assert all(s.height < 18 for s in shells)


def test_in_a_block_built_after_the_war_the_tall_houses_are_the_oldest():
    shapes = np.array([shapely.box(20 * i, 0, 20 * i + 15, 15) for i in range(4)], dtype=object)
    blocks = modern.Blocks(np.array([shapely.box(-10, -10, 100, 30)], dtype=object), np.zeros((1, len(modern.DECADES))), np.array([9]))
    blocks.counts[0, 8], blocks.counts[0, 10] = 2, 2
    tops = np.array([30.0, 9.0, 33.0, 8.0])
    starts, _ = modern._block_years(shapes, np.array([False, True, False, True]), tops, np.ones(4, bool), blocks, np.random.default_rng(1))
    assert (starts[tops > 20] <= 1980).all() and (starts[tops < 20] >= 1991).all()
