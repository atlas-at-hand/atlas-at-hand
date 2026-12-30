"""Tree kinds, mixes that change with the years, and closed woods stored as stands of 16 trees."""

import gzip
import re
from pathlib import Path

import numpy as np
import pytest
import shapely

from atlas.derivations.city import buildings, place, trees
from atlas.derivations.city.buildings import TREES, Building

TILES = Path(__file__).resolve().parents[2] / "web" / "src" / "city" / "tiles.ts"
SHADERS = TILES.with_name("cityShaders.ts")


@pytest.fixture(autouse=True)
def rome():
    with place.visit(place.ROME):
        yield


def test_tree_kinds_match_the_web():
    names = re.search(r"TREE_KINDS = \[([^\]]*)\]", TILES.read_text()).group(1)
    assert re.findall(r"'(\w+)'", names) == list(TREES)


def test_stands_draw_their_trees_in_the_same_order_as_the_web():
    # The shader's grid of the i-th tree, written out as trees.py has it.
    assert "vec2(float(((i & 1) << 1) | ((i >> 2) & 1)), float((((i >> 1) & 1) << 1) | ((i >> 3) & 1))) - 1.5" in SHADERS.read_text()
    # The first tree stands alone, the first four lie one in each quarter, and all sixteen fill the grid once.
    assert {tuple(p) for p in trees.ORDER[:4]} == {(-1.5, -1.5), (0.5, -1.5), (-1.5, 0.5), (0.5, 0.5)}
    assert len({tuple(p) for p in trees.ORDER}) == 16


def test_a_kind_planted_from_a_year_is_broad_leaved_before_it():
    rng = np.random.default_rng(1)
    assert trees.in_years("spruce", 1000, 2000, rng) == [("spruce", 1000, 2000)]
    assert trees.in_years("spruce 1800", 1900, 2000, rng) == [("spruce", 1900, 2000)]
    (before, a, b), (after, c, d) = trees.in_years("spruce 1800", 1000, 2000, rng)
    assert (before, a, after, d) == ("round", 1000, "spruce", 2000) and 1800 <= b < c <= 1885


def test_closed_woods_fill_a_forest_but_not_its_water_or_houses(tmp_path):
    forest = shapely.box(0, 0, 400, 400)
    lake = shapely.box(250, 250, 400, 400)
    house = Building(shapely.box(40, 40, 60, 60), "house", 6, 1500, place.NOW)
    planting = trees.Planting(lake, [house], seed=3)
    woods = trees.Woods(spacing=40)
    woods.close(planting, forest, trees.NORDIC, -1100, 1700)
    stands = woods.stands()
    standing = np.array([[*trees.trees_at(x, y, i, side), start, end] for x, y, _, _, mask, side, start, end in stands
                         for i in range(16) if int(mask) >> i & 1])
    dry = forest.area - lake.buffer(3).intersection(forest).area
    # About one tree each 40 square metres of dry forest.
    assert len(standing) == pytest.approx(dry / 40, rel=0.1)
    assert shapely.contains_xy(forest, standing[:, 0], standing[:, 1]).all()
    assert not shapely.contains_xy(lake, standing[:, 0], standing[:, 1]).any()
    # Nothing stands on the house once it is built, a stand around it is cleared for it, and the rest of the forest is
    # cut down in the decades around 1700.
    on_house = shapely.contains_xy(house.shape.buffer(6), standing[:, 0], standing[:, 1])
    assert (standing[on_house, 3] <= 1500).all() and on_house.any()
    ends = stands[:, 7]
    assert ((ends >= 1660) & (ends < 1790) | (ends == 1500)).all() and (ends == 1500).sum() == 1
    kinds = {int(k) & 7 for k in stands[:, 3]} | {int(k) >> 3 & 7 for k in stands[:, 3]}
    assert kinds == {TREES["spruce"], TREES["scots"], TREES["birch"]}


def test_loose_woods_have_no_rows():
    forest = shapely.box(0, 0, 2000, 2000)

    def stands(loose: bool) -> np.ndarray:
        woods = trees.Woods(spacing=250, loose=loose)
        woods.close(trees.Planting(shapely.Polygon(), [], seed=3), forest, {"round": 1.0}, -1000, 1700)
        return woods.stands()

    rows, loose = stands(False), stands(True)
    assert len(set(rows[:, 5])) == 1 and len(set(rows[:, 0])) < 40
    # Every stand lies in a line of its own and has a side of its own.
    assert len(set(loose[:, 0])) > 0.9 * len(loose) and loose[:, 5].min() < 50 < 75 < loose[:, 5].max()
    standing = np.array([trees.trees_at(x, y, i, side) for x, y, _, _, mask, side, *_ in loose for i in range(16) if int(mask) >> i & 1])
    assert shapely.contains_xy(forest, standing[:, 0], standing[:, 1]).all()
    assert len(standing) == pytest.approx(forest.area / 250 * 6 / 7, rel=0.07)


def test_a_tile_with_stands_stores_them_after_its_trees(tmp_path):
    class Flat:
        def at(self, x, y):
            return np.zeros(len(np.atleast_1d(x)))

    tree = np.array([[10, 20, 12.5, TREES["birch"], 1000, 2000]], float)
    stand = np.array([[30, 40, 20, TREES["spruce"] + 8 * TREES["birch"] + 64 * 3, 0b1000_0000_0000_0011, 25.3, -1100, 1700]], float)
    tiles = buildings.write(tmp_path, [], tree, Flat(), stand)
    assert len(tiles) == 1
    data = np.frombuffer(gzip.decompress((tmp_path / tiles[0]["path"]).read_bytes()), "<i2")
    x0, y0 = buildings.middle(buildings.tile_of(10, 20))
    assert data[:5].tolist() == [buildings.STANDS_VERSION, 0, 1, 0, 1]
    assert data[5:11].tolist() == [round((10 - x0) * 10), round((20 - y0) * 10), 125, TREES["birch"], 1000, 2000]
    assert data[11:].tolist() == [round((30 - x0) * 10), round((40 - y0) * 10), 200, 5 + 56 + 192, 0b1000_0000_0000_0011 - 65_536, 253, -1100, 1700]
    # Without stands a tile stays as it was.
    plain = buildings.write(tmp_path / "plain", [], tree, Flat())
    assert np.frombuffer(gzip.decompress((tmp_path / "plain" / plain[0]["path"]).read_bytes()), "<i2")[:4].tolist() == [buildings.VERSION, 0, 1, 0]
